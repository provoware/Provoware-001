# Architekturentscheidung: gemeinsame Verträge statt zweiter Produktionskern

Bestandsabgleich 23.12.2026:

| Projekt / HEAD | Vorhandene Komponente | Integration |
|---|---|---|
| VideoBatch b22c91f | `src/videobatch_fast/media_index.py`, `job_journal.py`, `safe_io.py` | bestehender Index bleibt alleiniger Schreiber; Adapter liest Schema 1; Journale bleiben beim jeweiligen Produzenten |
| DateiFinder d6b356c | `src-tauri/src/trash_journal.rs`, `file_actions.rs` | RC-Schutz behalten; reiner Medien-Prüflistenexport, keine gemeinsame Trash-Mutation |
| Video Zoom Pro e4c0065 | `videozoom/core.py` atomare Journale, Quellprüfung, Archivierung | Auftragsadapter vor bestehendem Prüfschritt, keine direkte Render- oder Archivfreigabe |
| Multi 44f4374 | `app/atomic_io.py`, `app/launcher_backup.py`, `app/media_jobs.py` | bestehende Modulwege bleiben zuständig, keine pauschale Datenwurzel |
| Naqya d2c30ad | `core/reference_python/provoware_core/backup.py` und `assets/backup.py` | vorhandene konsistente DB-Sicherungen behalten, Feature Freeze respektieren |

## Reihenfolge
1. P0-Projekte technisch stabilisieren. Pilot bleibt separat (keine Produktivabhängigkeit).
2. Backup über projektgebundene Adapter: ruhende Dateien anders behandeln als offene Datenbanken; keine gemeinsame Schreibberechtigung. Generation, Hash, Quelle, Schema, Freigabe und Fehlerzustand getrennt nachweisen. Nur neue Restaurationsziele.
3. Medienindex: vorhandenen SQLite-Index zuerst read-only nutzen, keine parallel schreibenden Konsumenten. Endgültige Scopes, Paging, Speicherbudget, Schema und Datum der letzten erfolgreichen Prüfung definieren; bei fehlender DB oder unbekanntem Schema klarer Fehler.
4. Übergabe: Datenhülle mit UUID, Quell-/Zieltool, Version und Medien-Prüfliste, niemals Befehle. Empfänger prüft reale Dateien sowie erteilte Rechte, bestätigt und führt über eigenen getesteten Jobweg aus. Dauerhafte deduplizierte Annahme erst nach einem eigenen Transaktionsvertrag.
5. Endabnahme mit Kopien und Kubuntu/Wayland erst nach vollständigen CI-Gates.

Der Pilot ist absichtlich begrenzt: kein Live-DB-Backup, keine adversarielle Absicherung bei gleichzeitig manipulierten Elternordnern, nur Metadaten-Index mit begrenzter Kandidatenmenge, keine persistente Annahme oder Ausführung einer Übergabe. Das sind offene Integrationskriterien, kein Produktions-PASS.

**Folgepatch 29.12.2026:** Auf Dateisystemen ohne Hardlink nur kernelgeprüftes `renameat2(RENAME_NOREPLACE)` zulassen, nie Existenzprüfung plus normales Rename; beim fehlenden Support Abbruch. Test auf realem FAT32/exFAT bleibt offen. Root-Filter ist nun vor dem 10000-Kandidatenlimit im SQLite-Query, maximal 64 explizite Wurzeln; weiterhin Cache-Metadaten, keine Autorisierung/Vollständigkeitszusage.
