"""Scene planning, grouping and frame-math tests (invented lyrics only)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from sonorama_common import SonoramaError, boundary_frame, frame_math  # noqa: E402
from build_timeline import build_timeline  # noqa: E402
from plan_scenes import plan_scenes, render_markdown, split_span  # noqa: E402

# Lead-in gap 0-2, a 13 s line, three short lines, a 0.5 s line, tail gap.
SYNTHETIC = """\
[length:00:30.00]
[00:02.00]A paper boat crosses the whole harbour slowly
[00:15.00]Fold
[00:17.00]Float
[00:19.00]Drift
[00:21.00]Go!
[00:21.50]
"""


class TestFrameMath(unittest.TestCase):
    def test_81_21_seconds_at_24_fps(self):
        # 81.21 * 24 = 1949.04 -> 1949 frames = 81.208333... s.
        result = frame_math(81.21, 24)
        self.assertEqual(result["frames"], 1949)
        self.assertAlmostEqual(result["actual_seconds"], 1949 / 24)
        self.assertAlmostEqual(result["actual_seconds"], 81.2083333333, places=9)
        self.assertAlmostEqual(result["delta_seconds"], 1949 / 24 - 81.21)
        self.assertLess(result["delta_seconds"], 0)

    def test_exact_and_half_up_boundaries(self):
        self.assertEqual(frame_math(50.0, 24)["frames"], 1200)
        self.assertEqual(frame_math(50.0, 24)["delta_seconds"], 0.0)
        self.assertEqual(boundary_frame(2.5 / 24, 24), 3)  # half up, not banker's
        with self.assertRaises(SonoramaError):
            frame_math(10, 0)


class TestPlanning(unittest.TestCase):
    def setUp(self):
        self.timeline = build_timeline(SYNTHETIC)

    def test_split_span_equal_parts(self):
        self.assertEqual(len(split_span(0, 13, 6)), 3)
        for start, end in split_span(0, 13, 6):
            self.assertAlmostEqual(end - start, 13 / 3)
        self.assertEqual(split_span(0, 6, 6), [(0, 6)])

    def test_long_line_splits_and_gaps_become_scenes(self):
        plan = plan_scenes(self.timeline, fps=24, max_scene=6)
        scenes = plan["scenes"]
        self.assertEqual(scenes[0]["kind"], "instrumental_gap")  # 0-2 s
        boat = [s for s in scenes if s["line_index"] == 1]
        self.assertEqual(len(boat), 3)
        self.assertEqual([s["kind"] for s in boat],
                         ["lyric", "lyric_continuation", "lyric_continuation"])
        self.assertEqual(scenes[-1]["kind"], "instrumental_gap")  # tail to 30 s
        # Contiguous, exact cover of the window.
        for a, b in zip(scenes, scenes[1:]):
            self.assertAlmostEqual(a["relative_end"], b["relative_start"])
            self.assertEqual(a["frame_end"], b["frame_start"])
        self.assertEqual(scenes[-1]["relative_end"], 30.0)
        self.assertEqual(plan["metadata"]["total"]["frames"], 720)

    def test_very_short_flagged_not_merged(self):
        plan = plan_scenes(self.timeline)
        go = [s for s in plan["scenes"] if s["text"] == "Go!"]
        self.assertEqual(len(go), 1)
        self.assertIn("very_short", go[0]["flags"])
        self.assertEqual(go[0]["frames"], 12)  # 0.5 s at 24 fps

    def test_grouping_short_lines_keeps_internal_boundaries(self):
        plan = plan_scenes(self.timeline, max_clip=8, min_clip=4,
                           group_short_lines=True)
        grouped = [g for g in plan["generation_groups"] if len(g["scenes"]) > 1]
        self.assertTrue(grouped)
        # Fold/Float/Drift (2 s each) + Go! (0.5 s) pack into one 6.5 s clip.
        clip = next(g for g in grouped if 2 in g["line_indexes"])
        self.assertEqual(clip["line_indexes"], [2, 3, 4, 5])
        self.assertAlmostEqual(clip["needed_seconds"], 6.5)
        self.assertEqual(clip["generation_seconds"], 7)  # whole seconds, up
        self.assertAlmostEqual(clip["tail_to_trim_seconds"], 0.5)
        self.assertEqual(
            [b["offset_in_clip_seconds"] for b in clip["internal_boundaries"]],
            [2.0, 4.0, 6.0])
        for group in plan["generation_groups"]:
            self.assertLessEqual(group["needed_seconds"], 8 + 1e-9)

    def test_no_grouping_means_clip_per_scene_and_min_clip_floor(self):
        plan = plan_scenes(self.timeline, min_clip=4)
        self.assertEqual(len(plan["generation_groups"]), len(plan["scenes"]))
        tiny = next(g for g in plan["generation_groups"]
                    if abs(g["needed_seconds"] - 0.5) < 1e-9)
        self.assertEqual(tiny["generation_seconds"], 4)
        self.assertAlmostEqual(tiny["tail_to_trim_seconds"], 3.5)

    def test_scene_longer_than_max_clip_warns(self):
        plan = plan_scenes(self.timeline, max_scene=20, max_clip=8)
        self.assertTrue(any("max-clip" in w for w in plan["warnings"]))

    def test_markdown_skeleton_has_blank_creative_columns(self):
        text = render_markdown(plan_scenes(self.timeline, group_short_lines=True))
        self.assertIn("| Action | Camera | Prompt |", text)
        self.assertIn("A paper boat crosses", text)
        self.assertIn("(instrumental gap)", text)
        self.assertIn("720 frames at 24 fps", text)

    def test_bad_inputs(self):
        with self.assertRaises(SonoramaError):
            plan_scenes({"lines": []})
        with self.assertRaises(SonoramaError):
            plan_scenes(self.timeline, min_clip=9, max_clip=8)


if __name__ == "__main__":
    unittest.main()
