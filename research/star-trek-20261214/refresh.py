"""Refresh Star Trek from the normalized, dated Cardmarket and Scryfall capture."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'expansions/star-trek'
DATE = '2026-12-14'
GUIDE = '2026-12-12'
SNAPSHOT = 'research/star-trek-20261214/observations.json'
URL = 'https://downloads.s3.cardmarket.com/productCatalog/'
SOURCES = [
    dict(id='cardmarket-guide-20261212', publisher='Cardmarket', retrieved=DATE,
         published=GUIDE, url=URL+'priceGuide/price_guide_1.json', context='Price Guide EUR, low e low-foil'),
    dict(id='cardmarket-catalog-20261211', publisher='Cardmarket', retrieved=DATE,
         published='2026-12-11', url=URL+'productList/products_singles_1.json', context='Prodotti Magic'),
    *[dict(id='scryfall-'+code+'-20261214', publisher='Scryfall', retrieved=DATE,
           url='https://api.scryfall.com/cards/search?q=set%3A'+code+'&unique=prints&include_extras=true',
           context='Identità, numeri di stampa, legalità e ID Cardmarket, tutte le pagine.')
      for code in ('trk', 'sds')]
]


def read(path):
    return json.loads(path.read_bytes())


def save(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def capture(folder):
    """Inputs: both official JSON files and scry.json (concatenated Scryfall data arrays)."""
    files = [folder / n for n in ('price_guide_1.json', 'products_singles_1.json', 'scry.json')]
    guide, catalog, prints = map(read, files)
    assert guide['createdAt'].startswith(GUIDE) and catalog['createdAt'].startswith('2026-12-11')
    cards = {r['idProduct']: r for r in catalog['products']}
    prices = {r['idProduct']: r for r in guide['priceGuides']}
    assert len(cards) == len(catalog['products']) and len(prices) == len(guide['priceGuides'])
    rows = []
    for printing in prints:
        pid = printing['cardmarket_id']
        card = cards[pid]
        assert card['name'].replace('""', '"').replace('The Measure of Man', 'The Measure of a Man') == printing['name']
        assert card['idExpansion'] in ({6931} if printing['set']=='sds' else {6657, 6658, 6792})
        rows.append(dict(printingId=printing['id'], oracleId=printing['oracle_id'], set=printing['set'],
                         collectorNumber=printing['collector_number'], name=card['name'],
                         expansion=card['idExpansion'], legalities=printing['legalities'], guide=prices[pid]))
    assert len({r['guide']['idProduct'] for r in rows}) == len(rows) == 616
    assert not (HERE/'observations.json').exists()
    save(HERE/'observations.json', dict(retrieved=DATE, createdAt=guide['createdAt'],
         catalogCreatedAt=catalog['createdAt'], sources=SOURCES,
         sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}, cards=rows))


def limited(docs):
    import sys
    sys.path.insert(0,str(HERE.parents[1]))
    from import_untapped_pick_order import normalize
    from import_untapped_statistics import METRICS
    from statistics_data import validate_external_statistics
    catalog=docs['cards']['cards']
    names={c['name']:c for c in catalog if not c['basic']}
    def canonical(name):
        return name.replace('All Good Things . . .','All Good Things...')
    def capture(kind):
        raw=(HERE/('untapped-'+kind+'-dom.json')).read_bytes()
        return json.loads(raw), hashlib.sha256(raw).hexdigest()
    stats=docs['statistics']
    sources=docs['sources']
    availability=stats['researchAvailability']
    note='Untapped, ultimo evento Arena. Premier Draft da Bronze a Platinum e Sealed non classificato. I volumi indicati non sono denominatori GIH verificati. Traditional Draft 17Lands ha campioni distinti per carta. Le WR early access restano escluse.'
    availability.update(date=DATE, usableObservedWinRates=True,untappedPickOrder='eligible',
                        reason=note,catalogNotice=note,
                        publicDatasetCheck=dict(date=DATE,provider='17Lands',
                        snapshot='research/star-trek-20261214/17lands/coverage.json',
                        matchedSnapshot='research/star-trek-20261214/17lands-matched/coverage.json',
                        available=['TradDraft'],http404=['PremierDraft','QuickDraft','Sealed']))
    for kind,file in [('draft','card-data'),('sealed','sealed')]:
        data,sha=capture(file)
        definitions={k:v for k,v in METRICS.items() if k!='avgLastOffered' or kind=='draft'}
        assert data['headers']==['Card']+[m['label'] for m in definitions.values()]
        assert data['filters']['event'] in data['filterEvidence'] and 'Latest Event' in data['filterEvidence']
        rows=[]
        for row in data['rows']:
            c=names[canonical(row['name'])]
            values,display,margins={},{},{}
            for (key,definition),cell in zip(definitions.items(),row['cells'][1:],strict=True):
                assert cell['locked']==(definition['status']=='locked')
                raw=cell['text']
                display[key]=raw
                if cell.get('margin'):
                    margins[key]=cell['margin']
                values[key]=None if cell['locked'] or raw in ('','–','-') else (int(raw.replace(',','')) if key=='games' else float(raw.rstrip('%')))
            assert values['includedWinRate'] in (0,None)
            rows.append(dict(catalogId=c['id'],name=c['name'],sourceName=row['name'],
                sourceUrl='https://mtga.untapped.gg'+row['url'], metrics=values,display=display,confidenceMarginsDisplay=margins))
        assert len({r['catalogId'] for r in rows})==len(rows)==len(names)
        rates=sum(r['metrics']['inHandWinRate'] is not None for r in rows)
        coverage=dict(catalogCards=len(catalog),observedCards=len(rows),cardsWithInHandWinRate=rates,
                      missingCards=[dict(catalogId=c['id'],name=c['name'],reason='not_listed_by_source') for c in catalog if c['basic']])
        snapshot=dict(schemaVersion=1,provider='Untapped.gg',url=data['url'],retrieved=DATE,filters=data['filters'],
            sourceUpdatedLabel=data['updatedLabel'],totalMatchesDisplay=data['totalMatchesDisplay'],
            totalMatchesApproximate=int(data['totalMatchesDisplay'].replace(',','')),rateUnit='percent',
            countsPrecision='source_display_rounded',inputSha256=sha,metrics=definitions,
            limitations=['Le date del filtro Latest Event non sono esposte. Games non è il denominatore verificato della WR in mano.',
                         'Included WR nulla o sempre zero, esclusa. Le celle Premium restano mancanti. I margini al 95% sono in punti percentuali.'],
            coverage=coverage,cards=rows,assessmentEligibility=dict(status='eligible',assessed=DATE,
            reason='Evento pubblico successivo al lancio. Tutte le carte non base osservate, margini per carta e dati mancanti conservati.'))
        stats[kind]['externalSources']['untapped']=snapshot
        sources.setdefault('externalStatistics',{})[kind+'Untapped']={k:v for k,v in snapshot.items() if k!='cards'}
        availability[kind+'WinRates']=dict(status='available',observed=len(rows),withWinRate=rates)
    validate_external_statistics(stats,catalog)
    data,sha=capture('pick-order')
    for group in data['groups']:
        for row in group['cards']:
            row['name']=canonical(row['name'])
    pick=normalize(data,catalog,sha)
    assert len(pick['cards'])==len(names)
    ratings=docs['ratings']['cards']
    for row in pick['cards']:
        ratings[row['catalogId']]['untappedPickOrder']=dict(retrieved=DATE,filters=pick['filters'],
            **{k:row[k] for k in ('tier','tierOrder','status','url')})
    sources['externalRankings']['untappedPickOrder']={k:v for k,v in pick.items() if k!='cards'}
    guides=docs['guides']['fragments']
    guides['set.copy-0']='STAR TREK / 14 DICEMBRE 2026'
    guides['draft.examples']=guides['draft.examples'].replace(
        'Le recensioni Draft sono disponibili; mancano risultati Limited osservati.',
        'Nel catalogo puoi confrontare le recensioni con le WR di Premier Draft e Traditional Draft.')
    for key in ('analysis.panel-1','method.panel-0'):
        import re
        guides[key]=re.sub(r'<p>Le WR e i tier Untapped del solo early access.*?</p>', '<p>'+note+'</p>',guides[key]).replace('9 novembre</h2>','14 dicembre</h2>')
    guides['method.panel-1']=guides['method.panel-1'].replace('WR Draft e Sealed: assenti. I file 17Lands non erano accessibili il 14 dicembre.',note)
    docs['expansion']['description']='Carte TRK e Stardates con WR Draft e Sealed, tier Untapped, recensioni e prezzi Cardmarket.'
    sources['research']['coverage']['observedWinRates']=availability['draftWinRates']['withWinRate']


def integrate(base):
    docs = {name:read(base/(name+'.json')) for name in
            ('cards','printings','prices','sources','statistics','guides','expansion','ratings')}
    rows = read(HERE/'observations.json')['cards']
    by_print = {r['printingId']:r for r in rows}
    by_number = {(r['set'].upper(),r['collectorNumber']):r for r in rows}
    assert len(by_print)==len(by_number)==len(docs['printings']['cards'])==616
    for p in docs['printings']['cards']:
        r = by_print[p['id']]
        assert p['oracleId']==r['oracleId'] and p['number']==r['collectorNumber']
        p['legalities']=r['legalities']
    docs['printings']['legalityDate']=docs['cards']['legalityDate']=DATE
    for c in docs['cards']['cards']:
        r = by_number[c['set'],c['number']]
        assert c['oracleId']==r['oracleId']
        c.update(legalities=r['legalities'],legalitiesRetrieved=DATE)
        p = c['prospects']
        for name, fmt in p['formats'].items():
            if name in c['legalities']:
                fmt['legality']=c['legalities'][name]
                if 'legalityDate' in fmt:
                    fmt['legalityDate']=DATE
                if 'tournamentIndex' in fmt:
                    fmt['tournamentIndex']['legalityDate']=DATE
        previous = p['price'].get('priorObservation',p['price'])
        assert not previous.get('date') or previous['date']<GUIDE
        g = r['guide']
        assert g['low']>0 and g['low-foil']>0
        p['price'] = dict(date=GUIDE, retrieved=DATE, currency='EUR', source='cardmarket',
            sourceId=SOURCES[0]['id'], sourceLabel='Cardmarket', metric='Price Guide low / low-foil',
            metricLabel='Minimo Cardmarket (low)', printingId=r['printingId'], set=r['set'],
            number=r['collectorNumber'], idProduct=g['idProduct'],
            url='https://www.cardmarket.com/en/Magic/Products?idProduct='+str(g['idProduct']),
            finishFilter='any', nonfoil=None, foil=g['low-foil'], variants=[],
            comparison=dict(date=previous.get('date'), samePrinting=None, nonfoil=None,
                            changePct=None, status='missing_reference',
                            note='Il From delle rilevazioni precedenti è distinto dal low del listino.'),
            methodNote='Price Guide in euro. Low è il minimo senza filtro di finitura, low-foil quello foil. Nessun filtro aggiunto per lingua, condizioni o paese del venditore. Spedizione esclusa.',
            outlook=dict(kind='scenario_condizionale', confidence='bassa', targetPrice=None, probabilityOfRise=None,
                         thesis='I minimi indicano prezzi richiesti. Il listino non misura la probabilità di vendita.'),
            sourceReading=dict(collectorNumber=r['collectorNumber'], **g),
            marketMetrics=dict(finishFilter='any',trend=g['trend'],average1=g['avg1'],
                               average7=g['avg7'],average30=g['avg30']),
            priorObservation=previous, **{'from':g['low']})
        for item in SOURCES:
            if item['id'] not in p['sources'] and (item['publisher']=='Cardmarket' or r['set'] in item['id']):
                p['sources'].append(item['id'])
    registry = docs['sources']['research']
    for item in SOURCES:
        if item['id'] not in {x['id'] for x in registry['sources']}:
            registry['sources'].append(item)
    registry['coverage'].update(primaryCardmarketMinima=341, priceObservationDate=GUIDE)
    prices=docs['prices']
    prices['missing']=['Mancano minimi non foil separati e frequenze fisiche esatte per il calcolo del box.']
    previous=prices['references'].get('previousSnapshot',prices['references'])
    prices['references']=dict(date=GUIDE,retrieved=DATE,source='Cardmarket',currency='EUR',
        metric='Price Guide low / low-foil',finishFilter='any',catalogCards=341,cardsWithFrom=341,
        nonfoilCoverage=0,foilCoverage=341,snapshot=SNAPSHOT,previousSnapshot=previous,
        printings=616,printingsWithLow=614,printingsWithFoil=614,extraProductsObserved=275,
        unmatchedProducts=0,missingProductIds=[r['guide']['idProduct'] for r in rows if not r['guide'].get('low')],
        limitations=['Il campo from riporta low, senza filtro di finitura. Il minimo foil è low-foil.',
                     'Filtri per lingua, paese e condizione non applicati. Spedizione esclusa.'])
    docs['expansion'].update(status='released',date='14 dicembre 2026')
    limited(docs)
    f=docs['guides']['fragments']
    f['set.hero']=f['set.hero'].replace('Set in prerelease','Disponibile dal 13 novembre 2026').replace('<p>Prerelease dal 6 novembre. Uscita il 13 novembre.</p>','')
    f['analysis.panel-0']=f['analysis.panel-0'].replace('201 minimi Cardmarket senza filtro di finitura','614 minimi Cardmarket su 616 stampe, con valori foil separati')
    f['analysis.panel-1']=f['analysis.panel-1'].replace('Conoscenza del set: 9 novembre','Conoscenza del set: 14 dicembre').replace('Arena apre il 10 novembre.','').replace('Prezzi Cardmarket conservati al 27 ottobre.', 'Listino Cardmarket del 12 dicembre per tutte le 341 identità.')
    f['method.panel-1']=f['method.panel-1'].replace('Le carte nuove non hanno ancora risultati agonistici dopo l’uscita.', 'I file 17Lands non erano accessibili il 14 dicembre.').replace('201 minimi From, rilevati il 27 ottobre, senza copertura completa delle finiture.', '341 minimi low e 341 minimi foil dal listino del 12 dicembre. I 201 minimi From rilevati il 27 ottobre restano nello storico.')
    f['discovery.copy-1']='Legalità Scryfall al 14 dicembre. Le date dei campioni sono indicate per formato.'
    for name,doc in docs.items():
        save(base/(name+'.json'),doc)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--capture',type=Path)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if args.capture:
        capture(args.capture)
    if args.apply:
        integrate(BASE)
