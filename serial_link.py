"""One outstanding USB command, explicit firmware handshake, fail closed."""
import time

BAUD_RATE = 115200
PROTOCOL = "OTTO_GESTURE_V1"


class LinkError(RuntimeError):
    pass


class OttoLink:
    def __init__(self, port, *, serial_factory=None, clock=time.monotonic):
        if serial_factory is None:
            from serial import Serial
            serial_factory = Serial
        self.clock = clock
        self.connection = serial_factory(port, BAUD_RATE, timeout=0, write_timeout=0.5)
        self.buffer = bytearray()
        self.pending = None
        self.next_id = 1
        self.deadline = 0.0
        self.ready = False
        self.status = "CONNECTING"

    def _write(self, line):
        try:
            data = (line + "\n").encode("ascii")
            if self.connection.write(data) != len(data):
                raise LinkError("Incomplete serial write")
        except Exception as exc:
            self.ready = False
            self.status = "FAULT"
            raise LinkError(f"Serial write failed: {exc}") from exc

    def _lines(self):
        try:
            available = self.connection.in_waiting
            if available:
                self.buffer.extend(self.connection.read(min(available, 4096)))
        except Exception as exc:
            self.ready = False
            self.status = "FAULT"
            raise LinkError(f"Serial read failed: {exc}") from exc
        if len(self.buffer) > 8192:
            raise LinkError("Serial response too long")
        while b"\n" in self.buffer:
            line, _, rest = self.buffer.partition(b"\n")
            self.buffer = bytearray(rest)
            yield line.decode("ascii", errors="replace").strip()

    def connect(self, timeout=8.0):
        # Opening a USB serial port may reboot the ESP32.
        end = self.clock() + timeout
        next_hello = self.clock() + 2.0
        hello_sent = False
        while self.clock() < end:
            for line in self._lines():
                if hello_sent and line.startswith("ERR "):
                    self.status = "FAULT"
                    self.ready = False
                    raise LinkError(f"ESP32 handshake rejected: {line}")
                if line == PROTOCOL and hello_sent:
                    self.ready = True
                    self.status = "READY"
                    return
            if self.clock() >= next_hello:
                self._write("HELLO")
                hello_sent = True
                next_hello = self.clock() + 0.5
            time.sleep(0.03)
        raise LinkError("No OTTO_GESTURE_V1 response. Upload the matching sketch; close Serial Monitor.")

    def send(self, command):
        if not self.ready or self.pending is not None:
            raise LinkError("Controller is not ready")
        if command not in ("0", "1", "2", "3", "4"):
            raise ValueError("Invalid movement")
        request_id = self.next_id
        self.next_id = self.next_id % 999999 + 1
        self._write(f"DO {request_id} {command}")
        self.pending = request_id
        self.ready = False
        self.deadline = self.clock() + 5.0
        self.status = "BUSY"

    def poll(self):
        for line in self._lines():
            if line.startswith("DONE ") and self.pending is not None:
                if line == f"DONE {self.pending}":
                    self.pending = None
                    self.ready = True
                    self.status = "READY"
            elif line.startswith("ERR "):
                self.ready = False
                self.status = "FAULT"
                raise LinkError(f"ESP32 rejected command: {line}")
            elif line == "BOOT":
                self.ready = False
                self.status = "FAULT"
                raise LinkError("ESP32 reset during control; restart after checking power.")
        if self.pending is not None and self.clock() >= self.deadline:
            self.ready = False
            self.status = "FAULT"
            raise LinkError("No DONE response. Do not retry movement automatically.")

    def close(self):
        # No queued movement on shutdown; firmware returns home after each action.
        self.ready = False
        self.connection.close()
