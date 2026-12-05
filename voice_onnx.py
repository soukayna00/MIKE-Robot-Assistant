import json
import sys
import time
import threading
import queue

from pathlib import Path

import numpy as np

from kokoro_onnx import Kokoro
from audio_player import AudioPlayer


# ==========================================
# CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parent

MODEL = ROOT / "models/kokoro/kokoro-v1.0.onnx"
VOICES = ROOT / "models/kokoro/voices-v1.0.bin"

PRIMARY_VOICE = "am_onyx"
SECONDARY_VOICE = "am_michael"

VOICE_BLEND = 0.35

SPEED = 1.05
VOLUME = 0.95

LANGUAGE = "en-us"

SAMPLE_RATE = 24000

LEADING_SILENCE = 0.035
TRAILING_SILENCE = 0.10


# ==========================================
# LOGGING
# ==========================================

def log(message):

    print(
        message,
        file=sys.stderr,
        flush=True
    )


# ==========================================
# AUDIO PROCESSING
# ==========================================

def process_audio(samples, sample_rate):

    samples = np.asarray(
        samples,
        dtype=np.float32
    ).reshape(-1).copy()

    if not len(samples):
        return samples

    peak = np.max(np.abs(samples))

    threshold = max(
        0.0008,
        peak * 0.008
    )

    active = np.flatnonzero(
        np.abs(samples) > threshold
    )

    if len(active):

        start = max(
            0,
            active[0] - int(
                sample_rate * LEADING_SILENCE
            )
        )

        end = min(
            len(samples),
            active[-1] + int(
                sample_rate * TRAILING_SILENCE
            ) + 1
        )

        samples = samples[start:end].copy()

    samples *= VOLUME

    samples = np.clip(
        samples,
        -0.98,
        0.98
    )

    # Prevent clicks between audio segments.

    fade = min(
        int(sample_rate * 0.005),
        len(samples) // 2
    )

    if fade > 0:

        samples[:fade] *= np.linspace(
            0, 1, fade
        )

        samples[-fade:] *= np.linspace(
            1, 0, fade
        )

    return samples.astype(np.float32)


# ==========================================
# WARM VOICE
# ==========================================

def load_voice(kokoro):

    try:

        primary = kokoro.get_voice_style(
            PRIMARY_VOICE
        )

        secondary = kokoro.get_voice_style(
            SECONDARY_VOICE
        )

        voice = (
            primary * (1 - VOICE_BLEND)
            + secondary * VOICE_BLEND
        )

        kokoro.create(
            "Hey, good to see you.",
            voice=voice,
            speed=SPEED,
            lang=LANGUAGE
        )

        log("Warm voice blend ready.")

        return voice

    except Exception as error:

        log(f"Voice blend fallback: {error}")

        kokoro.create(
            "Hey, good to see you.",
            voice=PRIMARY_VOICE,
            speed=SPEED,
            lang=LANGUAGE
        )

        return PRIMARY_VOICE


# ==========================================
# MAIN VOICE ENGINE
# ==========================================

def main():

    player = None

    try:

        log("Loading Kokoro ONNX...")

        start = time.perf_counter()

        kokoro = Kokoro(
            str(MODEL),
            str(VOICES)
        )

        log(
            f"Model loaded in "
            f"{time.perf_counter() - start:.2f}s"
        )

        voice = load_voice(kokoro)

        player = AudioPlayer(
            sample_rate=SAMPLE_RATE
        )

        log("Continuous audio stream ready.")

        print("TTS_READY", flush=True)


        # ==================================
        # COMMAND LOOP
        # ==================================

        commands = queue.Queue()
        gate = threading.Lock()
        epoch = 0

        def reader():
            nonlocal epoch
            for line in sys.stdin:
                try:
                    command = json.loads(line)
                    with gate:
                        if command.get("action") == "interrupt":
                            epoch += 1
                            player.clear()
                            continue
                        commands.put((epoch, command))
                except Exception as error:
                    log(str(error))
            commands.put((epoch, {"action": "exit"}))

        threading.Thread(target=reader, daemon=True).start()
        while True:
            generation, command = commands.get()
            try:
                action = command.get("action", "speak")
                with gate:
                    stale = generation != epoch
                if stale and action != "exit":
                    print("TTS_DONE", flush=True)
                    continue

                if action == "exit":

                    player.wait()

                    break


                if action == "wait":

                    player.wait()

                    print(
                        "TTS_DONE",
                        flush=True
                    )

                    continue


                if action == "stop":

                    player.clear()

                    print(
                        "TTS_DONE",
                        flush=True
                    )

                    continue


                text = command.get(
                    "text",
                    ""
                ).strip()

                if not text:

                    print(
                        "TTS_DONE",
                        flush=True
                    )

                    continue


                # ==========================
                # SYNTHESIS
                # ==========================

                start = time.perf_counter()

                samples, sample_rate = kokoro.create(
                    text,
                    voice=voice,
                    speed=SPEED,
                    lang=LANGUAGE
                )

                if sample_rate != SAMPLE_RATE:

                    raise RuntimeError(
                        f"Unexpected sample rate: "
                        f"{sample_rate}"
                    )

                samples = process_audio(
                    samples,
                    sample_rate
                )

                synthesis_time = (
                    time.perf_counter() - start
                )

                audio_duration = (
                    len(samples) / sample_rate
                )

                with gate:
                    if generation == epoch:
                        player.enqueue(samples)

                log(
                    f"TTS: {synthesis_time:.2f}s"
                    f" | Audio: {audio_duration:.2f}s"
                )

                # Acknowledge synthesis immediately.
                # Audio continues independently.

                print(
                    "TTS_DONE",
                    flush=True
                )

            except Exception as error:

                log(f"TTS error: {error}")

                print(
                    "TTS_ERROR",
                    flush=True
                )

    finally:

        if player is not None:

            player.close()


if __name__ == "__main__":

    main()
