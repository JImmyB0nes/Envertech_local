# Wechselrichter auslesen

English summary: this folder documents the local Envertech protocol used by the integration and ships a read-only script. Nothing here sends the power-limit write. Limit steps follow the serial number, as in EnverView 4.1.23.

Das Skript `read_inverter.py` spricht denselben Code an wie die Integration (`custom_components/envertech_inverter`). Es sucht Geräte, liest einen Datenrahmen und liest die Leistungsbegrenzung. Es sendet **kein** `0x1137` und ändert damit keine Begrenzung.

Python 3.11 oder neuer reicht. Home Assistant muss nicht installiert sein. Das Skript lädt nur die Protokollmodule und lässt `homeassistant` außen vor. Aufruf aus dem Repository:

```bash
python protocol/read_inverter.py discover
python protocol/read_inverter.py read --ip 192.168.1.50
python protocol/read_inverter.py read --ip 192.168.1.50 --sn 12345678 --raw
python protocol/read_inverter.py watch --ip 192.168.1.50 --count 3
python protocol/read_inverter.py frame --sn 12345678
```

`discover` und `read` müssen im selben LAN laufen wie der Wechselrichter. Broadcasts gehen nicht über einen Router. `--json` schreibt die gleichen Felder als JSON. `--raw` hängt die Rahmen als Hex an.

## Was auf der Leitung liegt

Ein Datenrahmen enthält nur den Momentanzustand und die Zählerstände der Eingänge:

| Feld | Wo |
| --- | --- |
| Firmware, zwei Zahlen `A/B` | Kopf, Byte 10 und Byte 12 |
| Art des Energiezählers, Phase, Rückspeisesperre | Kopf, Byte 14, 15 und 16 |
| je Eingang: Modul-Seriennummer, DC-Spannung, Leistung, Energiezähler, Temperatur, Netzspannung, Frequenz | 32-Byte-Block ab Byte 20 |
| Summe Leistung und Summe Energie | vom Parser addiert, steht nicht als eigenes Feld im Rahmen |

Die Seriennummer des Wechselrichters steht in Byte 6 bis 9 und ist dieselbe 8-stellige Hex-ID wie in der UDP-Antwort.

Diese Werte schickt der Wechselrichter nicht. Die Integration rechnet sie selbst:

- Tages-, Monats- und Jahresenergie, aus dem laufenden Energiezähler und einem gespeicherten Offset
- Einnahmen, aus der Energie und dem Strompreis
- Leistungsspitze seit Mitternacht
- Auslastung in Prozent, aus der aktuellen Leistung und der gelesenen Begrenzung
- der Modellname. Er folgt aus der ersten und der dritten Ziffer der Seriennummer. Im Rahmen steht kein Modelltext, und in der UDP-Antwort auch nicht

## Ports

| Weg | Port | Richtung | Inhalt |
| --- | --- | --- | --- |
| UDP | 48899 | Broadcast oder an die IP | WLAN-Modul. Anfrage ist der Text `www.usr.cn`. Antwort ist Text `ip,mac,seriennummer` |
| UDP | 48889 | Broadcast oder an die IP | LOCALCON/Ethernet. Anfrage ist der Text `LOCALCON-1508-READ`. Antwort ist binär: IP in Byte 0–3, Seriennummer in Byte 6–9 |
| TCP | 14889 | zum Wechselrichter | Daten, Status und die Dauerverbindung |

Die MAC aus der WLAN-Antwort gehört zum WLAN-Modul, nicht zu einem Wechselrichter-Modell. Geräte mit WLAN haben hier auf 48899 geantwortet. Ein reines LOCALCON-Gateway antwortet auf 48889. Liefert die direkte Abfrage nichts, die ID aus Home Assistant mit `--sn` übergeben. Sie ist genau 8 Hex-Zeichen.

`discover` schickt beide UDP-Anfragen als Broadcast und gibt jede Seriennummer einmal aus. `read` ohne `--sn` schickt dieselben Anfragen nur an die angegebene IP.

## Rahmen

Jeder Befehl und jede Antwort hat denselben Umschlag.

