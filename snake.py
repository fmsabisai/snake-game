"""UNAM Snake, written in Python and run in the browser by Brython."""

from math import cos, pi, sin, sqrt
from random import choice, uniform

from browser import document, html, window
from browser.local_storage import storage

# UNAM brand colours. The guide does not allow tints of the red.
RED, GOLD, INK = "#e11b22", "#fec017", "#1d1d1f"
FIELD, DOT, WHITE = "#f3f3f4", "#d9dadb", "#ffffff"

CELLS = 400          # rough number of squares, whatever the screen shape
START_DELAY = 135    # milliseconds between moves
MIN_DELAY = 65
BEST_KEY, SOUND_KEY = "unam-snake-best", "unam-snake-sound"

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
KEYS = {
    "ArrowUp": UP, "w": UP,
    "ArrowDown": DOWN, "s": DOWN,
    "ArrowLeft": LEFT, "a": LEFT,
    "ArrowRight": RIGHT, "d": RIGHT,
}

canvas = document["stage"]
ctx = canvas.getContext("2d")
calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches

# The licensed UNAM fonts are only on the development computer. The public
# site uses Century Gothic or Arial, the guide's fonts for electronic media.
if window.location.hostname in ("localhost", "127.0.0.1"):
    document.head <= html.LINK(rel="stylesheet", href="fonts/fonts.css")


class Sound:
    """Small synthesised effects, so there are no audio files to load."""

    SCALE = (0, 2, 4, 7, 9)  # pentatonic: every catch sounds in tune

    def __init__(self):
        self.on = storage.get(SOUND_KEY, "on") == "on"
        self.audio = None
        self.show()

    def show(self):
        document["sound"].setAttribute("aria-pressed", "true" if self.on else "false")

    def toggle(self):
        self.on = not self.on
        storage[SOUND_KEY] = "on" if self.on else "off"
        self.show()
        if self.on:
            self.unlock()
            self.note(660, 0, 0.12)

    def unlock(self):
        """Browsers only allow audio after the player clicks or presses a key."""
        if self.audio is None and hasattr(window, "AudioContext"):
            self.audio = window.AudioContext.new()
        if self.audio and self.audio.state == "suspended":
            self.audio.resume()

    def note(self, pitch, wait, length, wave="sine", volume=0.2, end=None):
        if not self.on or self.audio is None:
            return
        start = self.audio.currentTime + wait
        tone, gain = self.audio.createOscillator(), self.audio.createGain()
        tone.type = wave
        tone.frequency.setValueAtTime(pitch, start)
        if end:
            tone.frequency.exponentialRampToValueAtTime(end, start + length)
        gain.gain.setValueAtTime(0.0001, start)
        gain.gain.exponentialRampToValueAtTime(volume, start + 0.01)
        gain.gain.exponentialRampToValueAtTime(0.0001, start + length)
        tone.connect(gain)
        gain.connect(self.audio.destination)
        tone.start(start)
        tone.stop(start + length + 0.02)

    def start(self):
        for i, pitch in enumerate((392, 523, 659)):
            self.note(pitch, i * 0.08, 0.18, "triangle")

    def eat(self, score):
        octave, step = divmod(score - 1, len(self.SCALE))
        base = 440 * 2 ** (min(octave, 1) + self.SCALE[step] / 12)
        self.note(200, 0, 0.09, "triangle", 0.3, end=90)  # the bite
        for i, ratio in enumerate((1, 1.25, 1.5, 2)):     # the sparkle
            self.note(base * ratio, 0.03 + i * 0.045, 0.28, "sine", 0.16)

    def crash(self):
        self.note(220, 0, 0.5, "triangle", 0.35, end=55)
        self.note(330, 0.02, 0.35, "sine", 0.15, end=110)


