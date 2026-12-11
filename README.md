# Manuel Sorrentino | Portfolio professionale

Portfolio di Manuel Sorrentino, laureato in Economia e Gestione delle Imprese a Roma, con lavori su Value at Risk, mercati energetici e analisi dei dati.

- [Profilo e progetti](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/)
- [Tesi sul rischio nei mercati italiani del gas e dell’elettricità](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/value-at-risk.html)
- [Laboratorio interattivo sul VaR storico](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/laboratorio-var.html)
- [Professional profile in English](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/profile-en.html)

## Analisi delle locazioni residenziali

[Quanto costa una camera vuota?](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/simulatore-sfitto.html) confronta due scenari di locazione su canone, giorni di sfitto e costi. Include il [modello Excel](https://manuel-sorrentino.github.io/manuel-sorrentino-portfolio/files/Simulatore_sfitto_Manuel_Sorrentino.xlsx) e il [notebook Python su Kaggle](https://www.kaggle.com/code/manuelsorrentino/residential-room-rent-and-vacancy-analysis). La versione 1.0.0 del notebook è archiviata su [Zenodo](https://doi.org/10.5281/zenodo.25086907). Per il caso di esempio consulta l’[articolo Medium in inglese](https://medium.com/@manuel.sorrentino84/how-much-does-a-vacant-room-cost-c0d971fe850e) o il [post LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7537095386277072896/).

## Riprodurre il laboratorio

Il [file CSV](./dati/var-perdite-simulate.csv) contiene 20 perdite simulate in euro, ordinate in senso crescente. Ogni riga rappresenta uno scenario, non una data di mercato. Il laboratorio usa il rango superiore `ceil(confidenza × numero di perdite)`, contando le posizioni da 1. Un superamento è una perdita strettamente maggiore della soglia.

| Confidenza | Rango | VaR a un giorno | Superamenti nel campione |
| --- | ---: | ---: | ---: |
| 90% | 18 | €1.600 | 2 |
| 95% | 19 | €2.200 | 1 |
| 99% | 20 | €4.000 | 0 |

Il CSV è sintetico e serve a riprodurre il calcolo didattico. Nella tesi le serie PUN, PSV e TTF sono analizzate in periodi di calibrazione distinti.

[Profilo LinkedIn di Manuel Sorrentino](https://www.linkedin.com/in/manuelsorrentino/)
