"""LRCLIB URL/selection, assemble manifest, QC grid tests.

No network: fetch_json is given a fake opener.  No real clips: assemble is
tested through validation and pure command construction.  Lyrics invented.
"""

import io
import json
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from sonorama_common import SonoramaError  # noqa: E402
import fetch_lrclib  # noqa: E402
from assemble import build_ffmpeg_command, validate_manifest  # noqa: E402
from qc_contact_sheet import grid_for, parse_times, sample_times  # noqa: E402

RECORDS = [
    {"id": 111, "trackName": "Paper Boat", "artistName": "Example Singer",
     "albumName": "Test Album", "duration": 208, "instrumental": False,
     "plainLyrics": "A paper boat", "syncedLyrics": "[00:05.00]A paper boat"},
    {"id": 222, "trackName": "Paper Boat (live)", "artistName": "Example Singer",
     "albumName": None, "duration": 231, "instrumental": False,
     "plainLyrics": "A paper boat", "syncedLyrics": None},
]


class TestLrclibUrls(unittest.TestCase):
    def test_search_url_encodes_names(self):
        url = fetch_lrclib.build_search_url("Paper Boat & Rain", "Example Singer")
        parsed = urllib.parse.urlparse(url)
        self.assertEqual(parsed.scheme + "://" + parsed.netloc + parsed.path,
                         "https://lrclib.net/api/search")
        query = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(query["track_name"], ["Paper Boat & Rain"])
        self.assertEqual(query["artist_name"], ["Example Singer"])
        self.assertNotIn("album_name", query)

    def test_exact_and_id_urls(self):
        url = fetch_lrclib.build_get_url("Paper Boat", "Example Singer",
                                         "Test Album", 208.4)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(query["duration"], ["208"])
        self.assertEqual(query["album_name"], ["Test Album"])
        self.assertEqual(fetch_lrclib.build_id_url(111),
                         "https://lrclib.net/api/get/111")
        with self.assertRaises(SonoramaError):
            fetch_lrclib.build_get_url("Paper Boat", "Example Singer", None, 208)
        with self.assertRaises(SonoramaError):
            fetch_lrclib.build_search_url()
        with self.assertRaises(SonoramaError):
            fetch_lrclib.build_id_url("abc")

    def test_record_selection(self):
        self.assertEqual(fetch_lrclib.select_record(RECORDS, 1)["id"], 222)
        self.assertEqual(fetch_lrclib.select_record(RECORDS)["id"], 111)
        for bad in ([], RECORDS):
            with self.assertRaises(SonoramaError):
                fetch_lrclib.select_record(bad, 5 if bad else 0)

    def test_save_record_writes_json_and_lrc(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = fetch_lrclib.save_record(RECORDS[0], tmp)
            self.assertTrue(written["json"].is_file())
            self.assertIn("[00:05.00]", written["lrc"].read_text(encoding="utf-8"))
            self.assertIn("111", written["lrc"].name)
            plain = fetch_lrclib.save_record(RECORDS[1], tmp)
            self.assertNotIn("lrc", plain)  # never fabricated
            self.assertTrue(plain["plain"].is_file())

    def test_fetch_json_with_fake_opener(self):
        seen = {}

        def fake_open(request, timeout=None):
            seen["url"] = request.full_url
            seen["ua"] = request.get_header("User-agent")
            return io.BytesIO(json.dumps(RECORDS).encode("utf-8"))

        data = fetch_lrclib.fetch_json("https://lrclib.net/api/search?x=1",
                                       opener=fake_open)
        self.assertEqual(data[0]["id"], 111)
        self.assertIn("Sonorama", seen["ua"])


MANIFEST = {
    "fps": 24, "width": 720, "height": 1280, "output": "part1.mp4",
    "segments": [
        {"clip": "clips/a.mp4", "duration": 2.84, "label": "line 1"},
        {"clip": "clips/b.mp4", "duration": 2.0, "source_start": 1.5,
         "source_duration": 3.0, "label": "line 2 retimed"},
        {"clip": "clips/c.mp4", "duration": 4.0, "speed": 1.25},
    ],
}


class TestAssemble(unittest.TestCase):
    def test_validation_derives_frames_and_speed(self):
        plan = validate_manifest(MANIFEST, base_dir="/tmp/x", check_files=False)
        self.assertEqual(plan["segments"][0]["frames"], 68)  # 2.84*24=68.16
        self.assertEqual(plan["segments"][1]["speed"], 1.5)  # 3.0 s into 2.0 s
        self.assertEqual(plan["segments"][2]["source_span"], 5.0)
        self.assertEqual(plan["expected_frames"], 68 + 48 + 96)
        self.assertTrue(plan["segments"][0]["clip"].endswith("clips/a.mp4"))

    def test_command_is_muted_frame_exact_and_normalised(self):
        plan = validate_manifest(MANIFEST, check_files=False)
        command = build_ffmpeg_command(plan)
        joined = " ".join(command)
        self.assertIn("-an", command)                      # muted by default
        self.assertIn("trim=end_frame=68", joined)
        self.assertIn("fps=24", joined)
        self.assertIn("pad=720:1280", joined)
        self.assertIn("concat=n=3:v=1:a=0", joined)
        self.assertIn("1.500000", command)                 # source_start seek
        self.assertIn("/1.500000000", joined)              # retime speed

    def test_crop_and_keep_audio_variants(self):
        plan = validate_manifest(MANIFEST, check_files=False, fit="crop")
        joined = " ".join(build_ffmpeg_command(plan, keep_audio=True))
        self.assertIn("crop=720:1280", joined)
        self.assertIn("concat=n=3:v=1:a=1", joined)
        self.assertIn("atempo=", joined)

    def test_bad_manifests_refused(self):
        def broken(**change):
            manifest = json.loads(json.dumps(MANIFEST))
            manifest.update(change)
            return manifest

        cases = [
            broken(segments=[]),
            broken(fps=0),
            broken(fit="stretch"),
            broken(segments=[{"clip": "a.mp4", "duration": 2,
                              "speed": 2, "source_duration": 4}]),
            broken(segments=[{"clip": "a.mp4", "duration": 2, "souce_start": 1}]),
            broken(segments=[{"clip": "a.mp4", "duration": 0.01}]),  # 0 frames
            {"fps": 24},
        ]
        for manifest in cases:
            with self.assertRaises(SonoramaError):
                validate_manifest(manifest, check_files=False)
        with self.assertRaises(SonoramaError):  # missing file, when checked
            validate_manifest(MANIFEST, base_dir="/tmp/does-not-exist-sonorama")


class TestContactSheetMath(unittest.TestCase):
    def test_sample_times_are_slice_centres(self):
        self.assertEqual(sample_times(10, 4), [1.25, 3.75, 6.25, 8.75])

    def test_grids(self):
        self.assertEqual(grid_for(1, 12), (4, 3))
        self.assertEqual(grid_for(1, 10, cols=6), (6, 2))
        self.assertEqual(grid_for(3, 5), (5, 3))  # one row per clip
        with self.assertRaises(SonoramaError):
            grid_for(3, 5, cols=4)

    def test_parse_times(self):
        self.assertEqual(parse_times("0.5,1:03.2,90"), [0.5, 63.2, 90.0])


if __name__ == "__main__":
    unittest.main()
