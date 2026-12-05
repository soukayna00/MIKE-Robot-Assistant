import subprocess
import json
import threading
import atexit
from pathlib import Path

ROOT = Path(__file__).parent
PYTHON = ROOT / ".venv-onnx" / "Scripts" / "python.exe"
SCRIPT = ROOT / "voice_onnx.py"

process = None
lock = threading.RLock()
write_lock = threading.Lock()


def start_voice():
    global process

    with lock:
        if process is not None and process.poll() is None:
            return

        print("Starting ONNX voice engine...")

        process = subprocess.Popen(
            [str(PYTHON), "-u", str(SCRIPT)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1
        )

        while True:
            line = process.stdout.readline()

            if not line:
                raise RuntimeError("Voice engine failed to start")

            if line.strip() == "TTS_READY":
                print("ONNX voice ready!")
                return


def send_command(command):
    with lock:
        start_voice()

        with write_lock:
            process.stdin.write(json.dumps(command) + "\n")
            process.stdin.flush()

        while True:
            line = process.stdout.readline()

            if not line:
                raise RuntimeError("Voice engine disconnected")

            status = line.strip()

            if status == "TTS_DONE":
                return

            if status == "TTS_ERROR":
                raise RuntimeError("Voice synthesis failed")


def speak(text):
    if text.strip():
        send_command({
            "action": "speak",
            "text": text
        })


def wait_voice():
    send_command({"action": "wait"})


def interrupt_voice():
    # No reply: the worker handles this outside its synthesis loop.
    with write_lock:
        p = process
        if p is not None and p.poll() is None:
            p.stdin.write(json.dumps({"action": "interrupt"}) + "\n")
            p.stdin.flush()


def stop_voice():
    global process

    with lock:
        if process is None:
            return

        try:
            if process.poll() is None:
                process.stdin.write(
                    json.dumps({"action": "exit"}) + "\n"
                )
                process.stdin.flush()
                process.wait(timeout=10)

        except Exception:
            if process.poll() is None:
                process.kill()
                process.wait()

        finally:
            process = None


atexit.register(stop_voice)
