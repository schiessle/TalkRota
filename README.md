
Der Ablauf bei jedem Cronjob-Aufruf:

1. `last_index` wird um 1 erhöht
2. Am Ende der Liste springt er automatisch zurück auf `0`
3. Der aktuelle Benutzer wird als `@alice` in die Nachricht eingefügt
4. `last_index` wird in der Datei gespeichert

```
Aufruf
  │
  ▼
last_index + 1 → Kandidat A
  │
  ├─ OOO bis Fr. oder länger? → Ja → nächster Kandidat B
  │                                        │
  │                           OOO bis Fr. oder länger? → Ja → ...
  │
  └─ Nein → @mention senden, last_index speichern
```

---

## Einrichten

1. Beide Dateien in denselben Ordner legen
2. `participants.json` mit deinen echten Nextcloud-Benutzernamen befüllen
3. Konfiguration im Skript anpassen (URL, Login, Raum-Token)
4. Cronjob wie gehabt einrichten:

```
0 9 * * 1 /usr/bin/python3 /pfad/zum/nextcloud_talk_message.py
```
