"""Run from repository root after capture.py. Add --apply to update the two catalogs."""
import json
import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path.cwd()))
import tournament_index as ti
import integrate_tournament_prospects as ip

ROOT = Path(__file__).parent
SLUGS = ('reality-fracture', 'star-trek')
ti.START, ti.MID, END = '2026-12-01', '2026-12-08', '2026-12-14'
ip.SOURCE = 'official-tournament-corpus-20261214'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def load_events():
    records = [read(p) for p in sorted((ROOT/'events').glob('*.json'))]
    inventory = read(ROOT/'inventory.json')
    assert {r['url'] for r in records} == {'https://www.mtgo.com'+u for u in inventory['links']}
    missing = [r for r in records if 'decks' not in r]
    recent = ti.merge_events(records)
    assert all(ti.START <= e['date'] <= END and e['decks'] for e in recent)
    assert {e['format'] for e in recent} == set(ti.FORMATS)
    history = [read(p) for p in sorted((ROOT.parent/'tournament-prospects-20261028/events').glob('*.json'))]
    worlds = read(ROOT.parent/'worlds-20261116/event.json')
    worlds['pages'] = worlds['sourceUrls']
    return ti.prepare_events(ti.merge_events(history)+[worlds]+recent), missing


def refresh_discovery(discovery, cards, candidates, metadata):
    selected = set()
    for f in ti.FORMATS:
        ranked = sorted((c for c in candidates.values() if f in c['tournamentIndices']),
                        key=lambda c: (-c['tournamentIndices'][f]['score'], c['name']))
        selected.update(c['name'] for c in ranked[:20])
    editorial = [e for e in discovery['cards'] if not ip.is_tournament_generated(e) or e.get('editorialDate')]
    ip.refresh_editorial_indices(editorial, cards)
    for entry in editorial:
        selected.discard(entry['name'])
        if entry.get('line','').endswith(' Gli altri formati mantengono i campioni precedenti.'):
            entry['line'] = entry['line'].removesuffix(' Gli altri formati mantengono i campioni precedenti.')
    rows = editorial+[candidates[n] for n in sorted(selected)]
    prices = {c['name']: c['prospects']['price'] for c in cards}
    for entry in rows:
        price = prices.get(entry['name'])
        if price and price.get('from') is not None:
            entry['priceReference'] = {k: price[k] for k in ('date','source','url','currency','metric','metricLabel','from',
                'nonfoil','foil','comparison','printingId','productId','idProduct') if k in price}
            if 'editorialDate' not in entry:
                entry['priceProspect'] = price['outlook']
    discovery.update(date=END, cards=rows, tournamentResearch=metadata)


def update(root, cards_doc, events, aliases, releases, metadata):
    cards = cards_doc['cards']
    discovery, sources = [read(root/file) for file in ('discovery.json','sources.json')]
    counts = {f: Counter() for f in ti.FORMATS}
    candidates = {}
    for card in cards:
        key = card.get('oracleId') or ti.name_key(card['name'])
        p = card['prospects']
        if ip.SOURCE not in p['sources']:
            p['sources'].append(ip.SOURCE)
        p['tournamentDate'] = END
        for f in ti.FORMATS:
            row = p['formats'][f]
            old = row['tournamentIndex']
            idx = ti.calculate_index(card, f, events, releases[key], as_of=END, aliases=aliases[key])
            previous = old.get('previousAcquisitions', []).copy()
            if old['date'] != END:
                previous.append({k: old[k] for k in ('date','sample','score','observed')})
            idx['previousAcquisitions'] = previous
            row['tournamentIndex'] = idx
            counts[f][idx['reason'] or idx['status']] += 1
        p['tournamentLevel'] = ti.signal_level(p['formats'][f]['tournamentIndex'] for f in ti.FORMATS)
        entry = ip.candidate(card)
        if entry:
            candidates[card['name']] = entry
            p['limitations'] = [s for s in p.get('limitations',[]) if s != 'Non sono stati verificati risultati di torneo Constructed per questa carta.']
    ti.validate_card_indices(cards)
    refresh_discovery(discovery, cards, candidates, metadata)
    registry = sources['research']['sources']
    registry[:] = [s for s in registry if s.get('id') != ip.SOURCE]
    registry.append(dict(id=ip.SOURCE, publisher='Magic Online / Wizards of the Coast', kind='official-tournament-decklists',
                         url=read(ROOT/'inventory.json')['index'], retrieved=END, method=ti.METHOD,
                         period=dict(start=ti.START,end=END), events=metadata['events'], coverage=metadata['note']))
    cards_doc['tournamentResearchDate'] = END
    if '--apply' in sys.argv:
        for name,doc in [('cards',cards_doc),('discovery',discovery),('sources',sources)]:
            write(root/(name+'.json'),doc)
    return counts


if __name__ == '__main__':
    events, missing = load_events()
    recent = [e for e in events if e['date'] >= ti.START]
    note = (f"MTGO, 1-14 dicembre 2026. Challenge e qualificazioni con liste pubblicate, leghe escluse. "
            f"{len(recent)} eventi acquisiti, {len(missing)} pagine senza liste utilizzabili. "
            "I tornei precedenti, inclusi i Mondiali, sono nello storico.")
    metadata = dict(method=ti.METHOD, start=ti.START, end=END, note=note,
                    trendPeriods=dict(previous=dict(start=ti.START,end='2026-12-07'), recent=dict(start=ti.MID,end=END)),
                    events=[ip.event_meta(e) for e in events], missingSourcePages=len(missing))
    docs = {}
    releases = {}
    for item in read(Path('expansions.json')):
        root = Path(item['manifest']).parent
        docs[root] = read(root/'cards.json')
        for c in docs[root]['cards']:
            k = c.get('oracleId') or ti.name_key(c['name'])
            releases[k] = min(releases.get(k,'9999-12-31'), c.get('releasedAt') or '9999-12-31')
    aliases = ip.shared_aliases(c for doc in docs.values() for c in doc['cards'])
    report = dict(date=END, unavailable=missing, formats={}, sets={})
    for f in ti.FORMATS:
        cohort = [e for e in recent if e['format']==f]
        report['formats'][f] = dict(events=len(cohort), decks=sum(len(e['decks']) for e in cohort))
    for root,doc in docs.items():
        if root.name in SLUGS:
            report['sets'][root.name] = update(root,doc,events,aliases,releases,metadata)
    print(report['formats'], report['sets'])
    if '--apply' in sys.argv:
        write(ROOT/'coverage.json',report)
