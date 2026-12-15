---
name: mtg-prezzi
description: Consulta, confronta e aggiorna manualmente le medie Cardmarket delle carte per espansione in MTG Analyzer. Usala per storico, variazioni, mediana, copertura e importazione nella pagina Prezzi per espansione, anche foil.
---

# Prezzi per espansione

Segui il [metodo del monitor](../../../docs/economics.md#monitoraggio-manuale-per-espansione). Per minimi From, varianti, previsioni, valore di un box o integrazione nei profili delle carte usa [mtg-research](../mtg-research/SKILL.md). Mantieni l'aggiornamento su richiesta, senza creare pianificazioni.

## Consultare e confrontare

Per una lettura dello storico usa [report.py](scripts/report.py) dalla radice del progetto. Legge il repository senza rete né build. Le guide importate in un browser restano nel suo IndexedDB. Se la richiesta riguarda quelle date, consulta la pagina nello stesso profilo e sulla stessa origine, oppure usa il file originale fornito.

```powershell
python -X utf8 .agents/skills/mtg-prezzi/scripts/report.py
python -X utf8 .agents/skills/mtg-prezzi/scripts/report.py --set FRA TRK --days 7 --foil
python -X utf8 .agents/skills/mtg-prezzi/scripts/report.py --set BLB --card "Banishing Light"
```

- Per impostazione predefinita usa AVG30 standard dell'ultima guida archiviata e la precedente. Per altre finestre usa `--days 1`, `7` o `30`. Per date specifiche usa `--date AAAA-MM-GG` e `--compare AAAA-MM-GG` con una data precedente disponibile. Se viene chiesto il prezzo attuale, verifica la data della guida ufficiale prima di presentare l'archivio come aggiornato. Una richiesta di sola consultazione non modifica l'archivio.
- Per una carta controlla tutti i risultati di `--card`, che cerca anche nomi parziali. Distingui stampa, numero e ID prodotto. Nessun risultato indica assenza dal perimetro cercato. Una carta abbinata con prezzo nullo è priva di quotazione per la metrica scelta.
- Riporta data della guida, periodo, finitura, euro, media, mediana e carte quotate sul totale cartaceo. Con due date indica anche prodotti comuni e variazione sulle loro medie. Usa `previousMeanCommon` e `meanCommon` per spiegare `changePct`. Un valore nullo resta indisponibile. Con una sola data non dedurre una tendenza dal confronto AVG7/AVG30.

## Aggiornare solo su richiesta

Per l'importazione personale usa «Aggiorna prezzi» in `prices.html` con la [guida Magic originale](https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_1.json). Verifica la data selezionata dopo il ricaricamento. Questa operazione riguarda solo quel browser.

Per aggiornare i dati condivisi del progetto esegui `python market_prices.py`. Con due file ufficiali già scaricati usa `--directory` indicando la cartella che contiene `price_guide_1.json` e `products_singles_1.json`. L'importatore aggiorna l'intero catalogo anche quando il riepilogo richiesto riguarda un solo set. Se l'utente limita la scrittura a un set, evita l'importazione globale e prepara il confronto in una copia temporanea.

Se la guida è identica, comunica la data già disponibile. Se è arretrata, discordante, incompleta o inaccessibile, preserva lo storico e indica il limite. Controlla la metrica indicata dall'errore anche quando tutti gli ID sono presenti. Per un blocco di accesso segui le alternative previste dal metodo del progetto. Usa esclusivamente Cardmarket per i prezzi.

Dopo una nuova acquisizione confronta `quoted`, `previousQuoted` e `common` per set sul catalogo corrente. Indaga eventuali perdite di abbinamento in `market/products.json` prima di interpretare i movimenti. Applica il [controllo delle scadenze](../mtg-research/SKILL.md#controllo-delle-scadenze) alle previsioni pertinenti. Esegui `python -m unittest test_market_prices.py`, `python build_site.py` e `node verify-market-browser.cjs` con il sito servito da `dist/` secondo le [verifiche del progetto](../../../docs/verification.md). Distingui l'aggiornamento locale da una pubblicazione verificata.
