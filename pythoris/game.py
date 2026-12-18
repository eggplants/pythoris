"""The game: playfield, pieces, scoring, timers and drawing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .constants import (
    ACTION_DOUBLE,
    ACTION_HARD_DROP,
    ACTION_MINI_TSPIN,
    ACTION_MINI_TSPIN_DOUBLE,
    ACTION_MINI_TSPIN_SINGLE,
    ACTION_NONE,
    ACTION_QUAD,
    ACTION_SINGLE,
    ACTION_SOFT_DROP,
    ACTION_TRIPLE,
    ACTION_TSPIN,
    ACTION_TSPIN_DOUBLE,
    ACTION_TSPIN_SINGLE,
    ACTION_TSPIN_TRIPLE,
    BEL,
    BUFFER_ZONE_Y,
    CENTER_X,
    CENTER_Y,
    DRY_CELL,
    EMPTY,
    EMPTY_CELL,
    ESC,
    FALL,
    FALL_SPEED,
    FILLED_CELL,
    GHOST_CELL,
    HARD_DROP,
    HELP_LINES,
    HELP_X,
    HELP_Y,
    HOLD,
    HOLD_X,
    HOLD_Y,
    I_PIECE,
    INACTIVE_CELL,
    J_PIECE,
    L_PIECE,
    LEFT,
    LEVEL_MAX,
    LOCKDOWN,
    LOCKDOWN_ALLOWED_MANIPULATIONS,
    LOCKDOWN_DELAY,
    LOCKDOWN_RULE_EXTENDED,
    LOCKDOWN_RULE_INFINITE,
    LOWEST,
    MINOS,
    NEXT_MAX,
    NEXT_X,
    NEXT_Y,
    NORTH,
    O_PIECE,
    PAUSE,
    PLAYFIELD_H,
    PLAYFIELD_W,
    PLAYFIELD_X,
    PLAYFIELD_Y,
    QUIT,
    REFRESH_SCREEN,
    RIGHT,
    ROTATE_CCW,
    ROTATE_CW,
    RSHIFTS,
    S_PIECE,
    SCORE_FACTOR,
    SCORE_FACTOR_COMBO,
    SCORE_FACTOR_DOUBLE_LINE_PERFECT_CLEAR,
    SCORE_FACTOR_QUAD_PERFECT_CLEAR,
    SCORE_FACTOR_SINGLE_LINE_PERFECT_CLEAR,
    SCORE_FACTOR_TRIPLE_LINE_PERFECT_CLEAR,
    SCORE_X,
    SCORE_Y,
    SKIP,
    SOFT_DROP,
    START_X,
    START_Y,
    T_PIECE,
    T_SIDES,
    TOGGLE_BEEP,
    TOGGLE_COLOR,
    TOGGLE_HELP,
    Z_PIECE,
)
from .rng import Rng, random_seed
from .theme import Theme

if TYPE_CHECKING:
    from .terminal import Terminal


@dataclass
class Options:
    """Game options, as parsed from the command line."""

    starting_level: int = 1
    classic_rotation: bool = False
    lockdown_rule: int = 0  # LOCKDOWN_RULE_EXTENDED; Imre takes only literal defaults
    seed: int = 0
    theme: str = "standard"
    beep: bool = True
    color: bool = True
    help: bool = True
    debug: bool = False


# The fields shown on the left for each ACTION_*.
ACTION_LABELS = [
    "",
    "::Single:",
    "::Double:",
    "::Triple:",
    "::Quad:",
    "",
    "",
    "::T-Spin:",
    "::T-Spin: Single",
    "::T-Spin: Double",
    "::T-Spin: Triple",
    "::Mini T-Spin:",
    "::Mini T-Spin: Single",
    "::Mini T-Spin: Double",
]

# The action of clearing 0 to 4 lines, and how a T-Spin or a Mini T-Spin turns it.
LINE_ACTIONS = [ACTION_NONE, ACTION_SINGLE, ACTION_DOUBLE, ACTION_TRIPLE, ACTION_QUAD]
TSPIN_ACTIONS = {
    ACTION_NONE: ACTION_TSPIN,
    ACTION_SINGLE: ACTION_TSPIN_SINGLE,
    ACTION_DOUBLE: ACTION_TSPIN_DOUBLE,
    ACTION_TRIPLE: ACTION_TSPIN_TRIPLE,
}
MINI_TSPIN_ACTIONS = {
    ACTION_NONE: ACTION_MINI_TSPIN,
    ACTION_SINGLE: ACTION_MINI_TSPIN_SINGLE,
    ACTION_DOUBLE: ACTION_MINI_TSPIN_DOUBLE,
}


def clears_lines(action: int) -> bool:
    """Return whether `action` clears lines and so continues a combo."""
    return action not in (ACTION_NONE, ACTION_MINI_TSPIN, ACTION_TSPIN)


class Game:
    """The game: playfield, pieces, scoring, timers and drawing.

    Drawing goes to a buffer that the host flushes; the host also supplies
    the clock, sleeps and the input handling around line-clear animations.

    shtris runs a ticker, a lock down timer and a key reader as processes that
    signal a controller. Here the ticker and the lock down timer are deadlines
    the host waits on, and STOP/CONT become pause/resume.
    """

    def __init__(self, options: Options, host: Terminal) -> None:  # noqa: PLR0915 -- the globals of shtris
        """Set up a game with `options` that draws on and sleeps through `host`."""
        self.options = options
        self.host = host
        self.theme = Theme(options.theme)
        self.no_color = not options.color
        self.beep_on = options.beep
        self.help_on = options.help
        self.lockdown_rule = options.lockdown_rule
        self.classic_rotation = options.classic_rotation
        self.starting_level = options.starting_level

        self.seed = options.seed if options.seed != 0 else random_seed()
        self.rng = Rng(self.seed)

        self.buffer: list[str] = []
        self.field = [[EMPTY] * PLAYFIELD_W for _ in range(BUFFER_ZONE_Y + 1)]
        self.next_queue: list[int] = []
        self.hold_queue = EMPTY
        self.bag: list[int] = []

        self.b2b_sequence_continues = False
        self.lock_phase = False
        self.combo_counter = -1
        self.last_actions = ""
        self.perfect_clear = False
        self.completed_lines: list[int] = []

        self.score = 0
        self.level = 0
        self.goal = 0
        self.lines_completed = 0
        self.already_hold = False
        self.running = True
        self.manipulation_counter = 0
        self.lowest_line = START_Y
        self.current_tspin = ACTION_NONE
        self.lands_on = False
        self.pause = False
        self.gameover = False
        self.capture = False

        self.current_piece = EMPTY
        self.current_x = START_X
        self.current_y = START_Y
        self.current_rotation = NORTH

        self.ghost_piece = EMPTY
        self.ghost_x = 0
        self.ghost_y = 0
        self.ghost_rotation = NORTH

        # Ticker: drops the piece one row per FALL_SPEED[ticker_level].
        self.ticker_level = 0
        self.ticker_running = False
        self.ticker_remaining = FALL_SPEED[1]
        self.ticker_deadline = 0.0

        # Lock down timer
        self.lock_armed = False
        self.lock_running = False
        self.lock_remaining = LOCKDOWN_DELAY
        self.lock_deadline = 0.0

    # ---- host interface -------------------------------------------------

    def setup(self) -> None:
        """Set up the playfield and the queues without drawing or waiting."""
        self.debug(f"seed: {self.seed}")
        self.free_playfield(0)
        for _ in range(NEXT_MAX):
            self.feed_next_queue()
        self.reset_level()

    def start(self) -> None:
        """Draw the screen, count down, then deal the first piece, as shtris's init does."""
        self.setup()
        self.clear_screen()
        self.redraw_screen()
        self.ready()
        self.wakeup_ticker()
        self.capture_input()
        self.redraw_playfield()
        self.get_next()
        self.flush_screen()

    def take_output(self) -> str:
        """Return and clear what was drawn since the last flush."""
        out = "".join(self.buffer)
        self.buffer = []
        return out

    def command(self, cmd: int) -> None:  # noqa: C901, PLR0912 -- one branch per command, as in shtris
        """Run one command, as shtris's controller does."""
        if self.pause and cmd != PAUSE:
            return

        if cmd == QUIT:
            self.quit()
        elif cmd == RIGHT:
            self.move_right()
        elif cmd == LEFT:
            self.move_left()
        elif cmd == ROTATE_CW:
            self.rotate_cw()
        elif cmd == ROTATE_CCW:
            self.rotate_ccw()
        elif cmd == FALL:
            self.fall()
        elif cmd == SOFT_DROP:
            self.soft_drop()
        elif cmd == HARD_DROP:
            self.hard_drop()
        elif cmd == HOLD:
            self.hold_piece()
        elif cmd == REFRESH_SCREEN:
            self.refresh_screen()
        elif cmd == TOGGLE_BEEP:
            self.toggle_beep()
        elif cmd == TOGGLE_COLOR:
            self.toggle_color()
        elif cmd == TOGGLE_HELP:
            self.toggle_help()
        elif cmd == LOCKDOWN:
            self.lockdown()
        elif cmd == PAUSE:
            self.toggle_pause()

    def next_deadline(self) -> float:
        """Return the time of the next timer event, or -1.0 if none is running."""
        t = -1.0
        if self.ticker_running:
            t = self.ticker_deadline
        if self.lock_running and self.lock_armed and (t < 0 or self.lock_deadline < t):
            t = self.lock_deadline
        return t

    def run_timers(self, now: float) -> None:
        """Fire the timers that are due, oldest first."""
        while self.running:
            tick = self.ticker_running and now >= self.ticker_deadline
            lock = self.lock_running and self.lock_armed and now >= self.lock_deadline
            if not (tick or lock):
                break

            if lock and (not tick or self.lock_deadline <= self.ticker_deadline):
                self.lock_armed = False
                self.command(LOCKDOWN)
            else:
                self.ticker_deadline = now + FALL_SPEED[self.ticker_speed_level()]
                self.command(FALL)

    def cell(self, x: int, y: int) -> int:
        """Return the playfield cell at (x, y); (0, 0) is bottom left."""
        return self.field[y][x]

    def set_cell(self, x: int, y: int, piece: int) -> None:
        """Set the playfield cell at (x, y)."""
        self.field[y][x] = piece

    def place_piece(self, piece: int, x: int, y: int, rotation: int) -> None:
        """Put `piece` in play at (x, y) facing `rotation`, for tests."""
        self.current_piece = piece
        self.current_x = x
        self.current_y = y
        self.current_rotation = rotation

    # ---- timers -----------------------------------------------------------

    def ticker_speed_level(self) -> int:
        """Return the level that sets the speed of the ticker."""
        return min(max(self.ticker_level, 1), LEVEL_MAX)

    def wakeup_ticker(self) -> None:
        """Start the ticker where it stopped."""
        if self.ticker_running:
            return
        self.ticker_running = True
        self.ticker_deadline = self.host.now() + self.ticker_remaining

    def stop_ticker(self) -> None:
        """Stop the ticker and keep the time left until its next tick."""
        if not self.ticker_running:
            return
        self.ticker_running = False
        rem = self.ticker_deadline - self.host.now()
        self.ticker_remaining = rem if rem > 0 else 0.0

    def wakeup_lockdown_timer(self) -> None:
        """Start the lock down timer where it stopped."""
        if self.lock_running:
            return
        self.lock_running = True
        self.lock_deadline = self.host.now() + self.lock_remaining

    def restart_lockdown_timer(self) -> None:
        """Rewind the lock down timer to the full delay."""
        self.lock_armed = True
        self.lock_remaining = LOCKDOWN_DELAY
        self.lock_deadline = self.host.now() + LOCKDOWN_DELAY

    def stop_lockdown_timer(self) -> None:
        """Stop the lock down timer and keep the time left."""
        if not self.lock_running:
            return
        self.lock_running = False
        rem = self.lock_deadline - self.host.now()
        self.lock_remaining = rem if rem > 0 else 0.0

    def capture_input(self) -> None:
        """Take keys again, dropping those typed meanwhile."""
        self.host.discard_input()
        self.capture = True

    def release_input(self) -> None:
        """Ignore keys until capture_input."""
        self.capture = False

    # ---- drawing primitives ---------------------------------------------

    def puts_screen(self, text: str) -> None:
        """Draw `text` at the cursor."""
        self.buffer.append(text)

    def flush_screen(self) -> None:
        """Write what was drawn to the host."""
        if not self.buffer:
            return
        self.host.write(self.take_output())

    def xyprint(self, x: int, y: int, text: str) -> None:
        """Draw `text` at column `x`, row `y`."""
        self.buffer.append(f"{ESC}[{y};{x}H{text}")

    def clear_screen(self) -> None:
        """Clear the whole screen."""
        self.buffer.append(f"{ESC}[H{ESC}[2J")

    def set_color(self, color: str) -> None:
        """Switch to `color`, unless colors are off."""
        if self.no_color:
            return
        self.buffer.append(color)

    def set_piece_color(self, piece: int) -> None:
        """Switch to the color of `piece`."""
        self.set_color(self.theme.piece(piece))

    def set_ghost_color(self, piece: int) -> None:
        """Switch to the color of the ghost of `piece`."""
        self.set_color(self.theme.ghost(piece))

    def reset_colors(self) -> None:
        """Switch back to the default colors and attributes."""
        self.buffer.append(f"{ESC}[m")

    def set_bold(self) -> None:
        """Switch to bold."""
        self.buffer.append(f"{ESC}[1m")

    def set_underline(self) -> None:
        """Switch to underline."""
        self.buffer.append(f"{ESC}[4m")

    def set_reverse(self) -> None:
        """Switch to reverse video."""
        self.buffer.append(f"{ESC}[7m")

    def beep(self) -> None:
        """Ring the bell, unless beeps are off."""
        if not self.beep_on:
            return
        self.buffer.append(BEL)

    def debug(self, message: str) -> None:
        """Log `message` in debug mode."""
        if not self.options.debug:
            return
        self.host.log(message)

    # ---- levels and queues ------------------------------------------------

    def reset_level(self) -> None:
        """Go to the starting level."""
        self.level = 0
        self.goal = 0
        self.lines_completed = 0
        while self.level < self.starting_level:
            self.increment_level()
        self.ticker_level = self.starting_level
        if not self.ticker_running:
            self.ticker_remaining = FALL_SPEED[self.ticker_speed_level()]

    def level_up(self) -> None:
        """Go to the next level, and speed up below the top level."""
        self.increment_level()
        if self.level < LEVEL_MAX:
            self.ticker_level += 1

    def increment_level(self) -> None:
        """Raise the level; the Variable Goal System asks 5 more lines for each level."""
        self.level += 1
        self.goal += self.level * 5

    def fill_bag(self) -> None:
        """Shuffle a new bag of the seven pieces."""
        self.bag = self.rng.shuffle([O_PIECE, I_PIECE, T_PIECE, L_PIECE, J_PIECE, S_PIECE, Z_PIECE])

    def feed_next_queue(self) -> None:
        """Move the next piece of the bag to the end of the next queue."""
        if not self.bag:
            self.fill_bag()
        self.next_queue.append(self.bag[0])
        self.bag = self.bag[1:]

    def get_next(self) -> None:
        """Deal the head of the next queue."""
        self.generate_piece(self.next_queue[0])
        if not self.new_piece_location_ok(self.current_x, self.current_y):
            self.gameover_now()
        self.show_current()

        self.clear_next()
        self.next_queue = self.next_queue[1:]
        self.feed_next_queue()
        self.show_next()

    def hold_piece(self) -> None:
        """Swap the current piece with the held one."""
        # A piece must lock down between holds.
        if self.already_hold:
            return
        self.already_hold = True

        self.clear_current()
        self.clear_ghost()

        if self.hold_queue == EMPTY:
            self.hold_queue = self.current_piece
            self.get_next()
            self.show_hold()
            return
        self.clear_hold()

        held = self.hold_queue
        self.hold_queue = self.current_piece
        self.generate_piece(held)
        self.show_hold()

    def generate_piece(self, piece: int) -> None:
        """Put a new `piece` in play at the spawn position."""
        self.current_piece = piece
        self.current_rotation = NORTH
        self.current_x = START_X
        self.current_y = START_Y + 1  # so that update_location sees a new lowest line
        self.lowest_line = self.current_y
        self.lands_on = False
        self.update_location(START_X, START_Y, rotated=False)

        self.current_tspin = ACTION_NONE
        self.show_ghost()

    # ---- rules ------------------------------------------------------------

    def what_type_tspin(self, pos_x: int, pos_y: int, rotation: int, rpoint: int) -> int:
        """Return the kind of T-Spin a T piece put at (pos_x, pos_y) by rotation point `rpoint` makes."""
        # Rotation point 5 into the slot is always a full T-Spin.
        if rpoint >= 5:  # noqa: PLR2004 -- the fifth rotation point
            return ACTION_TSPIN

        sides = T_SIDES[rotation]
        touched = [False, False, False, False]
        for i in range(4):
            sx = pos_x + sides[i * 2]
            sy = pos_y - sides[i * 2 + 1]
            if sx < 0 or sx >= PLAYFIELD_W or sy < 0:
                touched[i] = True
            else:
                touched[i] = self.field[sy][sx] != EMPTY
        a = touched[0]
        b = touched[1]
        c = touched[2]
        d = touched[3]

        if a and b and (c or d):
            return ACTION_TSPIN
        if c and d and (a or b):
            return ACTION_MINI_TSPIN
        return ACTION_NONE

    def new_piece_location_ok(self, x_test: int, y_test: int) -> bool:
        """Return whether the current piece fits at (x_test, y_test)."""
        minos = MINOS[self.current_piece][self.current_rotation]
        for i in range(0, 8, 2):
            x = x_test + minos[i]
            y = y_test - minos[i + 1]
            if y < 0 or x < 0 or x >= PLAYFIELD_W:
                return False
            if y <= BUFFER_ZONE_Y and self.field[y][x] != EMPTY:
                return False
        return True

    def flatten_playfield(self) -> None:
        """Copy the current piece into the playfield."""
        minos = MINOS[self.current_piece][self.current_rotation]
        for i in range(0, 8, 2):
            x = self.current_x + minos[i]
            y = self.current_y - minos[i + 1]
            if y <= BUFFER_ZONE_Y:
                self.field[y][x] = self.current_piece

    def line_completed(self, y: int) -> bool:
        """Return whether row `y` is full."""
        row = self.field[y]
        return all(row[x] != EMPTY for x in range(PLAYFIELD_W))

    def process_complete_lines(self, y_min: int, y_max: int) -> None:
        """Clear the full rows in y_min..y_max and move the rows above down."""
        self.completed_lines = []
        self.perfect_clear = False
        for y in range(max(y_min, 0), y_max + 1):
            if self.line_completed(y):
                self.completed_lines.append(y)
        if not self.completed_lines:
            return

        if self.completed_lines[0] == 0:
            self.perfect_clear = True

        pending = 1  # the next completed line to skip
        y = self.completed_lines[0]
        yi = y
        while y < BUFFER_ZONE_Y:
            y += 1
            if pending < len(self.completed_lines) and self.completed_lines[pending] == y:
                pending += 1
                continue
            for x in range(PLAYFIELD_W):
                c = self.field[y][x]
                self.field[yi][x] = c
                if c != EMPTY:
                    self.perfect_clear = False
            yi += 1
        self.free_playfield(yi)

    def what_action(self, lines: int) -> int:
        """Return the action that clearing `lines` rows with the current piece makes."""
        action = LINE_ACTIONS[lines] if lines < len(LINE_ACTIONS) else ACTION_NONE
        if self.current_piece != T_PIECE:
            return action
        if self.current_tspin == ACTION_TSPIN:
            return TSPIN_ACTIONS.get(action, action)
        if self.current_tspin == ACTION_MINI_TSPIN:
            return MINI_TSPIN_ACTIONS.get(action, action)
        return action

    def process_fallen_piece(self) -> None:
        """Lock the current piece into the playfield, then score and animate what it cleared."""
        if self.perfect_clear:
            self.clear_perfect_clear()
        self.flatten_playfield()

        self.process_complete_lines(self.current_y - 4, self.current_y)
        lines = self.completed_lines
        action = self.what_action(len(lines))

        if self.update_score_on_completion(action):
            self.draw_action(flash=True)

        self.flash_current()
        self.flush_screen()
        self.host.sleep(0.03)

        self.show_current()
        self.draw_action(flash=False)
        self.flush_screen()

        if not clears_lines(action):
            return

        self.release_input()
        self.beep()

        if self.perfect_clear:
            self.flash_perfect_clear()
        self.flash_line(lines)
        self.flush_screen()
        self.host.sleep(0.045)

        if self.perfect_clear:
            self.draw_perfect_clear()
        self.clear_line(lines)
        self.flush_screen()
        self.host.sleep(0.5)

        self.capture_input()
        self.redraw_playfield()
        if self.perfect_clear:
            self.draw_perfect_clear()

    def update_score_on_drop(self, action: int, lines: int) -> None:
        """Score a soft drop, or a hard drop of `lines` rows."""
        factor = SCORE_FACTOR[action]
        self.score += factor * lines if action == ACTION_HARD_DROP else factor

        self.set_bold()
        self.set_color(self.theme.score)
        self.xyprint(SCORE_X + 1, SCORE_Y + 1, str(self.score))
        self.reset_colors()

    def update_score_on_completion(self, action: int) -> bool:  # noqa: C901, PLR0912 -- the scoring rules of shtris
        """Score `action`; return whether the actions shown on the left changed."""
        factor = SCORE_FACTOR[action]
        score_to_add = 0
        lines_to_add = 0
        updated = False

        if action != ACTION_NONE:
            score_to_add = self.level * factor
            lines_to_add = factor // 100
            self.last_actions = ACTION_LABELS[action]
            updated = True

        # Only a Single, Double or Triple breaks a Back-to-Back sequence.
        if action in (ACTION_SINGLE, ACTION_DOUBLE, ACTION_TRIPLE):
            self.b2b_sequence_continues = False

        new_combo = self.combo_counter + 1 if clears_lines(action) else -1

        # The first clear of a Back-to-Back sequence gets no bonus.
        if action in (
            ACTION_QUAD,
            ACTION_TSPIN_SINGLE,
            ACTION_TSPIN_DOUBLE,
            ACTION_TSPIN_TRIPLE,
            ACTION_MINI_TSPIN_SINGLE,
        ):
            if self.b2b_sequence_continues:
                score_to_add += score_to_add // 2
                lines_to_add += lines_to_add // 2
                self.last_actions = self.last_actions + "::Back-to-Back"
                updated = True
            self.b2b_sequence_continues = True

        if self.perfect_clear:
            if action == ACTION_SINGLE:
                score_to_add += SCORE_FACTOR_SINGLE_LINE_PERFECT_CLEAR * self.level
            elif action in (ACTION_DOUBLE, ACTION_MINI_TSPIN_DOUBLE, ACTION_TSPIN_DOUBLE):
                score_to_add += SCORE_FACTOR_DOUBLE_LINE_PERFECT_CLEAR * self.level
            elif action in (ACTION_TRIPLE, ACTION_TSPIN_TRIPLE):
                score_to_add += SCORE_FACTOR_TRIPLE_LINE_PERFECT_CLEAR * self.level
            elif action == ACTION_QUAD:
                score_to_add += SCORE_FACTOR_QUAD_PERFECT_CLEAR * self.level

        if new_combo != self.combo_counter:
            self.combo_counter = new_combo
            # drop the first field (the REN line)
            idx = self.last_actions.find(":")
            self.last_actions = self.last_actions[idx + 1 :] if idx >= 0 else ""
            if self.combo_counter > 0:
                score_to_add += SCORE_FACTOR_COMBO * self.combo_counter * self.level
                self.last_actions = f"{self.combo_counter} REN:{self.last_actions}"
            else:
                self.last_actions = ":" + self.last_actions

        self.score += score_to_add
        self.lines_completed += lines_to_add
        if self.lines_completed >= self.goal:
            self.level_up()

        self.draw_score()
        return updated

    def update_location(self, new_x: int, new_y: int, *, rotated: bool) -> None:
        """Move the current piece to (new_x, new_y) and run the lock down rules."""
        lowest = new_y - LOWEST[self.current_piece][self.current_rotation]
        if lowest < self.lowest_line:
            # fell below the lowest row reached so far
            self.manipulation_counter = 0
            self.lock_phase = False
            self.lowest_line = lowest

        if self.perfect_clear and new_y - 4 < PLAYFIELD_H // 2:
            self.perfect_clear = False
            self.clear_perfect_clear()

        if not self.new_piece_location_ok(new_x, new_y - 1):
            if rotated or not self.lands_on:
                self.lands_on = True
                self.wakeup_lockdown_timer()
                if not self.lock_phase:
                    self.restart_lockdown_timer()
                    self.lock_phase = True
                # Out of moves: lock down on the first surface touched.
                if not self.can_manipulate():
                    self.lockdown()
        else:
            if self.lands_on:
                self.stop_lockdown_timer()  # lifted off the surface
            self.lands_on = False

        self.current_x = new_x
        self.current_y = new_y

    def on_manipulation(self) -> None:
        """Count a move or rotation against the lock down rule."""
        if self.lockdown_rule == LOCKDOWN_RULE_INFINITE:
            if self.lock_phase:
                self.restart_lockdown_timer()
        elif (
            self.lockdown_rule == LOCKDOWN_RULE_EXTENDED and self.manipulation_counter < LOCKDOWN_ALLOWED_MANIPULATIONS
        ):
            self.manipulation_counter += 1
            if self.manipulation_counter == LOCKDOWN_ALLOWED_MANIPULATIONS:
                self.lockdown()
            elif self.lock_phase:
                self.restart_lockdown_timer()

    def can_manipulate(self) -> bool:
        """Return whether the lock down rule still allows a move or rotation."""
        return not (
            self.lockdown_rule == LOCKDOWN_RULE_EXTENDED and self.manipulation_counter >= LOCKDOWN_ALLOWED_MANIPULATIONS
        )

    def move_piece(self, new_x: int, new_y: int) -> bool:
        """Move the current piece to (new_x, new_y) if it fits; return whether it did."""
        if not self.new_piece_location_ok(new_x, new_y):
            return False
        self.clear_current()
        self.update_location(new_x, new_y, rotated=False)
        self.update_ghost()
        self.show_current()
        return True

    def lockout(self) -> bool:
        """Return whether the whole piece locked above the visible playfield (Lock Out)."""
        minos = MINOS[self.current_piece][self.current_rotation]
        return all(self.current_y - minos[i + 1] >= PLAYFIELD_H for i in range(0, 8, 2))

    def lockdown(self) -> None:
        """Lock the current piece if it rests on a surface, then deal the next one."""
        if not self.lock_phase:
            return
        if self.new_piece_location_ok(self.current_x, self.current_y - 1):
            return

        self.lock_phase = False

        self.stop_ticker()
        self.stop_lockdown_timer()

        self.process_fallen_piece()

        if self.lockout():
            self.gameover_now()
            return

        self.get_next()
        if self.already_hold:
            self.already_hold = False
            self.show_hold()

        self.wakeup_ticker()

    def toggle_pause(self) -> None:
        """Pause, or resume after a countdown."""
        if self.pause:
            self.release_input()
            self.ready()
            self.capture_input()

            self.redraw_playfield()
            self.show_ghost()
            self.show_current()
            self.show_next()
            self.show_hold()
            self.pause = False
            self.wakeup_ticker()
            if self.lock_phase:
                self.wakeup_lockdown_timer()
            return

        self.stop_ticker()
        if self.lock_phase:
            self.stop_lockdown_timer()
        self.draw_pause()
        self.clear_next()
        self.clear_hold()
        self.pause = True

    def rotate_classic(self, direction: int) -> bool:
        """Rotate in place, without kicks; return whether it fit."""
        old_rotation = self.current_rotation
        new_rotation = (old_rotation + direction + 4) % 4
        self.current_rotation = new_rotation
        if self.new_piece_location_ok(self.current_x, self.current_y):
            if self.current_piece == T_PIECE:
                self.current_tspin = self.what_type_tspin(self.current_x, self.current_y, new_rotation, 0)
            self.current_rotation = old_rotation
            self.clear_current()
            self.current_rotation = new_rotation
            self.update_ghost()
            self.show_current()
            return True
        self.current_rotation = old_rotation
        return False

    def rotate_super(self, direction: int) -> bool:
        """Rotate with the kicks of the Super Rotation System; return whether a rotation point fit."""
        old_rotation = self.current_rotation
        new_rotation = (old_rotation + direction + 4) % 4
        self.current_rotation = new_rotation

        shifts = RSHIFTS[self.current_piece][old_rotation]
        offset = 2 if direction == 1 else 0
        for point in range(5):
            sx = shifts[point * 4 + offset]
            sy = shifts[point * 4 + offset + 1]
            if sx == SKIP:
                continue
            new_x = self.current_x + sx
            new_y = self.current_y + sy
            if not self.new_piece_location_ok(new_x, new_y):
                continue
            if self.current_piece == T_PIECE:
                self.current_tspin = self.what_type_tspin(new_x, new_y, new_rotation, point + 1)
            self.current_rotation = old_rotation
            self.clear_current()
            self.current_rotation = new_rotation
            self.update_location(new_x, new_y, rotated=True)
            self.update_ghost()
            self.show_current()
            return True

        self.current_rotation = old_rotation
        return False

    def rotate(self, direction: int) -> bool:
        """Rotate clockwise (1) or counterclockwise (-1) under the chosen rotation system."""
        if self.classic_rotation:
            return self.rotate_classic(direction)
        return self.rotate_super(direction)

    def move_right(self) -> None:
        """Move the current piece one column right."""
        if self.can_manipulate() and self.move_piece(self.current_x + 1, self.current_y):
            self.on_manipulation()

    def move_left(self) -> None:
        """Move the current piece one column left."""
        if self.can_manipulate() and self.move_piece(self.current_x - 1, self.current_y):
            self.on_manipulation()

    def rotate_cw(self) -> None:
        """Rotate the current piece clockwise."""
        if self.can_manipulate() and self.rotate(1):
            self.on_manipulation()

    def rotate_ccw(self) -> None:
        """Rotate the current piece counterclockwise."""
        if self.can_manipulate() and self.rotate(-1):
            self.on_manipulation()

    def fall(self) -> None:
        """Drop the current piece one row, as the ticker does."""
        self.move_piece(self.current_x, self.current_y - 1)

    def soft_drop(self) -> None:
        """Drop the current piece one row and score it."""
        if self.move_piece(self.current_x, self.current_y - 1):
            self.update_score_on_drop(ACTION_SOFT_DROP, 0)

    def drop_distance(self, x: int, y: int) -> int:
        """Return how many rows the current piece at (x, y) can fall."""
        steps = 1
        while self.new_piece_location_ok(x, y - steps):
            steps += 1
        return steps - 1

    def hard_drop(self) -> None:
        """Drop the current piece to the bottom and lock it at once."""
        steps = self.drop_distance(self.current_x, self.current_y)
        self.update_score_on_drop(ACTION_HARD_DROP, steps)
        self.move_piece(self.current_x, self.current_y - steps)
        self.lockdown()

    # ---- drawing ------------------------------------------------------------

    def redraw_playfield(self) -> None:
        """Draw every cell of the visible playfield."""
        last = -1
        for y in range(PLAYFIELD_H):
            self.xyprint(PLAYFIELD_X, PLAYFIELD_Y + PLAYFIELD_H - y - 1, "")
            for x in range(PLAYFIELD_W):
                c = self.field[y][x]
                if c != last:
                    last = c
                    self.set_piece_color(c)
                self.puts_screen(EMPTY_CELL if c == EMPTY else FILLED_CELL)
        self.reset_colors()

    def draw_piece(self, posx: int, posy: int, piece: int, rotation: int, content: str) -> None:
        """Draw a piece at screen position (posx, posy)."""
        minos = MINOS[piece][rotation]
        for i in range(0, 8, 2):
            self.xyprint(posx + minos[i] * 2, posy + minos[i + 1], content)

    def draw_playfield_piece(self, posx: int, posy: int, piece: int, rotation: int, content: str) -> None:
        """Draw a piece at playfield position (posx, posy), clipped to the field."""
        minos = MINOS[piece][rotation]
        for i in range(0, 8, 2):
            x = posx + minos[i]
            y = PLAYFIELD_H - 1 - posy + minos[i + 1]
            if 0 <= y < PLAYFIELD_H and 0 <= x < PLAYFIELD_W:
                self.xyprint(PLAYFIELD_X + x * 2, PLAYFIELD_Y + y, content)

    def show_current(self) -> None:
        """Draw the current piece."""
        self.set_piece_color(self.current_piece)
        self.draw_playfield_piece(
            self.current_x, self.current_y, self.current_piece, self.current_rotation, FILLED_CELL
        )
        self.reset_colors()

    def flash_current(self) -> None:
        """Draw the current piece in reverse video, as it locks."""
        self.set_reverse()
        self.set_color(self.theme.flash)
        self.draw_playfield_piece(self.current_x, self.current_y, self.current_piece, self.current_rotation, DRY_CELL)
        self.reset_colors()

    def clear_current(self) -> None:
        """Erase the current piece."""
        self.draw_playfield_piece(self.current_x, self.current_y, self.current_piece, self.current_rotation, EMPTY_CELL)

    def show_ghost(self, y: int | None = None) -> None:
        """Draw the ghost under the current piece; `y` skips the drop search."""
        self.ghost_y = self.current_y - self.drop_distance(self.current_x, self.current_y) if y is None else y
        self.ghost_piece = self.current_piece
        self.ghost_x = self.current_x
        self.ghost_rotation = self.current_rotation

        self.set_ghost_color(self.current_piece)
        self.draw_playfield_piece(self.ghost_x, self.ghost_y, self.ghost_piece, self.ghost_rotation, GHOST_CELL)
        self.reset_colors()

    def clear_ghost(self) -> None:
        """Erase the ghost."""
        if self.ghost_piece == EMPTY:
            return
        self.draw_playfield_piece(self.ghost_x, self.ghost_y, self.ghost_piece, self.ghost_rotation, EMPTY_CELL)

    def update_ghost(self) -> None:
        """Move the ghost under the current piece, if it moved."""
        new_y = self.current_y - self.drop_distance(self.current_x, self.current_y)
        if (
            self.ghost_x == self.current_x
            and self.ghost_y == new_y
            and self.ghost_piece == self.current_piece
            and self.ghost_rotation == self.current_rotation
        ):
            return

        self.clear_ghost()
        self.show_ghost(new_y)

    def flash_line(self, lines: list[int]) -> None:
        """Draw the cleared rows in reverse video."""
        self.set_reverse()
        self.set_underline()
        self.set_color(self.theme.flash)
        line = DRY_CELL * PLAYFIELD_W
        for row in lines:
            self.xyprint(PLAYFIELD_X, PLAYFIELD_Y + PLAYFIELD_H - 1 - row, line)
        self.reset_colors()

    def clear_line(self, lines: list[int]) -> None:
        """Draw the cleared rows empty."""
        self.set_piece_color(EMPTY)
        line = EMPTY_CELL * PLAYFIELD_W
        for row in lines:
            self.xyprint(PLAYFIELD_X, PLAYFIELD_Y + PLAYFIELD_H - 1 - row, line)
        self.reset_colors()

    def show_next(self) -> None:
        """Draw the next queue."""
        y = NEXT_Y
        for piece in self.next_queue:
            self.set_piece_color(piece)
            self.draw_piece(NEXT_X, y, piece, NORTH, FILLED_CELL)
            y += 3
        self.reset_colors()

    def clear_next(self) -> None:
        """Erase the next queue."""
        y = NEXT_Y
        for piece in self.next_queue:
            self.draw_piece(NEXT_X, y, piece, NORTH, "  ")
            y += 3

    def show_hold(self) -> None:
        """Draw the held piece, dimmed while it cannot be swapped back."""
        if self.hold_queue == EMPTY:
            return
        if self.already_hold:
            self.set_color(self.theme.hold)
            self.draw_piece(HOLD_X, HOLD_Y, self.hold_queue, NORTH, INACTIVE_CELL)
        else:
            self.set_piece_color(self.hold_queue)
            self.draw_piece(HOLD_X, HOLD_Y, self.hold_queue, NORTH, FILLED_CELL)
        self.reset_colors()

    def clear_hold(self) -> None:
        """Erase the held piece."""
        if self.hold_queue == EMPTY:
            return
        self.draw_piece(HOLD_X, HOLD_Y, self.hold_queue, NORTH, "  ")

    def draw_scoreboard(self) -> None:
        """Draw the labels of the scoreboard."""
        self.set_bold()
        self.set_color(self.theme.score)
        self.xyprint(SCORE_X, SCORE_Y, "│SCORE:")
        self.xyprint(SCORE_X, SCORE_Y + 1, "│")
        self.xyprint(SCORE_X, SCORE_Y + 2, "│")
        self.xyprint(SCORE_X, SCORE_Y + 3, "│LINES")
        self.xyprint(SCORE_X, SCORE_Y + 4, "│LEVEL")
        self.xyprint(SCORE_X, SCORE_Y + 5, "│GOAL")
        self.reset_colors()

    def draw_score(self) -> None:
        """Draw the score, the lines, the level and the goal."""
        self.set_bold()
        self.set_color(self.theme.score)
        self.xyprint(SCORE_X + 1, SCORE_Y + 1, str(self.score))
        self.xyprint(SCORE_X + 8, SCORE_Y + 3, f"{self.lines_completed:>4}")
        self.xyprint(SCORE_X + 8, SCORE_Y + 4, f"{self.level:>4}")
        self.xyprint(SCORE_X + 8, SCORE_Y + 5, f"{self.goal:>4}")
        self.reset_colors()

    def draw_action(self, *, flash: bool) -> None:
        """Show last_actions: REN, blank, action, sub action, blank, Back-to-Back."""
        self.set_bold()
        self.set_color(self.theme.score)
        fields = self.last_actions.split(":")
        for i in range(6):
            text = fields[i] if i < len(fields) else ""
            if flash:
                text = "█" * len(text)
            self.xyprint(SCORE_X, SCORE_Y + 7 + i, f"{' ' + text:<13}")
        self.reset_colors()

    def draw_border(self) -> None:
        """Draw the border of the playfield."""
        self.set_bold()
        self.set_color(self.theme.border)
        x1 = PLAYFIELD_X - 1
        x2 = PLAYFIELD_X + PLAYFIELD_W * 2
        y1 = PLAYFIELD_Y - 1
        y2 = PLAYFIELD_Y + PLAYFIELD_H

        for i in range(PLAYFIELD_H):
            self.xyprint(x1, PLAYFIELD_Y + i, "│")
            self.xyprint(x2, PLAYFIELD_Y + i, "│")
        for i in range(PLAYFIELD_W):
            x = PLAYFIELD_X + i * 2
            self.xyprint(x, y1, "──")
            self.xyprint(x, y2, "──")
        self.xyprint(x1, y1, "┌")
        self.xyprint(x2, y1, "┐")
        self.xyprint(x1, y2, "└")
        self.xyprint(x2, y2, "┘")
        self.reset_colors()

    def draw_help(self) -> None:
        """Draw the key help, or blank it out while it is off."""
        self.set_bold()
        self.set_color(self.theme.help)
        y = HELP_Y
        for line in HELP_LINES:
            self.xyprint(HELP_X, y, line if self.help_on else " " * len(line))
            y += 1
        self.reset_colors()

    def draw_pause(self) -> None:
        """Hide the playfield behind PAUSE."""
        line = "  " * PLAYFIELD_W
        for y in range(PLAYFIELD_H):
            self.xyprint(PLAYFIELD_X, PLAYFIELD_Y + y, line)
        self.set_bold()
        self.xyprint(CENTER_X - 3, CENTER_Y, "PAUSE")
        self.reset_colors()

    def flash_perfect_clear(self) -> None:
        """Draw PERFECT CLEAR in reverse video."""
        self.set_reverse()
        self.draw_perfect_clear()

    def draw_perfect_clear(self) -> None:
        """Draw PERFECT CLEAR."""
        self.set_bold()
        self.xyprint(CENTER_X - 3, CENTER_Y, "PERFECT")
        self.xyprint(CENTER_X - 2, CENTER_Y + 1, "CLEAR")
        self.reset_colors()

    def clear_perfect_clear(self) -> None:
        """Erase PERFECT CLEAR."""
        line = EMPTY_CELL * PLAYFIELD_W
        self.xyprint(PLAYFIELD_X, CENTER_Y, line)
        self.xyprint(PLAYFIELD_X, CENTER_Y + 1, line)

    def refresh_screen(self) -> None:
        """Clear and redraw the whole screen."""
        self.clear_screen()
        self.redraw_screen()

    def redraw_screen(self) -> None:
        """Draw every part of the screen."""
        self.draw_help()  # first: help is the lowest layer
        self.show_next()
        self.show_hold()
        self.draw_scoreboard()
        self.draw_score()
        self.draw_action(flash=False)
        self.draw_border()
        self.redraw_playfield()
        if self.current_piece == EMPTY:
            return
        self.show_ghost()
        self.show_current()

    def toggle_help(self) -> None:
        """Show or hide the key help."""
        self.help_on = not self.help_on
        self.draw_help()

    def toggle_beep(self) -> None:
        """Turn beeps on or off, and beep if they are on."""
        self.beep_on = not self.beep_on
        self.beep()

    def toggle_color(self) -> None:
        """Turn colors on or off."""
        self.no_color = not self.no_color
        self.redraw_screen()

    def gameover_now(self) -> None:
        """End the game because a piece does not fit."""
        self.gameover = True
        self.quit()

    def quit(self) -> None:
        """End the game."""
        self.running = False
        self.xyprint(CENTER_X - 5, CENTER_Y, "Game Over!")
        self.flush_screen()

    def free_playfield(self, start: int) -> None:
        """Empty the rows from `start` up."""
        for y in range(start, BUFFER_ZONE_Y + 1):
            for x in range(PLAYFIELD_W):
                self.field[y][x] = EMPTY

    def ready(self) -> None:
        """Show READY for a second, then count down from 3."""
        self.xyprint(CENTER_X - 3, CENTER_Y, "READY")
        self.flush_screen()
        self.host.sleep(1.0)
        for i in range(3, 0, -1):
            self.xyprint(CENTER_X - 1, CENTER_Y + 1, str(i))
            self.flush_screen()
            self.host.sleep(1.0)
