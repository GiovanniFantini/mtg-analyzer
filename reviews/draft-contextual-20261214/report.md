# Bot contestuali e Pick-Two, 14 dicembre 2026

Prima dell'intervento il selettore consentiva la v4 in 11 eventi su 22. In otto eventi mancavano descrittori per alcune carte. Negli altri tre il motore supportava le coppie, ma l'interfaccia bloccava le scelte multiple. Dopo la correzione la v4 è selezionabile nei 22 eventi di 21 espansioni simulabili. NAU rimane fuori dal denominatore perché manca la busta simulabile. OM1 usa l'evento di allenamento con buste Arena.

Il [registro](evidence.json) conserva le impronte del codice, degli eventi, dei profili e dei tre draft Pick-Two. Le revisioni funzionali dei 22 eventi e dei 14 profili già utilizzabili non cambiano. La nuova logica si applica a 206 stampe, due delle quali con Sospendere. La scelta di una sola modalità è una stima conservativa. Le sinergie prive di annotazioni e i dati empirici non compatibili con l'evento restano esclusi. La v3 resta predefinita.

## Controlli riproducibili

- `node verify-contextual-profiles.cjs` controlla la copertura generata e la separazione fra costo stampato e modalità valutata. Verifica inoltre la compatibilità delle revisioni note e il rifiuto di revisioni sconosciute.
- `node verify-pick-two-contextual.cjs` usa il seme `sol-trk-20261214`, i profili signals, bomb e synergy, BO1 e sempre la prima carta della busta. Su TRK la sequenza dei bot prima e dopo l'adattamento ha la stessa impronta. Su TRK, OM1 e SPM sono state conservate 168 carte distinte per tavolo in 21 turni. La ripresa dopo la prima carta della seconda busta e la prosecuzione asincrona restituiscono lo stesso risultato della simulazione sincrona.
- `node verify-contextual-browser.cjs` in Edge seleziona la v4, esegue il primo turno e riprende dopo la prima carta su tutti i 22 tavoli. Completa TRK Pick-Two con 126 scelte dei bot registrate in coppia, controllo della cronistoria e dell'esportazione. Con `MTG_CONTEXTUAL_FULL=1` estende la prova completa a ogni tavolo.
- `node verify-draft-policy-browser.cjs` verifica anche il tavolo a otto, la revisione del mazzo, gli export parziali, i backup e le anteprime. Il primo tentativo si è fermato sull'anteprima di una terra durante lo scorrimento. Il test ora attende la fine dello scorrimento e confronta anche l'immagine mostrata con la stampa richiesta.

## Review

Astra ha rilevato che un override parziale di `castMode` poteva cancellare i colori della carta e interrompere la valutazione. Lo schema e il caricatore ora rifiutano questo campo derivato negli override. Sol ha verificato la valutazione congiunta esistente e la ripresa asincrona. Terra ha verificato i flussi nel browser e segnalato un plurale errato nella cronistoria, corretto nel sorgente.

I test controllano copertura, consistenza e riproducibilità. Non misurano il tasso di vittoria. Le misure di durata raccolte durante build e prove parallele non costituiscono un benchmark di latenza del sito.
