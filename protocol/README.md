# Wechselrichter auslesen

English summary: this folder documents the local Envertech protocol used by the integration and ships a read-only script. Nothing here sends the power-limit write.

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
- der Modellname EVT1000 oder EVT2000SE

Es gibt keinen Modelltext im Rahmen und keinen in der UDP-Antwort.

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

Kopf nach der ID:

| Byte | Inhalt |
| --- | --- |
| 10 | erste Zahl der Firmware |
| 11 | wird nicht ausgewertet. Bei Firmware `164/125` stand hier `0x01`, bei `127/125` stand hier `0x0A` |
| 12 | zweite Zahl der Firmware. Angezeigt wird `Byte10/Byte12`, also `164/125` oder `127/125` |
| 13 | wird nicht ausgewertet. Bei beiden genannten Firmwares stand hier `0x51` |
| 14 | Energiezähler: `0` keiner, `1` einphasig, `3` dreiphasig |
| 15 | Phase: `0` nicht gesetzt, `1` A, `2` B, `3` C |
| 16 | Rückspeisesperre: `1` an, sonst aus |
| 17–19 | werden nicht ausgewertet |

Byte 11 ist kein Modellbyte. Eine zweite Lesung derselben zwei Geräte zeigte dieselben Kopfbytes, und im ganzen TCP-Rahmen steht kein ASCII-Text. Die UDP-Antwort bleibt `ip,mac,seriennummer`. Byte 4 und 5 jedes Eingangs wiederholen nur die Firmware (`164/125` bzw. `127/125`). Die Rahmenlänge ist die Eingangsanzahl. Öffentliche Mitschnitte eines EVT800 haben ebenfalls Byte 11 = `0x01` und zwei Eingänge, deshalb sind weder Byte 11 noch die Eingangsanzahl eine Modellkennung. Die Erkennung bleibt die Firmware-Zeichenkette.

Jeder Eingang ist 32 Byte ab Index `20 + n * 32`. Alle Werte außer der Seriennummer sind vorzeichenlose Ganzzahlen, Big-Endian.

| Offset | Byte | Umrechnung | Einheit |
| --- | --- | --- | --- |
| 0–3 | 4 | acht Hex-Zeichen | Modul-Seriennummer |
| 4–5 | 2 | nicht ausgewertet | |
| 6–7 | 2 | Rohwert × 64 / 32768 | Volt DC |
| 8–9 | 2 | Rohwert × 512 / 32768 | Watt |
| 10–13 | 4 | Rohwert × 4 / 32768 | kWh, laufender Zähler |
| 14–15 | 2 | Rohwert × 256 / 32768 − 40 | °C |
| 16–17 | 2 | Rohwert × 512 / 32768 | Volt Netz |
| 18–19 | 2 | Rohwert × 128 / 32768 | Hertz |
| 20–31 | 12 | nicht ausgewertet | |

Die Integration rundet die berechneten Werte auf zwei Nachkommastellen. Die Summe ist die Summe dieser gerundeten Eingänge, noch einmal auf zwei Stellen gerundet.

## Leistungsbegrenzung

Der Wechselrichter nimmt keine Wattzahl entgegen, sondern ein Byte. Dieselbe Nummer bedeutet auf den beiden Firmwares verschiedene Watt. Firmware `164/125` ist der EVT2000SE mit 2000 W Nennleistung. Firmware `127/125` ist der EVT1000 mit 1000 W. Unbekannte Firmware bleibt in der Integration bei der 2000-W-Tabelle, damit ein noch nicht gelesenes Gerät nicht die kleine Tabelle bekommt.

| Code | EVT2000SE `164/125` | EVT1000 `127/125` |
| --- | --- | --- |
| `0x09` | 600 W | 300 W |
| `0x0A` | 800 W | 400 W |
| `0x01` | 1200 W | 600 W |
| `0x0B` | 1400 W | 700 W |
| `0x02` | 1440 W | 720 W |
| `0x06` | 1600 W | 800 W |
| `0x0C` | 1640 W | 820 W |
| `0x07` | 1800 W | 900 W |
| `0x00` | 2000 W | 1000 W |

600 W gibt es auf beiden Geräten und ist ein anderes Byte: `0x09` auf dem EVT2000SE, `0x01` auf dem EVT1000.

Lesen: neue TCP-Verbindung, `0x1041` als ASCII-Hex, Antwort `0x1006`. Im Statusrahmen ist **Byte 14** der Code. Byte 10 desselben Rahmens ist nicht der Code. Eine gelesene Antwort von einem EVT1000 mit Firmware `127/125` trug `0x00` und ist damit die Stufe 1000 W.

Schreiben, nur zur Erklärung, das Skript tut es nicht: Befehl `0x1137`, ein Nutzbyte mit dem Code, Rahmen ohne die Füllbytes der Datenanfrage. Die Antwort hat wieder `0x1137` und wiederholt den Code in **Byte 10**. Die Integration übernimmt den Wert erst, wenn dieses Byte dem gesendeten Code entspricht. Kommt die Firmware erst nach dem ersten Statuslesen an, wird der gespeicherte Code mit der dann bekannten Tabelle neu in Watt übersetzt. `0x00` ist bis dahin 2000 W und auf einem EVT1000 danach 1000 W.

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

Bei Firmware `127/125` stehen dort Modell EVT1000, Nennleistung 1000 W, zwei Eingänge, 86 Byte und die Stufen aus der rechten Spalte der Tabelle.

## Grenzen

Das Skript liest ein Gerät vollständig aus, soweit der Rahmen und der Status etwas hergeben. Es setzt keine Begrenzung, sucht nicht über Router hinweg und legt keine Tageswerte an. Dafür bleibt Home Assistant zuständig. Eine IP gehört nicht ins Skript: Adressen kommen von der Suche oder von `--ip`.
