# Renpho für Home Assistant

Eine HACS-kompatible Custom Integration für Renpho-Waagen. Sie meldet sich mit
dem Renpho-Health-Konto an, lädt Waagenmessungen aus der inoffiziellen
Renpho-Cloud-API und legt Sensoren für das Konto sowie vorhandene Familienprofile
an. Beim ersten Abruf importiert sie die verfügbare Messhistorie in Home
Assistant Recorder, damit sie auch in einem nativen Statistik-Graphen erscheint.

> **Wichtig:** Die API ist inoffiziell und kann sich ohne Vorwarnung ändern.
> Renpho erlaubt nur eine aktive Sitzung pro Konto. Jede Anmeldung dieser
> Integration – auch nach einem Home-Assistant-Neustart oder bei erneuter
> Authentifizierung – kann deshalb die Renpho-App auf dem Telefon abmelden; eine
> erneute Anmeldung in der App kann umgekehrt die Home-Assistant-Sitzung beenden.
> Ein separates Renpho-Konto, das in der Renpho-App als Freund Zugriff auf das
> Waagenkonto erhalten hat, kann diese Sitzungskollision vermeiden, wird von
> dieser Integration aber nicht direkt unterstützt.

## Installation

### HACS

1. In HACS **Integrationen** öffnen und über das Menü **Benutzerdefinierte
   Repositories** wählen.
2. `https://github.com/Flowingblood/ha-renpho` als Repository-Typ
   **Integration** hinzufügen.
3. **Renpho** installieren und Home Assistant neu starten.

Das ist eine Installation als benutzerdefiniertes HACS-Repository; die
Integration ist nicht Teil des HACS-Standardkatalogs.

### Manuell

Den Ordner `custom_components/renpho` in das Verzeichnis
`<config>/custom_components/renpho` kopieren und Home Assistant neu starten.

## Konto einrichten

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen** öffnen.
2. **Renpho** auswählen und E-Mail-Adresse sowie Renpho-Passwort eingeben.
3. Die Waage muss in der Renpho-Health-App eingerichtet sein. Ein
   „Mit Google/Apple anmelden“-Konto ohne eigenes Renpho-Passwort kann sich
   möglicherweise nicht an der inoffiziellen API anmelden.

Die Zugangsdaten werden von Home Assistant in der Config-Entry-Konfiguration
gespeichert. Schütze dein Home-Assistant-Konfigurationsverzeichnis und dessen
Backups. Zugangsdaten, Sitzungstoken und Messwerte werden von dieser Integration
nicht in GitHub-Dateien geschrieben oder protokolliert.

Die API-Clientbibliothek deaktiviert automatisches erneutes Anmelden absichtlich:
bei abgelaufener oder ersetzter Sitzung fordert Home Assistant eine erneute
Authentifizierung an, statt wiederholt und unerwartet die Renpho-App abzumelden.

## Sensoren und historische Daten

Pro Renpho-Profil werden Sensoren angelegt, sofern die Messwerte von der API
geliefert werden: Gewicht, BMI, Körperfett, Körperwasser, Muskelmasse, Knochenmasse,
Grundumsatz, viszerales Fett, Körperalter, Protein, subkutanes Fett, fettfreie
Masse, fettfreie Körpermasse und Herzfrequenz. Nicht vorhandene Werte bleiben
unverfügbar; es werden keine zusätzlichen medizinischen Werte abgeleitet.

Die Integration prüft die Cloud standardmäßig stündlich auf geänderte
Messungszähler und lädt die Historie nur neu, wenn Messwerte hinzugekommen sind.
Beim ersten Abruf lädt sie die von der API bereitgestellten Waagenmessungen für
das Hauptkonto und die gefundenen Familienprofile. Die historischen Werte werden
als stündliche Mittelwerte in Home Assistant Recorder importiert; mehrere
Messungen innerhalb einer Stunde werden zusammengefasst. Dadurch kann der
Statistik-Graph auch Messungen vor der Installation zeigen. Das erste Laden kann
bei umfangreicher Kontohistorie mehrere API-Aufrufe benötigen. Recorder muss
aktiviert sein.

## Dashboard-Graph

Jeder Sensor zeigt in seinem Zustand das Attribut `statistics_id`. Kopiere dort
die ID des gewünschten Profils und Messwerts in eine native
**Statistik-Graph**-Karte. Beispiel für Gewicht:

```yaml
type: statistics-graph
title: Renpho – Gewicht
chart_type: line
period: month
days_to_show: 365
stat_types:
  - mean
entities:
  - renpho:1234567890123456789_weight
```

Ersetze die Beispiel-ID durch die `statistics_id` des Gewichtssensors. Für
Körperfett oder andere Messwerte eine eigene Karte mit deren jeweiliger ID
anlegen, damit Einheiten und Skalen getrennt bleiben. Sensorzustände und
Recorder-Historie sind zusätzlich wie gewohnt in Home Assistant verfügbar.

## API und Datenschutz

- Verwendet wird `renpho-api` 0.5.1, ein Open-Source-Python-Client unter MIT-Lizenz,
  der die Renpho-Health-Cloud-API anspricht. Die Bibliothek führt die Anmeldung,
  Verschlüsselung, Profilauflösung und das Auslesen der Messhistorie aus.
- Der Client sendet derzeit `areaCode: US`; die API-Referenzen bestätigen keine
  alternativen Regionswerte. Konten aus anderen App-Regionen sind deshalb nicht
  verifiziert und können die Anmeldung ablehnen.
- Die Anmeldung erfolgt über HTTPS an `cloud.renpho.com`. Das API-Protokoll
  verwendet zusätzlich AES-verschlüsselte Nutzdaten; das ist keine unabhängige
  Sicherheitsgrenze.
- Dieses Projekt ist unabhängig von Renpho. Änderungen oder Sperren der
  inoffiziellen API können die Integration jederzeit beeinträchtigen.

API-Quellen und Referenzen:

- [`renpho-api` README und API-Nutzung](https://github.com/danvaneijck/renpho-api)
- [Dokumentierte Renpho-Cloud-Endpunkte und bekannte Einschränkungen](https://github.com/danvaneijck/renpho-api/blob/main/docs/endpoints.md)
- [Renpho-API-Client-Metadaten und deklarierte MIT-Lizenz](https://github.com/danvaneijck/renpho-api/blob/main/pyproject.toml)
- [Vorangegangene Reverse-Engineering-Referenz](https://github.com/forkerer/RenphoGarminSync-CLI)

Es wurden keine echten Renpho-Zugangsdaten verwendet. Die API-Verbindung und
Profilantworten konnten daher nicht mit einem realen Konto verifiziert werden;
die Tests verwenden ausschließlich Mocks und synthetische Messwerte.

## Entwicklung und Tests

```bash
python -m pip install -r requirements_test.txt
python -m pytest
```

## Lizenz

Dieses Repository ist unter MIT lizenziert. Siehe [`LICENSE`](LICENSE).
