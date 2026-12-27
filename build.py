#!/usr/bin/env python3
# Modified by palmsnipe for Northline on 2026-12-27. See NOTICE.txt and README.md.
"""Build the Northline CarPlay-only ARM package for Homebrew."""
import zipfile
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

SDK, CORE, SHELL = os.path.join(HERE, "ihu", "openihu"), os.path.join(HERE, "core"), os.path.join(HERE, "shell")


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


def program(app, conf, out):
    """the core and the app's own sources, in one program"""
    tc = toolchain.Ihu(SDK, out)
    more = [f for f in (os.path.join(CORE, "coredll_more.spec"), os.path.join(app, "coredll_more.spec")) if os.path.exists(f)]
    tc.imports("coredll", [os.path.join(SDK, "spec", "coredll.spec")] + more)
    qt = os.path.join(app, "qt.imports")
    tc.cxx_imports("qt", qt if os.path.exists(qt) else os.path.join(SHELL, "qt.imports"))
    flags = tc.cflags + ["-Wall", "-Wextra", "-Wframe-larger-than=3900", "-I" + os.path.join(HERE, "ihu", "libc"), "-I" + CORE, "-ffile-prefix-map=%s=." % HERE,
                         "-ffile-prefix-map=%s=app" % app, '-DAPP_VERSION="%s"' % conf["VersionName"], '-DAPP_NAME="%s"' % conf["ApplicationName"]]
    objs = []
    for name, folder in (("core", CORE), ("app", SHELL)):
        objdir = os.path.join(out, "obj-" + name)
        shutil.rmtree(objdir, ignore_errors=True)
        os.makedirs(objdir)
        objs += compile_all(tc.cc, flags, sorted(glob.glob(folder + "/*.c")), objdir)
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
                         (os.path.join(app, "NOTICE.txt"), "NOTICE.txt")):
        if os.path.exists(source): shutil.copy(source, os.path.join(licenses, name))
    manifest.write_manifest(conf, os.path.join(pkg, "ManifestFile.ini"))
    print("package folder %s (%d kB)" % (pkg, sum(os.path.getsize(f) for f in glob.glob(pkg + "/**/*.*", recursive=True)) // 1024))
    return pkg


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


if __name__ == "__main__":
    main()
