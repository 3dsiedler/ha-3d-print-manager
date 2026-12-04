"""3D Print Manager: Kalkulation eines Auftrags als Bild (PNG) und PDF.

Aufruf: pm_auftrag_bild.py <auftrags-id> [zielordner]
Liest /config/print_manager/auftraege.json und schreibt
<zielordner>/<datum>_<kunde>_<bezeichnung>.png und .pdf (Standard /media/print_manager/auftraege,
in HA unter Medien > My media sichtbar, nur mit Anmeldung erreichbar).
Ausgabe: JSON {"ok": true, "png": ..., "pdf": ..., "name": ...} oder {"ok": false, "fehler": ...}.
"""
import glob
import json
import os
import re
import sys
import time

from PIL import Image, ImageDraw, ImageFont

D = os.environ.get("PM_DATA_DIR", "/config/print_manager")
AUFTRAEGE = D + "/auftraege.json"
ZIEL = "/media/print_manager/auftraege"
S = 2  # Skalierung fuer scharfe Schrift

GRUEN_BG = (232, 245, 233)
GRUEN = (67, 160, 71)
BLAU_BG = (227, 242, 253)
BLAU = (30, 136, 229)
LINIE = (210, 210, 210)
TEXT = (33, 33, 33)
GRAU = (97, 97, 97)


def schrift(fett, groesse):
    namen = ["DejaVuSans-Bold.ttf", "DejaVu-Sans-Bold.ttf"] if fett else ["DejaVuSans.ttf", "DejaVu-Sans.ttf"]
    orte = ["/usr/share/fonts/**/", "/usr/local/lib/python3*/site-packages/**/", "/usr/lib/python3*/site-packages/**/"]
    for n in namen:
        for o in orte:
            treffer = glob.glob(o + n, recursive=True)
            if treffer:
                return ImageFont.truetype(treffer[0], groesse * S)
    return ImageFont.load_default(groesse * S)


def eur(x):
    return ("%.2f €" % (x or 0)).replace(".", ",")


def geld(x):
    return ("%.2f" % (x or 0)).replace(".", ",")


