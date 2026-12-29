# Provoware – gemeinsamer Offline-Kern

Experimenteller Pilot für DateiFinder, VideoBatch, Video Zoom Pro und TOOL 2026 Multi. Keine automatische Installation, keine Cloud, keine produktive Aktivierung. Naqya bleibt im Feature Freeze; eine spätere Anbindung ist gesondert zu prüfen.

## Start / prüfen

```bash
python3 -m unittest discover -s tests -v
```

Python ≥ 3.11 unter Linux, Standardbibliothek. Die drei Module sind eine isolierte API-Vorstudie, noch keine laienfertige Oberfläche.

- `snapshot.copy_verified`: Einzeldateikopie mit SHA-256, chunkweisem Lesen, fsync und exklusiver Veröffentlichung (Hardlink, alternativ Linux `renameat2(RENAME_NOREPLACE)`; sonst sicherer Abbruch). Kein Überschreiben, Restore nur in **neue** Datei. Ausschließlich ruhende Dateien in selbst kontrollierten Ordnern; keine Live-SQLite-Datenbanken. Bei Fehler nach Veröffentlichung vollständige Kopie prüfen, nicht automatisch wiederholen.
- `media.cached_media`: liest bestehendes VideoBatch-SQLite-Schema 1 nur lesend; filtert zuerst exakt nach bis zu 64 ausdrücklich genannten Ordnern und begrenzt erst dann maximal 10000 Kandidaten; Pfadpräfixe mit %/_ werden wörtlich behandelt. Cache-Einträge sind nur last-known, kein Zugriffsrecht und keine Vollständigkeitsgarantie. Keine erneute Dateisuche oder Medienverarbeitung.
- `handoff.parse_handoff`: begrenzter, versionierter JSON-Vertrag für eine Medien-Prüfliste; akzeptiert keine Kommandos, führt nichts aus. Empfänger muss Pfade/Identität neu prüfen und bewusst freigeben. Kein automatischer Dateizugriff.

Vier isolierte Unit-Tests mit Python 3.12.16 lokal erfolgreich; CI, physische Ausfallprüfung und Produktanbindung ausstehend. [TODO](TODO.md) · [Architektur](ARCHITEKTUR.md)

**29.12.2026 (PR #3):** 7/7 isolierte Tests. Auf einem Linux-Testdateisystem wurden Hardlink-Ausfall, atomare Zielkollision und nicht unterstützte Veröffentlichung simuliert; keine physische FAT32-/exFAT-Abnahme. FAT32-Dateigrößenlimit und physische Stromausfallsicherheit bleiben eigene Prüfungen. Kein unsicherer Replace-/Rename-Fallback und keine Produktivintegration.