class Effects:
    """Light, rings and sparks, drawn across the whole screen."""

    def __init__(self):
        self.sparks = []
        self.rings = []  # [x, y, age, life, size, colour]

    def burst(self, x, y, size, colours, count):
        self.rings.append([x, y, 0, 0.6, size * 5, colours[0]])
        if calm:
            return
        for _ in range(count):
            angle, speed = uniform(0, 2 * pi), uniform(4, 17) * size
            self.sparks.append([x, y, cos(angle) * speed, sin(angle) * speed,
                                0, uniform(0.4, 0.9), size * uniform(0.1, 0.26),
                                choice(colours)])

    def draw(self, dt):
        for ring in self.rings:
            x, y, age, life, size, colour = ring
            part = age / life
            radius = size * (1 - (1 - part) ** 3)
            if radius > 1 and not calm:
                glow = ctx.createRadialGradient(x, y, 0, x, y, radius * 1.4)
                glow.addColorStop(0, GOLD)
                glow.addColorStop(1, "rgba(254, 192, 23, 0)")
                ctx.globalAlpha = 0.6 * (1 - part)
                ctx.fillStyle = glow
                circle(x, y, radius * 1.4)
                ctx.fill()
            ctx.globalAlpha = 1 - part
            ctx.strokeStyle = colour
            ctx.lineWidth = max(0.5, size * 0.07 * (1 - part))
            circle(x, y, radius)
            ctx.stroke()
            ring[2] += dt
        self.rings = [r for r in self.rings if r[2] < r[3]]

        drag = max(0, 1 - 3.2 * dt)
        ctx.lineCap = "round"
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[2] *= drag
            s[3] *= drag
            s[4] += dt
            left = max(0, 1 - s[4] / s[5])
            ctx.globalAlpha = left
            ctx.strokeStyle = s[7]
            ctx.lineWidth = s[6] * (0.4 + left)
            ctx.beginPath()  # a short streak of light along its path
            ctx.moveTo(s[0], s[1])
            ctx.lineTo(s[0] - s[2] * 0.05, s[1] - s[3] * 0.05)
            ctx.stroke()
        self.sparks = [s for s in self.sparks if s[4] < s[5]]
        ctx.globalAlpha = 1


def circle(x, y, radius):
    ctx.beginPath()
    ctx.arc(x, y, radius, 0, 2 * pi)


