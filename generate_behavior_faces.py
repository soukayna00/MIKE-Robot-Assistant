
from PIL import Image, ImageDraw
from pathlib import Path

WIDTH = 96
HEIGHT = 128

BG = (0, 0, 0)
CYAN = (0, 229, 255)

OUTPUT = Path("expressions")
OUTPUT.mkdir(exist_ok=True)


def create_face(name):

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        BG
    )

    draw = ImageDraw.Draw(image)

    def eye(x, y=38, w=20, h=26):

        draw.rounded_rectangle(
            (x, y, x + w, y + h),
            radius=6,
            fill=CYAN
        )

    def closed_eye(x):

        draw.line(
            [(x, 49), (x + 10, 53), (x + 20, 49)],
            fill=CYAN,
            width=4
        )

    def neutral_mouth():

        draw.line(
            (36, 86, 60, 86),
            fill=CYAN,
            width=4
        )

    def smile():

        draw.arc(
            (29, 68, 67, 99),
            start=10,
            end=170,
            fill=CYAN,
            width=4
        )

    def open_mouth():

        draw.ellipse(
            (35, 77, 61, 96),
            fill=CYAN
        )

    if name == "blink":

        closed_eye(15)
        closed_eye(61)
        neutral_mouth()

    elif name == "wink":

        closed_eye(15)
        eye(61)
        smile()

    elif name == "listening":

        eye(15, y=30, h=36)
        eye(61, y=30, h=36)
        neutral_mouth()

    elif name == "thinking":

        eye(20)
        eye(66)

        draw.line(
            (36, 88, 60, 81),
            fill=CYAN,
            width=4
        )

        for x in [36, 48, 60]:

            draw.ellipse(
                (x, 106, x + 4, 110),
                fill=CYAN
            )

    elif name == "speaking":

        eye(15)
        eye(61)
        open_mouth()

    elif name == "sleeping":

        closed_eye(15)
        closed_eye(61)

        draw.ellipse(
            (43, 82, 53, 90),
            fill=CYAN
        )

        draw.text((72, 17), "Z", fill=CYAN)
        draw.text((60, 29), "z", fill=CYAN)

    elif name == "curious":

        eye(15, y=32, h=32)
        eye(61, y=43, h=18)

        draw.line(
            (36, 88, 60, 81),
            fill=CYAN,
            width=4
        )

    elif name == "laughing":

        for x in [15, 61]:

            draw.arc(
                (x, 35, x + 20, 62),
                start=180,
                end=360,
                fill=CYAN,
                width=5
            )

        open_mouth()

    elif name == "bored":

        eye(15, y=45, h=12)
        eye(61, y=45, h=12)
        neutral_mouth()

    path = OUTPUT / f"{name}.png"

    image.save(path)

    print(f"Created: {path}")


FACES = [
    "blink",
    "wink",
    "listening",
    "thinking",
    "speaking",
    "sleeping",
    "curious",
    "laughing",
    "bored"
]


if __name__ == "__main__":

    for face in FACES:

        create_face(face)

    print("\nAll behavior faces generated!")