| Byte | Bedeutung |
| --- | --- |
| 0 | Start, immer `0x68` |
| 1–2 | Länge des ganzen Rahmens, Big-Endian, inklusive Prüfsumme und Endebyte |
| 3 | zweites Startbyte, immer `0x68` |
| 4–5 | Steuerbefehl, Big-Endian |
| 6–9 | Wechselrichter-ID, 4 Byte, als 8 Hex-Zeichen |
| danach | Nutzdaten, je nach Befehl |
| vorletztes Byte | Prüfsumme |
| letztes Byte | Ende, immer `0x16` |

Die Prüfsumme ist das niederwertige Byte aus der Summe aller Bytes davor plus `0x55` (85). Endebyte und Prüfsumme selbst zählen nicht mit. `frame --sn 12345678` zeigt die drei Anfragen, die das Skript kennt, ohne sie zu senden:

```text
Datenanfrage 0x1077, 32 Byte
680020681077123456780000000000000000000000000000000000000000E016

Statusanfrage und Ende-Befehl 0x1041, 22 Byte
6800166810411234567800000000000000000000A016
```

Die 32 Byte der Datenanfrage sind 4 Byte Umschlag, 2 Byte Befehl, 4 Byte ID, 20 Füllbytes `0x00`, Prüfsumme und Ende. Die 22 Byte von `0x1041` haben 10 Füllbytes statt 20.

## Zwei Schreibweisen auf der Leitung

Der Wechselrichter antwortet binär. Die Anfrage kennt in dieser Integration zwei Formen, und beide liefern eine binäre Antwort:

- Die Einmalabfrage (`read`, und in der Integration das Lesen und Setzen der Begrenzung) schickt den Rahmen als großgeschriebenes ASCII-Hex. Aus dem Byte `0x68` werden die zwei Zeichen `68`. Das macht `encode_tx`.
- Die Dauerabfrage (`watch`, und die offene TCP-Verbindung der Integration) schickt denselben Datenrahmen als rohe Bytes, nicht als Text. Beim Schließen schreibt sie `0x1041` ebenfalls binär. Dieser Befehl auf der offenen Verbindung beendet die Sitzung.

`0x1041` heißt also zweierlei, je nach Verbindung:

- Auf einer **neuen** TCP-Verbindung antwortet der Wechselrichter mit dem Statusrahmen `0x1006`. Dort steht die Leistungsbegrenzung.
- Auf der **bereits offenen** Datenverbindung ist `0x1041` der Befehl zum Beenden. Deshalb liest die Integration die Begrenzung nie auf demselben Socket wie die Livedaten.

Die Statusantwort kommt nur auf einem Teil der Verbindungen. Die Integration versucht es siebenmal, mit 15 Sekunden Wartezeit und 8 Sekunden Pause. Das Skript versucht die Datenantwort dreimal (8 Sekunden, 1 Sekunde Pause) und die Begrenzung fünfmal (8 Sekunden, 2 Sekunden Pause). Bleibt die Begrenzung leer, sind die Messwerte trotzdem gültig. Nochmal `read` aufrufen.

Ein TCP-Lesevorgang kann mehrere Rahmen hintereinander enthalten. Die Länge in Byte 1–2 schneidet sie auseinander. Würde man den Puffer als einen Rahmen lesen, entstünden Geister-Eingänge. `watch` und die Einmalabfrage schneiden mit derselben Funktion wie die Integration.

## Steuerbefehle

| Hex | Dezimal | Wer | Bedeutung |
| --- | --- | --- | --- |
| `0x1077` | 4215 | Anfrage | Daten anfordern |
| `0x1051` | 4177 | Antwort | Datenrahmen, ein Block je Eingang |
| `0x1041` | 4161 | Anfrage | Status auf neuer Verbindung, sonst Verbindung beenden |
| `0x1006` | 4102 | Antwort | Status, 32 Byte. Byte 14 ist der Begrenzungs-Code |
| `0x1137` | 4407 | Anfrage | Begrenzung schreiben. Ein Nutzbyte, der Code. Das Skript sendet das nicht |

## Datenantwort `0x1051`

Die Zahl der Eingänge steht nicht als Zähler im Kopf. Sie folgt aus der Rahmenlänge:

