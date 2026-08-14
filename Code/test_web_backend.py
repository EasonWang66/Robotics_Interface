"""Focused tests for the web interface's persistent data contract."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from web_backend import ApiError, SkillsService


class SkillsServiceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        task = self.root / "Data" / "Task_Descriptions" / "box_packing" / "task0"
        task.mkdir(parents=True)
        (task / "task_desc.txt").write_text("Pack the box", encoding="utf-8")
        (task.parent / "objects.txt").write_text("sand\nlime\nminiature\nmixing bin\n", encoding="utf-8")
        image = self.root / "Data" / "Portfolio_Demo" / "final-frame.png"
        image.parent.mkdir(parents=True)
        image.write_bytes(b"\x89PNG\r\n\x1a\nportfolio")
        self.service = SkillsService(self.root, ros_enabled=False)

    def tearDown(self):
        self.temp.cleanup()

    def test_skills_demos_mapping_and_recipe_use_legacy_formats(self):
        skills = [{"name": "Pick item", "description": "Lift one item"}]
        self.assertEqual(self.service.save_skills("P01", "box_packing", skills), skills)

        recording = self.service.start_recording("P01", "box_packing", "Pick item")
        self.service.stop_recording("P01", "box_packing")
        demo = recording["file"]
        self.service.set_mapping("P01", "box_packing", demo, "banana_0")
        self.assertEqual(self.service.demos("P01", "box_packing")[0]["object"], "banana_0")

        recipe = [{"skill": "Pick item", "object": "banana_0"}]
        self.assertEqual(self.service.save_recipe("P01", "box_packing", 0, recipe), recipe)
        self.assertEqual(self.service.recipe("P01", "box_packing", 0), recipe)

        self.service.delete_demo("P01", "box_packing", demo)
        mapping = self.root / "Data" / "Skills_Dataset" / "P01" / "box_packing" / "skill_object_mapping.json"
        self.assertEqual(json.loads(mapping.read_text(encoding="utf-8")), {})

    def test_preview_robot_actions_do_not_import_ros(self):
        result = self.service.robot_action("open_gripper")
        self.assertTrue(result["simulated"])
        self.assertEqual(len(result["targets"]), 2)

    def test_bimanual_actions_target_each_arm_independently_or_together(self):
        service = SkillsService(self.root, ros_enabled=True)
        with patch.object(service, "_run_robot_command") as run:
            service.robot_action("gripper", 62, arm="left")
            self.assertEqual(run.call_count, 1)
            self.assertIn("portfolio_left_arm", run.call_args.args[0])
            run.reset_mock()
            service.robot_action("lock_arm", arm="both")
            self.assertEqual(run.call_count, 2)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertTrue(any("left_arm" in command for command in commands))
            self.assertTrue(any("right_arm" in command for command in commands))

    def test_bimanual_recording_topics_include_both_arms_and_grippers(self):
        topics = self.service.recording_topics()
        for side in ("left", "right"):
            self.assertIn(f"/portfolio_{side}_arm_driver/out/joint_angles", topics)
            self.assertIn(f"/gripper_status_{side}", topics)
        self.assertIn("/camera/mask/image_raw/compressed", topics)

    def test_rejects_unsafe_participant_path(self):
        with self.assertRaises(ApiError):
            self.service.read_skills("../outside", "box_packing")

    def test_visit_progress_is_persistent(self):
        state = self.service.complete_visit_one_domain("P01", "box_packing")
        self.assertEqual(state["completedVisitOneDomains"], ["box_packing"])
        self.assertEqual(self.service.visit_state("P01"), state)

    def test_visit_three_can_create_edit_and_delete_a_domain(self):
        created = self.service.create_domain("Laundry Folding")
        self.assertEqual(created["domain"], "laundry_folding")
        saved = self.service.save_domain_definition("laundry_folding", {
            "description": "Fold clean laundry",
            "objects": "shirt (2)",
            "tasks": ["Fold both shirts", "Stack the shirts"],
        })
        self.assertEqual(saved["tasks"], ["Fold both shirts", "Stack the shirts"])
        self.assertEqual(self.service.objects("laundry_folding"), ["shirt_0", "shirt_1"])
        self.service.delete_domain("laundry_folding")
        self.assertNotIn("laundry_folding", self.service.domain_names())

    def test_completion_video_uses_newest_supported_file(self):
        domain = self.root / "Data" / "Task_Descriptions" / "box_packing"
        older = domain / "older.mp4"
        newer = domain / "newer.mov"
        older.write_bytes(b"old")
        newer.write_bytes(b"new")
        os.utime(older, (1, 1))
        os.utime(newer, (2, 2))
        self.assertEqual(self.service.completion_video("box_packing").resolve(), newer.resolve())

    def test_portfolio_image_click_assigns_a_demo_object(self):
        result = self.service.select_from_final_frame(
            "P01", "box_packing", "pick_demo_portfolio", 100, 100
        )
        png = self.service.final_frame("P01", "box_packing", "pick_demo_portfolio")
        self.assertEqual(result, {"object": "sand_0"})
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertEqual(self.service.demos("P01", "box_packing", "pick")[0]["object"], "sand_0")


if __name__ == "__main__":
    unittest.main()
