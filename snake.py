"""Snake, written in Python and run in the browser by Brython."""

from random import choice

from browser import document, window
from browser.local_storage import storage

CELL = 20            # pixels per grid square
GRID = 20            # squares per side
START_DELAY = 140    # milliseconds between moves
MIN_DELAY = 60
BEST_KEY = "snake-best"

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
KEYS = {
    "ArrowUp": UP, "w": UP,
    "ArrowDown": DOWN, "s": DOWN,
    "ArrowLeft": LEFT, "a": LEFT,
    "ArrowRight": RIGHT, "d": RIGHT,
}

canvas = document["board"]
ctx = canvas.getContext("2d")


class Game:
    def __init__(self):
        self.best = int(storage.get(BEST_KEY, "0"))
        self.timer = None
        self.reset()

    def reset(self):
        middle = GRID // 2
        self.snake = [(middle - i, middle) for i in range(3)]  # head first
        self.direction = RIGHT
        self.turns = []  # queued turns, so quick key presses aren't lost
        self.score = 0
        self.state = "ready"
        self.place_food()
        self.draw()

    def place_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        self.food = choice(free) if free else None

    def turn(self, new):
        last = self.turns[-1] if self.turns else self.direction
        reverse = (-last[0], -last[1])
        if new not in (last, reverse) and len(self.turns) < 2:
            self.turns.append(new)

    def start(self):
        self.state = "running"
        self.schedule()
        self.draw()

    def schedule(self):
        delay = max(MIN_DELAY, START_DELAY - self.score * 3)
        self.timer = window.setTimeout(self.tick, delay)

    def toggle_pause(self):
        if self.state == "running":
            window.clearTimeout(self.timer)
            self.state = "paused"
            self.draw()
        elif self.state == "paused":
            self.start()

    def action(self):
        """Space bar, or a tap on the board."""
        if self.state in ("over", "won"):
            self.reset()
            self.start()
        elif self.state == "ready":
            self.start()
        else:
            self.toggle_pause()

    def tick(self, *args):
        if self.turns:
            self.direction = self.turns.pop(0)
        x, y = self.snake[0]
        head = (x + self.direction[0], y + self.direction[1])
        eating = head == self.food
        # The tail moves out of the way unless the snake is growing.
        body = self.snake if eating else self.snake[:-1]

        if not (0 <= head[0] < GRID and 0 <= head[1] < GRID) or head in body:
            self.state = "over"
        else:
            self.snake = [head] + body
            if eating:
                self.score += 1
                if self.score > self.best:
                    self.best = self.score
                    storage[BEST_KEY] = str(self.best)
                self.place_food()
                if self.food is None:
                    self.state = "won"

        if self.state == "running":
            self.schedule()
        self.draw()

    def draw(self):
        ctx.fillStyle = "#14213d"
        ctx.fillRect(0, 0, canvas.width, canvas.height)

        if self.food:
            ctx.fillStyle = "#ef476f"
            ctx.beginPath()
            ctx.arc((self.food[0] + 0.5) * CELL, (self.food[1] + 0.5) * CELL,
                    CELL * 0.4, 0, 6.2832)
            ctx.fill()

        for i, (x, y) in enumerate(self.snake):
            ctx.fillStyle = "#b7f171" if i == 0 else "#5fb85f"
            ctx.fillRect(x * CELL + 1, y * CELL + 1, CELL - 2, CELL - 2)

        messages = {
            "ready": ("Snake", "Press space or tap to start"),
            "paused": ("Paused", "Press space or tap to resume"),
            "over": ("Game over", "Press space or tap to play again"),
            "won": ("You win!", "Press space or tap to play again"),
        }
        if self.state in messages:
            title, hint = messages[self.state]
            ctx.fillStyle = "rgba(0, 0, 0, 0.6)"
            ctx.fillRect(0, 0, canvas.width, canvas.height)
            ctx.fillStyle = "#ffffff"
            ctx.textAlign = "center"
            ctx.font = "bold 36px system-ui, sans-serif"
            ctx.fillText(title, canvas.width / 2, canvas.height / 2 - 10)
            ctx.font = "16px system-ui, sans-serif"
            ctx.fillText(hint, canvas.width / 2, canvas.height / 2 + 24)

        document["score"].text = str(self.score)
        document["best"].text = str(self.best)
        canvas.dataset.state = self.state


game = Game()


def on_key(event):
    if event.ctrlKey or event.altKey or event.metaKey:
        return
    key = event.key if len(event.key) > 1 else event.key.lower()
    if key in KEYS:
        event.preventDefault()
        if game.state == "ready":
            game.start()
        if game.state == "running":
            game.turn(KEYS[key])
    elif key == " ":
        event.preventDefault()
        if not event.repeat:
            game.action()


touch_start = None


def on_pointer_down(event):
    global touch_start
    touch_start = (event.clientX, event.clientY)


def on_pointer_up(event):
    """A swipe steers the snake; a tap starts or pauses."""
    global touch_start
    if touch_start is None:
        return
    dx = event.clientX - touch_start[0]
    dy = event.clientY - touch_start[1]
    touch_start = None
    if max(abs(dx), abs(dy)) < 20:
        game.action()
    elif game.state == "running":
        if abs(dx) > abs(dy):
            game.turn(RIGHT if dx > 0 else LEFT)
        else:
            game.turn(DOWN if dy > 0 else UP)


document.bind("keydown", on_key)
canvas.bind("pointerdown", on_pointer_down)
canvas.bind("pointerup", on_pointer_up)
