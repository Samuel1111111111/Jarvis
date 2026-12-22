<div align="center">

# JARVIS

### An Iron Man–style voice assistant for Windows, Mac, Linux and Android. In English, Spanish and Catalan.

You talk to it and it does things on your PC: it browses websites with your accounts signed in, uses your
programs, manages your files, reminds you of things, plays your music… With your Claude or ChatGPT plan, or
**completely free**.

[![Download for Windows](https://img.shields.io/badge/Windows-Jarvis--Instalador.exe-2ea7ff?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe)
[![Download for Mac](https://img.shields.io/badge/Mac-Jarvis--Mac.dmg-2ea7ff?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg)
[![Download for Ubuntu](https://img.shields.io/badge/Ubuntu-Jarvis--Ubuntu.deb-2ea7ff?style=for-the-badge&logo=ubuntu&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb)
[![Download for Fedora](https://img.shields.io/badge/Fedora-Jarvis--Fedora.rpm-2ea7ff?style=for-the-badge&logo=fedora&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm)
[![Download for Android](https://img.shields.io/badge/Android-Jarvis--Android.apk-2ea7ff?style=for-the-badge&logo=android&logoColor=white)](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk)

[![Latest version](https://img.shields.io/github/v/release/Samuel1111111111/Jarvis?label=version)](NOVEDADES.md)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**[Español](README.md) · [Català](README.md#en-català) · [Install](#install)**

![Jarvis waiting for a command](docs/captura.png)

</div>

> “Jarvis, open Chrome and check what homework I have on Moodle”
> “Jarvis, remind me in 10 minutes to take out the pizza”
> “Jarvis, play music by Queen”
> “Jarvis, what's the weather like tomorrow in London?”
> “Jarvis, dictate” … and it types what you say in Word, email or WhatsApp

| | |
|---|---|
| **It acts, not just talks** | Uses your Chrome with your accounts signed in, any program (it sees the screen and uses the mouse and keyboard) and your files. |
| **Free if you want** | Groq, Gemini or Ollama, and it can hear and speak on your PC. With Claude or ChatGPT it uses your plan, at no extra cost. |
| **Spends as little as possible** | The time, reminders, the weather, your music, Wikipedia, shutting down the PC… without any AI. Everything else, with the right-sized model. |
| **Free dictation** | “Jarvis, dictate” and whatever you say is typed into any program, with punctuation. No AI. |
| **Three languages** | English, Spanish and Catalan (Spanish and Catalan can be used at the same time). |
| **On your system** | Windows (an `.exe` wizard), Mac (`.dmg`), Ubuntu (`.deb`) and Fedora (`.rpm`). Python included. |
| **And on your phone** | The Android app uses your PC's AI over your home Wi-Fi (encrypted), or Groq/Gemini for free. |
| **Careful** | It asks before anything that can't be undone, and the AI can't open your keys or passwords. |

## Switching it to English

- **Windows**: if Windows is in English, the installer is in English and Jarvis starts in English.
- **Mac and Linux**: if your computer is in English, Jarvis starts in English the first time.
- **Any time**: open *Settings* (the gear) → **“Idioma en el que le hablas” / “Language you speak to it in”** →
  **English** → *Save*. The whole window switches to English, it understands you in English and answers with a
  British voice (Microsoft's “Ryan”).
- **Android**: if your phone is in English, the app starts in English. Otherwise: ⚙ → *Idioma y voz* → **English**.

## What it does

- Works with the AI you prefer, **paid** (your Claude or ChatGPT plan) or **free** (Groq, Gemini or Ollama).
- With any of them it can:
  - **use Chrome**: visit websites with your session signed in (Moodle, Gmail…), read, click and fill things in;
  - **use your whole PC**: look at the screen and move the mouse and keyboard in any program;
  - **manage your files**: find, read (PDF, Word…), create folders, move and rename;
  - **search the web** and read pages.
- **Answers out loud** with a natural voice: free Microsoft voices, ElevenLabs, or Jarvis's own voice generated
  on your PC (Windows, best with an NVIDIA card).
- **Spends just what's needed**: simple things run without AI; easy questions can go to a free AI on your PC;
  with your Claude or ChatGPT plan, simple things use a lighter model and hard ones the one you chose. If your
  plan runs out, it can carry on with a free AI.
- **Remembers** what you ask it to (“Jarvis, remember that my brother is called Leo”).
- **Routines**: several steps with one phrase (“Jarvis, class mode”), and routines that run on their own at a
  time of day.

## Install

### Windows (10 and 11)

1. Download **[Jarvis-Instalador.exe](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Instalador.exe)**.
2. Open it and follow the wizard. It asks **what you want to do**: use your paid plan (Claude or ChatGPT), mixed
   (your plan plus a free AI on your PC for easy things), all free, or pick the AI from a list. It installs
   only what's needed, **Python included**, without admin rights.

**“Windows protected your PC”**: the installer isn't signed (that costs money every year), so Windows warns the
first time. Click **More info → Run anyway**. All the code is here, and GitHub builds the `.exe` from it.

### Mac (macOS 11 or newer)

1. Download **[Jarvis-Mac.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac.dmg)** for Apple Silicon (M1, M2…) or
   **[Jarvis-Mac-Intel.dmg](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Mac-Intel.dmg)** for Intel Macs.
2. Open it and drag **Jarvis** to **Applications**.
3. **The first time**, macOS says it can't check the app (it isn't signed by Apple). Go to *System Settings →
   Privacy & Security*, scroll down and click **Open Anyway**.
4. Grant the permissions it asks for: **Microphone**, **Accessibility** and **Screen Recording** (to use the mouse,
   keyboard and screen, and for dictation), and **Input Monitoring** (for the hotkeys).

### Linux: Ubuntu and Fedora

- **Ubuntu** (and Debian, Mint, Pop!_OS…): **[Jarvis-Ubuntu.deb](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Ubuntu.deb)** —
  double-click it, or `sudo apt install ./Jarvis-Ubuntu.deb`
- **Fedora**: **[Jarvis-Fedora.rpm](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Fedora.rpm)** —
  double-click it, or `sudo dnf install ./Jarvis-Fedora.rpm`

On **Wayland**, programs aren't allowed to move the mouse or press keys in other windows. Jarvis hears you, talks,
opens things and uses Chrome anyway, but for full PC control, dictation and hotkeys choose **“Ubuntu on Xorg”**
on the login screen.

### Android (8 or newer)

Download **[Jarvis-Android.apk](https://github.com/Samuel1111111111/Jarvis/releases/latest/download/Jarvis-Android.apk)**
on your phone and open it (allow “install unknown apps” for your browser, just for this one).

### On every system

On Mac and Linux, open *Settings → Programs Jarvis uses* the first time: from there you install Claude Code,
Codex or Ollama with one button and connect them to your account. Free keys (Groq, Gemini) go in *Settings*.

## Which AI to choose

| | |
|---|---|
| **Claude** (Pro or Max plan) | The best at using Chrome and your PC. Uses your subscription through Claude Code: no API key, nothing extra to pay. |
| **ChatGPT** (Plus, Pro, Business…) | Uses your subscription through Codex. Also with an OpenAI API key (pay per use). |
| **Groq** (free) | Fast and smart, with a generous free daily quota. Free key at console.groq.com. |
| **Gemini** (free) | Free Google AI Studio key, with fewer requests a day. |
| **Ollama** (free, on your PC) | No limits and private. Better with a graphics card (8 GB: `qwen3:8b`). |

## Using it

Say **“Jarvis”** and what you need, or press **Ctrl + Alt + J** and just say the command. You can also type in
its window.

### Without spending any AI

- **Time and date**: “what time is it?”, “what's the date today?”
- **Reminders and timers**: “remind me in 10 minutes to take out the pizza”, “remind me tomorrow at 9:30 am to
  hand in the essay”, “set a timer for 5 minutes”, “what reminders do I have?”, “cancel the reminders”
- **Weather**: “what's the weather like?”, “will it rain tomorrow in London?”
- **Morning briefing**: “good morning” or “briefing” (time, weather, reminders and headlines)
- **Music**: “play my music”, “play music by Queen”, “pause”, “next song”
- **Volume**: “turn it up”, “turn the volume down”, “mute”
- **Notes**: “take a note: buy bread”, “read my notes”
- **Wikipedia**: “who is Ada Lovelace?”, “what is a black hole?”
- **The PC**: “open Spotify”, “take a screenshot”, “lock the computer”, “shut down the computer” (it asks first)
- **What it spent**: “how much did you spend?”

### Dictation

Say **“Jarvis, dictate”** (or press **Ctrl + Alt + D**) and everything you say is typed wherever your cursor is.
Say “comma”, “period”, “question mark”, “new line”, “new paragraph”, “open quote”… and they become punctuation.
“Scratch that” deletes the last bit. Finish with **“end dictation”**, or say “Jarvis” and another command.

### Stopping it

Say “Jarvis, stop” (or “shut up”, “enough”) while it talks or works, or press the Stop button.

## Jarvis on your phone

The Android app does phone things by itself, without AI: “say Darío is a pain”, “say hello to Anna”, “set an alarm for 7:30 am”, “set a timer for 10
minutes”, “call mum”, “send a WhatsApp to Pablo saying I'm running late”, “play Queen on Spotify”, “turn on the
flashlight”, “open the camera”, “next song”, “what's 25 times 4”, “flip a coin”, “take me to Girona”. For everything else it asks your PC's Jarvis over your home Wi-Fi (on the PC:
*Settings → Jarvis on your phone*, then type the code in the app), or Groq/Gemini for free when you're out.

**It updates in place, without deleting the app or your settings.** Tap the notice at the top; the first time, Android
asks you to allow it (“Allow from this source”). From Android 12 on, later versions install themselves when you leave
the app; on older ones, you confirm with one tap. You can also say “update yourself”.

## Privacy

Your keys stay on your computer (`claves.json`) and never go to GitHub. The AI can't open files that hold keys or
passwords. With Whisper and Ollama, your voice and your questions never leave your PC. The phone and the PC talk
only over your network, encrypted and signed with the pairing code.

## Helping

Bug reports, ideas and pull requests are welcome, in English or Spanish:
[open an issue](https://github.com/Samuel1111111111/Jarvis/issues). Beta testers on Mac and Android especially
welcome.

## License

MIT. You can use it, change it and share it. Details on the word lists and models in [README.md](README.md#licencia).
