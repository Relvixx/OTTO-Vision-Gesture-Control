import math
import unittest
from unittest.mock import patch
from gesture_logic import classify, GestureGate
from serial_link import OttoLink, LinkError


def hand(states, pinch=False):
    # Anatomically plausible 2D palm: wrist behind all finger bases.
    points = [(1.5, -0.2, 0.0)] + [(0.0, 0.0, 0.0)] * 20
    for j, idx in enumerate((5, 9, 13, 17)):
        x = j * 1.0
        if states[j] == "U":
            finger = [(x, 2+k*0.8, 0) for k in range(4)]
        else:
            finger = [(x,2,0), (x,2.8,0), (x+.5,2.8,0), (x+.5,2.1,0)]
        points[idx:idx+4] = finger
    points[4] = (points[8][0]+.1, points[8][1], points[8][2]) if pinch else (-1.,1.,0.)
    return points


class GestureTests(unittest.TestCase):
    def test_pose_mapping(self):
        for bits, pinch, expected in [
            ("UUUU",False,"1"), ("UDDD",False,"2"), ("UUDD",False,"3"),
            ("DUUU",True,"4"), ("UUUU",True,"4"), ("DDDD",False,"0"),
            ("DUDU",False,"?"), ("DUUU",False,"?")]:
            with self.subTest(bits=bits, pinch=pinch):
                self.assertEqual(classify(hand(bits,pinch)), expected)

    def test_rotation_scale_translation(self):
        a = hand("UDDD")
        b = [(-4*y + 9, 4*x - 2, 4*z + 3) for x,y,z in a]
        self.assertEqual(classify(b), "2")

    def test_bad_coordinates(self):
        self.assertEqual(classify([]), "?")
        self.assertEqual(classify([(0,0,0)]*21), "?")
        self.assertEqual(classify([(float("nan"),0,0)]*21), "?")

    def test_hold_to_move(self):
        g = GestureGate()
        self.assertIsNone(g.update("1", 0, True))
        self.assertIsNone(g.update("1", .5, True))
        g.update(None, .6, True)
        g.update(None, 1.0, True)
        g.update("1", 1.1, True)
        self.assertIsNone(g.update("1", 1.3, True))
        self.assertEqual(g.update("1", 1.6, True), "1")
        self.assertIsNone(g.update("1", 2.0, False))
        self.assertIsNone(g.update("1", 2.5, False))
        self.assertEqual(g.update("1", 3.0, True), "1")
        self.assertIsNone(g.update(None, 3.1, True))
        self.assertIsNone(g.update(None, 3.5, True))

    def test_gap_disarms(self):
        g = GestureGate()
        g.update(None, 0, True)
        g.update(None, .4, True)
        g.update("1", .5, True)
        self.assertEqual(g.update("1", 1, True), "1")
        self.assertIsNone(g.update("1", 2, True))
        self.assertIsNone(g.update("1", 2.5, True))
        self.assertFalse(g.armed)

    def test_home_once(self):
        g = GestureGate()
        g.update("0", 1, True)
        self.assertEqual(g.update("0", 1.5, True), "0")
        g.update("0", 1.6, False)
        self.assertIsNone(g.update("0", 2, True))
        self.assertTrue(g.armed)

    def test_released_pose_not_queued(self):
        g = GestureGate()
        g.update(None, 1, True)
        g.update(None, 1.5, True)
        g.update("1", 2, True)
        self.assertEqual(g.update("1", 2.5, True), "1")
        g.update("2", 3, False)
        g.update("2", 3.5, False)
        self.assertIsNone(g.update("?", 3.6, True))
        self.assertIsNone(g.update(None, 4, True))
        self.assertIsNone(g.update(None, 4.5, True))


class FakeSerial:
    def __init__(self, *args, **kwargs):
        self.data = b""
        self.writes = []
        self.closed = False
    @property
    def in_waiting(self):
        return len(self.data)
    def read(self, n):
        out, self.data = self.data[:n], self.data[n:]
        return out
    def write(self, data):
        self.writes.append(data)
        return len(data)
    def close(self):
        self.closed = True


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.t = 0.0
        self.link = OttoLink("test", serial_factory=FakeSerial, clock=lambda: self.t)
        self.link.ready = True
        self.link.status = "READY"

    def test_one_pending_and_matching_done(self):
        self.link.send("1")
        self.assertEqual(self.link.connection.writes, [b"DO 1 1\n"])
        self.assertFalse(self.link.ready)
        with self.assertRaises(LinkError):
            self.link.send("2")
        self.link.connection.data = b"BUSY 1\nDONE 99\nDO"
        self.link.poll()
        self.assertFalse(self.link.ready)
        self.link.connection.data = b"NE 1\r\n"
        self.link.poll()
        self.assertTrue(self.link.ready)
        self.link.send("4")
        self.assertEqual(self.link.connection.writes[-1], b"DO 2 4\n")

    def test_timeout_no_retry(self):
        self.link.send("1")
        self.t = 5.1
        with self.assertRaises(LinkError):
            self.link.poll()
        self.assertEqual(len(self.link.connection.writes), 1)
        self.assertFalse(self.link.ready)

    def test_reset_detected(self):
        self.link.send("1")
        self.link.connection.data = b"BOOT\n"
        with self.assertRaises(LinkError):
            self.link.poll()
        self.assertFalse(self.link.ready)

    def test_reject_unmatched_protocol_and_invalid_action(self):
        self.link.ready = False
        with self.assertRaises(LinkError):
            self.link.send("1")
        self.link.ready = True
        with self.assertRaises(ValueError):
            self.link.send("9")
        self.assertEqual(self.link.connection.writes, [])

    def test_handshake_success_and_wrong_firmware(self):
        self.link.ready = False
        old_write = self.link.connection.write
        def hello_write(data):
            self.link.connection.data += b"OTTO_GESTURE_V1\r\n"
            return old_write(data)
        self.link.connection.write = hello_write
        def tick(_):
            self.t += 0.1
        with patch("serial_link.time.sleep", side_effect=tick):
            self.link.connect()
        self.assertTrue(self.link.ready)
        self.assertEqual(self.link.connection.writes, [b"HELLO\n"])
        other = OttoLink("wrong", serial_factory=FakeSerial, clock=lambda: self.t)
        with patch("serial_link.time.sleep", side_effect=tick):
            with self.assertRaises(LinkError):
                other.connect(timeout=3)
        self.assertFalse(other.ready)
        self.assertTrue(all(w == b"HELLO\n" for w in other.connection.writes))

    def test_locked_firmware_handshake(self):
        self.link.ready = False
        def rejected(data):
            self.link.connection.data += b"ERR motion locked: diagnostics only\n"
            return len(data)
        self.link.connection.write = rejected
        def tick(_):
            self.t += .1
        with patch("serial_link.time.sleep", side_effect=tick):
            with self.assertRaisesRegex(LinkError, "motion locked"):
                self.link.connect()
        self.assertFalse(self.link.ready)

    def test_write_disconnect(self):
        def broken_write(_):
            raise OSError("disconnected")
        self.link.connection.write = broken_write
        with self.assertRaises(LinkError):
            self.link.send("1")
        self.assertFalse(self.link.ready)


if __name__ == "__main__":
    unittest.main()