```text
Eingänge = (Rahmenlänge - 22) / 32
```

22 ist der feste Anteil: 20 Byte Kopf plus Prüfsumme plus Ende. Zwei Eingänge sind 86 Byte, vier Eingänge sind 150 Byte. Das ist die Länge des Rahmens, nicht die Zahl der Module, die gerade Strom liefern.

Kopf, Byte für Byte. Die Spalte „gelesen“ ist der Wert vom EVT2000SE mit Firmware `164/125` und vom EVT1000 mit Firmware `127/125`. Im Rahmen steht kein ASCII-Text. Die UDP-Antwort bleibt `ip,mac,seriennummer`.

| Byte | Gelesen, 4 Eingänge | Gelesen, 2 Eingänge | Bedeutung |
| --- | --- | --- | --- |
| 0 | `0x68` | `0x68` | Start |
| 1–2 | `0x0096` = 150 | `0x0056` = 86 | Länge des ganzen Rahmens |
| 3 | `0x68` | `0x68` | zweites Startbyte |
| 4–5 | `0x1051` | `0x1051` | Steuerbefehl der Datenantwort |
| 6–9 | 4 Byte ID | 4 Byte ID | Seriennummer, 8 Hex-Zeichen |
| 10 | `0xA4` = 164 | `0x7F` = 127 | erste Zahl der Firmware |
| 11 | `0x01` | `0x0A` | keine belegte Bedeutung. Stabil auf diesen beiden Geräten, siehe unten |
| 12 | `0x7D` = 125 | `0x7D` = 125 | zweite Zahl der Firmware. Angezeigt wird Byte 10 `/` Byte 12 |
| 13 | `0x51` | `0x51` | keine belegte Bedeutung. Auf diesen beiden Geräten gleich, unterscheidet sie also nicht. Ein öffentlicher Rahmen eines anderen Modells trägt hier `0x00` |
| 14 | `0x00` | `0x00` | Energiezähler: `0` keiner, `1` einphasig, `3` dreiphasig |
| 15 | `0x00` | `0x00` | Phase: `0` nicht gesetzt, `1` A, `2` B, `3` C |
| 16 | `0x00` | `0x00` | Rückspeisesperre: `1` an, sonst aus |
| 17 | `0x00` | `0x00` | Taste für die Rückspeisesperre anzeigen: `1` ja, sonst nein. Auf beiden Geräten aus |
| 18–19 | `0x00` | `0x00` | keine belegte Bedeutung. Auf beiden Geräten null |

Byte 11 ist kein Modellbyte. Es unterscheidet diese beiden Geräte (`0x01` gegen `0x0A`), ein öffentlicher Mitschnitt eines EVT800 trägt aber ebenfalls `0x01` und hat zwei Eingänge. Dieselbe Zahl käme damit bei einem großen Vier-Eingangs-Gerät und bei einem anderen Zwei-Eingangs-Modell vor.

### Warum die Eingangsanzahl nicht das Modell ist

Vier Eingänge sind bei diesen Geräten der EVT2000SE, zwei Eingänge der EVT1000. Die Integration legt daraus schon die Eingänge an: die Rahmenlänge sagt, wie viele Blöcke folgen. Sie sagt nicht, welches Produkt das ist. Ein EVT800 hat ebenfalls zwei Eingänge und einen 86-Byte-Rahmen. Würde jede Länge 86 die 1000-W-Tabelle auswählen, bekäme dieser Wechselrichter die Stufen des EVT1000. Die Stufen hängen an der Seriennummer, siehe unten. Die Firmware `127/125` bzw. `164/125` ist nur der Ersatz, wenn die Ziffern keine bekannte Familie treffen. Byte 11 und Byte 13 sind keine Modellkennung.

Jeder Eingang ist 32 Byte ab Index `20 + n * 32`. Alle ausgewerteten Messwerte sind vorzeichenlose Ganzzahlen, Big-Endian.

