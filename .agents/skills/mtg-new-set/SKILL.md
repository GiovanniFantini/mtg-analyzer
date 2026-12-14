---
name: mtg-new-set
description: Pianificare, registrare e verificare una nuova espansione MTG in Atlas, anche in anteprima. Inventariare fonti riusabili, prodotti, eventi e lacune per strumento. Non serve per il solo aggiornamento di prezzi o recensioni di un set già presente.
---

# Nuova espansione senza motori dedicati

I percorsi dei comandi sono relativi alla radice del repository. Per una richiesta di sola fattibilità o inventario fermarsi al piano e alle lacune, senza creare il set. Questa skill coordina l'inserimento di un set; per acquisire e interpretare le fonti applicare anche [mtg-research](../mtg-research/SKILL.md). Leggere [architettura](../../../docs/architecture.md), manifest e schemi correnti prima di creare i documenti. Il riferimento operativo delle fonti è [references/sources.md](references/sources.md).

## Prima di cercare

1. Identificare slug, codice, prodotti, stato delle anteprime e perimetro delle carte, distinguendo set principale, ospiti e Commander. Annotare il set in evidenza e gli accessi rapidi nella homepage prima del cambio. Controllare registrazione, alias, cartelle esistenti, route e chiavi storage anche derivate. Se il set esiste già, distinguere completamento, prodotto distinto e duplicazione accidentale. Non sovrascrivere il lavoro esistente.
2. Eseguire l'inventario offline dei registri e degli audit di tutte le espansioni. Dalla radice scegliere un file nuovo in una directory temporanea esistente, per esempio:

   ```powershell
   $out = Join-Path ([IO.Path]::GetTempPath()) ("fonti-" + [guid]::NewGuid() + ".json")
   python .agents/skills/mtg-new-set/scripts/inventory_sources.py --output "$out"
   ```

   L’output è creato in esclusiva e non va incluso nella build. Senza `--output` il JSON va su stdout. Lo script non contatta i provider e non certifica disponibilità o aggiornamento online. Per riusare una fonte cercare la pagina effettiva del nuovo set sul provider: sostituire il nome nell'URL non prova che esista.
   Controllare separatamente gli asset del manifest, i cataloghi e i file fuori dal perimetro descritto in [sources.md](references/sources.md). Verificare che gli snapshot necessari esistano nel checkout e che i file necessari alla build siano versionati. Le cartelle riconosciute seguono `<slug>-AAAAMMGG` con un eventuale suffisso descrittivo che inizi con una lettera. Controllare separatamente le cartelle storiche con nomi non conformi, escluse dall’inventario automatico. Fra slug registrati sovrapposti prevale quello completo più specifico, evitando di attribuire al set principale gli audit di un prodotto con slug più lungo. Prima di registrare lo slug candidato confrontare `research_owner` per le cartelle esistenti con e senza il nuovo slug. Risolvere eventuali riassegnazioni prima di procedere.
3. Leggere solo le categorie della matrice fonti necessarie al set. Per ogni funzionalità annotare documento/campo atteso, fonte candidata, acquisizione disponibile, copertura e dato ancora necessario. Date e campioni dei vecchi set non sono trasferibili.

## Integrare

- Creare `expansions/<slug>/expansion.json` e i dataset previsti da `schemas/` e `expansion_data.py`; registrare il manifest in `expansions.json`. Usare Atlas, route univoche e chiavi storage proprie; i template preview rimangono compatibilità storica. Verificare che i percorsi dichiarati siano relativi, non in conflitto con altre espansioni e privi di file privati. I manifest esistenti sono esempi di struttura, non dati da copiare insieme a rating, collazione o statistiche.
- Collegare catalogo e stampe con identità stabili; registrare le date separatamente per catalogo, legalità, rating e statistiche. Acquisire tutte le pagine dei cataloghi e controllare ospiti, facce e varianti. Separare identità della carta e della stampa, riconciliare conteggi attesi, abbinati, duplicati e mancanti per prodotto. Per anteprime incomplete applicare le riserve di mtg-research senza riempitivi. Il flag `booster` da solo non certifica la collazione.
- Conservare acquisizioni datate in `research/<slug>-<AAAAMMGG>/`, con URL, contesto, data e copertura. Conservare i vecchi snapshot. Per ulteriori acquisizioni nello stesso giorno usare un suffisso descrittivo univoco che inizi con una lettera. Prima di creare ogni cartella verificare con `research_owner` e tutti gli slug previsti che il nome scelto appartenga al set atteso, altrimenti cambiare suffisso. Rispettare licenze e limiti di accesso anche nella pubblicazione degli asset. Usare gli importatori solo quando le assunzioni documentate in [sources.md](references/sources.md) sono vere.
- Completare i dati effettivi richiesti da ogni funzione. Se mancano, mantenere la lacuna esplicita: `collation: null` per prodotto incompleto; `null` per misura assente; nessun rating inventato. `features.*.requested` esprime una richiesta, non la disponibilità. Valutare ogni evento con il proprio prodotto. Controllare carte raggiungibili, copertura dei voti, regole di scelta, numero di buste, profili dei bot e prerequisiti pertinenti. Una lacuna circoscritta deve lasciare utilizzabili gli eventi indipendenti.
- Nell'inventario includere separatamente WR Draft, WR Sealed e prospettive Standard/Pioneer/Modern/Pauper, seguendo `docs/statistics.md`. Controllare che il metagame contenga osservazioni effettive e che le carte siano abbinate al catalogo; un `discovery.json` vuoto o la sola presenza dei filtri non completa la ricerca Constructed. Etichettare i profili con sole misure di torneo senza presentarli come recensioni strategiche complete.
- Non creare builder del set, condizioni sul suo nome nei motori, database o interfacce amministrative. Se una nuova procedura di gioco non rientra nelle operazioni esistenti, descrivere il limite e realizzare solo l'estensione condivisa necessaria nel perimetro autorizzato.

## Chiudere con evidenze

Costruire offline con `python build_site.py` e lanciare `python -m unittest test_expansion_data.py`. Eseguire i controlli pertinenti di [verification.md](../../../docs/verification.md), compresi build offline, contratto, collazione, isolamento e salvataggi se coinvolti. Confrontare `availability.json` e `runtime.json` sotto `dist/sets/<slug>/data/` con la matrice delle dipendenze e gli eventi predefiniti. Servire `dist/`, configurare le variabili browser documentate, eseguire `node verify-atlas-expansions.cjs <slug>` e visitare le route del nuovo manifest; i test con route FRA fisse non certificano il nuovo set. Confrontare la homepage e confermare ogni variazione del set in evidenza e degli accessi rapidi, soprattutto in assenza di `home.featured` o `home.quickTools`. Verificare ricerca, filtri, anteprime con mouse/tastiera/tocco e messaggi sui dati mancanti.

Provare almeno un altro set come controllo e, dove applicabile, eventi alternativi, salvataggio, ripresa, import incompatibile e fallimento del backup su dati di prova. Verificare che non cambino record e replay estranei. Se una prova non è applicabile o è bloccata indicarne il motivo.

Consegnare una tabella per funzionalità: disponibile, dato mancante preciso, fonte da consultare, limite di acquisizione e prossima azione. Separare fonte conosciuta, pagina letta, dato acquisito e integrazione verificata. Nuovo set registrato non significa copertura completa. Commit, push e modifica delle pipeline restano soggetti alle autorizzazioni della sessione.
