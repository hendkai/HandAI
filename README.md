# HandAI

[![CI](https://github.com/hendkai/HandAI/actions/workflows/ci.yml/badge.svg)](https://github.com/hendkai/HandAI/actions/workflows/ci.yml)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/license-PolyForm%20Noncommercial-blue)](LICENSE)
[![Target: RG35xxSP](https://img.shields.io/badge/target-RG35xxSP-00d7ff)](handai-os/README.md)

> **Lizenz:** Öffentlich einsehbar und für nicht-kommerzielle Nutzung,
> Änderung und Weitergabe freigegeben unter der
> [PolyForm Noncommercial License 1.0.0](LICENSE). Kommerzielle Nutzung ist
> nicht gestattet. Das Projekt ist daher „source available“, nicht OSI Open Source.

Eine **eigene Linux-Distro + Cockpit** für Retro-Handhelds (RG35xxSP & andere
Allwinner-H700-Geräte), die das Gerät zur **gamepad-bedienbaren Fernbedienung für
AI-Coding-Agents** macht: `claude`, `codex`, `codex-remote`, `hermes`, `opencode`, `openclaw`, …

Du wählst pro Sitzung **Provider × Modus × Arbeitsverzeichnis** und kannst **mitten im
Betrieb** Provider *und* Modus wechseln — der vorherige Agent läuft dabei weiter.

Der Handheld ist dabei primär das **mobile Eingabe- und Kontrollgerät**: Du promptest
vom Sofa per Gamepad, Bildschirmtastatur oder gekoppeltem Handy. Claude, Codex,
Hermes oder OpenCode führen die Arbeit per SSH auf der gewählten Devbox bzw.
Cloud-Sandbox aus. Lokale Ausführung bleibt als Option erhalten.

- **Lokal** = die Agent-CLI läuft auf dem Handheld und spricht die Cloud-API des
  Providers an (kein lokales Modell — 1 GB RAM gibt das nicht her).
- **Remote** = SSH auf eine Devbox / Cloud-Sandbox, die den Agenten fährt. Ideal für
  `hermes` und `codex-remote`. Die Sitzung überlebt Detach/Standby des Handhelds.

## HandAI auf dem RG35xxSP

| Reale Aufnahme vom Handheld | Ausgeliefertes HandAI-Boot-Artwork |
|---|---|
| [![HandAI-Sitzungsdiagnose auf einem RG35xxSP](docs/images/handai-rg35xxsp-session.jpg)](docs/images/handai-rg35xxsp-session.jpg) | [![HandAI-Bootscreen](docs/images/handai-boot-screen.png)](docs/images/handai-boot-screen.png) |
| Echte Hardware-Aufnahme während einer Sitzungsdiagnose | Boot-Grafik des aktuellen RG35xxSP-Images |

Die Oberfläche läuft nativ mit 640×480 Pixeln und ist vollständig mit Steuerkreuz,
`A` und `B` bedienbar. Weitere unveränderte Geräteaufnahmen sind willkommen; bitte
keine Zugangsdaten, Tokens oder privaten Repository-Namen mitfotografieren.

## Was bereits funktioniert

- Nur einsatzbereite lokale oder konfigurierte Remote-Agenten erscheinen unter
  **New Session**; installierte Agenten werden als **Installed** markiert.
- HandAI erkennt erreichbare Rechner, dort installierte Agenten und Git-Projekte.
  Workspaces erscheinen als Projektnamen statt als einzutippende Pfade.
- Tailscale, SSH, Hermes und OpenClaw besitzen geführte Kopplungs- und
  Verbindungsabläufe sowie einen sichtbaren Remote-Status.
- Die temporäre Phone Keyboard-Weboberfläche überträgt lange OAuth-Codes, Tokens
  und Prompts, ohne sie mühsam am Handheld einzutippen.
- Lokale Whisper-Transkription und die abgesicherte Codex-Sprachsteuerung laden
  kein Mikrofon-Audio zu einem KI-Anbieter hoch.

## Warum das so gebaut ist
Zwei Ideen tragen alles (Details in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)):
1. **Datengetrieben** — Provider und Modi sind reine JSON-Einträge. Neuen Agenten
   ergänzen = Config editieren, kein Code.
2. **tmux-Persistenz** — jede Sitzung ist `tmux new-session -A -s …`. Wechsel =
   „andere Session attachen", verlustfrei. Remote-Sessions leben auf dem tmux-Server
   des Remote-Hosts und laufen weiter, auch wenn das Handheld weg ist.

## Projektstruktur
```
handai/                Core (stdlib-only Python) + curses-Referenz-UI
  config.py            Provider/Modi/recent aus JSON
  providers.py         Provider/Mode-Modelle (datengetrieben)
  secrets.py           Token-Store (0600)
  router.py            (provider,mode,workdir) → persistentes tmux/ssh-Target
  tmux.py              Session-Inventar lokal + je Remote-Host
  network.py           WLAN-Steuerung (wpa_cli) fürs Netzwerk-Menü
  remote.py            SSH-Key-Kopplung, Diagnose und sichere Token-Provisionierung
  devices.py           persistente SSH-, OpenClaw- und Hermes-Remoteziele
  hermes_remote.py     Terminal-Client für die offizielle Hermes Sessions API
  skills.py            zentraler Skills-Hub: Install aus dem Internet + Tool-Adapter
  audio.py             Mikrofone, Bluetooth HFP und lokale whisper.cpp-Transkription
  music.py             CC0-Chiptune-Auswahl, Loop-Player und automatische Provider-Themes
  osk.py               On-Screen-Keyboard (nur d-pad + A/B)
  pixelgui.py          SDL2-Pixel-Art-GUI (640x480, Gamepad + Bildschirmtastatur)
  cockpit.py           curses-Fallback: New session · Sessions · Providers · Skills · Network · Settings
config/handai.example.json   Beispiel mit allen genannten Providern
handai-os/             Buildroot external tree → bootfähiges Image (siehe handai-os/README.md)
tests/                 Testsuite (python -m unittest discover -s tests)
dev/                   Offline-Fake-Provider-Harness (make demo) — Test ohne Accounts
docs/ARCHITECTURE.md   Aufbau & Designentscheidungen
docs/DISTRO.md         Eigene Distro: Buildroot + H700-Bootchain + Boot→Cockpit
docs/TESTING.md        Testen ohne Hardware: Host · QEMU aarch64 · Gerät
docs/PROVIDERS.md      Provider hinzufügen, Auth, Remote-Token-Bereitstellung
docs/SKILLS.md         Zentraler Skills-Hub: Install aus dem Internet, Tool-Adapter
docs/PHONE_KEYBOARD.md Tailscale-Login + sichere Handy-Tastatur per QR-Pairing
docs/VOICE_INPUT.md    Mikrofon-, Bluetooth- und Sprachmodell-Einrichtung
docs/CHIPTUNE_ALBUM.md Kuratierte Menue- und Provider-Soundtrack-Auswahl
docs/UPDATES.md        GitHub-Updates, Prüfsummen, Rollback und Grenzen
```

## Steuerung — alles mit den Handheld-Tasten?
- **Cockpit-Navigation: ja, vollständig.** Jedes Menü ist d-pad + A/B, jede Texteingabe
  (Token, Pfad, WLAN-Passwort, Skill-Quelle) läuft über das On-Screen-Keyboard —
  ebenfalls nur d-pad + A/B. Kein physisches Keyboard nötig.
- **Tippen *an den Agenten*: gelöst.** In einer laufenden Sitzung bist du in der TUI
  von `claude`/`codex` (in tmux). Ein **Compose-Button** (tmux `display-popup`, per
  Default auf F2, in [tmux.conf](handai-os/board/rg35xxsp/rootfs-overlay/etc/handai/tmux.conf))
  blendet das On-Screen-Keyboard ein; der komponierte Text geht per `tmux send-keys` in
  die Session. Damit ist der ganze Loop — navigieren *und* tippen — tastenbedienbar.
  Live gegen eine echte tmux-Session getestet. (Eine BT-Tastatur geht natürlich auch.)

## Testen ohne Hardware
Drei Ebenen, nur die oberste braucht das Gerät (Details in [docs/TESTING.md](docs/TESTING.md)):
```bash
make test    # Ebene 1: Kernlogik und lokale Integrationen
make demo    # Ebene 1: Cockpit-Flow offline mit Fake-Providern (keine Accounts)
# Ebene 2: ganzes Userland in QEMU aarch64 (mainline-Kernel, keine Vendor-Blobs):
#   make BR2_EXTERNAL=…/handai-os qemu_aarch64_handai_defconfig && make -j"$(nproc)"
#   handai-os/board/qemu/run-qemu.sh output/images
```

## Jetzt ausprobieren (auf einem Linux/macOS-Rechner oder Termux)
Der Core ist überall lauffähig — man braucht kein Handheld zum Entwickeln.

```bash
# Config validieren + Provider/Modi anzeigen (braucht kein curses)
HANDAI_CONFIG=config/handai.example.json python3 -m handai --check
```

```bash
# Cockpit starten (braucht curses + tmux; nicht auf Windows-Konsole)
mkdir -p ~/.config/handai && cp config/handai.example.json ~/.config/handai/handai.json
python3 -m handai
```

Die SDL2-Pixel-GUI wird automatisch gewählt, wenn SDL2 verfügbar ist. Für die
Entwicklung lassen sich die Frontends explizit wählen: `python3 -m handai --ui pixel`
oder `python3 -m handai --ui text`. `HANDAI_FULLSCREEN=0` öffnet die Pixel-GUI
als 640×480-Fenster.

Unter Windows bringt das Dev-Wheel von pygame die benötigte SDL2-DLL mit; die
GUI bindet sie direkt und importiert pygame nicht:

```powershell
python -m pip install -r requirements-dev.txt
$env:HANDAI_FULLSCREEN="0"
$env:HANDAI_CONFIG="config/handai.example.json"
$env:HANDAI_CLOUD_HOST="cloud@sandbox"
python -m handai --ui pixel
```

> Windows-Dev-Box: `--check` und die Router-Logik laufen; die curses-TUI braucht
> Linux/macOS/WSL/Termux (Gerät und Zielumgebung sind ohnehin Linux/ARM).

## Aktueller Stand
- ✅ **Core** (stdlib-only): Config, Provider/Modi, Router (local+ssh, tmux-persistent),
  Session-Inventar, Secret-Store, WLAN, sichere Remote-Token-Provisionierung,
  On-Screen-Keyboard, lokale Spracheingabe und Hardware-Abnahmebericht.

- **Provider-Homes**: Claude, Codex/Codex Remote, Hermes, OpenCode und OpenClaw
  öffnen nach der Auswahl einen vollflächigen Pixel-Logo-Hub. Dort liegen neue
  Session, OAuth/Account, Remote-Ziele, Verbindungstest, Skills, Sessions und Info
  gebündelt im jeweiligen Provider-Stil.
- ✅ **Remote-first Cockpit**, voll d-pad-navigierbar: New session · Sessions (attach/kill) ·
  Providers/Login (getrennte Local-/Remote-Bereiche, native OAuth-QR-Flows) · Network · Settings.
- ✅ **Distro-Quelle fertig**: Buildroot external tree unter `handai-os/` — drei
  defconfigs (full / **remote** / qemu), handai-Paket, Init (Boot→Cockpit, kein getty,
  Exec-Bit-Fix, `/data`-Mount), WLAN-Bringup + Preflight, Agent-Installer, SD-Layout,
  QEMU-Target. `make BR2_EXTERNAL=…/handai-os rg35xxsp_handai_remote_defconfig && make`.
- ✅ **Reproduzierbarer Hardware-Unterbau**: `make firmware` lädt das offizielle
  KNULLI-RG35xxSP-Image, prüft dessen festgeschriebenen SHA-256-Hash und verwendet
  dessen erprobtes GPT-/Kernel-/Initramfs-Layout ausschließlich als lokale Vorlage.
  Der Imagebau ersetzt darin das Root-System durch HandAI und formatiert die
  persistente Datenpartition neu; das große Firmware-Template wird nie committed.
- ✅ **Eigener offener Bootloader als Testziel**: HandAI baut ein eigenes,
  gebrandetes mainline SPL/U-Boot 2025.10 samt Trusted Firmware-A und Bootskript.
  Das Ergebnis liegt bewusst als `UNTESTED-DO-NOT-FLASH` getrennt vom stabilen
  Image. Es ist bis zu einem erfolgreichen UART-Kaltstarttest kein normales
  Update und darf nicht versehentlich auf die produktive SD-Karte gelangen.
- ✅ **Nachvollziehbarer Bootfortschritt**: Ein segmentierter Pixelbalken zeigt
  die real erreichten Phasen Bootloader, Kernel, Dateisystem, Treiber, Netzwerk
  und GUI. Bei einem Fehler bleibt die betroffene Phase auf dem Display stehen.
- ✅ **SD-lesbare Frühstartdiagnose**: `handai-debug.log` liegt direkt auf der
  FAT-Bootpartition und sammelt Bootphase, Uptime, Kernel-Commandline, Boardmodell,
  `dmesg` sowie Mali-/GUI-Status. Fehlt ein `RUNTIME`-Eintrag, wurde HandAI-
  Userspace nachweislich nicht erreicht.
- ✅ **SDL2/DRM-Pixel-Art-Frontend**: natives 640×480-Dashboard, Bitmap-Schrift,
  Gamepad-Navigation, Bildschirmtastatur und zehn dauerhaft wählbare Farb-Skins;
  curses bleibt als serieller/QEMU-Fallback.
- ✅ **Tailscale + Phone Keyboard**: Tailscale-Login per QR-Code und temporär
  gekoppelte Handy-Webtastatur für lokale wie entfernte tmux-Sessions.
- ✅ **Voice Input**: USB-/ALSA-Mikrofone und Bluetooth-Headsets mit HFP/HSP,
  Push-to-talk, lokale mehrsprachige whisper.cpp-Transkription und Versand des
  editierbaren Textes an lokale oder entfernte Agent-Sessions. Kein Audio-Upload
  und kein API-Key erforderlich; Details in [docs/VOICE_INPUT.md](docs/VOICE_INPUT.md).
- ✅ **Codex Voice Control**: Das lokale Whisper-Modell transkribiert einen
  Handheld-Befehl; eine bereits angemeldete Codex-Session wählt ausschließlich
  aus HandAIs fester Aktionsliste. Beliebige Shell-Befehle sind ausgeschlossen,
  Herunterfahren benötigt weiterhin eine Bestätigung am Gerät.
- ✅ **Kuratiertes CC0-Chiptune-Album**: sechs offline mitgelieferte, vollständige Tracks mit
  Hauptmenü-Theme und eigenen Themes für Claude, Codex, Hermes, OpenCode und
  OpenClaw; Lautstärke, An/Aus und Trackwahl liegen in den Settings.
- ✅ **Gamepad-Skillkatalog**: Top/Most-downloaded, Trending und Hot von skills.sh
  durchsuchen und installieren, ohne eine Repository-Adresse eintippen zu müssen.
- ✅ **Remote-Geräte-Assistent**: SSH-Rechner mit Key-Pairing und Diagnose sowie
  direkte OpenClaw-WebSocket- und Hermes-Sessions-API-Ziele persistent verwalten.
- ✅ **Intelligente Remote-/Projekt-Erkennung**: erreichbare Ziele, installierte
  Agenten, vorhandene Login-Marker und Git-Workspaces werden parallel erkannt.
  Projekte erscheinen nur mit ihrem Namen in einem D-Pad-Menü; der zuletzt
  verwendete Workspace steht beim nächsten Start als **Continue** ganz oben.
- ✅ **Geführter Erststart + Sicherheit**: WLAN, Tailscale, Remoteziel und OAuth;
  optional PIN-verschlüsselter Credential-Store und einmalige QR-Handy-Kopplung.
- ✅ **Updates ohne erneutes Flashen**: **Settings → Software Update** lädt das
  fertige Paket aus dem rollenden GitHub-Release, prüft Größe und SHA-256 und
  aktiviert es atomar auf der Datenpartition. Die vorige Version bleibt für
  Rollback und automatischen Startfehler-Fallback erhalten. Kernel, Bootloader
  und Partitionslayout benötigen weiterhin ein vollständiges Image.

## Provider-CLI-Flags
Die `command`/`oauth_profiles` in der Config sind gegen aktuelle CLI-Hilfen und
Herstellerdokumentation geprüfte Defaults. Bei einem späteren CLI-Upgrade werden
sie rein datengetrieben angepasst. Siehe [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Musik und Credits

Der komplette Offline-Soundtrack stammt von **Zane Little Music (Zane Little)**.
Vielen Dank für die sechs unter
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/)
veröffentlichten Stücke:

- Flowerbed Fields
- Apple Cider
- Pixel Sprinter
- The Cool Factor
- Heroic Loop
- Void Estate

Zane und seine Musik:

- [Offizielle Website](https://zanelittle.com/)
- [OpenGameArt-Profil](https://opengameart.org/users/zane-little-music)
- [Ko-fi – Musik unterstützen](https://ko-fi.com/zanelittle)
- [SoundCloud](https://soundcloud.com/zane-little)

Die unveränderten Quellseiten jedes Titels, Dateizuordnung und
Konvertierungsdetails stehen in
[handai/assets/music/SOURCE.md](handai/assets/music/SOURCE.md). Eine kompakte
Albumübersicht enthält [docs/CHIPTUNE_ALBUM.md](docs/CHIPTUNE_ALBUM.md).
Die CC0-Musik bleibt unabhängig von der PolyForm-Lizenz des HandAI-Quellcodes
unter ihrer jeweiligen CC0-Freigabe.
