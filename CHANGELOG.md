# Changelog

Alle wichtigen Änderungen an diesem Projekt. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionen nach [Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

### Neu
- **Dashboard für externe Person:** Neue Datei `dashboards/3d_print_manager_extern.yaml` mit den Reitern K2 Pro, Drucker (laufender Druck, Warteschlange, letzte Drucke), Aufträge (geplante Aufträge, Bestellliste) und Kalkulation. Die Reiter K2 Pro, Drucker und Aufträge sind nur Ansicht. Die Kalkulation ist eine eigene, von der eigenen Kalkulation getrennte Fassung mit eigenen Eingabefeldern und Sätzen (neue Helfer `input_number.pm_ex_*`, `input_text.pm_ex_kunde`/`pm_ex_bezeichnung`, `input_boolean.pm_ex_intern`, `input_select.pm_ex_vertrieb`), Ergebnis wie im Haupt-Dashboard, ohne Spoolman/G-Code-Anbindung und ohne Speichern von Aufträgen. Die Sätze des Haupt-Benutzers stehen zum Vergleich daneben. Für einen Nicht-Admin-Benutzer gedacht; Home Assistant sperrt andere Dashboards dadurch nicht.
- **K2 Pro: Kamera als Standbild** (alle 10 s) statt Live-Stream, weil der Tunnel für den Stream zu wenig Bandbreite hat.
- **K2 Pro: Licht-Knopf** neben der Live-Kamera. Einzige Steuerung im sonst nur lesenden Reiter, damit die Kamera im Dunkeln ein Bild zeigt.
- **Ansicht „K2 Pro“ (nur lesend):** Neuer Reiter für einen zweiten Drucker über die Creality-WebSocket-Integration (Beispiel: Sebastians K2 Pro über einen Tunnel). Zeigt Status, Datei, Fortschritt, Lauf- und Restzeit, Layer, Material, Düse/Bett/Kammer, Druckvorschau, Live-Kamera und die CFS-Slots. Steht der Tunnel nicht, erscheint stattdessen der Hinweis „Tunnel aus“. Keine Steuerknöpfe. Präfix und Tunnel-Sensor sind im Dashboard als ANPASSEN markiert.
- **Auftrag als Bild/PDF:** Neuer Knopf *Bild/PDF* bei den geplanten Aufträgen. Er erzeugt für den ausgewählten Auftrag die Kalkulationstabelle (Kostenart, Grundlage, Betrag, Anteil, Preis) als PNG und PDF unter *Medien › My media › print_manager › auftraege*, zum Herunterladen, Drucken oder Versenden. Neues Skript `www/system/pm_auftrag_bild.py` (Pillow), Skript `script.pm_auftrag_bild`. Neue Aufträge speichern dafür ihre Grundlagen (€/kg, Stundensätze, Rüst-/Nacharbeitszeit) mit.
- **Teilelager für gedruckte Teile (Part-DB, optional):** Neuer Reiter *Teilelager*. Fertige Teile werden automatisch in Part-DB eingebucht, getrennt nach *Verkaufslager* (Kunden-/Marktplatz-Aufträge, mit kalkuliertem Verkaufspreis) und *Selbstkostenlager* (interne Aufträge und Drucke ohne Auftrag, mit Selbstkosten). Fehldrucke werden nicht gebucht, ein nachträglich als Fehldruck markierter Druck wird zurückgebucht. Knöpfe „Verkauft“ (mit tatsächlichem Erlös, Gewinn wird protokolliert) und „In Verkauf umbuchen“. Neues Skript `www/system/pm_lager.py`, Protokoll in `/config/print_manager/lager_buchungen.json`.
- **Aufträge zählen fertige Drucke:** Ein OK-Druck mit der G-Code-Datei eines geplanten Auftrags wird dort gezählt („2/3 gedruckt“). Nach dem letzten Druck wird der Auftrag automatisch erledigt. Die Lagerprüfung rechnet nur noch die offenen Drucke als Filamentbedarf.
- Neue Helfer: `input_text.pm_partdb_url`, `pm_lager_kunde`, `pm_lager_undo`, `input_number.pm_lager_menge`, `pm_lager_erloes`, `pm_lager_vk`, `input_select.pm_lager_teil`; neuer Sensor `sensor.pm_druckteile_lager`; Skripte `pm_lager_aktion`, `pm_lager_verkauft`, `pm_lager_umbuchen`.

### Geändert
- **Geplante Aufträge zeigen die G-Code-Datei:** Unter der Material-/Stückzahl-Zeile steht klein der Dateiname, aus dem der Auftrag kalkuliert wurde (nur wenn eine Datei gewählt war; steht der Dateiname schon im Titel, entfällt die Zeile).
- **Update per Knopf:** Das Neuladen nach dem Update läuft jetzt im eigenen Skript `pm_neu_laden`. Vorher konnte das Update-Skript hängen bleiben, wenn es sich selbst geändert hatte (danach „Aktion script.pm_aktualisieren nicht gefunden“ bis zum Neustart). Neue `command_line`-Sensoren werden jetzt ebenfalls direkt geladen.
- „Erledigt“ bei einem Auftrag bucht die Teile ins Teilelager (ohne Part-DB-URL wie bisher nur Status setzen).
- Update per Knopf holt neue Hilfsskripte jetzt im selben Lauf (zweiter Abruf nach dem Neuladen).

### Behoben
- **Teilelager nach HA-Neustart „aus“:** Der Lagersensor lief beim Start, bevor die Part-DB-Adresse geladen war, und zeigte bis zu 15 Minuten „aus“. Neue Automation `pm_lager_nach_start` liest das Lager 20 Sekunden nach dem Start und nach jeder Änderung der Part-DB-Adresse neu.
- **Neuer Druck ohne Bild und nicht in der Kalkulation:** Warteschlange und G-Code-Liste wurden nur alle 5 Minuten abgerufen. Ein frisch hochgeladener und gleich gestarteter Druck fehlte deshalb bis zu 5 Minuten lang (kein Vorschaubild, nicht im G-Code-Dropdown). Neue Automation `pm_warteschlange_sofort` aktualisiert beides beim Druckstart und beim Dateiwechsel sofort.

### Neu
- **Teile je Druck:** Neues Feld `input_number.pm_kalk_teile_pro_druck` für mehrere gleiche Teile auf einer Druckplatte. Gewicht und Druckzeit gelten weiter für den ganzen Druck. Die Kalkulation zeigt Stückzahl, Selbstkosten und Preis je Stück. Gespeicherte Aufträge enthalten `teile_pro_druck`, `stueck_gesamt`, `kosten.selbstkosten_stueck` und `kosten.preis_stueck`.

### Neu
- **Kalkulation erweitert:** Neue Felder „Stützen & Brim je Druck“ (zählt zum Material und zur Lagerprüfung), „Verpackung & Versand“ und „Vertriebsweg“ (Direktverkauf oder Marktplatz).
- **Ausschuss-Puffer:** Neuer Satz in Prozent auf die Druckkosten (Material, Strom, Maschine). Standard 0 % = wie bisher.
- **Marktplatz-Gebühr:** Neuer Satz (Startwert 14 %). Bei Vertriebsweg „Marktplatz“ wird der Preis so berechnet, dass nach Abzug der Gebühr der Netto-Erlös bleibt.
- **Kennzahlen im Ergebnis:** Druckkosten gesamt, je Gramm und je Druckstunde.
- Gespeicherte Aufträge enthalten zusätzlich `ausschuss`, `verpackung`, `gebuehr`, `stuetzen_g_gesamt` und `vertrieb`. Ältere Aufträge werden weiter korrekt angezeigt.

### Dashboard
- Reiter *Aufträge*: Feld „Stützen & Brim“, neuer Block „Verkauf“, neue Sätze „Ausschuss-Puffer“ und „Marktplatz-Gebühr“, neue Ergebnis-Karte. Dashboard-Datei neu einfügen oder die drei Karten von Hand übernehmen.

## [0.1.5-beta] – 2026-11-23

### Neu
- **Versionsanzeige beim Update:** Neuer Sensor „PM Paket Version“ (`sensor.pm_paket_version`). Die Infokarte in den Einstellungen zeigt jetzt die installierte Version und, falls vorhanden, die neue Version auf GitHub.

## [0.1.4-beta] – 2026-11-22

### Geändert
- **Update-Knopf lädt jetzt auch die Skripte:** Neben dem Paket holt er `www/system/pm_einbuchen.py` und `www/system/pm_ofd.py` von GitHub und legt sie in `/config/www/system/` ab (Sicherung der alten Skriptversion als `.old1`). Wer von 0.1.2 oder älter kommt, muss die beiden Dateien **einmalig von Hand** nach `/config/www/system/` kopieren und danach erst den Knopf benutzen.

### Behoben
- **Wareneingang bei neuen Sorten:** FilaMan 1.4.2 antwortet beim Anlegen einer Sorte mit einem Farbcode im Spoolman-Format mit HTTP 500. Die Sorte wird jetzt ohne Farbcode angelegt und der Farbcode danach gesetzt. Außerdem zeigt die Fehlermeldung beim Einbuchen jetzt die Antwort von FilaMan und die gesendeten Daten.

## [0.1.3-beta] – 2026-11-22

### Geändert
- **Wareneingang an das Schema der Open Filament Database angepasst:** Im Feld „Material“ steht jetzt die **Sorte** (z. B. PLA+ 2.0). In FilaMan/Spoolman wird das Material als **Klasse** (PLA, PETG, …) und der Name als **Sorte + Farbe** angelegt. Deutsche Farbnamen (weiß, grau, …) werden zu den englischen der Open Filament Database.
- **Einbuchen und Vorschläge als Skripte:** Der Code für „Spule einbuchen“ und die OFD-Vorschläge steht nicht mehr im Paket, sondern in `www/system/pm_einbuchen.py` und `www/system/pm_ofd.py`. **Beide Dateien müssen nach `/config/www/system/` kopiert werden**, sonst funktionieren Wareneingang und Vorschläge nicht.
- **Listen für Sorten:** Die Auswahl zeigt „Sorte 25 · Sunlu PLA+ White (PLA)“ statt „#25 …“, damit die Sortennummer nicht mit der Spulennummer verwechselt wird.
- Modus **FilaManDB** (Test): Fehlt eine Sorte, erklärt die Meldung, wie sie in FilaMan angelegt wird.

## [0.1.2-beta] – 2026-11-01

### Hinzugefügt
- **Spulenwarnung:** Meldung auf Handy und per Alexa (im Zeitfenster), wenn die aktive Spule unter 10 % und unter 5 % fällt sowie bei „Spule leer“ (unter 15 g). Die Meldung nennt die Spulennummer und schlägt bis zu drei **identische** Spulen aus dem Lager mit Nummer vor (gleicher Hersteller, gleiches Material, gleiche Farbe; mind. 30 % Rest, einstellbar; die mit dem geringsten Rest zuerst). Alle Schwellen sind in den Einstellungen änderbar.
- **Wechselkarte** oben im Reiter Drucker: aktive Spule mit Nummer, Platz und Rest, Bedarf des laufenden und des nächsten Drucks, passende Ersatzspulen mit Nummer (identische mit ⭐), Ampelfarben grün/gelb/rot.
- **Wechsel-Standby:** Feld `pm_wechsel_bereit_id` für die bereitgelegte Spule. Sie wird in der Wechselkarte und in den Meldungen genannt, gegen die aktive Spule auf Identität geprüft (`sensor.pm_bereitgelegte_spule_prufung`) und nach dem Tausch automatisch gelöscht.
- **Runout-Meldung:** Geht der Filamentsensor mitten im Druck auf „aus“ (Spule leer), kommt eine Meldung auf Handy und Alexa; die Wechselkarte wird rot.
- **Gesamtschätzung** beim Start des laufenden Drucks (Filament in m und g, geschätzte Kosten, Druckzeit, Schichten, Temperaturen) aus den Slicer-Metadaten.
- **Update-Knopf** (`script.pm_aktualisieren`) in den Einstellungen: lädt die Paketdatei von GitHub, prüft die Konfiguration, lädt neu und nimmt bei Fehlern automatisch zurück. Die letzten drei Versionen bleiben als `.old1` bis `.old3` erhalten. Der Sensor `sensor.pm_paket_update` zeigt an, ob eine neuere Version vorliegt (Kachel und Zeile im Verbindungstest).
- **Wareneingang:** Vorschläge aus der Open Filament Database (openfilamentdatabase.org, MIT-Lizenz) per EAN oder Hersteller + Material + Farbe/Farbcode. Das Material (PLA, PETG, …) muss immer übereinstimmen. Übernommen wird erst nach deiner Auswahl; die Daten werden einmalig geladen und wöchentlich erneuert.
- **Lichtsteuerung 3D-Druck:** schaltet das Licht (frei wählbarer Schalter) zur eingestellten Uhrzeit aus, sofort bei laufendem Druck, sonst nach einer einstellbaren Nachlaufzeit. Taster „Licht an“ im Reiter Drucker.
- **Nachtplanung** im Reiter Drucker: schlägt den längsten offenen Druck vor, der mit 15 min Reserve ins Nachtfenster passt und dessen Spule stimmt (ein Druck pro Nacht).

### Geändert
- Ist im Slicer keine Filamentfarbe gesetzt, nimmt die Planung die Farbe der laufenden Spule an. Vorschläge für den Spulenwechsel zeigen dann nur Spulen in gleicher Farbe.
- Reiter Wareneingang: am PC dreispaltig (Erfassen & Vorschläge | Sorte & Menge/Preis | Vorschau & Einbuchen), auf kleineren Bildschirmen zwei bzw. eine Spalte.
- Foto-Upload-Karte (v0.1.1-beta): Drückst du im Wareneingang „Neu“, verschwindet das angezeigte Typenschild-Foto und der Status wird zurückgesetzt.

### Behoben
- Spulenprüfung: Druckernamen im Slicer-Profil (z. B. „Generic Sovol SV08 PETG“) werden beim Material ignoriert. Vorher erschien bei laufendem Druck fälschlich „Spulenwechsel nötig – keine passende Spule“.
- Dashboard: Kachel „Letztes Foto erneut auswerten“ brauchte eine Entität; doppelte Felder in den Einstellungen entfernt.

## [0.1.1-beta] – 2026-10-31

### Hinzugefügt
- Mehrere Rollen pro Buchung können eigene Chargen haben: im Feld Charge durch Komma trennen, Rolle 1 bekommt die erste Charge usw. (eine einzelne Charge gilt für alle Rollen). Die Foto-Auswertung hängt bei Anzahl > 1 weitere Chargen automatisch an.
- Foto-Auswertung ergänzt statt zu überschreiben: Karton-Foto (SKU, Barcode, Packungsgröße) und Rollen-Foto (Charge, Farbe, Gewicht) lassen sich nacheinander auswerten; leere Erkennungswerte löschen vorhandene Felder nicht mehr.
- Foto-Auswertung: SKU wird als Hersteller-Bestellnr. übernommen, Charge nur bei eindeutiger Beschriftung (Lot/Batch/Charge), alphanumerischer Barcode (z. B. Sunlu X002…), Packungsgröße (3KG = 3×1 kg, 0.5KG*2 = 2×500 g).
- Wareneingang: Feld „Hersteller-Bestellnr.“ – wird beim Einbuchen in das FilaMan-Zusatzfeld `herstbestellnr` der Spule geschrieben (Zusatzfeld vom Typ Text muss für Spulen angelegt sein)
- Wareneingang: Auswahl „Neue Sorte anlegen über“ – „In HA anlegen (wie bisher)“ oder „FilaManDB in FilaMan (Test)“. Im Testmodus legt HA nichts an, sondern zeigt die Anleitung, die Sorte in FilaMan per „Load from FilaManDB“ anzulegen; danach findet erneutes Einbuchen sie.

### Behoben
- Foto-Auswertung: Fehler bei rein numerischem Barcode („int object is not subscriptable“); Material, Farbcode und Farbe werden nur noch übernommen, wenn sie auf dem Foto stehen (kein Raten mehr)
- Händlerliste im Wareneingang wird nach einem Neuladen der YAML-Helfer automatisch wieder gefüllt
- Dashboard: Markdown-Karten verloren Zeilenumbrüche (Lagerbestand: Typenliste in der Überschrift, zweiter Lagerort fehlte)
- Leere Textfelder (Kalkulation, Wareneingang) zeigten „unknown“ – werden jetzt beim Start geleert

### Neu
- Meldung bei Druckende (fertig/Fehler/abgebrochen) per Handy-Push und Alexa-Durchsage mit einstellbarem Zeitfenster; Antippen der Handy-Meldung öffnet das Dashboard (Companion-App)
- Wareneingang: bis zu 3 passende bekannte Sorten als Vorschlag (Übernahme erst nach Auswahl, Werte bleiben änderbar), Abweichungsanzeige zur bekannten Sorte
- Wareneingang: neue Sorte bzw. neuer Hersteller wird nur nach ausdrücklicher Bestätigung (Schalter) angelegt, sonst Rückfrage
- Wareneingang: Händler (an der Spule im Kommentar vermerkt), optionale Charge/Lot-Nr., Rollengewicht wird als Anfangsgewicht der Spule gespeichert
- Einstellung „Bevorzugte Händler“ (Standard Amazon, Polymaker, Sunlu): Auswahlliste im Wareneingang und Vorschlag in der Bestellliste
- Screenshots im README

## [0.1.0-beta] – 2026-10-31

Erste öffentliche Beta (getestet mit Sovol SV08, Klipper, Moonraker, FilaMan über die Spoolman-kompatible API, OrcaSlicer 2.4).

### Neu
- Package `3d_print_manager.yaml` mit Druckeranbindung an einer Stelle (Abschnitt 1) und Einstellungen im Dashboard
- Drucker: Fortschrittsbalken mit Endzeit, laufende Druckkosten (Filament/Strom), OK-/Fehldruck-Buchung mit Umbuchen
- Letzte 10 Drucke und Druckwarteschlange („Noch zu drucken“) mit Vorschaubildern
- Filamentprüfung je Datei: exaktes Material, Farbe (falls im Slicer gesetzt), Rollenwechsel im Druck nur gleicher Hersteller, Spulenvorschläge aus Plätzen und Lager
- G-Codes verwerfen/zurückholen (Ordner `verworfen` auf dem Drucker)
- Auftragskalkulation (Material, Strom, Maschine, Rüsten, Nacharbeit, Konstruktion, Aufschlag), geplante Aufträge, Bestellliste mit Mindestbestand und Lieferantenvorschlag
- Lernender Erfahrungswert „kWh pro Druckstunde“
- Wareneingang nach Spoolman: manuell, per Vorlage oder per Foto vom Typenschild (AI Task), Barcode-Wiedererkennung
- Upload-Karte `pm-foto-upload-card` (Drag & Drop / Kamera, automatische Auswertung)
- Lagerübersicht: Plätze am Drucker mit Überbelegungs-Warnung, Bestand je Lagerort
- Dashboard mit den Reitern Drucker, Aufträge, Wareneingang, Lager, Einstellungen (inkl. Verbindungstest)
