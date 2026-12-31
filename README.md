<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/franz/logo-dark.png">
    <img src="docs/assets/franz/logo.png" alt="Franz" width="440">
  </picture>
</p>

<p align="center">
  <b>Der Hörbuch-Player für Kinder.</b><br>
  Zwei Drehknöpfe, ein kleines Display und Franz, der mitfühlt.<br>
  Die Hörbücher kommen von deinem eigenen <a href="https://www.audiobookshelf.org">Audiobookshelf</a>-Server.
</p>

<p align="center">
  <a href="https://github.com/Mgns55/franz-hoerbuch/actions/workflows/ci.yml"><img src="https://github.com/Mgns55/franz-hoerbuch/actions/workflows/ci.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/Mgns55/franz-hoerbuch/releases"><img src="https://img.shields.io/github/v/release/Mgns55/franz-hoerbuch?label=Version&color=8b3fa8" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Lizenz-MIT-f7c928" alt="MIT-Lizenz"></a>
</p>

<p align="center"><a href="#english">English version below</a></p>

---

## Das ist Franz

<img src="docs/assets/franz/normal.png" alt="Franz schaut freundlich" width="110" align="right">

Franz ist ein kleiner Kasten mit zwei Drehknöpfen und einem Display. Kinder suchen sich damit selbst ein Hörbuch aus, drücken auf Start und hören zu. Es gibt keinen Touchscreen, kein Internet-Gestöber und keine Werbung. Franz merkt sich, wo man aufgehört hat. Die Eltern richten alles bequem am Handy ein.

Es gibt Franz in zwei Größen:

| | **Franz** | **Franz Pro** |
|---|---|---|
| Display | 2,08″-OLED (SH1122) | 3,12″-OLED (SSD1322) |
| Rechner | Raspberry Pi 3 A+ | Raspberry Pi 3 A+ auf PiSugar 3 Plus (Akku) |
| Gehäuse | [Rückteil für den Pi 3 A+](hardware/case/pi3a/) | [Variante „Radio“](hardware/case/pro/) mit eigener Lautsprecherkammer |

Auf dem Display zeigt Franz Cover, Titel und große Symbole statt langer Wörter. Die Schrift ist Andika, eine Schrift für Leseanfänger. Wer noch gar nicht lesen kann, schaltet die Sprachnavigation ein: Dann liest Franz die Menüs vor.

<p align="center"><img src="docs/assets/franz/display.png" alt="Bildschirme von Franz: Startbild, Bibliothek mit Cover, A–Z-Leiste, Wiedergabe, „Hörst du noch?“, Nacht-Timer, Profilwahl und Ruhebild" width="760"></p>

## Franz hat Gefühle

Franz zeigt, wie es ihm gerade geht. Er wartet, wenn ein Buch lädt, freut sich über eine neue WLAN-Verbindung, schaut verwirrt, wenn keine Bücher da sind, und schläft im Ruhebild. Dieselben Gesichter tauchen auch in der Web-App auf.

<table align="center">
  <tr>
    <td align="center"><img src="docs/assets/franz/normal.png" width="92" alt=""><br><sub>Normal</sub></td>
    <td align="center"><img src="docs/assets/franz/play.png" width="92" alt=""><br><sub>Spielt</sub></td>
    <td align="center"><img src="docs/assets/franz/sleep.png" width="92" alt=""><br><sub>Schläft</sub></td>
    <td align="center"><img src="docs/assets/franz/listen.png" width="92" alt=""><br><sub>Hört zu</sub></td>
    <td align="center"><img src="docs/assets/franz/wait.png" width="92" alt=""><br><sub>Moment …</sub></td>
    <td align="center"><img src="docs/assets/franz/ask.png" width="92" alt=""><br><sub>Fragt</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/assets/franz/excited.png" width="92" alt=""><br><sub>Begeistert</sub></td>
    <td align="center"><img src="docs/assets/franz/sad.png" width="92" alt=""><br><sub>Traurig</sub></td>
    <td align="center"><img src="docs/assets/franz/confused.png" width="92" alt=""><br><sub>Verwirrt</sub></td>
    <td align="center"><img src="docs/assets/franz/surprised.png" width="92" alt=""><br><sub>Überrascht</sub></td>
    <td align="center"><img src="docs/assets/franz/angry.png" width="92" alt=""><br><sub>Ärgerlich</sub></td>
    <td align="center"><img src="docs/assets/franz/thinking.png" width="92" alt=""><br><sub>Nachdenklich</sub></td>
  </tr>
