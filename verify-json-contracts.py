"""Optional offline check of every source document against JSON Schema 2020-12."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())

def verify():
    schemas = {p.name: read(p) for p in (ROOT/'schemas').glob('*.schema.json')}
    registry = Registry()
    for name, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        resource = Resource.from_contents(schema)
        registry = registry.with_resource(schema['$id'], resource).with_resource(name, resource)
    count = 0
    errors = []
    for filename, key in [('bot-defaults','bot-defaults'), ('atlas-ui','ui')]:
        doc = read(ROOT/'expansions'/(filename+'.json'))
        Draft202012Validator(schemas[key+'.schema.json'], registry=registry).validate(doc)
    for entry in read(ROOT/'expansions.json'):
        path = ROOT/entry['manifest']
        manifest = read(path)
        for key, filename in {'expansion': path.name, **manifest['datasets']}.items():
            schema = schemas.get(key+'.schema.json')
            if not schema:
                errors.append(f'{key}: schema mancante')
                continue
            doc = read(path.parent/filename)
            if isinstance(doc,dict) and '$schema' in doc:
                if (path.parent/doc['$schema']).resolve() != ROOT/'schemas'/(key+'.schema.json'):
                    errors.append(f"{manifest['code']}/{key}: riferimento schema non valido")
            validator = Draft202012Validator(schema, registry=registry)
            error = next(validator.iter_errors(doc), None)
            if error:
                errors.append(f"{manifest['code']}/{key} {error.json_path}: {error.message[:120]}")
            count += 1
    print(count, 'documenti controllati')
    if errors:
        raise SystemExit('\n'.join(errors))

if __name__ == '__main__':
    verify()
