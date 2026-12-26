[🇧🇷 Português](README.md) · 🇺🇸 English

# Pomar Terminal

The Mac Terminal: profiles, tabs, split pane and the usual shortcuts, with ⌃C left to the shell.

Part of **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, which brings the Mac way of working to any computer running Ubuntu 24.04, especially old Macs. Development happens in `pomar-os`; this repository is a copy synced on every release, for anyone who wants to study or reuse just this program. The interface is in Brazilian Portuguese (in Pomar OS this app is called **Terminal**).

![Terminal](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/terminal.webp)

## What it does

- A fork of QTerminal 1.4.0 (LXQt, GPL-2.0+), built during installation with Pomar's patches
- Mac profiles: Basic (follows light/dark), Pro, Homebrew, Ocean, Grass, Novel, Red Sands, Silver Aerogel, Man Page and Solid Colors
- Mac-style title: “user — process — 80×24”; the size shows in the middle of the window while resizing
- Mac-style tabs with a + button; the tab bar only shows with two tabs or more
- Terminal, Shell, Edit, View, Window and Help menus in the menu bar; Use Profile changes the tab's profile
- Settings (⌘,) with General and Profiles: default profile, profile for new windows and tabs, shell, colors, font, cursor and “When the shell exits”
- Dropping a file pastes its escaped path; right-click with Copy, Paste, Open man Page and Search with Google
- Files' “Open Terminal” and the “New Terminal at Folder” services; it is the system's default terminal

## Shortcuts

| Shortcut | What it does |
|---|---|
| ⌘N / ⌘T | new window / new tab |
| ⌘W / ⇧⌘W | close tab / window |
| ⌘D / ⇧⌘D | split pane / close split pane |
| ⌘K | clear to start |
| ⌘C / ⌘V | copy / paste |
| ⌃C | interrupt (goes to the shell) |
| ⌘F / ⌘G | find / find next |
| ⌘+ / ⌘− / ⌘0 | bigger / smaller / default font |
| ⇧⌘[ / ⇧⌘] | previous / next tab |
| ⌘1 … ⌘9 | go to tab |
| ⌘, | settings |

## Use

The easiest way is to install the whole of Pomar OS: see the [install guide](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALL.en.md).

To study or run just this program on Ubuntu 24.04 with KDE Plasma 5, the code is in `src/` (with `src/comum/`, the library shared by the apps). Dependencies for each app are listed in step `75-macos.sh` of pomar-os.

The names shown on screen come from the brand package (`src/comum/marca.py`).

## Tests

The `teste_*.py` files run headless (`QT_QPA_PLATFORM=offscreen`) with fake data and services.

## License and authors

GPL-3.0. Created by **Alan Grossi** and **Claude** (Anthropic), 2026.

