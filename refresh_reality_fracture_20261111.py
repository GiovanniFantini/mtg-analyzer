"""Offline import of observed Cardmarket base listings, preserving older evidence."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXP = ROOT / 'expansions/reality-fracture'
OUT = ROOT / 'research/reality-fracture-20261111'
DATE = '2026-11-11'
SOURCE = 'cardmarket-browser-20261111'

# Browser: all 290 rows read. Every other row was observed at exactly EUR .02.
EXCEPTIONS = dict([
    ["Samut, Hazoret's Champion",1.1],['Samut, Tyrant of Naktamun',2],
    ['Jace, Reality Sculptor',.1],['Hall of Echoes',.79],['Verdant Kraken',.5],
    ['Gardenize',.09],["Lich's Relic",.3],['Germinate Recruits',.03],
    ['Sanctum Lurker',.1],['Roiling Canopy',.2],['Simulacrum Shaper',.8],
    ['Omnipresence',1.39],['Draconic Visitor',.9],['Curse-Marred Demon',.05],
    ['Darklight Phoenix',6],['Seasoned Cryomancer',5],['Kindred Judgment',.2],
    ['Flickering Hound',3],['Dark Matter Manipulator',3],['Vraska, Soul of Stone',.1],
    ['Geist of Saint Thalia',.39],['Lyra, Archangel of Dawn',.3],
    ['The Echoverse Fulcrum',1.45],['Sphinx of False Conclusions',.05],
    ['Tarmogoyf',.99],['Emrakul, the Exigent Doom',9.95],['Overwrite the Multiverse',.9],
    ["Theorist's Sanctum",.1],['Shipwreck Marsh',.49],['Rockfall Vale',.15],
    ['Overgrown Farmland',.3],['Haunted Ridge',.3],['Deserted Beach',.4],
    ['Karn, Argent Defender',.19],['Uldaros Theorix',1.35],['Kwia Vigorbloom',3.3],
    ['Ingris Stingerquill',4],['Denzilore Fatehold',1],['Avatar of Burgeoning Echoes',1.5],
    ['Aerid Konstrari',1.8],['Hexhaven Invigorator',15],
    ['Pompous Battlemage // Improvised Act',.69],["Jace's Machinations",.1],
    ['Return to the Light Realms',2.3],['Loyal Tutor',.5],['Garruk, Curse Breaker',2],
    ['Chandra, Torch of Defiance',.9],['Ajani Unrelenting',8],['Stingcaster Mage',4],
    ['Craterclaw Colossus',4.77],['Liliana the Repentant',.1],['Garruk, Veiled Butcher',1],
    ['Bloodline Recollector // Ancestral Craving',3],['Chandra, Chill of Compliance',5.9],
    ['The Theorist, Jace Beleren',34.5],['Liliana the Faultless',1.99],
    ['Ajani Resolute',7],['Enlightened Confidant',5],
])

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    OUT.mkdir(exist_ok=True)
    historical = read(ROOT/'research/reality-fracture-20261022/cardmarket-listings-20261022.json')
    rows = [copy.deepcopy(r) for r in historical['rows'] if '/Reality-Fracture/' in r['url']]
    assert len(rows) == 290 and len({r['url'] for r in rows}) == 290
    assert set(EXCEPTIONS) <= {r['name'] for r in rows}
    for row in rows:
        row['from'] = EXCEPTIONS.get(row['name'], .02)
        row['date'] = DATE
    snapshot = {'date':DATE,'source':'Cardmarket','sourceId':SOURCE,
        'url':'https://www.cardmarket.com/en/Magic/Spoilers/Reality-Fracture',
        'collection':'290 rendered browser DOM .card-body rows; exact .02 observations plus exceptions',
        'metric':'From EUR; finish any; no language, condition or seller-country filters; shipping excluded',
        'basePrintings':290,'rows':rows,
        'missing':['Variants','Separate nonfoil and foil','Special Guests','Italian NM offers'],
        'access':'Base listing and fees readable. Extras and product pages remained at Cloudflare security verification.'}
    write(OUT/'cardmarket-base.json',snapshot)
    write(ROOT/'ev-cardmarket-20261111.json',snapshot)
    by_url = {r['url']:r for r in rows}
    cards = read(EXP/'cards.json')
    original = copy.deepcopy(cards)
    backup = ROOT/'ev-cards-before-20261111.json'
    if not backup.exists():
        write(backup, original)
    previous_cards = {c['id']:c for c in read(backup)['cards']}
    assert previous_cards
    changes = []
    # Focused evidence, not a new exhaustive tournament-index extraction.
    focal = {
        'The Theorist, Jace Beleren':'Adozione documentata in Standard, Pioneer e Modern: sostiene una domanda di gioco, ma il minimo è sceso. Nei prossimi 3-12 mesi la tenuta richiede uso ripetuto e assorbimento delle nuove copie; nessun rialzo automatico.',
        'Seasoned Cryomancer':'Uso documentato in Standard, Pioneer e Modern. Nei prossimi 3-12 mesi è una candidata da seguire se resta in più archetipi; il calo del minimo mostra che adozione e rivalutazione non coincidono.',
        'Dark Matter Manipulator':'Uso ripetuto soprattutto in Modern e Legacy, documentato nelle liste pubblicate. Nei prossimi 3-12 mesi la domanda dipende dalla persistenza dei mazzi cimitero e dalle risposte del metagame; resta esposta a offerta e ristampe.',
        'Hexhaven Invigorator':'Nel riepilogo Pioneer letto figurano 8 liste su 386, un segnale circoscritto. Nei prossimi 3-12 mesi serve diffusione oltre le shell verdi osservate per sostenere la valutazione: non dedurre domanda ampia dal solo prezzo.',
    }
    for card in cards['cards']:
        p = card.get('prospects',{}); old = p.get('price',{})
        row = by_url.get(old.get('url'))
        if row is None:
            continue
        if old.get('sourceId') == SOURCE:
            old = previous_cards[card['id']]['prospects']['price']
        price = copy.deepcopy(old)
        current = row['from']; previous = old['from']
        delta = round((current/previous-1)*100,2) if previous else None
        price.update(date=DATE,sourceId=SOURCE)
        price.update({'from':current,'listingFrom':current,'nonfoil':None,'foil':None,
            'finishReadings':{'nonfoil':None,'foil':None},'marketMetrics':None,
            'collectorNumberVerified':False,
            'comparison':{'date':old['date'],'source':'Cardmarket','sourceId':old['sourceId'],
                'samePrinting':None,'sameProduct':True,'finishFilter':'any','metric':'from',
                'from':previous,'nonfoil':None,'changePct':delta,'status':'comparable',
                'note':'Stesso URL e minimo From generale; nessun filtro lingua o finitura. Non misura vendite realizzate.'},
            'coverageNote':'Aggiornati 290 prodotti base l’11 novembre. Varianti, foil, ospiti e offerte ITA non aggiornati; schede prodotto bloccate dalla verifica di sicurezza.',
            'historicalPriceReadings':[{k:old.get(k) for k in ['date','sourceId','url','from','nonfoil','foil','finishReadings','marketMetrics']}],
        })
        outlook = price['outlook']
        outlook['date'] = DATE
        outlook['marketAssessment'] = (f'Minimo Cardmarket {current:.2f} euro, variazione {delta:+.2f}% dal {old["date"]}. '
            + ('Supera la soglia personale di vendita di 0,10 euro. ' if current>.1 else 'Non supera la soglia personale di vendita di 0,10 euro. ')
            + 'Prezzo richiesto senza filtro ITA o finitura, prima di commissioni, materiali e tempo.')
        outlook['windowAssessment'] = None
        outlook['horizonsMonths'] = [3,12]
        outlook['thesis'] = focal.get(card['name'],
            'Scenario a 3-12 mesi: una rivalutazione richiede domanda di gioco persistente e capacità di assorbire nuove copie e possibili ristampe. Il movimento del minimo, da solo, non dimostra queste condizioni. Le prove di gioco precedenti conservano la propria data.')
        outlook['downsideRisks'] = [r for r in outlook.get('downsideRisks',[]) if not r.startswith(('Il riferimento è già salito:','Il minimo Cardmarket è già salito:'))]
        p['price'] = price
        p['sources'] = sorted(set(p['sources'])|{SOURCE})
        if card['name'] in focal:
            p['sources'] = sorted(set(p['sources'])|{'postboard-fra-20261111'})
        changes.append({'name':card['name'],'from':current,'previous':previous,'changePct':delta})
    assert len(changes)==285, len(changes)
    write(EXP/'cards.json',cards)
    discovery = read(EXP/'discovery.json')
    by_name = {c['name']:c for c in cards['cards']}
    for card in discovery['cards']:
        if card['name'] not in by_name:
            continue
        price = by_name[card['name']]['prospects']['price']
        card['priceProspect'] = price['outlook']
        card['priceReference'] = {k:price[k] for k in ['date','source','url','currency','metric','from','nonfoil','foil','comparison','printingId']}
    write(EXP/'discovery.json',discovery)
    prices = read(EXP/'prices.json')
    all_records = cards['cards'] + read(EXP/'prospects-commander-20261022.json')['cards']
    prices['references'].update({'date':DATE,'baseProductsUpdated':290,'baseIdentitiesUpdated':285,
        'catalogCoverage':295,'commanderCoverage':87,'historicalCatalogDate':'2026-10-22',
        'coverageNote':'285 identità FRA aggiornate; 10 SPG e 87 Commander conservano i prezzi del 22 ottobre. Finiture FRA correnti non rilevate.',
        'nonfoilCoverage':sum(c['prospects']['price']['nonfoil'] is not None for c in all_records),
        'foilCoverage':sum(c['prospects']['price']['foil'] is not None for c in all_records),
        'baseNonfoilUpdated':0,'baseFoilUpdated':0,
        'missing':'Varianti e finiture del box, prezzi ITA, ospiti aggiornati e vendite realizzate.',
        'boxEVUpdated':False})
    write(EXP/'prices.json',prices)
    sources = read(EXP/'sources.json')
    entries = [
        {'id':SOURCE,'publisher':'Cardmarket','kind':'marketplace-direct-browser','url':snapshot['url'],
         'retrieved':DATE,'status':'retrieved','label':'Minimi base Cardmarket, 11 novembre',
         'snapshot':'research/reality-fracture-20261111/cardmarket-base.json','scope':snapshot['metric']},
        {'id':'postboard-fra-20261111','publisher':'Postboard','kind':'tournament-analysis',
         'url':'https://www.postboard.gg/sets/fra','retrieved':DATE,'status':'retrieved',
         'scope':'Lettura mirata dei riepiloghi, non estrazione completa o aggiornamento degli indici. 5176 liste complessive. Finestre dal 25 settembre; pagina senza data di fine campione verificata.'},
    ]
    sources['research']['sources'] = [s for s in sources['research']['sources'] if s['id'] not in {x['id'] for x in entries}]+entries
    sources['research']['priceCoverage'] = prices['references']
    write(EXP/'sources.json',sources)
    summary = {'date':DATE,'baseProducts':290,'baseIdentities':285,
        'aboveThresholdProducts':sum(r['from']>.1 for r in rows),
        'changes':sorted(changes,key=lambda c:c['from'],reverse=True),
        'boxEVUpdated':False,'reason':snapshot['missing'],
        'fees':{'rate':.05,'rounding':'up per article to euro cent','verified':DATE,'url':'https://www.cardmarket.com/en/Magic/Policies/Fees'},
        'evidence':{'source':'https://www.postboard.gg/sets/fra','retrieved':DATE,
            'limits':'Cumulative and potentially cached; no causal card WR or future price prediction.',
            'standard':{'decklists':815,'Jace':119,'Seasoned Cryomancer':83},
            'pioneer':{'decklists':386,'Hexhaven Invigorator':8},
            'modern':{'decklists':1324,'Dark Matter Manipulator':130},
            'legacy':{'decklists':952,'Dark Matter Manipulator':49}},
    }
    write(OUT/'assessment.json',summary)
    # Private offer, no public inclusion of personal purchase details.
    write(ROOT/'ev-box-offer-20261111.json',{'date':DATE,'set':'Reality Fracture',
        'assumedProduct':'30 Play Boosters','language':'it','offeredPrice':99,'shippingIncluded':None,
        'purchased':False,'sellThreshold':'>0.10 EUR','currentBoxEV':None,
        'reason':'Insufficient current finish/variant/guest and ITA price coverage',
        'breakEvenGrossLowerBoundIgnoringPerCardRounding':round(99/.95,4),
        'breakEvenNote':'Solo soglia aritmetica, non valore atteso: almeno 104,21 euro di vendite lorde, prima di arrotondamenti per carta, materiali, tempo ed eventuale spedizione del box.',
        'verdict':'Not justified for opening solely for resale; recreational value separate.',
        'outlook':'3-12 months conditional on persistent gameplay demand and supply; no numerical price target.'})
    print(json.dumps({k:v for k,v in summary.items() if k not in ['changes','evidence']},ensure_ascii=False))

if __name__=='__main__':
    main()
