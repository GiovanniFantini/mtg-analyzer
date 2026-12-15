# Verifica dei prezzi per espansione, 14 e 15 dicembre 2026

Oggetti verificati in ogni giro: [skill mtg-prezzi](../../.agents/skills/mtg-prezzi/SKILL.md), report di consultazione, pagina Prezzi e importatori manuali del sito e del browser. [Metodo economico](../../docs/economics.md#monitoraggio-manuale-per-espansione). Nessun cambiamento alle quotazioni, ai prodotti o alla frequenza di aggiornamento.

## Verifiche indipendenti

Sei giri, quattro sessioni nuove per giro. Sol (gpt-6.2-sol), Luna (gpt-6-luna), Terra (gpt-6.1-terra) e Astra (gpt-6.3-astra) richiesti ed eseguiti su entrambi gli oggetti. Base Git 8e7ad2cceeb6271fe2f66333a571b316d1269219 con sorgenti locali anche non tracciati. Per ogni giro stesso mandato, copie congelate, cronologie separate e nessuno scambio di esiti tra revisori. File system condiviso. I revisori hanno letto il codice e provato il report senza accedere alla rete. La suite eseguita da Sol nei giri 2 e 6 ha creato fixture temporanee poi eliminate, oltre il mandato di sola lettura. Nessuna impronta degli input è cambiata. Prove sul sito eseguite separatamente dal coordinatore.

| Giro | SHA-256 del registro delle impronte | Rilievi e decisioni |
| --- | --- | --- |
| 1 | `be7fa68a68fcc3b9f534dcb7ea497c85542063a67d25dd519492b61940bb5b29` | Terra, Sol e Astra hanno rilevato copertura apparente su righe senza prezzi e intestazioni non associate ai valori. Sol e Astra hanno segnalato duplicati, Astra i filtri discordanti, Sol il nome del dialogo. Corretti. Luna senza rilievi. Il report ora esplicita finitura e copertura precedente. |
| 2 | `bdfdb3df2c2ab3294410364646de5149dd403377f411bf56ef992e2c89497056` | Sol ha segnalato concorrenza tra importazioni e perdita del focus dopo il ridisegno. Corretti in entrambi gli importatori e nella navigazione da tastiera. Nessun altro rilievo. |
| 3 | `76e95733a964abfae28448694442bc607d1ba4b1282dbebec55cca63cd756114` | Sol ha rilevato l'anteprima non raggiungibile col puntatore e gli identificativi booleani accettati da Python. Corretti. Luna, Terra e Astra senza rilievi. La versione distribuita è 3b, dopo la correzione del contesto Playwright del test a due schede. |
| 4 | `22ce81a91d4f4158529a2c3b8306d2d8214652fded6119e0053704dec9164b2d` | Sol e Astra hanno segnalato la perdita della selezione del file durante l'avvio. Il controllo si abilita dopo il caricamento e la registrazione del gestore. Luna e Terra senza rilievi. |
| 5 | `da7225f446d47e2dc0b41d10a196bae5931934e24bba36c19c93cd9a877429d4` | Confermata e corretta la riapertura dell'anteprima segnalata da Sol. Scartata la segnalazione di Luna sulla scelta della data. Con archivio 12, 8, 5 dicembre in ordine decrescente, le date 14, 9 e 1 selezionano rispettivamente 12, 8 e 5. Astra e Terra senza rilievi. |
| 6 | `8f92abaffa5505e4bc47974fe123eb2509ad81310b4789f8cd44f3760c86b470` | Nessun nuovo rilievo da Sol, Luna, Terra o Astra su skill e pagina. Tutte le 65 impronte verificate anche contro i sorgenti finali applicabili. |

## Riscontri

- Il validatore della skill ha superato i controlli strutturali. Gli agenti hanno invocato direttamente il report per FRA, TRK, WOE e BLB. La selezione automatica della skill in una nuova chat non è stata misurata.
- La guida reale del 12 dicembre include 5.627 prodotti abbinati alle 5.635 carte cartacee del catalogo principale. Ogni finestra ha 5.598 carte con valore standard e 5.396 con valore foil. Le otto carte senza abbinamento non ricevono prezzi. La prova di parità confronta medie, mediane e coperture della pagina con il report per 22 espansioni e sei serie.
- `python -B -m unittest test_market_prices.py` verifica sei casi su calcoli, filtri, zero, assenze, sovrascrittura, duplicati e concorrenza. I 47 test di `test_expansion_data.py` sono passati durante il ciclo.
- `node verify-market-browser.cjs` usa contesti isolati desktop e telefono. Controlla il caricamento ritardato, le intestazioni, la ricerca, la navigazione da tastiera, l'anteprima al passaggio e al tocco, il rifiuto delle guide non valide, due schede con coperture divergenti, la persistenza e lo storico. Le prove con più date sono sintetiche. Non esiste una seconda data reale nell'archivio verificato e nessuna variazione economica è stata dedotta.
