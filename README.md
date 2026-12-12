# UNAM Snake

A Snake game in University of Namibia colours, written in Python.
[Brython](https://brython.info) runs the Python code directly in the browser.

**Play:** https://fmsabisai.github.io/snake-game/

Or scan this with your phone camera:

<a href="https://fmsabisai.github.io/snake-game/"><img src="assets/unam-snake-qr.png" width="320" alt="QR code that opens UNAM Snake at fmsabisai.github.io/snake-game"></a>

## Controls

- Arrow keys or WASD: steer
- Space: start, pause, play again
- M: sound on or off
- Phone: swipe to steer, tap to pause

### USB game controllers and joysticks

Plug in a controller and press any button.

- Stick or D-pad: steer
- Start: start, pause, resume
- A, B, X, Y (or any of the first four buttons): start or resume
- Back / Select: sound on or off

Xbox, PlayStation and most modern USB pads work this way. A simpler USB
joystick steers with its stick or hat switch. Unplugging the controller pauses
the game. Browsers only start sending a controller's input after one of its
buttons is pressed while the page is open.

## Run it on your computer

```
python -m http.server 8000 --bind 127.0.0.1
```

Run that in this folder, then open http://localhost:8000. You need an internet
connection, because Brython loads from a CDN.

## Files

- `snake.py`: the game, the light effects and the sounds
- `index.html`, `style.css`: the page around it
- `assets/`: the official UNAM logo and the QR code card

## Brand notes

Based on the UNAM Brand Style Guide.

- **Logo:** the official primary lock-up, unaltered, on white, 84px wide, placed
  top centre (top right on a phone held sideways).
- **Colour:** red `#E11B22` (sampled from the logo file), yellow `#FEC017`,
  Cool Gray 9 `#6D6F71`. No tints of the red.
- **Type:** Century Gothic, then Arial, the guide's fonts for electronic media.
  Avalon, Palatino Linotype Italic and Gotham Book are used where a licensed
  copy is available; the font files are not part of this repository.

The UNAM name and logo belong to the University of Namibia.
