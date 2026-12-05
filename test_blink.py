
import time

from display_client import (
    start_display,
    show,
    stop_display
)

start_display()

try:

    print("Testing neutral...")
    show("neutral")
    time.sleep(3)

    print("Testing closed eyes...")
    show("blink")
    time.sleep(2)

    print("Opening eyes...")
    show("neutral")
    time.sleep(3)

    print("\nTesting natural blinking...")

    for i in range(5):

        print(f"Blink {i + 1}/5")

        show("blink")
        time.sleep(0.15)

        show("neutral")
        time.sleep(3)

    print("\nBlink test completed!")

finally:

    stop_display()
