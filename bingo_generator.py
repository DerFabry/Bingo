#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Bingo-Generator für ein Pfadfinderlager "Die drei ???"

Benötigt:
    pip install reportlab pillow

Ordnerstruktur:

projekt/
│
├── bingo_generator.py
├── motive.csv
│
└── bilder/
    ├── 01_justus.png
    ├── 02_peter.png
    └── ...

motive.csv:
nummer,name,hinweis
1,Justus,Der Erste Detektiv
2,Peter,Der sportliche Detektiv
"""

import csv
import os
import random
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

# ======================
# Einstellungen
# ======================

ANZAHL_KARTEN = 30
GRID = 5
FREIFELD = True
SEED = 2026

BILDORDNER = "bilder"
MOTIVE_CSV = "motive.csv"

PDF_KARTEN = "bingo_karten.pdf"
PDF_ZIEHKARTEN = "ziehkarten.pdf"
CSV_KARTEN = "karteninhalt.csv"
TXT_ZIEHLISTE = "ziehliste.txt"
TXT_INFO = "satzinfo.txt"


def lade_motive():
    motive = {}

    if os.path.exists(MOTIVE_CSV):
        with open(MOTIVE_CSV, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                motive[int(row["nummer"])] = {
                    "name": row.get("name", ""),
                    "hinweis": row.get("hinweis", "")
                }

    bilder = []

    for datei in os.listdir(BILDORDNER):
        if not datei.lower().endswith(".png"):
            continue

        stem = Path(datei).stem

        try:
            nummer = int(stem.split("_")[0])
        except ValueError:
            print(f"Übersprungen: {datei}")
            continue

        name = stem.split("_", 1)[1] if "_" in stem else f"Motiv {nummer}"

        meta = motive.get(nummer, {})

        bilder.append({
            "nummer": nummer,
            "name": meta.get("name", name.replace("_", " ").title()),
            "hinweis": meta.get("hinweis", ""),
            "pfad": os.path.join(BILDORDNER, datei)
        })

    bilder.sort(key=lambda x: x["nummer"])
    return bilder


def generiere_karten(bilder):
    random.seed(SEED)

    karten = []
    bereits = set()

    while len(karten) < ANZAHL_KARTEN:
        benoetigt = GRID * GRID - (1 if FREIFELD else 0)

        auswahl = random.sample(bilder, benoetigt)

        signatur = tuple(sorted(x["nummer"] for x in auswahl))

        if signatur in bereits:
            continue

        bereits.add(signatur)

        random.shuffle(auswahl)

        karte = []
        idx = 0

        for z in range(GRID):
            zeile = []

            for s in range(GRID):
                mitte = (z == GRID // 2 and s == GRID // 2)

                if FREIFELD and mitte:
                    zeile.append(None)
                else:
                    zeile.append(auswahl[idx])
                    idx += 1

            karte.append(zeile)

        karten.append(karte)

    return karten


def speichere_karten_csv(karten):
    with open(CSV_KARTEN, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["karte", "zeile", "spalte", "inhalt"])

        for knr, karte in enumerate(karten, start=1):
            for z in range(GRID):
                for s in range(GRID):
                    feld = karte[z][s]
                    wert = "FREI" if feld is None else feld["nummer"]
                    w.writerow([knr, z, s, wert])


def erzeuge_bingo_pdf(karten):
    c = canvas.Canvas(PDF_KARTEN, pagesize=A4)

    breite, hoehe = A4

    feld = 48
    karten_pro_seite = 2

    for i, karte in enumerate(karten):

        pos = i % karten_pro_seite

        if pos == 0 and i > 0:
            c.showPage()

        start_x = 60
        start_y = hoehe - 80 if pos == 0 else hoehe / 2 - 20

        c.setFont("Helvetica-Bold", 14)
        c.drawString(start_x, start_y + 20, f"Bingo-Karte #{i+1}")

        for z in range(GRID):
            for s in range(GRID):

                x = start_x + s * feld
                y = start_y - (z + 1) * feld

                c.rect(x, y, feld, feld)

                eintrag = karte[z][s]

                if eintrag is None:
                    c.setFont("Helvetica-Bold", 12)
                    c.drawCentredString(
                        x + feld / 2,
                        y + feld / 2,
                        "FREI"
                    )
                else:
                    c.drawImage(
                        ImageReader(eintrag["pfad"]),
                        x + 2,
                        y + 10,
                        width=feld - 4,
                        height=feld - 14,
                        preserveAspectRatio=True
                    )

                    c.setFont("Helvetica", 7)
                    c.drawCentredString(
                        x + feld / 2,
                        y + 3,
                        str(eintrag["nummer"])
                    )

    c.save()


def erzeuge_ziehkarten_pdf(bilder):
    c = canvas.Canvas(PDF_ZIEHKARTEN, pagesize=A4)

    breite, hoehe = A4

    pro_seite = 16

    for idx, motiv in enumerate(bilder):

        pos = idx % pro_seite

        if pos == 0 and idx > 0:
            c.showPage()

        reihe = pos // 4
        spalte = pos % 4

        x = 30 + spalte * 130
        y = hoehe - 40 - (reihe + 1) * 175

        c.rect(x, y, 115, 160)

        c.drawImage(
            ImageReader(motiv["pfad"]),
            x + 5,
            y + 35,
            width=105,
            height=110,
            preserveAspectRatio=True
        )

        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(
            x + 57,
            y + 20,
            f'{motiv["nummer"]:02d} {motiv["name"]}'
        )

    c.save()


def erzeuge_ziehliste(bilder):
    reihenfolge = bilder[:]
    random.seed(SEED)
    random.shuffle(reihenfolge)

    with open(TXT_ZIEHLISTE, "w", encoding="utf-8") as f:
        for m in reihenfolge:
            f.write(
                f'{m["nummer"]:02d} - {m["name"]} - {m["hinweis"]}\n'
            )


def speichere_info(bilder):
    with open(TXT_INFO, "w", encoding="utf-8") as f:
        f.write(f"Seed: {SEED}\n")
        f.write(f"Anzahl Motive: {len(bilder)}\n")
        f.write(f"Anzahl Karten: {ANZAHL_KARTEN}\n")


def main():
    bilder = lade_motive()

    minimum = GRID * GRID - (1 if FREIFELD else 0)

    if len(bilder) < minimum:
        raise RuntimeError(
            f"Mindestens {minimum} Motive benötigt."
        )

    karten = generiere_karten(bilder)

    speichere_karten_csv(karten)
    erzeuge_bingo_pdf(karten)
    erzeuge_ziehkarten_pdf(bilder)
    erzeuge_ziehliste(bilder)
    speichere_info(bilder)

    print("Fertig.")


if __name__ == "__main__":
    main()
