import asyncio
import json
import re
import time
import sys

import ollama

from voice import speak, stop_voice

from display_client import show, stop_display

from personality import (
    build_system_prompt,
    get_startup_message,
    get_instant_reply
)


# ==========================================
# CONFIGURATION
# ==========================================

MODEL = "qwen2.5:1.5b"

MAX_HISTORY = 8

TEXT_MODE = "--text" in sys.argv

# Do not load Whisper during text-only testing
if not TEXT_MODE:
    from ears import listen


ALLOWED_EMOTIONS = {
    "neutral",
    "happy",
    "sad",
    "angry",
    "excited",
    "confused"
}


# ==========================================
# VOICE COMMANDS
# ==========================================

STOP_COMMANDS = {
    "shut up",
    "stop talking",
    "stop speaking",
    "be quiet",
    "quiet",
    "silence",
    "silent mode",
    "mute",
    "mute yourself",
    "enough",
    "stop",
    "stop it",
    "dont talk",
    "do not talk"
}


RESUME_COMMANDS = {
    "wake up",
    "unmute",
    "resume",
    "talk to me",
    "you can talk now",
    "start talking",
    "speak",
    "hey mike"
}


EXIT_COMMANDS = {
    "exit",
    "quit",
    "shutdown",
    "shut down",
    "turn off",
    "go to sleep",
    "goodbye",
    "good night",
    "see you later"
}


FRIENDLY_COMMANDS = {
    "stop flirting",
    "no flirting",
    "friendly mode",
    "dont flirt",
    "do not flirt"
}


FLIRTY_COMMANDS = {
    "flirt mode",
    "flirty mode",
    "start flirting",
    "be flirty",
    "be charming",
    "charming mode"
}


SERIOUS_COMMANDS = {
    "be serious",
    "serious mode",
    "focus mode",
    "stop joking"
}


CHAOS_COMMANDS = {
    "chaos mode",
    "activate chaos mode",
    "be chaotic"
}


NORMAL_COMMANDS = {
    "normal mode",
    "be yourself",
    "playful mode"
}


RESET_COMMANDS = {
    "reset conversation",
    "clear conversation",
    "forget this conversation",
    "clear memory"
}


# ==========================================
# GLOBAL STATE
# ==========================================

history = []

mode = "normal"

muted = False

current_expression = None


# ==========================================
# NORMALIZE COMMANDS
# ==========================================

def normalize_command(text):

    text = text.lower()

    text = text.replace("'", "")
    text = text.replace("’", "")

    text = re.sub(
        r"[^\w\s]",
        " ",
        text
    )

    text = " ".join(text.split())

    # Preserve wake-up commands
    if text in {"hey mike", "mike"}:
        return "hey mike"

    # Remove Mike's name from commands
    text = re.sub(
        r"^(hey\s+)?mike\s+",
        "",
        text
    )

    text = re.sub(
        r"\s+mike$",
        "",
        text
    )

    # Remove polite prefixes and suffixes
    text = re.sub(
        r"^please\s+|\s+please$",
        "",
        text
    )

    return text.strip()


# ==========================================
# CONVERSATION HISTORY
# ==========================================

def save_history(user_input, reply):

    history.append({
        "role": "user",
        "content": user_input
    })

    history.append({
        "role": "assistant",
        "content": reply
    })

    if len(history) > MAX_HISTORY:

        del history[:-MAX_HISTORY]


# ==========================================
# DISPLAY MANAGEMENT
# ==========================================

async def show_emotion(emotion):

    global current_expression

    if TEXT_MODE:
        return

    if emotion not in ALLOWED_EMOTIONS:

        emotion = "neutral"

    if emotion == current_expression:

        return

    try:

        await asyncio.to_thread(
            show,
            emotion
        )

        current_expression = emotion

    except Exception as error:

        current_expression = None

        print(
            "Display error:",
            error
        )


# ==========================================
# VOICE MANAGEMENT
# ==========================================

