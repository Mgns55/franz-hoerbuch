import unittest

from abs_kids_player import franz_motion as fm
from abs_kids_player.appliance_io import scale_grayscale_value
from abs_kids_player.oled_service import franz_activity, screen_saver_frame


class FranzMotionTest(unittest.TestCase):
    def test_face_stays_visible_at_the_darkest_level(self):
        for activity in (fm.PLAYING, fm.DROWSY, fm.ASLEEP):
            for second in range(0, 60):
                with self.subTest(activity=activity, second=second):
                    face = fm.picture(fm.pose_at(activity, second)).crop((17, 25, 53, 56))
                    visible = sum(scale_grayscale_value(v, 10) >= 16 for v in face.tobytes())
                    self.assertGreater(visible, 20)

    def test_he_shows_many_expressions_while_playing(self):
        poses = [fm.pose_at(fm.PLAYING, tick / 12) for tick in range(int(fm.PLAYING_CYCLE * 12))]
        self.assertGreaterEqual({pose.eyes[0] for pose in poses}, {"open", "happy", "wide", "star", "closed"})
        self.assertTrue(any(pose.notes for pose in poses))

    def test_activity(self):
        self.assertEqual(franz_activity(True, False, False), fm.PLAYING)
        self.assertEqual(franz_activity(True, True, False), fm.DROWSY)
        self.assertEqual(franz_activity(False, True, False), fm.ASLEEP)
        self.assertEqual(franz_activity(True, False, True), fm.ASLEEP)

    def test_still_moments_give_equal_frames(self):
        frames = {screen_saver_frame(1000 + t / 12, 1000, mode="clock", activity=fm.ASLEEP).franz for t in range(120)}
        self.assertLess(len(frames), 90)

    def test_kept_pictures_are_limited(self):
        for tick in range(3000):
            fm.picture(fm.pose_at(fm.PLAYING, tick / 12))
            fm.picture(fm.pose_at(fm.ASLEEP, tick / 12))
        self.assertLessEqual(len(fm._pictures), fm.MAX_PICTURES)


if __name__ == "__main__":
    unittest.main()
