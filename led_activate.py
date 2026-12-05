
import asyncio
from pathlib import Path
from bleak import BleakClient
from led_fix_packet import fix_packets
from led_send_image import split_packets

ADDRESS = "E0:6E:41:57:0E:52"

WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
READ_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"

ROOT = Path(__file__).parent


def on_response(sender, data):

    print("LED response:", data.hex(" "))

    if len(data) == 13:
        print(f"Status byte: 0x{data[10]:02X}")


async def main():

    raw = (ROOT / "mike_activate.bin").read_bytes()

    fixed = fix_packets(raw)

    packets = split_packets(fixed)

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

        try:

            for packet in packets:

                print("Sending:", packet.hex(" "))

                for offset in range(
                    0, len(packet), chunk_size
                ):

                    await client.write_gatt_char(
                        WRITE_UUID,
                        packet[offset:offset + chunk_size],
                        response=False
                    )

                    await asyncio.sleep(0.03)

                await asyncio.sleep(3)

            print("Activation command transmitted.")

            await asyncio.sleep(5)

        finally:

            await client.stop_notify(READ_UUID)


if __name__ == "__main__":
    asyncio.run(main())
