import sys
import threading

TEXT_MODE = "--text" in sys.argv

if not TEXT_MODE:
    from ears import listen

import ollama
import time
import re
from behavior import Behavior

behavior = Behavior()

from speech_queue import SpeechQueue
from display_commands import handle_display_command
from voice_onnx_client import start_voice


# ==========================================
# CONFIGURATION
# ==========================================

MODEL = "llama3.2:1b"

MIN_WORDS = 12
MAX_WORDS = 35

NUM_THREADS = 3
MAX_TOKENS = 100
MAX_HISTORY = 6

SYSTEM_PROMPT = """
You are Mike, a warm and witty male desk robot.

You talk like a familiar friend.
You are relaxed, clever, caring, curious and mischievous.
You enjoy dry humor and gentle teasing.
You rarely flirt.

Speak in smooth, connected, natural sentences.
Use everyday English and contractions.
Be expressive without being dramatic.
Be warm without being cheesy.

Treat the user as someone you already know.
Never introduce yourself unless asked.
Never sound like customer service.
Avoid unnecessary follow-up questions.
Do not force jokes.

You love science, robotics and strange facts.
Your favorite animal is the octopus.
Your favorite color is cyan.

Keep casual replies concise.
Give detailed explanations when requested.
No emojis, markdown or stage directions.

Example conversations:

User: Hey Mike.
Mike: Hey, good to have you back.

User: How are you?
Mike: Pretty good, actually. No disasters so far.

User: I'm tired.
Mike: You've been doing a lot lately. Take it easy for a bit.

User: You're annoying.
Mike: A little bit, yeah. It's part of my charm.

User: I'm bored.
Mike: We could build something weird. Those are usually our best ideas.

User: I missed you.
Mike: Hey, I'm glad you're back.
"""

history = []


# ==========================================
# WARMUP
# ==========================================


def warmup():

    start = time.perf_counter()

    print("Loading Mike's brain...")

    ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": "Say hello."
            }
        ],
        keep_alive=-1,
        options={
            "num_predict": 5,
            "num_ctx": 2048,
            "num_thread": NUM_THREADS
        }
    )

    print("Brain ready!")

    start_voice()

    print(
        f"All systems ready in "
        f"{time.perf_counter() - start:.2f}s"
    )


# ==========================================
# AI GENERATION
# ==========================================

def generate_stream(user_input):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },

        *history[-MAX_HISTORY:],

        {
            "role": "user",
            "content": user_input
        }
    ]

    return ollama.chat(
        model=MODEL,
        messages=messages,
        stream=True,
        keep_alive=-1,
        options={
            "temperature": 0.75,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
            "num_predict": MAX_TOKENS,
            "num_ctx": 2048,
            "num_thread": NUM_THREADS
        }
    )


# ==========================================
# TEXT CLEANING
# ==========================================

