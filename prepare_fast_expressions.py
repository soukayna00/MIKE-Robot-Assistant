import shutil
import subprocess
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent

NATIVE = ROOT / "native"
EXPRESSIONS = ROOT / "expressions"
PROGRAMS = ROOT / "programs"
ACTIVATIONS = ROOT / "activations"

PROGRAMS.mkdir(exist_ok=True)
ACTIVATIONS.mkdir(exist_ok=True)

PROGRAM_IDS = {
    "neutral": 19,
    "happy": 20,
    "sad": 21,
    "angry": 22,
    "excited": 23,
    "confused": 24,
    "blink": 25,
    "listening": 26,
    "thinking": 27,
    "speaking": 28,
    "sleeping": 29,
    "wink": 30,
    "curious": 31,
    "laughing": 32,
    "bored": 33
}

NEW_EXPRESSIONS = [
    name for name, program_id in PROGRAM_IDS.items()
    if program_id >= 25
]


def run(command, cwd=ROOT):

    subprocess.run(
        command,
        cwd=cwd,
        check=True
    )


def run_java(class_name, program_id):

    run(
        [
            "cmd.exe",
            "/c",
            "mvn",
            "compile",
            "exec:java",
            f"-Dexec.mainClass={class_name}",
            f"-Dexec.args={program_id}"
        ],
        cwd=NATIVE
    )


def prepare_program(emotion, program_id):

    print(f"\nPreparing {emotion}: {program_id}", flush=True)

    shutil.copyfile(
        EXPRESSIONS / f"{emotion}.png",
        ROOT / "mike_happy.png"
    )

    run([sys.executable, "led_bitmap.py"])

    run_java("NativeEncoder", program_id)

    run([sys.executable, "led_fix_packet.py"])

    destination = PROGRAMS / f"{emotion}.bin"

    shutil.copyfile(
        ROOT / "mike_led_packet_fixed.bin",
        destination
    )

    print(f"Program saved: {destination.name}")


def prepare_activation(emotion, program_id):

    run_java("NativeActivate", program_id)

    destination = ACTIVATIONS / f"{emotion}.bin"

    shutil.copyfile(
        ROOT / "mike_activate.bin",
        destination
    )

    print(f"Activation saved: {destination.name}")


def main():

    parser = argparse.ArgumentParser(
        description="Prepare Mike's facial expressions"
    )

    parser.add_argument("faces", nargs="*")
    parser.add_argument("--all", action="store_true")

    args = parser.parse_args()

    if args.all:
        selected = list(PROGRAM_IDS)
    else:
        selected = args.faces or NEW_EXPRESSIONS

    selected = list(dict.fromkeys(selected))

    for emotion in selected:

        if emotion not in PROGRAM_IDS:
            parser.error(f"Unknown expression: {emotion}")

        source = EXPRESSIONS / f"{emotion}.png"

        if not source.exists():
            raise FileNotFoundError(source)

    print("=" * 50)
    print("MIKE V4.6 - EXPRESSION ENCODER")
    print("=" * 50)

    print("Selected:", ", ".join(selected))

    original_path = ROOT / "mike_happy.png"

    original = (
        original_path.read_bytes()
        if original_path.exists()
        else None
    )

    completed = []

    try:

        for emotion in selected:

            program_id = PROGRAM_IDS[emotion]

            print("\n" + "=" * 50)
            print(f"MIKE: {emotion.upper()}")
            print("=" * 50)

            prepare_program(emotion, program_id)

            prepare_activation(emotion, program_id)

            completed.append(emotion)

    finally:

        if original is not None:
            original_path.write_bytes(original)
        else:
            original_path.unlink(missing_ok=True)

        print("\n" + "=" * 50)
        print("PREPARATION SUMMARY")
        print("=" * 50)

        for emotion in selected:

            status = (
                "SUCCESS"
                if emotion in completed
                else "NOT COMPLETED"
            )

            print(
                f"{emotion:12} | "
                f"ID {PROGRAM_IDS[emotion]} | "
                f"{status}"
            )

    print("\nAll selected expressions prepared!")


if __name__ == "__main__":
    main()
