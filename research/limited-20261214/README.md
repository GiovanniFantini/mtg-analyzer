# Buste di allenamento verificate il 14 dicembre 2026

Ogni JSON registra la fonte del prodotto, la versione di [MTGJSON](https://mtgjson.com/data-models/booster/), gli hash SHA-256 dei file originali e il modello usato. I fogli conservano i pesi interi originali. Le chiavi delle stampe sono gli identificativi Scryfall ottenuti dagli UUID MTGJSON, anche per i set bonus.

| Modello | Carte | Espansioni |
|---|---:|---|
| Play | 14 | BLB, DFT, DSK, ECL, EOE, FDN, FIN, HOB, MKM, MSH, OTJ, SOS, SPM, TDM, TLA, TMT |
| Draft | 15 | LCI, WOE |
| Arena | 14 | OM1 |

Per OM1 si possono provare il Pick-Two a quattro e il Sealed con sei buste digitali. La struttura degli [eventi MTGO](https://www.mtgo.com/news/through-the-omenpaths-event-structure) resta separata dalla distribuzione Arena. Le cinque terre base provengono dal catalogo SPM. Per MKM sono state integrate 40 stampe di The List tramite Scryfall. Per [Nauctis](https://magic.wizards.com/en/news/feature/collecting-nauctis-the-sunken-realm) sono disponibili la struttura della busta e le prime anteprime. La lista completa e i pesi dei rami mancano ancora.

## Riproduzione e limiti

Il test in `test_booster_model.py` ricostruisce le ricette offline dai dati salvati, verifica le configurazioni e confronta la probabilità della prima estrazione di ogni stampa. Il compilatore accetta sostituzioni indipendenti solo se riproducono esattamente la distribuzione congiunta delle configurazioni. Per estrazioni ripetute usa gruppi sovrapposti a peso crescente, esclude nomi già usciti nello stesso slot e mantiene la probabilità del gruppo. Non simula il bilanciamento dei colori, l'ordine fisico dei fogli o le correlazioni tra buste. Le percentuali ufficiali pubblicate restano separate dal modello.

Per 410 voti mancanti è stata usata la colonna Rating delle tabelle di simulazione [Draftsim](https://draftsim.com/FDN-pick-order/) su scala 0-5. Ogni integrazione conserva identificativo, nome originale e voto. Il file per set indica anche URL del bundle, tabella e hash. L'abbinamento considera il nome della prima faccia normalizzato per accenti, punteggiatura e spazi. I voti esistenti restano invariati. Questi valori servono ai bot e non misurano il tasso di vittoria.

Dopo la build, `node verify-booster-models.cjs` completa e riproduce i tavoli con bot classici. Con il sito servito da dist e Playwright configurato, `node verify-limited-profiles.cjs` controlla avvio, scelte, apertura del Sealed e pool manuali.
