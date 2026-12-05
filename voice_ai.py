
import sys
import json
import sounddevice as sd
from kokoro import KPipeline

VOICE = "am_michael"
SPEED = 0.95

print("Loading Kokoro...", file=sys.stderr, flush=True)

pipeline = KPipeline(lang_code="a")


def speak(text):
    generator = pipeline(
        text,
        voice=VOICE,
        speed=SPEED
    )

    for _, _, audio in generator:
        sd.play(
            audio.detach().cpu().numpy(),
            samplerate=24000
        )
        sd.wait()


if __name__ == "__main__":

    print("TTS_READY", flush=True)

    for line in sys.stdin:
        try:
            request = json.loads(line)

            if request.get("command") == "exit":
                break

            text = request.get("text", "")

            if text:
                speak(text)

            print("TTS_DONE", flush=True)

        except Exception as e:
            print(str(e), file=sys.stderr, flush=True)
            print("TTS_ERROR", flush=True)
