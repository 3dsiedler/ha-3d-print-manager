"""3D Print Manager: Lager fuer gedruckte Teile in Part-DB.

Aufruf: pm_lager.py <modus> <base64-json>
Der Part-DB-Token wird aus einer Datei gelesen (Standard /config/.secrets/partdb, im JSON als "token_datei" aenderbar),
die Part-DB-Adresse kommt im JSON als "url" (input_text.pm_partdb_url). Ohne URL ist die Funktion aus.

Lagerorte (werden bei Bedarf angelegt):  <Lager-Oberort> -> Verkaufslager / Selbstkostenlager
Kategorie (wird bei Bedarf angelegt):    3D-Druckteile
Je Teil und Lagerort eine Charge. Beschreibung der Charge = aktueller Preis ("VK 4,20 €/Stk · SK 1,10 €/Stk"),
Kommentar = die letzten Buchungen. Preis des Teils (Lieferant "Eigenfertigung") = gewichtete Selbstkosten je Stueck.
Alle Buchungen werden zusaetzlich in /config/print_manager/lager_buchungen.json protokolliert.

Modi:
  bestand           {}                                   -> Uebersicht fuer den Sensor
  einbuchen         {name, lager, menge, sk, vk, notiz, ref}
  storno            {id}                                 -> Buchung rueckgaengig (Menge wieder abziehen)
  auftrag_erledigt  {id}                                 -> Auftrag aus auftraege.json einbuchen und auf erledigt setzen
  druck_fertig      {datei, kosten}                      -> Druck einem offenen Auftrag zaehlen oder frei einbuchen
  rueckgaengig      {undo}                               -> Ergebnis von druck_fertig zuruecknehmen (Fehldruck)
  umbuchen          {name, menge, vk}                    -> Selbstkostenlager -> Verkaufslager
  verkauft          {name, menge, erloes, kunde}         -> aus dem Lager ausbuchen, echten Erloes protokollieren
"""
import base64
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

