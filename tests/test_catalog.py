"""Northline release checks to run alongside SPAppstore's repo-tool.py check."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "0x000000F2"
FILES = {
    "ManifestFile.ini", "Northline.exe", "app_pane.png", "icon.png", "mini.png",
    "tile_icon.png", "licenses/GPL-2.0.txt", "licenses/NOTICE.txt",
    "licenses/carplay-core.txt", "licenses/ffmpeg-COPYING.LGPLv2.1",
    "licenses/ffmpeg-CREDITS", "licenses/openihu.txt", "qml/Key.qml",
    "qml/Theme.js", "qml/main.qml", "qml/phone.png", "qml/Recovery.qml",
}


def without_link_time(data):
    offset = struct.unpack_from("<I", data, 0x3c)[0]
    if data[offset:offset + 4] != b"PE\0\0":
        raise ValueError("Missing PE header")
    return data[:offset + 8] + bytes(4) + data[offset + 12:]


class Catalog(unittest.TestCase):
    def test_homebrew_page(self):
        app, = json.loads((ROOT / "spappstore.json").read_bytes())["apps"]
        for key, filename in (("page", "README.md"), ("changes", "CHANGELOG.md")):
            self.assertEqual(app[key], f"pages/{PACKAGE}/{filename}")
            data = (ROOT / app[key]).read_bytes()
            self.assertLess(len(data), 65536)
            self.assertIn("Bench testing only", data.decode("utf-8"))
        changes = (ROOT / app["changes"]).read_text(encoding="utf-8").splitlines()
        archive = json.loads((ROOT / "archive.json").read_bytes())
        self.assertEqual([line for line in changes if line.startswith("## ")],
                         ["## " + v["version"] for v in [app, *app["versions"], *archive]])

    def test_audio_comparison(self):
        """Isolate audio priority from all other playback and UI changes."""
        path = ROOT / "packages"
        with ZipFile(path / f"{PACKAGE}-0.4.19.zip") as baseline, \
                ZipFile(path / f"{PACKAGE}-0.4.20.zip") as media:
            self.assertCountEqual(baseline.namelist(), media.namelist())
            for name in baseline.namelist():
                with self.subTest(name=name):
                    old, new = baseline.read(name), media.read(name)
                    if name == "ManifestFile.ini":
                        text = old.decode("utf-16")
                        self.assertIn("ApplicationCategory     = 3", text)
                        for original, replacement in (
                            ('"86486272AW"', '"86486272AX"'),
                            ("AudioOutputPriority     = 1", "AudioOutputPriority     = 0"),
                            ("ApplicationVersion      = 23", "ApplicationVersion      = 24"),
                            ('"v0.4.19"', '"v0.4.20"'),
                        ):
                            self.assertEqual(text.count(original), 1)
                            text = text.replace(original, replacement)
                        self.assertEqual(text, new.decode("utf-16"))
                    else:
                        if name == "Northline.exe":
                            self.assertEqual(old.count(b"0.4.19"), 2)
                            old = without_link_time(old).replace(b"0.4.19", b"0.4.20")
                            new = without_link_time(new)
                        self.assertEqual(sha256(old).digest(), sha256(new).digest())

    def test_release(self):
        catalog = json.loads((ROOT / "spappstore.json").read_bytes())
        self.assertIs(catalog["discoverable"], False)
        app, = catalog["apps"]
        self.assertEqual((app["id"], app["name"], app["ihu"]), (PACKAGE, "Northline", ["3.2"]))
        self.assertEqual(app["icon"], f"images/{PACKAGE}.png")
        self.assertEqual((ROOT / app["icon"]).read_bytes(), (ROOT / "icon.png").read_bytes())
        last = None
        paths = set()
        previous = app["versions"]
        archived = json.loads((ROOT / "archive.json").read_bytes())
        self.assertEqual(len(previous), 12)
        self.assertEqual(archived[-1]["version"], "0.4.0")
        for release in [app, *previous, *archived]:
            self.assertEqual(release["ihu"], ["3.2"])
            code = release["versionCode"]
            if last is not None:
                self.assertLess(code, last)
            last = code
            self.assertRegex(release["version"], r"^\d+\.\d+\.\d+$")
            path = f"packages/{PACKAGE}-{release['version']}.zip"
            self.assertEqual(release["url"], path)
            self.assertNotIn(path, paths)
            paths.add(path)
            data = (ROOT / path).read_bytes()
            self.assertEqual(len(data), release["size"])
            self.assertEqual(sha256(data).hexdigest(), release["sha256"])
        self.assertEqual(paths, {p.relative_to(ROOT).as_posix() for p in (ROOT / "packages").iterdir()})
        with ZipFile(ROOT / app["url"]) as archive:
            self.assertCountEqual(archive.namelist(), FILES)
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.read("licenses/NOTICE.txt"), (ROOT / "NOTICE.txt").read_bytes())

    @unittest.skipUnless((ROOT / "build/pkg/Northline.exe").exists(), "build first to compare the ARM payload")
    def test_built_files(self):
        app, = json.loads((ROOT / "spappstore.json").read_bytes())["apps"]
        with ZipFile(ROOT / app["url"]) as archive:
            for path in FILES:
                with self.subTest(path=path):
                    built = (ROOT / "build/pkg" / path).read_bytes()
                    shipped = archive.read(path)
                    if path == "Northline.exe":
                        built, shipped = map(without_link_time, (built, shipped))
                    self.assertEqual(sha256(built).digest(), sha256(shipped).digest())


if __name__ == "__main__":
    unittest.main()
