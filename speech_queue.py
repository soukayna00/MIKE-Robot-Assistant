import queue
import threading

from voice_onnx_client import speak, wait_voice, stop_voice


class SpeechQueue:

    def __init__(self):
        self.queue = queue.Queue()
        self.closed = False

        self.worker = threading.Thread(
            target=self._worker,
            daemon=True
        )

        self.worker.start()

    def _worker(self):
        while True:
            text = self.queue.get()

            try:
                if text is None:
                    return

                speak(text)

            except Exception as error:
                print(f"Speech error: {error}")

            finally:
                self.queue.task_done()

    def say(self, text):
        if self.closed:
            raise RuntimeError("Speech queue is closed")

        if text.strip():
            self.queue.put(text.strip())

    def wait(self):
        self.queue.join()
        wait_voice()

    def clear(self):
        while True:
            try:
                self.queue.get_nowait()
                self.queue.task_done()

            except queue.Empty:
                break

    def close(self):
        if self.closed:
            return

        self.closed = True
        self.clear()
        self.queue.put(None)
        self.worker.join()
        stop_voice()
import queue
import threading

from voice_onnx_client import speak, wait_voice, stop_voice, interrupt_voice


class SpeechQueue:

    def __init__(self):
        self.queue = queue.Queue()
        self.closed = False

        self.worker = threading.Thread(
            target=self._worker,
            daemon=True
        )

        self.worker.start()

    def _worker(self):
        while True:
            text = self.queue.get()

            try:
                if text is None:
                    return

                speak(text)

            except Exception as error:
                print(f"Speech error: {error}")

            finally:
                self.queue.task_done()

    def say(self, text):
        if self.closed:
            raise RuntimeError("Speech queue is closed")

        if text.strip():
            self.queue.put(text.strip())

    def wait(self):
        self.queue.join()
        wait_voice()

    def clear(self):
        while True:
            try:
                self.queue.get_nowait()
                self.queue.task_done()

            except queue.Empty:
                break

    def interrupt(self):
        self.clear()
        interrupt_voice()

    def close(self):
        if self.closed:
            return

        self.closed = True
        self.clear()
        self.queue.put(None)
        self.worker.join()
        stop_voice()
