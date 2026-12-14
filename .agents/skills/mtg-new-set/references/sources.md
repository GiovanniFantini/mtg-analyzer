# Fonti riusabili e limiti di acquisizione

I casi di Reality Fracture descrivono le acquisizioni storiche di ottobre 2026. La matrice va confrontata con le versioni degli importatori presenti nel checkout. Descrive fonti già usate e procedure disponibili, senza affermare che tutte le pagine esistano per un set futuro o siano ancora accessibili. L’inventario offline legge il dataset `sources` di ogni manifest e i file `source-audit.json` e `fetch-audit.json` direttamente nelle cartelle di ricerca riconosciute. Elenca separatamente i file delle cartelle e i download locali. Non estrae automaticamente URL da tutti gli asset o dalle osservazioni delle carte. Se un registro o audit illeggibile interrompe l’inventario, proseguire la valutazione sui registri leggibili pertinenti, segnalando il file problematico e la copertura parziale. Dopo modifiche allo script eseguire `python -m unittest test_new_set_sources.py` dalla radice.

Per ciascuna stringa HTTP(S) trovata come chiave o valore, `location` distingue le due origini. `pointer` identifica il valore JSON, anche quando la chiave è l’URL. `recordedMetadata` riporta il contesto dell’oggetto diretto identificato da `metadataPointer` (stringa vuota per la radice, `null` in assenza di oggetto diretto). Non attribuire automaticamente stato o data a ogni link del record. Controllare anche `invalidDownloads` per URL assenti, vuoti, di tipo errato, spazi esterni e caratteri di controllo grezzi. Verificare manualmente `unresolvedDownloads` per riferimenti dalla radice, con dominio preceduto da `//` o con altri schemi, che lo script non apre. Per i download relativi, `existingFiles` elenca candidati interni al repository cercati dalla cartella del manifest e dalla radice dopo decodifica del percorso URL, senza query e frammento. Verificare a parte quale file viene servito. I riferimenti con `parseError` entrano nel conteggio storico e vanno verificati prima del riuso. I metadati storici non attestano la disponibilità online.

Per confrontare la proprietà delle cartelle senza modificare i manifest, eseguire dalla radice con Python sostituendo lo slug candidato. Per ogni variazione verificare la provenienza delle acquisizioni prima di registrare il set.

```python
from pathlib import Path
from runpy import run_path

script = run_path('.agents/skills/mtg-new-set/scripts/inventory_sources.py')
owner = script['research_owner']
slugs = [m['id'] for _, _, m in script['registered_manifests'](Path.cwd())]
candidate = 'demo-20261214-audit'
for folder in Path('research').glob('*'):
    if folder.is_dir():
        before = owner(folder.name, slugs)
        after = owner(folder.name, slugs + [candidate])
        if before != after:
            print(folder, before, after)
```

## Matrice per funzionalità

