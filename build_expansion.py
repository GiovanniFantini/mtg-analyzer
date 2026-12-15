"""Shared offline feature renderer. Expansion-specific inputs are JSON documents."""
import html
import json
import re
import shutil
from pathlib import Path
from expansion_data import ROOT, FEATURES, confined
from site_navigation import shell


def js(value):
    return json.dumps(value, ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')


def event_summary(expansion, key):
    key=expansion.resolve_event_id(key)
    event=expansion.data['limited']['events'][key]
    product=expansion.data['products']['products'][event['product']]
    directions=', '.join('sinistra' if d==1 else 'destra' for d in event['directions'])
    pick='una carta' if event['picksPerTurn']==1 else str(event['picksPerTurn'])+' carte'
    tokens='I token sono inclusi.' if product.get('tokensIncluded') else 'I token sono esclusi.'
    return f"{event['seats']} posti · {event['packsPerPlayer']} {product['name']} a testa · {product['packSize']} carte per busta · passaggio {directions}. Scegli {pick} a ogni passaggio. {tokens}"


def render_tokens(content, expansion):
    m = expansion.manifest
    fragments = expansion.data['guides'].get('fragments',{})
    pages = m['presentation']['pages']
    def replace(match):
        kind, _, key = match[1].partition(':')
        if kind == 'name': return html.escape(m['name'])
        if kind == 'setTitle':return fragments.get('set.title') or html.escape(m['name'])
        if kind == 'sourceGroup':
            items=expansion.data['sources'].get('groups',{}).get(key,[])
            if not items:return ''
            return '<p class="small">Fonti: '+' · '.join('<a href="'+html.escape(item['url'],quote=True)+'" target="_blank" rel="noopener">'+html.escape(item['label'])+'</a>' for item in items)+'.</p>'
        if kind == 'description':return html.escape(m['description'],quote=True)
        if kind == 'catalogStatus':return 'Catalogo completo' if expansion.data['cards'].get('complete') else 'Catalogo parziale'
        if kind == 'searchExample':return html.escape(expansion.data['ui'].get('searchExample','Nome, tipo o testo'),quote=True)
        if kind == 'analysisDate':return html.escape(expansion.data['statistics'].get('catalogDate') or expansion.data['cards'].get('date',''))
        if kind == 'ratingsDate':return html.escape(expansion.data['ratings'].get('date') or 'data non specificata')
        if kind == 'poolImportExample':return html.escape(expansion.data['ui'].get('poolImportExample','2 Nome carta\n1 Altra carta'),quote=True)
        if kind == 'sentimentLabel':return html.escape(expansion.data['ui'].get('sentimentLabels',{}).get(key,{'regional':'Ricontrollo internazionale','updated':'Ricontrollo esteso'}[key]))
        if kind == 'analysisButtons':
            ui = expansion.data['ui']
            buttons = []
            for name, filters in ui['analysisPresets'].items():
                group = 'roles' if 'role' in filters else 'mechanics' if 'keyword' in filters else 'curve'
                if group == key:
                    label = ui['analysisPresetLabels'].get(name, filters.get('keyword', name))
                    buttons.append(f'<button type="button" data-preset="{html.escape(name, quote=True)}" hidden>{html.escape(label)}</button>')
            return ' '.join(buttons)
        if kind == 'analysisSetOptions':
            codes=[m['code']]+sorted({c['set'] for c in expansion.cards}-{m['code']})
            labels=expansion.data['ui'].get('setLabels',{})
            return '<option value="all">Tutto il catalogo</option>'+''.join('<option value="'+html.escape(code,quote=True)+'"'+(' selected' if code==m['code'] else '')+'>'+html.escape(labels.get(code,code))+'</option>' for code in codes)
        if kind == 'id': return m['id']
        if kind == 'draftSeed': return html.escape(expansion.data['ui'].get('draftSeed',m['id']+'-tavolo-1'),quote=True)
        if kind == 'draftDate': return html.escape(expansion.data['statistics'].get('draft',{}).get('date') or 'statistiche non ancora disponibili')
        if kind == 'draftAttribution':
            return 'Statistiche: snapshot locale con date e fonti nelle sezioni dedicate.' if expansion.availability['draftStatistics']['available'] else 'Statistiche Draft non disponibili per questo set.'
        if kind == 'pickDecisionCount':return str(sum(len(group['cases']) for group in expansion.data['guides'].get('pickDecisions',[])))
        if kind == 'packageCount':return str(len(expansion.data['guides'].get('draftCombos',{}).get('packages',[])))
        if kind == 'mainCardCount':return str(sum(c['set']==m['code'] for c in expansion.cards))
        if kind == 'bonusCardCount':return str(sum(c['set']!=m['code'] for c in expansion.cards))
        if kind == 'discoveryCount':return str(len(expansion.data['discovery'].get('cards',[])))
        if kind == 'discoveryFormatCount':return str(len({f for c in expansion.data['discovery'].get('cards',[]) for f in c.get('formats',[])}))
        if kind == 'eventValue':return html.escape(str(expansion.data['limited']['events'].get(expansion.resolve_event_id(key.split('.')[0]),{}).get(key.split('.')[1],'N/D')))
        if kind == 'discoveryOptions':
            codes=sorted({c['product'] for c in expansion.data['discovery'].get('cards',[])})
            return '<option value="">Tutti i prodotti</option>'+''.join('<option value="'+html.escape(code,quote=True)+'">Solo '+html.escape(code)+'</option>' for code in codes)
        if kind == 'download':
            item=expansion.data['sources'].get('downloads',{}).get(key)
            if not item:return ''
            return '<a href="'+html.escape(item['url'],quote=True)+'" download>'+html.escape(item['label'])+'</a>'
        if kind == 'availabilityTable':
            return availability_table(expansion)
        if kind in ('reportNav','reportBody','reportLink','reportHeader','reportHidden'):
            sections=expansion.report_sections() if expansion.availability['draftStatistics']['available'] else []
            if kind=='reportHidden':return '' if sections else 'hidden '
            if not sections:return ''
            if kind=='reportLink':return '<a href="#draft-report">Report e fonti</a>'
            if kind=='reportHeader':return '<p class="small">Snapshot del {{draftDate}}. Risultati osservati e valutazioni editoriali restano distinti.</p>'
            if kind=='reportBody':return ''.join(body for _,body in sections)
            labels=expansion.data['ui'].get('reportLabels',{})
            return ''.join('<a href="#report-'+str(i)+'">'+html.escape(labels.get(str(i),'Sezione '+str(i+1)))+'</a>' for i,_ in sections)
        if kind == 'cardCount': return str(len(expansion.cards))
        if kind == 'printingCount': return str(expansion.data['cards'].get('print_count',len(expansion.data['printings']['cards'])))
        if kind == 'code': return html.escape(m['code'])
        if kind in ('setCodes','setOptions'):
            codes=[m['code']]+sorted({c['set'] for c in expansion.cards}-{m['code']})
            if kind=='setCodes':return html.escape(' + '.join(codes))
            return '<option value="">'+html.escape(' e '.join(codes))+'</option>'+''.join('<option>'+html.escape(code)+'</option>' for code in codes)
        if kind == 'source':
            value=expansion.data['sources'].get('links',{}).get(key)
            if not value:raise ValueError(m['id']+': fonte mancante in sources.links: '+key)
            return html.escape(value,quote=True)
        if kind == 'eventSummary':
            if key=='defaultDraft':key=next(id_ for id_,event in expansion.data['limited']['events'].items() if event['kind']=='draft' and expansion.draft_event_availability(id_)['available'])
            return html.escape(event_summary(expansion,key))
        if kind == 'sealedSummary':
            event_id=expansion.default_event_id('sealed')
            event=expansion.data['limited']['events'][event_id]
            product=expansion.product_for(event_id)
            return html.escape(f"{event['packsPerPlayer']} {product['name']} · {event['packsPerPlayer']*product['packSize']} carte · mazzo da almeno {event['minDeckSize']}")
        if kind in ('sealedRules','sealedProductNote'):
            event_id=expansion.default_event_id('sealed')
            event=expansion.data['limited']['events'][event_id]
            if kind=='sealedProductNote':return html.escape('Simulazione del prodotto '+expansion.product_for(event_id)['name']+'. Non è una simulazione di partita o delle procedure di torneo.')
            words={1:'una',2:'due',3:'tre',4:'quattro',5:'cinque',6:'sei'}
            text=f"Apri {words.get(event['packsPerPlayer'],event['packsPerPlayer'])} buste e costruisci un mazzo di almeno {event['minDeckSize']} carte. "
            text+=('Puoi aggiungere liberamente Pianure, Isole, Paludi, Montagne e Foreste. ' if event.get('extraBasicLands') else 'Non aggiungere terre base oltre a quelle del pool. ')
            text+='Le altre carte del pool costituiscono la sideboard; '
            text+=('puoi usare più di quattro copie di una carta se le hai aperte.' if event.get('maxCopies') is None else f"le carte non base hanno un limite di {event['maxCopies']} copie per nome.")
            return html.escape(text)
        if kind == 'publishedTables':
            product=expansion.data['products']['products'][key]
            labels={'wildcard':'Wildcard','rare_or_mythic':'Rara o mitica','foil':'Foil tradizionale','land':'Terra'}
            rows=[]
            for slot,values in product.get('published',{}).get('published_percentages',{}).items():
                cells=''.join('<tr><td>'+html.escape(group)+'</td><td>'+('&lt;1' if rate is None else str(rate).replace('.',','))+'%</td></tr>' for group,rate in values.items())
                rows.append('<details><summary>'+html.escape(labels.get(slot,slot))+'</summary><div class="trk-table-wrap"><table><thead><tr><th>Gruppo</th><th>Frequenza pubblicata</th></tr></thead><tbody>'+cells+'</tbody></table></div></details>')
            return ''.join(rows)
        if kind == 'route':
            fallback={'workbench':'draft','practice':'simulator'}.get(key,key)
            return html.escape(pages.get(key,pages.get(fallback,{'url':key+'.html'}))['url'],quote=True)
        if kind in ('fragment','optionalFragment'):
            value = fragments.get(key)
            if key=='gallery.strategy' and not expansion.availability['sealedGuide']['available']:
                summary=expansion.data['guides'].get('sealedSummary')
                if summary and expansion.availability['sealedGuide']['requested']:
                    return '{{guide:sealedSummary}}'
                return '<section id="strategy"><h2>Guida Sealed</h2><p>La guida è in preparazione. Consulta i dati da completare nella disponibilità degli strumenti.</p></section>'
            if key=='gallery.method' and not value:
                return '<section id="method"><h2>Fonti e metodo</h2><p>Le fonti disponibili sono riportate nelle schede delle carte e nei documenti dell’espansione.</p>{{sourceGroup:gallery}}</section>'
            if value is None and (kind=='optionalFragment' or key.startswith('draft.report-')):return ''
            if key.startswith('draft.report-') and not expansion.availability['draftStatistics']['available']:
                return ''
            if value is None:raise ValueError(m['id']+': frammento mancante in guides.fragments: '+key)
            return value
        if kind == 'draftStatistics':
            section_id='draft-drilldown' if key=='drilldown' else 'card-statistics'
            feature='draftDrilldown' if key=='drilldown' else 'draftStatistics'
            if not expansion.availability[feature]['available']:
                return '<section id="'+section_id+'" class="report-section"><h2>'+('Confronto statistico Draft' if key=='drilldown' else 'Statistiche delle carte')+'</h2><p>Non disponibile: mancano statistiche Draft con campioni, data e contesto.</p></section>'
            return (ROOT/'templates/atlas'/('draft-'+key+'-statistics.html')).read_text(encoding='utf-8')
        if kind == 'guide':
            from render_guides import render
            return render(expansion,key)
        raise ValueError('Segnaposto sconosciuto: '+match[1])
    for _ in range(10):
        if not re.search(r'\{\{([^{}]+)\}\}',content): return content
        content = re.sub(r'\{\{([^{}]+)\}\}',replace,content)
    raise ValueError('Riferimenti circolari nei contenuti')


def manual_pool_source(expansion, kind):
    """Keep ID-based pool/deck records at their existing keys across layouts."""
    event = expansion.default_event_id(kind)
    prefix = expansion.manifest['storage'].get('poolPrefix')
    return {'key': prefix+event+'-v1', 'nested': True, 'event': event,
            'keys':{key:prefix+key+'-v1' for key in expansion.data['limited']['events']}} if prefix and event else None


def catalog_data(expansion, include_prospects=True):
    from catalog_metrics import catalog_performance, assessment_eligible
    d = expansion.data
    cards=expansion.cards if include_prospects else [{k:v for k,v in c.items() if k!='prospects'} for c in expansion.cards]
    # Keep diagnostic rankings in their source JSON, outside ordinary pick filters.
    cards=[{k:v for k,v in c.items() if k!='untappedPickOrder' or assessment_eligible(v)} for c in cards]
    cards=[{**c,'role':c.get('prospects',{}).get('limitedAnalysis',{}).get('usage',{}).get('role') or c.get('role','')} for c in cards]
    covered=[c['sentiment'] for c in cards if c.get('sentiment')]
    meta={**(d['sentiment'].get('meta') or {}),'covered':len(covered),
          'userCards':sum(s.get('kind')=='utenti' for s in covered),
          'reviewCards':sum(s.get('kind')=='recensione' for s in covered),
          'mixedCards':sum(s.get('kind')=='misto' for s in covered)}
    snapshot = (d['statistics'].get('draft') or {}).get('externalSources', {}).get('untapped') or {}
    public_wr = assessment_eligible(snapshot) and snapshot.get('metrics', {}).get('inHandWinRate', {}).get('status') == 'public'
    public_games = snapshot.get('metrics', {}).get('games', {}).get('status') == 'public'
    win_rates = {row['catalogId']: {'value': row['metrics']['inHandWinRate'],
                                  'games': row['metrics'].get('games') if public_games else None,
                                  'url': row['sourceUrl']}
                 for row in snapshot.get('cards', [])} if public_wr else {}
    return {'date':d['cards'].get('date',''),'cards':cards,
            'catalogPerformance': catalog_performance(d['statistics']),
            'statisticsNotice': d['statistics'].get('researchAvailability',{}).get('catalogNotice'),
            'catalogWinRates': {'provider': snapshot.get('provider'), 'retrieved': snapshot.get('retrieved'),
                               'filters': snapshot.get('filters', {}), 'cards': win_rates},
            'stats':d['statistics'].get('catalog',[]),'scale':d['ratings'].get('scale',{}),
            'combos':d['combos'],'sentimentMeta':meta,
            'prospectSources':d['sources'].get('research',{}).get('sources',[]) if include_prospects else [],
            'previewCards':d['discovery'].get('previews',[]),
            'poolSource':manual_pool_source(expansion, 'sealed')}


def configured_routes(content, expansion):
    """Rebase exact historical URL literals, never substrings of configured filenames."""
    pages=expansion.manifest['presentation']['pages']
    legacy={'index.html':'set','catalogo.html':'gallery','draft.html':'draft','sealed.html':'pool',
            'simulatore.html':'simulator','sinergie.html':'combos','analisi.html':'analysis',
            'discovery.html':'discovery','regole.html':'rules','fonti.html':'method'}
    legacy.update(expansion.data['ui'].get('legacyRoutes',{}))
    configured={page['url'] for page in pages.values()}
    targets={url:pages[key]['url'] for url,key in legacy.items() if key in pages and (url not in configured or pages[key]['url']==url)}
    if not targets:return content
    pattern=re.compile(r'([\'\"])('+ '|'.join(re.escape(url) for url in sorted(targets,key=len,reverse=True))+r')(?=[?#\'\"])')
    return pattern.sub(lambda match:match[1]+targets[match[2]],content)


def availability_table(expansion):
    rows=[]
    for value in expansion.availability.values():
        target=expansion.manifest['presentation']['pages'].get(value['page'])
        label=html.escape(value['label'])
        if target:label='<a href="'+html.escape(target['url'],quote=True)+'">'+label+'</a>'
        detail='Disponibile' if value['available'] else 'Occorre completare: '+'; '.join(value['missing'])
        rows.append('<tr><th scope="row">'+label+'</th><td>'+html.escape(detail)+'</td></tr>')
    return '<div class="tablewrap trk-table-wrap"><table><thead><tr><th>Strumento</th><th>Disponibilità e dati necessari</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'


def availability_notice(expansion, page):
    pages=expansion.manifest['presentation']['pages']
    host=pages.get(page,{}).get('url','').split('#')[0]
    def belongs(key,value):
        target=pages.get(value['page'],{})
        if value['page']=='rules' and not target:target=pages.get('method',{})
        return value['page']==page or page=='method' or (target.get('url','').split('#')[0]==host and bool(host)) or (page=='draft' and value['page']=='draft-engine') or (key=='sentiment' and page=='gallery')
    missing = [dict(value, featureKey=key) for key,value in expansion.availability.items()
               if not value['available'] and belongs(key,value)]
    if not missing: return ''
    labels={'combos':'Catalogo interattivo delle sinergie','draftStatistics':'Statistiche Draft','draftGuide':'Guida Draft completa','sealedGuide':'Guida Sealed completa'}
    rows = ''.join('<li>'+html.escape(labels.get(v['featureKey'],v['label']))+': non disponibile. Occorre completare:<ul>'+''.join('<li>'+html.escape(reason)+'</li>' for reason in v['missing'])+'</ul></li>' for v in missing)
    return '<details class="notice feature-availability"><summary>Disponibilità degli strumenti: '+str(len(missing))+' '+('funzione non disponibile' if len(missing)==1 else 'funzioni non disponibili')+'</summary><ul>'+rows+'</ul><p><a href="data/availability.json">Dettagli dei dati mancanti (JSON)</a></p></details>'


def data_for_page(expansion, key, registry=None):
    if key == 'draft':
        source=expansion.data['statistics'].get('draft') or {}
        cards=[]
        for card in expansion.cards:
            cards.append({'id':card['id'],'name':card.get('full',card['name']),'cost':card['cost'],'mv':card['mv'],
                          'type':card['type'],'color':''.join(card['colors']),'oracle':card['oracle'],
                          'faces':card.get('faces',[]),'power':card.get('power'),'toughness':card.get('toughness'),
                          'image':card['image'],'url':card['url'],'set':card['set'],'number':card['number'],
                          'basic':card['basic'],'keywords':card['keywords'],'gih':None,'n':0,'alsa':None,'rarity':card['rarity']})
        identities=[{'id':card['id'],'name':card['name']} for card in cards]
        distinct={}
        for card in cards:distinct.setdefault(card['name'],card)
        cards=list(distinct.values())
        result={'cards':cards,'poolCards':cards,'pairs':[],'baseline':None,'date':expansion.data['cards'].get('date',''),**source}
        result['cards']=source.get('cards') or cards
        # Canonical names and card facts come from the active catalog, not a dated snapshot.
        pool_stats={c['name']:c for c in source.get('poolCards',[]) or []}
        result['poolCards']=[{**pool_stats.get(c['name'],{}),**c,
                              **{metric:pool_stats.get(c['name'],{}).get(metric,c[metric])
                                 for metric in ('gih','n','alsa')}} for c in cards]
        result['catalogDate']=expansion.data['cards'].get('date','')
        result['statisticsAvailable']=expansion.availability['draftStatistics']['available']
        result['statisticsDate']=source.get('date','') if result['statisticsAvailable'] else ''
        if not result['statisticsAvailable']:result['date']=''
        result['drill']={'guides':expansion.data['archetypes'],'contexts':{},'fields':[],'colors':{},'retrieved':'',**(source.get('drill') or {})}
        assistant_fields=('id','full','colors','cost','mv','type','rarity','basic','land','image','oracle',
                          'community','score','role','why','condition','build','keywords')
        assistant_cards=[{**{key:c.get(key) for key in assistant_fields},'name':c.get('full',c['name']),
                          'shortName':c['name'],'faces':[{'name':f.get('name',''),'mana_cost':f.get('mana_cost',''),
                          'type_line':f.get('type_line','')} for f in c.get('faces',[])]} for c in expansion.cards]
        result['assistant']={'cards':assistant_cards,'combos':[{'cards':c['cards']} for c in expansion.data['combos']],
                             'ratingsDate':expansion.data['ratings'].get('date','')}
        result['poolSource']=manual_pool_source(expansion, 'draft')
        if result['poolSource']:result['poolSource']['identities']=identities
        return result
    if key == 'discovery':
        discovery=expansion.data['discovery']
        requested={card['name'] for card in discovery.get('cards',[])}
        previews=list(discovery.get('previews') or [])
        known={card.get('name') for card in previews if card.get('image')}
        previews.extend(card for card in expansion.cards if card['name'] in requested and card['name'] not in known)
        previews=[{k:v for k,v in card.items() if k!='prospects'} for card in previews]
        return {'cards':[],**discovery,'previews':previews,'watchNames':{card['id']:card['name'] for card in expansion.cards}}
    if key == 'draft-engine':
        from expansion_data import load_expansions
        states={key:expansion.draft_event_availability(key) for key,event in expansion.data['limited']['events'].items() if event['kind']=='draft'}
        ready=[key for key,value in states.items() if value['available']]
        default='draft' if 'draft' in ready else ready[0]
        data=expansion.draft_format(default)
        data['defaultEvent']=default
        data['formats']={key:expansion.draft_format(key) for key in ready}
        words={1:'un',2:'due',3:'tre',4:'quattro',5:'cinque',6:'sei',7:'sette'}
        for key,profile in data['formats'].items():
            profile['summary']=event_summary(expansion,key)
            profile['intro']='Una sedia per te, '+str(words.get(profile['seats']-1,profile['seats']-1))+' avversari con un piano. Scegli come draftano e impara a leggere quello che ti lasciano.'
        data['unavailableFormats']=[{'name':expansion.data['limited']['events'][key]['name'],'missing':value['missing']} for key,value in states.items() if not value['available']]
        if registry is None:
            registry = load_expansions()
        data['unavailableFormats'] += [{'name':other.manifest['name'],'missing':other.availability['draftTable']['missing']} for other in registry if other.manifest['id']!=expansion.manifest['id'] and not other.availability['draftTable']['available']]
        return data
    data = catalog_data(expansion, include_prospects=key=='gallery')
    if key == 'simulator' and expansion.availability['sealedSimulator']['available']:
        data['format']=expansion.draft_format(expansion.default_event_id('sealed'))
    return data


def render_page(expansion, key, page, registry=None):
    content = confined(ROOT,page['template']).read_text(encoding='utf-8')
    content = render_tokens(content,expansion)
    if key in ('simulator','draft-engine'):
        event=expansion.default_event_id('sealed' if key=='simulator' else 'draft')
        model_notice=expansion.product_for(event).get('modelNotice') if event else None
        if model_notice:content=content.replace('<main>','<main><p class="notice" data-collation-model>'+html.escape(model_notice)+'</p>',1)
    if not expansion.availability['sentiment']['available']:
        content=re.sub(r'(<section\b[^>]*\bid="sentiment")',r'\1 hidden',content,count=1)
    data = {} if '/preview/' in page['template'] else data_for_page(expansion,key,registry)
    if page.get('editorialPrefix'):
        prefix=page['editorialPrefix']
        fragments=expansion.data['guides'].get('fragments',{})
        editorial=''.join(render_tokens(value,expansion) for name,value in fragments.items() if name.startswith(prefix+'.panel-') or name==prefix+'.examples')
        if editorial:content=content.replace('</main>','<details class="notice"><summary>Approfondimenti e sequenze del set</summary>'+editorial+'</details></main>',1)
    for marker in ('__DATA__','__DRAFT_DATA__','__DISCOVERY_DATA__','__DRAFT_ENGINE__'):
        content = content.replace(marker,js(data))
    runtime = '<script>const EXPANSION_CONFIG='+js(expansion.runtime())+';</script>'
    if key in ('draft-engine','simulator'):
        runtime += '<script src="collation.js"></script><script src="draft-policy.js"></script>'
    content = content.replace('</head>',runtime+'</head>',1)
    if key=='simulator' and expansion.manifest['presentation']['style']=='atlas':
        content = content.replace('<script src="simulator.js">','<script src="draft-engine.js"></script><script src="simulator.js">')
    # Historical presentation adapters remain, but all identity and navigation are configured.
    style='atlas' if '/atlas/' in page['template'] else 'preview' if '/preview/' in page['template'] else expansion.manifest['presentation']['style']
    presentation={**expansion.manifest['presentation'],'style':style}
    content = shell(content,key,expansion={**expansion.manifest,'presentation':presentation,'sentimentAvailable':expansion.availability['sentiment']['available'],'storageNote':expansion.data['ui'].get('storageNote','Pool e carte osservate si salvano in questo browser.')})
    content = configured_routes(content,expansion)
    if page.get('controllerPage'):
        content=content.replace('data-page="'+key+'"','data-page="'+page['controllerPage']+'"',1)
    if page.get('manualPool'):
        content=content.replace('class="site-layout ', 'class="site-layout atlas-manual ',1)
    notice = availability_notice(expansion,key)
    if key=='set':
        ready=sum(value['available'] for value in expansion.availability.values())
        notice+='<details class="notice feature-availability"><summary>Strumenti del set: '+str(ready)+' disponibili, '+str(len(expansion.availability)-ready)+' da completare</summary>'+availability_table(expansion)+'</details>'
        hero=expansion.data['guides'].get('fragments',{}).get('set.hero')
        if hero and '/atlas/' in page['template']:
            notice+='<details class="notice"><summary>Informazioni sull’espansione</summary>'+render_tokens(hero,expansion)+'</details>'
    if notice:
        content = content.replace('</main>',notice+'</main>',1)
    if re.search(r'__(?:DATA|DRAFT_DATA|DISCOVERY_DATA|DRAFT_ENGINE)__|\{\{(?:fragment|route):',content):
        raise ValueError(f'{expansion.manifest["id"]}/{key}: segnaposti non risolti')
    return content


def unavailable_page(expansion,key,label,feature):
    details = []
    kind = {'draft-engine':'draft', 'simulator':'sealed'}.get(key)
    for event_id, event in expansion.data['limited']['events'].items():
        if event['kind'] != kind:
            continue
        coverage = expansion.event_coverage(event_id)
        product = expansion.product_for(event_id)
        details.append('<h2>'+html.escape(event['name'])+'</h2>')
        details.append(f"<p>{event['packsPerPlayer']} buste per giocatore, prodotto {html.escape(product['name'])}. Minimo {event['minDeckSize']} carte nel mazzo.</p>")
        if 'bots' in coverage:
            bots = coverage['bots']
            details.append(f"<p>Nel catalogo ci sono {len(bots['archetypes'])} archetipi e {bots['catalogRated']} carte non base con voto su {bots['catalogNonbasic']}. La composizione delle buste determina quali voti servono ai bot.</p>")
        route = 'workbench' if kind == 'draft' else 'pool'
        page = expansion.manifest['presentation']['pages'].get(route)
        if page and page.get('manualPool'):
            from urllib.parse import quote
            url = page['url']+'?mode='+quote(event_id,safe='')
            details.append('<p><a href="'+html.escape(url,quote=True)+'">Inserisci il pool manualmente</a></p>')

    return shell('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(expansion.manifest['name']+' · '+label)+'</title></head><body><main><h1>'+html.escape(label)+'</h1><p>Questo strumento richiede dati ancora incompleti per questa espansione.</p><p><a href="'+html.escape(expansion.manifest['presentation']['pages']['gallery']['url'],quote=True)+'">Consulta il catalogo delle carte</a></p>'+''.join(details)+availability_notice(expansion,key)+'</main></body></html>',key,expansion={**expansion.manifest,'minimal':True})


def build(expansion, dest, registry=None):
    dest.mkdir(parents=True,exist_ok=True)
    pages = expansion.manifest['presentation']['pages']
    # Every expansion exposes the same feature contract, including unavailable tools.
    if 'draft-engine' not in pages:
        pages['draft-engine']={'label':'Tavolo Draft con bot','url':'draft-engine.html','template':'templates/atlas/draft-engine.html'}
    # A presentation cannot hide a ready shared feature. Keep the lightweight
    # preview pages until their real inputs exist, then use the common renderer.
    prepare_shared_pages(expansion)
    page_requirement = {'draft-engine':'draftTable','simulator':'sealedSimulator',
                        'gallery':'catalog','analysis':'analysis'}
    written = set()
    for key,page in pages.items():
        if 'template' not in page: continue
        feature = page_requirement.get(key) if '/atlas/' in page['template'] else None
        if feature and not expansion.availability[feature]['available']:
            content = unavailable_page(expansion,key,page['label'],feature)
        else:
            content = render_page(expansion,key,page,registry)
        filename = page['url'].split('#')[0]
        if filename in written: raise ValueError('Due pagine scrivono lo stesso URL: '+filename)
        (dest/filename).write_text(content,encoding='utf-8');written.add(filename)
    # Runtime preview data keeps its existing DOM contract; the document is the same catalog.
    runtime_catalog=catalog_data(expansion,include_prospects=expansion.manifest['presentation']['style']=='preview')
    preview = {**expansion.data['cards'],'cards':runtime_catalog['cards'],
               'statisticsNotice':runtime_catalog.get('statisticsNotice'),
               'catalogWinRates':runtime_catalog['catalogWinRates'],
               'catalogPerformance':runtime_catalog['catalogPerformance'],
               'prospectSources':runtime_catalog['prospectSources']}
    (dest/'expansion-data.js').write_text('const DATA='+js(preview)+';\n',encoding='utf-8')
    for pattern in ('*.css','*.js'):
        for path in ROOT.glob(pattern):
            shutil.copy2(path,dest/path.name)
    # Publish only explicitly selected public documents and assets.
    public = dest/'data';public.mkdir()
    (public/'expansion.json').write_text(js({**expansion.manifest,'$schema':'../../../schemas/expansion.schema.json'}),encoding='utf-8')
    (public/'runtime.json').write_text(js(expansion.runtime()),encoding='utf-8')
    for key,path in expansion.manifest['datasets'].items():
        value=expansion.data.get(key)
        if isinstance(value,dict) and '$schema' in value:
            (public/(key+'.json')).write_text(js({**value,'$schema':'../../../schemas/'+key+'.schema.json'}),encoding='utf-8')
        elif key in ('cards','printings'):(public/(key+'.json')).write_text(js({'$schema':'../../../schemas/'+key+'.schema.json',**value}),encoding='utf-8')
        else:shutil.copy2(confined(expansion.directory,path),public/(key+'.json'))
    (public/'availability.json').write_text(js(expansion.availability),encoding='utf-8')
    for name in expansion.manifest.get('assets',[]):
        source = confined(ROOT,name)
        if source.is_dir(): shutil.copytree(source,dest/source.name)
        else: shutil.copy2(source,dest/source.name)
    return written


def prepare_shared_pages(expansion):
    pages=expansion.manifest['presentation']['pages']
    routes={
        'draft':('draftGuide','draftStatistics','draftDrilldown','pickGuide','pickBaits','pickDecisions','draftCombos'),
        'combos':('combos',),'discovery':('discovery',),
        'analysis':('analysis',),'simulator':('sealedSimulator',)}
    for key,features in routes.items():
        page=pages.get(key)
        if page and '/preview/' in page.get('template','') and any(expansion.availability[f]['available'] for f in features):
            if key=='draft':
                pages.setdefault('workbench',{'label':'Pool e mazzo Draft','url':'draft-workbench.html','template':page['template'],'controllerPage':'draft'})
                for _,members in expansion.manifest['presentation']['groups']:
                    if 'draft' in members and 'workbench' not in members:members.append('workbench')
            if key=='simulator':
                pages.setdefault('practice',{'label':'Prova il mazzo','url':'practice.html','template':page['template'],'controllerPage':'simulator'})
                page['label']='Simulatore Sealed'
                for _,members in expansion.manifest['presentation']['groups']:
                    if 'simulator' in members and 'practice' not in members:members.append('practice')
            page['template']='templates/atlas/'+key+'.html'
            page['editorialPrefix']=key
    if 'strategy' not in pages:
        pages['strategy']={'label':'Guida Sealed','url':'strategy.html','template':'templates/shared/sealed-guide.html'}
        for _,members in expansion.manifest['presentation']['groups']:
            if 'pool' in members and 'strategy' not in members:members.append('strategy');break
