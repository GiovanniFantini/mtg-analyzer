"""Offline cross-check of the two published catalogs against the dated observations."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(slug):
    sample = read(HERE / 'coverage.json')['formats']
    path = HERE.parent / (slug+'-20261214')
    if slug == 'star-trek':
        guide = {r['printingId']: r['guide'] for r in read(path/'observations.json')['cards']}
    else:
        guide = {r['scryfall']['id']: r['price'] for r in read(path/'cardmarket.json')['rows']}
    data = HERE.parents[1] / 'dist' / 'sets' / slug / 'data'
    cards = read(data/'cards.json')['cards']
    catalog = {c['name']: c for c in cards}
    assert len(catalog) == len(cards)
    for card in cards:
        profile = card['prospects']
        price = profile['price']
        row = guide[price['printingId']]
        assert price['date'] == '2026-12-12' and price['nonfoil'] is None
        assert price['from'] == row['low'] and price['foil'] == row['low-foil']
        assert price['marketMetrics']['trend'] == row['trend']
        for days in ('1','7','30'):
            assert price['marketMetrics']['average'+days] == row['avg'+days]
        for fmt, counts in sample.items():
            idx = profile['formats'][fmt]['tournamentIndex']
            assert idx['date'] == '2026-12-14'
            assert idx['legality'] == card['legalities'][fmt]
            assert all(idx['sample'][k] == v for k,v in counts.items())
            if idx['score'] is not None:
                assert idx['score'] == round(100*idx['observed']['withCard']/counts['decks'],4)
    for entry in read(data/'discovery.json')['cards']:
        if entry['name'] not in catalog:
            assert not entry.get('tournamentIndices')
            continue
        profile = catalog[entry['name']]['prospects']
        for fmt, idx in entry['tournamentIndices'].items():
            assert idx == profile['formats'][fmt]['tournamentIndex']
        assert entry['priceReference']['from'] == profile['price']['from']
    stats = read(data/'statistics.json')
    for kind in ('draft','sealed'):
        for provider,snapshot in stats[kind]['externalSources'].items():
            assert snapshot['retrieved'] == '2026-12-14'
            assert len({c['catalogId'] for c in snapshot['cards']}) == len(snapshot['cards'])
            if provider.startswith('17lands-public'):
                assert not snapshot['coverage']['unmatchedSourceNames']
                for entry in snapshot['cards']:
                    m = entry['metrics']
                    assert m['inHandWinRate'] == (100*m['wins']/m['games'] if m['games'] else None)
    print(slug,len(cards),'OK')


if __name__ == '__main__':
    for slug in ('reality-fracture','star-trek'):
        audit(slug)