D = os.environ.get("PM_DATA_DIR", "/config/print_manager")
AUFTRAEGE = D + "/auftraege.json"
LOG = D + "/lager_buchungen.json"
KATEGORIE = "3D-Druckteile"
LIEFERANT = "Eigenfertigung"
LAGER = {"verkauf": "Verkaufslager", "selbstkosten": "Selbstkostenlager"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

modus = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    daten = json.loads(base64.b64decode(sys.argv[2]).decode()) if len(sys.argv) > 2 and sys.argv[2] else {}
except Exception:  # noqa: BLE001
    daten = {}
B = str(daten.get("url") or "").strip().rstrip("/")
if B.lower() in ("unknown", "unavailable", "none"):
    B = ""
OBERORT = str(daten.get("oberort") or "3D-Druck").strip() or "3D-Druck"
TOKEN = ""
_cache = {}


# ---------------------------------------------------------------- Hilfen
def jetzt():
    return time.strftime("%d.%m.%Y %H:%M")


def zahl(x, d=0.0):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return d


def eur(x):
    return ("%.2f" % x).replace(".", ",")


def mg(x):
    return ("%g" % round(x, 3)).replace(".", ",")


def json_laden(pfad, leer):
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return leer


def json_speichern(pfad, d):
    os.makedirs(D, exist_ok=True)
    with open(pfad + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(pfad + ".tmp", pfad)


def protokoll(eintrag):
    log = json_laden(LOG, [])
    eintrag.setdefault("id", str(int(time.time() * 1000)))
    while any(e.get("id") == eintrag["id"] for e in log):
        eintrag["id"] = str(int(eintrag["id"]) + 1)
    eintrag.setdefault("zeit", int(time.time()))
    log.append(eintrag)
    json_speichern(LOG, log[-2000:])
    return eintrag["id"]


def teilname_aus_datei(datei):
    n = os.path.basename(str(datei or "")).strip()
    return re.sub(r"\.gcode$", "", n, flags=re.I) or "Druckteil"


# ---------------------------------------------------------------- Part-DB
def api(methode, pfad, body=None, ctype="application/ld+json"):
    d = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(B + pfad, data=d, method=methode, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/ld+json", "Content-Type": ctype, "User-Agent": "HA-PrintManager"})
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        t = r.read().decode("utf-8", "replace")
        return json.loads(t) if t else None


def patch(pfad, body):
    return api("PATCH", pfad, body, "application/merge-patch+json")


def members(d):
    return (d.get("hydra:member") or d.get("member") or []) if isinstance(d, dict) else []


def iri(x):
    return x.get("@id") if isinstance(x, dict) else x


def verbinden():
    global TOKEN
    if not B:
        raise Fehler("Part-DB ist nicht eingerichtet (Einstellungen: Part-DB-URL)")
    pfad = str(daten.get("token_datei") or "/config/.secrets/partdb")
    try:
        TOKEN = open(pfad, encoding="utf-8").read().strip()
    except OSError:
        raise Fehler("Part-DB-Token fehlt (%s)" % pfad)
    try:
        api("GET", "/api/categories?itemsPerPage=1")
    except urllib.error.HTTPError as e:
        raise Fehler("Part-DB antwortet mit HTTP %s" % e.code)
    except Exception:  # noqa: BLE001
        raise Fehler("Part-DB nicht erreichbar (%s)" % B)


class Fehler(Exception):
    pass


def finde_oder_lege_an(pfad, name, eltern=None):
    for x in members(api("GET", pfad + "?itemsPerPage=200&name=" + urllib.parse.quote(name))):
        if x.get("name") == name and (iri(x.get("parent")) or None) == eltern:
            return x["@id"]
    body = {"name": name}
    if eltern:
        body["parent"] = eltern
    return api("POST", pfad, body)["@id"]


def kategorie():
    if "kat" not in _cache:
        _cache["kat"] = finde_oder_lege_an("/api/categories", KATEGORIE)
    return _cache["kat"]


def lagerort(art):
    key = "ort_" + art
    if key not in _cache:
        if "oberort" not in _cache:
            _cache["oberort"] = finde_oder_lege_an("/api/storage_locations", OBERORT)
        _cache[key] = finde_oder_lege_an("/api/storage_locations", LAGER[art], _cache["oberort"])
    return _cache[key]


def lieferant():
    if "lief" not in _cache:
        _cache["lief"] = finde_oder_lege_an("/api/suppliers", LIEFERANT)
    return _cache["lief"]


def teil_finden(name):
    for p in members(api("GET", "/api/parts?itemsPerPage=50&name=" + urllib.parse.quote(name))):
        if p.get("name") == name:
            return api("GET", p["@id"])
    return None


def teil_holen_oder_anlegen(name, beschreibung=""):
    t = teil_finden(name)
    if t:
        return t, False
    neu = api("POST", "/api/parts", {"name": name, "category": kategorie(), "tags": "3d-druck,eigenfertigung",
                                     "description": beschreibung[:250],
                                     "comment": "Angelegt vom 3D Print Manager am %s" % jetzt()})
    return api("GET", neu["@id"]), True


def lots_von(teil):
    out = []
    for l in teil.get("partLots") or []:
        if isinstance(l, str) or "amount" not in l:
            l = api("GET", iri(l))
        out.append(l)
    return out


def lot_in(teil, art):
    ort = lagerort(art)
    return next((l for l in lots_von(teil) if iri(l.get("storage_location") or l.get("storageLocation")) == ort), None)


def preise_lesen(text):
    t = str(text or "")
    m_vk = re.search(r"VK\s*([0-9]+(?:[.,][0-9]+)?)", t)
    m_sk = re.search(r"SK\s*([0-9]+(?:[.,][0-9]+)?)", t)
    return (zahl(m_vk.group(1)) if m_vk else 0.0), (zahl(m_sk.group(1)) if m_sk else 0.0)


def preise_text(art, vk, sk):
    if art == "verkauf":
        return "VK %s €/Stk · SK %s €/Stk" % (eur(vk), eur(sk))
    return "SK %s €/Stk" % eur(sk)


def kommentar_dazu(alt, zeile):
    zeilen = [z for z in str(alt or "").splitlines() if z.strip()]
    return "\n".join(([zeile] + zeilen)[:15])


def mittel(alt_menge, alt_preis, neu_menge, neu_preis):
    ges = alt_menge + neu_menge
    if ges <= 0 or alt_preis <= 0:
        return neu_preis
    return (alt_menge * alt_preis + neu_menge * neu_preis) / ges


def entmitteln(alt_menge, mittelwert, ab_menge, preis):
    """Gegenstueck zu mittel(): Zugang wieder aus dem Mittelwert herausrechnen (Storno)."""
    rest = alt_menge - ab_menge
    if rest <= 0.0001 or preis <= 0 or mittelwert <= 0:
        return mittelwert
    return max((alt_menge * mittelwert - ab_menge * preis) / rest, 0)


def lot_aendern(teil, art, delta, vk=None, sk=None, zeile="", storno=False):
    """Menge einer Charge aendern (anlegen, wenn noetig). Bei Zugang werden die Preise gewichtet gemittelt,
    bei storno=True wird der stornierte Zugang wieder herausgerechnet."""
    l = lot_in(teil, art)
    if l is None:
        if delta <= 0:
            raise Fehler("Kein Bestand von '%s' im %s" % (teil.get("name"), LAGER[art]))
        api("POST", "/api/part_lots", {"part": teil["@id"], "storage_location": lagerort(art), "amount": delta,
                                       "instock_unknown": False, "description": preise_text(art, vk or 0, sk or 0),
                                       "comment": zeile})
        return 0.0, delta
    alt = zahl(l.get("amount"))
    neu = alt + delta
    if neu < -0.0001:
        raise Fehler("Nur %s Stk von '%s' im %s" % (mg(alt), teil.get("name"), LAGER[art]))
    a_vk, a_sk = preise_lesen(l.get("description"))
    body = {"amount": max(neu, 0), "comment": kommentar_dazu(l.get("comment"), zeile)}
    if delta > 0:
        n_vk = mittel(alt, a_vk, delta, vk) if vk else a_vk
        n_sk = mittel(alt, a_sk, delta, sk) if sk else a_sk
        body["description"] = preise_text(art, n_vk, n_sk)
    elif storno:
        n_vk = entmitteln(alt, a_vk, -delta, vk or 0)
        n_sk = entmitteln(alt, a_sk, -delta, sk or 0)
        body["description"] = preise_text(art, n_vk, n_sk)
    patch(iri(l), body)
    return alt, max(neu, 0)


def eigen_preis(teil, sk_neu, menge_neu, storno=False):
    """Preis beim Lieferanten 'Eigenfertigung' = gewichtete Selbstkosten je Stueck (nach Zugang bzw. Storno)."""
    if sk_neu <= 0 or menge_neu <= 0:
        return
    bestand = 0.0
    for art in LAGER:
        l = lot_in(teil, art)
        if l is not None:
            bestand += zahl(l.get("amount"))
    bestand = bestand + menge_neu if storno else max(bestand - menge_neu, 0)
    lief = lieferant()
    od = None
    for o in teil.get("orderdetails") or []:
        o = api("GET", iri(o)) if isinstance(o, str) else o
        if iri(o.get("supplier")) == lief:
            od = o
            break
    if od is None:
        od = api("POST", "/api/orderdetails", {"part": teil["@id"], "supplier": lief, "supplierpartnr": "Eigenfertigung"})
    pds = od.get("pricedetails") or []
    pd = (api("GET", iri(pds[0])) if isinstance(pds[0], str) else pds[0]) if pds else None
    if pd is None:
        api("POST", "/api/pricedetails", {"orderdetail": od["@id"], "price": "%.4f" % sk_neu,
                                          "min_discount_quantity": 1, "price_related_quantity": 1})
    else:
        alt = zahl(pd.get("price_per_unit") or pd.get("price"))
        neu = entmitteln(bestand, alt, menge_neu, sk_neu) if storno else mittel(bestand, alt, menge_neu, sk_neu)
        patch(iri(pd), {"price": "%.4f" % neu})


# ---------------------------------------------------------------- Modi
def einbuchen(d=None):
    d = d or daten
    name = str(d.get("name") or "").strip()[:200]
    art = d.get("lager") if d.get("lager") in LAGER else "selbstkosten"
    menge = zahl(d.get("menge"), 1)
    sk = round(zahl(d.get("sk")), 4)
    vk = round(zahl(d.get("vk")), 4) if art == "verkauf" else 0.0
    ref = str(d.get("ref") or "")
    if not name or menge <= 0:
        raise Fehler("Name oder Menge fehlt")
    if ref:
        for e in json_laden(LOG, []):
            if e.get("ref") == ref and e.get("art") == "ein" and not e.get("storniert"):
                return {"ok": True, "id": e["id"], "meldung": "schon gebucht: %s" % name}
    verbinden()
    teil, neu = teil_holen_oder_anlegen(name, str(d.get("beschreibung") or ""))
    notiz = str(d.get("notiz") or "").strip()
    zeile = "%s +%s%s%s" % (jetzt(), mg(menge), (" " + notiz) if notiz else "",
                             " (SK %s%s)" % (eur(sk), (" / VK " + eur(vk)) if vk else ""))
    lot_aendern(teil, art, menge, vk=vk, sk=sk, zeile=zeile)
    try:
        eigen_preis(api("GET", teil["@id"]), sk, menge)
        warn = ""
    except Exception as e:  # noqa: BLE001
        warn = " | Preis nicht gesetzt: %s" % str(e)[:60]
    bid = protokoll({"art": "ein", "name": name, "lager": art, "menge": menge, "sk": sk, "vk": vk, "ref": ref,
                     "notiz": notiz, "teil": teil["@id"]})
    return {"ok": True, "id": bid, "meldung": "%s Stk %s → %s%s%s" % (
        mg(menge), name, LAGER[art], " (neues Teil)" if neu else "", warn)}


def storno(bid=None):
    bid = str(bid or daten.get("id") or "")
    log = json_laden(LOG, [])
    e = next((x for x in log if x.get("id") == bid), None)
    if not e:
        raise Fehler("Buchung %s nicht gefunden" % bid)
    if e.get("storniert"):
        return {"ok": True, "meldung": "war schon storniert"}
    if e.get("art") != "ein":
        raise Fehler("Nur Einbuchungen können storniert werden")
    verbinden()
    teil = api("GET", e["teil"])
    l = lot_in(teil, e["lager"])
    vorhanden = zahl(l.get("amount")) if l else 0.0
    ab = min(vorhanden, zahl(e.get("menge")))
    if ab > 0:
        lot_aendern(teil, e["lager"], -ab, vk=zahl(e.get("vk")), sk=zahl(e.get("sk")), storno=True,
                    zeile="%s -%s Storno (Fehldruck)" % (jetzt(), mg(ab)))
        try:
            eigen_preis(api("GET", teil["@id"]), zahl(e.get("sk")), ab, storno=True)
        except Exception:  # noqa: BLE001
            pass
    log = json_laden(LOG, [])
    for x in log:
        if x.get("id") == bid:
            x["storniert"] = int(time.time())
    json_speichern(LOG, log)
    protokoll({"art": "storno", "name": e["name"], "lager": e["lager"], "menge": ab, "ref": "storno:" + bid})
    fehlt = zahl(e.get("menge")) - ab
    return {"ok": True, "meldung": "%s Stk %s aus %s ausgebucht%s" % (
        mg(ab), e["name"], LAGER[e["lager"]], (" (%s Stk waren schon weg)" % mg(fehlt)) if fehlt > 0.0001 else "")}


def auftraege_laden():
    return json_laden(AUFTRAEGE, [])


def auftrag_setzen(aid, **felder):
    d = auftraege_laden()
    for o in d:
        if o.get("id") == aid:
            o.update(felder)
            o["geaendert"] = int(time.time())
    json_speichern(AUFTRAEGE, d)


def auftrag_erledigt(aid=None):
    aid = str(aid or daten.get("id") or "")
    o = next((x for x in auftraege_laden() if x.get("id") == aid), None)
    if not o:
        raise Fehler("Auftrag %s nicht gefunden" % aid)
    if o.get("status") == "erledigt" and o.get("lager_buchung"):
        return {"ok": True, "id": o["lager_buchung"], "meldung": "Auftrag war schon erledigt und eingebucht"}
    if not B:
        auftrag_setzen(aid, status="erledigt")
        return {"ok": True, "id": "", "meldung": "Auftrag erledigt (ohne Lagerbuchung, Part-DB nicht eingerichtet)"}
    k = o.get("kosten") or {}
    tpd = max(int(zahl(o.get("teile_pro_druck"), 1)), 1)
    stueck = zahl(o.get("stueck_gesamt")) or zahl(o.get("anzahl"), 1) * tpd
    sk = zahl(k.get("selbstkosten_stueck")) or (zahl(k.get("selbstkosten")) / stueck if stueck else 0)
    vk = zahl(k.get("preis_stueck")) or (zahl(k.get("preis")) / stueck if stueck else 0)
    intern = bool(o.get("intern"))
    name = (o.get("bezeichnung") or "").strip()
    if not name or name in ("unknown", "unavailable"):
        name = teilname_aus_datei(o.get("datei")) if o.get("datei") else "Auftrag " + aid
    wer = "intern" if intern else (o.get("kunde") or "Kunde ?")
    erg = einbuchen({"name": name, "lager": "selbstkosten" if intern else "verkauf", "menge": stueck,
                     "sk": sk, "vk": 0 if intern else vk, "ref": "auftrag:" + aid,
                     "notiz": "Auftrag %s (%s%s)" % (time.strftime("%d.%m.%Y", time.localtime(int(o.get("erstellt") or time.time()))),
                                                     wer, (", " + o["vertrieb"]) if not intern and o.get("vertrieb") else ""),
                     "beschreibung": "3D-Druck" + ((" · " + o["filament"]) if o.get("filament") else "")})
    auftrag_setzen(aid, status="erledigt", lager_buchung=erg["id"])
    erg["meldung"] = "Auftrag erledigt: " + erg["meldung"]
    return erg


def druck_fertig():
    datei = str(daten.get("datei") or "").strip()
    kosten = zahl(daten.get("kosten"))
    if not datei or datei in ("unknown", "unavailable"):
        raise Fehler("Kein Dateiname")
    offen = sorted([o for o in auftraege_laden() if o.get("status") == "geplant" and o.get("datei") == datei],
                   key=lambda o: o.get("erstellt") or 0)
    if offen:
        o = offen[0]
        fertig = int(zahl(o.get("drucke_fertig"))) + 1
        soll = max(int(zahl(o.get("anzahl"), 1)), 1)
        auftrag_setzen(o["id"], drucke_fertig=fertig)
        name = o.get("bezeichnung") or teilname_aus_datei(datei)
        if fertig >= soll:
            erg = auftrag_erledigt(o["id"])
            erg["undo"] = "auftrag:%s:%s" % (o["id"], erg.get("id", ""))
            erg["meldung"] = "Druck %d/%d für %s – %s" % (fertig, soll, name, erg["meldung"])
            return erg
        return {"ok": True, "undo": "zaehler:" + o["id"],
                "meldung": "Druck %d/%d für Auftrag %s gezählt" % (fertig, soll, name)}
    if not B:
        return {"ok": True, "undo": "", "meldung": "kein Auftrag, Lager aus"}
    erg = einbuchen({"name": teilname_aus_datei(datei), "lager": "selbstkosten", "menge": 1, "sk": kosten,
                     "ref": "druck:%s:%s" % (datei, daten.get("zeit") or int(time.time())),
                     "notiz": "freier Druck", "beschreibung": "3D-Druck (ohne Auftrag)"})
    erg["undo"] = "frei:" + erg["id"]
    return erg


def rueckgaengig():
    u = str(daten.get("undo") or "").split(":")
    if u[0] == "frei" and len(u) > 1:
        return storno(u[1])
    if u[0] in ("zaehler", "auftrag") and len(u) > 1:
        o = next((x for x in auftraege_laden() if x.get("id") == u[1]), None)
        if not o:
            raise Fehler("Auftrag %s nicht gefunden" % u[1])
        meldung = ""
        if u[0] == "auftrag" and len(u) > 2 and u[2]:
            meldung = storno(u[2])["meldung"] + " · "
        auftrag_setzen(u[1], drucke_fertig=max(int(zahl(o.get("drucke_fertig"))) - 1, 0),
                       **({"status": "geplant", "lager_buchung": ""} if u[0] == "auftrag" else {}))
        return {"ok": True, "meldung": meldung + "Druck für Auftrag %s wieder abgezogen" % (o.get("bezeichnung") or u[1])}
    return {"ok": True, "meldung": "nichts zurückzunehmen"}


def umbuchen():
    name = str(daten.get("name") or "").strip()
    menge = zahl(daten.get("menge"), 1)
    vk = zahl(daten.get("vk"))
    if not name or menge <= 0 or vk <= 0:
        raise Fehler("Teil, Menge und Verkaufspreis angeben")
    verbinden()
    teil = teil_finden(name)
    if not teil:
        raise Fehler("Teil '%s' nicht in Part-DB" % name)
    l = lot_in(teil, "selbstkosten")
    _, sk = preise_lesen(l.get("description") if l else "")
    lot_aendern(teil, "selbstkosten", -menge, zeile="%s -%s → Verkaufslager" % (jetzt(), mg(menge)))
    lot_aendern(api("GET", teil["@id"]), "verkauf", menge, vk=vk, sk=sk,
                zeile="%s +%s aus Selbstkostenlager (SK %s / VK %s)" % (jetzt(), mg(menge), eur(sk), eur(vk)))
    protokoll({"art": "umbuchen", "name": name, "lager": "verkauf", "menge": menge, "sk": sk, "vk": vk, "teil": teil["@id"]})
    return {"ok": True, "meldung": "%s Stk %s → Verkaufslager (VK %s €/Stk)" % (mg(menge), name, eur(vk))}


def verkauft():
    name = str(daten.get("name") or "").strip()
    menge = zahl(daten.get("menge"), 1)
    erloes = zahl(daten.get("erloes"))
    kunde = str(daten.get("kunde") or "").strip()
    if kunde in ("unknown", "unavailable"):
        kunde = ""
    if not name or menge <= 0:
        raise Fehler("Teil und Menge angeben")
    verbinden()
    teil = teil_finden(name)
    if not teil:
        raise Fehler("Teil '%s' nicht in Part-DB" % name)
    da_ges = sum(zahl(l.get("amount")) for l in (lot_in(teil, a) for a in LAGER) if l)
    if da_ges + 0.0001 < menge:
        raise Fehler("Nur %s Stk von '%s' am Lager" % (mg(da_ges), name))
    rest = menge
    sk_summe = 0.0
    quellen = []
    for art in ("verkauf", "selbstkosten"):
        l = lot_in(teil, art)
        da = zahl(l.get("amount")) if l else 0.0
        nimm = min(da, rest)
        if nimm > 0:
            _, sk = preise_lesen(l.get("description"))
            sk_summe += nimm * sk
            lot_aendern(teil, art, -nimm, zeile="%s -%s verkauft%s für %s €" % (
                jetzt(), mg(nimm), (" an " + kunde) if kunde else "", eur(erloes * nimm / menge)))
            teil = api("GET", teil["@id"])
            quellen.append("%s aus %s" % (mg(nimm), LAGER[art]))
            rest -= nimm
    gewinn = erloes - sk_summe
    protokoll({"art": "verkauf", "name": name, "menge": menge, "erloes": round(erloes, 2), "sk_summe": round(sk_summe, 2),
               "gewinn": round(gewinn, 2), "kunde": kunde, "teil": teil["@id"]})
    return {"ok": True, "meldung": "%s Stk %s verkauft für %s € (Selbstkosten %s €, Gewinn %s €) · %s" % (
        mg(menge), name, eur(erloes), eur(sk_summe), eur(gewinn), ", ".join(quellen))}


def bestand():
    log = json_laden(LOG, [])
    vk_log = [e for e in log if e.get("art") == "verkauf"]
    jahr = time.strftime("%Y")
    out = {"status": "ok", "teile": [], "stueck_verkauf": 0, "stueck_selbstkosten": 0, "wert_sk": 0.0, "wert_vk": 0.0,
           "verkauft_stueck": sum(zahl(e.get("menge")) for e in vk_log),
           "umsatz": round(sum(zahl(e.get("erloes")) for e in vk_log), 2),
           "gewinn": round(sum(zahl(e.get("gewinn")) for e in vk_log), 2),
           "umsatz_jahr": round(sum(zahl(e.get("erloes")) for e in vk_log if time.strftime("%Y", time.localtime(e.get("zeit", 0))) == jahr), 2),
           "gewinn_jahr": round(sum(zahl(e.get("gewinn")) for e in vk_log if time.strftime("%Y", time.localtime(e.get("zeit", 0))) == jahr), 2),
           "letzte": [{"zeit": time.strftime("%d.%m. %H:%M", time.localtime(e.get("zeit", 0))), "art": e.get("art"),
                       "name": e.get("name"), "menge": e.get("menge"), "lager": LAGER.get(e.get("lager"), ""),
                       "betrag": e.get("erloes") if e.get("art") == "verkauf" else e.get("sk"),
                       "storniert": bool(e.get("storniert"))} for e in reversed(log[-12:])]}
    if not B:
        out["status"] = "aus"
        return out
    verbinden()
    kat = kategorie()
    orte = {lagerort("verkauf"): "verkauf", lagerort("selbstkosten"): "selbstkosten"}
    seite = 1
    while seite <= 20:
        m = members(api("GET", "/api/parts?itemsPerPage=100&page=%d&category=%s" % (seite, kat.rsplit("/", 1)[-1])))
        for p in m:
            z = {"name": p.get("name"), "verkauf": 0.0, "selbstkosten": 0.0, "vk": 0.0, "sk_verkauf": 0.0, "sk": 0.0}
            for l in lots_von(p):
                art = orte.get(iri(l.get("storage_location") or l.get("storageLocation")))
                if not art:
                    continue
                vk, sk = preise_lesen(l.get("description"))
                z[art] += zahl(l.get("amount"))
                if art == "verkauf":
                    z["vk"], z["sk_verkauf"] = vk, sk
                else:
                    z["sk"] = sk
            if z["verkauf"] or z["selbstkosten"]:
                out["teile"].append(z)
                out["stueck_verkauf"] += z["verkauf"]
                out["stueck_selbstkosten"] += z["selbstkosten"]
                out["wert_sk"] += z["verkauf"] * z["sk_verkauf"] + z["selbstkosten"] * z["sk"]
                out["wert_vk"] += z["verkauf"] * z["vk"]
        if len(m) < 100:
            break
        seite += 1
    out["teile"].sort(key=lambda z: z["name"].lower())
    out["wert_sk"] = round(out["wert_sk"], 2)
    out["wert_vk"] = round(out["wert_vk"], 2)
    out["namen"] = [z["name"] for z in out["teile"]]
    out["anzahl"] = len(out["teile"])
    return out


MODI = {"bestand": bestand, "einbuchen": einbuchen, "storno": storno, "auftrag_erledigt": auftrag_erledigt,
        "druck_fertig": druck_fertig, "rueckgaengig": rueckgaengig, "umbuchen": umbuchen, "verkauft": verkauft}

try:
    if modus not in MODI:
        raise Fehler("unbekannter Modus '%s'" % modus)
    erg = MODI[modus]()
except Fehler as e:
    erg = {"ok": False, "status": "fehler", "meldung": str(e)}
except urllib.error.HTTPError as e:
    erg = {"ok": False, "status": "fehler", "meldung": "Part-DB HTTP %s %s" % (e.code, e.read().decode("utf-8", "replace")[:160])}
except Exception as e:  # noqa: BLE001
    erg = {"ok": False, "status": "fehler", "meldung": "%s %s" % (type(e).__name__, str(e)[:120])}
print(json.dumps(erg, ensure_ascii=False))
