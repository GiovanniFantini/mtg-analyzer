# Review indipendente dei profili MTG del 14 dicembre 2026

I manifest [giro 1](round-1.json), [giro 2](round-2.json) e [giro 3](round-3.json) identificano la base Git e gli hash SHA-256 dei file esaminati. Il perimetro comprende le modifiche locali ai contratti JSON, Atlas, Draft, configurazione dei bot, Sealed e test associati. Le prove riguardano il sito locale.

Astra, Sol e Terra sono agenti Codex distinti con il modello ereditato dalla sessione principale. Il sistema non espone un identificatore più preciso per questi tre agenti. Il limite simultaneo del gruppo è di tre collaboratori. Luna ha eseguito ciascun giro in una sessione Codex CLI indipendente in sola lettura con modello registrato `gpt-6.3-astra`. Le prove browser sono state eseguite separatamente dalla review statica.

| Revisore | Giro | Segnalazione confermata | Correzione | Ricontrollo |
| --- | --- | --- | --- | --- |
| Astra | 1 | Un riferimento allo schema nel profilo Atlas condiviso interrompeva la fusione | Unione delle sole mappe dei preset, con valori predefiniti vuoti | Chiuso al giro 2 |
| Astra e Sol | 1 | La sequenza dei bot poteva mancare dal profilo comune senza errore di validazione | Schema dedicato e controllo offline, opzione ancora facoltativa per evento | Chiuso al giro 2 da entrambi |
| Astra | 1 | Contratto Limited incoerente con il caricatore per campi Draft in Sealed e parole chiave vuote | Vincoli condizionali nello schema | Chiuso al giro 2 |
| Astra | 1 | Combo e Discovery incomplete potevano interrompere le pagine | Controlli su passaggi, colori, formati, prodotti e fonti | Chiuso al giro 2 |
| Terra | 1 | Nel pool Sealed incorporato nel catalogo mancavano i conteggi | Riepilogo per evento e prova del percorso senza banco separato | Chiuso al giro 2 |
| Terra | 1 | Il prompt citava Prepared anche senza carte pertinenti e ometteva il nome dell'evento | Uso delle meccaniche presenti, nome dell'evento e test positivo e negativo | Chiuso al giro 2 |
| Luna | 1 | Cinque destinazioni storiche nel catalogo puntavano a pagine FRA in 21 set | Reindirizzamenti tramite le rotte dell'espansione | Chiuso al giro 2 |
| Luna | 1 | I filtri nascosti con più criteri sfuggivano al test | Verifica di tutte le combinazioni | Chiuso al giro 2 |
| Luna | 2 | Avviso sulla guida incompleta visibile anche fuori dalla guida in sette set | Avviso interno alla sezione della strategia | Chiuso al giro 3 |
| Luna | 2 | Il test preimpostava i filtri prima del clic | Reset e confronto degli identificatori restituiti | Chiuso al giro 3 |

Nessun rilievo aperto nei rispettivi giri finali. I test su dati sintetici e salvataggi non certificano la composizione delle buste prive di ricetta verificata.

## Prove locali

Il controllo generale `verify-site.cjs` inizialmente cercava il vecchio menu Draft, conteggi e carte Discovery superati e un accesso diretto dal menu mobile. Dopo l'aggiornamento Terra ha rilevato che il test poteva salvare la carta anche senza filtrare. Il controllo ora esige un solo risultato prima del salvataggio. Terra ha verificato la correzione e chiuso il rilievo. Versione definitiva SHA-256 `c4bbcda17e7796a43f4c4e5b8fb1c1233adf661d8dc5449e0481b9f73ff2d799`. In Edge tutte le 24 prove su otto pagine a 360, 768 e 1440 pixel sono passate, senza errori JavaScript né risorse locali mancanti. Le richieste esterne sono state escluse dalla prova.

- `python build_site.py` ha generato 304 pagine di 22 espansioni e verificato i collegamenti locali. La correzione del terzo giro ha cambiato esattamente i sette cataloghi e le sette guide Sealed previsti, confrontando gli hash delle pagine.
- `verify-json-contracts.py` ha controllato i due profili comuni e 330 documenti dei set. La suite Python su espansioni, profili dei bot, statistiche e simulatori Star Trek ha superato 66 test. Il test della guida Sealed è stato rieseguito dopo aver aggiunto l'asserzione sulla posizione dell'avviso.
- `verify-gallery-routes.cjs` ha aperto 110 destinazioni tramite i vecchi segnalibri. `verify-analysis-presets.cjs` ha provato 69 combinazioni visibili. `verify-limited-profiles.cjs` ha coperto tre tavoli, 44 pool e 40 pagine con simulazione indisponibile.
- In Edge, su ciascuno dei sette set con sintesi Sealed, l'avviso è risultato assente dalla visualizzazione del catalogo e del pool, visibile nella guida e raggiungibile da `#strategy`. Sono state verificate 21 pagine.
- Superati `verify-expansions.cjs`, `verify-collation-contract.py`, `verify-draft-engine.cjs`, `verify-draft-bots.cjs`, `verify-draft-bots-browser.cjs`, `verify-expansion-browser.cjs` e `verify-pool-analysis-browser.cjs`. Fra le verifiche figurano 3.000 buste storiche identiche, 30.000 buste simulate, ripresa dei replay e anteprime con mouse, tastiera e tocco.
