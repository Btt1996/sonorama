"""LRC parsing and timeline tests.  All lyrics here are invented for tests."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from sonorama_common import SonoramaError, format_time, parse_lrc, parse_time  # noqa: E402
from build_timeline import build_timeline, lyric_lines  # noqa: E402

SYNTHETIC = """\
[ti:Paper Boat]
[ar:Example Singer]
[al:Test Album]
[length:01:00.00]
[00:05.00]A paper boat on a quiet street
[00:08.50]It waits for rain that never came
[00:09.20]Quick!
[00:12.00]The gutters hum a borrowed tune
[00:30.00]And still the little boat stays dry
[00:34.00]
[00:40.00]Morning folds the street away
"""


class TestTimeParsing(unittest.TestCase):
    def test_seconds_and_clock_forms(self):
        self.assertEqual(parse_time("81.21"), 81.21)
        self.assertEqual(parse_time(90), 90.0)
        self.assertAlmostEqual(parse_time("1:21.21"), 81.21)
        self.assertAlmostEqual(parse_time("0:50"), 50.0)
        self.assertAlmostEqual(parse_time("1:02:03.5"), 3723.5)
        self.assertAlmostEqual(parse_time("00:08,50"), 8.5)

    def test_bad_times(self):
        for bad in ("soon", "-3", "1:75.00", ""):
            with self.assertRaises(SonoramaError):
                parse_time(bad)

    def test_format_time(self):
        self.assertEqual(format_time(81.21), "1:21.21")
        self.assertEqual(format_time(5), "0:05.00")


class TestLrcParsing(unittest.TestCase):
    def test_standard_and_metadata(self):
        parsed = parse_lrc(SYNTHETIC)
        self.assertEqual(parsed["metadata"]["title"], "Paper Boat")
        self.assertEqual(parsed["metadata"]["artist"], "Example Singer")
        self.assertEqual(parsed["metadata"]["length_seconds"], 60.0)
        self.assertEqual(len(parsed["entries"]), 7)  # marker kept
        self.assertEqual(parsed["entries"][0]["start"], 5.0)
        self.assertEqual(parsed["entries"][0]["text"],
                         "A paper boat on a quiet street")
        self.assertEqual(parsed["entries"][5]["text"], "")  # empty marker

    def test_multiple_timestamps_expand(self):
        parsed = parse_lrc("[00:10.00][00:40.00]Sail, little paper boat\n"
                           "[00:20.00]The puddles keep their promises\n")
        self.assertEqual([e["start"] for e in parsed["entries"]],
                         [10.0, 20.0, 40.0])
        self.assertEqual(parsed["entries"][0]["text"], parsed["entries"][2]["text"])

    def test_enhanced_word_tags(self):
        parsed = parse_lrc(
            "[00:10.00]<00:10.00>Paper <00:10.50>boat <00:11.25>drifting\n"
            "[00:14.00]Home by morning\n")
        entry = parsed["entries"][0]
        self.assertEqual(entry["text"], "Paper boat drifting")
        self.assertEqual([(w["start"], w["text"]) for w in entry["words"]],
                         [(10.0, "Paper"), (10.5, "boat"), (11.25, "drifting")])

    def test_offset_added_and_ignorable(self):
        text = "[offset:+500]\n[00:10.00]Paper boat\n"
        self.assertEqual(parse_lrc(text)["entries"][0]["start"], 10.5)
        self.assertEqual(parse_lrc(text, apply_offset=False)["entries"][0]["start"],
                         10.0)

    def test_unknown_end_is_none_not_guessed(self):
        lines = lyric_lines(parse_lrc("[00:05.00]Only line\n")["entries"])
        self.assertIsNone(lines[0]["end"])


class TestTimeline(unittest.TestCase):
    def test_whole_song_uses_length_tag(self):
        timeline = build_timeline(SYNTHETIC)
        meta = timeline["metadata"]
        self.assertEqual(meta["total_duration"], 60.0)
        self.assertEqual(meta["lyric_line_count"], 6)
        self.assertIn("line starts", meta["timing_honesty_note"].lower())
        last = timeline["lines"][-1]
        self.assertEqual(last["song_end"], 60.0)
        self.assertIn("ends_at_song_duration", last["flags"])

    def test_long_gap_and_very_short_flags(self):
        lines = build_timeline(SYNTHETIC)["lines"]
        # 12.00 -> 30.00: 18 s span, surely mostly instrumental.
        self.assertIn("long_gap_likely_instrumental", lines[3]["flags"])
        self.assertEqual(lines[3]["duration"], 18.0)
        # "It waits..." lasts 0.70 s.
        self.assertIn("very_short", lines[1]["flags"])

    def test_marker_ends_line_and_leaves_real_gap(self):
        line = build_timeline(SYNTHETIC)["lines"][4]  # 30s, marker at 34s
        self.assertEqual(line["song_end"], 34.0)
        self.assertIn("ends_at_marker", line["flags"])
        self.assertEqual(line["gap_after_seconds"], 6.0)  # until 40s

    def test_line_range_with_lead_in(self):
        timeline = build_timeline(SYNTHETIC, from_line=2, to_line=3, lead_in=1.5)
        self.assertEqual([l["index"] for l in timeline["lines"]], [2, 3])
        self.assertEqual(timeline["metadata"]["selection"]["song_start"], 7.0)
        self.assertEqual(timeline["lines"][0]["relative_start"], 1.5)
        self.assertEqual(timeline["metadata"]["total_duration"], 5.0)  # 7 -> 12

    def test_timestamp_window_kept_exactly_and_clips(self):
        timeline = build_timeline(SYNTHETIC, start=parse_time("0:04"),
                                  end=parse_time("0:10"))
        self.assertEqual(timeline["metadata"]["total_duration"], 6.0)
        self.assertEqual(timeline["lines"][0]["relative_start"], 1.0)
        clipped = timeline["lines"][-1]  # "Quick!" 9.20 -> 12.00, cut at 10
        self.assertEqual(clipped["song_end"], 10.0)
        self.assertIn("clipped", clipped["flags"])

    def test_words_get_relative_times(self):
        timeline = build_timeline(
            "[00:10.00]<00:10.00>Paper <00:10.50>boat\n[00:14.00]Home\n",
            duration=20, from_line=1, to_line=1)
        words = timeline["lines"][0]["words"]
        self.assertEqual(words[0]["relative_start"], 0.0)
        self.assertEqual(words[0]["duration"], 0.5)
        self.assertEqual(words[1]["song_end"], 14.0)  # inferred, labelled upstream

    def test_missing_duration_is_an_error_not_a_guess(self):
        with self.assertRaises(SonoramaError):
            build_timeline("[00:05.00]A paper boat\n")

    def test_bad_selections(self):
        with self.assertRaises(SonoramaError):
            build_timeline(SYNTHETIC, from_line=1, to_line=99)
        with self.assertRaises(SonoramaError):
            build_timeline(SYNTHETIC, from_line=1, start=0, end=10)
        with self.assertRaises(SonoramaError):
            build_timeline(SYNTHETIC, start=10)  # no end
        with self.assertRaises(SonoramaError):  # window with no lyrics in it
            build_timeline("[00:05.00]Boat\n[00:08.00]\n", start=20, end=25)


if __name__ == "__main__":
    unittest.main()