| Funzione o dato | Fonti usate o riferimenti da consultare | Destinazione e requisito | Acquisizione disponibile e limite |
| --- | --- | --- | --- |
| Catalogo, ricerca, filtri generali, immagini, Oracle | Scryfall; Wizards per release notes, meccaniche e galleria ufficiale | `cards.json`, `printings.json`: identità, facce, proprietà, legalità e copertura | Snapshot Scryfall salvati in ricerca; paginare integralmente e rimappare le stampe. Gli script di ricerca datati non costituiscono un importatore generico di un set nuovo. |
| Legalità e regole | Wizards: release notes, banlist e pagine formati; Oracle verificato con fonti ufficiali, Scryfall come ausilio; CR/MTR/IPG/JAR ufficiali secondo necessità | Campi `legalities`, contenuti e fonti; data di verifica e REL quando pertinente | Ricerca e verifica manuale/assistita. Le carte ospiti conservano legalità proprie. Non riusare una banlist datata come attuale. |
| Draft/Sealed simulati e replay | Wizards: pagina Collecting del prodotto e documentazione evento | `products.json`: gruppi, slot, trattamenti, pesi documentati; `limited.json`: regole di ciascun evento; stampe complete | Modellazione dichiarativa assistita. I dati di un prodotto non definiscono automaticamente un evento. Se composizione o probabilità necessarie mancano, collazione incompleta e funzione non pronta. |
| Voti Limited, pick guide, bait e decisioni | Draftsim, MTG Arena Zone, Limited Resources, LimitedMTG, autori di review, tier list e commenti pertinenti conservati in `sources.links` | `ratings.json`, `guides.json`, `sentiment.json`, con scala, autore, data e contesto | Lettura/estrazione assistita; nessun importatore universale delle recensioni. Se mancano voti coerenti, non usare una previsione Constructed o una WR come voto Limited. |
| Archetipi, sinergie, combo e assistenza pool | Wizards/Oracle, guide Draftsim e Limited Resources, LimitedMTG, osservazioni 17Lands e analisi editoriali verificate | `archetypes.json`, `combos.json`, `guides.json`; identità delle carte e sequenze concrete | Ricerca/editoria assistita e verifiche Oracle. Le euristiche del pool non sono un interprete completo di ogni nuova meccanica. |
| Statistiche Draft e drilldown | 17Lands Card Data, Color Ratings, definizioni metriche | `statistics.json: draft`, separando Premier/Traditional/Quick, colori e finestra temporale; drilldown richiede i propri contesti e data | `fetch_draft_drilldown.py` acquisisce FRA con output datato fisso: non lanciarlo per un nuovo set. Preparare acquisizione parametrizzata separata e normalizzazione coerente con `docs/statistics.md`. Set non presente su Arena o campioni assenti possono impedirne la disponibilità. |
| WR Sealed | 17Lands Public Game Data, evento `Sealed` se disponibile per il prodotto | `statistics.sealed.externalSources`, provenienza e campione propri | Seguire `docs/statistics.md`. Senza dati idonei mantenere N/D con motivo. Non trasferire dati Draft. |
| WR e altre metriche Untapped | Untapped Card Data, celle pubbliche e filtri realmente selezionati | `statistics.draft.externalSources.untapped`, `sources.externalStatistics.untapped` | `import_untapped_statistics.py` normalizza offline una cattura browser. Vedere sotto: conserva assunzioni specifiche dello snapshot FRA. |
| Tier statistici Untapped | Untapped Pick Order, tiering In Hand WR | `ratings.cards.<catalogId>.untappedPickOrder`, `sources.externalRankings.untappedPickOrder` | `import_untapped_pick_order.py`: importatore offline parametrizzato per espansione; richiede pagina e struttura dei tier supportate. Low Match Volume non equivale a F. |
| Discovery, adozione Constructed e prospettive per carta | Magic.gg Metagame Mentor, Postboard, MTGDECKS, MTGGoldfish, PauperPilot; Cards Realm per review | `discovery.json`, `cards[].prospects`, `sources.research.sources`, prove per formato e data | Per gli indici usare liste ufficiali e metodo di `docs/statistics.md`. Distinguere risultati documentati e previsioni. Prezzi eventualmente presenti negli aggregatori non sono fonti ammesse per nuovi prezzi. |
| Commander e cEDH | EDHREC, EDHTop16, Cards Realm, DeckCortex; Duel Commander Meta per il proprio formato | Osservazioni distinte in `prospects`; eventuale appendice Commander dichiarata negli asset | Le inclusioni EDHREC non sono una WR; cEDH e Duel non sono equivalenti al Commander generico. Le carte dei precon non entrano automaticamente nel pool Limited. |
| Prezzi per carta | Esclusivamente Cardmarket per i nuovi dati | `cards[].prospects.price`, `prices.references`: stampa, data, euro, metrica e filtri reali | Catture browser/listini/schede prodotto e normalizzazione assistita; nessun client universale già pronto. Senza filtro verificato, `From` non certifica nonfoil o foil. Accesso bloccato significa dato mancante. |
| Valore atteso box | Cardmarket e collazione ufficiale specifica del prodotto | Modello `prices.json` completo di varianti/finiture/ospiti e ipotesi; `docs/economics.md` | Riferimenti per carta non abilitano da soli il box. Costi personali e file `ev-*` restano privati e non sono input di una nuova espansione. |
| Pool, importazione/esportazione e salvataggi | Dati locali del catalogo e regole dell'evento | Manifest `storage`, identità/quantità, isolamento del set e backup incompatibili | Motori condivisi già presenti. Non richiedono una fonte di risultati torneo, ma catalogo e profilo devono essere coerenti. |
| Gestione iscritti, turni, timer e classifica | Regole evento e policy Wizards aggiornate; configurazione organizzatore | Stato del torneo indipendente da catalogo e collazione, con eventuale riferimento al set | Verificare il contratto e la funzione effettivamente implementati. Non subordinare l'organizzazione di un torneo alla presenza di rating o statistiche del set. Il gestore locale non dimostra integrazione con i sistemi ufficiali Wizards. |

## Dove si trovano le fonti di Reality Fracture

