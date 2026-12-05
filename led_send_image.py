
import asyncio
import struct
from pathlib import Path
from bleak import BleakClient

ADDRESS = "E0:6E:41:57:0E:52"

WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
READ_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"

PACKET_FILE = Path(__file__).parent / "mike_led_packet.bin"


def split_packets(data):
    packets = []
    offset = 0

    while offset < len(data):

        if offset + 2 > len(data):
            raise ValueError("Incomplete packet length")

        size = struct.unpack_from("<H", data, offset)[0]

        end = offset + 2 + size

        if end > len(data) or size < 12:
            raise ValueError("Invalid packet size")

        packet = data[offset:end]
        body = packet[2:]

        if body[:2] != b"\xaa\x55":
            raise ValueError("Invalid packet header")

        expected = struct.unpack("<H", body[-2:])[0]
        actual = sum(body[:-2]) & 0xFFFF

        if expected != actual:
            raise ValueError("Invalid checksum")

        packets.append(packet)
        offset = end

    return packets


def on_response(sender, data):
    print("LED response:", data.hex(" "))


async def main():

    if not PACKET_FILE.exists():
        print("Binary file not found:", PACKET_FILE)
        return

    data = PACKET_FILE.read_bytes()
    packets = split_packets(data)

    print("Total bytes:", len(data))
    print("Total packets:", len(packets))
    print("All checksums valid.")
    print("Connecting to Mike...")

    async with BleakClient(ADDRESS) as client:

        print("Connected:", client.is_connected)

        await client.start_notify(
            READ_UUID,
            on_response
        )

        characteristic = client.services.get_characteristic(
            WRITE_UUID
        )

        chunk_size = min(
            120,
            characteristic.max_write_without_response_size
        )

        print("Bluetooth chunk size:", chunk_size)

        try:

            for index, packet in enumerate(packets, 1):

                print(
                    f"Sending packet {index}/{len(packets)} "
                    f"({len(packet)} bytes)"
                )

                for offset in range(
                    0, len(packet), chunk_size
                ):

                    chunk = packet[
                        offset:offset + chunk_size
                    ]

                    await client.write_gatt_char(
                        WRITE_UUID,
                        chunk,
                        response=False
                    )

                    await asyncio.sleep(0.03)

                await asyncio.sleep(0.3)

            print("Image transmission completed.")
            print("Waiting for LED responses...")

            await asyncio.sleep(10)

        finally:

            await client.stop_notify(READ_UUID)


if __name__ == "__main__":
    asyncio.run(main())
