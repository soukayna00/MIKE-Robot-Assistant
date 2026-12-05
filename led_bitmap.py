import struct
import zlib
import base64
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent

WIDTH = 96
HEIGHT = 128

INPUT = ROOT / "mike_happy.png"
BMP_OUTPUT = ROOT / "mike_happy.bmp"
BIN_OUTPUT = ROOT / "mike_bitmap.bin"
BASE64_OUTPUT = ROOT / "mike_bitmap_base64.txt"


def create_bmp(image):
    image = image.convert("RGB")

    width, height = image.size

    row_size = width * 3
    padding_size = (4 - row_size % 4) % 4

    padding = b"\xff" * padding_size

    pixel_size = (row_size + padding_size) * height
    file_size = pixel_size + 54

    # Official BMP file header
    file_header = struct.pack(
        "<2sIHHI",
        b"BM",
        file_size,
        0,
        0,
        54
    )

    # Official BMP information header
    info_header = struct.pack(
        "<IiiHHIIiiII",
        40,
        width + (1 if padding_size == 3 else 0),
        height,
        1,
        24,
        0,
        pixel_size,
        0,
        0,
        0,
        0
    )

    pixels = bytearray()

    # Bottom-to-top rows, BGR color order
    for y in range(height - 1, -1, -1):
        for x in range(width):
            r, g, b = image.getpixel((x, y))
            pixels.extend((b, g, r))

        pixels.extend(padding)

    return file_header + info_header + pixels


def main():
    image = Image.open(INPUT).convert("RGB")

    if image.size != (WIDTH, HEIGHT):
        image = image.resize(
            (WIDTH, HEIGHT),
            Image.Resampling.NEAREST
        )

    bmp_data = create_bmp(image)

    BMP_OUTPUT.write_bytes(bmp_data)

    compressed = zlib.compress(bmp_data)

    # Original uncompressed size: 4 bytes
    size_header = struct.pack("<I", len(bmp_data))

    payload = size_header + compressed

    BIN_OUTPUT.write_bytes(payload)

    encoded = base64.b64encode(payload).decode("ascii")

    BASE64_OUTPUT.write_text(
        encoded,
        encoding="ascii"
    )

    # Verify compression
    assert zlib.decompress(payload[4:]) == bmp_data

    print("Official-style bitmap generated!")
    print("Dimensions:", image.size)
    print("BMP size:", len(bmp_data))
    print("BMP header:", bmp_data[:54].hex(" "))
    print("Size prefix:", size_header.hex(" "))
    print("Compressed size:", len(compressed))
    print("Payload size:", len(payload))
    print("Base64 length:", len(encoded))
    print("Compression verification: OK")


if __name__ == "__main__":
    main()