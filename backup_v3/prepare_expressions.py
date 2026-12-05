import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPRESSIONS = ROOT / "expressions"
PACKETS = ROOT / "packets"
NATIVE = ROOT / "native"

PACKETS.mkdir(exist_ok=True)

EMOTIONS = [
    "neutral",
    "happy",
    "sad",
    "angry",
    "excited",
    "confused"
]

WORKING_IMAGE = ROOT / "mike_happy.png"
BACKUP_IMAGE = ROOT / "mike_happy.backup.png"

MAVEN = shutil.which("mvn.cmd") or shutil.which("mvn")


def run_command(command, cwd):

    subprocess.run(
        command,
        cwd=str(cwd),
        check=True
    )


def prepare_emotion(emotion):

    print("\n" + "=" * 50)
    print(f"Preparing expression: {emotion.upper()}")
    print("=" * 50)

    source = EXPRESSIONS / f"{emotion}.png"

    if not source.exists():
        raise FileNotFoundError(source)

    # Use the existing bitmap encoder input
    shutil.copy2(source, WORKING_IMAGE)

    # Step 1: Encode bitmap
    run_command(
        [sys.executable, "led_bitmap.py"],
        ROOT
    )

    # Step 2: Generate native LED packets
    run_command(
        [
            MAVEN,
            "compile",
            "exec:java",
            "-Dexec.mainClass=NativeEncoder"
        ],
        NATIVE
    )

    # Step 3: Correct packet headers
    run_command(
        [sys.executable, "led_fix_packet.py"],
        ROOT
    )

    # Step 4: Cache the result
    source_packet = ROOT / "mike_led_packet_fixed.bin"

    destination = PACKETS / f"{emotion}.bin"

    shutil.copy2(
        source_packet,
        destination
    )

    print(f"\nSaved: {destination.name}")
    print(f"Size: {destination.stat().st_size} bytes")


def main():

    if MAVEN is None:
        raise RuntimeError(
            "Maven was not found in PATH"
        )

    had_original = WORKING_IMAGE.exists()

    if had_original:
        shutil.copy2(
            WORKING_IMAGE,
            BACKUP_IMAGE
        )

    try:

        for emotion in EMOTIONS:
            prepare_emotion(emotion)

    finally:

        # Restore the original working image
        if had_original:
            shutil.copy2(
                BACKUP_IMAGE,
                WORKING_IMAGE
            )

            BACKUP_IMAGE.unlink()

        elif WORKING_IMAGE.exists():
            WORKING_IMAGE.unlink()

    print("\n" + "=" * 50)
    print("ALL EXPRESSIONS PREPARED!")
    print("=" * 50)

    for emotion in EMOTIONS:

        path = PACKETS / f"{emotion}.bin"

        if path.exists():
            print(
                f"{emotion}: "
                f"{path.stat().st_size} bytes"
            )


if __name__ == "__main__":
    main()