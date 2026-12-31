"""Tests for check_readmes.py: python3 -m unittest discover -s tests"""
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "readme-duet", "scripts", "check_readmes.py")
spec = importlib.util.spec_from_file_location("check_readmes", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

GOOD = """# Tool

![The main window](docs/images/main.png)

See [the guide](docs/guide.md#first-steps) and [README-forAI.md](README-forAI.md).
"""
AGENT = "# README for AI agents\n\nThe code is in `src/app.py`, the tests in `tests/*.py`.\n"


class CheckReadmes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.write("docs/images/main.png", "x")
        self.write("docs/guide.md", "# Guide\n\n## First steps\n")
        self.write("src/app.py", "")
        self.write("tests/test_app.py", "")
        self.write("README.md", GOOD)
        self.write("README-forAI.md", AGENT)

    def write(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def run_check(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check.main([self.root, *args])
        return code, out.getvalue()

    def assert_finds(self, code, *parts):
        got, out = self.run_check()
        self.assertEqual(got, code, out)
        for part in parts:
            self.assertIn(part, out)

    def test_good_pair_is_clean(self):
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("0 errors, 0 warnings", out)

    def test_missing_file_picture_and_heading(self):
        self.write("README.md", GOOD + "\n[a](docs/none.md)\n<img src=\"no.png\" alt=\"b\">\n[c](docs/guide.md#nope)\n[d](#nope)\n")
        self.assert_finds(1, "README.md:7: not found: docs/none.md", "README.md:8: not found: no.png",
                          "no such heading: docs/guide.md#nope", "no such heading: #nope", "4 errors")

    def test_picture_inside_a_link(self):
        self.write("README.md", GOOD + "\n[![shot](docs/gone.png)](docs/lost.md)\n")
        self.assert_finds(1, "not found: docs/gone.png", "not found: docs/lost.md")

    def test_letter_case(self):
        self.write("README.md", GOOD.replace("images/main.png", "images/Main.png"))
        self.assert_finds(1, "wrong letter case", "docs/images/main.png")

    def test_ignored_file(self):
        self.write(".gitignore", "*.png\n")
        self.assert_finds(1, "git ignores it: docs/images/main.png")

    def test_code_is_not_a_link(self):
        self.write("README.md", GOOD + "\n`[a](none.md)`\n\n```md\n[b](none.md)\n```\n<!-- [c](none.md) -->\n")
        self.assert_finds(0, "0 errors, 0 warnings")

    def test_alt_text(self):
        self.write("README.md", GOOD + "\n![](docs/images/main.png)\n<img src=\"docs/images/main.png\">\n"
                   "<img src=\"docs/images/main.png\" alt=\"\">\n")
        self.assert_finds(0, "README.md:7: picture without alt text", "README.md:8: picture without alt text", "2 warnings")

    def test_token_is_an_error_and_is_not_printed(self):
        token = "ghp_" + "a1B2" * 9
        self.write("README-forAI.md", AGENT + f"\n```sh\nexport T={token}\n```\n")
        self.assert_finds(1, "README-forAI.md:6: looks like a GitHub token")
        self.assertNotIn(token, self.run_check()[1])

    def test_personal_data(self):
        self.write("README-forAI.md", AGENT + "\n/Users/jane/x C:\\Users\\jane\\x /home/user/x jane@mail.org a@example.com\n")
        self.assert_finds(0, "/Users/jane", "C:\\Users\\jane", "jane@mail.org", "3 warnings")

    def test_paths_in_the_agent_file(self):
        self.write("README-forAI.md", AGENT + "\n`app.py` `src/` `src/old.py` `gone.py` `python src/x.py` `<name>.py` `v1.2`\n")
        self.assert_finds(0, "that is intended: src/old.py, gone.py\n")

    def test_long_unlinked_readme_and_agent_picture(self):
        self.write("README.md", "# Tool\n\n" + "word " * 900)
        self.write("README-forAI.md", AGENT + "\n![a](docs/images/main.png)\n")
        self.assert_finds(0, "words is long", "no link to README-forAI.md", "has pictures")

    def test_headings_like_github(self):
        text = ("# A & B: `code` (v1.0)\n## Same\n## Same\n## \U0001f680 Go\n## [Link](x.md) text\n## snake_case\n"
                "Under\n-----\n<a name=\"Own\"></a>\n```\n# not a heading\n```\n## Ça va\n")
        self.assertEqual(check.anchors(text), {"a--b-code-v10", "same", "same-1", "-go", "link-text", "snake_case",
                                               "under", "own", "ça-va"})

    def test_other_names_and_places(self):
        os.remove(os.path.join(self.root, "README-forAI.md"))
        os.rename(os.path.join(self.root, "README.md"), os.path.join(self.root, "readme.md"))
        self.assert_finds(1, "readme.md:5: not found: README-forAI.md")
        self.write("pkg/README.md", "[up](../docs/guide.md) [top](/src/app.py) [out](../../issues)")
        code, out = self.run_check("--file", "pkg/README.md")
        self.assertEqual(code, 0, out)
        self.assertIn("leaves the repository", out)

    def test_nothing_to_check(self):
        with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as stop:
                check.main([empty])
        self.assertEqual(stop.exception.code, 2)

    def test_online(self):
        self.write("README.md", GOOD + "\n[a](https://a.test/gone) [b](https://b.test/slow) [c](https://c.test/ok#x) [d](http://localhost:1)\n")
        answers = {"https://a.test/gone": ("error", "HTTP 404"), "https://b.test/slow": ("warning", "HTTP 429"),
                   "https://c.test/ok": None}
        with mock.patch.object(check, "fetch", answers.__getitem__):
            code, out = self.run_check("--online")
        self.assertEqual(code, 1)
        self.assertIn("error: README.md:7: HTTP 404: https://a.test/gone", out)
        self.assertIn("warning: README.md:7: HTTP 429: https://b.test/slow", out)
        self.assertIn("1 errors, 1 warnings, 3 web links opened", out)


if __name__ == "__main__":
    unittest.main()
