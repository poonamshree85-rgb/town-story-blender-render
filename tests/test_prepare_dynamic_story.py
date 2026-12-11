import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('prepare_dynamic_story', Path(__file__).resolve().parents[1] / 'scripts' / 'prepare_dynamic_story.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AnimationValidationTests(unittest.TestCase):
    place = {'kip': [-6.0, 0.0, 0.0], 'maya': [6.0, 0.0, 0.0]}

    def test_missing_pose_from_failed_run_keeps_actor_and_timing(self):
        action = module.normalize_action({'who': 'kip', 'do': 'pose', 'at': 'w8'}, self.place)
        self.assertEqual(action, {'who': 'kip', 'do': 'pose', 'at': 'w8', 'pose': 'shrug'})

    def test_valid_pose_is_preserved(self):
        self.assertEqual(module.normalize_action({'who': 'kip', 'do': 'pose', 'pose': 'hips'}, self.place)['pose'], 'hips')

    def test_cheer_maps_to_engine_pose(self):
        self.assertEqual(module.normalize_action({'who': 'kip', 'do': 'pose', 'pose': 'cheer'}, self.place)['pose'], 'both_arms_up')

    def test_unknown_pose_is_repaired(self):
        self.assertEqual(module.normalize_action({'who': 'kip', 'do': 'pose', 'pose': 'victory'}, self.place)['pose'], 'shrug')

    def test_missing_face_is_repaired(self):
        self.assertEqual(module.normalize_action({'who': 'kip', 'do': 'face'}, self.place)['face'], 'happy')

    def test_missing_movement_destination_is_repaired(self):
        self.assertEqual(module.normalize_action({'who': 'kip', 'do': 'run'}, self.place)['to'], [-3.0, 0.0])

    def test_missing_partner_is_rejected(self):
        self.assertIsNone(module.normalize_action({'who': 'kip', 'do': 'help_up', 'target': 'absent'}, self.place))

    def test_unknown_verb_is_rejected(self):
        self.assertIsNone(module.normalize_action({'who': 'kip', 'do': 'dance'}, self.place))

    def test_sound_does_not_need_an_actor(self):
        self.assertEqual(module.normalize_action({'do': 'sfx', 'name': 'boing'}, self.place), {'do': 'sfx', 'name': 'boing', 'at': 'w0'})


if __name__ == '__main__':
    unittest.main()
