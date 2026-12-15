# Bot contestuali predefiniti, 14 dicembre 2026

Intervento locale sul motore condiviso. Ogni nuovo tavolo idoneo usa la v4, con scelta esplicita dei classici. La ripresa mantiene la versione del record. La revisione funzionale dei bot v4 è cambiata. Un replay v4 diverso viene rifiutato, può essere esportato e richiede una copia integrale verificata prima della sostituzione. Le sole differenze LF/CRLF dei medesimi tre sorgenti sono equivalenti.

## Verifiche indipendenti

Sessioni separate senza storia ereditata. Per ogni giro i quattro revisori hanno ricevuto la stessa consegna e gli stessi file in sola lettura. Esecuzione a gruppi per il limite di concorrenza. I pareri sono rimasti nella conversazione del coordinatore. L’isolamento sul filesystem condiviso è procedurale. Le [impronte SHA-256](evidence.json) identificano i sorgenti locali oltre alla revisione Git. I revisori hanno esaminato la politica, le formule, il default e i replay. I test su dati compilati e browser sono stati eseguiti separatamente dal coordinatore. I modelli richiesti ed effettivamente utilizzati sono Sol (gpt-6.2-sol), Luna (gpt-6-luna), Terra (gpt-6.1-terra) e Astra (gpt-6.3-astra). Nella tabella OK indica assenza di rilievi confermati nell’esame svolto.

| Giro | Sol | Luna | Terra | Astra |
| --- | --- | --- | --- | --- |
| 1 | Capacità condivisa, filtri, costo totale, simboli C, sostituzioni di coppia | OK | Bersagli condivisi | Terre tappate, filtri, probabilità congiunta, documentazione |
| 2 | Ibridi a due generici, capacità fisica delle fonti, impronte storiche | OK | OK | Filtri non terra |
| 3 | Segnali al ritorno della busta, X con ibridi, fine riga | OK | OK | OK |
| 4 | Ordine delle abilità, consumo della risorsa condivisa | OK | OK | Terminatori misti |
| 5 | Turno dei produttori ibridi, limite del prior da documentare | OK | OK | OK |
| 6 | Produzione diretta delle terre con ricerca, ritorno alla configurazione, scritture da altre schede | OK | OK | OK |
| 7 | Mana intrinseco dei sottotipi base | OK | OK | OK |
| 8 | Pagamento della ricerca con fonti distinte | OK sulle formule, backup non verificato da Luna | OK, lettura statica | OK |
| 9 | Vincolo applicato anche a ricerche inattive | OK | OK, lettura statica | Ordine dei simboli ibridi nello splash |
| 10 | Attivazione da pagare nello stesso campione | OK | OK | OK |
| 11 | Ciclo terra non utilizzabile nel divisore | OK | Precisazione documentale sul default | OK |
| 12 | Mana totale nel confronto delle terre. Duplicati scartati dopo prova del validatore | OK | OK | OK |
| 13 | Chiavi GW/WG e conteggi dei sottocampioni | OK | OK | Conteggi dei sottocampioni |
| 14 | Totali principali per riga GIH, idoneità nulla | OK | OK | OK |
| 15 | Candidata assente dal riepilogo del piano conservato | OK | OK | OK |
| 16 | Intervalli di saturazione frazionari | OK | OK | OK |
| 17 | Ritorno della busta iniziale, somma delle coorti per colori principali | OK | OK | OK |
| 18 | Pagamento generico degli ibridi al primo turno e vittorie con denominatore assente | OK | OK | OK |
| 19 | OK | OK | OK, lettura statica | OK |

## Criteri e verifiche mirate