| Offset | Byte | Umrechnung | Einheit |
| --- | --- | --- | --- |
| 0–3 | 4 | acht Hex-Zeichen | Modul-Seriennummer. Der erste Eingang trägt die ID des Wechselrichters, jeder weitere zählt um eins hoch. Die App blendet ein Modul aus, dessen erste vier Bytes `00000000` sind. Die Integration legt den Block trotzdem an. Die Karte blendet einen Eingang ohne gemessene Leistung aus |
| 4 | 1 | gleich Byte 10 des Kopfes | erste Firmware-Zahl, in jedem Eingang wiederholt |
| 5 | 1 | gleich Byte 12 des Kopfes | zweite Firmware-Zahl, in jedem Eingang wiederholt. Byte 11 des Kopfes kommt hier nicht vor |
| 6–7 | 2 | Rohwert × 64 / 32768 | Volt DC |
| 8–9 | 2 | Rohwert × 512 / 32768 | Watt |
| 10–13 | 4 | Rohwert × 4 / 32768 | kWh, laufender Zähler |
| 14–15 | 2 | Rohwert × 256 / 32768 − 40 | °C |
| 16–17 | 2 | Rohwert × 512 / 32768 | Volt Netz |
| 18–19 | 2 | Rohwert × 128 / 32768 | Hertz |
| 20–23 | 4 | — | auf allen Eingängen beider Geräte `0x00` |
| 24–27 | 4 | IEEE-754, Big-Endian, nur bei Zähler | Zählerleistung, nur am ersten Eingang und nur wenn Kopf-Byte 14 gleich `1` oder `3` ist. Sonst ignoriert die App den Block. Hier war Byte 14 gleich `0`. Am EVT2000SE stand an Offset 25 einmal `0x01`, der Rest dieses Blocks war `0x00` |
| 28–31 | 4 | IEEE-754, Big-Endian, nur bei Zähler | Zählerenergie, gleiche Bedingung wie Offset 24. Gelesen, nur Eingang 1, und von der App ignoriert, weil kein Zähler da ist: EVT2000SE `57 C0 17 C0`, EVT1000 `59 00 19 00`. Die übrigen Eingänge sind `00 00 00 00`. Keine Modellkennung |

Dieselben Faktoren stehen in EnverView 4.1.23. Die Integration rundet die berechneten Werte auf zwei Nachkommastellen. Die Summe ist die Summe dieser gerundeten Eingänge, noch einmal auf zwei Stellen gerundet. Offset 20–31 wertet sie nicht aus.

## Leistungsbegrenzung

Der Wechselrichter nimmt keine Wattzahl entgegen, sondern ein Byte. Welche Watt dahinter stehen, entscheidet die Seriennummer. EnverView 4.1.23 liest sie als Dezimalziffern und nimmt die erste und die dritte Stelle. `30852268` ist `3` und `8`, `30719248` ist `3` und `7`. `0x00` ist immer die oberste Stufe dieser Familie.

Eine passende Seriennummer gewinnt gegen die Firmware. Die Seriennummer steht schon in der Konfiguration, also gilt die Tabelle vor dem ersten Datenrahmen. Ohne passende Ziffern bleibt die 2000-W-Tabelle (Familie `3`/`8`). Ausnahme: Firmware genau `127/125` benutzt dann die EVT1000-Tabelle. So bleibt ein noch nicht erkanntes Gerät bei 2000 W.

Die App enthält keinen Text `EVT2000SE`. In ihrer Modellliste steht dafür `EVT2000`. Diese Integration behält `EVT2000SE` für die Familien `3`/`6` und `3`/`8`. Die übrigen Namen folgen der App.

EnverView liest denselben Modellindex mit `0x1186`. Die Antwort trägt die Firmware in Byte 58 und 59 und den Index in Byte 60. Diese Integration sendet den Befehl nicht. Die Stufen hängen an der Seriennummer.