</table>

Wer einen Knopf sehr lange gedrückt hält, erlebt Franz übrigens von einer ganz anderen Seite. Mehr wird nicht verraten.

## Installation

<img src="docs/assets/franz/wait.png" alt="Franz wartet geduldig" width="110" align="right">

1. **Raspberry Pi OS Lite** mit dem Raspberry Pi Imager auf die microSD-Karte schreiben. Dabei SSH einschalten, den Hostnamen `franz` (oder `franzpro`) und den Benutzernamen `chapter` wählen. Der Benutzername ist ein technischer Name aus der Zeit vor Franz, die Dienste erwarten ihn genau so.
2. Per SSH verbinden: `ssh chapter@franz.local`
3. Installieren und neu starten:

```bash
curl -fsSL https://raw.githubusercontent.com/Mgns55/franz-hoerbuch/v0.9.4/scripts/install-raspberry-pi.sh | bash
sudo reboot
```

Das Installationsskript richtet alles ein: Systempakete, SPI und Display, den Verstärker MAX98357A, Bluetooth-Audio, die Web-App auf Port 80 und das Einrichtungs-WLAN. Spätere Updates installierst du bequem in der Web-App unter *System*.

Verkabelung, Netzteil und Fehlersuche stehen ausführlich (auf Englisch) in der [Bau- und Installationsanleitung](docs/raspberry-pi-zero-2w-install.md). Einkaufsliste: [docs/hardware-links.md](docs/hardware-links.md). Gehäuse zum Drucken: [hardware/case](hardware/case).

## Erste Einrichtung

<img src="docs/assets/franz/ask.png" alt="Franz fragt nach" width="110" align="right">

Beim ersten Start kennt Franz dein WLAN noch nicht. Dann öffnet er ein eigenes, offenes WLAN:

```text
Netzwerk:  Chapter-Setup
Passwort:  keins
Adresse:   http://10.42.0.1
```

Verbinde dein Handy mit diesem Netzwerk und öffne die Adresse. Dort gibst du dein WLAN und danach die Anmeldung für Audiobookshelf ein. Lege für Franz am besten einen eigenen Audiobookshelf-Benutzer an, der nur die Kinderbibliothek sehen darf.

Danach findest du Franz im Heimnetz unter `http://franz.local` (bzw. `http://franzpro.local`).

Zum Ausdrucken gibt es eine [Schnellstart-Karte](docs/first-boot-quick-start.pdf) ([als Bild](docs/first-boot-quick-start.jpg)) und eine [Kurzanleitung](docs/first-boot-one-sheet.md).

## Bedienung

<img src="docs/assets/franz/play.png" alt="Franz spielt ein Hörbuch" width="110" align="right">

**Menü-Knopf (links)**

- Drehen: durch die Bücher und Menüs blättern. Beim schnellen Drehen erscheint eine A–Z-Leiste, an der man sieht, wo man gerade ist.
- Drücken: auswählen, abspielen, pausieren.
- 3 Sekunden halten: Schnellmenü mit Profil („Wer hört?“) und Kopfhörer/Lautsprecher. Bei eingeschaltetem Bluetooth öffnet sich das Bluetooth-Menü.

**Lautstärke-Knopf (rechts)**

- Drehen: lauter und leiser, als Treppe auf dem Display.
- Drücken: stumm und wieder laut.
- 10 Sekunden halten: Franz zeigt seine Adresse im Heimnetz.

