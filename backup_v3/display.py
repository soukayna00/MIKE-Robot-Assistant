import asyncio
import struct
from pathlib import Path
from bleak import BleakClient

from led_send_image import split_packets

ROOT = Path(__file__).resolve().parent
PACKETS = ROOT / "packets"

ADDRESS = "E0:6E:41:57:0E:52"

WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
READ_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"

EMOTIONS = [
    "neutral",
    "happy",
    "sad",
    "angry",
    "excited",
    "confused"
]


class MikeDisplay:

    def __init__(self):

        self.client = None
        self.responses = asyncio.Queue()
        self.lock = asyncio.Lock()
        self.current_emotion = None
        self.cache = {}

        self.load_packets()

    def load_packets(self):

        for emotion in EMOTIONS:

            path = PACKETS / f"{emotion}.bin"

            if not path.exists():
                raise FileNotFoundError(path)

            self.cache[emotion] = split_packets(
                path.read_bytes()
            )

        print("All expressions loaded!")

    def on_response(self, sender, data):

        self.responses.put_nowait(bytes(data))

    async def connect(self):

        if self.client and self.client.is_connected:
            return

        print("Connecting to Mike's display...")

        self.client = BleakClient(ADDRESS)

        await self.client.connect()

        await self.client.start_notify(
            READ_UUID,
            self.on_response
        )

        self.current_emotion = None

        print("Mike's display connected!")

    async def disconnect(self):

        if self.client and self.client.is_connected:

            try:
                await self.client.stop_notify(
                    READ_UUID
                )
            finally:
                await self.client.disconnect()

        self.current_emotion = None

        print("Display disconnected.")

    def clear_responses(self):

        while not self.responses.empty():
            self.responses.get_nowait()

    async def wait_for_ack(self, sequence):

        loop = asyncio.get_running_loop()
        deadline = loop.time() + 3

        while True:

            remaining = deadline - loop.time()

            if remaining <= 0:
                raise asyncio.TimeoutError()

            response = await asyncio.wait_for(
                self.responses.get(),
                timeout=remaining
            )

            if len(response) != 13:
                continue

            if response[:4] != b"\xaa\x55\xff\xff":
                continue

            length = struct.unpack_from(
                "<H", response, 4
            )[0]

            if length + 6 != len(response):
                continue

            checksum = struct.unpack_from(
                "<H", response, len(response) - 2
            )[0]

            if checksum != sum(response[:-2]) & 0xFFFF:
                continue

            received_sequence = struct.unpack_from(
                "<H", response, 6
            )[0]

            if received_sequence != sequence:
                continue

            if response[8:10] != b"\x81\x82":
                continue

            status = response[10]

            if status != 0:

                raise RuntimeError(
                    f"Controller error: {status:02X}"
                )

            return

    async def send_packet(self, packet):

        sequence = struct.unpack_from(
            "<H", packet, 8
        )[0]

        characteristic = (
            self.client.services.get_characteristic(
                WRITE_UUID
            )
        )

        chunk_size = min(
            120,
            characteristic.max_write_without_response_size
        )

        for attempt in range(3):

            self.clear_responses()

            for offset in range(
                0, len(packet), chunk_size
            ):

                chunk = packet[
                    offset:offset + chunk_size
                ]

                await self.client.write_gatt_char(
                    WRITE_UUID,
                    chunk,
                    response=False
                )

                await asyncio.sleep(0.03)

            try:

                await self.wait_for_ack(sequence)

                return

            except asyncio.TimeoutError:

                print(
                    f"Packet {sequence}: "
                    f"timeout, attempt {attempt + 1}/3"
                )

        raise RuntimeError(
            f"Packet {sequence} failed"
        )

    async def show(self, emotion):

        emotion = emotion.strip().lower()

        if emotion not in self.cache:
            emotion = "neutral"

        async with self.lock:

            await self.connect()

            if emotion == self.current_emotion:
                return

            print(f"Displaying: {emotion}")

            packets = self.cache[emotion]

            self.current_emotion = None

            for index, packet in enumerate(
                packets, start=1
            ):

                await self.send_packet(packet)

                print(
                    f"Packet {index}/{len(packets)} OK",
                    end="\r"
                )

                await asyncio.sleep(0.05)

            self.current_emotion = emotion

            print(f"\nMike is now {emotion}!")