async def speak_text(text):

    if TEXT_MODE or muted:

        return

    try:

        await asyncio.to_thread(
            speak,
            text
        )

    except Exception as error:

        print(
            "Voice error:",
            error
        )


# ==========================================
# EXPRESS EMOTION AND SPEAK
# ==========================================

async def express(emotion, text):

    if muted:

        return

    if not text:

        return

    if emotion not in ALLOWED_EMOTIONS:

        emotion = "neutral"

    print(
        f"\nMike [{emotion}]: {text}"
    )

    if TEXT_MODE:

        return

    # Run speech and facial expression together

    await asyncio.gather(

        show_emotion(emotion),

        speak_text(text)

    )


# ==========================================
# GENERATE MIKE'S RESPONSE
# ==========================================

def generate_reply(user_input):

    start = time.perf_counter()

    # ======================================
    # INSTANT PERSONALITY RESPONSE
    # ======================================

    instant = get_instant_reply(
        user_input,
        mode
    )

    if instant is not None:

        reply, emotion = instant

        print(
            "Instant personality response!"
        )

    else:

        # ==================================
        # PREPARE AI CONVERSATION
        # ==================================

        messages = [
            {
                "role": "system",
                "content": build_system_prompt(mode)
            }
        ]

        messages.extend(
            history[-MAX_HISTORY:]
        )

        messages.append({
            "role": "user",
            "content": user_input
        })

        # ==================================
        # GENERATE RESPONSE WITH OLLAMA
        # ==================================

        response = ollama.chat(

            model=MODEL,

            messages=messages,

            format="json",

            keep_alive="30m",

            options={

                "temperature": 0.85,

                "top_p": 0.9,

                "repeat_penalty": 1.15,

                "num_predict": 100,

                "num_ctx": 2048

            }

        )

        raw = response[
            "message"
        ][
            "content"
        ].strip()

        # ==================================
        # PARSE RESPONSE
        # ==================================

        try:

            result = json.loads(raw)

            reply = result.get(
                "reply",
                ""
            )

            emotion = result.get(
                "emotion",
                "neutral"
            )

            if not isinstance(reply, str):

                reply = ""

            if not isinstance(emotion, str):

                emotion = "neutral"

            reply = reply.strip()

            emotion = emotion.strip().lower()

        except (ValueError, AttributeError):

            reply = "Could you say that again?"

            emotion = "confused"

    # ======================================
    # VALIDATE RESPONSE
    # ======================================

    if not reply:

        reply = "My brain had a moment."

        emotion = "confused"

    if emotion not in ALLOWED_EMOTIONS:

        emotion = "neutral"

    # ======================================
    # SAVE HISTORY
    # ======================================

    save_history(
        user_input,
        reply
    )

    # ======================================
    # PERFORMANCE
    # ======================================

    elapsed = time.perf_counter() - start

    print(
        f"AI response time: {elapsed:.3f}s"
    )

    return reply, emotion


# ==========================================
# HANDLE COMMANDS
# ==========================================