| Ziffern | Modell | Nennleistung | Stufen, Code = Watt |
| --- | --- | --- | --- |
| `3` `4` | EVT400 | 400 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `00`=400 |
| `3` `5` | EVT800 | 800 W | `09`=300, `0A`=400, `01`=600, `0B`=700, `02`=720, `00`=800 |
| `3` `6` | EVT2000SE | 2000 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `00`=2000 |
| `3` `7` | EVT1000 | 1000 W | `09`=300, `0A`=400, `01`=600, `0B`=700, `02`=720, `03`=800, `0C`=820, `0D`=900, `00`=1000 |
| `3` `8` | EVT2000SE | 2000 W | dieselbe Tabelle wie `3` `6` |
| `3` `9` | EVT500 | 500 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `0C`=410, `0D`=450, `00`=500 |
| `4` `0` | EVT1600 | 1600 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `00`=1600 |
| `4` `1` | EVT1800 | 1800 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `03`=1600, `0C`=1640, `00`=1800 |
| `4` `2` | EVT2400 | 2400 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `04`=2000, `00`=2400 |
| `4` `3` | EVT350 | 350 W | `09`=150, `0A`=200, `01`=300, `00`=350 |
| `4` `4` | EVT410 | 410 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `00`=410 |
| `4` `5` | EVT450 | 450 W | `09`=150, `0A`=200, `01`=300, `0B`=350, `02`=360, `03`=400, `0C`=410, `00`=450 |
| `4` `6` | EVT2500 | 2500 W | `09`=600, `0A`=800, `01`=1200, `0B`=1400, `02`=1440, `06`=1600, `0C`=1640, `07`=1800, `04`=2000, `08`=2400, `00`=2500 |

Auf dem EVT1000 ist 800 W der Code `0x03` und 900 W der Code `0x0D`. `0x06` und `0x07` gehören zur 2000-W-Familie (1600 W und 1800 W) und sind in der EVT1000-Tabelle nicht enthalten. Ein unbekannter Code bleibt leer. Die Auswahl zeigt dann den letzten bekannten Wert. 600 W gibt es auf beiden bekannten Geräten und ist ein anderes Byte: `0x09` auf dem EVT2000SE, `0x01` auf dem EVT1000. Auf der Familie `4`/`2` ist 2000 W der Code `0x04`, und `0x00` ist 2400 W. Auf der Familie `4`/`1` ist 1600 W der Code `0x03`.

Gelesen, auf beiden Geräten hier, ist nur der Code `0x00`, also die volle Stufe: 2000 W auf `30852268` und 1000 W auf `30719248`. Die übrigen Stufen stammen aus EnverView 4.1.23 und wurden nicht an einen Wechselrichter geschrieben.

Die Übersichtskarte skaliert den Balken jedes Wechselrichters und die Summenanzeige auf die oberste Stufe. Ein EVT1000 und drei EVT2000SE sind zusammen 7000 W. Der Balken eines Eingangs bleibt bei 500 W. Die Anzeige eines einzelnen Wechselrichters nutzt die eingestellte Begrenzung.

Lesen: neue TCP-Verbindung, `0x1041` als ASCII-Hex, Antwort `0x1006`, 32 Byte. Im Statusrahmen ist **Byte 14** der Code. Byte 10 desselben Rahmens ist nicht der Code. Eine gelesene Antwort von `30719248` trug `0x00` und ist damit 1000 W. Eine Antwort von `30852268` trug ebenfalls `0x00` und ist damit 2000 W.

Der Statusrahmen wiederholt die Firmware nicht. Bytes, die auf beiden Geräten gleich waren:

| Byte | Gelesen | Bedeutung |
| --- | --- | --- |
| 0–3 | `68 00 20 68` | Start und Länge 32 |
| 4–5 | `0x1006` | Steuerbefehl der Statusantwort |
| 6–9 | 4 Byte ID | dieselbe Seriennummer wie im Datenrahmen |
| 10–13 | `00 00 00 00` | nicht die Firmware. Auf beiden Geräten null |
| 14 | `0x00` | Begrenzungs-Code. Watt über die Seriennummer, sonst über die Firmware |
| 15 | `0x00` | keine belegte Bedeutung |
| 16 | `0x4B` | auf beiden Geräten gleich. Keine belegte Bedeutung |
| 17–18 | `00 00` | keine belegte Bedeutung |
| 19 | wechselt | beim EVT1000 in zwei Lesungen `0x84` und später `0x92`. Kein festes Kennzeichen |
| 20 | `0x03` bzw. `0x01` | EVT2000SE einmal `0x03`, EVT1000 zweimal `0x01`. Keine belegte Bedeutung |
| 21–22 | `00 00` | keine belegte Bedeutung |
| 23 | `0x01` | auf beiden gleich |
| 24 | `0x05` | auf beiden gleich |
| 25 | `0x00` | keine belegte Bedeutung |
| 26 | `0x45` bzw. `0x32` | EVT2000SE `0x45`, EVT1000 `0x32`. Keine belegte Bedeutung |
| 27–29 | `00 00 00` | keine belegte Bedeutung |
| 30 | Prüfsumme | hängt vom Rahmen ab |
| 31 | `0x16` | Ende |

