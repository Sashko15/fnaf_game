<p align="center">
  <img src="icon_1024.png" width="180" alt="Five Nights with Beasts app icon">
</p>

<h1 align="center">Five Nights with Beasts 🐘🐯🦛</h1>

A 2D FNAF-style survival horror game made from scratch in **Python + pygame**.
All art is drawn with code, all sounds are synthesized procedurally with **numpy**.

> Ты — ночной охранник в пиццерии. Продержись 5 ночей: следи за камерами, закрывай двери,
> запечатывай вентиляцию и экономь энергию, пока три жутких аниматроника бродят по зданию.

## 📸 Screenshots

| Main menu | The office |
|:---:|:---:|
| ![Main menu](screenshots/menu.png) | ![The office](screenshots/office.png) |
| **Surveillance cameras** | **Jump-scare!** |
| ![Surveillance cameras](screenshots/cameras.png) | ![Jump-scare](screenshots/jumpscare.png) |

## ✨ Features
- **5 progressive nights** with increasing difficulty
- **3 custom animatronics** (Elephant, Tiger, Hippo) — hand-coded sprites
- **Panoramic office** with mouse-edge panning, doors, window and vent
- **Camera system** — 11 detailed, creepy rooms; animatronics take different poses/corners
- **Power management**, jump-scares, phone-guy intro call
- **Procedural audio** — doors, knocks, ring, demonic laugh, jumpscare (numpy synthesis)
- **9 languages** (RU, EN, UK, BE, KK, ES, LT, ZH, AR) with in-game switcher — incl. Arabic RTL
- **$150 paycheck** cutscene after beating night 5
- Fullscreen support (**F11**)

## 🎮 Controls
| Key | Action |
|---|---|
| A / D | Close left / right door |
| Q / E | Left / right corridor light |
| S / W | Seal vent / vent light |
| SPACE | Camera tablet up / down |
| F | Camera flashlight |
| Mouse (screen edges) | Turn / pan the office |
| F11 (or Cmd+F) | Fullscreen |
| ESC | Menu / quit |

## 🚀 Run it
```bash
pip install pygame numpy arabic-reshaper python-bidi
python3 game.py
```
On macOS you can also just double-click **`Играть.command`**.

## 📦 Project structure
| File | Purpose |
|---|---|
| `game.py` | Main game (office, cameras, AI, menus, nights) |
| `sprites.py` | Draws the animatronics in code |
| `lang.py` | Translations for 9 languages |
| `gen_sounds.py` | Procedural sound generator (numpy) → `sounds/` |
| `gen_voice.py` | Phone-guy voice (macOS `say`) → `sounds/` |
| `sounds/` | Generated `.wav` audio (bundled, ready to play) |

## 🛠️ Regenerate audio (optional)
Sounds are already included. To rebuild them:
```bash
python3 gen_sounds.py   # all sound effects
python3 gen_voice.py    # phone-guy voice (macOS only)
```

## 🏗️ Build a standalone macOS app
```bash
pip install pyinstaller
python3 -m PyInstaller --name "Five Nights with Beasts" --windowed --noconfirm --clean \
  --icon AppIcon.icns --add-data "sounds:sounds" \
  --hidden-import arabic_reshaper --hidden-import bidi --hidden-import bidi.algorithm game.py
# result: dist/Five Nights with Beasts.app

# The app icon (AppIcon.icns) is generated from a game screenshot:
#   python3 make_icon.py          # crops the beast face -> icon_1024.png
#   # then sips/iconutil turn icon_1024.png into AppIcon.icns
```

## ⚠️ Notes
- The phone-guy voice and the multi-language font are taken from **macOS**; the game itself
  runs anywhere with `pygame + numpy` because the `.wav` files are already generated.
- Not affiliated with *Five Nights at Freddy's* — this is an original fan-style project.

---
Made with 🩶 in Python.
