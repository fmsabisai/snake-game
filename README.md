# Python Snake

A small Snake game written in Python. [Brython](https://brython.info) runs the
Python code directly in the browser, so there is nothing to install beyond
Python itself.

## Play

```
python -m http.server 8000 --bind 127.0.0.1
```

Run that in this folder, then open http://localhost:8000. You need an internet
connection the first time, because Brython loads from a CDN.

## Controls

- Arrow keys or WASD: steer
- Space: start, pause, play again
- Phone: swipe to steer, tap to start or pause

## Files

- `snake.py`: the game
- `index.html`: the page that hosts it
