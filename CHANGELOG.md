# Changelog — Linux Media Encoder

## [1.12.10] — 2026-12-25

### Behoben
- **Wartende Jobs bei laufender Queue abgesichert:** Wird während eines Laufs ein noch wartender Job geändert, verhindert eine Zielprüfung in `_start_current_ffmpeg_job` das stille Überschreiben bereits erzeugter Ausgaben und unbestätigt existierender Dateien (inkl. toter Symlinks über `os.path.lexists`).
- **Disc-Queue-Jobs behalten ihre Quellauflösung:** Vom Ripper eingereihte DVD-/Blu-ray-Jobs starten mit `scale_mode="source"` (`match_source=True`), und das Hauptfenster nutzt `source_width`/`source_height` als Fallback — reine Audio-Änderungen skalieren DVDs und 4K-Blu-rays nicht mehr still auf 1080p.
- **KI-Untertitel-Editor (`SubtitleEditorDialog`) für Disc- und Blu-ray-Jobs nutzbar:** `settings` wird aus Hauptfenster und Exportdialog übergeben; `bluray:`-Pfade, `input_args`, `_staged_source` und die gewählte `audio_stream_idx` werden berücksichtigt.
- **Stream-Kopie im Exportdialog bleibt echte Kopie:** Beim Wechsel auf „Stream-Kopie (Verlustfrei)“ oder „1:1 Kopie (Stream-Copy)“ im `ExportSettingsDialog` werden `crop` und `rotate` wie im Hauptfenster verworfen, statt heimlich neu zu encodieren.
- **Lange Untertitel-Übersetzungen mit `claude -p`:** Der Prompt wird auch für `claude` über `stdin` statt `argv` übergeben (`uses_stdin_prompt`), sodass Prompts über 128 KiB (`MAX_ARG_STRLEN`) nicht mit `E2BIG` / `FailedToStart` abbrechen.
- **Ripper-Dialog (`disc_ripper_dialog.py`):** Direkte Audio-CD-Rips übernehmen umbenannte Track-Titel aus der Tabelle; direkte Video-Rips geben `title.duration_sec` für die Fortschrittsanzeige an `FFmpegWorker` weiter; „Neu laden“ ohne physisches Laufwerk sperrt bereits geöffnete ISOs/Ordner nicht mehr.
- **Übersetzungen:** Fehlende `EN_US`-/`FR_FR`-Einträge für Zuschnitt-Zusammenfassung, `cdparanoia`-Fehlermeldungen und Zielkollisions-Meldung ergänzt.

### Prüfung
- Neue Regressionstests in `test_audit_20261225_followup.py` sowie ergänzte Prüfungen in `test_subtitle_utils.py`.

## [1.12.9] — 2026-12-25

### Behoben
- **Das Fenster konnte am Ende der Warteschlange endgültig einfrieren** (Verklemmung
  zwischen Benachrichtigungs-Thread und Oberfläche, unter Last 9 von 120 Läufen;
  danach 0 von 200).
- Nach dem Ende eines Jobs bleibt sein Einstellungsfeld nicht mehr gesperrt.
- Hochkantvideos vom Telefon und per EXIF gedrehte Fotos: Seitenverhältnis, Vorschau
  und Zuschnitt richten sich nach dem sichtbaren Bild statt nach den Rohmaßen. Der
  Exportdialog berücksichtigt außerdem die eingestellte Bilddrehung.
- Der Zuschnitt eines Videos übersteht den Wechsel von Vorgabe und Format. Eine
  ausdrücklich gewählte Stream-Kopie bleibt eine verlustfreie Kopie.
- Opus/WebM aus AC-3-Quellen mit 5.1-Ton scheiterte an der Kanalanordnung.
- Während eines Laufs hinzugefügte Dateien überschreiben keine vorhandenen Ziele mehr,
  sondern bekommen einen freien Namen.
- Änderungen an einem inzwischen gestarteten Job werden abgelehnt statt falsch angezeigt;
  übersprungene Jobs (doppeltes Ziel, Ziel gleich Quelle) nennen den Grund am Job.
- Ein hineingezogener Ordner ohne Leserecht beendet das Programm nicht mehr. Wer das
  Überschreiben ablehnt, behält den Status „Fertig“.

