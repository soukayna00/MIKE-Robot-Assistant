import subprocess
import sys
import json
import atexit
import threading

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DISPLAY_SCRIPT = BASE_DIR / "display_worker.py"

process = None

lock = threading.RLock()


def wait_for(expected):

    while True:

        line = process.stdout.readline()

        if not line:

            raise RuntimeError(
                "Display process stopped."
            )

        try:

            message = json.loads(line)

        except json.JSONDecodeError:

            print(line.strip())
            continue

        status = message.get("status")

        if status == expected:

            return message

        if status == "DISPLAY_ERROR":

            raise RuntimeError(
                message.get(
                    "error",
                    "Unknown display error"
                )
            )


def start_display():

    global process

    with lock:

        if process is not None:

            if process.poll() is None:
                return

        print("Starting Bluetooth display engine...")

        process = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(DISPLAY_SCRIPT)
            ],
            cwd=str(BASE_DIR),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1
        )

        try:

            wait_for("DISPLAY_READY")

        except Exception:

            stop_display()
            raise

        print("Bluetooth display engine ready!")


def show(emotion):

    with lock:

        start_display()

        message = json.dumps({
            "emotion": emotion
        })

        process.stdin.write(message + "\n")

        process.stdin.flush()

        wait_for("DISPLAY_DONE")


def stop_display():

    global process

    with lock:

        if process is None:
            return

        try:

            if process.poll() is None:

                process.stdin.write(
                    json.dumps({
                        "command": "exit"
                    }) + "\n"
                )

                process.stdin.flush()

                process.wait(timeout=10)

        except Exception:

            process.kill()
            process.wait()

        finally:

            process = None


atexit.register(stop_display)