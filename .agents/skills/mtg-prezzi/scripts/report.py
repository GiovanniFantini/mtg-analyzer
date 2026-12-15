"""Read the same dated Cardmarket observations and reference printings as prices.html."""
import argparse
import json
from pathlib import Path
from statistics import mean, median
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from market_prices import MARKET, identity, read, validate


def summarize(rows, current, previous, column):
    today, common, before = [], [], []
    for pid in rows:
        key = str(pid)
        if key not in current or current[key][column] is None:
            continue
        value = current[key][column]
        today.append(value)
        if key in previous and previous[key][column] is not None:
            common.append(value)
            before.append(previous[key][column])
    previous_count = sum(str(pid) in previous and previous[str(pid)][column] is not None for pid in rows)
    return dict(total=len(rows), quoted=len(today), previousQuoted=previous_count if previous else None,
                mean=mean(today) if today else None,
                median=median(today) if today else None, common=len(common),
                previousMeanCommon=mean(before) if before else None,
                meanCommon=mean(common) if common else None,
                changePct=100*(sum(common)/sum(before)-1) if sum(before)>0 else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--set', dest='codes', nargs='+', type=str.upper)
    parser.add_argument('--card', help='Parte del nome nel catalogo')
    parser.add_argument('--days', type=int, choices=[1,7,30], default=30)
    parser.add_argument('--foil', action='store_true')
    paths = {p.stem:p for p in sorted(MARKET.glob('????-??-??.json'))}
    if not paths:
        parser.error('Nessuna rilevazione nel repository')
    parser.add_argument('--date', choices=paths, default=max(paths))
    parser.add_argument('--compare', choices=paths)
    args = parser.parse_args()
    prior = args.compare or max((d for d in paths if d < args.date), default=None)
    if prior and prior >= args.date:
        parser.error('La data di confronto deve precedere quella selezionata')
    def day(date):
        data = read(paths[date])
        validate(data)
        if data['date'] != date:
            parser.error('Nome file e data della guida discordanti')
        return data
    now = day(args.date)
    old = day(prior) if prior else None
    field = f'avg{args.days}' + ('-foil' if args.foil else '')
    column = now['fields'].index(field)
    links = read(MARKET/'products.json')['products']
    results = []
    codes = set()
    for entry in read(ROOT/'expansions.json'):
        path = ROOT/entry['manifest']
        manifest = read(path)
        code = manifest['code']
        codes.add(code)
        if args.codes and code not in args.codes:
            continue
        cards = read(path.parent/manifest['datasets']['cards'])['cards']
        ids, matched = [], []
        for card in cards:
            if card['set'] != code or card.get('digital'):
                continue
            if args.card and args.card.casefold() not in card['name'].casefold():
                continue
            pid = links.get(identity(card), [None])[0]
            if pid is not None and pid in ids:
                parser.error(f'Prodotto duplicato {code} {pid}')
            ids.append(pid)
            if args.card:
                matched.append(dict(name=card['name'], number=card['number'], product=pid,
                                    **summarize([pid], now['prices'], old['prices'] if old else {}, column)))
        if args.card and not matched:
            continue
        row = dict(code=code, name=manifest['name'], **summarize(
            ids, now['prices'], old['prices'] if old else {}, column))
        if args.card:
            row['cards'] = matched
        results.append(row)
    unknown = set(args.codes or []) - codes
    if unknown:
        parser.error('Codici sconosciuti: '+', '.join(sorted(unknown)))
    print(json.dumps(dict(date=args.date, retrieved=now['retrieved'], previous=prior,
                          field=field, finish='foil' if args.foil else 'any',
                          currency=now['currency'], filters=now['filters'],
                          source=now['sources'][0]['url'], sets=results),ensure_ascii=False))


if __name__ == '__main__':
    main()
