"""Cardmarket price observations. Network access only in the explicit refresh command."""
import argparse
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
MARKET = ROOT / 'market'
BASE = 'https://downloads.s3.cardmarket.com/productCatalog/'
GUIDE = BASE + 'priceGuide/price_guide_1.json'
CATALOG = BASE + 'productList/products_singles_1.json'
FIELDS = ['avg1', 'avg7', 'avg30', 'avg1-foil', 'avg7-foil', 'avg30-foil']
FILTERS = dict(finish=['any','foil'], language='any', condition='any',
               sellerCountry='any', shippingIncluded=False)


def read(path):
    return json.loads(path.read_bytes())


def identity(card):
    match = re.search(r'/([a-f0-9-]{36})\.jpg', card.get('image') or '')
    return match[1] if match else card['id']


def source(url, directory):
    if directory:
        raw = (directory / url.split('/')[-1]).read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            raw = response.read()
    data = json.loads(raw)
    dt.datetime.fromisoformat(data['createdAt'])
    return data, dict(url=url, createdAt=data['createdAt'], sha256=hashlib.sha256(raw).hexdigest())


def validate(day):
    if (day['version'] != 1 or day['fields'] != FIELDS or day['currency'] != 'EUR'
            or day.get('filters') != FILTERS or day['filters']['shippingIncluded'] is not False):
        raise ValueError('Metodo non riconosciuto')
    if [s['url'] for s in day['sources']] != [GUIDE, CATALOG]:
        raise ValueError('Fonti diverse da Cardmarket')
    if day['date'] != dt.datetime.fromisoformat(day['sources'][0]['createdAt']).date().isoformat():
        raise ValueError('Data della guida incoerente')
    if not day['prices']:
        raise ValueError('Guida vuota')
    for key, values in day['prices'].items():
        if not str(key).isdecimal() or not isinstance(values, list) or len(values) != len(FIELDS) or any(
                n is not None and (type(n) not in (int, float) or not math.isfinite(n) or n < 0)
                for n in values):
            raise ValueError(f'Prezzi non validi per {key}')
    if not any(n is not None for values in day['prices'].values() for n in values):
        raise ValueError('Guida senza quotazioni')


def indexed(rows, ids):
    result = {}
    for row in rows:
        pid = row['idProduct']
        if type(row['idCategory']) is not int or type(pid) is not int or row['idCategory'] != 1 or pid not in ids:
            continue
        if pid in result:
            raise ValueError(f'Prodotto duplicato {pid}')
        result[pid] = row
    return result


def check_coverage(rows, reference, ids):
    """Keep 95% of the matched products and of each previously quoted cohort."""
    if len(rows) < .95 * len(ids):
        raise ValueError('Guida incompleta. Storico preservato.')
    for i, field in enumerate(FIELDS):
        quoted = [k for k, values in reference.items() if k in ids and values[i] is not None]
        if sum(k in rows and rows[k][i] is not None for k in quoted) < .95 * len(quoted):
            raise ValueError(f'Copertura calata di oltre il 5% per {field}. Storico preservato.')


def refresh(directory=None):
    # Reserve the archive before reading its state. A concurrent importer must
    # never validate against a stale baseline or replace a competing snapshot.
    lock = MARKET / '.refresh.lock'
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as exc:
        raise ValueError('Archivio occupato. Verificare che non sia già in corso un aggiornamento.') from exc
    try:
        _refresh(directory)
    finally:
        lock.unlink()


def _refresh(directory):
    guide, meta = source(GUIDE, directory)
    date = dt.datetime.fromisoformat(meta['createdAt']).date().isoformat()
    if date > dt.date.today().isoformat():
        raise ValueError('Guida con data futura')
    dest = MARKET / (date + '.json')
    if dest.exists():
        existing = read(dest)
        validate(existing)
        if existing['sources'][0]['sha256'] != meta['sha256']:
            raise ValueError('Guida modificata a parità di data. Verificare prima di sostituire lo storico.')
        print('Rilevazione già presente', date)
        return
    catalog, catalog_meta = source(CATALOG, directory)
    links = read(MARKET / 'products.json')['products'].values()
    ids = {link[0] for link in links}
    products = indexed(catalog['products'], ids)
    prices = indexed(guide['priceGuides'], ids)
    rows = {}
    for pid, expansion, name in links:
        product = products.get(pid)
        if not product or (product['idExpansion'], product['name']) != (expansion, name):
            continue
        if pid in prices:
            rows[str(pid)] = [prices[pid][field] for field in FIELDS]
    day = dict(version=1, date=date, retrieved=dt.date.today().isoformat(), currency='EUR',
               fields=FIELDS, sources=[meta, catalog_meta], prices=rows,
               filters=FILTERS)
    validate(day)
    previous = sorted(MARKET.glob('????-??-??.json'))
    if previous and dest < previous[-1]:
        raise ValueError('Guida arretrata. Storico preservato.')
    reference = {}
    if previous:
        last = read(previous[-1])
        validate(last)
        reference = last['prices']
    check_coverage(rows, reference, {str(pid) for pid in ids})
    temp = dest.with_suffix('.tmp')
    temp.write_text(json.dumps(day, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf8')
    temp.replace(dest)
    print(date, len(rows), 'prodotti Cardmarket')


def publish(loaded, dist):
    """Emit one small current view and lazy historical files for offline builds."""
    links = read(MARKET / 'products.json')['products']
    days = []
    out = dist / 'market'
    out.mkdir(exist_ok=True)
    for path in sorted(MARKET.glob('????-??-??.json')):
        day = read(path)
        validate(day)
        if day['date'] != path.stem:
            raise ValueError('Nome della rilevazione non coerente')
        days.append(day['date'])
        (out / path.name).write_bytes(path.read_bytes())
    sets = []
    for expansion in loaded:
        m = expansion.manifest
        cards, used = [], set()
        for c in expansion.data['cards']['cards']:
            if c['set'] != m['code'] or c.get('digital'):
                continue
            pid = links.get(identity(c), [None])[0]
            if pid is not None:
                if pid in used:
                    raise ValueError(f'Prodotto duplicato {pid}')
                used.add(pid)
            cards.append([c['name'], c.get('image'), pid, c.get('rarity'), c.get('number')])
        sets.append(dict(code=m['code'], name=m['name'], cards=cards))
    (out / 'index.json').write_text(json.dumps(dict(days=days, sets=sets),ensure_ascii=False),encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, help='Copia locale dei due file ufficiali Cardmarket')
    refresh(parser.parse_args().directory)