async def handle_command(user_input):

    global muted
    global mode

    command = normalize_command(
        user_input
    )

    # ======================================
    # SHUTDOWN
    # ======================================

    if command in EXIT_COMMANDS:

        print(
            "Mike: Shutting down."
        )

        return "exit"

    # ======================================
    # SILENT MODE
    # ======================================

    if command in STOP_COMMANDS:

        muted = True

        print(
            "Silent mode activated."
        )

        # No sarcastic response.
        # No spoken confirmation.

        await show_emotion("neutral")

        return "handled"

    # ======================================
    # RESUME SPEAKING
    # ======================================

    if muted and command in RESUME_COMMANDS:

        muted = False

        print(
            "Silent mode disabled."
        )

        await express(
            "happy",
            "I'm listening."
        )

        return "handled"

    # ======================================
    # FRIENDLY MODE
    # ======================================

    if command in FRIENDLY_COMMANDS:

        mode = "friendly"

        print(
            "Friendly mode activated."
        )

        await express(
            "neutral",
            "Understood."
        )

        return "handled"

    # ======================================
    # IGNORE CONVERSATION WHILE MUTED
    # ======================================

    if muted:

        return "handled"

    # ======================================
    # FLIRTY MODE
    # ======================================

    if command in FLIRTY_COMMANDS:

        mode = "flirty"

        print(
            "Flirty mode activated."
        )

        await express(
            "happy",
            "Oh, you have excellent taste."
        )

        return "handled"

    # ======================================
    # SERIOUS MODE
    # ======================================

    if command in SERIOUS_COMMANDS:

        mode = "serious"

        print(
            "Serious mode activated."
        )

        await express(
            "neutral",
            "Understood. Let's focus."
        )

        return "handled"

    # ======================================
    # CHAOS MODE
    # ======================================

    if command in CHAOS_COMMANDS:

        mode = "chaos"

        print(
            "Chaos mode activated."
        )

        await express(
            "excited",
            "Excellent. Responsible decisions are overrated."
        )

        return "handled"

    # ======================================
    # NORMAL MODE
    # ======================================

    if command in NORMAL_COMMANDS:

        mode = "normal"

        print(
            "Normal mode activated."
        )

        await express(
            "happy",
            "Your charming troublemaker is back."
        )

        return "handled"

    # ======================================
    # CLEAR CONVERSATION
    # ======================================

    if command in RESET_COMMANDS:

        history.clear()

        await express(
            "neutral",
            "Conversation cleared."
        )

        return "handled"

    return None


# ==========================================
# USER INPUT
# ==========================================

async def get_input():

    if TEXT_MODE:

        return await asyncio.to_thread(
            input,
            "You: "
        )

    return await asyncio.to_thread(
        listen
    )


# ==========================================
# SHUTDOWN MANAGEMENT
# ==========================================

async def cleanup():

    if not TEXT_MODE:

        try:

            await asyncio.to_thread(
                stop_voice
            )

        except Exception as error:

            print(
                "Voice shutdown error:",
                error
            )

        try:

            await asyncio.to_thread(
                stop_display
            )

        except Exception as error:

            print(
                "Display shutdown error:",
                error
            )

    print("\nMike is offline.")


# ==========================================
# MAIN CONVERSATION LOOP
# ==========================================

async def main():

    print("=" * 50)

    print("       MIKE V3 - CHARMING MENACE")

    print("=" * 50)

    print(f"Model: {MODEL}")

    print(f"Mode: {mode}")

    print(
        "Interface:",
        "Text" if TEXT_MODE else "Voice"
    )

    print("=" * 50)

    try:

        # ==================================
        # STARTUP
        # ==================================

        await express(
            "happy",
            get_startup_message()
        )

        # ==================================
        # CONVERSATION LOOP
        # ==================================

        while True:

            if muted:

                print("\nSilent mode...")

            start = time.perf_counter()

            # Wait until the user finishes
            # speaking before processing

            user_input = await get_input()

            if not user_input:

                continue

            user_input = user_input.strip()

            if not user_input:

                continue

            input_time = (
                time.perf_counter() - start
            )

            if not TEXT_MODE:

                print(
                    f"\nYou: {user_input}"
                )

                print(
                    f"Input time: {input_time:.2f}s"
                )

            # ==================================
            # CHECK COMMANDS FIRST
            # ==================================

            action = await handle_command(
                user_input
            )

            if action == "exit":

                break

            if action == "handled":

                continue

            # ==================================
            # GENERATE RESPONSE
            # ==================================

            print("Thinking...")

            try:

                reply, emotion = (
                    await asyncio.to_thread(
                        generate_reply,
                        user_input
                    )
                )

            except Exception as error:

                print(
                    "AI error:",
                    error
                )

                await express(
                    "confused",
                    "Well, that was embarrassing. Try again."
                )

                continue

            # ==================================
            # SPEAK AND DISPLAY EMOTION
            # ==================================

            await express(
                emotion,
                reply
            )

    finally:

        await cleanup()


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print(
            "\nEmergency shutdown."
        )