Keines dieser Bytes ist ein Modellname. Byte 19 ändert sich mit der Zeit und fällt damit als Erkennung aus.

Schreiben, nur zur Erklärung, das Skript tut es nicht: Befehl `0x1137`, ein Nutzbyte mit dem Code, Rahmen ohne die Füllbytes der Datenanfrage. Die Antwort hat wieder `0x1137` und wiederholt den Code in **Byte 10**. Die Integration übernimmt den Wert erst, wenn dieses Byte dem gesendeten Code entspricht. Liegt die Seriennummer vor, gilt ihre Tabelle sofort. `0x00` auf `30719248` ist damit 1000 W, bevor die Firmware ankommt. Eine Firmware `164/125` ändert das nicht. Nur ohne passende Ziffern wartet die Übersetzung auf die Firmware: unbekannte Firmware bleibt bei 2000 W, Firmware `127/125` wechselt auf die EVT1000-Tabelle.

## Dauerabfrage

`watch` macht dasselbe wie die Integration, nur auf der Konsole:

1. TCP nach `IP:14889` verbinden.
2. Alle `interval` Sekunden den binären Datenrahmen `0x1077` schreiben. Vorgabe ist 5 Sekunden, wie in Home Assistant.
3. Bytes lesen, an der Längenangabe in Rahmen schneiden, jeden `0x1051` ausgeben.
4. Bei Strg+C oder nach `--count` den binären Ende-Befehl `0x1041` schreiben und die Verbindung schließen.

`--count 0` läuft bis Strg+C. Die Begrenzung ist in dieser Schleife nicht enthalten, weil sie eine eigene Verbindung braucht. Dafür ist `read` da.

## Beispiel

Die Zahlen sind erfunden. `read --ip 192.168.1.50` sieht so aus, wenn UDP die ID liefert und der Status antwortet:

```text
Wechselrichter 192.168.1.50:14889
Seriennummer: 12345678
MAC: AA:BB:CC:DD:EE:FF
Gefunden über: wifi
Firmware: 164/125
Modell: EVT2000SE
Nennleistung: 2000 W
Eingänge im Rahmen: 4
Datenrahmen: 150 Byte, Steuerung 0x1051, Prüfsumme ok
Energiezähler: kein Zähler (0)
Phase: nicht gesetzt (0)
Rückspeisesperre: aus
Summe Leistung: 120.0 W
Summe Energie (Zählerstand): 10.0 kWh
Eingang 1
  Modul-SN: 12345678
  DC-Spannung: 36.0 V
  Leistung: 30.0 W
  Energie: 2.5 kWh
  Temperatur: 25.0 °C
  Netzspannung: 230.0 V
  Frequenz: 50.0 Hz
Leistungsbegrenzung: 2000 W (Code 0x00)
```

Die Beispiel-Seriennummer `12345678` trifft keine Familie, darum bleiben Modell und 2000 W an der Firmware `164/125` hängen. Seriennummer `30719248` zeigt Modell EVT1000 und 1000 W, auch wenn die Firmware noch fehlt oder `164/125` lautet. `0x03` ist dort 800 W und `0x0D` ist 900 W. Seriennummer `30852268` bleibt EVT2000SE mit 2000 W.

## Grenzen

Das Skript liest ein Gerät vollständig aus, soweit der Rahmen und der Status etwas hergeben. Es setzt keine Begrenzung, sucht nicht über Router hinweg und legt keine Tageswerte an. Dafür bleibt Home Assistant zuständig. Eine IP gehört nicht ins Skript: Adressen kommen von der Suche oder von `--ip`.
