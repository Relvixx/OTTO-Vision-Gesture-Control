"""Approximate manual landmark transcriptions from the displayed screen overlay.

These are NOT MediaPipe re-inference results or exact captured landmark arrays.
They reproduce the visible geometry of the failing gestures for regression
testing of the new classifier. Pixel origin is immaterial.
"""
import unittest
from gesture_logic import classify_with_details


def pose(wrist, thumb, fingers):
    return [wrist] + thumb + sum(fingers, [])


SAMPLES = [
    ("Left at 7.5s", "3", pose((720,620), [(700,544),(650,490),(598,477),(554,488)], [
        [(645,435),(571,385),(534,350),(506,315)],
        [(643,471),(547,430),(489,404),(448,380)],
        [(637,518),(530,494),(540,522),(568,536)],
        [(629,561),(543,549),(555,564),(583,568)]])),
    ("Forward at 15s", "1", pose((476,637), [(532,623),(565,592),(604,556),(633,542)], [
        [(531,504),(552,451),(567,413),(575,382)],
        [(495,493),(494,430),(494,391),(493,358)],
        [(463,500),(454,442),(450,402),(450,366)],
        [(435,518),(416,475),(406,445),(402,414)]])),
    ("Right at 22.5s", "4", pose((414,622), [(475,593),(521,559),(559,525),(585,500)], [
        [(478,463),(525,431),(555,454),(574,485)],
        [(463,450),(489,380),(508,338),(525,302)],
        [(445,453),(457,381),(477,334),(484,300)],
        [(429,465),(426,411),(433,372),(438,340)]])),
    ("Right at 25s", "4", pose((419,601), [(481,570),(520,534),(550,500),(562,463)], [
        [(473,457),(507,420),(539,425),(557,439)],
        [(455,441),(477,389),(504,360),(525,346)],
        [(434,438),(445,385),(469,356),(491,337)],
        [(413,445),(420,397),(427,365),(439,344)]])),
]


class RecordedGeometryTests(unittest.TestCase):
    def test_approximate_recording_poses(self):
        for name, command, points in SAMPLES:
            with self.subTest(name=name):
                result = classify_with_details(points)
                self.assertEqual(result.command, command)

    def test_pose_scale_and_mirror(self):
        for name, command, points in SAMPLES:
            with self.subTest(name=name):
                mirrored = [(1000-0.7*x, 30+0.7*y) for x,y in points]
                self.assertEqual(classify_with_details(mirrored).command, command)

    def test_incomplete_pinch_not_right(self):
        name, _, points = SAMPLES[2]
        points = list(points)
        points[4] = (700,600)  # thumb and index are no longer close
        self.assertNotEqual(classify_with_details(points).command, "4")


if __name__ == "__main__":
    unittest.main()
