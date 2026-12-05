import time
import ollama

from voice import speak, stop_voice

MODEL = "qwen2.5:1.5b"

TEXT = (
    "Hello. I am Mike, your favorite "
    "questionably intelligent robot."
)

try:

    print("\n=== KOKORO BENCHMARK ===")

    start = time.perf_counter()

    speak(TEXT)

    print(
        f"Cold voice: "
        f"{time.perf_counter() - start:.2f}s"
    )

    start = time.perf_counter()

    speak(TEXT)

    print(
        f"Warm voice: "
        f"{time.perf_counter() - start:.2f}s"
    )

    print("\n=== QWEN BENCHMARK ===")

    ollama.generate(
        model=MODEL,
        prompt="",
        keep_alive=-1
    )

    for threads in [2, 4, 6, 8]:

        start = time.perf_counter()

        first_token = None
        reply = ""

        stream = ollama.chat(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Explain why octopuses are "
                        "interesting in 25 words."
                    )
                }
            ],
            stream=True,
            keep_alive=-1,
            options={
                "num_thread": threads,
                "num_predict": 50,
                "num_ctx": 1024,
                "temperature": 0
            }
        )

        for chunk in stream:

            content = chunk["message"]["content"]

            if content and first_token is None:

                first_token = (
                    time.perf_counter() - start
                )

            reply += content

        total = time.perf_counter() - start

        print(f"\nThreads: {threads}")
        print(f"Reply: {reply}")
        print(f"First token: {first_token}s")
        print(f"Total generation: {total:.2f}s")

finally:

    stop_voice()