- Il costo {2/W} non permette la modalità a due mana al primo turno. Quando il costo ridotto è pagabile con W, altre terre in mano non impediscono di usare il simbolo. La soglia del 65% per lo splash riguarda l’accesso ai simboli. La verifica del costo complessivo richiede fattibilità e il punteggio stima la probabilità congiunta al turno nominale. Non è una promessa del 65% di lanci.
- Se una nuova ricerca peggiora la configurazione precedente, il riepilogo conserva l’intero pool. La candidata risulta esclusa dal main e, quando idonea, compare nella sideboard BO3.
- Nessuno dei 22 eventi ha la copertura completa per i bonus espliciti di sinergia. Le prove su risorse contese e valori frazionari usano fixture. Dal giro 17 è disponibile anche l’[estratto di copertura](coverage.json) dei profili compilati. Il calcolo arriva al massimo sul valore di saturazione dichiarato, anche quando dista meno di una unità dalla soglia.
- I contesti sono normalizzati in ordine WUBRG. Un contesto duplicato con ordine diverso viene rifiutato. Il validatore confronta i risultati per carta anche con le vittorie e sconfitte totali pubblicate. Rifiuta una dichiarazione di idoneità nulla come richiesto dallo schema. Le vittorie e le sconfitte di ciascun sottoinsieme vengono confrontate con quelle disponibili nel campione padre, anche nella prima partita BO3. Verifiche su casi artificiali e dati reali.
- Il dodicesimo giro ha riprodotto il conteggio di righe duplicate chiamando direttamente la funzione di calibrazione. La build passa prima da `expansion_data.py` e `statistics_data.py`. Ho inserito otto copie della stessa identità in memoria, separatamente in una coorte principale, in WU e nella prima partita. Tutti e tre gli input sono stati respinti. Nessuna seconda regola aggiunta. Dal tredicesimo giro il pacchetto contiene anche il validatore.
- Nel confronto preliminare fra terre disponibili subito e terre ritardate si verifica anche il totale di mana necessario, escludendo l’uso della carta stessa. Con 23 magie da un mana generico il test richiede 17 basi. L’accesso al primo turno sale dal 98,14% al 98,69% rispetto a una base sostituita da una terra che cerca una base tappata.
- Le verifiche sui simboli usano code ipergeometriche ed enumerazione indipendente di mani piccole. Il calcolo considera insieme il numero di fonti e la possibilità di assegnare i simboli. In un mazzo di 40 carte con 9 fonti bianche e 8 blu separate, su 8 carte viste la probabilità di averne almeno una per tipo è `1 - (C(31,8)+C(32,8)-C(23,8))/C(40,8)`, pari al 76,70%.
- Filtri, ricerca e produttori hanno test distinti. Una terra stappata che produce C e cerca una base tappata conserva la fonte C al turno uno. La ricerca non crea capacità fisica aggiuntiva oltre ai bersagli. L’attivazione esclude la terra stessa. Con una sola Pianura, una ricerca a pagamento e nessun altro mana, l’accesso a W al turno tre passa dal 36,81% al 22,50% (9/40). Una ricerca inattiva non vincola le altre fonti. Le carte con ciclo terra competono per ciascun bersaglio raggiungibile nel turno considerato. Nei 22 eventi esaminati le 16 ricerche non ristrette hanno costo T (13) o 1,T (3). I casi con doppio simbolo sono regressioni sintetiche. Anche il caso della Pianura con abilità a pagamento è sintetico e non ha alterato i profili dei set correnti.
- Il limite del voto standardizzato a ±2,5 è intenzionale e ora documentato e verificato con un estremo. Le statistiche richiedono coorti e prodotti pertinenti. Quando mancano, rimane il ripiego editoriale. L’ordine delle abilità e degli alias dei colori non deve cambiare il valore iniziale.
- Il confronto marginale considera le carte sostituite una volta, limita l’uso delle risorse e non somma due volte lo stesso segnale di una busta ricevuta. La ricerca Pick-Two considera il valore congiunto con un insieme limitato di alternative. Il criterio di negazione è verificato anche a ordine invertito.
- Una scheda rileva una modifica già intervenuta sulla chiave locale prima di scrivere e conserva la sessione in memoria. Questo controllo non è una transazione atomica fra schede.

## Prove sulla revisione finale

