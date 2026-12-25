"""Host-side fault-path tests; no physical devices or subprocesses needed."""
import errno
import logging
import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from runtime_safety import (MotionSession, PortBusy, check_port_owner, read_frame,
                            CameraFault, report_fault, retry_preview_camera)
from serial_link import LinkError

class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.logger = Mock(spec=logging.Logger)
    def test_latch_closes_and_prevents_reattach(self):
        session = MotionSession(True, self.logger)
        link = Mock()
        session.attach(link)
        session.latch()
        link.close.assert_called_once()
        for now in (0, .4, .8, 1.2):
            self.assertEqual(session.step("1", now), ("PREVIEW ONLY - MOTION LOCKED", False))
        link.send.assert_not_called()
        with self.assertRaises(RuntimeError):
            session.attach(Mock())
    def test_serial_fault_propagates_without_send(self):
        session = MotionSession(True, self.logger)
        link = Mock()
        link.poll.side_effect = LinkError("lost")
        session.attach(link)
        with self.assertRaises(LinkError):
            session.step("1", 0)
        link.send.assert_not_called()
        session.latch()
        link.close.assert_called_once()
    def test_camera_enodev_has_diagnostic(self):
        cv2 = SimpleNamespace(error=RuntimeError)
        cap = Mock()
        cap.read.side_effect = OSError(errno.ENODEV, "No such device")
        with self.assertRaisesRegex(CameraFault, "errno 19"):
            read_frame(cv2, cap, 0)
    def test_busy_port_is_reported_not_killed(self):
        run = Mock(return_value=SimpleNamespace(returncode=0, stdout="46517"))
        with self.assertRaisesRegex(PortBusy, "46517"):
            check_port_owner("/dev/ttyUSB0", run=run)
        self.assertEqual(run.call_args.args[0], ["fuser", "--", "/dev/ttyUSB0"])
        run.assert_called_once()
    def test_kernel_overcurrent(self):
        self.assertTrue(report_fault(self.logger, "CAMERA_FAULT", CameraFault("lost"),
            "/dev/ttyUSB0", 0, 0, snapshot=lambda _: (["usb: over-current condition"], "mock")))
        self.logger.critical.assert_called_once()
    def test_preview_retry_bounded(self):
        cap = Mock()
        cap.isOpened.return_value = False
        cv2 = SimpleNamespace(error=RuntimeError, CAP_V4L2=200, VideoCapture=Mock(return_value=cap))
        with self.assertRaisesRegex(CameraFault, "after 3 attempts"):
            retry_preview_camera(cv2, 0, self.logger, sleep=lambda _: None)
        self.assertEqual(cv2.VideoCapture.call_count, 3)
        self.assertEqual(cap.release.call_count, 3)
    def test_demo_requires_neutral_after_reset(self):
        session = MotionSession(False, self.logger)
        session.step(None, 0)
        session.step(None, .5)
        session.step("1", .6)
        self.assertEqual(session.step("1", 1.1)[0], "DEMO BUSY")
        session.reset_demo()
        session.step("1", 2)
        self.assertEqual(session.step("1", 2.5)[0], "DEMO READY")
        self.assertFalse(session.gate.armed)