### Prüfung
- 13 neue Tests in `test_audit_20261225.py` mit echten FFmpeg-Läufen; alle scheitern am
  Stand 1.12.8 ganz oder teilweise.

## [1.12.8] — 2026-10-30

### Behoben
- Leere Encoder-Ausgaben ersetzen keine vorhandenen Ziele; abgeschlossene und
  abgebrochene Worker können weder erneut starten noch später Dateien veröffentlichen.
- Nichtendliche Schnitt-/Qualitätswerte werden verworfen; Restzeiten bleiben positiv
  oder null. Quellgrößen mit ungeraden Kanten funktionieren mit 4:2:0-Encodern.
- Vorschau-Dateien und Prozessobjekte werden beim Wechsel freigegeben; geschlossene
  Dialoge starten keine verspäteten Vorschauen mehr. Modale Kinddialoge werden nach
  der Auswertung freigegeben.
- Blu-ray-Pfade funktionieren in Vorschau, Metadaten und Sitzungswiederherstellung.
  Ungültige Sitzungseinträge werden übersprungen, Laufzeitstatus zurückgesetzt.
- Direkte CD-/ISO-Rips melden Zielordnerfehler und ihren Abschluss nur einmal;
  abgeschlossene CD-Prozesse werden bereits zwischen den Tracks freigegeben.

### Performance
- Gemeinsame Hintergrundwarteschlange mit höchstens vier gleichzeitigen
  Metadatenanalysen statt eines Threads und ffprobe-Prozesses pro Job.
- Encoderstart wartet nicht mehr synchron auf den Prozess. Eingebettete Cover
  werden bei der Ermittlung der Videoauflösung übersprungen.

### Prüfung
- 21 neue Regressionstests; vollständiger Prüfeinstieg mit 335 Tests
  (334 bestanden, ein bestehender Fixture-Test übersprungen), 19 Einzelmodulen
  und UI-Aufbau erfolgreich. Arch-Paket gebaut, 22 Quelldateien im Paket bytegleich.
- Details und Grenzen: `AUDIT_2026-10-30.md`. Keine neue Disc-Hardwareprüfung;
  das Paket wird nicht automatisch installiert.


## [1.12.7] — 2026-10-15

### Hinzugefügt
- **Renderliste: Mehrfachauswahl und Entf-Taste (`mainwindow.py`)**:
  - Markierte Jobs lassen sich mit **Entf** (oder Rücktaste) gemeinsam entfernen; Strg+A, Umschalt-Bereich und Strg-Einzelauswahl funktionieren wie erwartet.
  - Während die Warteschlange läuft, ignoriert die Taste das Löschen (wie die gesperrte Toolbar-Aktion) und sagt es in der Statusleiste.
  - Nach dem Löschen rückt die Markierung auf die nachfolgende Zeile, sodass wiederholtes Entf weiterläuft.

### Behoben
- **Umschalt-/Strg-Klick auf Format, Vorgabe oder Ausgabedatei öffnete den Export-Dialog** statt die Auswahl zu erweitern. Mit Umschalt oder Strg wird nur noch markiert, der einfache Klick öffnet weiter den Dialog.
- **Rechtsklick in eine Mehrfachauswahl löste sie auf**; „Entfernen“ traf nur eine Zeile. Das Kontextmenü behält die Auswahl, zeigt „n Jobs entfernen“ und sperrt Einzeljob-Aktionen bei Mehrfachauswahl.
- **Mehrfaches Löschen lud die Einstellungen jeder Nachbarzeile neu** (n-fach samt Bildvorschau); jetzt einmal am Ende.
- **FFmpeg-Statuszeilen sammelten sich zu einer Riesenzeile (`ffmpeg_worker.py`)**: `-nostats` unterdrückt sie (der Fortschritt kommt über `-progress`), stderr wird zusätzlich an `\r` getrennt, und ein letzter Rest ohne Zeilenumbruch landet beim Prozessende im Log und damit in den Fehlerdetails.
- **Untertitel-Pipeline (`mainwindow.py`)**: Audio-Extraktion und KI-Aufruf prüfen jetzt auch auf `CrashExit`, wie es im Untertitel-Editor schon seit 1.12.6 der Fall ist.

