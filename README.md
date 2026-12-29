# Manuel Sorrentino | Portfolio professionale

Portfolio di Manuel Sorrentino, laureato in Economia e Gestione delle Imprese a Roma: gestione e analisi immobiliare, con strumenti gratuiti e dati aperti sul mercato romano (rendimenti per zona OMI, affitti brevi e lunghi, valutazioni con DCF). Obiettivo: property, operations e asset management.

- [Profilo e progetti](https://manuelsorrentino.com/)
- [Mappa dei rendimenti degli affitti a Roma](https://manuelsorrentino.com/rendimenti-affitti-roma.html)
- [Calcolatore affitti Roma: breve o lungo?](https://manuelsorrentino.com/calcolatore-affitti-roma.html)
- [Valutazione di un bilocale a Roma con DCF](https://manuelsorrentino.com/valutazione-immobile-roma.html)
- [Professional profile in English](https://manuelsorrentino.com/profile-en.html)

Progetto in corso: [Costalva](https://costalva.com), un agente AI che spiega bollette, contratti e polizze in parole semplici ([scheda](https://manuelsorrentino.com/costalva.html)).

Lavori precedenti sui mercati energetici: [tesi sul Value at Risk nel gas e nell’elettricità](https://manuelsorrentino.com/value-at-risk.html) e [laboratorio interattivo sul VaR storico](https://manuelsorrentino.com/laboratorio-var.html).

## Analisi delle locazioni residenziali

[Quanto costa una camera vuota?](https://manuelsorrentino.com/simulatore-sfitto.html) confronta due scenari di locazione su canone, giorni di sfitto e costi. Include il [modello Excel](https://manuelsorrentino.com/files/Simulatore_sfitto_Manuel_Sorrentino.xlsx) e il [notebook Python su Kaggle](https://www.kaggle.com/code/manuelsorrentino/residential-room-rent-and-vacancy-analysis). La versione 1.0.0 del notebook è archiviata su [Zenodo](https://doi.org/10.5281/zenodo.25086907). Per il caso di esempio consulta l’[articolo Medium in inglese](https://medium.com/@manuel.sorrentino84/how-much-does-a-vacant-room-cost-c0d971fe850e) o il [post LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7537095386277072896/).

[Quanto pesa lo sfitto sul valore del bilocale?](https://manuelsorrentino.com/valutazione-immobile-roma.html#sfitto-e-valore) aggiunge comparabili residenziali, scenari di occupazione e una [query SQL riproducibile](./files/comparabili-bilocale-roma.sql).

## Riprodurre il laboratorio

Il [file CSV](./dati/var-perdite-simulate.csv) contiene 20 perdite simulate in euro, ordinate in senso crescente. Ogni riga rappresenta uno scenario, non una data di mercato. Il laboratorio usa il rango superiore `ceil(confidenza × numero di perdite)`, contando le posizioni da 1. Un superamento è una perdita strettamente maggiore della soglia.

| Confidenza | Rango | VaR a un giorno | Superamenti nel campione |
| --- | ---: | ---: | ---: |
| 90% | 18 | €1.600 | 2 |
| 95% | 19 | €2.200 | 1 |
| 99% | 20 | €4.000 | 0 |

Il CSV è sintetico e serve a riprodurre il calcolo didattico. Nella tesi le serie PUN, PSV e TTF sono analizzate in periodi di calibrazione distinti.

[Profilo LinkedIn di Manuel Sorrentino](https://www.linkedin.com/in/manuelsorrentino/)
