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
- **Web panel (new)** — one button gives your chat a web page with every command they can use and live cooldowns. Runs entirely on your PC, no server or account needed. Optional shared terminal and file explorer for VM events.
- **English & Spanish**, system tray support, optional always-on-top.

## Web panel

Press **Start panel** on the *Web panel* screen and Mirage:

1. Starts a small web server that only listens on your PC (`127.0.0.1`).
2. Publishes it through a [Cloudflare quick tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/) (`cloudflared`, no account). The PC only opens an **outgoing** connection: no ports are opened and viewers never see your IP, only a random `https://….trycloudflare.com` link that changes every time.
3. Posts the link in chat (optional). Viewers can also type `%panel` to get it.

Viewers prove who they are by typing the code the page shows in your chat (`%web ABC123`). From then on the web uses the same roles, cooldowns and channel-point rules as the chat. You can add an optional password, and dangerous commands stay hidden unless you allow them.

If `cloudflared` isn't installed, the app offers to download the official executable from Cloudflare's GitHub into `bin/`, with a progress bar.

| What viewers see | Typing a command's text |
|---|---|
| ![Viewer commands](docs/screenshots/web-viewer-commands.png) | ![Command input](docs/screenshots/web-viewer-input.png) |

The viewer page comes in English and Spanish, commands that need text open a small form with a preview of what will be sent, and overlay commands only show up while that overlay is on.

![Web panel screen in the app](docs/screenshots/web-panel-app.png)

### Web terminal (optional, off by default)

For streams where chat controls a **virtual machine**, the panel can expose a shared PowerShell or CMD terminal. It's built to be hard to turn on by accident:

- You have to type a confirmation word, and it never turns back on by itself when the app restarts.
- You choose who can use it: tick any mix of **Mods, VIPs, Subs or Everyone**, plus a list of usernames (you can always use it). Then set the per-user cooldown and a time limit for each command.
- *List* mode only allows commands that start with an allowed word; the protection blocklists apply too.
- Every command is logged with the username that sent it. A red banner stays visible while it's on, and **Emergency stop** cuts the terminal and the tunnel at once.

> ⚠️ Anyone with terminal access runs real commands on that machine and can find its public IP (e.g. with `curl`). Only use it on a VM or a throwaway PC, ideally behind a VPN.

![Web terminal](docs/screenshots/web-viewer-terminal.png)

### Web files (optional, off by default)

A visual file explorer for the same kind of event: viewers browse folders, preview text, images, video and audio, and — depending on what you allow — download, upload (drag & drop with progress bars), create folders, **run files** (`.exe`, `.bat`, or anything with its default program) and **delete**.

| Viewer side | Your side: who and what |
|---|---|
| ![Web files](docs/screenshots/web-viewer-files.png) | ![Web files settings](docs/screenshots/web-files-app.png) |

- **Advanced options** choose exactly what viewers can do: view contents, download, run, create folders, upload, delete. Run and delete start off and ask for confirmation. Buttons a viewer isn't allowed to use don't show up on their page, and the server rejects them anyway.
- Same safeguards as the terminal: confirmation word, never restored on restart, who can use it (any mix of groups plus a user list), red banner, everything logged with the username.
- Deletes are permanent (no recycle bin), but nobody can delete a whole drive or the shared folder itself.
- Share the **whole PC** or **one folder**; in folder mode nobody can step outside it.
- Uploads never overwrite (a duplicate becomes `name (1).ext`) and have a size limit. Uploaded HTML/SVG files are served sandboxed so they can't run scripts in the panel.

> ⚠️ Viewers can see personal files, your Windows username in paths, upload malware and run it. VM only.

### Performance and safety notes

- The page polls quickly while it's on screen, slows down in a background tab and backs off when the connection fails, so a big chat doesn't flood the tunnel.
- The local server caps simultaneous connections, drops connections that send nothing (slowloris), and each viewer gets at most 4 downloads and 2 uploads at a time. Files are streamed in chunks, never loaded whole into memory.
- The terminal keeps the last 600 lines and sends at most 200 per request; huge or binary output is cut instead of filling memory.
- Requests are only accepted for the tunnel's host or the PC itself (DNS-rebinding protection). Sessions travel in a header, the password is compared in constant time, logins are rate limited, and uploaded HTML/SVG is served sandboxed.
- Chat roles are read from Twitch's tags by exact name (badges, `mod`, `subscriber`, `vip`), so text a viewer controls can't fake a role. The Twitch login checks a random `state` value.
- `%link` and custom "open URL" commands only open `http(s)` links; a custom command can't let chat pick which program to open.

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
pyinstaller --noconsole --onefile --name MirageController --collect-data customtkinter --hidden-import pystray._win32 --icon assets/mirage.ico --add-data "assets;assets" main.py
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
  web/
    server.py                local web server, chat verification, sessions
    tunnel.py                Cloudflare quick tunnel (cloudflared)
    terminal.py              optional shared terminal
    files.py                 optional file explorer
    panel_page.py            the page viewers see (single file, no external resources)
  ui/                        window, pages, dialogs, overlays, tray
```

## Español

Mirage Controller deja que el chat de Twitch controle tu PC: overlays, atajos, programas y más, con comandos que empiezan con `%`. La app está disponible en español (Ajustes → Idioma) y los canjes de puntos del canal se vinculan a comandos con un asistente paso a paso.

**Panel web:** con un botón, tu chat recibe un link a una página con los comandos que puede usar y sus cooldowns en vivo. Todo corre en tu PC, sale por un túnel de Cloudflare sin abrir puertos y tu IP queda oculta. Los viewers se verifican escribiendo un código en el chat (`%web ABC123`). La terminal y los archivos web son opcionales, vienen apagados y están pensados para máquinas virtuales: elegís qué grupos pueden usarlos (mods, VIPs, subs, todos o una lista, combinables) y, en *Opciones avanzadas*, si pueden ver, descargar, ejecutar `.exe`, crear carpetas, subir o borrar.

## Disclaimer

Mirage runs actions on your computer in response to chat. Only give permissions to people you trust, keep dangerous commands off unless you need them, and use the safety filters.
