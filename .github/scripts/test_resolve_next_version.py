import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import resolve_next_version as rnv  # noqa: E402


class ResolveNextVersionTest(unittest.TestCase):
    def test_parse_pubspec_and_tags(self) -> None:
        self.assertEqual(rnv.parse_pubspec_version("name: rattil\nversion: 1.0.24+12\n"), ("1.0.24", 12))
        self.assertEqual(rnv.parse_tag_version_and_build("v1.0.23"), ("1.0.23", None))
        self.assertEqual(rnv.parse_tag_version_and_build("v1.0.25-alpha.13"), ("1.0.25", 13))
        self.assertEqual(rnv.parse_tag_version_and_build("v1.0.25+13"), ("1.0.25", 13))
        self.assertEqual(rnv.parse_tag_version_and_build("version-1.0.13+1"), ("1.0.13", 1))

    def test_keeps_already_bumped_version(self) -> None:
        res = rnv.compute_next_version(
            current_version="1.0.25",
            current_build=13,
            max_play_code=11,
            other_tags=["v1.0.23", "v1.0.22"],
        )
        self.assertEqual(res["version_name"], "1.0.25")
        self.assertEqual(res["build_number"], 13)
        self.assertFalse(res["did_auto_bump"])

    def test_auto_bumps_when_build_already_on_play(self) -> None:
        res = rnv.compute_next_version(
            current_version="1.0.25",
            current_build=13,
            max_play_code=13,
            other_tags=["v1.0.25-alpha.13", "v1.0.23"],
        )
        self.assertEqual(res["version_name"], "1.0.26")
        self.assertEqual(res["build_number"], 14)
        self.assertTrue(res["did_auto_bump"])

    def test_auto_bumps_when_tag_has_higher_build_or_version(self) -> None:
        res = rnv.compute_next_version(
            current_version="1.0.24",
            current_build=12,
            max_play_code=11,
            other_tags=["v1.0.24", "v1.0.25-alpha.13"],
        )
        self.assertEqual(res["version_name"], "1.0.26")
        self.assertEqual(res["build_number"], 14)
        self.assertTrue(res["did_auto_bump"])

    def test_explicit_build_cannot_collide_with_play(self) -> None:
        res = rnv.compute_next_version(
            current_version="1.0.25",
            current_build=13,
            max_play_code=15,
            other_tags=["v1.0.25-alpha.15"],
            explicit_build="14",
        )
        self.assertEqual(res["version_name"], "1.0.26")
        self.assertEqual(res["build_number"], 16)
        self.assertTrue(res["did_auto_bump"])

    def test_update_version_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pubspec = os.path.join(tmp, "pubspec.yaml")
            consts = os.path.join(tmp, "app_constants.dart")
            with open(pubspec, "w", encoding="utf-8") as fh:
                fh.write("name: rattil\nversion: 1.0.24+12\n")
            with open(consts, "w", encoding="utf-8") as fh:
                fh.write("  static const String appVersion = '1.0.24';\n  static const String appReleaseDate = '01-01-2026';\n")
            rnv.update_version_files(pubspec, consts, "1.0.25", 13, "14-12-2026")
            with open(pubspec, encoding="utf-8") as fh:
                self.assertIn("version: 1.0.25+13", fh.read())
            with open(consts, encoding="utf-8") as fh:
                c = fh.read()
                self.assertIn("appVersion = '1.0.25';", c)
                self.assertIn("appReleaseDate = '14-12-2026';", c)


if __name__ == "__main__":
    unittest.main()
