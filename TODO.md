# NI-20261223-01 – gemeinsamer Offline-Kern

- [x] P1 Nr.46: isolierter Einzeldatei-Pilot mit Prüfsumme, exklusiver Kopie und Restore in neues Ziel; Negativtests falscher Hash/Kollision/Symlink.
- [x] P1 Nr.52: lesender Adapter für vorhandenes VideoBatch-Schema; isolierte Tests für Herkunftsfilter, Scope und unveränderte DB.
- [x] P1 Nr.53: strikt begrenzter Medien-Prüflistenvertrag ohne Ausführung; Negativtests für Schema, doppelte Schlüssel, Pfadschritte, fremde Aktion.
- [ ] P0: vor Produktivaktivierung DateiFinder RC-P0 und Naqya-Sicherheitsprüfung abschließen; vorhandene projektspezifische Gates respektieren.
- [ ] P0: projektgebundene Datei-/DB-Snapshotadapter, kontrollierte Generationen, physische Fehler- und Stromausfalltests. Fertig erst wenn Sicherung nach Abbruch verifiziert und Restore ohne Überschreiben in isoliertem Ziel möglich ist.
- [ ] P1: gemeinsame Index-Autorenschaft und Rechtevertrag, überlappende Roots/Unmount, Pagination, Ressourcenbudget, Schema-/Datenträgerwechseltests; niemals Cache als Autorisierung behandeln.
- [ ] P1: zunächst manuelle Übergaben DateiFinder→VideoBatch, dann Video Zoom Pro und Multi. Single Writer, sichere Empfänger-Freigabe, Duplikatschutz/Job-ID, Abbruch, journalisierte Wiederaufnahme; Tests mit echten, synthetischen Medien und isoliertem HOME.
- [ ] P2: Naqya nur nach aufgehobenem Feature Freeze anschließen. Keine vorzeitige Ausweitung des Produktbereichs.
- [ ] P1: CI, Paketierung, unabhängige Kubuntu-Abnahme zuletzt.

## Folgeprüfung 29.12.2026
- [x] Nr.46: Hardlink-Ausfall via exklusivem Linux renameat2, andernfalls sicherer Abbruch; Kollision und Cleanup isoliert getestet.
- [x] Nr.52: Root-Filter vor Kandidatenlimit, maximal 64 Roots, gleichnamige Nachbarordner ausgeschlossen; 10001 fremde Einträge im Negativtest.
- [ ] P0: reales FAT32-/exFAT-Medium, Dateigrößenlimit, fsync-/Stromausfallprüfung; kein Produktiv-PASS.
- [ ] CI am endgültigen HEAD und projektgebundene Freigabeverträge; alle bisherigen P0-Integrationsbedingungen bleiben offen.