Beim Abspielen gibt es unten fünf Symbole: ⌂ zurück zur Bibliothek, ⏮ ⏭ Kapitel zurück und vor (mit Nachfrage), ⏯ Pause und ☾ für den Nacht-Timer.

## Für die Nacht

<img src="docs/assets/franz/sleep.png" alt="Franz schläft" width="110" align="right">

- **Nacht-Timer** direkt am Gerät: 15 Minuten, 30 Minuten oder bis zum Kapitelende. Die Restzeit steht auf dem Knopf.
- **„Hörst du noch?“**: Nach einer einstellbaren Zeit fragt Franz auf dem Display nach. Antwortet niemand, macht er Pause.
- **Ruhebild**: Nach ein paar Minuten ohne Bedienung zeigt Franz eine Uhr, seinen Namen oder die Bücher, mit einstellbarer Helligkeit.
- **Höchstlautstärke für Kopfhörer**, damit die Ohren geschont werden.

## Die Web-App

<img src="docs/assets/franz/excited.png" alt="Franz ist begeistert" width="110" align="right">

Die Eltern steuern Franz über eine Web-App im Heimnetz. Sie lässt sich auf dem iPhone über *Teilen → Zum Home-Bildschirm* (Android: *Zum Startbildschirm hinzufügen*) wie eine echte App installieren, mit Franz als Icon und Startbildschirm.

<p align="center"><img src="docs/assets/franz/web-app.png" alt="Web-App: Jetzt, Hörzeit und Einstellungen" width="760"></p>

- **Jetzt**: das laufende Hörbuch mit Cover, Kapitel, Fortschritt, ±30 Sekunden, Lautstärke, Nacht-Timer, Ausgabe und Profil. Läuft nichts, zeigt Franz eine kleine Animation.
- **Hörzeit**: wie lange heute und in den letzten 7 Tagen gehört wurde, die meistgehörten Bücher und wie viel nach 20 Uhr.
- **Optionen**: Tempo, Sortierung, Serien zusammenfassen, fertige Bücher ausblenden, Helligkeit, Ruhebild, Klickgeräusch, Sprachnavigation, Podcasts und die Sprache.
- **Verbindung**: WLAN, Audiobookshelf-Profile, Home Assistant, Bluetooth.
- **System**: Updates, Offline-Speicher, Neustart, Hardware.

Hell oder dunkel folgt dem Handy. Alle Einstellungen speichern sofort.

## Was Franz sonst noch kann

<img src="docs/assets/franz/listen.png" alt="Franz hört aufmerksam zu" width="110" align="right">

- **Serien** erscheinen als ein Eintrag. Erst nach der Auswahl kommen die Folgen, in der richtigen Reihenfolge.
- **Offline**: Gehörte Bücher liegen danach auf der SD-Karte, starten sofort und laufen auch ohne WLAN.
- **Profile**: ein Audiobookshelf-Benutzer pro Kind, jedes mit eigenem Hörstand. Gewechselt wird am Gerät über das Schnellmenü.
- **Podcasts** von Apple Podcasts oder per RSS, jeweils mit der neuesten Folge.
- **Akku** (PiSugar 3 / 3 Plus, wird automatisch erkannt): Franz warnt bei 15 % und fährt bei 5 % sauber herunter.
- **Kopfhörer** an der Klinke des Pi, umschaltbar am Gerät, in der Web-App oder über Home Assistant.
- **Kein Knacken**: Der Verstärker schaltet sich im Leerlauf ab, wenn sein SD-Pin an GPIO 17 hängt.
- **Bluetooth-Lautsprecher** lassen sich am Gerät koppeln, Bluetooth ist abschaltbar.
- **Deutsch oder Englisch**: In den Optionen unter „Sprache · Language“. Die Wahl gilt sofort für Display, Sprachnavigation, Web-App und Home Assistant.

## Music Assistant

