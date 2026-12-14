---
name: mtg-draft-bots
description: Diagnosticare pick sospetti dei bot Draft, segnali, cambi colore, counterpick, scelte Pick-Two e costruzione del main. Riprodurre tavoli, confrontare profili e validare politiche, replay e prestazioni. Per il solo giudizio sui pick umani usare mtg-research.
---

# Politiche e diagnosi dei bot Draft

Leggere [il motore Draft](../../../docs/draft-engine.md) e le sezioni pertinenti delle [verifiche](../../../docs/verification.md). Per collazione, eventi o compatibilità consultare [l’architettura](../../../docs/architecture.md). Per un confronto strategico con il giocatore usare anche [mtg-research](../mtg-research/SKILL.md). Per revisioni indipendenti richieste usare [mtg-review](../mtg-review/SKILL.md).

## Riprodurre prima di intervenire

- Distinguere spiegazione di una scelta, diagnosi e correzione richiesta. Una scelta inattesa è un caso da indagare. Spiegare prima quale alternativa ci si aspettava e in quali condizioni sarebbe migliore. Per sola analisi lasciare invariati dati e motore.
- Identificare espansione, prodotto, evento, modalità, numero di scelte, posto e profilo, versione del motore, opzioni e revisioni dei dati e dell’algoritmo. Verificare disponibilità e copertura effettive nel runtime e nel selettore della versione esaminata, controllando nel codice le condizioni di disponibilità della politica e il limite di scelte per turno. Un evento simulabile nel banco diagnostico può non essere selezionabile nel browser.
- Se disponibile, usare una copia dell’export originale, mai il salvataggio attivo. Verificare le impronte e ricostruire il caso senza reinterpretare il record con una politica nuova. Se manca o è incompatibile, generare tavoli completi con semi registrati. Distinguere la riproduzione esatta da un caso analogo. Indagare il fenomeno anche senza export. Se serve lo stato specifico per concludere, chiedere il minimo record anonimizzato necessario.
- Congelare prima delle modifiche input, esiti, aspettative e criteri per decidere se la correzione funziona. Registrare anche la strategia del giocatore simulato. Conservare casi contrari e situazioni in cui la scelta iniziale deve restare possibile.

## Isolare la causa

1. Ricostruire il turno con busta ricevuta, copie e stampe, pool precedente, segnali osservabili, colori, curva, mana, piano e alternative. Per Pick-Two confrontare combinazioni legali nella stessa busta, distinguendo la prima scelta ancora in sospeso dal turno completato. Verificare anche la busta con una carta residua e il numero di osservazioni per posto.
2. Separare qualità di base, ammissibilità, contributi al punteggio, spareggi, casualità e transizione di stato. Verificare nel codice se la spiegazione corrisponde alla decisione. La rarità da sola non rende scorretto un passaggio. Per rare e mitiche tardive, seguire i posti precedenti e confrontare giocabilità e alternative effettive.
3. Controllare identità stampa-carta, dati, voti, descrittori e ripieghi del profilo prima della politica. Per la v4 verificare l’eventuale `botPolicy.statisticsReference`, provenienza, idoneità, coorte e contesto colore secondo [il metodo statistico](../../../docs/statistics.md). Verificare il main BO3 su game one e i casi senza riferimento. Distinguere il valore di una pick, la lista proposta e il riepilogo visualizzato.
4. Escludere informazioni future o riservate. A parità di osservazioni e flusso casuale del posto, cambiare solo informazioni nascoste non deve cambiare punteggi, motivazione, scelta o transizione dello stato osservabile del bot. Verificare il costo di rinunciare a una giocabile per il counterpick. Per un’ipotesi markoviana specificare stato, memoria, osservazioni, azioni, transizioni e politica.

## Correggere e confrontare

Correggere il livello responsabile nel mandato ricevuto. Per un errore di abbinamento correggere dati o importatore, per una decisione errata la politica condivisa, per un riepilogo falso la presentazione. Non alterare voti o probabilità per compensare errori del motore. Aggiungere una regressione mirata che fallisca prima e passi dopo. Usare i confronti seguenti quando cambia il comportamento decisionale.

- Confrontare sessioni distinte a parità di semi, configurazione e giocatore simulato, variando solo la causa in prova. Per una correzione di dati registrare la differenza e mantenere fisso l’algoritmo. Controllare le impronte delle buste iniziali. Se cambia la collazione separarne l’effetto con buste di prova comuni dove compatibili.
- Individuare la prima divergenza. Dopo una scelta diversa possono cambiare buste ricevute e pool. Per isolare la politica confrontare anche lo stesso stato decisionale, poi valutare separatamente il tavolo completo. Provare più profili, posti, casi simmetrici, ordine dei dati e ripetibilità. Verificare che differenze intenzionali fra profili restino visibili.
- Per la v4 separare semi di taratura e riservati secondo il protocollo del motore. Non ottimizzare sui casi riservati o dichiarare indipendente una prova già usata per correggere. Tenere separata la mappa dei confronti ciechi. Presentare conteggi con denominatori, esempi favorevoli e regressioni. Frequenze e qualità stimata dal costruttore interno non dimostrano una WR.

## Verificare e documentare

Per la sola diagnosi limitarsi alle prove necessarie per spiegare la scelta e dichiarare eventuali incertezze. Per interventi sul progetto applicare tutte le righe pertinenti delle verifiche, incluse quelle specifiche di v4, statistiche o worker se coinvolti. Per modifiche al motore o ai dati decisionali, dopo la build offline controllare conservazione di carte e buste, profili, replay storici e nuovi, ripresa, esportazione e percorsi browser. Le fixture di un set non coprono gli altri. Verificare sul caso segnalato anche l'equivalenza fra esecuzione sequenziale e asincrona se interessata.

Preservare politica originaria e compatibilità dei record. Se si interviene su compatibilità o salvataggi, verificare un record incompatibile con backup integrale prima della sostituzione e simulare il fallimento del backup, che deve lasciare intatto l’originale. Immagini, fonti e testi descrittivi non devono invalidare replay.

Conservare un rapporto datato con configurazione, revisioni, casi, comandi, esiti e limiti. Tenere gli export personali fuori dai file condivisi. Distinguere diagnosi, intervento locale, eventuale push autorizzato e disponibilità verificata.