- `expansions/reality-fracture/sources.json` conserva `links`, `research.sources`, provenienza collazione, `externalStatistics` ed `externalRankings`. `research.publishers` elenca quindici editori/servizi nello studio del 22 ottobre: Cardmarket, Cards Realm, DeckCortex, Draftsim, Duel Commander Meta, EDHREC, EDHTop16, EchoMTG, MTG Arena Zone, MTGDECKS, MTGGoldfish, PauperPilot, Postboard, Scryfall, Wizards / Magic.gg. Non tutti hanno lo stesso ruolo né forniscono un dato per ogni carta. EchoMTG resta una fonte storica di contesto, mai un sostituto per nuovi prezzi Cardmarket.
- `research/reality-fracture-20261022/fetch-audit.json` registra esiti e hash delle acquisizioni; gli altri JSON della stessa directory conservano cataloghi Scryfall, prove Limited/Constructed/Commander/cEDH, osservazioni Cardmarket e limiti. `assessment-summary.json` è un riepilogo datato, non una promessa di completezza attuale.
- `research/reality-fracture-20261023/untapped-card-data-dom.json` e il relativo snapshot normalizzato conservano l'aggiornamento pubblico delle metriche. `research/reality-fracture-20261027/untapped-pick-order-dom.json` e snapshot relativo conservano i tier.
- Gli snapshot 17Lands e Oracle possono essere dichiarati in `sources.downloads` o negli asset del manifest alla radice. Verificare l'esistenza effettiva dei file sul checkout prima di promettere riproducibilità.
- `research_fra_prospects_20261022.py`, `research_star_trek_20261027.py`, `research_star_trek_20261028.py` conservano esempi di acquisizione. Hanno URL, codici, cartelle e date specifiche: non sono comandi da eseguire per inserire un nuovo set. Gli HTML grezzi possono risiedere in cache temporanee non incluse nel repository: URL e hash non ricostruiscono una pagina storica.

## Importazioni statistiche

Per le WR GIH usare `import_public_game_statistics.py` con `--slug`, `--event` e una cartella `--output` nuova. Senza `--apply` si acquisiscono i dati senza aggiornare il catalogo. Per integrare i risultati, se autorizzato, seguire `docs/statistics.md` mantenendo i filtri di set ed evento. Verificare che il set sia supportato e che il prodotto Arena corrisponda. Distinguere Premier, Traditional, Quick, Pick-Two e Sealed, senza confondere i file pubblici con la tabella live o il drilldown. Verificare denominatori, filtri, attribuzione, carte non abbinate, esclusioni e riferimenti statistici dei bot prima e dopo l’integrazione.

Per gli indici Constructed controllare eventi, formati e finestre di `research_tournament_lists.py` e `integrate_tournament_prospects.py`. Verificare l’ambito reale delle scritture prima di usare `--apply`. Se uno strumento elabora più set, eseguirlo in una copia isolata e integrare solo i risultati autorizzati con le relative dipendenze. Seguire i controlli documentati in `docs/statistics.md`.

## Importazioni Untapped

Entrambi gli importatori leggono una cattura locale e accettano `--expansion expansions/<slug>`. Senza `--apply` producono lo snapshot normalizzato e non aggiornano i dataset; lo snapshot è comunque una scrittura locale. Ispezionare il formato delle catture esistenti e il codice prima dell'uso.

```sh
python import_untapped_pick_order.py research/<slug>-<AAAAMMGG>/untapped-pick-order-dom.json --expansion expansions/<slug>
python import_untapped_statistics.py research/<slug>-<AAAAMMGG>/untapped-card-data-dom.json --expansion expansions/<slug>
```

Verificare che sorgente, set, filtri, file di destinazione e identità corrispondano al manifest. Gli importatori Untapped usano nomi di dataset fissi. Con dati già acquisiti o percorsi diversi controllare i conflitti prima delle scritture. Solo nel mandato di integrazione, dopo la revisione del risultato, ripetere il comando pertinente con `--apply` e verificare insieme dati e provenienza. Questi sono modelli di comando: sostituire i segnaposto con percorsi reali.

L'importatore Card Data attuale fissa colonne e stato pubblico/bloccato, descrive Premier Draft/Bronze-Platinum/Latest Event e considera Included WR costantemente zero e sospetta nello snapshot FRA. Per altri filtri, layout o dati differenti occorre prima adeguare e verificare l'importatore condiviso con contesto e controlli corretti, senza cambiare il significato degli snapshot storici. Non forzare dati validi a zero per farli passare. Il Pick Order richiede `tiering: In Hand WR`, dominio Untapped, nomi riconosciuti e tier supportati.

Per una nuova acquisizione browser registrare testo/celle pubbliche, URL delle carte, filtri, date e paginazione o scorrimento completo. Non assumere che il numero di righe montate nel DOM equivalga al catalogo totale. Conservare valori bloccati/assenti e anomalie senza inventare sostituti; confrontare carte osservate e carte con ciascuna metrica, incluse ospiti.

## Cosa deve fare l'agente per il set successivo

Usare i riferimenti inventariati come piste da verificare. Cercare le pagine del nuovo set presso i provider pertinenti, verificare accesso e contesto, acquisire e abbinare l'intero catalogo richiesto. Un indice di recensioni o una shell HTML senza righe non è una recensione letta o una tabella acquisita. Applicare la copertura estesa richiesta dalla skill mtg-research quando il mandato è uno studio completo; non imporla al solo inserimento tecnico del set.

Per ogni funzione incompleta consegnare il campo mancante e una richiesta concreta, per esempio: composizione ufficiale Play Booster per la simulazione; snapshot Premier Draft con filtri e campioni per la WR; recensioni Limited attribuite per i voti; prezzi Cardmarket delle finiture ammesse per il box. Se il provider non tratta quel set, dichiararlo e mantenere utilizzabili le altre funzioni.