- Build offline con `python build_site.py` riuscita su 22 espansioni, 304 pagine HTML e collegamenti locali. NAU rimane fuori dalla simulazione. La copertura dei bot è di 22 eventi su 21 espansioni. Il prodotto OM1 è quello di allenamento. I contenuti incompleti non sono stati completati con voti o dati inventati.
- `python -m unittest test_expansion_data.py test_bot_profiles.py test_booster_model.py test_bot_statistics.py` ha superato 73 test. Superati anche `python verify-collation-contract.py`, `python verify-expansion-review.py` (19 scenari isolati), `node test-draft-statistics.cjs`, `node verify-expansions.cjs` e `node verify-contextual-profiles.cjs`.
- Superati gli script Node `verify-draft-<nome>.cjs` con i nomi mana, defaults, denial, async, worker, worker-client, production, policy-optimization, policy-regressions, policy, engine e bots. Il test di conservazione ha campionato 30.000 buste e verificato replay identico, 336 carte e nove strategie. Le 3.000 buste storiche di controllo coincidono.
- In Edge su sito locale, `verify-contextual-browser.cjs` ha controllato la selezione iniziale v4 e la ripresa dopo una scelta per [tutti gli eventi](browser.json), completando Star Trek Pick-Two. Superati anche `verify-expansion-browser.cjs`, `verify-draft-bots-browser.cjs`, `verify-draft-worker-browser.cjs`, `verify-draft-table-recovery.cjs` e `verify-draft-policy-browser.cjs`. Queste prove includono un Draft FRA completo, ripresa, esportazione, conservazione del record se il backup fallisce, ripresa classica, errore del worker e anteprime da mouse, tastiera e tocco.
- `node verify-pick-two-contextual.cjs` ha completato [i tre Pick-Two](pick-two.json) di Star Trek, Through the Omenpaths e Marvel’s Spider-Man. Per ciascuno 21 turni, 168 carte, prove di ripresa e verifica delle scelte. Durante le prime prove una build concorrente ha rigenerato la directory di output. Ho ripetuto i due controlli interessati, browser contestuale e Pick-Two, su una copia stabile delle pagine con la stessa impronta del motore.
- Il 95° percentile dei tempi sincroni per i tre Pick-Two varia da 3,39 a 9,37 secondi con altre attività in esecuzione. Queste durate includono gli effetti del carico concorrente. Non è stato eseguito il protocollo prestazionale a macchina libera. Il superamento dei test funzionali non garantisce il rispetto del limite di cinque secondi.

## Confronto delle scelte

Eseguiti `node benchmark-draft-policy.cjs training` e `node benchmark-draft-policy.cjs reserved`. Le [impronte dei confronti](benchmark.json) riportano i semi, gli scenari, i digest e la prima divergenza per turno e posto. Confronto con l’acquisizione precedente del 14 dicembre, stesso giocatore simulato v2. Per tutte le 19 coppie di prove risultano identici seme, versione, strategie, collazione e impronte delle singole buste iniziali. Le scelte v3 sono rimaste identiche. I digest v4 cambiano in 12 prove su 12. Dopo la prima divergenza i giocatori possono ricevere carte differenti.

Per esempio, sul primo seme di taratura, la prima differenza è alla seconda scelta del posto 1 (fra-94 diventa fra-205). Sul primo seme riservato è all’ottava scelta del posto 1 (fra-226 diventa fra-91). I test di regressione isolano i singoli cambiamenti di calcolo. Il tavolo completo non permette di attribuire ogni scelta successiva a una sola modifica.

| Scenario misto FRA BO3 | Mazzi v4 | Creature entro il terzo turno, prima e dopo | Interazioni, prima e dopo |
| --- | ---: | ---: | ---: |
| Taratura, due semi | 14 | 146 → 132 | 74 → 81 |
| Riservati, quattro semi | 28 | 256 → 261 | 181 → 172 |

I due gruppi mostrano variazioni di segno opposto. I conteggi sono prodotti dal costruttore interno di ciascuna revisione, che può scegliere un main diverso anche per un pool invariato. Nessuna taratura sui semi riservati. Includendo i tavoli omogenei e quelli con profili misti adattivi, i 12 tavoli v4 danno 84 mazzi su 84 da 40 carte senza errori di mana rilevati dal costruttore. Anche i 49 pool v3 di controllo producono 49 mazzi da 40 nella ricostruzione diagnostica. Tutti i replay coincidono con la propria sessione. Queste prove su FRA non misurano il tasso di vittoria, la qualità assoluta delle pick o la superiorità sui classici nelle altre espansioni.

## Chiusura

Il giro 19 non lascia difetti riproducibili aperti entro il modello dichiarato. Terra ha svolto una verifica statica. Sol, Luna e Astra hanno anche eseguito prove locali. La copertura compilata è stata verificata dal coordinatore sul sito. Restano limitate l’interpretazione automatica delle abilità, la disponibilità dei campioni statistici e la calibrazione dei pesi strategici. Nessuna pubblicazione effettuata.
