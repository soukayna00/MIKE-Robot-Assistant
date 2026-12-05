
import asyncio
import struct
from pathlib import Path
from bleak import BleakClient
from led_send_image import split_packets

ADDRESS = "E0:6E:41:57:0E:52"

WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
READ_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"

PACKET_FILE = (
    Path(__file__).parent / "mike_led_packet_fixed.bin"
)

ACK_TIMEOUT = 3
MAX_ATTEMPTS = 3


def decode_response(data):

    if len(data) < 12:
        return None

    if data[:2] != b"\xaa\x55":
        return None

    if data[2:4] != b"\xff\xff":
        return None

    length = struct.unpack_from("<H", data, 4)[0]

    if len(data) != length + 6:
        return None

    expected = struct.unpack_from(
        "<H", data, len(data) - 2
    )[0]

    actual = sum(data[:-2]) & 0xFFFF

    if expected != actual:
        return None

    sequence = struct.unpack_from("<H", data, 6)[0]

    if len(data) != 13:
        return None

    if data[8:10] != b"\x81\x82":
        return None

    return {
        "sequence": sequence,
        "status": data[10]
    }


async def main():

    packets = split_packets(PACKET_FILE.read_bytes())
    responses = asyncio.Queue()

    def on_response(sender, data):
        print("LED response:", data.hex(" "))
        responses.put_nowait(bytes(data))

    print("Total packets:", len(packets))
    print("Connecting to Mike...")

    async with BleakClient(ADDRESS) as client:

        print("Connected:", client.is_connected)

        await client.start_notify(
            READ_UUID, on_response
        )

        characteristic = client.services.get_characteristic(
            WRITE_UUID
        )

        chunk_size = min(
            120,
            characteristic.max_write_without_response_size
        )

        print("Chunk size:", chunk_size)

        accepted = 0

        try:

            for index, packet in enumerate(packets, 1):

                sequence = struct.unpack_from(
                    "<H", packet, 8
                )[0]

                acknowledged = False

                print(
                    f"\nPacket {index}/{len(packets)}"
                    f" | Sequence: {sequence}"
                )

                for attempt in range(1, MAX_ATTEMPTS + 1):

                    print("Attempt:", attempt)

                    while not responses.empty():
                        responses.get_nowait()

                    for offset in range(
                        0, len(packet), chunk_size
                    ):

                        await client.write_gatt_char(
                            WRITE_UUID,
                            packet[offset:offset + chunk_size],
                            response=False
                        )

                        await asyncio.sleep(0.03)

                    deadline = (
                        asyncio.get_running_loop().time()
                        + ACK_TIMEOUT
                    )

                    while True:

                        remaining = (
                            deadline
                            - asyncio.get_running_loop().time()
                        )

                        if remaining <= 0:
                            break

                        try:
                            raw = await asyncio.wait_for(
                                responses.get(),
                                timeout=remaining
                            )
                        except asyncio.TimeoutError:
                            break

                        response = decode_response(raw)

                        if response is None:
                            continue

                        if response["sequence"] != sequence:
                            continue

                        status = response["status"]

                        if status != 0:

                            print("\nCONTROLLER ERROR")
                            print("Rejected packet:", index)
                            print("Error code:", status)
                            print("Packet HEX:", packet.hex(" "))
                            print("Accepted packets:", accepted)
                            print("Transmission stopped.")

                            return

                        print("Packet accepted.")
                        acknowledged = True
                        accepted += 1
                        break

                    if acknowledged:
                        break

                    print("No valid acknowledgement.")

                if not acknowledged:
                    print("Transmission failed at packet", index)
                    return

                await asyncio.sleep(0.05)

            print("\nAll packets accepted:", accepted)

        finally:
            await client.stop_notify(READ_UUID)


if __name__ == "__main__":
    asyncio.run(main())
