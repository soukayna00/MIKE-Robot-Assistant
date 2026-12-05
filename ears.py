import time
import numpy as np
import sounddevice as sd
import torch

from collections import deque
from faster_whisper import WhisperModel
from silero_vad import load_silero_vad


# ==========================================
# CONFIGURATION
# ==========================================

MODEL_SIZE = "small.en"

SAMPLE_RATE = 16000
BLOCK_SIZE = 512

BLOCK_DURATION = BLOCK_SIZE / SAMPLE_RATE

SPEECH_THRESHOLD = 0.5
END_THRESHOLD = 0.35

SILENCE_DURATION = 1.5

MIN_SPEECH_DURATION = 0.15

MAX_RECORDING = 60

PRE_BUFFER_DURATION = 0.5

START_TRIGGER_BLOCKS = 2

CPU_THREADS = 4


# ==========================================
# LOAD MODELS
# ==========================================

torch.set_num_threads(1)

print("Loading voice activity detection...")

vad_model = load_silero_vad()

print("Voice activity detection ready!")

print("Loading Whisper Small English...")

model = WhisperModel(
    MODEL_SIZE,
    device="cpu",
    compute_type="int8",
    cpu_threads=CPU_THREADS,
    num_workers=1,
    local_files_only=True
)

print("Whisper ready!")


# ==========================================
# SPEECH DETECTION
# ==========================================

def speech_probability(audio):

    tensor = torch.from_numpy(
        audio.astype(np.float32)
    )

    with torch.inference_mode():

        probability = vad_model(
            tensor,
            SAMPLE_RATE
        ).item()

    return probability


# ==========================================
# TRANSCRIPTION
# ==========================================

def transcribe(recording):

    start = time.perf_counter()

    segments, info = model.transcribe(
        recording,

        language="en",

        task="transcribe",

        beam_size=3,

        temperature=0.0,

        condition_on_previous_text=False,

        vad_filter=False,

        without_timestamps=True,

        initial_prompt=(
            "An English conversation with "
            "a personal AI robot named Mike. "
            "The conversation may include "
            "technology, programming, robotics "
            "and everyday topics."
        )
    )

    text = " ".join(
        segment.text
        for segment in segments
    ).strip()

    elapsed = time.perf_counter() - start

    print(
        f"Transcription time: {elapsed:.2f}s"
    )

    return text


# ==========================================
# LISTEN
# ==========================================

def listen(cancel=None, interrupt=False):

    vad_model.reset_states()

    frames = []

    pre_buffer = deque(
        maxlen=int(
            PRE_BUFFER_DURATION /
            BLOCK_DURATION
        )
    )

    speaking = False

    trigger_blocks = 0

    speech_blocks = 0

    silence_blocks = 0

    speech_start = None

    print("\nWaiting for speech...")

    with sd.InputStream(

        samplerate=SAMPLE_RATE,

        channels=1,

        dtype="float32",

        blocksize=BLOCK_SIZE

    ) as stream:

        while True:

            if cancel is not None and cancel.is_set():
                return ""

            data, overflowed = stream.read(
                BLOCK_SIZE
            )

            audio = data.flatten().copy()

            probability = speech_probability(
                audio
            )

            # Wait until actual speech starts

            if not speaking:

                pre_buffer.append(audio)

                if probability >= SPEECH_THRESHOLD:

                    trigger_blocks += 1

                else:

                    trigger_blocks = 0

                if trigger_blocks >= START_TRIGGER_BLOCKS:

                    speaking = True

                    speech_start = time.perf_counter()

                    frames.extend(pre_buffer)

                    speech_blocks = trigger_blocks

                    print("Listening...")

                continue

            # Continue recording

            frames.append(audio)

            if probability >= END_THRESHOLD:

                speech_blocks += 1

                silence_blocks = 0

            else:

                silence_blocks += 1

            silence_time = (
                silence_blocks *
                BLOCK_DURATION
            )

            elapsed = (
                time.perf_counter() -
                speech_start
            )

            # Wait until the user finishes speaking

            if silence_time >= (0.45 if interrupt else SILENCE_DURATION):

                print("Speech finished.")

                break

            # Prevent unlimited recording

            if elapsed >= (2.5 if interrupt else MAX_RECORDING):

                print("Recording limit reached.")

                break

    if not frames:

        return ""

    speech_duration = (
        speech_blocks *
        BLOCK_DURATION
    )

    if speech_duration < MIN_SPEECH_DURATION:

        return ""

    recording = np.concatenate(
        frames
    ).astype(np.float32)

    # Keep 250 ms of trailing silence

    trailing_blocks = max(
        0,
        silence_blocks -
        int(0.25 / BLOCK_DURATION)
    )

    trailing_samples = (
        trailing_blocks *
        BLOCK_SIZE
    )

    if 0 < trailing_samples < len(recording):

        recording = recording[:-trailing_samples]

    print(
        f"Audio duration: "
        f"{len(recording) / SAMPLE_RATE:.2f}s"
    )

    print("Understanding speech...")

    if cancel is not None and cancel.is_set():
        return ""
    text = transcribe(recording)

    return text


# ==========================================
# INDEPENDENT TEST
# ==========================================

if __name__ == "__main__":

    print("=" * 45)
    print("       MIKE - SMART EARS V3")
    print("=" * 45)

    try:

        while True:

            text = listen()

            if not text:

                continue

            print(f"\nYou: {text}")

            if text.lower().strip(".!? ") in {
                "exit",
                "quit",
                "shut down",
                "goodbye"
            }:

                break

    except KeyboardInterrupt:

        print("\nMicrophone stopped.")
