
import re


FACE_ALIASES = {
    "happy": "happy",
    "angry": "angry",
    "mad": "angry",
    "sad": "sad",
    "excited": "excited",
    "confused": "confused",
    "curious": "curious",
    "bored": "bored",
    "neutral": "neutral",
    "normal": "neutral",
    "laughing": "laughing",
    "funny": "laughing",
    "sleeping": "sleeping",
    "sleepy": "sleeping",
    "thinking": "thinking",
    "listening": "listening",
    "speaking": "speaking",
    "wink": "wink",
    "blink": "blink"
}


DIRECT_COMMANDS = {
    "sleep": "sleeping",
    "go to sleep": "sleeping",
    "fall asleep": "sleeping",
    "good night": "sleeping",

    "wake up": "neutral",
    "wake": "neutral",
    "good morning": "neutral",

    "stop": "neutral",
    "stop that": "neutral",
    "stop expression": "neutral",
    "reset face": "neutral",
    "normal face": "neutral",
    "relax": "neutral",

    "laugh": "laughing",
    "laugh for me": "laughing",
    "start laughing": "laughing",

    "smile": "happy",
    "smile for me": "happy",

    "wink": "wink",
    "wink at me": "wink",

    "blink": "blink",
    "close your eyes": "blink",
    "open your eyes": "neutral"
}


def normalize_command(text):

    text = text.lower().strip()

    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    text = re.sub(
        r"\b(?:mike|please)\b",
        "",
        text
    )

    return re.sub(r"\s+", " ", text).strip()


def detect_display_command(text):

    command = normalize_command(text)

    if command in DIRECT_COMMANDS:
        return DIRECT_COMMANDS[command]

    patterns = [
        r"show me (?:your |you |a )?(\w+)(?: face| expression)?",
        r"show (?:your |a )?(\w+)(?: face| expression)?",
        r"make (?:a |your )?(\w+)(?: face| expression)?",
        r"look (\w+)",
        r"act (\w+)",
        r"be (\w+)",
        r"give me (?:your |a )?(\w+)(?: face| expression)?",
        r"(\w+) face"
    ]

    for pattern in patterns:

        match = re.fullmatch(pattern, command)

        if match:

            emotion = match.group(1)

            if emotion in FACE_ALIASES:
                return FACE_ALIASES[emotion]

    return None


def handle_display_command(text, behavior):

    expression = detect_display_command(text)

    if expression is None:
        return False

    print(f"[Display command] {expression}")

    behavior.activity()

    if expression == "neutral":

        behavior.clear_expression()

    elif expression == "sleeping":

        behavior.force_expression(expression)

    elif expression == "blink":

        behavior.force_expression(
            expression,
            duration=0.25
        )

    elif expression == "wink":

        behavior.force_expression(
            expression,
            duration=0.6
        )

    else:

        behavior.force_expression(
            expression,
            duration=5
        )

    return True
