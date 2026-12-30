# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Manuel Sorrentino

"""Canone concordato a Roma: rifà i calcoli dell'articolo del 29 dicembre 2026.

Python 3.10+, solo libreria standard. Input: le tabelle 5-8 della nota
"Statistiche trimestrali - Residenziale 3 | 2026" dell'Agenzia Entrate - OMI
(pubblicata il 3 dicembre 2026), riportate qui sotto. Risultati stampati in JSON.

Fonte dei dati: Agenzia Entrate - OMI. Elaborazioni: Manuel Sorrentino.
Nota: i canoni OMI sono in milioni di euro arrotondati all'unità, quindi i
canoni medi per contratto sono approssimati (errore massimo circa +/- 200 euro
l'anno nei segmenti più piccoli).
"""
import json

# Nuovi contratti di abitazioni locate per intero, III trimestre 2026
# (numero, canone annuo complessivo in milioni di euro)
OMI = {
    "Roma": {
        "ORD_L": (2619, 35), "ORD_T": (1956, 21),
        "AGE_L": (6575, 82), "AGE_T": (2507, 29),
        "totale": (13657, 168), "stanze_AGE_T": (5462, 32),
    },
    "Milano": {
        "ORD_L": (6693, 99), "ORD_T": (6350, 72),
        "AGE_L": (3751, 52), "AGE_T": (1378, 17),
        "totale": (18172, 239), "stanze_AGE_T": (1325, 7),
    },
    "Italia": {
        "ORD_L": (94706, 695), "ORD_T": (77740, 478),
        "AGE_L": (63109, 472), "AGE_T": (22630, 171),
        "totale": (258185, 1816), "stanze_AGE_T": (32253, 127),
    },
}

# Esempio di IMU: rendita catastale ipotetica di 1.000 euro, aliquota
# Roma Capitale 11,4 per mille, riduzione del 25% per il canone concordato
# (art. 1, comma 760, L. 160/2019).
RENDITA = 1000.0
IMU_RATE = 0.0114
IMU_BASE = RENDITA * 1.05 * 160


def avg_rent(n, mln):
    return mln * 1e6 / n


def main():
    out = {}
    for city, seg in OMI.items():
        n_tot = seg["totale"][0]
        n_age = seg["AGE_L"][0] + seg["AGE_T"][0]
        out[city] = {
            "quota_agevolati": round(n_age / n_tot, 4),
            "canone_medio_anno": {k: round(avg_rent(*v)) for k, v in seg.items()},
            "canone_medio_mese": {k: round(avg_rent(*v) / 12) for k, v in seg.items()},
        }

    libero = avg_rent(*OMI["Roma"]["ORD_L"])
    concordato = avg_rent(*OMI["Roma"]["AGE_L"])
    imu_full = IMU_RATE * IMU_BASE
    imu_red = imu_full * 0.75
    scen = {
        "libero 4+4, cedolare 21%": (libero, 0.21, imu_full),
        "concordato 3+2, cedolare 10% (oggi)": (concordato, 0.10, imu_red),
        "concordato 3+2, cedolare 5% (nuovi contratti 2027)": (concordato, 0.05, imu_red),
        "concordato 3+2, cedolare 1% (inquilino sotto i 36 anni)": (concordato, 0.01, imu_red),
    }
    net = {}
    for name, (rent, tax, imu) in scen.items():
        n = rent * (1 - tax) - imu
        net[name] = {"canone": round(rent), "cedolare": round(rent * tax),
                     "imu": round(imu), "netto": round(n)}
    base = net["libero 4+4, cedolare 21%"]["netto"]
    for v in net.values():
        v["vs_libero"] = v["netto"] - base

    # canone concordato di pareggio: stesso netto del libero
    breakeven = {}
    for tax in (0.10, 0.05, 0.01):
        r = (base + imu_red) / (1 - tax)
        breakeven[f"{int(tax*100)}%"] = {"canone": round(r),
                                         "sconto_max_su_libero": round(1 - r / libero, 4)}

    out["Roma_esempio_netto"] = net
    out["Roma_pareggio"] = breakeven
    out["Roma_gap_concordato_libero"] = round(1 - concordato / libero, 4)
    # variazione del canone medio per contratto (da variazioni OMI di numero e canone)
    var = {"totale": (0.041, 0.067), "ORD_L": (0.073, 0.120), "AGE_L": (0.036, 0.067)}
    out["Roma_var_canone_medio"] = {k: round((1 + c) / (1 + n) - 1, 4)
                                    for k, (n, c) in var.items()}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
