# Prezzi e valore atteso dei box

Procedura da leggere per aggiornamenti economici e calcoli di ricavo. Il contratto per l'analisi completa delle carte parte dalla skill [mtg-research](../.agents/skills/mtg-research/SKILL.md).

Per integrare i dati usare il [contratto di prospects e prezzi](architecture.md#analisi-per-carta-e-prezzi): `cards[].prospects.price`, `prices.json.references` e registro delle fonti hanno ruoli distinti. Non usare il resoconto storico come definizione dei campi correnti.

## Rilevazione dei prezzi

Usare esclusivamente Cardmarket per nuove valutazioni e aggiornamenti. Di norma acquisire il minimo richiesto `From` in euro; conservare prodotto/stampa, variante, finitura, data, URL e filtri effettivi. Tenere distinti `From`, Price Trend, medie e ricavo realizzato. Un minimo senza filtro di finitura non è un prezzo non foil o foil. Lingua, condizioni, paese del venditore e spedizione restano espliciti; non attribuire filtri non applicati.

Se il lettore web riceve 403, provare la normale navigazione nel browser, rispettando i limiti di accesso. Dati ancora bloccati restano mancanti. Scryfall può fornire Oracle, immagini, identità e legalità, mai sostituire un prezzo Cardmarket mancante. Gli snapshot economici storici misti restano archiviati con la propria metodologia.

Confrontare soltanto prodotto, metrica e filtri omogenei. Valori storici esclusi da una soglia e finiture non rilevate restano mancanti, non zero. Separare cambiamenti di prezzi, fonti e modello. Dove il confronto non è possibile dichiararlo.

Quando la scheda prodotto viene letta dopo il listino, a parità verificata di prodotto, metrica e filtri, usare quella lettura diretta successiva come riferimento attivo e conservare entrambe le osservazioni negli snapshot. Registrare l'ordine delle acquisizioni: questa precedenza non vale automaticamente per una scheda più vecchia di un listino nuovo, né consente confronti fra finiture o metriche diverse. Se identità, filtri o cronologia non sono verificabili, mantenere esplicita l'incertezza.

## Monitoraggio manuale per espansione

La pagina `prices.html` usa le medie Cardmarket in euro a 1, 7 e 30 giorni del prodotto e le corrispondenti serie foil. La serie standard conserva il filtro `any`. Ogni espansione include una stampa di riferimento per carta del suo catalogo principale cartaceo, senza set ospiti. Le carte senza valore nella finestra selezionata sono escluse dalla media e dalla mediana. Un prezzo esplicito pari a zero conta come osservazione. Il confronto percentuale fra due date usa solo gli stessi ID prodotto, stessa metrica e stessa finitura in entrambe, con denominatore positivo. Le colonne 7 e 30 giorni descrivono finestre sovrapposte, non una variazione storica.

Nel sito, aprire «Aggiorna prezzi», scaricare la [guida Magic originale](https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_1.json) e selezionare il JSON. Il file viene letto localmente, senza caricamento sul server. L'importazione verifica formato e copertura sui prodotti già abbinati, non può certificare l'autenticità del file scelto. Lo storico importato è in IndexedDB per origine e profilo del browser. Un aggiornamento del sito per la stessa data ha precedenza nella visualizzazione. Per ritrovare le letture su un altro dispositivo conservare e reimportare i file ufficiali.

Per aggiungere una rilevazione al repository eseguire manualmente `python market_prices.py` e poi `python build_site.py`. In alternativa `--directory` accetta una cartella contenente guida e [catalogo dei singoli](https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_1.json) originali. La build rimane offline. I file giornalieri in `market/` conservano data ufficiale, data di acquisizione, URL, impronte, unità, filtri, nomi dei campi e valori per prodotto. Un ID assente o una quotazione nulla non danno luogo a stime sostitutive. Date duplicate, copertura in forte calo e guide arretrate non sovrascrivono lo storico.

La tabella `market/products.json` collega lo UUID della stampa a ID prodotto, ID espansione Cardmarket e nome del prodotto. Gli abbinamenti iniziali usano `cardmarket_id` dai cataloghi Scryfall e il riscontro nel catalogo ufficiale del 14 dicembre 2026. Per nuove stampe verificare nuovamente tale associazione. Scryfall fornisce solo identità e immagini. La guida prezzi è datata dal campo `createdAt` di Cardmarket e può precedere la data di acquisizione. Il monitor è indipendente dai minimi From, dalle previsioni economiche e dal valore del box.

Entrambi gli importatori rifiutano duplicati dei prodotti monitorati, date future e guide senza quotazioni. Richiedono almeno il 95% degli ID abbinati e, per ogni serie, almeno il 95% dei prodotti già quotati nella guida di riferimento ancora presenti nel catalogo corrente. Gli zeri espliciti contano. Il riferimento è la data precedente disponibile. Per un'importazione locale antecedente all'intero archivio si usa la prima data disponibile. La soglia è un controllo prudenziale del progetto. Un file respinto non sostituisce le letture salvate.

Il comando Python riserva l'archivio con `market/.refresh.lock` durante l'aggiornamento. Se si interrompe in modo anomalo, verificare che nessuna importazione sia in corso prima di rimuovere un eventuale blocco residuo. Nel browser, se un'altra scheda aggiunge una data durante la validazione, ricaricare e ripetere l'importazione.

Eseguire `python -m unittest test_market_prices.py` e `node verify-market-browser.cjs` con le [variabili per le prove browser](verification.md) e il sito servito da `dist/`. Le date sintetiche esistono solo nei contesti temporanei dei test.

## Calcolo del box

1. Cercare e leggere snapshot e JSON più recenti, comprese osservazioni e analisi per carta, senza limitarsi a una proprietà chiamata `findings`. La data di ricerca non attesta un aggiornamento completo del modello.
2. Identificare prodotto, numero di buste, lingua, costo totale confermato e soglia di vendita. Per il contesto personale Reality Fracture leggere `docs/local/reality-fracture-box.md`, se presente, senza richiedere di nuovo i dati già registrati.
3. Verificare la collazione ufficiale e separare percentuali pubblicate da ipotesi. Escludere trattamenti appartenenti ad altri prodotti. Controllare copertura di base, varianti ammesse, foil e carte ospiti.
4. Non aggiornare il valore atteso del box con una rilevazione che non copre le finiture e varianti necessarie. Mantenere mancanti, zeri osservati e valori esclusi dalla soglia distinti.
5. Verificare le commissioni correnti; calcolare lordo, commissioni, netto e differenza dal costo. Dichiarare ipotesi di vendita, costi esclusi e arrotondamenti. Il modello storico assume vendita di tutte le carte sopra soglia e non include materiali o tempo.
6. Spiegare scarti inattesi verificando calcolo e copertura, con esempi di carte e versioni. Gli intervalli di sensibilità del valore atteso non sono intervalli di confidenza sul ricavo di un box e non dimostrano probabilità di profitto.
7. Salvare input e risultati datati senza sovrascrivere gli snapshot precedenti, con procedimento riproducibile. Distinguere analisi privata, integrazione nel sito e pubblicazione verificata. I file `ev-*` sono esclusi da Git.

## Prospettive delle singole

Collegare gli scenari a domanda di gioco documentata, offerta delle ristampe e movimenti Cardmarket verificati. Separare osservazioni e scenari condizionali con orizzonte e confidenza espliciti. Non inventare target, liquidità, volumi o probabilità di rialzo/profitto. Aggiornare prezzi delle schede, ricalcolare il box e pubblicare sono risultati distinti.

Quando viene chiesto se tutti i prezzi sono aggiornati, riportare copertura per base, varianti, foil e ospiti, date, filtri e lacune, specificando la destinazione dell'aggiornamento. Un prezzo di prodotto senza filtro non certifica entrambe le finiture.
