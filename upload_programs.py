import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PROGRAMS = ROOT / "programs"

TARGET = ROOT / "mike_led_packet_fixed.bin"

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


def upload_program(emotion, program_id):

    source = PROGRAMS / f"{emotion}.bin"

    if not source.exists():
        raise FileNotFoundError(source)

    print("\n" + "=" * 50)
    print(f"Uploading: {emotion.upper()}")
    print(f"Program ID: {program_id}")
    print(f"Packet size: {source.stat().st_size} bytes")
    print("=" * 50)

    shutil.copyfile(source, TARGET)

    result = subprocess.run(
        [
            sys.executable,
            "-u",
            "led_send_image_v2.py"
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        errors="replace"
    )

    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if (
        result.returncode != 0
        or "All packets accepted:" not in result.stdout
    ):
        raise RuntimeError(
            f"Upload failed for {emotion}"
        )

    print(f"SUCCESS: {emotion}")

    time.sleep(2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("faces", nargs="*")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.all and args.faces:
        parser.error("Choose --all or individual faces")
    names = list(PROGRAM_IDS) if args.all else (args.faces or [n for n, i in PROGRAM_IDS.items() if i >= 25])
    unknown = set(names) - PROGRAM_IDS.keys()
    if unknown:
        parser.error(f"Unknown faces: {sorted(unknown)}")
    selected = {n: PROGRAM_IDS[n] for n in names}


    original = (
        TARGET.read_bytes()
        if TARGET.exists()
        else None
    )

    uploaded = []

    try:

        for emotion, program_id in selected.items():

            upload_program(emotion, program_id)

            uploaded.append(emotion)

    finally:

        if original is not None:
            TARGET.write_bytes(original)
        else:
            TARGET.unlink(missing_ok=True)

        print("\n" + "=" * 50)
        print("UPLOAD SUMMARY")
        print("=" * 50)

        for emotion, program_id in selected.items():

            status = (
                "SUCCESS"
                if emotion in uploaded
                else "NOT COMPLETED"
            )

            print(
                f"{emotion:10} | "
                f"ID {program_id} | "
                f"{status}"
            )

    print("\nAll selected programs transmitted successfully!")


if __name__ == "__main__":
    main()
