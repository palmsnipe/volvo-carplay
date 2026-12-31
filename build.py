#!/usr/bin/env python3
# Modified by palmsnipe for Northline on 2026-12-28 for 0.4.0. See NOTICE.txt and README.md.
"""Build the Northline CarPlay-only ARM package for Homebrew."""
import zipfile
import hashlib
import runpy
from pathlib import Path
import glob
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ihu"))
import manifest  # noqa: E402
import toolchain  # noqa: E402

SDK, CORE, SHELL = os.path.join(HERE, "ihu", "openihu"), os.path.join(HERE, "vendor", "carplay-core", "core"), os.path.join(HERE, "shell")


def compile_all(cc, flags, sources, objdir):
    """compiles all of them, several at a time; returns the objects"""
    def one(src):
        obj = os.path.join(objdir, os.path.splitext(os.path.basename(src))[0] + ".o")
        r = subprocess.run(cc + flags + ["-c", "-o", obj, src], capture_output=True, text=True)
        return obj, r.returncode, r.stderr.strip()
    with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        done = list(pool.map(one, sources))
    for _, _, said in done:
        if said: print(said)
    if any(bad for _, bad, _ in done):
        sys.exit("FAILED")
    return [obj for obj, _, _ in done]


def decoder(tc, flags, out):
    """FFmpeg's H.264 decoder (third_party/ffmpeg, unchanged) for the map on the driver display, and h264/, which stands in for the rest of FFmpeg"""
    soft, ff = os.path.join(HERE, "vendor", "carplay-core", "h264"), os.path.join(HERE, "vendor", "carplay-core", "third_party", "ffmpeg")
    sources = [f for f in sorted(glob.glob(ff + "/lib*/*.c") + glob.glob(ff + "/lib*/arm/*.[cS]")) if not f.endswith(("_template.c", "/neon.S", "/asm.S"))]
    objdir = os.path.join(out, "obj-h264")
    shutil.rmtree(objdir, ignore_errors=True)
    os.makedirs(objdir)
    # Apply the map decoder change to a temporary copy, as for core32 below.
    source = Path(objdir) / "decoder.c"
    shutil.copyfile(Path(soft) / "decoder.c", source)
    subprocess.run(["git", "apply", "--no-index", "--directory=build/obj-h264",
                    "core/map-decoder.patch"], cwd=HERE, check=True)
    return compile_all(tc.cc, ["-I" + soft, "-I" + os.path.join(soft, "libc"), "-I" + ff] + [f for f in flags if not f.startswith("-W")]
                       + "-w -std=c11 -fno-math-errno -ffunction-sections -fdata-sections -DHAVE_AV_CONFIG_H -mfpu=neon".split(), sources + [str(source), os.path.join(soft, "back.S")], objdir)


def program(app, conf, out):
    """the core and the app's own sources, in one program"""
    if not os.path.isfile(os.path.join(CORE, "carplay_core.h")):
        sys.exit("Missing CarPlay Core. Run git submodule update --init --recursive.")
    tc = toolchain.Ihu(SDK, out)
    more = [f for f in (os.path.join(CORE, "coredll_more.spec"), os.path.join(app, "coredll_more.spec")) if os.path.exists(f)]
    tc.imports("coredll", [os.path.join(SDK, "spec", "coredll.spec")] + more)
    qt = os.path.join(app, "qt.imports")
    tc.cxx_imports("qt", qt if os.path.exists(qt) else os.path.join(SHELL, "qt.imports"))
    # Patch only the temporary build tree. Keep the official submodule pristine.
    overlay = Path(out) / "core32"
    shutil.rmtree(overlay, ignore_errors=True)
    shutil.copytree(CORE, overlay)
    subprocess.run(["git", "apply", "--no-index", "--directory=build/core32",
                    "core/driver-display.patch"], cwd=HERE, check=True)
    flags = tc.cflags + ["-Wall", "-Wextra", "-Wframe-larger-than=3900", "-I" + os.path.join(HERE, "ihu", "libc"), "-I" + str(overlay), "-I" + CORE, "-I" + os.path.join(HERE, "core"), "-ffile-prefix-map=%s=." % HERE,
                         "-ffile-prefix-map=%s=app" % app, '-DAPP_VERSION="%s"' % conf["VersionName"], '-DAPP_NAME="%s"' % conf["ApplicationName"]]
    objs = decoder(tc, flags, out)
    for name, folder in (("core", CORE), ("app", SHELL)):
        objdir = os.path.join(out, "obj-" + name)
        shutil.rmtree(objdir, ignore_errors=True)
        os.makedirs(objdir)
        sources = sorted(glob.glob(folder + "/*.c"))
        if folder == CORE:
            # Northline overrides lifecycle, presentation and logging, adding the benchmark.
            overrides = os.path.join(HERE, "core")
            sources = [os.path.join(overrides, os.path.basename(f)) if os.path.basename(f) in ("carplay.c", "log.c", "screen.c") else f for f in sources]
            sources.append(os.path.join(overrides, "benchmark.c"))
            # Northline supports the 3.2 display and session lifecycle only.
            sources = [str(overlay / Path(f).name) if Path(f).parent == Path(CORE) else f
                       for f in sources if Path(f).name not in ("car30.c", "graph30.c", "plane.c", "rejoin30.c")]
            neon = str(overlay / "convert.c")
            sources.remove(neon)
            objs += compile_all(tc.cc, flags + ["-mfpu=neon"], [neon], objdir)
        objs += compile_all(tc.cc, flags, sources, objdir)
        objs += compile_all(tc.cxx, flags + tc.cxxflags, sorted(glob.glob(folder + "/*.cpp")), objdir)
    return tc.link(conf["ViewProcess"], objs, ["coredll", "qt"])


