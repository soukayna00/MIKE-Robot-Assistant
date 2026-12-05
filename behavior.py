
import threading
import time
import random

from display_client import (
    start_display,
    show,
    stop_display
)


class Behavior:

    # ======================================
    # CONFIGURATION
    # ======================================

    BLINK_MIN = 3
    BLINK_MAX = 7
    BLINK_DURATION = 0.15

    WINK_PROBABILITY = 0.08
    WINK_DURATION = 0.35

    BORED_TIMEOUT = 60
    SLEEP_TIMEOUT = 300

    EXPRESSIONS = {
        "idle": "neutral",
        "neutral": "neutral",
        "listening": "listening",
        "thinking": "thinking",
        "speaking": "speaking",
        "happy": "happy",
        "sad": "sad",
        "angry": "angry",
        "excited": "excited",
        "confused": "confused",
        "curious": "curious",
        "laughing": "laughing",
        "bored": "bored",
        "sleeping": "sleeping",
        "blink": "blink",
        "wink": "wink"
    }

    def __init__(self):

        self.state = "idle"

        self.enabled = False
        self.running = False

        self.lock = threading.Lock()
        self.event = threading.Event()

        self.worker = None

        self.last_expression = None
        self.last_activity = time.monotonic()

        # Manual expression override
        self.manual_expression = None
        self.manual_until = None
        self.manual_duration = None
        self.manual_version = 0

        self.next_blink = (
            time.monotonic()
            + self.random_blink_interval()
        )

    # ======================================
    # TIMING
    # ======================================

    def random_blink_interval(self):

        return random.uniform(
            self.BLINK_MIN,
            self.BLINK_MAX
        )

    def schedule_blink(self):

        self.next_blink = (
            time.monotonic()
            + self.random_blink_interval()
        )

    # ======================================
    # STARTUP
    # ======================================

    def start(self):

        if self.running:
            return

        self.running = True

        self.worker = threading.Thread(
            target=self._worker,
            daemon=True,
            name="MikeBehavior"
        )

        self.worker.start()

    # ======================================
    # DISPLAY
    # ======================================

    def _show(self, expression):

        if expression == self.last_expression:
            return True

        try:

            show(expression)

            self.last_expression = expression

            return True

        except Exception as error:

            self.last_expression = None

            print(
                f"Behavior display error: {error}"
            )

            return False

    # ======================================
    # ACTIVITY
    # ======================================

    def activity(self):

        with self.lock:

            self.last_activity = time.monotonic()

        self.event.set()

    def set_state(self, state):

        with self.lock:

            self.state = state

            if state in {
                "thinking",
                "speaking",
                "happy",
                "sad",
                "angry",
                "excited",
                "confused",
                "curious",
                "laughing"
            }:

                self.last_activity = time.monotonic()

        self.event.set()

    def get_state(self):

        with self.lock:

            return self.state

    # ======================================
    # MANUAL DISPLAY COMMANDS
    # ======================================

    def force_expression(
        self,
        expression,
        duration=None
    ):

        if expression not in self.EXPRESSIONS:

            raise ValueError(
                f"Unknown expression: {expression}"
            )

        with self.lock:

            self.manual_expression = expression
            self.manual_duration = duration

            # Start the timer after display activation.
            self.manual_until = None

            self.manual_version += 1

            self.last_activity = time.monotonic()

        self.event.set()

    def clear_expression(self):

        with self.lock:

            self.manual_expression = None
            self.manual_until = None
            self.manual_duration = None

            self.manual_version += 1

            self.state = "idle"
            self.last_activity = time.monotonic()

        self.event.set()

    def is_manual(self):

        with self.lock:

            return self.manual_expression is not None

    # ======================================
    # AUTONOMOUS STATE
    # ======================================

    def effective_state(self):

        with self.lock:

            now = time.monotonic()

            # Manual commands have priority.
            if self.manual_expression is not None:

                if (
                    self.manual_until is None
                    or now < self.manual_until
                ):

                    return self.manual_expression

                # Manual expression expired.
                self.manual_expression = None
                self.manual_until = None
                self.manual_duration = None

                self.last_activity = now

            state = self.state

            inactivity = now - self.last_activity

        if state not in {"idle", "listening"}:

            return state

        if inactivity >= self.SLEEP_TIMEOUT:

            return "sleeping"

        if inactivity >= self.BORED_TIMEOUT:

            return "bored"

        return state

    # ======================================
    # BLINKING AND WINKING
    # ======================================

    def temporary_expression(
        self,
        expression,
        duration
    ):

        if self.is_manual():
            return

        if not self._show(expression):

            self.schedule_blink()
            return

        self.event.wait(duration)

        if self.running:

            state = self.effective_state()

            self._show(
                self.EXPRESSIONS.get(
                    state,
                    "neutral"
                )
            )

        self.schedule_blink()

    def blink(self):

        self.temporary_expression(
            "blink",
            self.BLINK_DURATION
        )

    def wink(self):

        self.temporary_expression(
            "wink",
            self.WINK_DURATION
        )

    # ======================================
    # BACKGROUND BEHAVIOR LOOP
    # ======================================

    def _worker(self):

        try:

            start_display()

            self.enabled = True

            print(
                "Mike's autonomous behavior ready!"
            )

            print(
                "Direct display commands enabled!"
            )

            self.schedule_blink()

            while self.running:

                self.event.clear()

                with self.lock:

                    version = self.manual_version

                state = self.effective_state()

                expression = self.EXPRESSIONS.get(
                    state,
                    "neutral"
                )

                displayed = self._show(expression)

                if displayed:

                    with self.lock:

                        if (
                            version == self.manual_version
                            and self.manual_expression == state
                            and self.manual_duration is not None
                            and self.manual_until is None
                        ):

                            self.manual_until = (
                                time.monotonic()
                                + self.manual_duration
                            )

                now = time.monotonic()

                # Manual commands disable autonomous
                # blinking until they expire.

                if not self.is_manual():

                    if state in {
                        "idle",
                        "listening",
                        "bored"
                    }:

                        if now >= self.next_blink:

                            if (
                                state == "idle"
                                and random.random()
                                < self.WINK_PROBABILITY
                            ):

                                self.wink()

                            else:

                                self.blink()

                    else:

                        self.schedule_blink()

                else:

                    self.schedule_blink()

                # Back off briefly if Bluetooth fails.
                self.event.wait(
                    0.05 if displayed else 1.0
                )

        except Exception as error:

            print(
                f"Behavior unavailable: {error}"
            )

        finally:

            try:

                stop_display()

            except Exception:

                pass

            self.enabled = False
            self.running = False

    # ======================================
    # SHUTDOWN
    # ======================================

    def close(self):

        self.running = False

        self.event.set()

        if self.worker is not None:

            self.worker.join(timeout=10)