### Prüfstand
- Neu: `test_queue_multiselect.py` (8 Prüfungen) und `test_ffmpeg_worker.py` (7 Prüfungen, darunter die bislang ungeprüfte `-progress`-Platzierung aus 1.12.6).

## [1.12.6] — 2026-10-15

### Behoben & Verbessert
- **Blu-ray Eingabeprüfung & Playlists (`ffmpeg_worker.py`, `optical_media.py`, `disc_ripper_dialog.py`)**:
  - `bluray:`-Präfix wird vor `os.path.exists()` abgeschnitten, wodurch Eingabeprüfungen bei Blu-ray-Quellen nicht mehr fälschlich fehlschlagen.
  - Playlist-Nummern werden vor dem Setzen von `-playlist` validiert (`playlist_num >= 0`). Bei unbekannten Playlists wird in der Titelliste `-` statt einer negativen Zahl angezeigt.
  - Berechnete Blu-ray-Exportargumente berücksichtigen nun `crf` vs. `v_bitrate` und unterdrücken `-b:a` bei verlustfreien Audio-Codecs (`flac`, `alac`, `pcm_*`).
- **Fortschrittsausgabe (`ffmpeg_worker.py`)**:
  - `-progress -` wird global direkt am Anfang (nach `-y`) platziert, um Multi-Input-Argumente (`-i video -i srt`) nicht mehr zu trennen.
- **Drehung & Zuschnitt (`presets.py`, `export_settings_dialog.py`)**:
  - Gesetzter Drehwinkel wird sauber vor dem Zuschnitt in die Videofilterkette integriert. Bei aktiver Drehung wird Stream-Copy verhindert und Re-Encoding erzwungen.
  - Zuschnitt und Drehung bleiben beim Wechsel von Export-Vorgaben/Quick-Presets erhalten.
  - Seitenverhältnis wird bei manueller Zuschnittänderung oder Zurücksetzen automatisch synchronisiert.
- **Untertitel-Handling (`presets.py`, `subtitle_editor_dialog.py`)**:
  - Bitmap-Untertitelspuren von DVD/Blu-ray (`dvd_subtitle`, `hdmv_pgs_subtitle`) werden nur noch für MKV-Container übernommen, da MP4 sie nicht per Stream-Copy einbetten kann.
  - `txt_editor.setPlainText()` statt `setText()` verwendet.
  - `QProcess.ExitStatus.NormalExit` und Prozessbereinigung bei Dialogschließen (`done`/`reject`) abgesichert.
- **Abhängigkeiten-Installation & Fehlerbehandlung (`disc_ripper_dialog.py`, `intelligent_dialog.py`)**:
  - `errorOccurred`-Signal fängt fehlgeschlagene Starts von `pkexec` sauber ab und informiert den Nutzer.
  - Laufende Installationsprozesse werden beim Schließen des Ripper-Dialogs sauber beendet und entkoppelt.
  - Fehlerprüfung bei KI-Bitratenberechnung auf `NormalExit` gehärtet.
- **CI- & Sandbox-Kompatibilität (`test_optical_media.py`)**:
  - `ctypes.util.find_library` wird mit `patch()` gemockt, sodass die Testsuite auch in Umgebungen ohne `libdvdcss` oder optische Laufwerksbibliotheken fehlerfrei durchläuft.

## [1.12.5] — 2026-10-04

