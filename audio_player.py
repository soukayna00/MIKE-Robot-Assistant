import threading
import time

from collections import deque

import numpy as np
import sounddevice as sd


class AudioPlayer:

    def __init__(self, sample_rate=24000):

        self.sample_rate = sample_rate

        self.buffers = deque()

        self.lock = threading.Lock()

        self.offset = 0

        self.closed = False

        self.last_audio_end = 0.0

        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=480,
            latency="low",
            callback=self._callback
        )

        self.stream.start()


    def _callback(
        self,
        outdata,
        frames,
        time_info,
        status
    ):

        outdata.fill(0)

        position = 0

        with self.lock:

            while position < frames and self.buffers:

                current = self.buffers[0]

                available = len(current) - self.offset

                count = min(
                    frames - position,
                    available
                )

                outdata[
                    position:position + count, 0
                ] = current[
                    self.offset:self.offset + count
                ]

                position += count

                self.offset += count

                if self.offset >= len(current):

                    self.buffers.popleft()

                    self.offset = 0

            if position:

                delay = max(
                    0,
                    time_info.outputBufferDacTime
                    - time_info.currentTime
                )

                self.last_audio_end = (
                    time.monotonic()
                    + delay
                    + position / self.sample_rate
                )


    def enqueue(self, samples):

        samples = np.asarray(
            samples,
            dtype=np.float32
        ).reshape(-1).copy()

        if not len(samples):
            return

        with self.lock:

            if not self.closed:

                self.buffers.append(samples)


    def is_playing(self):

        with self.lock:

            return (
                bool(self.buffers)
                or time.monotonic() < self.last_audio_end
            )


    def wait(self):

        while self.is_playing():

            time.sleep(0.02)


    def clear(self):

        with self.lock:

            self.buffers.clear()

            self.offset = 0

            self.last_audio_end = 0.0


    def close(self):

        if self.closed:
            return

        self.clear()

        self.closed = True

        self.stream.abort()

        self.stream.close()
