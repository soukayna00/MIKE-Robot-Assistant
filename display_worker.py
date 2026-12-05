import asyncio
import json
import sys
from contextlib import redirect_stdout

from fast_display import MikeDisplay

def send_status(status, **kwargs):

    message = {
        "status": status,
        **kwargs
    }

    print(
        json.dumps(message),
        flush=True
    )


async def main():

    display = None

    try:

        with redirect_stdout(sys.stderr):

            display = MikeDisplay()

            await display.connect()

        send_status("DISPLAY_READY")

        while True:

            line = await asyncio.to_thread(
                sys.stdin.readline
            )

            if not line:
                break

            try:

                message = json.loads(line)

                if message.get("command") == "exit":
                    break

                emotion = message.get(
                    "emotion",
                    "neutral"
                )

                with redirect_stdout(sys.stderr):

                    await display.show(emotion)

                send_status(
                    "DISPLAY_DONE",
                    emotion=emotion
                )

            except Exception as error:

                send_status(
                    "DISPLAY_ERROR",
                    error=str(error)
                )

    except Exception as error:

        send_status(
            "DISPLAY_ERROR",
            error=str(error)
        )

    finally:

        if display is not None:

            try:

                with redirect_stdout(sys.stderr):

                    await display.disconnect()

            except Exception:
                pass


if __name__ == "__main__":
    asyncio.run(main())