### Behoben
- **Die Oberfläche fror ein, sobald alle Jobs abgearbeitet waren**
  (Dominik: „der einfriert sobald die Jobs abgearbeitet sind")
  - **Ursache, am laufenden Verhalten gemessen statt im Code vermutet:**
    Genau an dieser Stelle — dem Ende der Warteschlangen-Verarbeitung —
    wird die Abschluss-Benachrichtigung verschickt. Deren D-Bus-Weg war
    **blockierend**: Die Oberfläche stand still, bis der Notification-Daemon
    antwortete. Gemessen mit einem Heartbeat-Timer am echten Code: **exakt
    dessen Antwortzeit** — ein hängender Daemon ergab 6 s Stillstand pro
    Queue-Durchlauf, im Extremfall bis zum D-Bus-Timeout.
  - **Es waren zwei blockierende Stellen, nicht eine.** Ein bloßes Umstellen
    des Aufrufs auf einen asynchronen (`asyncCall`) hätte nur die zweite
    behoben: **schon die Konstruktion** von `QDBusInterface` mit anschließendem
    `isValid()` löst eine synchrone, runde Introspektion aus und blockiert
    genauso (nachgewiesen: 6011 ms). Beide standen im gemessenen Weg.
  - **Behoben:** Die gesamte D-Bus-Arbeit läuft jetzt in einem eigenen
    Thread (`_NotifyWorker` + `_run_notify_async`). Der Aufrufer kehrt sofort
    zurück. Nach der Behebung gemessen: **51–56 ms** statt 6000 ms, in allen
    vier Fällen (langsamer Daemon, kein Daemon, fehlendes QtDBus-Modul,
    realer Aufruf).
  - **Zweiter Fehler, dabei gefunden und behoben:** `finished_failed` hat
    **null** Parameter, der Rückfall-Slot wurde aber direkt an
    `_notify_via_notify_send(title, body)` gehängt — Qt kann eine solche
    Verbindung nicht herstellen und **beendet den Prozess mit einem Fatal**.
    Jetzt verbindet ein parameterloser `_fallback()`, der seine Daten aus dem
    umschliessenden Scope holt.

### Prüfstand
- **Neuer Test `test_queue_freeze.py` (5 Prüfungen)**, mit **beidseitigem
  Mutationsnachweis** — ein Wächter, der nicht anschlägt, bewacht nichts:
  - **Mutation A** (ursprünglicher blockierender Aufruf wiederhergestellt):
    Test schlägt an, meldet **5001 ms**.
  - **Mutation B** (2-Parameter-Slot an ein 0-Parameter-Signal):
    Test reproduziert den **Prozessabbruch (Exit 134)**.
  - Ohne beide Fehler: **5/5 grün in 5,3 s**.
  - Erfasst werden außerdem: das Ende des Benachrichtigungs-Threads (sonst
    Fensterabbau mit Fehler) und dass der Rückfall die **richtigen Daten**
    weiterreicht.
- **`bash scripts/verify-all.sh`: 299 Tests grün**, dazu jeder der 17
  Testmodule einzeln im eigenen Prozess, `py_compile` und `manual_ui_check.py`.
  Laufzeit 81 s, Exit 0.
- **Wegwerf-Messungen** (`/tmp/opencode/`): Event-Loop-Lücken am Queue-Ende
  über einen 50-ms-Heartbeat, isolierte Thread-Tests, Fensterabbau während
  laufender Benachrichtigung.

### Selbstverschulden, offen dokumentiert
- **Der erste Wächter war blind.** Er maß die Blockade über einen
  Heartbeat-Timer und meldete „grün", obwohl der echte Fehler aktiv war:
  das Messbudget endete, bevor die blockierende Aktion abgeschlossen war,
  und die Lücke daher nie erfasst wurde. Drei Mutationsproben blieben
  zunächst ebenfalls grün. Erst die **direkte Messung der Aufrufzeit**
  (`_measure_call_time`) hat den Fehler sichtbar gemacht. Genau die
  Merkregel aus den V2-Audits: eine Pruefung, die ins Leere laufen kann,
  gilt als nicht geliefert.
- **Zwei Testfehler haben den Prozess abbrechen lassen** und waren keine
  Programmfehler: eine D-Bus-Attrappe, die ein `QObject` nachbildet (Qt
  zerstört solche beim Thread-Ende), und ein Wegwerfskript, das globale
  Attrappen über `close()` hinweg bestehen ließ. Beide Attrappen sind jetzt
  bewusst **keine** `QObject`-Erben.

### Nicht geprüft
- **Kein Hörtest am echten Desktop.** Der Freeze ist am Code gemessen, über
  die Event-Schleife — das ist der Oberflächen-Stillstand, den Dominik
  beschrieben hat, aber nicht am Bildschirm selbst gesehen.
- **Nicht auf anderen Distributionen** (nur Arch/CachyOS auf diesem Rechner).
- Ein 6-Sekunden-Hänger, der von einem hängenden Notification-Daemon
  **verursacht** wird, ist damit umgangen (kein Warten mehr). Der
  Notification-Daemon selbst wird dabei nicht behandelt.

## [1.12.4] — 2026-09-28

### Behoben
- **HEVC/H.265 ignorierte die eingestellte Bitrate — Ergebnisse immer über 300 MB
  (Dominik: „egal wie klein ich die Bitrate einstelle es ist immer über 300 MB groß,
  es scheint nicht zu funktionieren")**
  - **Ursache, an der Quelle nachgemessen statt vermutet:** Die Formatvorgabe
    `"HEVC / H.265 (MP4)"` in `presets.py` war die **einzige** Videoformat-Vorgabe mit
    leerer `video_bitrate` **und** gesetztem `crf: "23"`. Daraus folgte zweierlei:
    1. Beim Wechsel auf HEVC wurde die vom Benutzer gewählte Bitrate ersetzt
       (`video_bitrate='1M'` → `''`, Regler springt auf 23).
    2. Ohne Bitrate und mit CRF entscheidet `get_ffmpeg_args()` in der Ableitung auf
       **Qualitätssteuerung**. Dort ist der Regler **invertiert**: ein kleinerer Wert
       bedeutet bessere Qualität und damit eine **größere** Datei. Wer „die Bitrate
       kleiner stellt", macht das Ergebnis größer.
  - **Was nachgemessen wurde, um Fehlalarme auszuschließen:**
    - Der Argumentbauer ist korrekt: es entsteht `-c:v libx265 -b:v <Wert>`.
    - libx265 respektiert die Vorgabe auch — an echten, mit ffmpeg erzeugten Dateien
      gemessen: 8 Mbit/s auf 120 s ⇒ 114 MB, 2 Mbit/s ⇒ 28 MB.
    - Beide Oberflächen (Hauptfenster-Queue und Exportdialog) reichen den Reglerwert
      korrekt durch: nach 1,0 Mbps steht dort `-b:v 1M` bei ffmpeg.
  - **Behoben:** HEVC erhält `video_bitrate: "8M"`, `crf: ""` und ein ausdrückliches
    `encoding_mode: "vbr"` — wie H.264 (8M), VP9 (4M) und AV1 (4M). Ebenso die beiden
    NVENC-Vorgaben (HEVC und AV1). Nach dem Formatwechsel auf HEVC steht der Regler
    damit auf „Zielbitrate (Mbps)" statt auf „Qualitätsfaktor (CRF)".
  - **Ausdrückliche CRF-Wahl bleibt erhalten:** Wer „CRF (Qualitätsbasiert)" wählt,
    bekommt weiterhin die Qualitätsstufe — nur eben mit korrekt beschriftetem Regler.

### Prüfstand
- **Neuer Test `test_hevc_bitrate.py`** (4 Prüfungen) an den **echten** Vorgaben, nicht an
  einer Nachbildung. Er hält die Fehlerklasse fest: kein Format darf leere Zielbitrate
  bei gesetzter Qualitätsstufe haben. H.264, VP9, AV1, MOV und MKV setzen
  `encoding_mode` alle nicht und waren nie betroffen — deshalb prüft der Wächter nicht
  auf dessen Anwesenheit, sondern auf die Invariante, die wirklich gilt.
- **Mutationsnachweis:** HEVC zurück auf `crf: "23"` ⇒ 3 Fehlschläge; CRF und Bitrate
  gleichzeitig ⇒ 1 Fehlschlag. Eine dritte Probe (nur `encoding_mode` entfernt, Bitrate
  bleibt) bleibt grün — das ist korrekt, mit Bitrate und ohne CRF leitet der Code ohnehin
  auf `vbr` ab.
- **`bash scripts/verify-all.sh`: 588 Tests in 16 Modulen grün**, dazu `py_compile`,
  `unittest discover` und `manual_ui_check.py`.

### Unverändert
- Der Formatwechsel verwirft weiterhin eine gesetzte Bitrate (Vorgabe wird 8M, nicht die
  eigene Wahl). Das gilt für alle Formate gleich und ist Absicht („Vorgabenwechsel: alles,
  was nicht zur Vorgabe gehört, bleibt nicht stehen").
- Disc-Ripping, Blu-ray/DVD-Analyse, Untertitel und alle anderen Pfade wurden nicht
  angefasst.
