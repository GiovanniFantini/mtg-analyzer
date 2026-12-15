# Profili Limited del 14 dicembre 2026

Verifica locale su base Git `b6a158c` con le modifiche già presenti nella cartella di lavoro. Il registro comprende 22 espansioni e 45 eventi. La sequenza iniziale dei bot si legge dal profilo comune o dall'evento. I pesi delle strategie, le valutazioni e la generazione delle buste sono invariati.

Le impronte funzionali calcolate prima delle modifiche coincidono con quelle incorporate nella build successiva. La tabella riporta i primi dodici caratteri di ogni impronta.

| Set | Evento | Formato | Profilo calcolato |
| --- | --- | --- | --- |
| FRA | draft | b8507e3f2b00 | 4f88f3fad15c |
| FRA | sealed | ccaebe4b807d | 3f7cb8187525 |
| TRK | draft | 9c8a030067f8 | acce3a42dc98 |
| TRK | sealed | c74e6a8d4e53 | 4422d3d2d5a1 |
| TRK | picktwo | b2f91488118c | b7e3a7ed1182 |

Il formato condiviso conserva il profilo calcolato anche per Sealed, dove i bot sono inattivi.

- `python verify-json-contracts.py` ha validato 330 documenti dei set e i profili condivisi.
- `node verify-expansions.cjs` ha confermato 3.000 buste storiche identiche, replay e conservazione delle carte anche in Pick-Two.
- `node verify-draft-engine.cjs` ha controllato 30.000 buste con seme `distribution-audit`, nove strategie e un Draft di 336 carte con replay identico. `node verify-draft-bots.cjs` ha verificato anche le sessioni storiche v1, v2 e v3.
- `node verify-limited-profiles.cjs` ha verificato le strategie iniziali sui tre tavoli, i contatori su 43 pool manuali e le indicazioni sui 40 simulatori senza ricetta. Le prove usano un browser isolato e due copie della prima carta trovata con la parola chiave selezionata.

I risultati riguardano il funzionamento degli strumenti. Non misurano la qualità delle scelte o il rendimento dei mazzi. Le venti espansioni prive di ricetta verificata mantengono le informazioni parziali sul prodotto.