def zahl(x, st=2):
    s = ("%." + str(st) + "f") % x
    if st:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def dateiname(a):
    teile = [time.strftime("%Y-%m-%d", time.localtime(a.get("erstellt") or time.time())),
             "Intern" if a.get("intern") else (a.get("kunde") or "Kunde"),
             a.get("bezeichnung") or os.path.splitext(os.path.basename(a.get("datei") or "Auftrag"))[0]]
    n = "_".join(teile)
    n = re.sub(r"[^\w.\- ]+", "", n.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
               .replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue").replace("ß", "ss"))
    return re.sub(r"\s+", "-", n).strip("-")[:90] or "Auftrag"


def positionen(a):
    k = a.get("kosten") or {}
    gl = a.get("grundlage") or {}
    g = a.get("gewicht_g_gesamt") or 0
    st = a.get("stuetzen_g_gesamt") or 0
    h = a.get("druckzeit_h_gesamt") or 0
    druck = (k.get("material") or 0) + (k.get("strom") or 0) + (k.get("maschine") or 0)
    pkg = gl.get("preis_kg") or ((k.get("material") or 0) / g * 1000 if g else 0)
    mat = "%s g%s × %s €/kg" % (zahl(g - st, 0), (" + %s g Stützen" % zahl(st, 0)) if st else "", geld(pkg))
    strom = "%s h × %s kWh/h" % (zahl(h), zahl(gl["kwh_h"], 3)) if "kwh_h" in gl else "%s h" % zahl(h)
    ms = gl.get("maschine_satz") or ((k.get("maschine") or 0) / h if h else 0)
    ap = gl.get("ausschuss_pct") if "ausschuss_pct" in gl else ((k.get("ausschuss") or 0) / druck * 100 if druck else 0)
    pos = [("Material", mat, k.get("material")),
           ("Strom", strom, k.get("strom")),
           ("Maschine", "%s h × %s €/h" % (zahl(h), geld(ms)), k.get("maschine"))]
    if k.get("ausschuss"):
        pos.append(("Ausschuss-Puffer", "%s %% der Druckkosten" % zahl(ap, 0), k.get("ausschuss")))
    pos += [("Rüsten", ("%s min" % zahl(gl["ruesten_min"], 0)) if "ruesten_min" in gl else "", k.get("ruesten")),
            ("Nacharbeit", ("%s min" % zahl(gl["nacharbeit_min"], 0)) if "nacharbeit_min" in gl else "", k.get("lohn")),
            ("Konstruktion", ("%s h" % zahl(gl["konstruktion_h"])) if "konstruktion_h" in gl else "", k.get("konstruktion"))]
    if k.get("verpackung"):
        pos.append(("Verpackung & Versand", "pauschal", k.get("verpackung")))
    return pos


def zeichnen(a):
    k = a.get("kosten") or {}
    stk = a.get("stueck_gesamt") or 1
    n = a.get("anzahl") or 1
    tpd = a.get("teile_pro_druck") or 1
    sk = k.get("selbstkosten") or 0
    preis = k.get("preis") or 0
    intern = a.get("intern")
    mp = (k.get("gebuehr") or 0) > 0

    f_titel, f_preis, f_text, f_klein = schrift(True, 17), schrift(True, 22), schrift(False, 14), schrift(False, 12)
    f_fett = schrift(True, 14)
    B, R = 640 * S, 20 * S
    bild = Image.new("RGB", (B, 2000 * S), "white")
    d = ImageDraw.Draw(bild)

    def text(x, y, t, f, farbe=TEXT, rechts=False):
        if rechts:
            x -= d.textlength(t, font=f)
        d.text((x, y), t, font=f, fill=farbe)
        return y + f.size * 1.35

    def umbrechen(t, f, breite):
        zeilen, z = [], ""
        for w in t.split(" "):
            p = (z + " " + w).strip()
            if d.textlength(p, font=f) <= breite or not z:
                z = p
            else:
                zeilen.append(z)
                z = w
        return zeilen + [z]

    # Kopf
    titel = ("Intern" if intern else (a.get("kunde") or "Kunde")) + ((" – " + a["bezeichnung"]) if a.get("bezeichnung") else "")
    zeilen = [(z, f_titel, TEXT) for z in umbrechen(titel, f_titel, B - 2 * R - 24 * S)]
    preiszeile = eur(preis) + (" Selbstkosten" if intern else (" Verkaufspreis" if mp else " netto"))
    if stk > 1:
        preiszeile += " · " + eur(preis / stk) + " je Stück"
    zeilen.append((preiszeile, f_preis, TEXT))
    info = "%d× Druck%s · %s g · %s h Druckzeit" % (n, (" à %d Teile = %d Stück" % (tpd, stk)) if tpd > 1 else "",
                                                     zahl(a.get("gewicht_g_gesamt") or 0, 1), zahl(a.get("druckzeit_h_gesamt") or 0))
    for z in umbrechen(info, f_text, B - 2 * R - 24 * S):
        zeilen.append((z, f_text, GRAU))
    zeilen.append(("Filament: " + (a.get("filament") or "–"), f_text, GRAU))
    farbe_bg, farbe = (BLAU_BG, BLAU) if intern else (GRUEN_BG, GRUEN)
    hoehe = sum(f.size * 1.35 for _, f, _ in zeilen) + 20 * S
    d.rounded_rectangle((R, R, B - R, R + hoehe), radius=8 * S, fill=farbe_bg)
    d.rounded_rectangle((R, R, R + 5 * S, R + hoehe), radius=2 * S, fill=farbe)
    y = R + 10 * S
    for t, f, c in zeilen:
        y = text(R + 16 * S, y, t, f, c)
    y = R + hoehe + 16 * S

    # Tabelle
    spalten = [R, R + 190 * S, R + 450 * S, R + 535 * S, B - R]
    zh = 30 * S

    def zeile(werte, fett=False, kopf=False):
        nonlocal y
        if kopf:
            d.rectangle((R, y, B - R, y + zh), fill=(245, 245, 245))
        f = f_fett if (fett or kopf) else f_text
        for i, w in enumerate(werte):
            if not w:
                continue
            ty = y + (zh - f.size) / 2 - 1 * S
            if i >= 2 and not kopf:
                text(spalten[i + 1] - 8 * S, ty, w, f, rechts=True)
            else:
                text(spalten[i] + 8 * S, ty, w, f)
        y += zh
        d.line((R, y, B - R, y), fill=LINIE, width=S)

    oben = y
    d.line((R, y, B - R, y), fill=LINIE, width=S)
    zeile(["Kostenart", "Grundlage", "Betrag", "Anteil"], kopf=True)
    for name, grund, betrag in positionen(a):
        zeile([name, grund, eur(betrag), "%d %%" % round((betrag or 0) / sk * 100) if sk else ""])
    zeile(["Selbstkosten", (eur(sk / stk) + " je Stück") if stk > 1 else "", eur(sk), ""], fett=True)
    if not intern:
        auf = k.get("aufschlag") or 0
        zeile(["Aufschlag", "%s %%" % zahl(auf / sk * 100, 0) if sk else "", eur(auf), ""])
        if mp:
            zeile(["Erlös netto", "", eur(sk + auf), ""], fett=True)
            zeile(["Marktplatz-Gebühr", "", eur(k.get("gebuehr")), ""])
            zeile(["Verkaufspreis", (eur(preis / stk) + " je Stück") if stk > 1 else "", eur(preis), ""], fett=True)
        else:
            zeile(["Angebot netto", (eur(preis / stk) + " je Stück") if stk > 1 else "", eur(preis), ""], fett=True)
    for x in spalten:
        d.line((x, oben, x, y), fill=LINIE, width=S)

    # Fuss
    y += 12 * S
    fuss = "Stand " + time.strftime("%d.%m.%Y", time.localtime(a.get("erstellt") or time.time()))
    if a.get("datei"):
        fuss += " · G-Code: " + os.path.basename(a["datei"])
    for z in umbrechen(fuss, f_klein, B - 2 * R):
        y = text(R, y, z, f_klein, GRAU)
    return bild.crop((0, 0, B, int(y + R)))


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "fehler": "Auftrags-ID fehlt"}))
        return
    aid = sys.argv[1].strip()
    ziel = sys.argv[2] if len(sys.argv) > 2 else ZIEL
    try:
        alle = json.load(open(AUFTRAEGE, encoding="utf-8"))
    except Exception as e:
        print(json.dumps({"ok": False, "fehler": "auftraege.json: %s" % e}))
        return
    a = next((o for o in alle if str(o.get("id")) == aid), None)
    if not a:
        print(json.dumps({"ok": False, "fehler": "Auftrag %s nicht gefunden" % aid}))
        return
    os.makedirs(ziel, exist_ok=True)
    bild = zeichnen(a)
    name = dateiname(a)
    png, pdf = os.path.join(ziel, name + ".png"), os.path.join(ziel, name + ".pdf")
    bild.save(png, optimize=True)
    # PDF: Bild auf A4-Breite (180 mm Inhalt) setzen
    bild.save(pdf, "PDF", resolution=bild.width / (180 / 25.4))
    print(json.dumps({"ok": True, "png": png, "pdf": pdf, "name": name}, ensure_ascii=False))


if __name__ == "__main__":
    main()
