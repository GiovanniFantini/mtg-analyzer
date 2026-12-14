---
name: mtg-site-ux
description: Migliorare o valutare l’esperienza di MTG Analyzer su desktop e telefono. Restyling, navigazione, leggibilità, accessibilità, layout responsive, anteprime delle carte, filtri e flussi con mouse, tastiera e tocco. Per errori della politica dei bot usare mtg-draft-bots.
---

# Esperienza del sito MTG

## Stabilire il confronto

Per un intervento generale, compreso un «effetto wow», censire le route e le famiglie di pagine a partire dai manifest e dagli strumenti disponibili. Esaminare i percorsi dell’intero sito. Per una richiesta circoscritta limitarsi al flusso indicato e alle superfici che condividono il componente coinvolto. Se viene chiesta solo una valutazione, consegnare rilievi e proposte senza intervenire.

Scegliere compiti osservabili, per esempio trovare una carta, confrontarne due, tornare alla lista filtrata, scegliere una carta o riprendere il pool. Prima di modificare, annotare versione, pagina, set, evento, dati, stato iniziale, browser, viewport, input e risultato atteso. Riprodurre il problema e registrare ostacoli, passaggi, posizione, selezione, focus e screenshot pertinenti. Usare un profilo isolato con dati di prova.

Cercare riferimenti online pertinenti per accessibilità, usabilità e prestazioni quando servono a una decisione. Per requisiti GitHub Pages richiesti verificare la documentazione corrente. Separare compatibilità, misure locali e traffico effettivo. Non trasformare una misura osservata in un vincolo universale.

## Intervenire sulle cause

- Distinguere difetti di presentazione da dati mancanti, indisponibilità di un evento o errori del motore. Nel solo perimetro UX preservare contenuti, regole, valori, funzioni, route e salvataggi. Non nascondere le lacune e non far apparire pronto uno strumento indisponibile.
- Modificare sorgenti e template condivisi, mai le pagine generate o `dist/`. Preferire CSS e JavaScript nativi e dipendenze minime. Mantenere la build offline. Preservare i contenuti editoriali statici leggibili senza JavaScript, con esempi di carte e sequenze anche su telefono.
- Rendere riconoscibili azione principale, stato corrente ed esito. Usare controlli semantici, nomi accessibili, ordine di lettura coerente e focus visibile. Affiancare al colore un’indicazione leggibile. Curare contrasto, spaziatura tattile e comandi senza dipendenze dal solo passaggio del mouse.
- Riservare lo spazio delle immagini, prevedere il caso di caricamento fallito ed evitare spostamenti di carte o pulsanti durante il Draft. Rispettare `prefers-reduced-motion`. Preservare selezioni e focus nelle transizioni che non cambiano il contesto, evitando di trasferire dati tra set o eventi.

## Provare i flussi

Seguire [le verifiche](../../../docs/verification.md) e, per renderer, disponibilità o salvataggi, [l’architettura](../../../docs/architecture.md). Dopo la build servire `dist/`, configurare `MTG_SITE_URL`, `MTG_PLAYWRIGHT_MODULE` e `MTG_BROWSER_CHANNEL`. Verificare che il browser carichi il sito e la versione corretti. Selezionare i controlli in base alle route realmente coperte dagli script e integrare prove mirate per quelle mancanti.

1. Ripetere gli stessi compiti prima e dopo su desktop, viewport basso e telefono stretto. Per ogni trascinamento completare l’operazione anche da tastiera e con singoli tocchi o clic, verificando il risultato in entrambi i casi. Se si toccano contenuti editoriali statici, ricaricare anche senza JavaScript e verificare testi ed esempi su desktop e telefono. In base agli effetti della modifica provare zoom, testi lunghi, orientamento, layout vicino ai cambi di larghezza e movimento ridotto. Verificare che barre fisse, tastiera a schermo e dialoghi non coprano comandi o contenuti. Limitare lo scorrimento orizzontale alle aree necessarie, raggiungibili anche da tastiera.
2. Ogni riferimento a una carta deve offrire l’anteprima con mouse, tastiera e tocco, anche dopo filtri, riordini e aggiornamenti dinamici. Verificare identità e faccia, apertura, passaggio fra carte e chiusura. Se cambia la gestione degli input, passare dal tocco al mouse e al focus su altre carte senza ricaricare la vista. Iniziare uno scorrimento tattile su una carta e verificare che scorra senza aprire anteprime, effettuare pick o cambiare il pool. Verificare che un’anteprima sovrapposta resti consultabile senza scadenze con focus o puntatore mantenuti, anche passando sull’immagine, finché è pertinente e, se copre altri contenuti, si possa chiudere senza spostare puntatore o focus. Provare che leggere l’anteprima non selezioni una pick, non cambi il pool e non blocchi l’azione principale.
3. Percorrere i comandi con Tab e Maiusc+Tab, attivare i controlli senza mouse e verificare la chiusura con Escape quando prevista. Per i dialoghi modali controllare ingresso e contenimento del focus, chiusura e ritorno al controllo di origine o a un’alternativa logica se rimosso. Verificare che lo sfondo del modale sia inaccessibile anche alla navigazione assistiva finché è aperto e torni accessibile alla chiusura. Dopo un aggiornamento asincrono verificare che il focus resti sulla carta attiva o passi a un controllo logico se è scomparsa. Per i contenuti dinamici controllare gli annunci pertinenti con tecnologie assistive quando disponibili.
4. Per gli stati previsti dal flusso provare caricamento, assenza di risultati, dati parziali, errore e recupero. Controllare collegamenti diretti, indietro, aggiornamento e persistenza prevista. Se coinvolti, confrontare i salvataggi prima e dopo anche passando tra espansioni ed eventi.

## Restituire evidenze

Confrontare riuscita dei compiti, passaggi, errori, leggibilità e perdita di posizione o stato. Descrivere anche i peggioramenti, le correzioni e ciò che resta da provare. Distinguere emulazione da dispositivo reale, ispezione del markup da prova assistiva ed evidenze funzionali da preferenze estetiche. Non dichiarare copertura di pagine non esercitate. Se viene richiesta una review indipendente applicare [mtg-review](../mtg-review/SKILL.md).