def icon(picture, side, share):
    """share: how much of the canvas it takes"""
    inner = round(side * share)
    canvas = Image.new("RGBA", (side, side))
    canvas.paste(picture.resize((inner, inner), Image.LANCZOS), ((side - inner) // 2,) * 2)
    return canvas


def package(app, conf, out):
    exe, pkg = program(app, conf, out), os.path.join(out, "pkg")
    shutil.rmtree(pkg, ignore_errors=True)
    shutil.copytree(os.path.join(app, "qml"), os.path.join(pkg, "qml"))
    picture = Image.open(os.path.join(app, "icon.png")).convert("RGBA")
    for name, side, share in (("app_pane", 84, 0.68), ("icon", 84, 0.68), ("mini", 80, 0.8), ("tile_icon", 176, 0.8)):
        icon(picture, side, share).save(os.path.join(pkg, name + ".png"))
    shutil.copy(exe, pkg)
    licenses = os.path.join(pkg, "licenses")
    os.makedirs(licenses)
    for source, name in ((os.path.join(HERE, "LICENSE"), "GPL-2.0.txt"), (os.path.join(SDK, "LICENSE"), "openihu.txt"), (os.path.join(HERE, "CORE-NOTICE.txt"), "carplay-core.txt"),
                         (os.path.join(CORE, "..", "third_party", "ffmpeg", "COPYING.LGPLv2.1"), "ffmpeg-COPYING.LGPLv2.1"),
                         (os.path.join(CORE, "..", "third_party", "ffmpeg", "CREDITS"), "ffmpeg-CREDITS"),
                         (os.path.join(app, "NOTICE.txt"), "NOTICE.txt")):
        if os.path.exists(source): shutil.copy(source, os.path.join(licenses, name))
    manifest.write_manifest(conf, os.path.join(pkg, "ManifestFile.ini"))
    print("package folder %s (%d kB)" % (pkg, sum(os.path.getsize(f) for f in glob.glob(pkg + "/**/*.*", recursive=True)) // 1024))
    return pkg


def homebrew(conf, pkg, zipped):
    """Build a single app for Homebrew's USB importer and verify every byte."""
    tool = runpy.run_path(str(Path(CORE).parent / "ihu" / "vbf.py"))
    package_id = conf["PackageID"]
    version = conf["VersionName"]
    part = conf["PartNumber"]
    target = "HDD3\\Qt\\" + package_id + "\\app\\"
    with zipfile.ZipFile(zipped) as archive:
        files = [(n.replace("/", "\\"), archive.read(n)) for n in archive.namelist()]
    files.sort(key=lambda pair: pair[0] != "ManifestFile.ini")
    if tool["read_manifest"](pkg)[0] != int(package_id, 16):
        raise ValueError("Manifest and package IDs differ")
    blob = tool["build"]([(target, files)], part[:8], part[8:])
    _, _, modules, contents = tool["check"](blob)
    if (len(modules) != 1 or modules[0]["P"] != target or len(contents) != len(files)
            or list(zip([f[0] for f in modules[0]["files"]], contents)) != files):
        raise ValueError("Homebrew package did not round-trip")
    root = Path(zipped).parent / ("Homebrew-" + version)
    dest = root / "USB" / "Northline" / ("Northline-" + version + ".vbf")
    dest.parent.mkdir(parents=True, exist_ok=True)
    (root / "USB" / "Northline-logs").mkdir(exist_ok=True)
    dest.write_bytes(blob)
    digest = hashlib.sha256(blob).hexdigest()
    (root / "SHA256SUMS").write_text(f"{digest}  USB/Northline/{dest.name}\n")
    print("Homebrew import", dest)


def main():
    out = os.path.join(HERE, "build")
    conf = manifest.read_conf(os.path.join(HERE, "app.conf"))
    pkg = package(HERE, conf, out)
    dest = os.path.join(out, conf["PackageID"] + "-" + conf["VersionName"] + ".zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for root, dirs, names in os.walk(pkg):
            dirs.sort()
            for name in sorted(names):
                path = os.path.join(root, name)
                archive.write(path, os.path.relpath(path, pkg))
    print(dest)
    homebrew(conf, pkg, dest)


if __name__ == "__main__":
    main()
