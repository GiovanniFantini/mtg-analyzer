"""Source inventories must keep each registered expansion's research separate."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT=Path(__file__).parent/'.agents/skills/mtg-new-set/scripts/inventory_sources.py'
SPEC=importlib.util.spec_from_file_location('mtg_sources_inventory',SCRIPT)
INVENTORY=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INVENTORY)


class SourceInventoryTest(unittest.TestCase):
    def test_local_lookup_continues_after_resolution_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            target = root/'snapshot.pdf'
            target.touch()
            with patch.object(Path, 'resolve', side_effect=[OSError('unavailable'), target]):
                self.assertEqual(INVENTORY.local_files(target.name, root/'set', root), [target.name])

    def test_external_register_rejected_before_reading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)/'repo'
            root.mkdir()
            (root/'expansions.json').write_bytes(b'[{"manifest":"set.json"}]')
            (root/'set.json').write_bytes(b'{"id":"demo","datasets":{"sources":"../outside.json"}}')
            with self.assertRaisesRegex(ValueError, 'Outside inventory root'):
                INVENTORY.inventory(root)

    def test_local_urls_unicode_cli_and_audit_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root/'expansions.json').write_text('[{"manifest":"set.json"}]', encoding='utf-8')
            (root/'set.json').write_text('{"id":"demo","datasets":{"sources":"sources.json"}}', encoding='utf-8')
            (root/'guida 1.pdf').touch()
            ref = 'guida%201.pdf?v=1#page=2'
            data = {'downloads': {'pdf': ref, 'invalid': '%00'}, 'https://Example.test:8443/日本語': 200}
            data['downloads'].update({'space': ' https://example.test', 'tab': '\t//example.test/a'})
            data['downloads'].update({'root': {'url': '/archivio.pdf'}, 'remote': '//example.test/a'})
            data['downloads'].update({'empty': {'url': ''}, 'missing': {}, 'wrong': {'url': 42}})
            (root/'sources.json').write_text(json.dumps(data), encoding='utf-8')
            raw = subprocess.check_output([sys.executable, str(SCRIPT), '--root', str(root)],
                                          env=dict(os.environ, PYTHONIOENCODING='cp1252'))
            item = json.loads(raw.decode('utf-8'))['sets'][0]
            row = next(r for r in item['sources'] if r['host'] == 'example.test')
            self.assertEqual(row['url'], 'https://Example.test:8443/日本語')
            self.assertEqual(row['host'], 'example.test')
            data['label'] = '\ud800'
            data['url'] = 'https://example.test/guide'
            (root/'sources.json').write_text(json.dumps(data), encoding='utf-8')
            output = root/'inventory.json'
            subprocess.check_output([sys.executable, str(SCRIPT), '--root', str(root), '--output', str(output)])
            records = json.loads(output.read_text(encoding='utf-8'))['sets'][0]['sources']
            guide = next(r for r in records if r['url'] == data['url'])
            self.assertEqual(guide['occurrences'][0]['recordedMetadata']['label'], data['label'])
            self.assertIsNone(row['occurrences'][0]['metadataPointer'])
            self.assertIn('parseError', INVENTORY.url_record('https://ex\tample.test'))
            self.assertIn('parseError', INVENTORY.url_record(r'https://editore.test\@altro.test/a'))
            self.assertEqual(item['localDownloads'][0], {'key': 'pdf', 'reference': ref,
                                                        'existingFiles': ['guida 1.pdf']})
            self.assertEqual(item['localDownloads'][1]['existingFiles'], [])
            self.assertEqual(len(item['localDownloads']), 2)
            errors = {x['key']: x['parseError'] for x in item['invalidDownloads']}
            self.assertEqual(set(errors), {'space', 'tab', 'empty', 'missing', 'wrong'})
            self.assertEqual(len({errors[k] for k in ('empty', 'missing', 'wrong')}), 3)
            self.assertEqual(item['unresolvedDownloads'], [
                {'key': 'root', 'reference': '/archivio.pdf'},
                {'key': 'remote', 'reference': '//example.test/a'}])
            audit = root/'research/demo-20261214/fetch-audit.json'
            audit.parent.mkdir(parents=True)
            audit.write_bytes(b'{')
            self.assertEqual([m['id'] for _, _, m in INVENTORY.registered_manifests(root)], ['demo'])
            with self.assertRaisesRegex(ValueError, 'research/demo-20261214/fetch-audit.json'):
                INVENTORY.inventory(root)
            audit.write_bytes(b'{"https://example.test/a":{"status":403},"https://example.test/a":{"status":200}}')
            with self.assertRaisesRegex(ValueError, 'fetch-audit.json: Duplicate key: .*example.test/a'):
                INVENTORY.inventory(root)
            for number in (b'NaN', b'1e400'):
                audit.write_bytes(b'{"url":"https://example.test/a","status":' + number + b'}')
                with self.assertRaisesRegex(ValueError, 'fetch-audit.json: Non-finite'):
                    INVENTORY.inventory(root)
            for value in (None, []):
                with self.subTest(downloads=value):
                    (root/'sources.json').write_text(json.dumps({'downloads': value}), encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, 'sources.json: downloads'):
                        INVENTORY.inventory(root)

    def test_url_keys_fallback_and_malformed_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root/'expansions.json').write_text('[{"manifest":"set.json"}]', encoding='utf-8')
            (root/'set.json').write_text('{"id":"demo","datasets":{"sources":"sources.json"}}', encoding='utf-8')
            sources = {
                'url': 'https://example.test/first', 'status': 'failed',
                'fallback': {'url': 'https://example.test/second', 'retrieved': '2026-12-14'},
                'audit': {'https://example.test/a~b': {'status': 200}},
                'downloads': {'broken': {'url': 'https://[x'}},
                'also': ['https://example.test/second'],
                'links': [' https://example.test/a'],
            }
            (root/'sources.json').write_text(json.dumps(sources), encoding='utf-8')
            item = INVENTORY.inventory(root)['sets'][0]
            rows = {r['url']: r for r in item['sources']}
            saved = rows['https://example.test/a~b']['occurrences'][0]
            self.assertEqual(saved['pointer'], '/audit/https:~1~1example.test~1a~0b')
            self.assertEqual(saved['recordedMetadata'], {'status': 200})
            self.assertEqual(saved['location'], 'key')
            fallback = rows['https://example.test/second']['occurrences']
            self.assertEqual(len(fallback), 2)
            self.assertEqual(fallback[0]['recordedMetadata'], {'retrieved': '2026-12-14'})
            self.assertEqual(fallback[0]['metadataPointer'], '/fallback')
            self.assertEqual(fallback[1]['recordedMetadata'], {})
            self.assertTrue(rows['https://[x']['parseError'])
            self.assertTrue(rows[' https://example.test/a']['parseError'])
            self.assertFalse(item['localDownloads'])

    def test_prefix_sets_do_not_share_research_sources(self):
        with tempfile.TemporaryDirectory(prefix='mtg-source-ownership-') as temporary:
            root=Path(temporary)
            entries=[]
            for slug in ('foundations','foundations-jumpstart'):
                folder=root/'expansions'/slug;folder.mkdir(parents=True)
                manifest=folder/'expansion.json'
                manifest.write_text(json.dumps({'id':slug,'datasets':{'sources':'sources.json'}}),encoding='utf-8')
                (folder/'sources.json').write_text('{}',encoding='utf-8')
                entries.append({'manifest':manifest.relative_to(root).as_posix()})
                research=root/'research'/(slug+'-20270101-audit');research.mkdir(parents=True)
                (research/'source-audit.json').write_text(json.dumps({'url':'https://example.test/'+slug}),encoding='utf-8')
            (root/'expansions.json').write_text(json.dumps(entries),encoding='utf-8')
            result=INVENTORY.inventory(root)['sets']
            for item in result:
                self.assertEqual([row['url'] for row in item['sources']],['https://example.test/'+item['id']])
                self.assertEqual(len(item['researchFiles']),1)

    def test_date_suffixes_and_numeric_registered_slug_are_unambiguous(self):
        slugs=['foundations','foundations-20270101']
        self.assertIsNone(INVENTORY.research_owner('foundations-20270101-20270202',['foundations']))
        self.assertEqual(INVENTORY.research_owner('foundations-20270101-audit',slugs),'foundations')
        self.assertEqual(INVENTORY.research_owner('foundations-20270101-20270202',slugs),'foundations-20270101')
        self.assertIsNone(INVENTORY.research_owner('foundations-jumpstart-20270101',slugs))

    def test_longest_matching_slug_wins_regardless_of_registry_order(self):
        product = 'demo-20261214-audit'
        folder = product + '-20261215'
        self.assertEqual(INVENTORY.research_owner(folder, ['demo']), 'demo')
        for slugs in (['demo', product], [product, 'demo']):
            self.assertEqual(INVENTORY.research_owner(folder, slugs), product)


if __name__=='__main__':
    unittest.main()
