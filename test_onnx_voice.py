import time
import sounddevice as sd

from pathlib import Path
from kokoro_onnx import Kokoro

ROOT = Path(__file__).parent

MODEL = ROOT / "models/kokoro/kokoro-v1.0.onnx"
VOICES = ROOT / "models/kokoro/voices-v1.0.bin"

print("Loading Kokoro ONNX...")

start = time.perf_counter()

kokoro = Kokoro(
    str(MODEL),
    str(VOICES)
)

print(
    f"Model loaded in "
    f"{time.perf_counter() - start:.2f}s"
)

while True:

    text = input("\nYou: ").strip()

    if text.lower() in {"exit", "quit"}:
        break

    if not text:
        continue

    start = time.perf_counter()

    samples, sample_rate = kokoro.create(
        text,
        voice="am_onyx",
        speed=0.95,
        lang="en-us"
    )

    synthesis_time = time.perf_counter() - start

    audio_duration = len(samples) / sample_rate

    print(f"Synthesis: {synthesis_time:.2f}s")
    print(f"Audio duration: {audio_duration:.2f}s")

    print(
        f"Real-time factor: "
        f"{synthesis_time / audio_duration:.2f}"
    )

    sd.play(samples, sample_rate)
    sd.wait()