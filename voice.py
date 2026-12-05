
import subprocess
import json
import atexit
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

TTS_PYTHON = (
    BASE_DIR / ".venv-tts" / "Scripts" / "python.exe"
)

TTS_SCRIPT = BASE_DIR / "voice_ai.py"

process = None


def wait_for(expected):
    while True:
        line = process.stdout.readline()

        if not line:
            raise RuntimeError("Kokoro process stopped.")

        status = line.strip()

        if status == expected:
            return

        if status == "TTS_ERROR":
            raise RuntimeError("Speech generation failed.")


def start_voice():
    global process

    if process is not None and process.poll() is None:
        return

    print("Starting AI voice engine...")

    process = subprocess.Popen(
        [
            str(TTS_PYTHON),
            "-u",
            str(TTS_SCRIPT)
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1
    )

    wait_for("TTS_READY")

    print("AI voice engine ready!")


def speak(text):
    start_voice()

    message = json.dumps({"text": text})

    process.stdin.write(message + "\n")
    process.stdin.flush()

    wait_for("TTS_DONE")


def stop_voice():
    global process

    if process is not None:
        try:
            if process.poll() is None:
                process.stdin.write(
                    json.dumps({"command": "exit"}) + "\n"
                )
                process.stdin.flush()
                process.wait(timeout=5)

        except Exception:
            process.kill()

        finally:
            process = None


atexit.register(stop_voice)


if __name__ == "__main__":
    speak("My voice engine is now online.")
    speak("I no longer need to restart every time I speak.")
    speak("Look at me. I am evolving.")