def blend(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


class Game:
    def __init__(self):
        self.best = int(storage.get(BEST_KEY, "0"))
        self.sound = Sound()
        self.effects = Effects()
        self.state = "ready"
        self.cols = 0
        self.last_frame = None
        self.pad = None  # USB controllers, set up once the game exists
        self.fit()
        self.reset()
        document["best"].text = str(self.best)
        window.requestAnimationFrame(self.frame)

    # ---------- layout ----------

    def fit(self, *args):
        """Match the canvas to the screen and the board to the space left."""
        self.ratio = min(window.devicePixelRatio or 1, 2)
        self.width, self.height = window.innerWidth, window.innerHeight
        self.set_size(canvas)
        box = document["field"].getBoundingClientRect()
        # A game in progress keeps its grid and is only rescaled.
        if self.cols == 0 or self.state == "ready":
            side = max(18, sqrt(box.width * box.height / CELLS))
            cols, rows = max(8, round(box.width / side)), max(8, round(box.height / side))
            changed = self.cols and (cols, rows) != (self.cols, self.rows)
            self.cols, self.rows = cols, rows
            if changed:
                self.reset()
        self.cell = min(box.width / self.cols, box.height / self.rows)
        self.left = box.left + (box.width - self.cell * self.cols) / 2
        self.top = box.top + (box.height - self.cell * self.rows) / 2
        self.paint_board()
        # The message panel covers exactly the same area as the board.
        panel = document["panel"].style
        panel.left = panel.right = f"{self.left - box.left}px"
        panel.top = panel.bottom = f"{self.top - box.top}px"

    def set_size(self, target):
        # In Brython, target.width would set the CSS width instead.
        target.setAttribute("width", int(self.width * self.ratio))
        target.setAttribute("height", int(self.height * self.ratio))

    def paint_board(self):
        """Draw the unchanging background once and reuse it every frame."""
        self.board = document.createElement("canvas")
        self.set_size(self.board)
        pen = self.board.getContext("2d")
        pen.scale(self.ratio, self.ratio)
        pen.fillStyle = FIELD
        pen.beginPath()
        pen.roundRect(self.left, self.top, self.cell * self.cols,
                      self.cell * self.rows, min(20, self.cell * 0.6))
        pen.fill()
        pen.fillStyle = DOT
        for x in range(1, self.cols):
            for y in range(1, self.rows):
                pen.fillRect(self.left + x * self.cell - 1,
                             self.top + y * self.cell - 1, 2, 2)

    def spot(self, square):
        """Centre of a grid square, in screen pixels."""
        return (self.left + (square[0] + 0.5) * self.cell,
                self.top + (square[1] + 0.5) * self.cell)

    # ---------- rules ----------

    def reset(self):
        x, y = self.cols // 2, self.rows // 2
        self.snake = [(x - i, y) for i in range(3)]  # head first
        self.old_head, self.old_tail = self.snake[0], self.snake[-1]
        self.direction = RIGHT
        self.turns = []  # queued turns, so quick key presses aren't lost
        self.waited = 0
        self.score = 0
        self.show_score()
        self.place_food()

    def place_food(self):
        free = [(x, y) for x in range(self.cols) for y in range(self.rows)
                if (x, y) not in self.snake]
        self.food = choice(free) if free else None
        self.food_age = 0

    def delay(self):
        return max(MIN_DELAY, START_DELAY - self.score * 2.5)

    def turn(self, new):
        last = self.turns[-1] if self.turns else self.direction
        reverse = (-last[0], -last[1])
        if new not in (last, reverse) and len(self.turns) < 2:
            self.turns.append(new)

    def step(self):
        if self.turns:
            self.direction = self.turns.pop(0)
        x, y = self.snake[0]
        head = (x + self.direction[0], y + self.direction[1])
        eating = head == self.food
        # The tail moves out of the way unless the snake is growing.
        body = self.snake if eating else self.snake[:-1]
        self.old_head, self.old_tail = self.snake[0], self.snake[-1]

        inside = 0 <= head[0] < self.cols and 0 <= head[1] < self.rows
        if not inside or head in body:
            self.finish("over")
            return
        self.snake = [head] + body
        if eating:
            self.eat()

    def eat(self):
        self.score += 1
        self.show_score(pop=True)
        if self.score > self.best:
            self.best = self.score
            storage[BEST_KEY] = str(self.best)
            document["best"].text = str(self.best)
        x, y = self.spot(self.food)
        self.effects.burst(x, y, self.cell, (GOLD, GOLD, RED), 34)
        self.sound.eat(self.score)
        self.place_food()
        if self.food is None:
            self.finish("won")

    def finish(self, state):
        self.old_head, self.old_tail = self.snake[0], self.snake[-1]
        if state == "over":
            x, y = self.spot(self.snake[0])
            self.effects.burst(x, y, self.cell, (RED, RED, INK), 44)
            self.sound.crash()
        points = "1 light" if self.score == 1 else f"{self.score} lights"
        record = " A new best!" if self.score and self.score == self.best else ""
        self.state = state
        title = "You win" if state == "won" else "Game over"

        def show():
            if self.state == state:
                self.show_panel(title, f"You caught {points}.{record}", "Play again")

        window.setTimeout(show, 700)  # let the final burst play first

    # ---------- controls ----------

    def action(self, *args):
        """The button, the space bar, or a tap on the board."""
        self.sound.unlock()
        if self.state == "running":
            self.state = "paused"
            self.show_panel("Paused", "Take a breath.", "Resume")
            return
        if self.state in ("over", "won"):
            self.state = "ready"
            self.fit()
            self.reset()
        if self.state == "ready":
            self.sound.start()
        self.state = "running"
        document["panel"].hidden = True

    def pause(self, *args):
        if self.state == "running":
            self.action()

    # ---------- display ----------

    def show_panel(self, title, detail, button):
        document["title"].text = title
        document["detail"].text = detail
        document["play"].text = button
        document["tagline"].hidden = True
        document["panel"].hidden = False

    def show_score(self, pop=False):
        label = document["score"]
        label.text = str(self.score)
        label.classList.remove("pop")
        if pop:
            label.offsetWidth  # makes the browser restart the animation
            label.classList.add("pop")

    def frame(self, now):
        dt = min(100, now - self.last_frame) if self.last_frame else 0
        self.last_frame = now
        if self.pad:
            self.pad.poll()
        if self.state == "running":
            self.waited += dt
            while self.state == "running" and self.waited >= self.delay():
                self.waited -= self.delay()
                self.step()
        self.draw(dt / 1000)
        window.requestAnimationFrame(self.frame)

    def draw(self, dt):
        ctx.setTransform(1, 0, 0, 1, 0, 0)
        ctx.clearRect(0, 0, self.width * self.ratio, self.height * self.ratio)
        ctx.drawImage(self.board, 0, 0)
        ctx.scale(self.ratio, self.ratio)
        if self.food:
            self.draw_food(dt)
        self.draw_snake()
        self.effects.draw(dt)

    def draw_food(self, dt):
        """A golden light with a soft ring that breathes."""
        self.food_age += dt
        x, y = self.spot(self.food)
        grow = 1 if calm else min(1, self.food_age / 0.25)
        breath = 0.5 if calm else 0.5 + 0.5 * sin(self.food_age * 4)
        ctx.fillStyle = GOLD
        ctx.globalAlpha = 0.3
        circle(x, y, self.cell * grow * (0.42 + 0.12 * breath))
        ctx.fill()
        ctx.globalAlpha = 1
        circle(x, y, self.cell * grow * 0.32)
        ctx.fill()

    def draw_snake(self):
        # Slide between squares instead of jumping from one to the next.
        t = min(1, self.waited / self.delay())
        head = self.spot(blend(self.old_head, self.snake[0], t))
        tail = self.spot(blend(self.old_tail, self.snake[-1], t))
        ctx.strokeStyle = RED
        ctx.lineWidth = self.cell * 0.72
        ctx.lineCap = ctx.lineJoin = "round"
        ctx.beginPath()
        ctx.moveTo(*head)
        for square in self.snake[1:]:
            ctx.lineTo(*self.spot(square))
        ctx.lineTo(*tail)
        ctx.stroke()

        dx, dy = self.direction
        for side in (-1, 1):
            x = head[0] + (dx * 0.1 - dy * side * 0.17) * self.cell
            y = head[1] + (dy * 0.1 + dx * side * 0.17) * self.cell
            ctx.fillStyle = WHITE
            circle(x, y, self.cell * 0.11)
            ctx.fill()
            ctx.fillStyle = INK
            circle(x + dx * self.cell * 0.04, y + dy * self.cell * 0.04, self.cell * 0.055)
            ctx.fill()


game = Game()


def on_key(event):
    if event.ctrlKey or event.altKey or event.metaKey:
        return
    key = event.key if len(event.key) > 1 else event.key.lower()
    if key in KEYS:
        event.preventDefault()
        if game.state == "ready":
            game.action()
        if game.state == "running":
            game.turn(KEYS[key])
    elif event.repeat:
        return
    elif key == "m":
        game.sound.toggle()
    elif key == " " and event.target.nodeName != "BUTTON":
        # A focused button already responds to the space bar by itself.
        event.preventDefault()
        game.action()


def on_sound(event):
    game.sound.toggle()
    if event.detail:  # clicked, not keyed: give the space bar back to the game
        document["sound"].blur()


swipe = None


def on_pointer_down(event):
    global swipe
    # Presses on the panel or its button are not swipes.
    swipe = (event.clientX, event.clientY) if event.target.id == "field" else None


def on_pointer_move(event):
    """Turn as soon as a swipe is long enough, without waiting for the lift."""
    global swipe
    if not swipe or swipe == "used" or game.state != "running":
        return
    dx, dy = event.clientX - swipe[0], event.clientY - swipe[1]
    if max(abs(dx), abs(dy)) >= 24:
        if abs(dx) > abs(dy):
            game.turn(RIGHT if dx > 0 else LEFT)
        else:
            game.turn(DOWN if dy > 0 else UP)
        swipe = "used"


def on_pointer_up(event):
    global swipe
    if swipe and swipe != "used":
        game.action()
    swipe = None


# USB game controllers and joysticks, read through the browser's Gamepad API.

DEAD = 0.5  # how far a stick must lean before it counts

# Pads with the browser's standard layout: Xbox, PlayStation, most USB pads.
STANDARD = {0: "go", 1: "go", 2: "go", 3: "go", 8: "sound", 9: "start",
            12: UP, 13: DOWN, 14: LEFT, 15: RIGHT}
# Simple USB joysticks report no layout: their buttons play, Start pauses.
GENERIC = {0: "go", 1: "go", 2: "go", 3: "go", 8: "sound", 9: "start"}
# A hat switch on a generic joystick shows up as axis 9, in eight steps from
# up, going clockwise. The diagonals in between are left alone.
HAT = (UP, None, RIGHT, None, DOWN, None, LEFT, None)


class Pad:
    """Reads every connected controller once a frame."""

    def __init__(self, game):
        self.game = game
        self.held = set()  # what was pressed last frame
        self.seen = set()  # controllers connected last frame

    def read(self):
        held, seen = set(), set()
        if not hasattr(window.navigator, "getGamepads"):
            return held, seen
        for gp in window.navigator.getGamepads():
            if not gp or not gp.connected:
                continue
            seen.add(gp.index)
            names = STANDARD if gp.mapping == "standard" else GENERIC
            buttons, axes = gp.buttons, gp.axes
            for i, name in names.items():
                if i < len(buttons) and buttons[i].pressed:
                    held.add(name)
            # The stick counts in whichever direction it leans most.
            x = axes[0] if len(axes) > 0 else 0
            y = axes[1] if len(axes) > 1 else 0
            if max(abs(x), abs(y)) > DEAD:
                if abs(x) >= abs(y):
                    held.add(LEFT if x < 0 else RIGHT)
                else:
                    held.add(UP if y < 0 else DOWN)
            if gp.mapping != "standard" and len(axes) > 9 and -1.1 < axes[9] < 1.1:
                way = HAT[round((axes[9] + 1) * 3.5) % 8]
                if way:
                    held.add(way)
        return held, seen

    def poll(self):
        held, seen = self.read()
        if seen != self.seen:
            if not seen:
                self.game.pause()  # unplugged mid-game
            document.body.classList.toggle("has-pad", bool(seen))
            self.seen = seen
        new = held - self.held
        self.held = held
        game = self.game
        ways = [w for w in (UP, DOWN, LEFT, RIGHT) if w in new]
        if "sound" in new:
            game.sound.toggle()
        if game.state == "running":
            if "start" in new:
                game.action()  # pause
            elif ways:
                game.turn(ways[0])
            return
        # On the panel, Start or any face button plays or resumes; a
        # direction starts a new game, as the arrow keys do. After a game
        # ends, wait until the panel is up.
        if game.state in ("over", "won") and document["panel"].hidden:
            return
        if new & {"start", "go"} or (ways and game.state == "ready"):
            game.action()
            if ways and game.state == "running":
                game.turn(ways[0])


game.pad = Pad(game)
document.bind("keydown", on_key)
document["play"].bind("click", game.action)
document["sound"].bind("click", on_sound)
document["field"].bind("pointerdown", on_pointer_down)
document["field"].bind("pointermove", on_pointer_move)
document["field"].bind("pointerup", on_pointer_up)
window.bind("resize", game.fit)
window.bind("blur", game.pause)
