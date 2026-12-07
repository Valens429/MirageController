<p align="center">
  <img src="docs/cover.png" alt="Mirage Controller: let your Twitch chat control your PC" width="100%">
</p>

# Mirage Controller

**Let your Twitch chat control your PC.** Viewers type commands like `%paint` or `%hype`, and Mirage runs them on the streamer's machine: on-screen overlays, key presses, sounds, programs and more. Channel point redemptions can trigger commands too.

> Windows only. Chat commands start with `%`.

<p align="center">
  <a href="../../releases/latest"><b>⬇ Download for Windows</b></a>
</p>

## Features

- **Chat commands** — turn each command on or off, and set who can use it (everyone, subs & VIPs, mods, streamer only) and its cooldown.
- **Your own commands** — create commands that open a URL or program, or show a popup. With Advanced mode you can also run CMD or PowerShell.
- **Overlays** — a death/any-thing counter, a heart rate monitor, a hype bar and a virtual mascot your chat feeds and pets. They show on screen and can be captured in OBS.
- **Channel point rewards** — link a redemption to a command with a guided, step-by-step wizard.
- **Safety first** — dangerous commands are hidden behind Advanced mode and start turned off; blocklists filter risky words, symbols and links; quick profiles (Safe / Interactive / Chaos) set permissions for every command at once.
- **English & Spanish**, system tray support, optional always-on-top.

## Screenshots

| Commands | Overlays |
|---|---|
| ![Commands](docs/screenshots/commands.png) | ![Overlays](docs/screenshots/overlays.png) |

| Rewards | Reward wizard |
|---|---|
| ![Rewards](docs/screenshots/rewards.png) | ![Reward wizard](docs/screenshots/reward-wizard.png) |

| Settings | New command |
|---|---|
| ![Settings](docs/screenshots/settings.png) | ![Command editor](docs/screenshots/command-editor.png) |

## Getting started

### Option A — download the app

1. Grab `MirageController.exe` from the [Releases](../../releases) page.
2. Run it. Your settings are saved in a `mirage_config.json` file next to the `.exe`.

### Option B — run from source

Requires Python 3.10+ on Windows.

```
pip install -r requirements.txt
python main.py
```

### First steps

1. Click **Connect** on the Home screen and authorize Mirage in your browser (it only asks for chat permissions).
2. Turn on the commands you want in **Commands**.
3. Type a command in your chat, for example `%calc`.

## Commands

| Command | What it does |
|---|---|
| `%+1` / `%-1` | Add to / subtract from the Counter overlay |
| `%heart` | Alter the heart rate overlay (e.g. `%heart 999`) |
| `%hype` | Boost the hype bar. At 100% something epic happens |
| `%feed` / `%pet` | Feed / pet the mascot |
| `%paint` / `%calc` | Open Paint / Calculator |
| `%link` | Open a URL (filtered) |
| `%popup` | Show a popup alert |
| `%press` / `%type` | Press a physical key / type ghost text |
| `%mouse` / `%click` | Teleport the cursor / left click |

**Advanced mode** (Settings) unlocks the dangerous commands: `%scream`, `%volmax`, `%volmin`, `%taskkill`, `%altf4`, `%lock`, `%shutdown` (60 s countdown), `%abort`, `%cmd` and `%powershell`. They start turned off and ask for confirmation when you enable them.

## Channel point rewards

Open **Rewards** and click **Generate new**. The wizard walks you through it:

1. **Create the reward on Twitch** (Creator Dashboard → Channel Points → Rewards → Add new) and turn on *Require viewer to enter text* — without it Mirage can't detect the redemption. What the viewer types becomes the command's argument.
2. **Choose what it does** — pick an existing command or create a new one. By default the command only works via the redemption, so typing it in chat does nothing.
3. **Redeem it once** — Mirage detects it automatically (you need to be connected to Twitch), then click **Link**.

Commands set to *points only* have their on/off switch locked in the Commands tab, since they're controlled by the reward.

## Build the .exe

```
pip install pyinstaller
pyinstaller --noconsole --onefile --name MirageController --collect-data customtkinter --hidden-import pystray._win32 main.py
```

The result is in `dist/`.

## Project layout

```
main.py                      entry point
mirage/
  app.py                     MirageController (ties every module together)
  constants.py               version, paths and URLs
  i18n.py                    ES/EN texts
  config.py                  save/load config, profiles, import/export
  twitch.py                  OAuth and IRC chat
  protections.py             blocklists
  commands/
    registry.py              unified command lookup (built-in + custom)
    router.py                permissions, cooldowns and dispatch
    arsenal.py               the actions (%paint, %press, ...)
  ui/                        window, pages, dialogs, overlays, tray
```

## Español

Mirage Controller deja que el chat de Twitch controle tu PC: overlays, atajos, programas y más, con comandos que empiezan con `%`. La app está disponible en español (Ajustes → Idioma) y los canjes de puntos del canal se vinculan a comandos con un asistente paso a paso.

## Disclaimer

Mirage runs actions on your computer in response to chat. Only give permissions to people you trust, keep dangerous commands off unless you need them, and use the safety filters.
