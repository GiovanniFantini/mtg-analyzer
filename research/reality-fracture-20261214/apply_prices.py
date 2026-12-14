"""Apply the FRA snapshot offline to the 295 catalog identities."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
exp = here.parents[1] / 'expansions/reality-fracture'
source = 'cardmarket-guide-20261212'
date = '2026-12-12'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


capture = read(here/'cardmarket.json')
rows = {r['scryfall']['id']:r for r in capture['rows']}
assert len(rows) == len(set(r['product']['idProduct'] for r in rows.values())) == 471
doc = read(exp/'cards.json')
cards = doc['cards']
assert len(cards) == 295
for card in cards:
    profile = card['prospects']
    price = profile['price']
    row = rows[price['printingId']]
    identity, product, guide = row['scryfall'], row['product'], row['price']
    assert identity['cardmarket_id'] == product['idProduct'] == guide['idProduct']
    assert identity['name'] == card['full'] and identity['set'].upper() == card['set']
    assert identity['collector_number'] == str(card['number'])
    assert identity['oracle_id'] == card['oracleId']
    assert all(identity['legalities'][k] == card['legalities'][k] for k in ('standard','pioneer','modern','pauper'))
    card.update(legalities=identity['legalities'], legalitiesRetrieved=capture['retrieved'], legalitySource=identity['uri'])
    if price['sourceId'] == source:
        continue
    previous = {k:v for k,v in price.items() if k != 'historicalPriceReadings'}
    price.setdefault('historicalPriceReadings', []).append(previous)
    price.update(date=date, sourceId=source, sourceLabel='Cardmarket Price Guide',
                 metric='Price Guide low', metricLabel='Minimo Cardmarket (low)', finishFilter='any',
                 productId=product['idProduct'], productName=product['name'], collectorNumberVerified=True,
                 listingFrom=None, nonfoil=None, foil=guide['low-foil'], finishReadings={'nonfoil':None,'foil':None},
                 marketMetrics=dict(finishFilter='any',trend=guide['trend'],average1=guide['avg1'],
                                    average7=guide['avg7'],average30=guide['avg30']),
                 comparison=dict(date=previous['date'], samePrinting=None, nonfoil=None, changePct=None,
                                 status='missing_reference', note='Il precedente From proviene dal listino web. La guida prezzi usa una rilevazione diversa.'),
                 methodNote='Cardmarket Price Guide in euro. Low indica il minimo del prodotto, low-foil il minimo foil. Nessun filtro aggiunto per lingua, condizione o paese. Spedizione esclusa.',
                 coverageNote='Abbinamento tramite ID Cardmarket della stampa Scryfall. Nessuna quotazione specifica per copie italiane o non foil.')
    price['from'] = guide['low']
    price['outlook'] = dict(previous['outlook'], date=date, windowAssessment=None,
        marketAssessment=f"Minimo pubblicato da Cardmarket il 12 dicembre 2026 pari a {guide['low']:.2f} euro.".replace('.',',',1),
        thesis='Nei prossimi 3-12 mesi la tenuta del prezzo dipende dalla domanda di gioco, dalle nuove copie disponibili e da eventuali ristampe. Il minimo richiesto non misura il ricavo di una vendita.')
    profile['sources'] = sorted(set(profile['sources']) | {source})

by_name = {c['name']:c['prospects']['price'] for c in cards}
discovery = read(exp/'discovery.json')
for card in discovery['cards']:
    if card['name'] in by_name:
        price = by_name[card['name']]
        card['priceProspect'] = price['outlook']
        card['priceReference'] = {k:price[k] for k in ('date','source','url','currency','metric','metricLabel','from','nonfoil','foil','comparison','printingId','productId')}

prices = read(exp/'prices.json')
refs = prices['references']
base_foil = sum(p['foil'] is not None for p in by_name.values() if p['set']=='fra')
refs.update(date=date,metric='Cardmarket Price Guide low e low-foil. From storico per Commander.',
            baseFoilUpdated=base_foil,nonfoilCoverage=0,foilCoverage=sum(p['foil'] is not None for p in by_name.values()),
            coverageNote='285 carte FRA e 10 Special Guests aggiornate. Le 87 Commander mantengono lo storico del 22 ottobre.',
            missing='Prezzi specifici non foil e italiani, vendite realizzate e aggiornamento Commander.',
            priceGuideProducts=len(rows),priceGuideFoilProducts=sum(r['price']['low-foil'] is not None for r in rows.values()))
sources = read(exp/'sources.json')
research = sources['research']
research['priceCoverage'] = refs
research['sources'] = [s for s in research['sources'] if s['id'] != source] + [
    dict(id=source,publisher='Cardmarket',kind='price-guide',url=capture['sources'][1]['url'],
         retrieved=capture['retrieved'],published=date,status='retrieved',label='Cardmarket Price Guide del 12 dicembre',
         snapshot='research/reality-fracture-20261214/cardmarket.json',scope=refs['coverageNote'],inputs=capture['sources'])]
for name, data in [('cards',doc),('discovery',discovery),('prices',prices),('sources',sources)]:
    write(exp/(name+'.json'),data)
print(refs['foilCoverage'],base_foil)
