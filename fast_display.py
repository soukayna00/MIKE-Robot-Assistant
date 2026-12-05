import asyncio
import struct
import time
from pathlib import Path

from bleak import BleakClient

ROOT = Path(__file__).resolve().parent

ADDRESS = "E0:6E:41:57:0E:52"

WRITE_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
READ_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"

ACTIVATIONS = ROOT / "activations"


class MikeDisplay:

    def __init__(self):

        self.client = None

        self.queue = asyncio.Queue()

        self.lock = asyncio.Lock()

        self.current_expression = None

        self.sequence = 100

        self.packets = {}

        for path in ACTIVATIONS.glob("*.bin"):

            packet = path.read_bytes()

            if len(packet) != 22:
                raise ValueError(
                    f"Invalid activation: {path.name}"
                )

            if packet[2:4] != b"\xaa\x55":
                raise ValueError(
                    f"Invalid header: {path.name}"
                )

            self.packets[path.stem] = packet

        print(
            f"Loaded {len(self.packets)} "
            "fast expressions."
        )

    # ======================================
    # BLUETOOTH CONNECTION
    # ======================================

    def on_response(self, sender, data):

        self.queue.put_nowait(bytes(data))

    async def connect(self):

        if self.client and self.client.is_connected:
            return

        self.current_expression = None

        self.client = BleakClient(ADDRESS)

        print("Connecting to Mike's display...")

        try:

            await self.client.connect()

            await self.client.start_notify(
                READ_UUID,
                self.on_response
            )

        except Exception:

            if self.client.is_connected:
                await self.client.disconnect()

            self.client = None

            raise

        print("Fast display connected!")

    async def disconnect(self):

        if self.client:

            try:

                if self.client.is_connected:

                    try:
                        await self.client.stop_notify(
                            READ_UUID
                        )
                    finally:
                        await self.client.disconnect()

            finally:

                self.client = None
                self.current_expression = None

        print("Display disconnected.")

    # ======================================
    # PACKET GENERATION
    # ======================================

    def next_sequence(self):

        self.sequence += 1

        if self.sequence > 65534:
            self.sequence = 100

        return self.sequence

    def build_packet(self, emotion, sequence):

        packet = bytearray(
            self.packets[emotion]
        )

        packet[4:6] = b"\xff\xff"

        struct.pack_into(
            "<H",
            packet,
            8,
            sequence
        )

        checksum = sum(
            packet[2:-2]
        ) & 0xFFFF

        struct.pack_into(
            "<H",
            packet,
            len(packet) - 2,
            checksum
        )

        return bytes(packet)

    # ======================================
    # ACKNOWLEDGEMENT
    # ======================================

    def decode_ack(self, data, sequence):

        if len(data) != 13:
            return None

        if data[:4] != b"\xaa\x55\xff\xff":
            return None

        if data[8:10] != b"\x81\x82":
            return None

        expected = struct.unpack_from(
            "<H", data, 11
        )[0]

        actual = sum(data[:-2]) & 0xFFFF

        if expected != actual:
            return None

        received_sequence = struct.unpack_from(
            "<H", data, 6
        )[0]

        if received_sequence != sequence:
            return None

        return data[10]

    async def wait_for_ack(self, sequence):

        deadline = time.perf_counter() + 2

        while True:

            remaining = (
                deadline - time.perf_counter()
            )

            if remaining <= 0:
                raise TimeoutError(
                    "Display acknowledgement timeout"
                )

            data = await asyncio.wait_for(
                self.queue.get(),
                timeout=remaining
            )

            status = self.decode_ack(
                data,
                sequence
            )

            if status is None:
                continue

            if status != 0:

                raise RuntimeError(
                    f"Controller error: {status}"
                )

            return

    # ======================================
    # FAST EXPRESSION SWITCHING
    # ======================================

    async def show(self, emotion):

        if emotion not in self.packets:

            emotion = "neutral"

        async with self.lock:

            await self.connect()

            if emotion == self.current_expression:
                return

            start = time.perf_counter()

            for attempt in range(3):

                sequence = self.next_sequence()

                packet = self.build_packet(
                    emotion,
                    sequence
                )

                while not self.queue.empty():
                    self.queue.get_nowait()

                try:

                    await self.client.write_gatt_char(
                        WRITE_UUID,
                        packet,
                        response=False
                    )

                    await self.wait_for_ack(
                        sequence
                    )

                    self.current_expression = emotion

                    elapsed = (
                        time.perf_counter() - start
                    ) * 1000

                    print(
                        f"Display: {emotion} | "
                        f"ACK: {elapsed:.1f} ms"
                    )

                    return

                except TimeoutError:

                    self.current_expression = None

                    print(
                        f"Retry {attempt + 1}/3"
                    )

                except Exception:

                    self.current_expression = None

                    raise

            raise RuntimeError(
                f"Could not activate {emotion}"
            )