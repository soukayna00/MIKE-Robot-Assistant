
import struct
from pathlib import Path

ROOT = Path(__file__).parent

INPUT = ROOT / "mike_led_packet.bin"
OUTPUT = ROOT / "mike_led_packet_fixed.bin"


def fix_packets(data):

    result = bytearray()
    offset = 0
    count = 0

    while offset < len(data):

        size = struct.unpack_from("<H", data, offset)[0]
        end = offset + 2 + size

        if size < 12 or end > len(data):
            raise ValueError("Invalid packet length")

        packet = bytearray(data[offset:end])

        if packet[2:4] != b"\xaa\x55":
            raise ValueError("Invalid packet header")

        old_checksum = struct.unpack_from(
            "<H", packet, len(packet) - 2
        )[0]

        if old_checksum != sum(packet[2:-2]) & 0xFFFF:
            raise ValueError("Invalid original checksum")

        # Replace identifier 00 00 with FF FF
        packet[4:6] = b"\xff\xff"

        # Recalculate checksum
        checksum = sum(packet[2:-2]) & 0xFFFF

        packet[-2:] = struct.pack("<H", checksum)

        result.extend(packet)

        count += 1

        print(
            f"Packet {count}: identifier fixed, "
            f"checksum = {checksum:04X}"
        )

        offset = end

    print("\nTotal corrected packets:", count)

    return result


def main():

    data = INPUT.read_bytes()

    fixed = fix_packets(data)

    OUTPUT.write_bytes(fixed)

    print("Original size:", len(data))
    print("Corrected size:", len(fixed))
    print("Saved:", OUTPUT.name)


if __name__ == "__main__":
    main()
