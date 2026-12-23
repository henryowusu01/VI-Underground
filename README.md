# VI Underground

A dark-mode desktop audio player and live spectrum visualizer built with **Python**, **Flet**, and **mutagen**. Designed with an obsidian, electric crimson, and neon cyan theme, VI Underground scans local audio libraries, filters tracks by vibe or search query, and animates a real-time equalizer with three switchable visualizer modes.

![VI Underground Demo](<img width="1916" height="862" alt="X" src="https://github.com/user-attachments/assets/08106522-1b6c-4d24-b216-3f3ec2ba6948" />
)
*(Tip: Replace `assets/demo.gif` with a quick screenshot or screen recording captured with `Win + Shift + S` on Windows 11.)*

---

## Features

- **Local Library Scanner:** Recursively scans folders for `.mp3`, `.wav`, `.ogg`, and `.flac` files and extracts title, artist, and duration metadata via `mutagen`.
- **Live Spectrum Visualizer:** Animated 28-bar equalizer running in a non-blocking `asyncio` background task with three modes: **Bars**, **Mirror**, and **Wave**.
- **Search & Vibe Filtering:** Instant filtering by title/artist and vibe pills (`All`, `High Energy`, `Mid`, `Chill`) without mutating the loaded library.
- **Full Playback Controls:** Play, Pause, Next, Previous, live progress bar, and MM:SS time tracking powered by `flet-audio`.
- **Decoupled Architecture:** Core audio scanning logic lives in `core/scanner.py` separately from the Flet UI in `main.py` for clean testability and reuse.

---

## Tech Stack

- **Python 3.10+**
- **Flet** & **flet-audio** (Desktop UI & local audio playback)
- **mutagen** (Audio metadata extraction)
- **pytest** (Unit testing)

---

## Project Structure

```text
vi-underground/
├── core/
│   ├── __init__.py
│   └── scanner.py        # Recursive audio scanner & metadata parser
├── tests/
│   └── test_scanner.py   # Unit tests for scanner logic
├── main.py               # Flet desktop UI & async visualizer loop
├── requirements.txt      # Project dependencies
├── .gitignore
└── README.md