Franz kann nebenbei ein Lautsprecher für Music Assistant sein. Im Leerlauf kostet das fast nichts: Es läuft nur das kleine Programm `squeezelite` (rund 30 MB Speicher).

1. In Music Assistant unter *Einstellungen → Anbieter* den Player-Anbieter **Squeezelite** hinzufügen.
2. In der Web-App von Franz unter *Verbindung → Musik* den Schalter **Lautsprecher für Music Assistant** einschalten.

Kurz darauf erscheint Franz dort als Player. Es ist immer nur eines zu hören: Wer zuletzt startet, gewinnt. Nach einer kurzen Durchsage läuft das Hörbuch von selbst weiter. Während Musik läuft, regelt der rechte Knopf ihre Lautstärke, ein Druck auf den linken pausiert, Drehen führt zurück zu den Büchern.

Findet Franz den Server nicht: Beide müssen im selben Netz sein, Music Assistant braucht im Docker-Container das Host-Netzwerk, und die Ports 3483 und 9000 dürfen dort nicht belegt sein (Port 9000 lässt sich beim Anbieter Squeezelite ändern, Franz merkt das selbst).

## Home Assistant

<img src="docs/assets/franz/thinking.png" alt="Franz denkt nach" width="110" align="right">

Unter *Verbindung → Smart Home* trägst du deinen MQTT-Broker ein. Franz erscheint dann von selbst in Home Assistant, mit Status, Titel, Autor, Kapitel, Fortschritt, Akku, Hörzeit heute, Lautstärke, Abspielen/Pause, Ausgabe und Profilwahl. Dazu kommen Diagnosewerte des Geräts: Temperatur, Arbeitsspeicher, SD-Karte, WLAN-Signal, letzter Start, Offline-Bücher, Bibliothek, Hörzeit der letzten 7 Tage und Probleme. Die Namen folgen der eingestellten Sprache, die Entitäts-IDs bleiben immer gleich.

## Wenn etwas nicht klappt

<img src="docs/assets/franz/confused.png" alt="Franz ist verwirrt" width="110" align="right">

