import time

from display_client import (
    start_display,
    show,
    stop_display
)

start_display()

try:
    for face in [
        "neutral",
        "happy",
        "sad",
        "confused",
        "neutral"
    ]:

        start = time.perf_counter()

        show(face)

        elapsed = time.perf_counter() - start

        print(f"{face}: {elapsed:.3f}s")

        time.sleep(1)

finally:
    stop_display()