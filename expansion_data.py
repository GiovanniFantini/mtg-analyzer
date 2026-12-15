"""Versioned expansion documents and capability validation. No network or side effects."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASETS = ('cards','printings','products','limited','ratings','archetypes','combos',
            'guides','statistics','sentiment','discovery','prices','sources','ui')
OPERATIONS = {'draw', 'replace', 'pair'}
FEATURES = {
    'catalog': ('Catalogo carte', 'gallery', ['cards']),
    'pool': ('Pool e costruzione del mazzo', 'pool', ['cards','limited']),
    'analysis': ('Analisi del set', 'analysis', ['cards']),
    'sealedGuide': ('Guida Sealed', 'strategy', ['guides:sealed']),
    'draftGuide': ('Guida Draft e archetipi', 'draft', ['archetypes','guides:draft']),
    'draftStatistics': ('Statistiche e confronto Draft', 'draft', ['statistics:draft']),
    'draftDrilldown': ('Confronto statistico per contesto', 'draft', ['statistics:drill']),
    'pickGuide': ('Pick subito e counterpick', 'draft', ['guides:pickGuide']),
    'pickBaits': ('Rare e mitiche: bait', 'draft', ['guides:pickBaits']),
    'pickDecisions': ('Situazioni di scelta', 'draft', ['guides:pickDecisions']),
    'draftCombos': ('Sinergie Draft', 'draft', ['guides:draftCombos']),
    'sealedSimulator': ('Apertura delle buste Sealed', 'simulator', ['productCatalog:sealed','collation:sealed','catalogMapping:sealed','limited:sealed']),
    'draftTable': ('Tavolo Draft con bot', 'draft-engine', ['productCatalog:draft','collation','catalogMapping:draft','ratingsComplete','archetypes','limited:draft']),
    'combos': ('Combo e sinergie', 'combos', ['combos']),
    'sentiment': ('Sentiment', 'analysis', ['sentiment']),
    'discovery': ('Metagame documentato', 'discovery', ['discovery']),
    'boxEV': ('Ricavo atteso del box', 'analysis', ['prices','completeCards','collation','statistics:boxEV']),
    'rules': ('Regole del prodotto e del Draft', 'rules', ['limited','sources']),
}
REASONS = {
    'completeCards':'Catalogo completo delle carte ammesse al prodotto.',
    'productCatalog:draft':'Copertura completa delle stampe del prodotto Draft.',
    'productCatalog:sealed':'Copertura completa delle stampe del prodotto Sealed.',
    'collation':'Profilo di collazione completo, verificato e supportato dal motore.',
    'collation:sealed':'Profilo di collazione Sealed completo, verificato e supportato dal motore.',
    'catalogMapping:sealed':'Corrispondenza fra stampe della busta Sealed e carte del catalogo.',
    'catalogMapping:draft':'Corrispondenza fra stampe della busta Draft e carte del catalogo.',
    'ratingsComplete':'Valutazioni delle carte non base del prodotto.',
    'cards':'Catalogo delle carte.', 'limited':'Regole degli eventi Limited.',
    'limited:sealed':'Regole dell’evento Sealed.', 'limited:draft':'Regole dell’evento Draft.',
    'archetypes':'Archetipi e carte di supporto.', 'guides:sealed':'Guida Sealed in guides.fragments.gallery.strategy.',
    'guides:draft':'Guida Draft.', 'statistics:draft':'Statistiche Draft con data e contesto.',
    'statistics:drill':'Snapshot dei contesti Draft con campioni e data di rilevazione.',
    'guides:pickGuide':'Priorità dei pick e counterpick.', 'guides:pickBaits':'Valutazioni delle rare e mitiche condizionali.',
    'guides:pickDecisions':'Esempi di scelta fra carte.', 'guides:draftCombos':'Sequenze e sinergie Draft.',
    'combos':'Combo e sequenze documentate.', 'sentiment':'Sintesi qualitative con fonti.',
    'discovery':'Risultati e analisi del metagame.', 'prices':'Prezzi verificati con data e metrica.',
    'statistics:boxEV':'Modello economico e risultati verificati.', 'sources':'Fonti e date di verifica.',
}


def read_json(path):
    def invalid(value):raise ValueError('Numero JSON non valido: '+value)
    return json.loads(path.read_text(encoding='utf-8-sig'),parse_constant=invalid)


def confined(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f'Percorso esterno alla cartella: {relative}')
    return path


def normalize_card(source, document):
    if not isinstance(source,dict):raise ValueError(document+': carta non valida')
    card=dict(source)
    if document=='printings.json':card.setdefault('url','')
    identity=str(card.get('id','senza id'))
    def fail(field):raise ValueError(f'{document}/{identity}: campo carta mancante o non valido: {field}')
    for field in ('id','name','set','type','rarity','image','url'):
        if not isinstance(card.get(field),str):fail(field)
    if not card['id'] or not card['name']:fail('id / name')
    if type(card.get('number')) not in (int,str):fail('number')
    for field in ('colors','identity'):
        if not isinstance(card.get(field),list) or any(c not in list('WUBRG') for c in card[field]):fail(field)
    for canonical,alias,types in (('cost','mana',(str,)),('mv','cmc',(int,float)),('oracle','text',(str,))):
        value=card.get(canonical,card.get(alias))
        if type(value) not in types:fail(canonical+' / '+alias)
        card[canonical]=value;card[alias]=value
    card.setdefault('full',card['name']);card.setdefault('large',card['image'])
    card.setdefault('faces',[]);card.setdefault('keywords',[]);card.setdefault('prints',[]);card.setdefault('legalities',{})
    main_type=card['type'].split(' // ')[0]
    for field,default in (('basic',bool(re.search(r'\bBasic\b',main_type) and re.search(r'\bLand\b',main_type))),('land',bool(re.search(r'\bLand\b',main_type))),('creature',bool(re.search(r'\bCreature\b',main_type)))):
        card.setdefault(field,default)
        if type(card[field]) is not bool:fail(field)
    if not isinstance(card['full'],str):fail('full')
    if not isinstance(card['faces'],list) or any(not isinstance(f,dict) or not isinstance(f.get('name'),str) for f in card['faces']):fail('faces')
    card['faces']=[{'mana_cost':'','oracle_text':'','type_line':'','power':'','toughness':'',**face} for face in card['faces']]
    if not isinstance(card['keywords'],list) or any(not isinstance(k,str) for k in card['keywords']):fail('keywords')
    if not isinstance(card['prints'],list) or not isinstance(card['legalities'],dict):fail('prints / legalities')
    if any(not isinstance(p,dict) or not isinstance(p.get('finishes',[]),list) for p in card['prints']):fail('prints.finishes')
    card['prints']=[{'number':'','image':'','finishes':[],**printing} for printing in card['prints']]
    return card


class Expansion:
    def __init__(self, manifest_path):
        self.path = Path(manifest_path)
        self.directory = self.path.parent
        self.manifest = read_json(self.path)
        m = self.manifest
        if m.get('schemaVersion') != 1:
            raise ValueError(f'{self.path}: schemaVersion non supportata')
        if not re.fullmatch(r'[a-z0-9-]+', m.get('id','')):
            raise ValueError('Identificatore espansione non valido')
        for field in ('name','code','date','description','datasets','presentation','storage','features'):
            if not m.get(field): raise ValueError(f'{m["id"]}: manca {field}')
        for field in ('name','code','date','description'):
            if not isinstance(m[field],str):raise ValueError(f'{m["id"]}: {field} deve essere una stringa')
        self.data = {key: read_json(confined(self.directory, m['datasets'][key]))
                     for key in DATASETS if key in m['datasets']}
        missing = set(DATASETS) - self.data.keys()
        if missing: raise ValueError(f'{m["id"]}: documenti mancanti: {sorted(missing)}')
        for key, document in self.data.items():
            if not isinstance(document, list if key == 'combos' else dict):
                raise ValueError(f'{m["id"]}/{key}.json: struttura non valida')
        for key, field, expected in (('limited','events',dict), ('products','products',dict),
                                     ('ratings','cards',dict), ('sentiment','cards',dict),
                                     ('discovery','cards',list), ('sources','links',dict)):
            if not isinstance(self.data[key].get(field, expected()), expected):
                raise ValueError(f'{m["id"]}/{key}.json: {field} non valido')
        for key, field in (('limited','events'), ('products','products')):
            if field not in self.data[key]:
                raise ValueError(f'{m["id"]}/{key}.json: manca {field}')
        for key in ('products','limited'):
            if self.data[key].get('schemaVersion')!=1:raise ValueError(f'{m["id"]}: versione {key} non supportata')
        for key in ('cards','printings'):
            if not isinstance(self.data[key].get('cards'),list):raise ValueError(f'{m["id"]}/{key}.json: manca cards')
            self.data[key]['cards']=[normalize_card(card,key+'.json') for card in self.data[key]['cards']]
        if type(self.data['cards'].get('complete',False)) is not bool:raise ValueError(m['id']+'/cards.json: complete deve essere booleano')
        self.data['cards'].setdefault('print_count',len(self.data['printings']['cards']) or sum(max(1,len(card['prints'])) for card in self.data['cards']['cards']))
        ui = self.data['ui']
        if not isinstance(ui, dict):
            raise ValueError(f'{m["id"]}/ui.json: oggetto richiesto')
        defaults = read_json(ROOT/'expansions'/'atlas-ui.json')
        for field in ('analysisPresets', 'analysisPresetLabels', 'setLabels', 'legacyRoutes'):
            if not isinstance(ui.get(field, {}), dict):
                raise ValueError(f'{m["id"]}/ui.json: {field} deve essere un oggetto')
        for field in ('analysisPresets', 'analysisPresetLabels'):
            if not isinstance(defaults.get(field, {}), dict):
                raise ValueError(f'atlas-ui.json: {field} deve essere un oggetto')
            ui[field] = {**defaults.get(field, {}), **ui.get(field, {})}
        self.validate()
        self.availability = self.capabilities()

    @property
    def storage(self):
        """Supply shared-page pool keys without renaming existing saved records."""
        storage=dict(self.manifest['storage'])
        for kind in ('draft','sealed'):
            storage.setdefault(kind+'Pool',self.manifest['id']+'-'+kind+'-pool-v1')
        storage.setdefault('sealedSimulator',self.manifest['id']+'-sealed-simulator-v1')
        return storage

    @property
    def cards(self):
        ratings = self.data['ratings'].get('cards',{})
        sentiments = self.data['sentiment'].get('cards',{})
        result=[]
        for source in self.data['cards']['cards']:
            card={'score':None,'role':'','why':'','condition':'','evidence':[],'community':None,
                  'forum_note':'','forum_link':'','build':False,**source, **ratings.get(source['id'],{})}
            if source['id'] in sentiments: card['sentiment']=sentiments[source['id']]
            card['keywords']=list(source.get('keywords',[]))
            for alias in self.data['ui'].get('keywordAliases',[]):
                if re.search(alias['pattern'],card['oracle'],re.I) and alias['keyword'] not in card['keywords']:card['keywords'].append(alias['keyword'])
            found=[combo for combo in self.data['combos'] if card['id'] in combo['cards']]
            families={}
            for combo in found:
                q=.65*combo['practical']+.35*combo['power']
                families[combo['family']]=max(q,families.get(combo['family'],0))
            scores=sorted(families.values(),reverse=True)
            score=min(5,scores[0]+min(.5,.2*sum(max(0,x-2) for x in scores[1:4]))) if scores else None
            card.update(combos=[c['id'] for c in found],comboFamilies=len(families),comboScore=int(score*2+.5)/2 if score is not None else None)
            result.append(card)
        return result

    def default_event_id(self, kind):
        """Prefer a usable event of this kind, keeping historical IDs when possible."""
        events=self.data['limited']['events']
        candidates=[key for key,event in events.items() if event['kind']==kind]
        if kind in candidates:candidates.remove(kind);candidates.insert(0,kind)
        return next((key for key in candidates if self.event_availability(key)['available']),candidates[0] if candidates else None)

    def resolve_event_id(self, event_id):
        if event_id not in self.data['limited']['events'] and event_id in ('draft','sealed'):
            return self.default_event_id(event_id)
        return event_id

    def product_for(self,event_id):
        event=self.data['limited']['events'].get(event_id)
        return self.data['products']['products'].get(event['product'],{}) if event else {}

    def product_printings(self,event_id):
        recipe=self.product_for(event_id).get('collation') or {}
        ids={id_ for rule in recipe.get('recipe',[]) for branch in rule['branches'] for id_ in recipe['groups'][branch['group']]}
        for a,b in recipe.get('partners',[]):
            if a in ids or b in ids:ids.update((a,b))
        return ids

    def printing_catalog(self):
        by_name={c.get('full',c['name']):c for c in self.cards}
        by_id={c['id']:c for c in self.cards}
        return {p['id']:(by_id.get(p['catalogId']) if p.get('catalogId') else by_name.get(p.get('full',p['name']))) for p in self.data['printings']['cards']}

    def validate(self):
        def fail(message): raise ValueError(f'{self.manifest["id"]}: {message}')
        for key in ('set','draft','discovery'):
            if key not in self.manifest['presentation'].get('pages',{}):fail('pagina richiesta dal catalogo espansioni: '+key)
        storage=self.manifest['storage']
        if any(not isinstance(value,str) or not value.strip() for value in storage.values()):fail('le chiavi storage devono essere stringhe non vuote')
        needed=set()
        for key,page in self.manifest['presentation']['pages'].items():
            template=page.get('template','')
            if '/preview/' in template:needed.update(('poolPrefix','mode','watch'))
            if '/atlas/' in template:
                needed.update({'gallery':('sealedPool',),'combos':('sealedPool',),'draft':('draftPool',),
                               'discovery':('watch',),'simulator':('sealedSimulator',),'draft-engine':('draftTable',)}.get(key,()))
        if self.manifest['features'].get('draftTable',{}).get('requested'):needed.add('draftTable')
        if needed-storage.keys():fail('chiavi storage mancanti: '+', '.join(sorted(needed-storage.keys())))
        for feature,setting in self.manifest['features'].items():
            if feature not in FEATURES:fail('funzionalità non supportata: '+feature)
            if type(setting.get('requested')) is not bool:fail('requested deve essere booleano: '+feature)
        ids = [c['id'] for c in self.data['cards']['cards']]
        if len(ids) != len(set(ids)): fail('identità carta duplicate')
        from tournament_index import validate_card_indices
        validate_card_indices(self.data['cards']['cards'])
        from statistics_data import validate_external_statistics
        validate_external_statistics(self.data['statistics'], self.data['cards']['cards'])
        if not set(self.data['ratings'].get('cards',{})) <= set(ids): fail('valutazione di carta inesistente')
        for card_id, review in self.data['ratings'].get('cards',{}).items():
            if not isinstance(review, dict): fail(f'ratings.json: {card_id} non valido')
            for field in ('score','community'):
                value = review.get(field)
                if value is not None and (type(value) not in (int,float) or not 0 <= value <= 5):
                    fail(f'ratings.json: {card_id}.{field} fuori scala')
        if not set(self.data['sentiment'].get('cards',{})) <= set(ids): fail('sentiment di carta inesistente')
        names = {c.get('full',c['name']) for c in self.cards} | {c['name'] for c in self.cards}
        for card in self.cards:
            names.update(f['name'] for f in card.get('faces',[]))
        for i, card in enumerate(self.data['discovery'].get('cards', [])):
            if (not isinstance(card,dict) or any(not isinstance(card.get(field),str) or not card[field].strip() for field in ('name','product'))
                    or not isinstance(card.get('formats'),list) or any(not isinstance(f,str) or not f.strip() for f in card['formats'])
                    or not isinstance(card.get('sources'),list) or any(not isinstance(pair,list) or len(pair)!=2
                    or not all(isinstance(s,str) for s in pair) for pair in card['sources'])):
                fail(f'discovery.json: carta {i} non valida')
        ui=self.data['ui']
        if 'discoveryLevels' in ui and not {c['level'] for c in self.data['discovery'].get('cards',[])}<=set(ui['discoveryLevels']):fail('livello discovery assente da ui.discoveryLevels')
        fields = {'set','color','colorMode','mana','type','rarity','keyword','role','lands','query'}
        for name, preset in ui['analysisPresets'].items():
            if not name.strip() or not isinstance(preset, dict) or not preset or not set(preset) <= fields:
                fail(f'ui.analysisPresets.{name}: filtri non validi')
            if not all(isinstance(value, str) for value in preset.values()):
                fail(f'ui.analysisPresets.{name}: valori dei filtri non testuali')
        for field in ('analysisPresetLabels', 'setLabels', 'legacyRoutes'):
            if not all(isinstance(value, str) and value.strip() for value in ui.get(field, {}).values()):
                fail(f'ui.{field}: valori non validi')
        printing_names={p['name'] for p in self.data['printings']['cards']} | {p.get('full',p['name']) for p in self.data['printings']['cards']}
        examples={name for text in ui.get('botExamples',{}).values() for name in re.findall(r'\[\[([^\]]+)\]\]',text)}
        if not examples<=printing_names:fail('carte sconosciute in ui.botExamples: '+str(sorted(examples-printing_names)))
        referenced=set(ui.get('drilldownCompare',[])) | set(ui.get('cardAliases',{}).values()) | set(ui.get('packageAliases',{}).values())
        referenced.update(item['name'] for item in ui.get('drilldownFindings',[]))
        if not referenced<=names:fail('carte sconosciute in ui: '+str(sorted(referenced-names)))
        if any(item['pair'] not in self.data['archetypes'] for item in ui.get('drilldownFindings',[])):fail('archetipo sconosciuto in ui.drilldownFindings')
        guides=self.data['guides']
        overview=guides.get('draftOverview',{})
        if 'draftOverview' in guides and (not isinstance(overview,dict) or
                any(not isinstance(overview.get(k),str) or not overview[k].strip() for k in ('title','intro'))):
            fail('guides.draftOverview richiede title e intro')
        if 'sealedSummary' in guides:
            parts=guides['sealedSummary']
            if not isinstance(parts,list) or not parts or any(not isinstance(t,str) or not t.strip() for t in parts):
                fail('guides.sealedSummary richiede paragrafi non vuoti')
        fragments=guides.get('fragments',{})
        if not isinstance(fragments,dict) or any(not isinstance(v,str) for v in fragments.values()):
            fail('guides.fragments richiede testi')
        for key, archetype in self.data['archetypes'].items():
            if not isinstance(archetype,dict) or any(not isinstance(archetype.get(k),list) or
                    any(not isinstance(name,str) for name in archetype[k]) for k in ('core','support')):
                fail(f'archetipo {key}: core e support devono essere liste di nomi')
            if any(not isinstance(archetype.get(k,''),str) for k in ('name','theme','plan','risk')):
                fail(f'archetipo {key}: testi non validi')
            if not set(archetype['core'] + archetype['support']) <= names: fail(f'carte sconosciute in archetipo {key}')
        for combo in self.data['combos']:
            if (not isinstance(combo,dict) or not isinstance(combo.get('colors'),str)
                    or not isinstance(combo.get('steps'),list) or not all(isinstance(s,dict) for s in combo['steps'])):
                fail('combos.json: colori o passaggi non validi')
            if not set(combo['cards']) <= set(ids): fail('carte sconosciute in combo')
            calculator=combo.get('calculator')
            if calculator and (calculator.get('kind')!='netMana' or type(calculator.get('netPerCycle')) not in (int,float) or any(not isinstance(calculator.get(field),str) for field in ('label','unit','note'))):fail('calcolatore combo non supportato o incompleto')
        event_ids = set()
        for key, event in self.data['limited']['events'].items():
            if not isinstance(event,dict) or any(not isinstance(event.get(k),str) or not event[k].strip()
                                                 for k in ('id','name','product')):
                fail(f'limited.json: identità evento non valida per {key}')
            if event['id'] in event_ids: fail(f'limited.json: id evento duplicato per {key}')
            event_ids.add(event['id'])
            keywords = event.get('poolKeywords', [])
            if (not isinstance(keywords, list) or any(not isinstance(k,str) or not k.strip() for k in keywords)
                    or len(set(keywords)) != len(keywords)):
                fail(f'{key}: poolKeywords non valide')
            if event.get('kind') == 'sealed' and (event.get('directions') != [] or event.get('picksPerTurn') != 0 or 'botPolicy' in event):
                fail(f'{key}: evento Sealed con parametri Draft')
            if 'botPolicy' in event:
                from bot_profiles import validate_config
                validate_config(event['botPolicy'], [p['id'] for p in self.data['printings']['cards']], self.data['archetypes'])
            if event.get('kind') not in ('draft','sealed'): fail(f'tipo evento non supportato: {key}')
            for field in ('packsPerPlayer','minDeckSize','picksPerTurn','seats'):
                if not isinstance(event.get(field),int) or isinstance(event[field],bool) or event[field] < (0 if field == 'picksPerTurn' else 1): fail(f'{key}: {field} non valido')
            if event['product'] not in self.data['products']['products']: fail(f'{key}: prodotto inesistente')
            if event['kind']=='draft' and (event['picksPerTurn']<1 or len(event.get('directions',[])) != event['packsPerPlayer'] or any(d not in [-1,1] for d in event['directions'])): fail(f'{key}: passaggi non validi')
            if event['kind']=='draft' and event['seats']<2:fail(f'{key}: servono almeno due posti')
            mulligan=event.get('mulligan',{})
            if mulligan.get('kind')!='london' or not isinstance(mulligan.get('handSize'),int) or mulligan['handSize']<1 or not isinstance(mulligan.get('freeMulligans'),int) or mulligan['freeMulligans']<0:fail(f'{key}: mulligan non supportato')
            if event.get('maxCopies') is not None and (type(event['maxCopies']) is not int or event['maxCopies']<1):fail(f'{key}: limite copie non valido')
            if not event.get('sources'):fail(f'{key}: fonti delle regole mancanti')
        printing_ids = [c['id'] for c in self.data['printings']['cards']]
        if len(printing_ids)!=len(set(printing_ids)): fail('stampe duplicate')
        for product_id, product in self.data['products']['products'].items():
            if (not isinstance(product,dict) or not isinstance(product.get('name'),str) or not product['name'].strip()
                    or type(product.get('packSize')) is not int or product['packSize'] < 1):
                fail(f'products.json: prodotto non valido {product_id}')
            recipe = product.get('collation')
            if not recipe: continue
            if recipe.get('schemaVersion') != 1: fail('versione collazione non supportata')
            groups = recipe['groups']
            for group,count in recipe.get('expectedGroupCounts',{}).items():
                if len(groups.get(group,[]))!=count:fail(f'numerosità non valida per {group}')
            for group, members in groups.items():
                if not members or not set(members) <= set(printing_ids): fail(f'gruppo {group} vuoto o con stampe sconosciute')
                if len(members)!=len(set(members)):fail(f'stampe duplicate nel gruppo {group}')
            aliases = {}
            minimum_counts={}
            maximum_counts={}
            possible_names={}
            guaranteed_names={}
            printings={c['id']:c for c in self.data['printings']['cards']}
            for a,b in recipe.get('partners',[]):
                if a==b or a not in printings or b not in printings or printings[a]['rarity']!=printings[b]['rarity']:fail('coppia non valida')
            pair_ids=dict(recipe.get('partners',[]));pair_ids.update({b:a for a,b in recipe.get('partners',[])})
            length = 0
            for rule in recipe['recipe']:
                if rule['id'] in aliases:fail('identificatore slot duplicato')
                if rule['op'] not in OPERATIONS: fail(f'operazione collazione sconosciuta: {rule["op"]}')
                if rule.get('count',1)<1 or not isinstance(rule.get('count',1),int): fail('quantità slot non valida')
                if rule['op']=='replace':
                    if rule.get('target') not in aliases or not 0<=rule.get('chance',-1)<=1: fail('sostituzione slot non valida')
                    if rule['chance']>0:
                        if minimum_counts[rule['target']]<rule.get('count',1):fail('sostituzione senza carte sufficienti: '+rule['id'])
                        minimum_counts[rule['target']]-=rule.get('count',1)
                        if rule['chance']==1:maximum_counts[rule['target']]-=rule.get('count',1)
                        guaranteed_names[rule['target']]=set()
                else: length += rule.get('count',1) * (2 if rule['op']=='pair' else 1)
                for previous in rule.get('exclude',[]):
                    if previous not in aliases: fail('esclusione di slot non ancora estratto')
                if abs(sum(b['weight'] for b in rule['branches'])-1)>1e-8: fail('pesi slot non normalizzati')
                for branch in rule['branches']:
                    if branch['weight']<0 or branch['group'] not in groups: fail('ramo slot non valido')
                    names_in_group={printings[id_]['full'] for id_ in groups[branch['group']]}
                    exclusions=[previous for previous in rule.get('exclude',[]) if maximum_counts[previous]>0]
                    # Only guaranteed exclusions are a safe static bound. Other
                    # draws may be correlated, so execute those paths below.
                    blocked=set().union(*(names_in_group & guaranteed_names[previous] for previous in exclusions)) if exclusions else set()
                    needed=rule.get('count',1) if rule.get('unique') else 1
                    capacity=len(names_in_group-blocked)
                    if rule.get('unique') and rule['op']=='pair':
                        capacity=len({frozenset((printings[id_]['full'],printings[pair_ids[id_]]['full'])) for id_ in groups[branch['group']] if id_ in pair_ids and printings[id_]['full'] not in blocked})
                    if branch['weight']>0 and capacity<needed:fail('gruppo insufficiente per unique o exclude: '+rule['id'])
                aliases[rule['id']]=rule
                minimum_counts[rule['id']]=(rule.get('count',1) if rule['op']=='replace' and rule['chance']==1 else 0) if rule['op']=='replace' else rule.get('count',1)*(2 if rule['op']=='pair' else 1)
                maximum_counts[rule['id']]=0 if rule['op']=='replace' and rule['chance']==0 else rule.get('count',1)*(2 if rule['op']=='pair' else 1)
                members={id_ for branch in rule['branches'] if branch['weight']>0 for id_ in groups[branch['group']]}
                always_excluded=set().union(*(guaranteed_names[previous] for previous in rule.get('exclude',[]))) if rule.get('exclude') else set()
                members={id_ for id_ in members if printings[id_]['full'] not in always_excluded}
                guarantees=set()
                if rule['op']=='pair':
                    pairs=[{printings[id_]['full'],printings[pair_ids[id_]]['full']} for id_ in members if id_ in pair_ids]
                    if pairs:guarantees=set.intersection(*pairs)
                if rule['op']=='pair':members.update(pair_ids[id_] for id_ in list(members) if id_ in pair_ids)
                possible_names[rule['id']]={printings[id_]['full'] for id_ in members}
                if rule['op']!='pair' and (len(possible_names[rule['id']])==1 or rule.get('unique') and len(possible_names[rule['id']])==rule.get('count',1)):guarantees=possible_names[rule['id']].copy()
                guaranteed_names[rule['id']]=set() if rule['op']=='replace' and rule['chance']<1 else guarantees
            if length != product['packSize']: fail('ricetta incompatibile con dimensione busta')
            partners = dict(recipe.get('partners',[]))
            partners.update({b:a for a,b in recipe.get('partners',[])})
            for rule in recipe['recipe']:
                if rule['op']=='pair' and any(card not in partners for b in rule['branches'] for card in groups[b['group']]): fail('partner mancante')
            printings={c['id']:c for c in self.data['printings']['cards']}
            if recipe.get('verified') and not recipe.get('source'): fail('collazione verificata senza fonte')
            from collation_validation import validate_samples
            try:validate_samples(recipe,printings,product['packSize'])
            except ValueError as error:fail(str(error))
        for key in ('pickGuide','pickBaits'):
            guide=self.data['guides'].get(key)
            if not guide:continue
            referenced={c['name'] for group in guide['groups'] for c in group['cards']}
            if key=='pickGuide':referenced.update(name for c in guide['counters'] for name in [c['name'],*c['before'],*c['after']])
            if not referenced<=names:fail(f'carte sconosciute in {key}: {sorted(referenced-names)}')
        for group in self.data['guides'].get('pickDecisions',[]):
            for case in group['cases']:
                if not set(case['cards'])<=names:fail('carte sconosciute in una situazione di scelta')
        for package in self.data['guides'].get('draftCombos',{}).get('packages',[]):
            if not set(package['cards'])<=names:fail('carte sconosciute in un pacchetto Draft')
        for key, page in self.manifest['presentation']['pages'].items():
            if Path(page['url'].split('#')[0]).name != page['url'].split('#')[0]: fail(f'URL pagina non valido: {key}')
            if 'template' in page and not confined(ROOT,page['template']).is_file(): fail(f'template mancante: {key}')

    def product_catalog_complete(self, event_id):
        # A partial expansion can still cover an entire dated booster model.
        spec = self.product_for(event_id).get('collation') or {}
        coverage = spec.get('printingCoverage')
        if coverage is None:
            return bool(self.data['cards'].get('complete'))
        active = self.product_printings(event_id)
        digest = hashlib.sha256('\n'.join(sorted(active)).encode()).hexdigest()
        return bool(active and spec.get('verified') and isinstance(coverage,dict)
                    and coverage.get('count') == len(active) and coverage.get('sha256') == digest)

    def event_availability(self,event_id):
        event=self.data['limited']['events'].get(event_id)
        product=self.product_for(event_id)
        recipe=product.get('collation') or {}
        ids=self.product_printings(event_id)
        catalog=self.printing_catalog()
        missing=[]
        kind=event['kind'] if event else 'draft'
        if not event:missing.append(REASONS['limited:'+kind])
        if not self.product_catalog_complete(event_id):missing.append(REASONS['productCatalog:'+kind])
        if not recipe.get('verified'):missing.extend([REASONS['collation:sealed' if kind=='sealed' else 'collation'],*product.get('missing',[])])
        if not ids or any(not catalog.get(id_) for id_ in ids):missing.append(REASONS['catalogMapping:'+kind])
        missing.extend('Stampa senza carta del catalogo: '+id_+'.' for id_ in sorted(ids) if not catalog.get(id_))
        if kind=='draft':
            if not ids or any(not catalog.get(id_) or not (catalog[id_].get('basic') or catalog[id_].get('score') is not None) for id_ in ids):missing.append(REASONS['ratingsComplete'])
            if not self.data['archetypes']:missing.append(REASONS['archetypes'])
        return {'available':not missing,'missing':list(dict.fromkeys(missing))}

    def draft_event_availability(self,event_id):
        event=self.data['limited']['events'].get(event_id)
        if not event or event['kind']!='draft':return {'available':False,'missing':[REASONS['limited:draft']]}
        return self.event_availability(event_id)

    def draft_plans(self):
        if not self.data['guides'].get('draftOverview'):
            return {}
        return {key:plan for key,plan in self.data['archetypes'].items() if plan.get('plan','').strip()}

    def report_sections(self):
        sections={}
        for key,body in self.data['guides'].get('fragments',{}).items():
            match=re.fullmatch(r'draft\.report-(0|[1-9][0-9]*)',key)
            if match and body.strip():
                sections[int(match[1])]=body
        return sorted(sections.items())

    def capabilities(self):
        d = self.data
        defaults={kind:self.default_event_id(kind) for kind in ('draft','sealed')}
        product = self.product_for(defaults['draft'])
        recipe = product.get('collation')
        ratings = d['ratings'].get('cards',{})
        catalog=self.printing_catalog()
        active_draft=self.product_printings(defaults['draft'])
        present = {key: bool(value) for key,value in d.items()}
        present.update(cards=bool(self.cards), completeCards=d['cards'].get('complete',False),
                       collation=bool(recipe and recipe.get('verified')),
                       ratingsComplete=bool(active_draft) and all(catalog.get(id_) and (catalog[id_].get('basic') or catalog[id_].get('score') is not None) for id_ in active_draft),
                       prices=d['prices'].get('available',False),sentiment=bool(d['sentiment'].get('cards')),
                       discovery=bool(d['discovery'].get('cards')),limited=bool(d['limited']['events']))
        sealed=d['limited']['events'].get(defaults['sealed'])
        sealed_product=d['products']['products'].get(sealed['product'],{}) if sealed else {}
        present['collation:sealed']=bool(sealed_product.get('collation',{}).get('verified')) if sealed_product.get('collation') else False
        for doc in ('limited','statistics','guides'):
            values = d[doc].get('events',{}) if doc=='limited' else d[doc]
            present.update({doc+':'+key:bool(value) for key,value in values.items()})
        for kind,event_id in defaults.items():present['limited:'+kind]=bool(event_id)
        stats=d['statistics'].get('draft') or {}
        present['statistics:draft']=bool(stats.get('cards')) and any(c.get('gih') is not None and c.get('n',0)>0 for c in stats.get('cards',[]))
        drill=stats.get('drill') or {}
        present['statistics:drill']=bool(present['statistics:draft'] and drill.get('contexts') and drill.get('retrieved'))
        guides=d['guides']
        present['guides:sealed']=bool(guides.get('sealed') and guides.get('fragments',{}).get('gallery.strategy'))
        for key in ('pickGuide','pickBaits'):
            present['guides:'+key]=any(group.get('cards') for group in (guides.get(key) or {}).get('groups',[]))
        present['guides:pickDecisions']=any(group.get('cases') for group in guides.get('pickDecisions',[]))
        present['guides:draftCombos']=bool((guides.get('draftCombos') or {}).get('packages'))
        present['guides:draft']=bool(self.draft_plans() or
            (self.report_sections() and present['statistics:draft'] and self.manifest['features'].get('draftStatistics',{}).get('requested')) or
            any(present['guides:'+key] and self.manifest['features'].get(key,{}).get('requested')
                for key in ('pickGuide','pickBaits','pickDecisions','draftCombos')))
        for event_id in ('draft','sealed'):
            present['productCatalog:'+event_id]=self.product_catalog_complete(defaults[event_id])
            ids=self.product_printings(defaults[event_id])
            present['catalogMapping:'+event_id]=bool(ids) and all(catalog.get(id_) for id_ in ids)
        result = {}
        for key,(label,page,requires) in FEATURES.items():
            setting = self.manifest['features'].get(key,self.manifest['features'].get('draftStatistics',{}) if key=='draftDrilldown' else {'requested':False})
            missing = [REASONS.get(item,item) for item in requires if not present.get(item)]
            extras=[]
            for item in requires:
                if present.get(item):continue
                if item in ('collation','collation:sealed'):
                    extras.extend(self.product_for(defaults['sealed' if item.endswith(':sealed') else 'draft']).get('missing',[]))
                elif item=='prices':extras.extend(d['prices'].get('missing',[]))
                elif item.startswith('catalogMapping:'):
                    ids=self.product_printings(defaults[item.split(':')[1]])
                    extras.extend('Stampa senza carta del catalogo: '+id_+'.' for id_ in sorted(ids) if not catalog.get(id_))
            missing=list(dict.fromkeys(missing+extras))
            requested=bool(setting.get('requested'))
            result[key] = {'available': bool(requested and not missing), 'label':label,'page':page,
                           'requested':requested,'dataReady':not missing,'requirements':list(requires),
                           'missing':missing if requested else ['Abilitare features.'+key+'.requested nel manifest.',*missing]}
        if self.manifest['features'].get('draftTable',{}).get('requested'):
            events=[self.draft_event_availability(key) for key,event in d['limited']['events'].items() if event['kind']=='draft']
            ready=any(event['available'] for event in events)
            result['draftTable'].update(available=ready,missing=[] if ready else list(dict.fromkeys(reason for event in events for reason in event['missing'])) or [REASONS['limited:draft']])
        return result

    def draft_format(self, event_id=None):
        event_id=self.default_event_id('draft') if event_id is None else self.resolve_event_id(event_id)
        event = self.data['limited']['events'][event_id]
        product = self.data['products']['products'][event['product']]
        archetypes = self.data['archetypes']
        catalog = self.printing_catalog()
        cards=[]
        for printing in self.data['printings']['cards']:
            card = {**printing}
            review = catalog.get(card['id']) or {}
            card.update(score=review.get('score'),role=review.get('role',''))
            card.update(power=review.get('power'),toughness=review.get('toughness'),faces=review.get('faces',[]))
            card['catalogId'] = review.get('id')
            card['archetypes'] = [k for k,a in archetypes.items() if card['name'] in a['core']+a['support']]
            cards.append(card)
        active=self.product_printings(event_id)
        engine_fields=('id','full','colors','identity','cost','mv','rarity','basic','land','creature','score','role','oracle','archetypes')
        spec=product.get('collation') or {}
        engine={'engineVersion':2,'event':{key:event.get(key) for key in ('id','seats','packsPerPlayer','picksPerTurn','directions')},
                'packSize':product['packSize'],
                'collation':{key:spec.get(key) for key in ('schemaVersion','groups','partners','recipe')},
                'cards':[{key:card.get(key) for key in engine_fields} for card in cards if card['id'] in active],
                'archetypeOrder':list(archetypes)}
        revision = hashlib.sha256(json.dumps(engine,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
        compatibility=self.manifest.get('draftReplayCompatibility',{}).get(event_id,{})
        previous=compatibility.get('previousRevisions',[]) if compatibility.get('revision')==revision else []
        from bot_profiles import payload
        bot_policy=payload(cards, active, event, event.get('botPolicy', {}),
                           event.get('kind')=='draft' and self.draft_event_availability(event_id)['available'], archetypes, self.data['statistics'])
        return {'version':1,'id':event['id'],'set':self.manifest['code'],'name':event['name'],
                'botPolicy':bot_policy,'minDeckSize':event['minDeckSize'],
                'extraBasicLands':event.get('extraBasicLands',False),'maxCopies':event.get('maxCopies'),
                'seats':event['seats'],'rounds':event['packsPerPlayer'],'packSize':product['packSize'],'productName':product['name'],
                'picksPerTurn':event['picksPerTurn'],'directions':event.get('directions',[]),
                'assumptions':product.get('assumptions',[]),'cards':cards,'archetypes':archetypes,
                'collation':product.get('collation'),'revision':revision,
                'compatibleRevisions':previous,
                'legacyReplay':event.get('legacyReplay',False) and self.manifest.get('legacyDraftRevision') in previous, 'ui':self.data['ui']}

    def bot_seats(self, event_id):
        event = self.data['limited']['events'][event_id]
        if event['kind'] != 'draft':
            return []
        from bot_profiles import validate_config
        defaults = read_json(ROOT/'expansions'/'bot-defaults.json')
        validate_config(defaults, [])
        if 'seatStrategies' not in defaults:
            raise ValueError('bot-defaults.json: manca seatStrategies')
        strategies = event.get('botPolicy',{}).get('seatStrategies', defaults['seatStrategies'])
        return [strategies[i % len(strategies)] for i in range(event['seats']-1)]

    def event_coverage(self, event_id):
        """Distinguish catalog evidence from the verified product's active printings."""
        event = self.data['limited']['events'][event_id]
        product = self.product_for(event_id)
        active = self.product_printings(event_id) if (product.get('collation') or {}).get('verified') else None
        mapped = self.printing_catalog() if active else {}
        result = {'product':event['product'], 'kind':event['kind'],
                  'activePrintings':len(active) if active is not None else None,
                  'mappedPrintings':sum(bool(mapped.get(i)) for i in active) if active is not None else None}
        if event['kind'] == 'draft':
            catalog = [c for c in self.cards if not c['basic']]
            result['bots'] = {
                'seatStrategies':self.bot_seats(event_id),
                'archetypes':list(self.data['archetypes']),
                'catalogNonbasic':len(catalog),
                'catalogRated':sum(c['score'] is not None for c in catalog),
                'unratedPrintings':sorted(i for i in active if mapped.get(i) and not mapped[i]['basic']
                                          and mapped[i]['score'] is None) if active is not None else None,
                'statisticsReference':event.get('botPolicy',{}).get('statisticsReference')}
        return result

    def runtime(self):
        return {'schemaVersion':1,'id':self.manifest['id'],'name':self.manifest['name'],'code':self.manifest['code'],
                'storage':self.storage,'events':self.data['limited']['events'],
                'routes':{key:p['url'] for key,p in self.manifest['presentation']['pages'].items()},
                'availability':self.availability,'ui':self.data['ui'],
                'defaultEvents':{kind:self.default_event_id(kind) for kind in ('draft','sealed')},
                'eventCoverage':{key:self.event_coverage(key) for key in self.data['limited']['events']},
                'eventAvailability':{key:self.event_availability(key) for key in self.data['limited']['events']}}


def load_expansions():
    expansions = [Expansion(confined(ROOT,entry['manifest'])) for entry in read_json(ROOT/'expansions.json')]
    if len({e.manifest['id'] for e in expansions}) != len(expansions): raise ValueError('Espansioni duplicate')
    storage={}
    for expansion in expansions:
        spec=expansion.storage
        keys=[v for k,v in spec.items() if k!='poolPrefix']
        if 'poolPrefix' in spec:
            keys.extend(spec['poolPrefix']+mode+'-v1' for mode in expansion.data['limited']['events'])
        if 'draftTable' in spec:
            keys.extend(spec['draftTable']+'-'+mode for mode,event in expansion.data['limited']['events'].items() if event['kind']=='draft' and mode!='draft')
        for key in keys:
            if key in storage and storage[key]!=expansion.manifest['id']:raise ValueError(f'Chiave di salvataggio condivisa da espansioni diverse: {key}')
            storage[key]=expansion.manifest['id']
    return expansions