- **Franz schaut traurig oder verwirrt?** Auf `franz.local` steht unter *Jetzt*, was los ist und was hilft.
- **Franz findet das WLAN nicht mehr?** Er öffnet dann wieder sein Einrichtungs-WLAN `Chapter-Setup`.
- **Adresse vergessen?** Den Lautstärke-Knopf 10 Sekunden halten.
- **„Keine Bücher“?** Prüfen, ob der Audiobookshelf-Benutzer die Bibliothek sehen darf.
- **Alles andere**: Die Fehlersuche in der [Installationsanleitung](docs/raspberry-pi-zero-2w-install.md#troubleshooting) zeigt, wo die Protokolle liegen.

## Sicherheit

<img src="docs/assets/franz/surprised.png" alt="Franz ist überrascht" width="110" align="right">

Die Web-App hat absichtlich kein Passwort und gehört nur ins eigene Heimnetz. Wer sie erreicht, kann Franz steuern und zurücksetzen. Gib Franz deshalb nie per Portfreigabe ins Internet und häng ihn nicht in fremde Netze. Ein CSRF-Schutz verhindert, dass fremde Webseiten über deinen Browser Befehle schicken. Mehr dazu und wie du Sicherheitslücken meldest: [SECURITY.md](SECURITY.md).

<details>
<summary><b>Was bisher dazukam</b></summary>

- **0.9.4**: Home Assistant sieht jetzt auch, wie es dem Gerät geht: Temperatur, Arbeitsspeicher, SD-Karte, WLAN-Signal, letzter Start, Offline-Bücher, Größe der Bibliothek, Hörzeit der letzten 7 Tage und Probleme.
- **0.9.3**: Die Überraschung am Lautstärke-Knopf kommt schon nach 3 statt 5 Sekunden.
- **0.9.2**: Das 2,08-Zoll-Display geht im Tiefschlaf und beim Ausschalten wirklich aus.
- **0.9.1**: Nach einem Update erscheinen neue Sensoren in Home Assistant sofort, ohne Neustart.
- **0.9.0**: Hörzeit pro Tag: ein Limit für jedes Kind, mit Vorwarnung, Extra-Minuten und Sensoren für Home Assistant (Nachricht aufs Handy). Die Leiste der Web-App bleibt beim Scrollen fest.
- **0.8.4**: Die Bildschirmhelligkeit wirkt jetzt sichtbar auf dem 2,08-Zoll-Display.
- **0.8.3**: Arbeitsspeicher: Beim ersten Abspielen über https lud eine Systembibliothek das ganze Buch in den Speicher. Behoben.
- **0.8.2**: Speicher-Protokoll unter *System*: zeigt, welches Programm und welches Buch wie viel Arbeitsspeicher belegt.
- **0.8.1**: Schnellere Updates: Die Paketprüfung entfällt, wenn alles installiert ist, und das offene Hörbuch macht vorher den Speicher frei.
- **0.8.0**: Neue Startseite der Web-App: zuletzt gehörte Bücher mit Cover, Restzeit im Kapitel, eine Karte für Nacht-Timer, Ausgabe und Kind, Status in einer Zeile.
- **0.7.9**: Im Tiefschlaf schnarcht der große Franz auf dem Cover, der Hinweiskasten darüber ist weg. Antippen weckt ihn.
- **0.7.8**: Das Cover bleibt in der Buchauswahl stehen, statt nach zwei Sekunden einem Buchstaben zu weichen.
- **0.7.7**: Kein Fehlalarm „Player antwortet nicht“ mehr während langer Updates.
- **0.7.6**: Ein durch Neustart abgebrochenes Update blockiert Franz nicht mehr.
- **0.7.5**: Speicherleck behoben: Nach langen Hörbüchern (M4B) gibt der Player den Arbeitsspeicher wieder frei.
- **0.7.4**: Tiefschlaf: Nach 15 Minuten Ruhe gehen Display und Ton aus, ein Knopfdruck weckt Franz (einstellbar). Der Startton entfällt.
- **0.7.3**: Beim Update zählen Display und Web-App herunter, wie lange es noch dauert.
- **0.7.2**: Läuft Musik, zeigt die Web-App sie groß mit Albumcover; ein pausiertes Hörbuch wartet darunter.
- **0.7.1**: Serien sind in der Bücherauswahl Ordner, wie im Menü am Gerät.
- **0.7.0**: Bücher in der Web-App aussuchen: mit Covern und Suche, sofort starten oder als nächstes vormerken.
- **0.6.2**: Der Status auf der Startseite zeigt auch Squeezelite, Arbeitsspeicher und Temperatur.
- **0.6.1**: Der Hinweis auf zu schwachen Strom entfällt; ein Update wartet dann kurz, statt abzubrechen.
- **0.6.0**: Franz ist auf Wunsch ein Lautsprecher für Music Assistant; Kapitelliste in der Web-App, ein Tipp springt hin.
- **0.5.9**: Die Web-App bewegt sich: Cover und Play-Knopf fliegen zwischen Mini-Player und Bühne, Franz sitzt auf dem Cover und hört mit; im Buch lässt sich jetzt spulen.
- **0.5.8**: Klemmt etwas, sagt Franz es kindgerecht auf dem Display; die Web-App erklärt den Fehler und was hilft.
- **0.5.7**: Franz hört im Ruhebild sichtbar mit (singt, staunt, zwinkert, gähnt); eine beschädigte Startdatei (`config.txt`) repariert sich beim Einschalten selbst.
- **0.5.6**: Deutsch oder Englisch, umschaltbar in den Optionen.
- **0.5.5**: A–Z-Leiste beim schnellen Drehen, Cover und Titel bleiben frei.
- **0.5.4**: überarbeiteter Franz, Standby-Animation in der Web-App, Startbildschirm auf dem iPhone.
- **0.5.2**: Franz mit 12 Stimmungen, Logo und App-Icon.
- **0.5.1**: Display für Erstleser mit Cover, Symbolen und der Schrift Andika; Web-App mit fester Leiste unten.
- **0.5.0**: neue Web-App mit *Jetzt*, *Hörzeit*, *Optionen*, *Verbindung* und *System*.
- **0.3.32**: flüssige Bedienung beim Hören, 24-Stunden-Uhr als Ruhebild, Easter Eggs.
- **0.3.28**: Nacht-Timer am Gerät, Sortierung nach Datum, fertige Bücher ausblenden.
- **0.3.20**: Kopfhörer mit Schnellmenü und eigener Höchstlautstärke.
- **0.3.18**: Serien, Profile, Akku, 3,12″-Display, Home Assistant, Hörzeit-Übersicht, Offline-Speicher.
- **0.3.13**: deutsche Oberfläche, Bluetooth abschaltbar, flüssigeres Display.

Ältere Einträge: [CHANGELOG.md](CHANGELOG.md).
</details>

## Entwicklung

```bash
python3 -m pytest -q                    # alle Tests
tests/mock_raspberry_pi_install.sh      # Installation in einer Raspberry-Pi-Attrappe
python3 tools/make_assets.py            # Franz-Bilder, App-Icons, Startbilder und diese Grafiken neu bauen
```

Die Zeichnungen von Franz liegen in [design/franz](design/franz). Wie Display und Bedienung gedacht sind, steht in [docs/appliance-design.md](docs/appliance-design.md).

## Herkunft und Lizenz

<img src="docs/assets/franz/sleep.png" alt="" width="90" align="right">

Franz ist aus [Chapter](https://github.com/chrismtopher/chapter) von chrismtopher entstanden, einem Audiobookshelf-Player für den Raspberry Pi. Vielen Dank dafür! Seitdem hat Franz ein eigenes Gesicht, eine deutsche Oberfläche und viele neue Funktionen bekommen. Ein paar technische Namen (der Benutzer `chapter`, das Einrichtungs-WLAN `Chapter-Setup`, die Dateinamen der Gehäuse) stammen noch aus dieser Zeit.

Franz steht wie das Original unter der [MIT-Lizenz](LICENSE). Die Schriften Andika und JetBrains Mono stehen unter der SIL Open Font License. Franz ist ein unabhängiges Projekt und gehört nicht zum Audiobookshelf-Projekt.

---

## English

<img src="docs/assets/franz/play.png" alt="Franz playing an audiobook" width="110" align="right">

**Franz is an audiobook player for kids**: two rotary knobs, a small OLED and a friendly mascot with twelve moods. It plays from your own [Audiobookshelf](https://www.audiobookshelf.org) server, keeps listened books offline and syncs progress back. Parents control it from a web app on the home network (installable on the phone's home screen), with a now-playing view, listening statistics, sleep timer and settings. It comes as **Franz** (2.08″ SH1122, Raspberry Pi 3 A+) and **Franz Pro** (3.12″ SSD1322, Pi 3 A+ on a PiSugar 3 Plus battery).

The interface is German by default. Switch to English in the web app under *Optionen → Sprache · Language*; display, spoken navigation, web app and Home Assistant names follow at once.

Install on Raspberry Pi OS Lite (user `chapter`, hostname `franz`):

```bash
curl -fsSL https://raw.githubusercontent.com/Mgns55/franz-hoerbuch/v0.9.4/scripts/install-raspberry-pi.sh | bash
sudo reboot
```

Then join the open Wi-Fi `Chapter-Setup`, open `http://10.42.0.1` and enter your Wi-Fi and Audiobookshelf login. Wiring, power and troubleshooting: [build and install guide](docs/raspberry-pi-zero-2w-install.md). Franz grew out of [Chapter](https://github.com/chrismtopher/chapter) by chrismtopher and is MIT licensed.