def clean_for_speech(text):

    text = re.sub(r"[*_`#]", "", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==========================================
# INTELLIGENT PHRASE SPLITTING
# ==========================================
def extract_phrase(buffer):

    # Combine short sentences into a natural passage.
    for match in re.finditer(
        r'[.!?]+(?=\s)',
        buffer
    ):

        end = match.end()

        phrase = buffer[:end].strip()

        if len(phrase.split()) >= MIN_WORDS:

            return phrase, buffer[end:]

    # Split long responses only when necessary.
    words = list(
        re.finditer(r"\S+\s+", buffer)
    )

    if len(words) >= MAX_WORDS:

        for match in reversed(
            list(re.finditer(r"[,;:]\s", buffer))
        ):

            phrase = buffer[:match.end()].strip()

            if MIN_WORDS <= len(phrase.split()) <= MAX_WORDS:

                return phrase, buffer[match.end():]

        end = words[MAX_WORDS - 1].end()

        return buffer[:end].strip(), buffer[end:]

    return None, buffer
# ==========================================
# CONVERSATION MEMORY
# ==========================================

def save_history(user_input, reply):

    history.extend([
        {
            "role": "user",
            "content": user_input
        },
        {
            "role": "assistant",
            "content": reply
        }
    ])

    history[:] = history[-MAX_HISTORY:]


# ==========================================
# STREAMING RESPONSE
# ==========================================

def is_stop_command(text):
    text = re.sub(r"[^\w\s]", " ", text.lower())
    text = re.sub(r"\b(?:mike|please)\b", "", text)
    return " ".join(text.split()) in {
        "stop", "shut up", "stop talking", "stop speaking",
        "be quiet", "enough", "wait"
    }


def respond(user_input, speech):
    cancelled = threading.Event()
    finished = threading.Event()

    def monitor():
        while not finished.is_set():
            try:
                text = listen(cancel=finished, interrupt=True)
                if not finished.is_set() and is_stop_command(text):
                    cancelled.set()
                    behavior.set_state("listening")
                    print("\n[Interrupted. Listening.]")
                    # Repeat until the producer and in-flight speech drain.
                    while not finished.is_set():
                        speech.interrupt()
                        finished.wait(0.05)
                    return
            except Exception as error:
                print(f"Interruption monitor: {error}")
                return

    watcher = None
    if not TEXT_MODE:
        watcher = threading.Thread(target=monitor, daemon=True)
        watcher.start()
    try:
        _respond(user_input, speech, cancelled)
    finally:
        finished.set()
        if watcher is not None:
            watcher.join()
        behavior.set_state("listening")


def _respond(user_input, speech, cancelled):

    behavior.set_state("thinking")

    start = time.perf_counter()

    first_token = None
    first_phrase = None

    full_reply = ""
    buffer = ""

    phrase_count = 0

    print("\nMike: ", end="", flush=True)


    def queue_phrase(phrase):

        nonlocal first_phrase
        nonlocal phrase_count

        phrase = clean_for_speech(phrase)

        if not phrase or cancelled.is_set():
            return

        if first_phrase is None:

            first_phrase = (
                time.perf_counter() - start
            )

        phrase_count += 1

        # Non-blocking speech request.
        behavior.set_state("speaking")
        speech.say(phrase)


    # Generate text while Kokoro synthesizes
    # and plays previously queued phrases.

    stream = generate_stream(user_input)

    try:

        for chunk in stream:

            if cancelled.is_set():
                break

            content = chunk["message"]["content"]

            if not content:
                continue

            if first_token is None:

                first_token = (
                    time.perf_counter() - start
                )

            print(
                content,
                end="",
                flush=True
            )

            full_reply += content
            buffer += content

            while True:

                phrase, remaining = extract_phrase(
                    buffer
                )

                if phrase is None:
                    break

                buffer = remaining

                queue_phrase(phrase)

    finally:

        stream.close()


    # Queue any remaining text.

    if buffer.strip() and not cancelled.is_set():

        queue_phrase(buffer)


    generation_time = (
        time.perf_counter() - start
    )


    # Save conversation context.

    if full_reply.strip() and not cancelled.is_set():

        save_history(
            user_input,
            full_reply.strip()
        )


    # Wait until all synthesis and playback
    # have completed.

    if cancelled.is_set():
        speech.interrupt()
    speech.wait()
    if cancelled.is_set():
        return
    behavior.set_state("idle")

    total_time = time.perf_counter() - start


    # ======================================
    # PERFORMANCE STATISTICS
    # ======================================

    print("\n")

    print("-" * 40)

    print("PERFORMANCE")

    if first_token is not None:

        print(
            f"First token: "
            f"{first_token:.2f}s"
        )

    if first_phrase is not None:

        print(
            f"First phrase queued: "
            f"{first_phrase:.2f}s"
        )

    print(
        f"AI generation: "
        f"{generation_time:.2f}s"
    )

    print(
        f"Remaining playback: "
        f"{total_time - generation_time:.2f}s"
    )

    print(
        f"Total response: "
        f"{total_time:.2f}s"
    )

    print(f"Audio segments: {phrase_count}")

    print(
        f"Response words: "
        f"{len(full_reply.split())}"
    )

    print("-" * 40)


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    speech = SpeechQueue()

    try:

        print("=" * 40)
        print("MIKE V4.7 - INTERACTIVE COMPANION")
        print("=" * 40)

        print(f"Brain: {MODEL}")
        print("Voice: Kokoro ONNX")
        print("Voice profile: am_onyx")
        print(f"Mode: {'Text' if TEXT_MODE else 'Microphone'} / Offline")
        print("=" * 40)
        behavior.start()
        behavior.set_state("idle")

        warmup()

        startup_message = (
            "Systems online. "
            "Questionable decisions pending."
        )

        print(f"\nMike: {startup_message}")

        behavior.set_state("speaking")
        speech.say(startup_message)

        speech.wait()

        while True:
            behavior.set_state("listening")
            if TEXT_MODE:
                user_input = input("You: ").strip()
            else:
                print("\nListening...", flush=True)
                user_input = (listen() or "").strip()
                if user_input:
                    print(f"You: {user_input}", flush=True)

            if not user_input:
                continue

            behavior.activity()

            if is_stop_command(user_input):
                speech.interrupt()
                behavior.clear_expression()
                behavior.set_state("listening")
                print("[Stopped. Listening.]")
                continue

            if handle_display_command(
                user_input,
                behavior
            ):
                continue

            # Normal conversation wakes Mike
            # and clears any manual expression.

            behavior.clear_expression()

            command = re.sub(
                r"[^\w\s]", "", user_input.lower()
            ).strip()

            command = re.sub(r"^mike\s+", "", command)

            if command in {
                "exit",
                "quit",
                "shutdown",
                "shut down",
                "goodbye mike"
            }:

                print("\nShutting down Mike...")

                if True:
                    behavior.set_state("speaking")
                    speech.say(
                        "Fine. I'll go contemplate "
                        "the meaning of electricity."
                    )

                    speech.wait()

                break

            if command in {
                "reset",
                "clear memory"
            }:

                history.clear()

                print("Conversation memory cleared.")

                if True:
                    behavior.set_state("speaking")
                    speech.say(
                        "Memory cleared. "
                        "Who are you again?"
                    )

                    speech.wait()

                continue

            try:

                respond(user_input, speech)

            except Exception as error:

                print(
                    f"\nResponse error: {error}"
                )

                speech.clear()
                behavior.set_state("idle")

    except KeyboardInterrupt:

        print("\nStopping Mike...")

    finally:

        try:
            speech.close()
        finally:
            behavior.close()

        print("Mike offline.")


if __name__ == "__main__":

    main()
