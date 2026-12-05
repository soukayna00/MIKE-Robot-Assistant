
import time

from behavior import Behavior

behavior = Behavior()

# Shorter timeouts for testing only.
behavior.BORED_TIMEOUT = 15
behavior.SLEEP_TIMEOUT = 30

behavior.start()

try:

    print("Testing idle behavior...")
    behavior.set_state("idle")

    time.sleep(35)

    print("Waking Mike...")
    behavior.activity()
    behavior.set_state("curious")

    time.sleep(3)

    print("Testing listening...")
    behavior.set_state("listening")

    time.sleep(5)

    print("Testing thinking...")
    behavior.set_state("thinking")

    time.sleep(5)

    print("Testing speaking...")
    behavior.set_state("speaking")

    time.sleep(5)

    print("Returning to idle...")
    behavior.set_state("idle")

    time.sleep(10)

finally:

    behavior.close()
