# 3D Print Manager für Home Assistant

[🇬🇧 English version](README.en.md)

![Version](https://img.shields.io/badge/version-0.1.2--beta-orange)
![Status](https://img.shields.io/badge/status-beta-yellow)
![Lizenz](https://img.shields.io/badge/lizenz-GPL--3.0-blue)

Druckverwaltung, Filamentlager und Auftragskalkulation für **Klipper-Drucker mit Moonraker und Spoolman bzw. [FilaMan](https://www.filaman.app)** – komplett in Home Assistant, als ein Package plus Dashboard.

> ⚠️ **Beta:** Entwickelt und getestet mit einem **Sovol SV08** (Klipper, Moonraker, **FilaMan** über die Spoolman-kompatible API, OrcaSlicer). Das originale Spoolman nutzt dieselbe API und sollte genauso funktionieren, ist aber nicht separat getestet. Andere Moonraker-Drucker sollten funktionieren, sind aber nicht getestet. Rückmeldungen bitte als [Issue](../../issues). OctoPrint/Marlin ist geplant.

> [!CAUTION]
> **Hinweis und Haftungsausschluss**
>
> Dieses Projekt ist mein Versuch, mein eigenes Chaos beim 3D-Druck – Filamentlager, Druckplanung und Kalkulation – mit Home Assistant zu verwalten. Es dient zugleich als Planung für eine spätere Umsetzung als eigene App. Zurzeit ist es sehr speziell auf meine Bedürfnisse und Anforderungen zugeschnitten.
>
> - **Update-Funktion im Code:** Das Package enthält eine Update-Funktion (Knopf „Paket von GitHub aktualisieren“ bzw. `script.pm_aktualisieren`). Sie lädt die neueste Version direkt aus diesem Repository und schreibt sie in deine Home-Assistant-Konfiguration. Was hier veröffentlicht wird, landet damit ohne weitere Prüfung in deinem System.
> - **Mit KI-Unterstützung entwickelt:** Der Code ist mit Hilfe einer KI entstanden. Er kann deshalb falschen, defekten oder sogar schädlichen Code enthalten.
> - **Benutzung auf eigene Gefahr.** Prüfe den Code vor dem Einsatz und lege vorher ein Backup an. Ich übernehme keine Haftung für Schäden an deinem System, deinen Daten oder deinen Geräten.

## Screenshots

| Drucker | Einstellungen mit Verbindungstest |
|---|---|
| <img src="docs/images/drucker.png" width="380" alt="Reiter Drucker"> | <img src="docs/images/einstellungen.png" width="480" alt="Reiter Einstellungen"> |
| **Auftragskalkulation & Bestellliste** | **Wareneingang mit Foto-Upload** |
| <img src="docs/images/auftraege.png" width="480" alt="Reiter Aufträge"> | <img src="docs/images/wareneingang.png" width="380" alt="Reiter Wareneingang"> |
| **Lager** | |
| <img src="docs/images/lager.png" width="480" alt="Reiter Lager"> | |

## Funktionen

**Drucker**
- Senkrechter Fortschrittsbalken mit voraussichtlicher Endzeit, Restzeit, Schichten
- Laufende Kosten des aktuellen Drucks (Filament nach Spulenpreis/-dichte, Strom nach Steckdose)
- Kostenbuchung OK-Druck / Fehldruck mit nachträglichem Umbuchen
- Letzte 10 Drucke mit Vorschaubild
- **Noch zu drucken:** alle G-Codes der letzten x Tage ohne erfolgreichen Druck, mit Vorschaubild
- **Filamentprüfung je Datei** in Druckreihenfolge: reicht die aktive Spule? Sonst passende Spulen aus Druckerplätzen oder Lager vorschlagen – exaktes Material (PLA ≠ PLA+ ≠ PLA+ 2.0), Farbe (sofern im Slicer gesetzt), bei Rollenwechsel im Druck nur gleicher Hersteller
- G-Codes **verwerfen / zurückholen** (Ordner `verworfen` auf dem Drucker, nichts wird gelöscht)
- **Meldung bei Druckende** (fertig, Fehler, abgebrochen): Push aufs Handy und Alexa-Durchsage im einstellbaren Zeitfenster, Ziele im Reiter *Einstellungen*

**Aufträge**
- Kalkulation aus G-Code (Gewicht & Zeit automatisch) oder manuell
- Kostenaufteilung: Material (inkl. Stützen & Brim), Strom (lernender Erfahrungswert kWh/Druckstunde), Maschine, Ausschuss-Puffer, Rüsten, Nacharbeit, Konstruktion, Verpackung & Versand, Aufschlag – kundenbezogen oder intern
- Vertriebsweg Direktverkauf oder Marktplatz: Bei Marktplatz wird die Gebühr (Standard 14 %) auf den Verkaufspreis aufgeschlagen, damit der Netto-Erlös bleibt
- Kennzahlen Druckkosten je Gramm und je Druckstunde
- Mehrere gleiche Teile je Druck: Preis und Selbstkosten je Stück
- Lagerprüfung: Bestand − laufende/anstehende Drucke − geplante Aufträge
- Geplante Aufträge mit Status, Bestellliste mit Mindestbestand und günstigstem Lieferanten-Vorschlag

**Wareneingang**
- Rollen in Spoolman/FilaMan einbuchen: manuell, per Vorlage oder **per Foto vom Typenschild** (KI liest Hersteller, Material, Farbe, Gewicht, Barcode)
- Upload-Karte mit Drag & Drop (PC) bzw. direkter Kamera (Handy)
- Passende bekannte Sorten werden vorgeschlagen (bis zu 3); übernommen wird erst nach deiner Auswahl, alles bleibt änderbar
- Neue Hersteller/Sorten werden nur nach ausdrücklicher Bestätigung angelegt; Barcode wird gespeichert und wiedererkannt
- Händler (z. B. Amazon, Polymaker, Sunlu – einstellbar) und optionale Charge werden an der Spule vermerkt; bevorzugte Händler fließen in den Vorschlag der Bestellliste ein

**Lager**
- Spulen an den Druckerplätzen (mit Überbelegungs-Warnung) und Bestand je Lagerort

**Teilelager** (optional, mit [Part-DB](https://github.com/Part-DB/Part-DB-server))
- Gedruckte Teile landen automatisch in Part-DB, aufgeteilt in **Verkaufslager** und **Selbstkostenlager** (Unterorte von „3D-Druck“, Kategorie „3D-Druckteile“, werden bei Bedarf angelegt)
- Kunden- und Marktplatz-Auftrag erledigt → Verkaufslager mit kalkuliertem Verkaufspreis; interner Auftrag → Selbstkostenlager mit kalkulierten Selbstkosten
- Gehört ein fertiger Druck zu einem geplanten Auftrag (gleiche G-Code-Datei), wird er dort gezählt; nach dem letzten Druck wird der Auftrag automatisch erledigt und eingebucht
- Druck ohne Auftrag → 1 Stück ins Selbstkostenlager mit den gemessenen Kosten (Strom + Filament)
- Fehldrucke werden nicht gebucht; wird ein Druck nachträglich auf Fehldruck gestellt, wird die Buchung zurückgenommen
- Knöpfe **Verkauft** (mit dem tatsächlich erzielten Erlös, Gewinn wird mitgerechnet) und **In Verkauf umbuchen**
- Je Teil und Lager eine Charge; Preise werden bei Zugängen gewichtet gemittelt, der Preis beim Lieferanten „Eigenfertigung“ sind die Selbstkosten je Stück

## Voraussetzungen

| Was | Pflicht | Hinweis |
|---|---|---|
| Home Assistant OS / Supervised | ✅ | getestet mit 2026.10; nutzt `python3` im HA-Container |
| Klipper + Moonraker | ✅ | Moonraker im Netzwerk erreichbar |
| [Moonraker-Integration](https://github.com/marcolivierarsenault/moonraker-home-assistant) (HACS) | ✅ | liefert die Druckersensoren |
| [Spoolman](https://github.com/Donkie/Spoolman) **oder** [FilaMan](https://www.filaman.app) (Spoolman-kompatible API), mit Moonraker verbunden | ✅ | Lager, aktive Spule, Preise |
| [Bar Card](https://github.com/custom-cards/bar-card) (HACS) | optional | senkrechter Fortschrittsbalken |
| Steckdose mit Energiezähler | optional | echte Stromkosten; sonst Schätzung |
| KI-Integration mit **AI Task** (z. B. OpenAI, Google, Anthropic) | optional | Fotoerkennung Typenschild |
| [Part-DB](https://github.com/Part-DB/Part-DB-server) mit API-Token (Rechte zum Bearbeiten) | optional | Teilelager; URL in *Einstellungen*, Token als Text in `/config/.secrets/partdb` |
| Slicer: OrcaSlicer / PrusaSlicer / SuperSlicer | empfohlen | Material/Farbe werden aus dem G-Code gelesen |

## Installation

1. **Packages aktivieren** (falls noch nicht geschehen) – in `configuration.yaml`:
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
2. **Dateien kopieren** (z. B. mit dem *File editor* oder *Samba*):
   - `packages/3d_print_manager.yaml` → `/config/packages/3d_print_manager.yaml`
   - `www/print_manager/pm-foto-upload-card.js` → `/config/www/print_manager/pm-foto-upload-card.js`
3. **Druckeranbindung anpassen:** In `3d_print_manager.yaml`, Abschnitt **1. DRUCKERANBINDUNG**, das Präfix `sovol_sv08` durch das Präfix deiner Moonraker-Entitäten ersetzen (z. B. `sensor.mein_drucker_progress` → `mein_drucker`). Optional: Energiezähler und Strompreis-Sensor eintragen.
4. **Home Assistant neu starten** (*Einstellungen → System → Neustart*).
5. **Karte registrieren:** *Einstellungen → Dashboards → ⋮ → Ressourcen → Ressource hinzufügen*
   URL `/local/print_manager/pm-foto-upload-card.js?v=0.1.1`, Typ *JavaScript-Modul*.
6. **Dashboard anlegen:** *Einstellungen → Dashboards → Dashboard hinzufügen → Neues Dashboard von Grund auf* → öffnen → ✏️ → ⋮ → *Raw-Konfigurationseditor* → Inhalt von `dashboards/3d_print_manager.yaml` einfügen → Speichern. Die beiden Kamera-Entitäten anpassen oder Karten löschen.
7. **Einstellungen eintragen** (Reiter *Einstellungen* im Dashboard):
   - Moonraker-URL, z. B. `http://192.168.1.50:7125`
   - Spoolman-API, z. B. `http://192.168.1.60:7912/api/v1` (Spoolman) bzw. `http://192.168.1.60:8083/spoolman/api/v1` (FilaMan)
   - Lagerorte (wie das Feld „Location“ in Spoolman/FilaMan, Komma-getrennt), z. B. `Regal,Keller`
   - Plätze am Drucker, z. B. `AMS-1,AMS-2,Halter:2` (`:2` = Platz für 2 Spulen)
   - Bevorzugte Händler (Komma-getrennt), Lagerort für Wareneingang, KI-Entität (z. B. `ai_task.openai_ai_task`)
   - Meldung bei Druckende: `notify`-Entitäten der Handys mit Companion-App (z. B. `notify.pixel_10_pro_xl`; Antippen der Meldung öffnet das Dashboard) und der Alexa-Durchsagen (z. B. `notify.echo_wohnzimmer_sprechen`, benötigt die Alexa-Integration; „…_sprechen“ liest den Text direkt vor, „…_durchsagen“ braucht freigeschaltete Durchsagen in der Alexa-App und blieb im Test stumm), Zeitfenster für Durchsagen (Standard 8–22 Uhr)
   - Sätze im Reiter *Aufträge* (Maschine, Lohn, Konstruktion, Aufschlag, Ausschuss-Puffer, Marktplatz-Gebühr, Mindestbestand)
8. Der **Verbindungstest** im Reiter *Einstellungen* zeigt nach spätestens 5 Minuten, ob alles erreichbar ist.

> 📷 **Fotoerkennung:** Fotos landen in *Medien → Mein Medium → filament_fotos*. Hochladen dürfen in Home Assistant nur **Administratoren**.

## Update

1. Neue `3d_print_manager.yaml` übernehmen – **deinen Abschnitt 1 (Druckeranbindung) vorher sichern** und wieder einsetzen.
2. Neue `pm-foto-upload-card.js` kopieren und in der Ressource die Versionsnummer (`?v=…`) erhöhen.
3. Dashboard-YAML bei Bedarf neu einfügen (eigene Anpassungen vorher sichern).
4. Neustart. Einstellungen, Zähler, Aufträge (`/config/print_manager/`) bleiben erhalten.
Siehe [CHANGELOG.md](CHANGELOG.md).

### Update per Knopf (ab 0.1.2-beta)

Im Reiter *Einstellungen* lädt der Knopf **„Paket von GitHub aktualisieren“** die aktuelle `3d_print_manager.yaml` aus diesem Repository, prüft die Konfiguration und lädt sie neu. Ist die Prüfung nicht bestanden, wird die vorherige Datei automatisch wiederhergestellt. Die letzten drei Versionen bleiben neben der Datei als `3d_print_manager.yaml.old1` bis `.old3` erhalten. Die Kachel *Paketversion* und der Verbindungstest zeigen, ob auf GitHub eine neuere Version liegt.

> ⚠️ Der Knopf **ersetzt die ganze Paketdatei**. Hast du in Abschnitt 1 (Druckeranbindung) das Präfix deines Druckers angepasst, trägst du es danach wieder ein (oder nimmst die Sicherung `.old1` als Vorlage). Änderungen an den Sensoren mit `command_line` oder `rest` wirken erst nach einem Neustart. GitHub liefert neue Dateien bis zu 5 Minuten verzögert aus. Das Dashboard und die Karten-JS werden nicht automatisch aktualisiert.

## Dateien & Daten

| Pfad | Inhalt |
|---|---|
| `/config/packages/3d_print_manager.yaml` | gesamte Logik (Sensoren, Helfer, Skripte, Automationen) |
| `/config/www/print_manager/` | Upload-Karte, Vorschaubilder (`thumbs/`) |
| `/config/print_manager/auftraege.json` | gespeicherte Aufträge |
| `/config/print_manager/kalkulation.json` | Zwischenstand für Kalkulation/Lager (wird neu erzeugt) |
| `/config/print_manager/lager_buchungen.json` | Protokoll aller Teilelager-Buchungen inkl. Verkäufe und Erlöse |
| `/config/www/system/pm_lager.py` | Teilelager (Part-DB), wird beim Update mitgeladen |
| `/media/filament_fotos/` | hochgeladene Typenschild-Fotos |

Alle Entitäten beginnen mit `pm_` (*print manager*).

## Bekannte Einschränkungen (Beta)

- Nur **Moonraker** (Klipper). OctoPrint/Marlin folgt.
- Farbprüfung nur, wenn im Slicer eine Filamentfarbe gesetzt ist (OrcaSlicer-Standard-Türkis `#26A69A` wird ignoriert).
- Material wird aus dem **Filamentprofil-Namen** des Slicers gelesen (z. B. „SUNLU PLA+ 2.0 @System“ → `PLA+ 2.0`). Die Schreibweise in Spoolman sollte dazu passen (`PLA+`, `PLAplus`, `PLA plus` gelten als gleich).
- Große Attribute der Sensoren `pm_druckwarteschlange` / `pm_kalkulationsdaten` können eine Recorder-Warnung (> 16 KB) auslösen – unkritisch. Optional in `recorder: exclude:` aufnehmen.
- Ein Drucker pro Installation.

## Mitmachen

Fehler, Ideen und Testergebnisse mit anderen Druckern gern als [Issue](../../issues) oder Pull Request.

## Lizenz

[GPL-3.0](LICENSE) – Änderungen und Weitergaben müssen ebenfalls unter GPL-3.0 stehen.
