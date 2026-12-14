"""Inventory stored source URLs for registered sets, without network access."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[4]
META = ('id', 'publisher', 'label', 'kind', 'status', 'retrieved', 'checked',
        'published', 'date', 'verified', 'error', 'sha256', 'archiveSha256')


def is_http(value):
    return isinstance(value, str) and bool(re.match(r'^[\s\x00-\x1f\x7f]*https?://', value, re.I))


def metadata(record):
    return {k: record[k] for k in META if k in record}


def collect(value, pointer=''):
    """Keep provenance local to the containing record, never a parent acquisition."""
    if isinstance(value, dict):
        for key, child in value.items():
            escaped = str(key).replace('~', '~0').replace('/', '~1')
            path = pointer + '/' + escaped
            if is_http(key):
                record = child if isinstance(child, dict) else {}
                yield key, path, 'key', path if isinstance(child, dict) else None, metadata(record)
            if is_http(child):
                yield child, path, 'value', pointer, metadata(value)
            elif isinstance(child, (dict, list)):
                yield from collect(child, path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from collect(child, pointer + '/' + str(index))
    elif is_http(value):
        yield value, pointer, 'value', None, {}


def url_record(url):
    row = {'url': url, 'host': '', 'occurrences': []}
    try:
        if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url):
            raise ValueError('Whitespace or control character in URL')
        if '\\' in url:
            raise ValueError('Backslash in HTTP URL')
        parts = urlsplit(url)
        if not parts.hostname or any(c.isspace() for c in parts.netloc):
            raise ValueError('Missing or invalid hostname')
        _ = parts.port  # Accessing port validates the stored port number.
        row['host'] = parts.hostname
    except ValueError as exc:
        row['parseError'] = str(exc)
    return row


def research_owner(name, slugs):
    matches = []
    for slug in slugs:
        match = re.fullmatch(re.escape(slug) + r'-[0-9]{8}(?:-(.+))?', name)
        if match and (match[1] is None or match[1][0].isalpha()):
            matches.append(slug)
    return max(matches,key=len,default=None)


def local_files(value, folder, root):
    """Resolve relative URL paths only, retaining the original reference in the caller."""
    matches = []
    try:
        path = unquote(urlsplit(value).path, errors='strict')
        if not path or PureWindowsPath(path).anchor or '\0' in path:
            return matches
    except ValueError:
        return matches
    for base in (folder, root):
        try:
            candidate = (base / path).resolve()
            if candidate.is_relative_to(root) and candidate.is_file() and candidate not in matches:
                matches.append(candidate)
        except (ValueError, OSError, RuntimeError):
            continue
    return [p.relative_to(root).as_posix() for p in matches]


def checked(root, path):
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f'Outside inventory root: {path}')
    return resolved


def unique_fields(pairs):
    """Two identical keys would give distinct records the same JSON Pointer."""
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f'Duplicate key: {key!r}')
        record[key] = value
    return record


def finite_number(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f'Non-finite number: {token}')
    return value


def decode_document(raw, relative):
    try:
        return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_fields,
                          parse_constant=finite_number, parse_float=finite_number)
    except ValueError as exc:
        raise ValueError(f'{relative}: {exc}') from exc


def registered_manifests(root):
    root = root.resolve()
    entries = decode_document(checked(root, root / 'expansions.json').read_bytes(), 'expansions.json')
    manifests = []
    for entry in entries:
        path = root / entry['manifest']
        manifests.append((entry, path, decode_document(checked(root, path).read_bytes(), entry['manifest'])))
    return manifests


def inventory(root):
    root = root.resolve()
    sets = []
    manifests = registered_manifests(root)
    research = root / 'research'
    checked(root, research)
    slugs=[manifest['id'] for _,_,manifest in manifests]
    for entry,manifest_path,manifest in manifests:
        slug = manifest['id']
        source_path = manifest_path.parent / manifest['datasets']['sources']
        files = [source_path]
        directories = sorted(path for path in research.iterdir()
                             if research_owner(path.name, slugs) == slug and checked(root, path).is_dir()
                             ) if research.is_dir() else []
        for directory in directories:
            for name in ('source-audit.json', 'fetch-audit.json'):
                candidate = directory / name
                if checked(root, candidate).is_file():
                    files.append(candidate)
        urls, documents = {}, []
        for path in files:
            relative = path.relative_to(root).as_posix()
            raw = checked(root, path).read_bytes()
            document = decode_document(raw, relative)
            if path == source_path:
                if not isinstance(document, dict):
                    raise ValueError(f'{relative}: expected a source registry object')
                downloads = document.get('downloads', {})
                if not isinstance(downloads, dict):
                    raise ValueError(f'{relative}: downloads must be an object')
            documents.append({'path': relative, 'sha256': hashlib.sha256(raw).hexdigest()})
            for url, pointer, location, origin, fields in collect(document):
                if url not in urls:
                    urls[url] = url_record(url)
                urls[url]['occurrences'].append({
                    'document': relative, 'pointer': pointer, 'location': location,
                    'metadataPointer': origin, 'recordedMetadata': fields})
        local_references, invalid_downloads, unresolved = [], [], []
        for key, download in downloads.items():
            value = download.get('url') if isinstance(download, dict) else download
            if not isinstance(value, str) or not value:
                reason = ('Missing URL' if isinstance(download, dict) and 'url' not in download
                          else 'Empty URL' if value == '' else 'URL must be a string')
                invalid_downloads.append({'key': key, 'parseError': reason})
                continue
            if value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
                invalid_downloads.append({'key': key, 'reference': value,
                                          'parseError': 'Outer whitespace or control character'})
                continue
            if is_http(value):
                continue
            if value.startswith(('/', '\\')) or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', value):
                unresolved.append({'key': key, 'reference': value})
            else:
                local_references.append({'key': key, 'reference': value,
                    'existingFiles': local_files(value, manifest_path.parent, root)})
        sets.append({'id': slug, 'manifest': entry['manifest'],
            'sourceDocuments': documents, 'uniqueUrls': len(urls),
            'sources': sorted(urls.values(), key=lambda row: row['url']),
            'localDownloads': local_references,
            'invalidDownloads': invalid_downloads,
            'unresolvedDownloads': unresolved,
            'researchFiles': [p.relative_to(root).as_posix() for directory in directories
                              for p in sorted(directory.rglob('*')) if checked(root, p).is_file()]})
    return {'schemaVersion': 1, 'scope': 'stored_registries_and_source_audits',
        'networkVerified': False,
        'limitations': ['Stored retrieval metadata is historical, not a live availability check.',
            'Metadata describes the direct record only. URL keys point to their associated values.',
            'Unique URL counts include unverified strings. Inspect parseError before reuse.',
            'Raw HTML may exist only in a temporary cache; a URL/hash is not a local archive.',
            'Card URLs embedded only in catalogs or observations are outside this source-register inventory.'],
        'sets': sets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = inventory(args.root.resolve())
    # Keep ordinary Unicode readable and re-escape isolated surrogates from JSON.
    serialized = (json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n').encode('utf-8', 'backslashreplace')
    if args.output:
        # Exclusive creation protects a previous acquisition or unrelated file.
        with args.output.open('xb') as stream:
            stream.write(serialized)
        print(json.dumps({'output': str(args.output), 'sets': [
            {'id': item['id'], 'uniqueUrls': item['uniqueUrls'],
             'researchFiles': len(item['researchFiles'])} for item in result['sets']]}))
    else:
        sys.stdout.buffer.write(serialized)


if __name__ == '__main__':
    main()
