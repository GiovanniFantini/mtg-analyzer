# Sinergie nei bot contestuali, 14 dicembre 2026

Il catalogo copre gli assi elencati per 21 espansioni con Draft simulabile. Le 9.766 coppie sono direzionali, distinte per nome entro evento e asse. Una coppia presente in due formati conta due volte. Il test usa tutti i piani praticabili con i costi della carta e richiede un incremento rispetto al beneficiario isolato, in entrambi gli ordini del pool e senza valore prospettico. Questa prova misura il comportamento della formula. Una carta può restare sotto la densità di riferimento anche dopo il primo supporto.

## Fonti e copertura

Consultazione del 14 dicembre 2026. Le guide Wizards alle meccaniche e la comunicazione di MTG Arena documentano le regole o il contesto dell'evento. Le associazioni e le stime sono elaborazioni locali sui testi Oracle delle stampe attive e sui piani disponibili. Per Spider-Man è stata consultata anche la [guida di Second Main Phase](https://www.secondmainphasetrading.com/sets/spm/draft-guide/). Le fonti non assegnano i coefficienti del motore. I dati non coprono tutte le interazioni né misurano la probabilità di vittoria.

| Evento e fonte Wizards | Data fonte | Assi | Coppie |
| --- | --- | --- | ---: |
| [FRA draft](https://magic.wizards.com/en/news/feature/reality-fracture-mechanics) | 2026-09-08 | vita, noncreatura, lealta | 978 |
| [TRK draft](https://magic.wizards.com/en/news/feature/star-trek-mechanics) | 2026-10-20 | dilemma, noncreatura, stazione, artefatti, navi | 739 |
| [TRK picktwo](https://magic.wizards.com/en/news/feature/star-trek-mechanics) | 2026-10-20 | dilemma, noncreatura, stazione, artefatti, navi | 739 |
| [HOB draft](https://magic.wizards.com/en/news/feature/the-hobbit-mechanics) | 2026-07-18 | elfi, umani, armata, terra | 45 |
| [MSH draft](https://magic.wizards.com/en/news/feature/marvel-super-heroes-mechanics) | 2026-06-02 | equipaggiamenti, noncreatura, eroi, bersaglia | 272 |
| [SOS draft](https://magic.wizards.com/en/news/feature/secrets-of-strixhaven-mechanics) | 2026-03-31 | magie, vita, repartee | 1425 |
| [TMT draft](https://magic.wizards.com/en/news/feature/teenage-mutant-ninja-turtles-mechanics) | 2026-02-17 | artefatti, robot | 236 |
| [ECL draft](https://magic.wizards.com/en/news/feature/lorwyn-eclipsed-mechanics) | 2026-01-05 | elfi, tritoni, kithkin, goblin, elementali | 438 |
| [TLA draft](https://magic.wizards.com/en/news/feature/avatar-the-last-airbender-mechanics) | 2025-10-28 | alleati, lezioni, lezioni-cimitero | 214 |
| [OM1 draft-training](https://magic.wizards.com/en/news/mtg-arena/through-the-omenpaths-card-and-event-updates) | 2025-09-16 | scarto, rimbalzo, grandi | 240 |
| [SPM draft](https://magic.wizards.com/en/news/feature/spider-man-mechanics) | 2025-08-29 | scarto, rimbalzo, grandi | 240 |
| [EOE draft](https://magic.wizards.com/en/news/feature/edge-of-eternities-mechanics) | 2025-07-08 | artefatti | 226 |
| [FIN draft](https://magic.wizards.com/en/news/feature/final-fantasy-mechanics) | 2025-05-10 | equipaggiamenti, artefatti | 214 |
| [TDM draft](https://magic.wizards.com/en/news/feature/tarkir-dragonstorm-mechanics) | 2025-03-18 | draghi, mobilitare, economiche | 200 |
| [DFT draft](https://magic.wizards.com/en/news/feature/aetherdrift-mechanics) | 2025-01-21 | scarto, artefatti | 461 |
| [FDN draft](https://magic.wizards.com/en/news/feature/foundations-mechanics) | 2024-10-25 | vita, volanti, magie | 116 |
| [DSK draft](https://magic.wizards.com/en/news/feature/duskmourn-house-of-horror-mechanics) | 2024-08-31 | incantesimi | 986 |
| [BLB draft](https://magic.wizards.com/en/news/feature/bloomburrow-mechanics) | 2024-07-09 | vita, noncreatura, conigli, pedine | 553 |
| [OTJ draft](https://magic.wizards.com/en/news/feature/outlaws-of-thunder-junction-mechanics) | 2024-03-26 | fuorilegge, crimine | 543 |
| [MKM draft](https://magic.wizards.com/en/news/feature/murders-at-karlov-manor-mechanics) | 2024-01-16 | detective, indizi, camuffare, artefatti | 217 |
| [LCI draft](https://magic.wizards.com/en/news/feature/the-lost-caverns-of-ixalan-mechanics) | 2023-10-24 | dinosauri, artefatti, pirati | 264 |
| [WOE draft](https://magic.wizards.com/en/news/feature/wilds-of-eldraine-mechanics) | 2023-08-15 | incantesimi, fate, magie | 420 |

NAU resta fuori perché manca un Draft simulabile. OM1 usa il solo allenamento Arena. Il Draft MTGO senza dati sufficienti resta escluso. I tre Pick-Two sono TRK picktwo, OM1 draft-training e SPM draft. La revisione funzionale della politica cambia. Il motore mantiene le versioni storiche e i controlli di compatibilità dei salvataggi.

## Revisioni indipendenti

Base Git 8e7ad2cceeb6271fe2f66333a571b316d1269219 con modifiche locali. Per ogni giro quattro sessioni nuove, stesso pacchetto congelato in sola lettura e stesso mandato su dati e codice. Modelli richiesti ed eseguiti in tutti i giri: Sol gpt-6.2-sol, Luna gpt-6-luna, Terra gpt-6.1-terra e Astra gpt-6.3-astra. Il confronto semantico con Oracle è a campione. I pacchetti di revisione non includono il sito generato né tutte le dipendenze dei test di integrazione. Dal secondo giro includono fixture per il calcolo in memoria. Le verifiche complete del sito sono eseguite separatamente.

| Giro | SHA-256 del pacchetto | Riscontro e decisione |
| --- | --- | --- |
| 1 | `e6c9be54ffc861f04c9f974508ed5086e289d0c5692e3e99c7a895a412af624c` | Sol ha segnalato supporti futuri fuori piano e Settle the Wreckage come fonte ordinaria di terraferma. Astra ha segnalato sei bersagli errati di Repartee, l'ultima scelta e carte escluse nel dettaglio. Corretti. Luna e Terra senza altri rilievi. |
| 2 | `117525d473e8f6ec2a7ed3c31a7d1e70f502d44f7c826ddefeaa3067d53d85f9` | Sol ha rilevato la discrepanza dei costi ibridi, corretta con un confronto fra compilatore e valutatore. Astra ha precisato il sacrificio delle pedine di Mobilize. Luna e Terra senza rilievi. |
| 3 | `b6e7e6df804a7fa2382ec2fb9a15696703d4718a7f380b219669064860bc00f0` | Sol ha segnalato l'orizzonte variabile nel Pick-Two, il requisito supplementare di Shipwreck Sentry e una frase obsoleta su FRA. Corretto il gruppo, rimossa la fonte condizionata e aggiornata la documentazione. Luna, Terra e Astra senza rilievi. |
| 4 | `38af869a9bbc063bbf82432bea95621aa09b280a5812f4bf5a85f91e08aca043` | Sol ha segnalato due descrizioni imprecise in TLA e DFT, corrette. Scartata la possibilità di attivare insieme studio e relazioni manuali nel sito. validate_config in bot_profiles.py rifiuta la combinazione prima della compilazione. Luna, Terra e Astra senza rilievi. |
| 5 | `b059b3be1c67625100f7e80b38a54aadf0630f575f39168bfc08036cd91c3211` | Sol ha dimostrato il credito prospettico per un doppio simbolo nel colore di splash e l'autoesilio di Secret of Bloodbending. Condiviso il controllo del costo e separati lancio e cimitero per le Lezioni. Luna, Terra e Astra senza rilievi. |
| 6 | `bdc0aeab7f680717abb66c585688a864ffc6a62703c1b417076824bf109cdd9a` | Nessun rilievo concreto dai quattro revisori. Astra ha verificato le 9.766 coppie di nomi e la compilazione. Sol ha controllato anche splash e orizzonte. Luna ha provato il ranking di un candidato per evento. Terra ha verificato l'incremento sulle coppie nelle fixture. |

Per il metodo si veda [Motore Draft](../../docs/draft-engine.md#cataloghi-di-sinergie-per-evento). I conteggi per stampa dei revisori dipendono dai filtri usati. La tabella usa la stessa definizione per ogni evento, riproducibile con `node verify-draft-synergies.cjs` dopo la build.

## Prove sulla versione finale

- `python build_site.py` riuscita nel repository e nella copia isolata, 304 pagine e collegamenti locali verificati. `python -m unittest test_expansion_data.py test_bot_profiles.py test_booster_model.py test_bot_statistics.py` ha superato 74 test.
- `verify-draft-synergies.cjs` ha confermato v4 e sinergie attive sulle 22 configurazioni generate. Superati i controlli Node su mana, default, denial, esecuzione asincrona, worker e client, produzione, ottimizzazioni e regressioni della politica, motore, bot, espansioni, profili e statistiche. Superato anche `python verify-collation-contract.py`.
- `node verify-pick-two-contextual.cjs` ha completato TRK, OM1 e SPM con 21 turni e 168 carte per tavolo. Nel browser Edge sono passati `verify-contextual-browser.cjs`, `verify-draft-bots-browser.cjs`, `verify-draft-policy-browser.cjs`, `verify-draft-worker-browser.cjs` e `verify-expansion-browser.cjs`. Apertura e ripresa su 22 eventi, completamento di TRK Pick-Two e FRA, esportazione, anteprime con mouse, tastiera e tocco, ripresa dopo errore del worker e protezione degli originali al fallimento del backup. Un controllo iniziale attendeva ancora il vecchio messaggio di disattivazione. È stato aggiornato per richiedere sia l'attivazione sia l'avvertenza sulla copertura. Un timeout durante la ripresa sotto carico non si è ripresentato nella prova finale, a limiti invariati.

## Confronto di Reality Fracture

Algoritmo `8cfbf269b95f554243a42d1265d60ba0cb1ce3e5dc2b0489650a4f364f7c61a5`, politica FRA `e716b962d5589a6715815f975943a6c264467e69b1b2fc4822d85836295c63e1`. Acquisizioni separate con `node benchmark-draft-policy.cjs training` e `node benchmark-draft-policy.cjs reserved`. Confronto con la precedente v4 predefinita, stessi semi, strategie, scenari e impronte delle buste. I casi riservati erano già stati eseguiti sulla versione di confronto e non costituiscono un campione esterno inedito.

| Gruppo | Simulazioni v3 / v4 | Mazzi v4 da 40 | Errori di mana rilevati | Pool v4 cambiati |
| --- | ---: | ---: | ---: | ---: |
| Taratura | 2 / 2 | 14/14 | 0 | 14/14 |
| Riservati | 5 / 10 | 70/70 | 0 | 70/70 |

Conservazione delle carte e replay verificati dal benchmark. Identici i digest storici v3 in 7 casi su 7. Anche la precedente v4 aveva zero errori di mana rilevati. Le scelte diverse possono cambiare tutte le buste successive. Per isolare l'effetto sullo stesso stato è stata ripetuta la seconda scelta del posto 1 di `policy-train-0`, profilo segnali, con le stesse tredici carte. Disattivando soltanto la componente sinergie prevale Thalia, the Survivor (3,586) su Tether Technician (3,579). Attivandola Thalia scende a 3,573 in assenza di beneficiari per il guadagno vite e prevale Tether Technician. La prima divergenza di `policy-train-1` è alla terza scelta del posto 5.

I risultati verificano l'effetto decisionale e la coerenza interna. Non dimostrano che ogni scelta sia migliore o che aumenti la percentuale di vittorie. Le misure di tempo risentono delle prove parallele. Nessuna pubblicazione effettuata.
