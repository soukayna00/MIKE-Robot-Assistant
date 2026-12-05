from PIL import Image, ImageDraw
from pathlib import Path

ROOT = Path(__file__).parent
OUTPUT = ROOT / "expressions"

OUTPUT.mkdir(exist_ok=True)

WIDTH = 96
HEIGHT = 128

BLACK = (0, 0, 0)
CYAN = (0, 220, 255)


def create_face(emotion):

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        BLACK
    )

    draw = ImageDraw.Draw(image)

    def eyes():
        draw.rounded_rectangle(
            (20, 35, 32, 60),
            radius=6,
            fill=CYAN
        )

        draw.rounded_rectangle(
            (64, 35, 76, 60),
            radius=6,
            fill=CYAN
        )

    if emotion == "neutral":

        eyes()

        draw.line(
            (34, 85, 62, 85),
            fill=CYAN,
            width=5
        )

    elif emotion == "happy":

        eyes()

        draw.arc(
            (28, 65, 68, 100),
            start=0,
            end=180,
            fill=CYAN,
            width=5
        )

    elif emotion == "sad":

        draw.line(
            (19, 43, 33, 35),
            fill=CYAN,
            width=4
        )

        draw.line(
            (63, 35, 77, 43),
            fill=CYAN,
            width=4
        )

        draw.rounded_rectangle(
            (21, 47, 31, 63),
            radius=5,
            fill=CYAN
        )

        draw.rounded_rectangle(
            (65, 47, 75, 63),
            radius=5,
            fill=CYAN
        )

        draw.arc(
            (30, 78, 66, 105),
            start=180,
            end=360,
            fill=CYAN,
            width=5
        )

    elif emotion == "angry":

        draw.line(
            (17, 33, 36, 46),
            fill=CYAN,
            width=5
        )

        draw.line(
            (60, 46, 79, 33),
            fill=CYAN,
            width=5
        )

        draw.rounded_rectangle(
            (22, 48, 32, 60),
            radius=3,
            fill=CYAN
        )

        draw.rounded_rectangle(
            (64, 48, 74, 60),
            radius=3,
            fill=CYAN
        )

        draw.arc(
            (32, 81, 64, 103),
            start=180,
            end=360,
            fill=CYAN,
            width=5
        )

    elif emotion == "excited":

        draw.line(
            [(17, 48), (26, 34), (35, 48)],
            fill=CYAN,
            width=5,
            joint="curve"
        )

        draw.line(
            [(61, 48), (70, 34), (79, 48)],
            fill=CYAN,
            width=5,
            joint="curve"
        )

        draw.pieslice(
            (28, 53, 68, 103),
            start=0,
            end=180,
            fill=CYAN
        )

    elif emotion == "confused":

        draw.ellipse(
            (16, 36, 36, 56),
            outline=CYAN,
            width=4
        )

        draw.rounded_rectangle(
            (65, 39, 75, 56),
            radius=5,
            fill=CYAN
        )

        draw.line(
            (33, 88, 61, 80),
            fill=CYAN,
            width=5
        )

    path = OUTPUT / f"{emotion}.png"

    image.save(path)

    print(f"Created: {path.name}")

    return image


def main():

    emotions = [
        "neutral",
        "happy",
        "sad",
        "angry",
        "excited",
        "confused"
    ]

    for emotion in emotions:
        create_face(emotion)

    print("\nAll six expressions generated!")


if __name__ == "__main__":
    main()