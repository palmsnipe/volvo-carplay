#!/usr/bin/env python3
"""Runs Northline.exe, the very file for the unit, in an ARM emulator. Or that of your app, if it has the example's shell.cpp and
the same names for what goes between that and the page: APP_PKG=path/to/MyApp/build/pkg

  python build.py && python tests/test_unit.py [story] [-v]        needs: pip install "unicorn>=2"

Windows CE, Qt, OpenGL ES and the decoder are stand-ins, from SensusAuto's tests/emulate.py (GPL 2.0). The unit's CarPlay program, its menu,
its player and the iPhone are stand-ins too, made after what the programs of an IHU 3.2 do. So this shows that the program does what it
should with them, not that the unit behaves like them. Time is made up."""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

STORIES = ["show", "small", "menu", "jam", "silent", "nothing", "gone", "stale", "other", "closed", "refused", "back", "busy", "leave", "own", "faster", "clock", "swipes", "broken", "early", "again", "tile", "smalltile", "rival", "connecting", "wrongplaces", "show_new", "menu_new", "leave_new", "tile_new", "other_new", "connecting_new", "wrongplaces_new",
           "map", "mapchip", "mapkeys", "mapslow", "mapother", "map_new", "mapdown", "maptries", "mapback", "mapwrong", "mapdeaf", "maptaken", "share", "shareknown", "shareother", "sharedown", "sharetwice", "early4", "direct", "directother", "directfew", "directstart", "sorting", "reverse", "reverse_call", "reverse_dark", "reverse_short", "reverse_end", "reverse_new", "lateword", "replug", "sametime"]
STORIES.extend(("bezel", "bezel_new", "bezelswipe", "bezelswipe_new", "bezeledge", "bezeloverlap",
                "bezelonly", "bezelquick", "bezeloutside", "bezelcamera"))
STORIES.extend(("rectswap", "rectswap_new", "rectthread", "rectchanged", "rectgone", "rectnormal", "rectnext", "rectsame", "rectthreadsame"))
STORIES.extend(("plughide", "plughide_new", "plugtile", "pluglate", "plugwill", "plugsteady", "plugclosed", "plugcancel", "pluglimit"))
STORIES.extend(("swapwait", "swapwait_new", "swaplate", "swapcancel"))
STORIES.extend(("camera", "cameramedia", "cameralayout", "cameralong", "camerarapid", "camerareject",
                "cameraoverlay", "cameraauto", "cameranoframe", "camerahome", "cameraunplug", "camerastop",
                "cameraclosed", "cameracall", "camerapopup", "cameraoff", "cameranative", "cameraread",
                "camerasilentlayout", "camerachanging", "camerasecond"))
STORIES.extend(("camerahomedismiss", "camerahomelate", "camerahomebounce", "camerahomereopen",
                "camerahomeafter", "camerahometap"))
STORIES.extend(("mapread", "maplog", "mapburst", "maplongburst", "mapcallburst"))
STORIES.extend(("mappark", "mapcall", "mapdark", "mapchain", "mapwaiting", "mapexit", "mapbudget", "mapbadreply"))
STORIES.extend(("parking", "ambiguous", "mapcamera", "rate"))
STORIES.extend(("edgehold", "edgehold_new", "edgewrap", "queueidle", "queueidle_new"))
STORIES.extend(("idlelist", "idlelist_new", "idlechange", "overlap", "overlap_new", "overlapshort", "idlecamerahome", "idlecamerahome_new"))
STORIES.extend(("exitbusy", "exitbusy_new", "usbphone", "usbphone_new", "usbinterrupt", "usbunknown", "usbstale", "usbretry", "callreturn", "eglfirst", "benchmark", "benchpartial"))
STORIES.extend(("copying", "copydirect", "longline", "mapreport", "maphidden", "maphandles", "mapkill", "mapleft", "mapend", "ringlater"))
STORIES.extend(("nextphone", "mapleaves", "mapcut", "mapcomes", "mapolder", "mapstale"))
STORIES.extend(("ownpage", "owntile", "ownopen", "ownstale", "ownlast", "ownlasttile", "ownturn", "ownback",
                "ownend", "ownrace", "guard_return", "guard_interrupted", "ownpreview", "owninterrupt", "owncall",
                "ownback_new", "ownlasttile_new", "ownquick", "ownquickgap", "ownquicklate", "owncancel"))
STORIES.extend(("awayunplug", "awayclose", "awayunplug_new", "awayclose_new",
                "awaybrief", "awaytile", "awayboot", "awaycover", "awayreopen", "awayguard", "awaycancel"))
STORIES.extend(("glluma", "glchroma", "glrepeat", "gldirect", "gldirect_new", "glshared", "glstale", "glcamera"))
STORIES.extend(("flagstart", "flagdirect", "flagmap", "flagcamera", "flagcall"))
STORIES.extend(("partialstart", "partialdirect", "partialmap", "partialcamera", "visiblebytes"))
STORIES.extend(("pageok", "pagefault", "pagefault_new", "pagemissing"))
STORIES.extend(("timerfirst", "timerwatch", "timerlater", "logshort", "logfull", "logwrap", "lognext", "loghistory", "logbudget", "loglarge", "logorder"))
STORIES.extend(("cancelwait", "cancelbusy", "cancelsize", "cancelqueue", "cancelcable",
                "recoverbusy", "parkburst", "parkburst_new"))
STORIES.extend(("presslate", "presslate_new", "pressnear", "pressolder", "pressbefore",
                "presswrap", "pressreuse", "presshide", "pressrapid", "presslost", "presscamera"))
STORIES.extend(("touchslow", "touchhide", "touchmissing", "touchmissing_new", "touchdll", "touchobject", "touchcancel"))
STORIES.extend(("redraw", "redraw_new", "redrawcamera", "redrawdim", "redrawlate", "redrawhold",
                "redrawhide", "redrawcall", "redrawstill", "redrawreverse", "redrawchanging", "redrawsilent", "redrawdirect"))
STORIES.extend(("glunits", "glunits_new", "glunitsfail"))
STORIES.extend(("exitreplaced", "exitreplaced_new", "exitunknown", "exitunknown_new", "exitsettings", "exitsettings_new",
                "exitunreadable", "exitunreadable_new", "exitstock", "exitstock_new"))
STORIES.extend(("fullturn", "fullturn_new", "fulllate", "fullwatch"))
STORIES.extend(("mapretain", "mapretainfirst", "mapretainsecond", "mapretainboth", "mapretainfactory", "mapretainflags", "mapretainzero", "maprecoverzero"))
STORIES.append("mapalign")
STORIES.extend(('noivi', 'nowill', 'nodid', 'nocmd', 'nofull', 'noowner', 'noclear', 'slowcopy', 'slowack', 'slowackexit', 'noivi_new', 'nodid_new', 'noowner_new', 'slowack_new'))
STORIES.extend(("mapshort", "mapshort60", "mapbriefempty", "mapbriefpending"))
STORIES.extend(("popupreturn", "popupreturn_new", "popuphome", "popuplater", "popupcall",
                "popupcamera", "popupoff", "popupclosed", "popupunplug", "popuprestored",
                "popupaftercamera", "popupafterfull", "popupnoframe"))
STORIES.extend(("gone_new", "menubad", "menumissing", "menuevent",
                "plainexit", "plainblank", "plainfallback"))
STORIES.extend(("firsttap", "firsttap_new", "firstcamera", "firstcall"))
STORIES.extend(("idlework", "idlework_new", "briefreturn", "briefreturn_new"))
STORIES.extend(("idlebeat", "idlebeat_new", "beatdenied", "beatreturn", "beatcycle", "beatconnect"))
STORIES.extend(("usbdone", "usbdone_new", "usbremount", "usbglitch", "usbextra", "usbclose"))
if len(sys.argv) < 2 or sys.argv[1] not in STORIES + ["speed"]:              # speed: for test_speed.py
    with ThreadPoolExecutor(min(len(STORIES), os.cpu_count() or 1)) as pool:       # each story is a program of its own
        done = list(pool.map(lambda s: subprocess.run([sys.executable, __file__, s] + sys.argv[1:], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT), STORIES))
    print("".join(d.stdout for d in done), end="")
    sys.exit("FAILED" if any(d.returncode for d in done) else 0)

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MODE_THUMB  # noqa: E402
from unicorn.arm_const import *  # noqa: E402, F403

CASE, VERBOSE = sys.argv[1], "-v" in sys.argv
STORY, NEW = CASE.removesuffix("_new"), CASE.endswith("_new")               # _new: with the other DiPO.exe that is known, 0F5D5C05
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.abspath(os.environ.get("APP_PKG") or os.path.join(ROOT, "build", "pkg"))      # another app on this core: its build/pkg
UNIT = os.path.join(os.path.dirname(PKG), "test", CASE)
MANIFEST = open(os.path.join(PKG, "ManifestFile.ini"), "rb").read().decode("utf-16")
EXE, APP_ID = re.search(r'ViewProcessName\s*= "([^"]+)"', MANIFEST).group(1), re.search(r"PackageID\s*= (0x\w+)", MANIFEST).group(1)
HOME = "\\HDD3\\Qt\\%s\\" % APP_ID
STUBS, HEAP, HEAP_SIZE, STACKS, STACK, BACK, SHARED = 0x70000000, 0x20000000, 0x08000000, 0x60000000, 0x100000, 0x700FFF00, 0x58000000
R = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
NEVER = float("inf")


def real(path): return os.path.join(UNIT, *[p for p in path.split("\\") if p])


def put(path, data=b""):
    os.makedirs(os.path.dirname(real(path)), exist_ok=True)
    open(real(path), "wb").write(data)


shutil.rmtree(UNIT, ignore_errors=True)
shutil.copytree(PKG, real(HOME + "app"))

# ---- the processor and its memory ----
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15)
uc.reg_write(UC_ARM_REG_C1_C0_2, uc.reg_read(UC_ARM_REG_C1_C0_2) | (0xF << 20))
uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
u32 = lambda a: struct.unpack("<I", uc.mem_read(a, 4))[0]
i32 = lambda a: struct.unpack("<i", uc.mem_read(a, 4))[0]
s32 = lambda v: v - (1 << 32) if v >> 31 else v
w32 = lambda a, *v: uc.mem_write(a, struct.pack("<%dI" % len(v), *[x & 0xFFFFFFFF for x in v]))
wput = lambda a, t: uc.mem_write(a, t.encode("utf-16le") + b"\0\0")
for at, n in ((HEAP, HEAP_SIZE), (STUBS, 0x100000), (STACKS, 32 * STACK), (SHARED, 0x100000)): uc.mem_map(at, n)
heap_at, sizes, spare = HEAP, {}, {}


def cstr(a):
    b = b""
    while b"\0" not in b: b += bytes(uc.mem_read(a + len(b), 16))
    return b[:b.index(b"\0")].decode("latin-1")


def wstr(a, n=None):
    out = ""
    while n is None or len(out) < n:
        c = struct.unpack("<H", uc.mem_read(a + 2 * len(out), 2))[0]
        if n is None and not c: break
        out += chr(c)
    return out


def alloc(n):
    global heap_at
    n = max(16, (n + 15) & ~15)
    if spare.get(n): a = spare[n].pop(); uc.mem_write(a, b"\0" * n)
    else:
        a, heap_at = heap_at, heap_at + n + 16
        assert heap_at < HEAP + HEAP_SIZE, "out of memory"
        uc.mem_write(a + n, b"\xA5" * 16)                # a fence behind each block
    sizes[a] = n
    return a


# ---- the program ----
exe = open(os.path.join(PKG, EXE), "rb").read()
pe = struct.unpack_from("<I", exe, 0x3C)[0]
opt = pe + 24
entry, base = struct.unpack_from("<I", exe, opt + 16)[0], struct.unpack_from("<I", exe, opt + 28)[0]
uc.mem_map(base, (struct.unpack_from("<I", exe, opt + 56)[0] + 0xFFF) & ~0xFFF)
for i in range(struct.unpack_from("<H", exe, pe + 6)[0]):
    vs, va, rs, ro = struct.unpack_from("<4I", exe, opt + struct.unpack_from("<H", exe, pe + 20)[0] + 40 * i + 8)
    uc.mem_write(base + va, exe[ro:ro + min(rs, vs)])
names, by_name = [], {}


def stub(name):
    if name not in by_name:
        by_name[name] = STUBS + 4 * len(names)
        uc.mem_write(by_name[name], b"\x70\x47\x00\xbf")      # bx lr
        names.append(name)
    return by_name[name] | 1


o = base + struct.unpack_from("<I", exe, opt + 104)[0]
while u32(o + 12):
    ilt, iat, k = base + (u32(o) or u32(o + 16)), base + u32(o + 16), 0
    while u32(ilt + 4 * k):
        n = cstr(base + u32(ilt + 4 * k) + 2)
        w32(iat + 4 * k, alloc(32) if n.startswith("?staticMetaObject") else stub(n))
        k += 1
    o += 20

# ---- threads: one runs until it waits ----
now, stop, in_call, ended = 1000.0, None, 0, None
threads, current, stacks, born, pending = [], None, list(range(32)), [], []      # born: function, argument, handle


class Thread:
    def __init__(self, fn, args, name):
        self.name, self.wake, self.on, self.then, self.waits_for, self.handle = name, now, None, None, None, 0
        self.place = stacks.pop(0)
        for r in R: uc.reg_write(r, 0)
        for r, a in zip(R, args): uc.reg_write(r, a & 0xFFFFFFFF)
        sp = STACKS + STACK * (self.place + 1) - 64
        for i, a in enumerate(args[4:]): w32(sp + 4 * i, a)
        uc.reg_write(UC_ARM_REG_SP, sp)
        uc.reg_write(UC_ARM_REG_LR, BACK | 1)
        uc.reg_write(UC_ARM_REG_PC, fn)
        self.ctx, self.pc = uc.context_save(), fn


def run(t, result=None):
    global current, stop
    current, stop = t, None
    work["wakes"] += 1
    uc.context_restore(t.ctx)
    if result is not None: uc.reg_write(R[0], result & 0xFFFFFFFF)
    try: uc.emu_start(t.pc, BACK)
    except UcError as e:
        print("CRASH in", t.name, e, "pc %x lr %x sp %x" % tuple(uc.reg_read(r) for r in (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP)))
        raise
    if stop is None:
        t.wake = NEVER
        if t in threads: threads.remove(t)
        stacks.append(t.place); events[t.handle] = True
        return "ended"
    t.pc, t.ctx = uc.reg_read(UC_ARM_REG_LR), uc.context_save()
    if stop != "Wait": t.waits_for = None
    return stop


def pause(why, until_, on=None, then=None):
    global stop
    assert not in_call, "the first thread waits in " + why
    assert not held, "asleep with the unit's lock %s" % held
    stop = why
    current.wake, current.on, current.then = until_, on, then
    uc.emu_stop()


def call(fn, *args):
    """a function of the program on the first thread, which waits in exec()"""
    global in_call, current
    before, current = current, gui
    uc.context_restore(gui.ctx)
    for r, v in zip(R, args): uc.reg_write(r, v & 0xFFFFFFFF)
    uc.reg_write(UC_ARM_REG_LR, BACK | 1)
    in_call = 1
    uc.emu_start(fn, BACK)
    in_call = 0; current = before
    return uc.reg_read(R[0])


# ---- the stand-ins ----
work = dict.fromkeys(("wakes", "calls", "gl", "written", "uploaded", "looks", "log", "code", "redraws"), 0)      # what the program did, for speed()
files, events, next_handle, locks, last_error, held, soon_done = {}, {}, 100, {}, 0, [], []
attempts, log_io = [], {}
props, links, timers, drawn, updates, tiles = {}, {}, {}, {}, 0, []
notifications = {"drop": 0, "lost": 0}
came, out_at, late, rows = 0, None, [], []                                   # signals on their way to the window's thread; when a picture was decoded; how long each took to be drawn
layout_reads = []
layout = (0, 0, 0, 0, 0, 0, 0)
running, free_mb = ["nk.exe", "QtArbiter.exe", "DiPO.exe", EXE], 2000
owned = []                                                                   # names that other programs have
MAY_WRITE = re.compile(re.escape(HOME) + r"data|^\\UH\d+\\Northline-logs\\Run\d{3}(?:\\(?:view-\d+\.log|stats-\d+\.csv|brief-\d+\.txt))?$", re.I)


class GLError:
    # An unsuccessful allocation leaves that plane without usable storage.
    error = reject = failures = 0
    planes = set()
    bound = {}
    unit = 0x84C0
    selections = bindings = queries = 0
    draws_without_pair = 0
    alignment = 8
    changes = 0


class Share:
    """memory that the graphics read too, and what they make of it: each dot of a texture is four bytes of it"""
    AT, STEP, SIZE = 0x94000000, 0x200000, 0x800000
    high, uniform, two_bytes = {}, {}, False
    pieces, images, textures, order, frame, last, seen, rows, failed = {}, {}, {}, "", 0, 0, [], [], []

    def make():
        w, h, about = arg(0), arg(1), arg(2); assert (w, h) == (192, 1344), (w, h)
        i = next(i for i in range(4) if i not in Share.pieces); Share.pieces[i] = 1
        at = Share.AT + i * Share.STEP; w32(about, w, h, 0, at, at, 0x41BF7384); return 0x7B000010 + i
    def image():
        assert (arg(1), arg(2)) == (0, 0x30B0); w, h, kind, at = struct.unpack("<4I", uc.mem_read(arg(3), 16)); assert w == 192 and not at & 15; Share.high[at] = h; Share.two_bytes = kind != 2; Share.images[at + 1] = at; return at + 1
    def written(at):                                     # not one that is on the screen or was until just now
        if (at - Share.AT) % Share.STEP == 0 and at in Share.seen[-2:]: Share.failed.append(at)
    def read(w, h):
        """what the program for shared pictures makes of the texture, dot by dot"""
        a = Share.textures[Share.last]; all_ = bytes(uc.mem_read(a, 768 * Share.high[a])); top, end = Share.high[a] * 2 // 3, round(Share.uniform[2][1]); up = end - round(end * Share.uniform[1][1]); assert Share.uniform[3] == (top, Share.high[a]); m = lambda x, y: all_[y * 768 + x]
        swap = STORY == "shareknown"                     # these graphics have red and blue the other way round
        def byte(x, y): i = x & 3; i = i if (Share.order == "rgba") == swap else (2, 1, 0, 3)[i]; return m((x & ~3) + i, y) if STORY != "shareother" and not Share.two_bytes and not (STORY == "directother" and a < Share.AT) else 9
        limit, out = (lambda v: max(0, min(255, round(v)))), bytearray()
        Y = [[byte(x, up + y) for x in range(w)] for y in range(h)]; C = {y: [byte(x, top + y) for x in range(w)] for y in range(max(0, up // 2 - 1), end // 2)}
        def colour(x, y, k):
            px, py = x // 2, (up + y) // 2; qx, qy = max(0, min(w // 2 - 1, px + (1 if x & 1 else -1))), max(0, min(end // 2 - 1, py + (1 if y & 1 else -1)))
            return (9 * C[py][2 * px + k] + 3 * C[py][2 * qx + k] + 3 * C[qy][2 * px + k] + C[qy][2 * qx + k]) / 16 - 128
        for y in reversed(range(h)):
            for x in range(w):
                l, u, v = (Y[y][x] - 16) * 1.1644, colour(x, y, 0), colour(x, y, 1)
                out += bytes((limit(l + 1.596 * v), limit(l - .3918 * u - .813 * v), limit(l + 2.0172 * u), 255))
        return bytes(out)


uc.mem_map(Share.AT, Share.SIZE)


class Decoder:
    reject_until, rejected = 0, []
    luma_only = False
    damaged = False
    comp, cb, state, ports, buffers, inputs, free_out, given, made, freed, delay, deaf, ready = 0, 0, 1, {}, {0: [], 1: []}, [], [], [], 0, 0, 0, False, 0
    use, open_ = "", 0


class Copy:
    """of a picture out of the decoder's memory, row by row"""
    hold, rows, given_back, late = 0, 0, {}, 0
    def row(at):
        c = Copy; c.rows += 1; c.late += any(a <= at < a + n and a not in sizes for a, n in c.given_back.items())
        if c.hold and c.rows % 500 == 100: ms, c.hold = c.hold, 0; pause("Sleep", now + ms)      # as if a more urgent thread had come in between


def arg(i): return uc.reg_read(R[i]) if i < 4 else u32(uc.reg_read(UC_ARM_REG_SP) + 4 * (i - 4))


def handle(v):
    global next_handle
    next_handle += 4
    files[next_handle] = v
    return next_handle


def changes(path):
    if path.startswith("\\UH") and "after" in log_io:
        log_io["after"].append(path)
    assert MAY_WRITE.match(path), "it writes to " + path
    return real(path)


def find_data(a, d, name):
    p = os.path.join(d, name)
    uc.mem_write(a, b"\0" * 560)
    w32(a, 0x10 if os.path.isdir(p) else 0x80); w32(a + 28, 0, os.stat(p).st_size)
    wput(a + 40, name)


def omx_state(d, new): d.state = new; pending.append((u32(d.cb), (d.comp, 0, 0, 0, new, 0)))


def on_call(_uc, at, _size, _):
    global updates, last_error, came, out_at, now
    n = names[(at - STUBS) // 4]
    r = 0
    if n not in ("EnterCriticalSection", "LeaveCriticalSection"): work["calls"] += 1
    if n[:2] == "gl": work["gl"] += 1
    if n == "memcpy":
        work["written"] += arg(2)
        if Share.AT <= arg(0) < Share.AT + Share.SIZE: Share.written(arg(0))
    elif n == "glTexSubImage2D": work["uploaded"] += arg(4) * arg(5) * {0x1909: 1, 0x190A: 2}.get(arg(6), 4)
    elif n == "ReadProcessMemory": work["looks"] += 1
    elif n == "WriteFile": work["log"] += arg(2)
    if n.startswith("omx."): dec = Decoder; assert dec.use and dec.comp == arg(0)
    elif n == "OMX_Deinit": assert not Decoder.use
    if n == "EnterCriticalSection":
        o = locks.get(arg(0))
        assert o is None or o[0] is current, "%s waits for a lock that %s holds while it sleeps" % (current.name, o[0].name)
        locks[arg(0)] = (current, (o[1] if o else 0) + 1); return
    if n == "LeaveCriticalSection":
        o = locks[arg(0)]; assert o[0] is current
        locks[arg(0)] = (current, o[1] - 1) if o[1] > 1 else None; return
    if n == "GetTickCount": r = int(now)
    elif n == "LocalAlloc": r = alloc(arg(1))
    elif n == "LocalFree": spare.setdefault(sizes.pop(arg(0)), []).append(arg(0))
    elif n == "memcpy":
        uc.mem_write(arg(0), bytes(uc.mem_read(arg(1), arg(2))))
        return Copy.row(arg(1)) if STORY in ("copying", "copydirect", "slowcopy") and arg(2) == 748 and not in_call else None
    elif n == "Sleep": return pause("Sleep", now + max(1, arg(0)))
    elif n == "CreateEventW" and STORY == "menuevent" and not getattr(Car, "event_failed", False) and arg(3) and wstr(arg(3)) == "UI_FUNCDB_SERVER_FUNCWAIT_07":
        Car.event_failed = True
        r = 0
    elif n == "CreateEventW": r = handle("event " + (wstr(arg(3)) if arg(3) else "")); events[r] = bool(arg(2))
    elif n == "CreateMutexW" and STORY == "noowner" and arg(2) and wstr(arg(2)) == "CarPlayCoreOwner":
        r = 0; last_error = 8
    elif n == "CreateMutexW": r = handle("mutex " + (wstr(arg(2)) if arg(2) else "")); last_error = 183 if arg(2) and wstr(arg(2)) in owned else 0
    elif n == "ReleaseMutex": held.remove(files[arg(0)]); r = 1
    elif n == "EventModify":
        events[arg(0)] = arg(1) == 3; r = 1
        if files[arg(0)] == "event DIPOQUEUEEVENT": events[arg(0)] = False; Car.signal()
        if files[arg(0)] == "event UI_FUNCDB_SERVER_FUNCWAIT_07": Car.signalled = True
        if files[arg(0)] == "event EVHANDLER_EVNAME_7": Car.woken = True
    elif n == "WaitForSingleObject":
        e, ms = arg(0), arg(1)
        if files[e] == "mutex UI_FUNCDB_QUEUE_SYNC_FUNCTION_07" and Car.locked:
            def ours(): held.append(files[e]); return 0
            return pause("Wait", now + ms, lambda: not Car.locked, lambda: 258 if Car.locked else ours())
        if files[e][:5] == "mutex": held.append(files[e]); uc.reg_write(R[0], 0); return      # pause() sees to it that none is held in sleep

        def end():
            if events.get(e): events[e] = False; return 0
            return 258
        current.waits_for = files[e]
        return pause("Wait", NEVER if ms == 0xFFFFFFFF else now + ms, lambda: events.get(e), end)
    elif n in ("GetLocalTime", "GetSystemTime"): uc.mem_write(arg(0), struct.pack("<8H", 2026, 12, 6, 26, 12, 30, 15, 0))
    elif n == "GetLastError": r = last_error
    elif n == "SetLastError": last_error = arg(0)
    elif n == "GetDiskFreeSpaceExW": uc.mem_write(arg(1), struct.pack("<Q", free_mb << 20)); r = 1
    elif n == "GetModuleFileNameW": wput(arg(1), HOME + "app\\" + EXE); r = len(HOME) + 4 + len(EXE)
    elif n == "CreateFileMappingW": r = handle(wstr(arg(5))); last_error = 183 if files[r] in Car.shared else 0
    elif n == "MapViewOfFile":
        r = Car.shared[files[arg(0)]]
        if r == Car.QUEUE: Car.views += 1
    elif n == "UnmapViewOfFile":
        assert arg(0) in Car.shared.values()
        if arg(0) == Car.QUEUE:
            assert Car.views > 0
            Car.views -= 1
        r = 1
    # files
    elif n == "CreateFileW":
        name, w, how = wstr(arg(0)), arg(1) & 0x40000000, arg(4)
        p = changes(name) if w else real(name)
        try:
            r = handle(open(p, "rb" if not w else "r+b" if how == 3 or how == 4 and os.path.exists(p) else "w+b"))
        except OSError: r, last_error = 0xFFFFFFFF, 2
    elif n == "ReadFile": d = files[arg(0)].read(arg(2)); uc.mem_write(arg(1), d); w32(arg(3), len(d)); r = 1
    elif n == "WriteFile":
        f, data = files[arg(0)], bytes(uc.mem_read(arg(1), arg(2)))
        r = 1
        if STORY == "logorder" and "Run001" in f.name:
            basename = os.path.basename(f.name)
            log_io.setdefault("writes", []).append(basename)
            if basename == "view-0003.log" and now < 18000:
                data = data[:2]
        if STORY in ("logshort", "logfull") and os.path.basename(f.name) == "view-0001.log" and "Run" not in f.name:
            if STORY == "logfull" and now < 14000:
                data, r = b"", 0
            elif STORY == "logshort" and not log_io:
                log_io["first"] = data
                data = data[:13]
            elif STORY == "logshort" and "stalled" not in log_io:
                log_io["stalled"] = True
                data = b""
        f.write(data); w32(arg(3), len(data))
        if STORY == "usbinterrupt" and f.name.endswith("Run001/view-0001.log") and not log_io:
            log_io["first"] = len(data)
            Car.connect()
            return pause("busy USB write", now + 800, then=lambda: 1)
    elif n == "SetFilePointer": files[arg(0)].seek(s32(arg(1)), arg(3)); r = files[arg(0)].tell()
    elif n == "GetFileSize":
        f = files[arg(0)]
        if f.writable(): f.flush()
        r = os.fstat(f.fileno()).st_size
    elif n == "FlushFileBuffers":
        f = files[arg(0)]; f.flush()
        r = int(not (STORY == "usbretry" and "Run001" in f.name and now < 18000))
        if STORY == "logshort" and os.path.basename(f.name) == "view-0001.log":
            if "at" not in log_io:
                log_io["at"] = f.tell()
                r = 0
            elif "retry" not in log_io:
                log_io["retry"] = f.tell()
    elif n in ("CloseHandle", "CloseToolhelp32Snapshot", "FindClose"):
        f = files.pop(arg(0), None); r = 1
        if hasattr(f, "close"):
            f.close()
            if STORY == "usbclose" and "Run001" in f.name and now < 18000:
                r = 0
    elif n in ("DeleteFileW", "MoveFileW", "CreateDirectoryW"):
        p = changes(wstr(arg(0)))
        try: os.remove(p) if n[0] == "D" else os.mkdir(p) if n[0] == "C" else os.rename(p, changes(wstr(arg(1)))); r = 1
        except OSError: pass
    elif n == "GetFileAttributesW":
        p = real(wstr(arg(0)))
        r = 0xFFFFFFFF if not os.path.exists(p) else 0x10 if os.path.isdir(p) else 0x80
        if r == 0xFFFFFFFF: last_error = 2
        if STORY == "usbglitch" and p == real("\\UH10") and log_io.get("errors"):
            last_error, r = log_io["errors"].pop(0), 0xFFFFFFFF
    elif n == "FindFirstFileW":
        d, _, pat = wstr(arg(0)).rpartition("\\")
        d = real(d); pat = pat.rstrip("*").lower()
        got = sorted(f for f in os.listdir(d) if f.lower().startswith(pat)) if os.path.isdir(d) else []
        if got: find_data(arg(1), d, got[0]); r = handle([d, got[1:]])
        else: r = 0xFFFFFFFF
    elif n == "FindNextFileW":
        d, rest = files[arg(0)]
        if rest: find_data(arg(1), d, rest.pop(0)); r = 1
    elif n == "wsprintfW":
        f, k, out, i = wstr(arg(1)), 2, "", 0
        while i < len(f):
            if f[i] != "%": out += f[i]; i += 1; continue
            j = i + 1
            while f[j] in "0123456789": j += 1
            out += wstr(arg(k)) if f[j] == "s" else ("%" + f[i + 1:j + 1]) % arg(k); k += 1; i = j + 1
        wput(arg(0), out); r = len(out)
    # programs and libraries
    elif n == "CreateThread": r = handle("thread"); events[r] = False; born.append((arg(2), arg(3), r)); arg(5) and w32(arg(5), 0x500)
    elif n in ("CeSetThreadPriority", "AddVectoredExceptionHandler"): r = 1
    elif n == "LoadLibraryW" and wstr(arg(0)) == "IPILib.dll" and TouchFault.kind == "slow":
        TouchFault.attempts += 1
        return pause("touch loader", now + 3200, then=lambda: handle("IPILib.dll"))
    elif n == "LoadLibraryW" and wstr(arg(0)) == "IPILib.dll" and TouchFault.kind == "dll":
        TouchFault.attempts += 1
        r = 0
    elif n == "LoadLibraryW" and STORY == "noivi" and wstr(arg(0)) == "IVIExtension.dll":
        r = 0; last_error = 126
    elif n == "GetProcAddressW" and STORY == "noclear" and wstr(arg(1)) == "SetLastError": r = 0
    elif n == "LoadLibraryW": r = handle(wstr(arg(0)))
    elif n == "GetProcAddressW" and TouchFault.kind == "missing" and wstr(arg(1)).startswith("?NotifyTouchEvent@"):
        TouchFault.attempts += 1
        r = 0
    elif n == "??_FIPI_ExternalInterface@@QAAXXZ" and TouchFault.kind == "object":
        TouchFault.attempts += 1
    elif n == "GetProcAddressW": r = stub(wstr(arg(1)))
    elif n == "??_FIPI_ExternalInterface@@QAAXXZ": uc.mem_write(arg(0), b"\1" * 0x600); Car.interface = arg(0)
    elif n == "?GetInstance@IPI_ExternalInterface@@KAPAV1@XZ": r = Car.interface
    elif n == "CreateToolhelp32Snapshot": r = handle([list(enumerate(running)), 0])
    elif n in ("Process32First", "Process32Next"):
        have, i = s = files[arg(0)]
        s[1] += 1
        if i < len(have): a = arg(1); assert u32(a) == 564, u32(a); r = 1; w32(a + 8, 0x100 + have[i][0]); wput(a + 36, have[i][1])
    # the unit's CarPlay program
    elif n == "OpenProcess": assert arg(2) == Car.ID; r = 0 if STORY == "closed" else handle("DiPO.exe"); last_error = 5
    elif n == "ReadProcessMemory":
        a, size = arg(1), arg(3)
        assert files[arg(0)] == "DiPO.exe"
        if STORY in ("idlelist", "idlechange") and Car.LIST <= a < Car.LIST + 2000:
            Car.reads.append(size)
        if a == Car.TOLD + 0x18 and getattr(Car, "size_unavailable", False):
            Car.failed_reads += 1
            w32(arg(4), 0)
        elif Car.status_unavailable and a == Car.STATUS:
            Car.status_failures += 1
            w32(arg(4), 0)
        elif Car.lives and Dim.LIB <= a and a + size <= Dim.END: uc.mem_write(arg(2), bytes(uc.mem_read(a, size))); w32(arg(4), size); r = 1
        elif Car.lives and Car.LOW <= a and a + size <= Car.HIGH: uc.mem_write(arg(2), bytes(Car.mem[a:a + size])); w32(arg(4), size); r = 1
        if STORY == "usbstale" and a == Car.SESSION and now >= 7000 and not log_io:
            log_io["paused"] = True
            return pause("session observer", now + 6000, then=lambda: 1)
    elif n == "WriteProcessMemory":
        a, size = arg(1), arg(3); assert files[arg(0)] == "DiPO.exe"
        if a >= Dim.LIB:
            assert Dim.may_write(a, size), "it writes to %x, %d bytes" % (a, size)
            uc.mem_write(a, bytes(uc.mem_read(arg(2), size))); w32(arg(4), size); uc.reg_write(R[0], 1); return
        assert a >= Car.CLIENT or (a, size) in ((Car.STATUS, 4), (Car.ASK_KIND, 4), (Car.ASK, 1), (Car.ASK_NOT, 1)), "it writes to %x, %d bytes" % (a, size)
        if a == Car.STATUS and Car.between and u32(arg(2)) != 3: Car.between.pop()()
        if Car.lives and STORY != "refused": Car.mem[a:a + size] = uc.mem_read(arg(2), size); Car.written.append((a, size)); w32(arg(4), size); r = 1
    elif n == "?NotifyTouchEvent@IPI_DiPO@@SA?AW4IPI_RESULT@@EPAKK@Z":
        assert Car.interface, "IPILib without its object: the program would end here"
        Car.name_finger(arg(0), u32(arg(1)), arg(2))
    # the driver display and what the map needs
    elif n in Dim.CALLS:
        r = Dim.CALLS[n]()
        if r is None: return
    # the decoder
    elif n == "OMX_FreeHandle": dec = Decoder; assert dec.comp == arg(0); assert not any(dec.buffers.values()); dec.freed += 1; dec.use = ""
    elif n == "OMX_GetHandle":
        assert cstr(arg(1)) == "OMX.RENESAS.VIDEO.DECODER.H264"
        dec = Decoder; assert not dec.use; dec.use = "used"
        c = dec.comp = alloc(0x80); dec.cb = arg(3); dec.state = 1; dec.sorts = 1; dec.kept = None; dec.inputs = []; dec.free_out = []; dec.buffers = {0: [], 1: []}
        dec.ports = {0: [0x60, 0, 0, 0, 4, 2, 0x80000] + [0] * 17, 1: [0x60, 0, 1, 1, 6, 4, 1 << 20] + [0] * 17}
        for off, f in ((0x14, "omx.command"), (0x18, "omx.get"), (0x1C, "omx.set"), (0x38, "omx.allocate"), (0x3C, "omx.free"), (0x40, "omx.empty"), (0x44, "omx.fill")): w32(c + off, stub(f))
        w32(arg(0), c)
    elif n == "omx.command": omx_state(dec, arg(2)) if arg(2) != 2 or dec.state == 3 else setattr(dec, "want_idle", True)
    elif n in ("omx.get", "omx.set"):
        what, a = arg(1), arg(2)
        if what == 0x01000004: w32(a + 8, 2, 0)
        elif what == 0x02000001:
            p = dec.ports[u32(a + 8)]
            if n == "omx.get": w32(a, *p)
            else:
                if u32(a + 8) == 1 and u32(a + 16) > 6 and STORY in ("share", "shareknown", "directfew"): r = 0x80001005
                else: p[:] = struct.unpack("<24I", uc.mem_read(a, 96))
                if p[2]: p[6] = p[14] * p[15] * 3 // 2
        elif what == 0x7F004000:
            assert u32(a) == 0x10 and u32(a + 8) == 1 and dec.state == 1
            if STORY == "sorting": r = 0x80001019
            elif n == "omx.get": w32(a + 12, 1)
            else: dec.sorts = u32(a + 12)
    elif n == "omx.allocate":
        b = alloc(0x4C); w32(b, 0x4C, 0, alloc(arg(4)), arg(4)); w32(arg(1), b); dec.buffers[arg(2)].append(b)
        if sum(len(x) for x in dec.buffers.values()) == dec.ports[0][4] + dec.ports[1][4]: omx_state(dec, 2)
    elif n == "omx.free": assert dec.state == 1; b = arg(2); assert u32(b + 8) not in Share.images.values(), "a buffer goes while the graphics have it"; dec.buffers[arg(1)].remove(b); Copy.given_back[u32(b + 8)] = sizes[u32(b + 8)]; [spare.setdefault(sizes.pop(x), []).append(x) for x in (u32(b + 8), b)]
    elif n == "omx.fill":
        assert arg(1) not in dec.free_out; dec.free_out.append(arg(1))
        if u32(arg(1) + 8) in Share.seen[-2:]: Share.failed.append(u32(arg(1) + 8))
    elif n == "omx.empty" and now < dec.reject_until:
        assert dec.state == 3 and arg(1) in dec.buffers[0]
        dec.rejected.append((now, dec.comp))
        r = 0x80001011
    elif n == "omx.empty": b = arg(1); assert dec.state == 3; dec.inputs.append((bytes(uc.mem_read(u32(b + 8), u32(b + 0x10))), b)); assert u32(b + 0x40) == 0x10
    # Qt
    elif n == "?fromWCharArray@QString@@SA?AV1@PBGH@Z": t = wstr(arg(1), arg(2)); a = alloc(2 * len(t) + 2); wput(a, t); w32(arg(0), a); r = arg(0)
    elif n.startswith("?utf16@"): r = u32(arg(0))
    elif n.startswith("?fromLocalFile"): w32(arg(0), u32(arg(1))); r = arg(0)
    elif n.startswith("?setSource"):
        props["source"] = wstr(u32(arg(1)))
        props.setdefault("loads", []).append(props["source"].split("\\")[-1])
    elif n == "??0QVariant@@QAA@H@Z": w32(arg(0), arg(1)); r = arg(0)
    elif n == "??0QVariant@@QAA@ABVQString@@@Z": w32(arg(0), u32(arg(1))); r = arg(0)
    # the unit's network framework
    elif n.startswith("?GetInstance@QVICIF"): r = 0x7000F100
    elif n.startswith("?setProperty"): props[cstr(arg(1))] = i32(arg(2)); r = 1
    elif n.startswith("?rootObject"):
        reject = STORY == "pagemissing" or (STORY == "pagefault" and props.get("loads") != ["main.qml", "Recovery.qml"])
        r = 0 if reject else 0x7000F000
    elif n.startswith("?connect@"):
        name = cstr(arg(2))[1:]
        reject = {"nowill": "notifyWillSetWidgetState()", "nodid": "notifyDidSetWidgetState()",
                  "nocmd": "command(int,int)", "nofull": "fullScreenAsked()"}.get(STORY) == name
        if not reject: links[name] = (arg(3), cstr(arg(4))[1:], arg(5))
        w32(arg(0), int(not reject)); r = arg(0)
    elif n.startswith("?startTimer"):
        interval = arg(1)
        attempts.append(interval)
        reject = ((STORY == "timerfirst" and interval == 10 and attempts.count(10) == 1)
                  or (STORY == "beatdenied" and interval == 200)
                  or (STORY == "beatreturn" and interval == 10 and log_io.pop("deny", False))
                  or (STORY == "timerwatch" and interval < 250)
                  or (STORY == "timerlater" and not log_io.get("allow")))
        r = 0
        if not reject:
            r = len(timers) + 1
            timers[r] = [interval, now + interval, arg(0)]
    elif n.startswith("?killTimer"): timers[arg(1)][1] = NEVER
    elif n.startswith("?timerId"): r = u32(arg(0))
    elif n.startswith("?update@"): updates += 1; work["redraws"] += 1
    elif n.startswith("?activate@"): assert links["came()"][2] == 2, "not queued: it would run on the decoder's thread"; came += 1
    elif n.startswith("?exec@"): return pause("exec", NEVER)
    elif n == "?getWidgetAttribute@QIVIBuiltInSystemUI@@QBA?AUSystemUI_LayoutInfo@@XZ":
        layout_reads.append(now)
        w32(arg(1), *layout); r = arg(1)
    elif n == "?requestFullScreenView@QIVIBuiltInSystemUI@@QBAXXZ":
        assert current is gui, "SysUI must be called on the GUI thread"
        full_requests.append(dict(time=now, status=Car.get(Car.STATUS), layout=layout[-1],
                                  phone=Car.phone(), stream=Car.stream, decoded=Decoder.made))
    elif n.startswith("?requestGetStartUp"): w32(arg(1), 0, 0, 0, 0); r = arg(1)
    elif n.startswith("?registerApp"): tiles.append(wstr(u32(arg(1))))
    elif n.startswith("??0"): r = arg(0)
    # OpenGL ES, and memory shared with it
    elif n == "eglCreateImageKHR": r = Share.image()
    elif n == "eglDestroyImageKHR": gone = Share.images.pop(arg(1)); r = 1; Share.seen[-2:] = [0 if x == gone and gone < Share.AT else x for x in Share.seen[-2:]]      # let go: another decoder may have that memory next
    elif n == "glEGLImageTargetTexture2DOES": Share.textures[drawn["bound"]] = Share.images[arg(1)]
    elif n == "glShaderSource": t = cstr(u32(arg(2))); Share.order = t[14:18] if t.startswith("#define BYTES ") else Share.order
    elif n == "glGetUniformLocation": r = {"part": 1, "size": 2, "rows": 3, "hole": 4, "y": 5, "c": 6}[cstr(arg(1))]
    elif n == "glGenFramebuffers": w32(arg(1), 9)
    elif n == "glBindFramebuffer": Share.frame = arg(1) if arg(1) == 9 else 0
    elif n == "glCheckFramebufferStatus": r = 0x8CD5
    elif n == "glReadPixels": assert Share.frame; uc.mem_write(u32(uc.reg_read(UC_ARM_REG_SP) + 8), Share.read(arg(2), arg(3)))
    elif n in ("glGetShaderiv", "glGetProgramiv"): w32(arg(2), 1)
    elif n == "glPixelStorei" and arg(0) == 0x0CF5 and STORY.startswith("gl"):
        GLError.alignment = arg(1)
        GLError.changes += 1
    elif n == "glGetIntegerv" and arg(0) == 0x0CF5 and STORY.startswith("gl"):
        w32(arg(1), GLError.alignment)
    elif n == "glGetIntegerv" and arg(0) == 0x84E0: w32(arg(1), GLError.unit)
    elif n == "glGetIntegerv" and arg(0) == 0x8069:
        GLError.queries += 1
        w32(arg(1), GLError.bound.get(GLError.unit, 0))
    elif n == "glGetIntegerv": w32(arg(1), *((0, 0, 768, 1024) if arg(0) == 0x0BA2 else (4,) if arg(0) == 0x0CF5 else (7,)))
    elif n in ("glGetString", "eglQueryString"):       # a long list, as real ones are
        t = b" ".join(b"GL_TEST_extension_%d" % i for i in range(60)) + (b" GL_OES_EGL_image" if STORY in ("eglfirst", "benchmark") else b"") + b"\0"; r = alloc(len(t)); uc.mem_write(r, t)
    elif n == "eglGetCurrentDisplay": r = 1
    elif n == "eglGetProcAddress": r = stub(cstr(arg(0))) if "Image" in cstr(arg(0)) else 0
    elif n == "glGetVertexAttribiv": w32(arg(2), 0)
    elif n in ("glCreateShader", "glCreateProgram"): r = 5
    elif n == "glGenTextures": drawn["textures"] = drawn.get("textures", 10) + 1; assert arg(0) == 1; w32(arg(1), drawn["textures"])
    elif n == "glActiveTexture":
        GLError.unit = arg(0)
        GLError.selections += 1
    elif n == "glBindTexture":
        GLError.bindings += 1
        drawn["bound"] = GLError.bound[GLError.unit] = arg(1)
    elif n == "glFinish": drawn["finished"] = drawn.get("finished", 0) + 1
    elif n == "glGetError":
        r, GLError.error = GLError.error, 0
    elif n == "glTexImage2D" and arg(6) in (0x1909, 0x190A) and STORY.startswith("gl"):
        assert GLError.alignment == 4, "wrong NV12 row alignment"
        GLError.planes.discard(drawn["bound"])
        if GLError.reject == arg(6):
            GLError.error = 0x502
            GLError.failures += 1
            if STORY != "glrepeat": GLError.reject = 0
        else:
            GLError.planes.add(drawn["bound"])
    elif n == "glTexImage2D": drawn[arg(6)] = (arg(3), arg(4), bytes(uc.mem_read(arg(8), 8)) if arg(8) else b"")
    elif n == "glTexSubImage2D":
        if STORY == "share": now += 4                    # as it is in a car
        drawn.setdefault("into", []).append(drawn["bound"]); arg(6) != 0x1908 and rows.append(bytes(uc.mem_read(arg(8) + 748 * 3, 748)))
    elif n.startswith("?setSamples@"): props["samples"] = arg(1)
    elif n == "glUniform3fv": drawn["hole"] = struct.unpack("<3f", uc.mem_read(arg(2), 12))
    elif n == "glUniform2fv":
        Share.uniform[arg(0)] = struct.unpack("<2f", uc.mem_read(arg(2), 8))
        if arg(0) == 1 and not Share.frame: drawn["part"] = Share.uniform[1]
    elif n == "glViewport": drawn["last"] = tuple(arg(i) for i in range(4))
    elif n == "glDrawArrays" and Share.frame: Share.last = drawn["bound"]
    elif n == "glDrawArrays":
        a = Share.textures.get(drawn["bound"])
        if STORY in ("glluma", "glchroma", "glrepeat") and any(GLError.bound.get(unit) not in GLError.planes for unit in (0x84C0, 0x84C1)):
            GLError.draws_without_pair += 1
        if a and GLError.reject == -1:
            GLError.error, GLError.reject = 0x502, 0
            GLError.failures += 1
        if a:
            if a not in Share.seen[-1:]: Share.seen.append(a); rows.append(bytes(uc.mem_read(a + 768 * 3, 748)))
        drawn["shared"] = bool(a); drawn["at"] = drawn["last"]; drawn["n"] = drawn.get("n", 0) + 1; drawn["when"] = now; out_at is not None and late.append(now - out_at); out_at = None
    uc.reg_write(R[0], int(r) & 0xFFFFFFFF)


# ---- the unit's CarPlay program DiPO.exe, the menu, the player, and an iPhone ----
def bits(*parts): return "".join(format(v, "0%db" % n) for v, n in parts)
def ue(v): return "0" * (len(bin(v + 1)) - 3) + bin(v + 1)[2:]


def settings(w, h):
    """H.264's settings (SPS, PPS) for this size, as an iPhone made them"""
    mw, mh = (w + 15) // 16, (h + 15) // 16
    b = bits((100, 8), (0, 8), (31, 8)) + ue(0) + ue(1) + ue(0) + ue(0) + "00" + ue(0) + ue(2) + ue(4) + "0" + ue(mw - 1) + ue(mh - 1) + "11" + "1" + ue(0) + ue((mw * 16 - w) // 2) + ue(0) + ue((mh * 16 - h) // 2) + "0" + "1"
    b += "0" * (-len(b) % 8)
    raw = bytes(int(b[i:i + 8], 2) for i in range(0, len(b), 8))
    return [b"\x27" + re.sub(b"\0\0(?=[\0-\3])", b"\0\0\3", raw), b"\x28\xee\x3c\x80"]


full_requests = []
class Car:
    OTHER = 6
    paused = False
    status_unavailable, status_failures = False, 0
    SUM, PLACES = (0x0F5D5C05, [0xC2ACC, 0xD037C, 0xD0380, 0xD0388, 0xD0398, 0xD039C, 0xD03A9, 0xD03AC, 0xD03DD]) if NEW else (0x4971FD1F, [0xC2ADC, 0xD038C, 0xD0390, 0xD0398, 0xD03A8, 0xD03AC, 0xD03B9, 0xD03BC, 0xD03ED])
    STATUS, AT_CLIENT, SESSION, ASK_KIND, AT_SCREEN, AT_INPUT, ASK, ASK_NOT, STREAM = PLACES
    LOW, HIGH, ID, RING = 0x10000, 0x300000, 0x102, 0x70800
    CLIENT, SCREEN, INPUT, THREAD, LIST, TOLD = 0x200000, 0x201000, 0x202000, 0x203000, 0x204000, 0x205000
    UNIT, OURS = (748, 480, 134, 86, 8, 60), (748, 856, 134, 153, 8, 60)
    mem, lives, written, says, asked_menu, asked_phone, fingers, sent, lost = bytearray(HIGH), True, [], [], [], [], [], [], 0
    whole = False                                                            # a whole picture is sent next
    signalled, woken, locked, waits, todo, busy, slow = False, False, False, False, [], 0, 0
    answers, plays, phone_sends, stream, size, touches = True, True, True, False, None, []
    interface, event_set, player, played = 0, False, "none", 0      # player: "waits" for the ring's event, "reads", "failed", "none"
    views = 0
    shared = {"UI_FUNCDB_SHAREDINFO_MEMORY": SHARED, "UI_FUNCDB_QUEUE_FUNCTION_07": SHARED + 0x8000, "DIPOQUEUEMEM": SHARED + 0x20000}
    LISTED, QUEUE, DATA = SHARED + 4, SHARED + 0x8000, SHARED + 0x20000

    def get(a): return struct.unpack_from("<I", Car.mem, a)[0]
    def put(a, *v): struct.pack_into("<%dI" % len(v), Car.mem, a, *v)

    def begin():
        c, total = Car, 0x811C9DC5
        c.put(0x1E100, *c.PLACES[:-1], 0 if STORY == "wrongplaces" else c.PLACES[-1])                 # its code is zeros here, the places that it uses, and a last word that makes the sum right
        for i in range(0x1A000 // 4 - 1): total = (total ^ c.get(0x1E000 + 4 * i)) * 0x01000193 & 0xFFFFFFFF
        c.put(0x38000 - 4, total ^ (c.SUM * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF) if STORY != "other" else 1)
        c.put(Car.STATUS, 6); c.put(Car.AT_CLIENT, c.CLIENT); c.put(Car.SESSION, 1); c.put(Car.AT_SCREEN, c.SCREEN, c.INPUT); c.mem[Car.ASK_NOT] = 1
        c.put(c.CLIENT + 0x2C, 0); c.put(c.CLIENT + 0x3C, c.CLIENT + 0x100); c.put(c.CLIENT + 0x160, *c.UNIT); c.put(c.INPUT + 0xC, 10, 424, 748, 480)
        c.locked, c.waits, c.todo = False, False, []; c.hum()
        w32(c.LISTED + 0x80, 9)
        for i in range(9): wput(c.LISTED + 0x88 + 128 * i, "DIPO" if i == 7 else "PROGRAM%d" % i); wput(c.LISTED + 0x1488 + 128 * i, "EVHANDLER_EVNAME_%d" % i); w32(c.LISTED + 0x2888 + 4 * i, c.ID if i == 7 else 0x200 + i)
        w32(c.QUEUE, 0x10410, 0x10400, 12, 12, 0)                   # as the last call left it
        w32(c.DATA, 0x11435612, 0x70700, 0x70700, 0, 2)             # so that the first pictures go over its end

    # alew3 #19. In this scenario the client keeps the latest record and
    # the phone reads the first one. Other scenarios exercise the fallback.
    def tell():
        c = Car
        library, records = 0x220000, 0x206000
        c.put(0xBF124, library + 0x730E8)
        n = c.get(records + 0x1C)
        to = c.TOLD + 0x100 * n
        w, h, wm, hm, _, rate = struct.unpack_from("<6I", c.mem, c.CLIENT + 0x160)
        c.put(to + 0xC, 8, rate, 0, w, h, wm, hm)
        c.put(c.CLIENT + 0x2C, to)
        c.put(library + 0xA24FC, records)
        c.put(records, 0x156)
        c.put(records + 0x1C, n + 1, records + 0x100)
        c.put(records + 0x100 + 4 * n, to)

    def connect():
        """the first iPhone is told what the settings say; that is noted down (_SetupAirPlay), and all that follow are told what is noted"""
        c = Car
        if STORY == "nextphone": c.tell()
        elif not c.get(c.CLIENT + 0x2C): w, h, wm, hm, _, rate = struct.unpack_from("<6I", c.mem, c.CLIENT + 0x160); c.put(c.TOLD + 0xC, 8, rate, 0, w, h, wm, hm); c.put(c.CLIENT + 0x2C, c.TOLD)
        c.size = struct.unpack_from("<2I", c.mem, c.TOLD + 0x18); c.put(Car.SESSION, 2)
        soon_done.append((now + 300, lambda: c.put(Car.SESSION, 4))); soon_done.append((now + 300 + c.word_after, c.first_word))
    word_after = 60

    def first_word():
        """notifyModesChanged: the iPhone tells who has the screen, the car. What is noted otherwise is taken back"""
        c = Car
        if not c.phone(): return
        c.put(c.INPUT + 0x40, 1)
        if c.get(c.SCREEN + 0x1C) in (3, 4): c.put(c.SCREEN + 0x1C, 0)
    def unplug(): Car.put(Car.SESSION, 1); Car.put(Car.SCREEN + 0x1C, 0); Car.stop()
    def phone(): return Car.get(Car.SESSION) in (3, 4)

    def round():
        """DiPO.exe's one thread for calls and events (UI_FunctionDBServer::DoAction, NEventHandler::EventWaitLoop). After a call it waits for the
        caller's second signal, without a limit, and does nothing else"""
        c, q = Car, Car.QUEUE
        if now < c.busy or c.locked or not c.answers: return
        if c.waits:
            if not c.signalled: return
            c.signalled = c.waits = False; c.woken = True
        if not c.woken: return
        if u32(q + 16):
            assert u32(q + 16) == 1 and (u32(q + 8), u32(q + 12), u32(q + 20)) == (8, 0, 0), "another function: %s" % [u32(q + 4 * i) for i in range(7)]
            v = u32(q + 24); c.says.append(v); slow, c.slow = c.slow, 0
            c.todo += [lambda: setattr(c, "busy", now + slow), lambda: c.said(v)]; w32(q + 8, 0, 0); w32(q + 16, 4)
            c.locked = True; soon_done.append((now + getattr(Car, "answer_delay", 2), c.answered)); return
        c.woken = False
        while c.todo and now >= c.busy: c.todo.pop(0)()
        c.woken = bool(c.todo)

    def hum(): Car.woken = True; soon_done.append((now + 700, Car.hum))      # there is always something else for it
    def answered(): Car.signalled = Car.locked = False; Car.waits = True
    def event(what): Car.todo.append(what); Car.woken = True
    def menu(v): Car.waits = False; w32(Car.QUEUE + 20, 0, v); Car.event(lambda: Car.said(v))      # the menu's own call, with both signals

    def said(v):
        """notifyApplicationScreenStatus"""
        c, before = Car, Car.get(Car.STATUS)
        if v != before:
            owner, popup = c.get(c.SCREEN + 0x1C), c.get(c.SCREEN + 0x58) == 3 and v == 5
            if popup: pass
            elif v in (2, 6): c.car_takes(0)
            elif v in (4, 5): c.car_takes(1)
            elif v in (0, 1): c.car_takes(2)
            elif v == 3 and owner in (1, 2): c.put(c.SCREEN + 0x1C, 0); c.phone_takes()      # lent before: given back. The phone answers at once here, so that nobody can be quicker
            elif v == 3 and owner != 3: c.mem[Car.ASK] = 1
            if not popup: c.put(c.SCREEN + 0x58, v)
            c.put(Car.STATUS, v)
        if not c.phone(): return
        c.put(c.INPUT + 0x38, int(v == 3))
        if v == 3 and not c.get(c.INPUT + 8): c.put(c.INPUT + 8, c.THREAD); c.mem[c.THREAD + 0xF0:c.THREAD + 0x100] = c.mem[c.INPUT + 0xC:c.INPUT + 0x1C]; c.put(c.THREAD + 0x108, c.LIST, c.LIST, c.LIST + 2000)
        if c.mem[Car.ASK]:
            c.mem[Car.ASK] = 0
            if not c.mem[Car.ASK_NOT] and c.get(Car.ASK_KIND) == 0: c.asked_phone.append(now); taken = c.taken; soon_done.append((now + 300, lambda: taken == c.taken and c.event(c.phone_takes)))      # unless the car has taken the screen since
        if v != 3 or not c.mem[Car.STREAM]: c.mem[Car.ASK_NOT] = 0

    taken, between = 0, []                                                    # between: what the car does just before the app writes its word back
    def car_takes(owner): Car.taken += 1; Car.put(Car.SCREEN + 0x1C, owner); Car.stop()

    def phone_takes():
        """notifyModesChanged: the phone has the screen"""
        c = Car
        if not c.phone(): return
        if c.get(c.SCREEN + 0x1C) in (0, 1): c.asked_menu.append(True); c.put(c.SCREEN + 0x1C, 3)      # the menu would switch to the unit's own CarPlay view
        if not c.phone_sends or c.stream: return
        c.stream, c.mem[Car.STREAM], c.player = True, 1, "waits"
        assert not u32(c.DATA + 20), "the player would end at once: the last one's stop is still set"
        sent = [0]

        def picture():
            if not c.stream: return
            if c.paused: soon_done.append((now + 20, picture)); return
            n = sent[0]; sent[0] += 1
            whole = not n or c.whole; c.whole = False
            units = (settings(*c.size) if whole else []) + [(b"\x25" if whole else b"\x21") + bytes([1 + (len(c.sent) * 7 + i) % 255 for i in range(200)]) * (n % 7 * 9 + 1 if n else 150) + b"\7" * (n % 4)]
            wait = c.write(struct.pack("<Q", 0), b"".join(struct.pack(">I", len(u)) + u for u in units))      # each with its length in front
            if not wait: c.sent.append(b"".join(b"\0\0\0\1" + u for u in units))
            soon_done.append((now + (wait or 1000 / (c.get(c.TOLD + 0x10) or 60)), picture))
        soon_done.append((now + 200, picture))

    def stop():
        c = Car
        if c.stream and c.player == "waits": w32(c.DATA + 20, 1); c.signal(); soon_done.append((now + 40, c.stopped))
        c.stream = False; c.mem[Car.STREAM] = 0
    def stopped(): assert Car.player == "none" and not u32(Car.DATA + 20), "the player waits for its end for ever"

    def signal():
        """the ring's event: one of those who wait is woken, the most urgent one, and that is not the player"""
        mine = [t for t in threads if t.waits_for == "event DIPOQUEUEEVENT" and t.on]
        if mine: next(events.__setitem__(e, True) for e, f in files.items() if f == "event DIPOQUEUEEVENT")
        elif Car.player == "waits": Car.player = "reads"; soon_done.append((now + 1, Car.play))
        else: Car.event_set = True

    def play():
        """as DipoSourceFilter.dll reads the ring, and the unit's decoder what it gets"""
        c, h = Car, Car.DATA
        assert not [x for x in held if "DIPOQUEUE" in x]
        if not u32(h + 12):
            if u32(h + 20): w32(h + 20, 0); c.player = "none"; return
            c.player = "waits"
            if c.event_set: c.event_set = False; c.signal()
            return
        if not c.plays: return
        got, two = u32(h + 8), []
        for _ in range(2):
            got %= c.RING; n = u32(h + 24 + got); got += 4
            two.append(bytes(uc.mem_read(h + 24 + (got + i) % c.RING, 1)[0] for i in range(min(n, 40)))); got += n + 3 & ~3
            if got > c.RING: got -= c.RING
            w32(h + 12, u32(h + 12) - 4 - (n + 3 & ~3))
        assert len(two[0]) == 8 and len(two[1]) > 8, "half a pair for the player: %s" % two
        w32(h + 8, got); c.played += 1
        if two[1][4] == 0x27 and two[1][4:4 + len(settings(748, 480)[0])] != settings(748, 480)[0]: c.player = "failed"; return
        c.play()

    def write(*records):
        """as DipoClient.dll writes the ring"""
        c, h = Car, Car.DATA
        need = sum(4 + (len(r) + 3 & ~3) for r in records)
        assert not [x for x in held if "DIPOQUEUE" in x]
        if c.RING - u32(h + 12) < need: c.lost += 1; return 500
        for r in records:
            at = u32(h + 4)
            if at == c.RING: at = 0
            w32(h + 24 + at, len(r)); at += 4; w32(h + 4, at)
            pad, part = -len(r) % 4, c.RING - at
            w32(h + 12, u32(h + 12) + 4 + len(r) + pad)
            uc.mem_write(h + 24 + at, r[:part]); uc.mem_write(h + 24, r[part:])
            w32(h + 4, at + len(r) + pad if len(r) <= part else len(r) + pad - part)
        c.signal()
        return 0

    def touch(finger, *points):
        """a finger as the touch thread sees it: ten milliseconds from point to point, the last one lets go"""
        c, t = Car, Car.THREAD

        def one(x, y, down):
            ax, ay, w, h = struct.unpack_from("<4I", c.mem, t + 0xF0)
            if not (ax <= x <= ax + w and ay <= y <= ay + h): x, y, down = ax, ay, 0
            if c.get(t + 0x100) == finger:
                c.touches.append((down, x - ax, y - ay))
                if not down: c.put(t + 0x100, 0)
            else: end = c.get(t + 0x10C); c.put(end, finger, int(now) & 0xFFFF, down, x, y); c.put(t + 0x10C, end + 20)
            first, end = c.get(t + 0x108), c.get(t + 0x10C)
            if end - first > 1200: c.mem[first:end - 20] = c.mem[first + 20:end]; c.put(t + 0x10C, end - 20)      # it keeps the last 60
        for i, (x, y) in enumerate(points): soon_done.append((now + 10 * i, lambda x=x, y=y, d=int(i < len(points) - 1): one(x, y, d)))

    def name_finger(n, finger, since):
        c, t = Car, Car.THREAD
        assert n == 1 and c.get(c.INPUT + 0x38), "touches are not wanted"
        c.fingers.append(finger); ax, ay = struct.unpack_from("<2I", c.mem, c.INPUT + 0xC)
        if not c.get(t + 0x100): c.put(t + 0x100, finger)
        for at in range(c.get(t + 0x108), c.get(t + 0x10C), 20):
            f, when, down, x, y = struct.unpack_from("<5I", c.mem, at)
            if f == finger and when >= since:
                c.touches.append((down, x - ax, y - ay))
                if not down: c.put(t + 0x100, 0)
        c.put(t + 0x10C, c.get(t + 0x108))


class Dim:
    """DipoClient.dll as inside.c uses it, the iPhone's second stream, and the unit's display chip"""
    LIB, ROOM, END = 0x300000, 0x400000, 0x800000
    CLIENT, SERVER, SESSION = LIB + 0xA8000, LIB + 0xA9000, LIB + 0xAA000
    WORD = {0x7E460: "displays", 0x7E14C: "type", 0x7E39C: "uuid", 0x82050: "maxFPS", 0x82038: "widthPhysical", 0x82020: "heightPhysical", 0x8200C: "widthPixels", 0x81FF4: "heightPixels", 0x7EC34: "features",
            0x7E8F8: "streams", 0x7FC48: "streamConnectionID", 0x81A98: "dataPort", 0x7F5CC: "extendedFeatures", 0x811AC: "forceKeyFrame", 0x7F38C: "params", 0x80BFC: "url"}
    things, count, sent, commands, streams = {}, 0, [], [], []                # sent: what the stream has for its reader
    given, alive, waits, taken, room_at, closed = 0, False, False, 0, ROOM, False
    DU, CAR, PIECE = 0xFEB00000, (0x80100000, 0x80400000), 0x90000000
    led, pieces, order = [], 0, 0

    def may_write(a, size): return a >= Dim.ROOM or (a, size) in ((Dim.SERVER + 0x1C, 4), (Dim.SERVER + 0x24, 4))
    def begin():
        d = Dim
        uc.mem_map(d.LIB, d.END - d.LIB); uc.mem_map(d.DU, 0x70000); uc.mem_map(0xE6150000, 0x1000); uc.mem_map(0x80000000, 0x1000000); uc.mem_map(d.PIECE, 0x1000000)
        source = open(os.path.join(ROOT, "vendor", "carplay-core", "core", "map.c")).read(); code = re.search(r"CODE\[\] = \{(.*?)\n\};", source, re.S).group(1)
        places_, total = [(int(a, 16), int(n)) for a, n in re.findall(r"\{ (0x\w+), (\d+) \}", code)], 0x811C9DC5
        inside_ = open(os.path.join(ROOT, "vendor", "carplay-core", "core", "inside.c")).read()
        d.names = {int(v, 16): k for k, v in re.findall(r"\b([A-Z_]+) = (0x\w+)", re.search(r"enum \{ DICT_NEW.*?\};", inside_, re.S).group(0))}
        d.names.update({0x74540: "COPY", 0x74E2C: "SETUP", 0x7956C: "SESSION"})
        for a in d.names: w32(d.LIB + a, 0xE12FFF1E)                         # bx lr: the library is ARM code, not Thumb
        words = [a + 4 * k for a, n in places_ for k in range(n)]
        for a in words[:-1]: total = (total ^ u32(d.LIB + a)) * 0x01000193 & 0xFFFFFFFF
        want = int(re.search(r"CODE_SUM (0x\w+)u", source).group(1), 16)
        w32(d.LIB + words[-1], total ^ (want * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF) if STORY != "mapother" else 5)
        w32(d.LIB + 0x1622C, 0xE51FF004, BACK | 1)                           # ldr pc, [pc, #-4]
        struct.pack_into("<I", Car.mem, 0xBF124, d.LIB + 0x730E8)
        uc.hook_add(UC_HOOK_CODE, d.library, begin=d.LIB, end=d.LIB + 0x7FFFF)
        r = d.DU; w32(r + 0x11020, 0x50001, 0x20); w32(r + 0x40, 0, 768, 0, 1024); w32(r + 0x30040, 0, 640, 0, 480); w32(r + 0x51020, 0)
        for n, w, h, a, b in ((1, 768, 1024, 0x80700000, 0x80A00000), (5, 768, 1024, 0x80700000, 0x80A00000), (2, 640, 480, *d.CAR)):
            w32(r + n * 0x100, 0, w); w32(r + n * 0x100 + 0x10, w, h); w32(r + n * 0x100 + 0x20, a, b); w32(r + n * 0x100 + 0x90, 1)
        for a in d.CAR: uc.mem_write(a, b"\x77" * (640 * 480 * 4))
        d.before = bytes(uc.mem_read(d.DU, 0x70000))
        uc.hook_add(UC_HOOK_MEM_WRITE, lambda _u, _k, a, size, v, _: d.led.append((now, a - d.DU, v & 0xFFFFFFFF)), begin=d.DU, end=d.DU + 0x6FFFF)
    def server():
        """the library sets up a server for the next iPhone"""
        d = Dim; w32(d.LIB + 0xA2838, d.CLIENT); w32(d.CLIENT, d.SERVER); w32(d.SERVER + 0x1C, d.LIB + 0x74540, 0, d.LIB + 0x7956C)

    # the library's things: dictionaries, lists and words, counted as the library counts them
    def new(v): Dim.count += 1; h = 0x7A000000 + 16 * Dim.count; Dim.things[h] = [v, 1]; return h
    def key(h): return Dim.WORD.get(h - Dim.LIB) or Dim.things[h][0]
    def value(h): return Dim.things[h][0] if h in Dim.things else Dim.WORD[h - Dim.LIB]
    def library(_uc, at, _size, _):
        d, n = Dim, Dim.names.get(at - Dim.LIB)
        if not n: return
        r, a, th = 0, [arg(i) for i in range(7)], Dim.things
        def error(p, e=0): w32(p, e)
        if n == "DICT_NEW": r = d.new({})
        elif n == "LIST_NEW": r = d.new([])
        elif n == "TEXT_NEW": assert a[2] == 0x08000100; r = d.new(cstr(a[1]))
        elif n == "RELEASE":
            th[a[0]][1] -= 1; assert th[a[0]][1] >= 0, "released once too often: %s" % th[a[0]]
        elif n == "DICT_SET": th[a[0]][0][d.key(a[1])] = d.value(a[2]); r = 0
        elif n == "DICT_SET_NUMBER": th[a[0]][0][d.key(a[1])] = a[2] | a[3] << 32
        elif n == "DICT_GET": r = 1 if d.key(a[1]) in th[a[0]][0] else 0
        elif n == "DICT_NUMBER": v = th[a[0]][0].get(d.key(a[1])); error(a[2], 0 if v is not None else 5); uc.reg_write(R[1], (v or 0) >> 32); r = (v or 0) & 0xFFFFFFFF
        elif n in ("DICT_TYPED", "LIST_TYPED"):
            v = th[a[0]][0].get(d.key(a[1])) if n[0] == "D" else th[a[0]][0][a[1]]
            error(a[3], 0 if v is not None else 5); r = d.new(v) if v is not None else 0
        elif n == "LIST_ADD": th[a[0]][0].append(d.value(a[1]))
        elif n == "LIST_COUNT": r = len(th[a[0]][0])
        elif n == "ADD_STREAM": th[a[0]][0].setdefault("streams", []).append(d.value(a[1]))
        elif n == "LISTEN": w32(a[4], 7011); w32(a[6], 0x5001); d.alive = d.closed = False
        elif n == "KEY_NEW": assert a[1:3] == [0x55667788, 0x11223344] and a[5] == 32; uc.mem_write(a[6], b"K" * 32)
        elif n == "KEY_OLD": uc.mem_write(a[4], b"K" * 16); uc.mem_write(a[5], b"I" * 16)
        elif n == "CHACHA_BEGIN": assert bytes(uc.mem_read(a[1], 32)) == b"K" * 32; d.nonce = struct.unpack("<Q", uc.mem_read(a[2], 8))[0]; assert d.nonce == d.taken, "picture %d opened with the number of %d" % (d.taken, d.nonce); d.taken += 1
        elif n == "CHACHA_ALSO": assert a[2] == 128
        elif n in ("CHACHA_RUN", "AES_RUN"): uc.mem_write(a[3], bytes(x ^ 0x5A for x in uc.mem_read(a[1], a[2]))); r = a[2] if n[0] == "C" else 0
        elif n == "CHACHA_END": error(a[3], 0 if bytes(uc.mem_read(a[2], 16)) == b"S" * 16 else 9)
        elif n == "SEND_COMMAND": d.commands.append(dict(th[a[1]][0])); d.asked(d.commands[-1])
        elif n in ("COPY", "SETUP", "SESSION"): d.went_on.append((n, a[:3]))
        elif n in ("LIST_TYPE", "DICT_TYPE", "AES_BEGIN", "AES_END"): pass
        else: raise AssertionError(n)
        uc.reg_write(R[0], r & 0xFFFFFFFF)
    went_on, strayed, answers = [], [], "map"            # what an iPhone does when it is asked for a whole picture: "map", "middle", "nothing"
    def asked(c):
        """as iOS has it: the screen is read from params, and is the middle one without that"""
        if c["type"] != "forceKeyFrame" or Dim.answers == "nothing": return
        if c.get("params", {}).get("uuid") == Dim.told["displays"][-1]["uuid"] and Dim.answers == "map": Dim.given = 0      # the stream's first picture is a whole one
        else: Car.whole = True

    def enter(fn, args, stack=(), **regs):
        """the library calls one of its pointers. stack: { place from the stack's start: word }"""
        global current
        assert u32(fn), "nothing is there"
        t = Thread(fn, args, "the library"); uc.context_restore(t.ctx)
        sp = uc.reg_read(UC_ARM_REG_SP) - 0x400
        for at, v in dict(stack).items(): w32(sp + at, v)
        uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, Dim.LIB + 0x1622C)
        if "r9" in regs: uc.reg_write(UC_ARM_REG_R9, regs["r9"])
        uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR) & ~0x20); t.pc = fn; t.ctx = uc.context_save()      # ARM
        before = current
        watch = uc.hook_add(UC_HOOK_CODE, lambda _u, a, _s, _: Dim.strayed.append(hex(a)), begin=base, end=base + 0xFFFFF)      # the app's own code, which DiPO.exe does not have
        how = run(t)
        while how != "ended": assert t.on(), "it waits in the library: " + how; then, t.on, t.then = t.then, None, None; how = run(t, then())
        uc.hook_del(watch)
        current = before

    def info():
        """/info: gives what the iPhone is told"""
        d = Dim; answer = d.new({"displays": [{"uuid": "the middle screen"}]}); d.went_on.clear()
        d.enter(u32(d.SERVER + 0x1C), (1, d.LIB + 0x7F410, 3, 4), {0x58 + 4: answer, 0x58 + 32: d.LIB + 0x7594})
        assert d.went_on == [("COPY", [1, d.LIB + 0x7F410, 3])], "the library's own does not go on as it was: %s" % d.went_on
        return d.things[answer][0]
    def setup(request):
        d = Dim; answer = d.new({}); q = d.new(request); d.went_on.clear()
        d.enter(u32(d.SESSION + 0x48), (d.SESSION, 2, 3), {0x8C + 32: d.LIB + 0x8080, 0x8C + 36 + 16: answer}, r9=q)
        assert d.went_on == [("SETUP", [d.SESSION, 2, 3])], d.went_on
        return d.things[answer][0]
    def session(paired):
        d = Dim; w32(d.SESSION + 0x48, d.LIB + 0x74E2C); w32(d.SESSION + 0x310, paired); d.went_on.clear()
        d.enter(u32(d.SERVER + 0x24), (d.SERVER, d.SESSION, 3)); assert d.went_on == [("SESSION", [d.SERVER, d.SESSION, 3])], d.went_on

    def connect(paired=1, pictures=NEVER):
        """an iPhone, up to its first pictures of the map"""
        d = Dim; d.told = d.info(); d.session(paired); d.features = d.setup({"sourceVersion": "1"}); d.sealed = paired
        d.answer = d.setup({"streams": [{"type": 110}, {"type": 111, "streamConnectionID": 0x1122334455667788}]})
        d.sent, d.taken, d.given = [], 0, 0
        screens = [x for x in d.told["displays"] if x.get("uuid") != "the middle screen"]
        if not screens: return
        d.alive = True
        stream = open(os.path.join(ROOT, "vendor", "carplay-core", "tests", "data", "map.h264"), "rb").read()
        units, last = [u for u in re.split(b"\0\0\0?\1", stream) if u], []
        sps, pps, frames = next(u for u in units if u[0] & 31 == 7), next(u for u in units if u[0] & 31 == 8), [u for u in units if u[0] & 31 in (1, 5)]
        d.settings = (b"\1" + sps[1:4] + b"\xFF\xE1" + struct.pack(">H", len(sps)) + sps + b"\1" + struct.pack(">H", len(pps)) + pps)
        d.send(1, d.settings)
        def picture():
            if not d.alive: return
            if d.given >= min(len(frames), pictures): soon_done.append((now + 50, picture)); return      # until it is asked for a whole one
            d.send(0, struct.pack(">I", len(frames[d.given])) + frames[d.given]); d.given += 1; soon_done.append((now + 1000 / screens[0]["maxFPS"], picture))
        soon_done.append((now + 100, picture))
    def send(kind, b):
        if kind == 0: b = bytes(x ^ 0x5A for x in b) + (b"S" * 16 if Dim.sealed else b"")
        Dim.sent.append(struct.pack("<IB", len(b), kind) + b"\0" * 123 + b)

    # what is on show
    def shown(): return u32(Dim.DU + 0x220) & ~15
    def screen(at): return bytes(uc.mem_read(at, 640 * 480 * 4))

    # the system's functions
    def accept():
        def go(): return 0x5002 if Dim.alive else 0xFFFFFFFF
        pause("accept", NEVER, lambda: Dim.alive or Dim.closed, go)
    def select():
        assert u32(arg(1)) == 1 and u32(arg(1) + 4) == 0x5002
        pause("select", now + 200, lambda: Dim.sent or Dim.closed or not Dim.alive, lambda: int(bool(Dim.sent or Dim.closed or not Dim.alive)))
    def recv():
        a, n = arg(1), arg(2)
        def go():
            if not Dim.sent: return 0
            b = Dim.sent[0][:n]; uc.mem_write(a, b); Dim.sent[0] = Dim.sent[0][n:]
            if not Dim.sent[0]: Dim.sent.pop(0)
            return len(b)
        pause("recv", NEVER, lambda: Dim.sent or Dim.closed or not Dim.alive, go)
    def closesocket():
        if arg(0) == 0x5002 or not Dim.alive: Dim.closed = True
        return 0
    def allocate():
        assert files[arg(0)] == "DiPO.exe" and arg(3) == 0x3000 and arg(4) == 0x40
        r, Dim.room_at = Dim.room_at, Dim.room_at + (arg(2) + 0xFFFF & ~0xFFFF); assert Dim.room_at <= Dim.END; return r
    def kernel():
        what, w = arg(1), arg(2)
        if what == 1:
            at, n = u32(w), u32(w + 4); assert at == 0xE6150000 or at == Dim.DU or 0x80000000 <= at and at + n <= 0x81000000 or Share.AT <= at and at + n <= Share.AT + Share.SIZE or Dim.PIECE <= at and at + n <= Dim.PIECE + 0x1000000, "%x is not the display's" % at
            w32(arg(4), at)
        return 1
    def piece():
        if arg(0) == 192: return Share.make()
        Dim.pieces += 1; assert arg(0) == 640 and arg(1) * 2560 >= 2 * 1228800 + 16; return 0x7B000000
    def piece_end():
        if arg(0) == 0x7B000000: Dim.pieces -= 1
        else: del Share.pieces[arg(0) - 0x7B000010]; assert not Share.images or STORY != "leave"
        return 0
    CALLS = {"accept": accept, "select": select, "recv": recv, "closesocket": closesocket, "ioctlsocket": lambda: 0, "VirtualAllocEx": allocate, "FlushInstructionCache": lambda: 1, "LoadKernelLibrary": lambda: handle("memory"),
             "KernelLibIoControl": kernel, "NGFX_CreatePixmapSurface": piece, "NGFX_DeletePixmapSurface": piece_end, "?GetCurrent3DRenderAddress@NSurface@@QAAKXZ": lambda: Dim.PIECE if arg(0) == 0x7B000000 else Share.AT + (arg(0) - 0x7B000010) * Share.STEP}


Dim.CALLS = {k: getattr(v, "__func__", v) for k, v in Dim.CALLS.items()}
uc.hook_add(UC_HOOK_CODE, on_call, begin=STUBS, end=STUBS + 0xEFFF)


def decode(d_):
    global out_at
    while d_.state == 3 and d_.inputs and d_.free_out and now >= d_.ready:
        d_.ready = now + d_.delay
        d, b = d_.inputs.pop(0)
        d_.given.append(d)
        pending.append((u32(d_.cb + 4), (d_.comp, 0, b)))
        if d_.deaf: continue
        stamp = u32(b + 0x38), u32(b + 0x3C)
        if d_.sorts:                                                        # as in the car: each comes out when the next has come
            stamp, d_.kept = d_.kept, stamp
            if not stamp: continue
        out, p = d_.free_out.pop(0), d_.ports[1]
        for i in range(0, p[14] * p[13], p[14] * 100): uc.mem_write(u32(out + 8) + i, b"\x51" * 8)
        uc.mem_write(u32(out + 8) + p[14] * p[15], b"\xC0" * 8)
        for at in (0, p[14] * p[15]): uc.mem_write(u32(out + 8) + at + p[14] * 3, bytes((7 * i + d_.made) % 251 for i in range(p[14])))      # a row of its own in each picture
        w32(out + 0x10, p[14] * p[15] * 3 // 2); w32(out + 0x38, *stamp); w32(out + 0x40, 0x10); d_.made += 1
        if STORY.startswith("flag"):
            # Full NV12 payload, ENDOFFRAME, alternating sync / ordinary frames.
            flags = 0x10 | (0x20 if d_.made % 2 else 0)
            w32(out + 0x40, flags | (0x08 if d_.damaged else 0))
        if STORY == "visiblebytes":
            w32(out + 0x10, 748 * 856 * 3 // 2)
        if d_.luma_only:  # OMX has returned the brightness plane without any chroma
            w32(out + 0x10, p[14] * p[15])
        pending.append((u32(d_.cb + 8), (d_.comp, 0, out))); out_at = now


# ---- Qt's side of the signals: the slot is found by name in the program's hand-written meta-object, as Qt does it ----
SCRATCH = alloc(256)


def emit(signal, *values):
    receiver, slot, _how = links[signal]
    meta = call(u32(u32(receiver)), receiver)
    strings, data = u32(meta + 4), u32(meta + 8)
    text = lambda i: bytes(uc.mem_read(strings + 16 * i + i32(strings + 16 * i + 12), i32(strings + 16 * i + 4))).decode()
    ids = {text(u32(data + 4 * (u32(data + 20) + 5 * i))) + "()": i for i in range(u32(data + 16))}
    w32(SCRATCH, 0, *[SCRATCH + 64 + 4 * i for i in range(len(values))])
    if values: w32(SCRATCH + 64, *values)
    call(u32(meta + 12), receiver, 0, ids[slot], SCRATCH)


def advance(ms):
    """lets the unit run for this long"""
    global now, updates, came
    end = now + ms
    while True:
        decode(Decoder)
        Car.round()
        for x in sorted((x for x in soon_done if x[0] <= now), key=lambda x: x[0]): soon_done.remove(x); x[1]()
        while pending: fn, a = pending.pop(0); threads.append(Thread(fn, a, "callback"))
        while born: fn, a, h = born.pop(0); threads.append(Thread(fn, (a,), "thread at %x" % fn)); threads[-1].handle = h
        ran = False
        for t in list(threads):
            if t in threads and (t.wake <= now or (t.on and t.on())):
                then, t.on, t.then = t.then, None, None
                run(t, then() if then else None); ran = True
        for i, t in list(timers.items()):
            if t[1] <= now:
                if "ticks" in log_io: log_io["ticks"] += 1
                t[1] = now + t[0]; w32(SCRATCH + 128, i); call(u32(u32(t[2]) + 24), t[2], SCRATCH + 128)
        while came:
            came -= 1
            if notifications["drop"]:
                notifications["drop"] -= 1
                notifications["lost"] += 1
            else:
                emit("came()")
        if updates:
            updates = 0
            if STORY != "plainblank": emit("afterRendering()"); emit("frameSwapped()")
        if ran and any(t.wake <= now or (t.on and t.on()) for t in threads) or born or pending: continue
        if now >= end: return
        soon = [end] + [t.wake for t in threads if t.wake > now] + [t[1] for t in timers.values() if t[1] > now] + [x[0] for x in soon_done]
        soon += [Decoder.ready] * (Decoder.ready > now)
        now = max(now + .01, min(soon))


def until(what, ms=20000):
    end = now + ms
    while now < end and not what(): advance(50)
    return bool(what())


def place(state):
    global layout
    layout = {2: (0, 0, 0, 0, 0, 0, 2), 3: (8, 320, 748, 576, 8, 499, 3), 4: (10, 56, 748, 856, 10, 56, 4)}[state]
    emit("notifyWillSetWidgetState()"); advance(100); emit("notifyDidSetWidgetState()")


def the_log():
    d = real(HOME + "data\\out")
    return "".join(open(os.path.join(d, f), encoding="latin-1", newline="").read() for f in sorted(os.listdir(d)) if re.match(r"view-\d+\.log", f))


fails = []


def check(what, ok, detail=""):
    print(("ok    " if ok else "FAILED") + " " + what + ("" if ok else "   " + str(detail)))
    if not ok: fails.append(what)


def start(before=lambda: None, more="", settle=3500):
    global gui, layout
    os.makedirs(real("\\HDD7\\Qt"));
    for old in ("SD2#APL#DiPO.exe", "programs.txt", "copy-0001.log"): put(HOME + "data\\out\\" + old, b"old")
    layout = (8, 320, 748, 576, 8, 499, 3)
    cmd = alloc(256 + 2 * len(more)); wput(cmd, '0x00000004 %s "" "" 0:3:1:0:0x0a:2' % APP_ID + more)
    Car.begin(); before()
    gui = Thread(base + entry, (1, 0, cmd), "first thread")
    check(EXE + " starts", run(gui) == "exec")
    advance(settle)


press = lambda what, value: emit("command(int,int)", what, value)
now_is = lambda *names: tuple(props.get(n) for n in names)
place_of = lambda x, y, w, h: (x, 1024 - y - h, w, h)              # OpenGL counts from the bottom
picture_size = lambda: struct.unpack_from("<6I", Car.mem, Car.CLIENT + 0x160)
told = lambda: struct.unpack_from("<4I", Car.mem, Car.TOLD + 0x18)      # what each further iPhone gets


def connected(first_size=True):
    """full view, and an iPhone connected; first_size False: before the app was started"""
    start(before=(lambda: None) if first_size else Car.connect); place(4); advance(900)
    if first_size: check("the size is set", now_is("car", "size") == (1, 2) and picture_size() == Car.OURS, (props, picture_size())); Car.connect(); advance(1200)


def live(where=(10, 56, 748, 856)):
    drawn.pop("at", None); press(2, 1); advance(250)
    check("the page says that it asks", props["live"] == 1, props)
    check("the picture comes, in its place", until(lambda: "at" in drawn, 5000) and drawn["at"] == place_of(*where) and now_is("live", "pictureHeight") == (2, where[3]), (drawn, props))


def show():
    connected()
    check("shown on the page: size and iPhone", now_is("car", "size", "live") == (2, 2, 0), props)
    check("only this run's log was added, leaving unrelated files alone",
          sorted(os.listdir(real(HOME + "data\\out"))) == ["SD2#APL#DiPO.exe", "copy-0001.log", "programs.txt", "view-0001.log"])
    check("nothing is said to the unit unasked", not Car.says and not any(a < 0x200000 for a, n in Car.written), (Car.says, Car.written))
    live(); advance(20000)
    check("the unit is told once that CarPlay is on the screen, and its menu is not asked to switch", Car.says == [3] and not Car.asked_menu, (Car.says, Car.asked_menu))
    check("and still knows what the menu itself said", Car.get(Car.STATUS) == 6)
    check("the unit's player gets none of the large pictures, and goes on waiting", Car.played == 0 and Car.player == "waits" and Car.lost == 0, (Car.played, Car.player, Car.lost))
    n = len(Decoder.given)
    check("every picture reaches the decoder, whole and in order, also over the end of the ring", n > 1100 and Decoder.given == Car.sent[:n] and len(Car.sent) - n < 4, (n, len(Car.sent)))
    check("60 a second on the screen, in whole blocks for the decoder", drawn["n"] > 1100 and Decoder.ports[1][12:14] == [752, 864] and drawn[0x1909][:2] == (748, 856), (drawn["n"], Decoder.ports[1]))
    check("each picture is drawn as soon as it is decoded, not at the next look", len(late) > 1100 and max(late[5:]) < 1, (len(late), max(late), sum(late) / len(late)))
    area = (10, 56, 748, 856)
    check("touches are taken where the picture is", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == area == struct.unpack_from("<4I", Car.mem, Car.THREAD + 0xF0))
    Car.touch(5, (110, 156), (110, 156)); advance(3); press(3, 1); advance(300)
    check("a short tap", Car.touches == [(1, 100, 100), (0, 100, 100)] and Car.fingers == [5], (Car.touches, Car.fingers))
    Car.touches.clear(); way = [(200 + 5 * i, 700 - 10 * i) for i in range(40)]
    Car.touch(5, *way); advance(25); press(3, 1); advance(600)
    check("a swipe of the same finger, from its very start, and nothing of the tap", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    Car.touches.clear(); press(3, 1); advance(1000); check("a press that the unit does not have does nothing", not Car.touches and len(Car.fingers) == 2)
    place(2); advance(1500)
    check("closed, the car takes the screen back, and the phone stops", Car.says == [3, 6] and Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream and Car.get(Car.STATUS) == 6, Car.says)
    check("the touches' place is as before", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == (10, 424, 748, 480) and Decoder.freed == 1 and props["live"] == 0)
    place(4); check("back in full view it goes on by itself", until(lambda: props["live"] == 2, 5000) and Car.says == [3, 6, 3])
    os.makedirs(real("\\UH1")); place(3); advance(7000); advance(4000); check("nothing is written to a stick", not os.listdir(real("\\UH1")))
    folder = "\\UH10\\Northline-logs"
    put(folder + "\\Run001\\view-0001.log", b"keep")
    os.makedirs(real("\\UHfake\\Northline-logs"))
    advance(25000)
    check("active video leaves marked USB alone", os.listdir(real(folder)) == ["Run001"])
    Car.unplug(); advance(11500)
    check("USB contains only the Northline log", os.listdir(real(folder + "\\Run002")) == ["view-0001.log"])
    check("old USB session untouched", open(real(folder + "\\Run001\\view-0001.log"), "rb").read() == b"keep")
    check("ignores nonnumeric mount", not os.listdir(real("\\UHfake\\Northline-logs")))
    check("but to one with the folder for it: this log, once, with the speed", (t := open(real("\\UH10\\Northline-logs\\Run002\\view-0001.log"), encoding="latin-1", newline="").read()) and len(t) > 2000 and the_log().startswith(t) and "large pieces" in t and re.search(r"\[delay\] a picture is decoded \d ms after it came \(at most \d+\), and drawn after \d ms", t) and re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (59|60) drawn", t), t[-600:])
    check("DiPO.exe is called with both signals, and let go at once", not Car.waits and max(int(x) for x in re.findall(r"(?:done|taken in) after (\d+) ms", the_log())) < 20, re.findall(r".* after \d+ ms", the_log()))
    check("the player was let go", Car.player == "none")
    good = {bytes((7 * i + k) % 251 for i in range(748)) for k in range(251)}
    check("all pictures are whole, copied in either way", len(rows) > 2000 and all(row in good for row in rows), (len(rows), [i for i, row in enumerate(rows) if row not in good][:20]))
    into = [a for a in drawn["into"][::2]]
    check("the ways to draw are tried in turn, then one is kept", drawn["finished"] == 160 and the_log().count("[draw] from now on: ") == 1 and len(re.findall(r"\[draw\] (?:one texture|three in turn|three, waited for): 160 pictures", the_log())) == 3, (drawn["finished"], re.findall(r".*\[draw\].*", the_log())))
    check("shared memory is tried out after that. It is no faster here, so it goes back to the other way, without a gap", "the graphics read it as they should, order 0" in the_log() and "shared memory: 160 pictures" in the_log() and not drawn["shared"] and len(Share.seen) > 100 and not Share.failed and os.path.exists(real(HOME + "data\\share-bad")), (len(Share.seen), Share.failed, re.findall(r".*\[shared\].*", the_log())))
    check("three textures in turn: none is written that was used for the picture before", len(set(into)) == 3 and all(a != b for a, b in zip(into[-100:], into[-99:])), into[-10:])
    check("anti-aliasing is off, and as a picture was drawn it stays so", props["samples"] == 0 and not os.path.exists(real(HOME + "data\\plain-try")), props)


def small():
    connected(first_size=False)
    check("an iPhone that was there before keeps its size, touches with it, and that is said", now_is("car", "size") == (2, 1) and picture_size() == Car.UNIT and told() == Car.OURS[:4], (props, told()))
    live((10, 56 + 188, 748, 480))
    Car.touch(9, (10, 244), (757, 723)); advance(3); press(3, 1); advance(200)
    check("touches count from the small picture's corner", Car.touches == [(1, 0, 0), (0, 747, 479)], Car.touches)
    check("the unit's player gets every picture of its own size", len(Car.sent) - Car.played < 2 and Car.player in ("waits", "reads"), (Car.played, len(Car.sent)))
    Car.unplug(); advance(1500)
    check("the iPhone is pulled out: now the size is set", now_is("car", "size", "live") == (1, 2, 0) and picture_size() == Car.OURS and Decoder.freed == 1 and Car.says == [3], (props, Car.says))
    Car.connect(); check("and comes back with the full size, shown at once", until(lambda: props["pictureHeight"] == 856, 6000) and drawn["at"] == place_of(10, 56, 748, 856), props)


def callreturn():
    camera_live()
    Car.menu(1); advance(350); place(3); advance(800)
    check("a call gets the display", props["lent"] == 1 and not full_requests and not Car.stream, props)
    Car.menu(6); advance(3000)
    check("return once after the call", len(full_requests) == 1 and Car.stream, full_requests)


def eglfirst():
    connected(); live(); advance(5000)
    check("new GPU with EGL support reaches direct drawing on the first connection",
          "first connection EGL trial" in the_log() and Share.seen and Share.seen[-1] < Share.AT
          and drawn.get("finished") and not Share.failed and good_rows(), re.findall(r".*\[(?:north|shared)\].*", the_log()))


def benchmark():
    import csv
    start(); place(4); advance(900); press(7, 1); advance(500)
    check("armed with no phone", props["testState"] == 1, props)
    press(7, 0); advance(400)
    check("disarmed", props["testState"] == 0, props)
    press(7, 1); advance(500); Car.connect(); advance(1200); live(); advance(2000)
    check("countdown over the full picture", props["testState"] == 2 and drawn.get("hole", (0,))[-1] == 38, props)
    partial = STORY == "benchpartial"
    if partial: Car.menu(0); advance(1200)
    else: advance(59000)
    check("result and overlay cleared", props["testState"] == (4 if partial else 3)
          and props["testRate"] > 0 and (partial or props["drawRate"] == -1), props)
    Car.unplug(); advance(1400)
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest); advance(11200)
    folder = os.path.join(dest, "Run001")
    check("USB snapshot confirmed", props["usbState"] == 2, props)
    for name in ("stats-0001.csv", "brief-0001.txt"):
        check("complete copy of " + name, open(os.path.join(folder, name), "rb").read() ==
              open(os.path.join(real(HOME + "data\\out"), name), "rb").read())
    with open(os.path.join(folder, "stats-0001.csv")) as f:
        rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    text = open(os.path.join(folder, "brief-0001.txt")).read()
    check("correct duration and totals", (("Partial" in text and len(rows) < 5) if partial else
          ("Complete" in text and len(rows) == 60 and 60000 <= rows[-1]["elapsed_ms"] < 60300))
          and all(r["swaps"] == r["uploaded"] + r["shared"] + r["direct"] for r in rows)
          and sum(r["interval_ms"] for r in rows) == rows[-1]["elapsed_ms"]
          and "fresh swaps %d " % sum(r["swaps"] for r in rows) in text, (len(rows), text))


benchpartial = benchmark


# Northline 0.4.16. Session 2 is connecting even when the page still says ready.
def usbphone():
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest)
    start(lambda: Car.put(Car.SESSION, 2))
    for state in (2, 3, 4):
        Car.put(Car.SESSION, state); advance(11000)
        check("no USB directory in session %d" % state, not os.listdir(dest) and props["usbState"] == 0, props)
    Car.unplug(); advance(11000)
    path = os.path.join(dest, "Run001", "view-0001.log")
    check("idle export complete", props["usbState"] == 2 and os.path.isfile(path), props)
    before = open(path, "rb").read()
    Car.connect(); advance(1500)
    check("new connection clears old success", props["usbState"] == 0, props)
    advance(11000)
    pending = the_log().encode("latin-1")
    check("only local log grows", len(pending) > len(before) and open(path, "rb").read() == before)
    Car.unplug(); advance(11000)
    check("a phone cycle cannot restart a completed copy",
          open(path, "rb").read() == before and props["usbState"] == 3, props)
    remount()
    later = os.path.join(dest, "Run002", "view-0001.log")
    check("new snapshot includes the intervening bytes exactly once",
          os.path.isfile(later) and open(later, "rb").read().startswith(pending)
          and open(path, "rb").read() == before and props["usbState"] == 2)


def remount():
    root = real("\\UH10")
    os.rename(root, root + ".away")
    advance(3300)
    check("removal clears the USB result", props["usbState"] == 0, props)
    os.rename(root + ".away", root)
    advance(11500)


def usbdone():
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest); start(); advance(11000)
    path = os.path.join(dest, "Run001", "view-0001.log")
    before = open(path, "rb").read()
    check("completed with no open USB output", props["usbState"] == 2 and before and
          not any("Run001" in str(getattr(f, "name", "")) for f in files.values()))
    log_io["after"] = []
    if STORY == "usbglitch":
        log_io["errors"] = [2, 5, 5, 3, 21, 2, 2, 2]
    if STORY == "usbextra":
        os.makedirs(real("\\UH11\\Northline-logs")); advance(11000)
        os.rmdir(real("\\UH11\\Northline-logs"))
    place(4); advance(21500)
    check("local log grew", len(the_log().encode("latin-1")) > len(before))
    check("no USB write access after completion", not log_io["after"] and
          open(path, "rb").read() == before and props["usbState"] == 2, log_io["after"])
    if STORY == "usbglitch": check("all transient errors exercised", not log_io["errors"])
    if STORY == "usbremount":
        remount()
        later = os.path.join(dest, "Run002", "view-0001.log")
        check("another insertion gets a new snapshot", os.path.isfile(later) and
              os.path.getsize(later) > len(before) and open(path, "rb").read() == before)


usbremount = usbglitch = usbextra = usbdone


def usbclose():
    os.makedirs(real("\\UH10\\Northline-logs")); start(); advance(11000)
    check("a failed USB close prevents success", props["usbState"] == -1, props)
    advance(11000)
    check("a later successful close completes the snapshot", props["usbState"] == 2, props)


def usbunknown():
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest)
    start(lambda: Car.put(Car.SESSION, 0)); advance(12000)
    check("no export on unknown session", not os.listdir(dest))
    Car.put(Car.SESSION, 1); advance(11000)
    check("known idle restores export", props["usbState"] == 2)


def usbstale():
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest)
    start(); advance(8000)
    check("old idle reading expires", log_io.get("paused") and not os.listdir(dest))
    advance(11000)
    check("fresh idle reading restores export", props["usbState"] == 2)


def usbinterrupt():
    saved = bytes(range(256)) * 200
    put(HOME + "data\\out\\view-0001.log", saved)
    put(HOME + "data\\out\\stats-0001.csv", b"report")
    dest = real("\\UH10\\Northline-logs\\Run001")
    os.makedirs(os.path.dirname(dest)); start(); advance(18000)
    path = os.path.join(dest, "view-0001.log")
    check("one in-flight chunk only", log_io.get("first") == 16384 and open(path, "rb").read() == saved[:16384])
    check("no companion or open USB output", not os.path.exists(os.path.join(dest, "stats-0001.csv"))
          and not any("Run001" in str(getattr(f, "name", "")) for f in files.values()) and props["usbState"] == 0, props)
    Car.unplug(); advance(12000)
    check("resume partial history and report", open(path, "rb").read() == saved
          and open(os.path.join(dest, "stats-0001.csv"), "rb").read() == b"report" and props["usbState"] == 2, props)


def usbretry():
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest); start(); advance(12000)
    check("failed USB flush never claims success", props["usbState"] == -1, props)
    advance(11000)
    data = open(os.path.join(dest, "Run001", "view-0001.log"), encoding="latin-1", newline="").read()
    check("retry succeeds without duplicating bytes", props["usbState"] == 2 and data and the_log().startswith(data), props)


def ambiguous():
    for mount in ("UH10", "UH11"): os.makedirs(real("\\" + mount + "\\Northline-logs"))
    start(); advance(12000)
    check("ambiguous sticks left untouched", props["usbState"] == -2 and all(not os.listdir(real("\\" + m + "\\Northline-logs")) for m in ("UH10", "UH11")))
    os.rmdir(real("\\UH11\\Northline-logs")); advance(11000)
    check("one USB destination remains", os.path.isfile(real("\\UH10\\Northline-logs\\Run001\\view-0001.log")))


def rate():
    connected(); live(); advance(1300)
    check("no rate overlay by default", not drawn.get("hole"), drawn)
    press(6, 1); advance(1800)
    check("counts decoded pictures actually drawn", 55 <= props.get("drawRate", -1) <= 61 and drawn.get("hole", (0,))[-1] == 38, props)
    place(3); advance(400)
    check("tile stops the counter", props["drawRate"] == -1, props)
    press(6, 0); place(4); advance(1600)
    check("stays off after reopening", props["drawRate"] == -1, props)


def mapcamera():
    map_on(60); advance(1200); live()
    check("DIM active before parking", until(lambda: props["dim"] == 5, 3000), props)
    advance(750); Car.menu(0); advance(350); place(3); advance(1500)
    check("no request or stale image during parking with DIM", not full_requests and not props["pictureHeight"], props)
    Car.menu(6)
    check("pending return with DIM", until(lambda: len(full_requests) == 1, 5000), full_requests)
    place(4); advance(1200)
    check("both pictures resume without a second request", now_is("dim", "live", "pictureHeight") == (5, 2, 856) and len(full_requests) == 1, props)
    press(4, 0); advance(800)
    check("turning off DIM restores the cluster and keeps CarPlay", props["live"] == 2 and bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before, props)


# Northline 0.4.8. Delay the input port while the old stream is retired.
def cancelwait():
    connected(); live(); advance(450)
    dec = Decoder
    old = dec.comp
    change_size = STORY in ("cancelsize", "cancelqueue")
    if STORY in ("cancelwait", "cancelqueue"):
        dec.ready = now + 1500
        check("all input buffers held", until(lambda: len(dec.inputs) == len(dec.buffers[0]), 300))
        advance(54)
    else:
        dec.reject_until = now + (115 if STORY == "recoverbusy" else 430)
        check("old stream is retrying", until(lambda: len(dec.rejected) >= 3, 150))
        if STORY == "recoverbusy":
            frame = dec.made
            advance(500)
            check("the same session recovers normally", dec.made > frame + 10 and dec.comp == old
                  and not dec.freed and props["live"] == 2 and tap())
            return
    if change_size:
        Car.size = (748, 480); Car.whole = True
    elif STORY == "cancelcable":
        Car.unplug()
    else:
        press(2, 0)
    start_at = now
    check("the retiring decoder closes within 150 simulated ms", until(lambda: dec.freed == 1, 150), dec.freed)
    dec.ready = dec.reject_until = 0
    advance(650)
    stale = [t for t, handle in dec.rejected if handle == old and t - start_at > 85]
    check("no further retries on the retired decoder", not stale, len(stale))
    if change_size:
        check("the replacement decoder shows the new size", dec.comp != old and props["live"] == 2
              and props["pictureHeight"] == 480 and drawn["at"] == place_of(10, 244, 748, 480), props)
    else:
        check("the stopped decoder stays closed", not dec.use and dec.freed == 1 and props["live"] == 0, props)


cancelbusy = cancelsize = cancelqueue = cancelcable = recoverbusy = cancelwait


def parkburst():
    # Synthetic menu codes only. No sensor, powertrain or actual vehicle model.
    camera_live()
    for sequence in range(5):
        Car.menu(5); advance(250)
        check("a popup holds priority", props["live"] == 1 and not full_requests, props)
        Car.menu(6); advance(300)
    Car.menu(0); advance(700)
    check("no screen requests under successive overlays", Car.says == [3] and not full_requests, Car.says)
    Car.menu(5); advance(300); Car.menu(6); advance(4500)
    check("one return after the last overlay", props["live"] == 2 and Car.says == [3, 3] and not full_requests, (props, Car.says))


def parking():
    """From Panel Drive test_parking.py. Exercise both phone picture sizes."""
    connected(); live(); advance(900)
    Car.menu(0); advance(1200); Car.menu(5); advance(700)
    check("camera followed by popup stays hidden", props["live"] == 1 and Car.says == [3], props)
    Car.size = (748, 480)
    Car.menu(6); advance(3400)
    check("landscape after parking is centered", drawn["at"] == place_of(10,244,748,480) and props["live"] == 2, props)
    Car.menu(0); advance(1000); Car.size = (748,856); Car.phone_sends = False
    Car.menu(6); advance(3900)
    check("no stale picture on missing stream", props["live"] == 1 and props["pictureHeight"] == 0, props)
    Car.phone_sends = True; advance(4800)
    check("one retry returns portrait", the_log().count("[return] retry once") == 1 and drawn["at"] == place_of(10,56,748,856), props)
    Car.menu(0); advance(900); press(2,0); advance(500); n=len(Car.says); Car.menu(6); advance(5400)
    check("explicit stop cancels recovery", props["live"] == 0 and len(Car.says)==n, props)


def camera_live():
    connected(); live(); advance(600)       # let the worker observe the live full view
    check("live full view before the interruption", now_is("layoutState", "car", "live") == (4, 2, 2)
          and Car.stream and not full_requests, (props, full_requests))


def popupreturn():
    """A Sensus message can move an already playing full view into its tile."""
    camera_live()
    if STORY == "popuphome": place(3)
    Car.menu(5); advance(1150)
    if STORY not in ("popuphome", "popuplater"): place(3)
    advance(300)
    check("no expansion over the message", not full_requests and props["live"] == 1, props)
    if STORY in ("popupcall", "popupcamera", "popupoff"):
        Car.menu({"popupcall": 1, "popupcamera": 0, "popupoff": 4}[STORY]); advance(1400)
    elif STORY == "popupclosed": place(2)
    elif STORY == "popupunplug": Car.unplug(); advance(600)
    elif STORY == "popuprestored": place(4); advance(400)
    check("no request during any interruption", not full_requests, full_requests)
    if STORY == "popupnoframe": Car.phone_sends = False
    released, decoded = now, Decoder.made
    Car.menu(6)
    if STORY == "popupaftercamera":
        advance(200); Car.menu(0); advance(1100); Car.menu(6)
    elif STORY == "popupafterfull":
        advance(100); place(4); advance(100); place(3)
    if STORY != "popupreturn":
        advance(2000)
        if STORY in ("popuplater", "popuprestored"): place(3)
        advance(4000)
        check("no pending return survives a different view or a Home choice", not full_requests, full_requests)
        return
    advance(6500)
    check("one fullscreen request after the popup and fresh video", len(full_requests) == 1
          and full_requests[0]["time"] > released and full_requests[0]["status"] == 6
          and full_requests[0]["layout"] == 3 and full_requests[0]["stream"]
          and full_requests[0]["decoded"] > decoded, full_requests)
    check("a declined request leaves the tile live", now_is("layoutState", "live") == (3, 2), props)
    place(4); advance(800); place(3); advance(1500)
    check("Home after a grant stays Home", len(full_requests) == 1, full_requests)


popuphome = popuplater = popupcall = popupcamera = popupoff = popupreturn
popupclosed = popupunplug = popuprestored = popupaftercamera = popupafterfull = popupnoframe = popupreturn


def camera_tile():
    camera_live()
    if STORY in ("cameralayout", "camerahome"):
        place(3); advance(1500 if STORY == "camerahome" else 100)
        Car.menu(0)
    else:
        Car.menu(0); advance(200); place(3)
    advance(7500 if STORY == "cameralong" else 800)
    if STORY == "camerarapid":
        Car.menu(6); advance(200); Car.menu(0); advance(900)
    check("camera keeps the screen, no premature restart or expansion",
          (Car.get(Car.STATUS) == 0 if STORY == "camerarapid" else props["lent"] == 1) and layout[-1] == 3 and not Car.stream and Car.says == [3]
          and not full_requests, (Car.says, full_requests, Car.get(Car.STATUS), Car.stream, props))


def camera():
    camera_tile()
    status = 2 if STORY == "cameramedia" else 6
    released, decoded = now, Decoder.made
    Car.menu(status)
    check("one full view request only after the new stream produces a picture",
          until(lambda: full_requests, 5000) and len(full_requests) == 1
          and full_requests[0]["time"] > released and full_requests[0]["status"] == status
          and full_requests[0]["layout"] == 3 and full_requests[0]["phone"] and full_requests[0]["stream"]
          and full_requests[0]["decoded"] > decoded, full_requests)
    advance(8000 if STORY == "camerareject" else 500)
    check("no retry or self-grant while SysUI leaves the app in its tile", len(full_requests) == 1
          and now_is("layoutState", "live") == (3, 2) and drawn.get("at") == place_of(8, 320, 748, 576)
          and Car.says == [3, 3] and not Car.asked_menu, (full_requests, Car.says, props))
    if STORY == "camerareject": return
    drawn.pop("at", None); place(4); advance(500)
    check("SysUI grant restores the whole 748x856 picture", drawn.get("at") == place_of(10, 56, 748, 856)
          and drawn.get("part") == (1, 1) and now_is("live", "safeWidth", "pictureHeight") == (2, 748, 856) and Car.size == (748, 856), props)
    way = [(600 - 10 * i, 500) for i in range(20)]
    Car.touch(1, *way); advance(500)
    check("a swipe reaches the resumed picture once, in full-view coordinates",
          Car.touches == [(int(i < len(way) - 1), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    check("a tap works after recovery", tap(), Car.touches)
    place(3); advance(1500)
    check("manual Home after recovery stays Home", len(full_requests) == 1, full_requests)


cameramedia = cameralayout = cameralong = camerarapid = camerareject = camera


def cameraoverlay():
    camera_live()
    Car.menu(0); advance(200)
    Car.touch(9, *[(600 - 10 * i, 500) for i in range(20)]); advance(300)
    check("camera overlay still in layout 4 takes the swipe", layout[-1] == 4 and props["lent"] == 1
          and not Car.fingers and not Car.touches, Car.fingers)
    decoded = Decoder.made
    Car.menu(6); advance(3000)
    check("no expansion or delayed camera swipe when already full",
          Car.stream and Decoder.made > decoded and not full_requests and not Car.fingers and not Car.touches,
          (full_requests, Car.fingers, Car.touches))
    check("new touches work once the overlay closes", tap(), Car.touches)


def cameraauto():
    camera_tile()
    Car.menu(6); place(4); advance(3000)
    check("SysUI already returned to full view", Car.stream and not full_requests, full_requests)
    place(3); advance(1500)
    check("the earlier camera does not undo a later Home action", not full_requests, full_requests)


def camerasilentlayout():
    global layout
    camera_live()
    Car.menu(0); advance(8500)     # the normal layout polling timer has expired
    layout = (8, 320, 748, 576, 8, 499, 3)    # SysUI sends no widget signals
    advance(500)
    check("no layout action while the camera owns the screen", not full_requests and props["layoutState"] == 4)
    Car.menu(6); advance(3000)
    check("a fresh layout read discovers the tile and requests full view once",
          len(full_requests) == 1 and props["layoutState"] == 3 and full_requests[0]["layout"] == 3,
          (full_requests, props))
    layout = (10, 56, 748, 856, 10, 56, 4)
    advance(1000)
    check("an unsignalled SysUI grant is drawn at full size without another request",
          len(full_requests) == 1 and props["layoutState"] == 4 and drawn.get("at") == place_of(10, 56, 748, 856),
          (full_requests, drawn.get("at")))


def camerachanging():
    camera_tile()
    emit("notifyWillSetWidgetState()"); Car.menu(6); advance(2200)
    check("no full request in the middle of an HMI transaction", Car.stream and not full_requests, full_requests)
    emit("notifyDidSetWidgetState()"); advance(600)
    check("the settled tile gets a single request", len(full_requests) == 1, full_requests)


def camerasecond():
    camera_tile()
    Car.menu(6); advance(2500)
    check("first interruption gets one request", len(full_requests) == 1, full_requests)
    place(4); advance(1000)
    Car.menu(0); place(3); advance(2000)
    check("no request during the second camera session", len(full_requests) == 1, full_requests)
    Car.menu(6); advance(3000)
    check("the second interruption gets its own request", len(full_requests) == 2, full_requests)


def cameranoframe():
    camera_tile()
    decoded = Decoder.made
    Car.paused = True
    Car.menu(6); advance(6500)
    check("stream flag alone cannot expand a stale picture",
          Car.stream and Decoder.made == decoded and not full_requests, (Car.stream, full_requests))
    Car.paused = False
    advance(2000)
    check("a late picture after the return window leaves the tile alone",
          Decoder.made > decoded and not full_requests, full_requests)


def camerahome():
    camera_tile()
    Car.menu(6); advance(4000)
    check("Home before the camera keeps the resumed picture in its tile",
          Car.stream and Car.says == [3, 3] and not full_requests, (Car.says, full_requests, Car.get(Car.STATUS), Car.stream, props))


def camerahomedismiss():
    # Home is handled by SysUI. The app sees only the camera/menu and widget
    # notifications, whose order relative to the first picture is not fixed.
    camera_live()
    Car.menu(0); advance(1100)
    decoded = Decoder.made
    if STORY == "camerahomelate":
        emit("notifyWillSetWidgetState()")
        Car.menu(6); advance(100)
        emit("notifyDidSetWidgetState()")   # old full layout still reported
        advance(1240)
        check("fresh picture precedes the Home tile", Decoder.made > decoded and
              props["layoutState"] == 4 and not full_requests, full_requests)
        place(3)
    else:
        if STORY == "camerahomebounce":
            place(3); place(4)              # temporary full layout under the camera
        elif STORY == "camerahomereopen":
            place(2); press(2, 0)          # QML onShownChanged
            advance(150)
        place(3)
        if STORY in ("camerahomereopen", "camerahometap"):
            advance(400); emit("fullScreenAsked()")    # QML opening timer or tile tap
            advance(100)
            if STORY == "camerahomereopen": press(2, 1)
        advance(550)
        check("Home does not cover the camera or restart its suspended stream",
              not full_requests and not Car.stream and
              (Car.get(Car.STATUS) == 0 if STORY == "camerahomereopen" else props["lent"] == 1),
              (full_requests, Car.get(Car.STATUS), Car.stream, props))
        Car.menu(6)
    advance(2000)
    check("Home dismissing the camera restores once after a fresh picture",
          len(full_requests) == 1 and full_requests[0]["layout"] == 3 and full_requests[0]["status"] == 6
          and full_requests[0]["phone"] and full_requests[0]["stream"] and full_requests[0]["decoded"] > decoded,
          full_requests)
    place(4); advance(900)
    check("the grant restores the full view and touch input",
          drawn.get("at") == place_of(10, 56, 748, 856) and tap() and len(full_requests) == 1,
          (drawn.get("at"), full_requests))


camerahomelate = camerahomebounce = camerahomereopen = camerahometap = camerahomedismiss


def camerahomeafter():
    camera_live()
    Car.menu(0); advance(1100); Car.menu(6); advance(2200)
    check("camera has closed and full playback has settled", Car.stream and not full_requests)
    place(3); advance(2000)
    check("a subsequent normal Home stays in the tile", props["layoutState"] == 3 and not full_requests,
          full_requests)
    emit("fullScreenAsked()")
    check("a later deliberate tile tap can still open full view",
          len(full_requests) == 1 and full_requests[0]["layout"] == 3, full_requests)


def cameraunplug():
    camera_tile()
    Car.unplug(); advance(1200); Car.menu(6); advance(1200)
    check("unplug cancels recovery", props["car"] == 1 and not full_requests, (props, full_requests))
    Car.connect(); advance(4000)
    check("no pending expansion follows the next connection", Car.phone() and not full_requests, full_requests)


def camerastop():
    camera_tile()
    if STORY == "cameraclosed": place(2)
    else: press(2, 0)
    advance(1000); Car.menu(6); advance(3000)
    check("stopped or closed view stays inactive after camera release",
          props["live"] == 0 and not Car.stream and not full_requests, (props, full_requests))


cameraclosed = camerastop


def cameracall():
    camera_tile()
    status = {"cameracall": 1, "camerapopup": 5, "cameraoff": 4, "cameranative": 3}[STORY]
    Car.menu(status); advance(1500)
    if status == 3:
        check("return via factory CarPlay resumes once after a fresh picture",
              Car.says == [3, 6, 3] and len(full_requests) == 1 and Car.stream and props["lent"] == 2,
              (Car.says, full_requests, props))
        return
    check("intervening menu is left alone", props["lent"] == 1 and Car.get(Car.STATUS) == 3 and not Car.stream and Car.says == [3]
          and not full_requests, (Car.says, full_requests, Car.get(Car.STATUS), Car.stream, props))
    Car.menu(6); advance(4000)
    check("a later normal screen cannot revive the old camera request", not full_requests, full_requests)


camerapopup = cameraoff = cameranative = cameracall


def cameraread():
    camera_live()
    Car.status_unavailable = True
    advance(200); place(3); advance(600)
    Car.status_unavailable = False
    advance(3500)
    check("an unreadable status is not evidence of camera status zero",
          Car.status_failures > 0 and Car.get(Car.STATUS) == 6 and not full_requests,
          (Car.status_failures, full_requests))


def menu():
    connected()
    w32(Car.QUEUE + 8, 4, 0, 0); soon_done.append((now + 40, lambda: w32(Car.QUEUE + 8, 8, 0, 2))); soon_done.append((now + 90, lambda: w32(Car.QUEUE + 8, 0, 0, 0)))
    live(); advance(1000)
    for name, first, wait in (("the reversing camera", 0, 5000), ("a call", 1, 3000), ("a message over the picture", 5, 2000)):
        n = len(Car.says); Car.menu(first); advance(wait)
        check(name + ": nothing is said, only \"CarPlay\" is noted", len(Car.says) == n and Car.get(Car.STATUS) == (5 if first == 5 else 3), (Car.says, Car.get(Car.STATUS)))
        Car.menu(6); given = len(Decoder.given); advance(4000)
        check("and after it the picture comes back", Car.says[n:] == [3] and len(Decoder.given) > given + 60 and Decoder.given[-1] in Car.sent[-3:], (Car.says[n:], len(Decoder.given) - given))
    Car.car_takes(0); advance(1500)
    check("the phone gives the screen back: the page is there again", props["live"] == 0 and Car.says[-1] == 3 and Decoder.freed == 4, (props, Car.says, Decoder.freed))
    advance(5000); check("and it stays", props["live"] == 0 and not Car.stream)
    live(); Car.menu(3); place(2); advance(1500)
    check("the unit's own CarPlay view comes: nothing is said against it", Car.says[-1] == 3 and Car.get(Car.STATUS) == 3 and Car.stream, Car.says)
    check("the menu was never asked to switch", not Car.asked_menu)


def jam():
    Car.plays = False
    connected(first_size=False); live((10, 56 + 188, 748, 480)); advance(30000)
    check("a player that does not read does not hold up the picture", len(Decoder.given) > 850 and Decoder.given == Car.sent[:len(Decoder.given)] and Car.lost < 3, (len(Decoder.given), len(Car.sent), Car.lost))
    check("said once", the_log().count("the ring is emptied") == 1)


def silent():
    Car.answers = False
    connected(); press(2, 1)
    check("DiPO.exe does not answer", until(lambda: props["live"] == -2, 8000), props)
    check("the screen's owner is as before, and the queue is free", Car.get(Car.SCREEN + 0x1C) == 0 and u32(Car.QUEUE + 16) == 0)
    advance(5000); check("it is not tried again by itself", the_log().count("asking the phone") == 1)


def nothing():
    Car.phone_sends = False
    connected(); press(2, 1)
    check("the phone sends nothing: three tries, then it is said", until(lambda: props["live"] == -3, 60000) and Car.says == [3, 6] * 3, (props, Car.says))
    check("no decoder was asked for", Decoder.comp == 0)


def menu_resources(active):
    names = ("event EVHANDLER_EVNAME_7", "mutex UI_FUNCDB_QUEUE_SYNC_FUNCTION_07",
             "event UI_FUNCDB_SERVER_FUNCWAIT_07", "UI_FUNCDB_QUEUE_FUNCTION_07")
    counts = [list(files.values()).count(n) for n in names] + [Car.views]
    check("one live menu queue" if active else "menu handles and view released",
          counts == ([1, 1, 1, 0, 1] if active else [0] * 5), counts)


def menubad():
    connected()
    if STORY == "menubad": w32(Car.QUEUE + 4, 1)
    if STORY == "menumissing": del Car.shared["UI_FUNCDB_QUEUE_FUNCTION_07"]
    press(2, 1); advance(4000)
    check("failed setup sends no menu request", not Car.says and props["live"] < 0, props)
    if STORY == "menuevent": check("event creation failed", getattr(Car, "event_failed", False))
    menu_resources(False)
    Car.shared["UI_FUNCDB_QUEUE_FUNCTION_07"] = Car.QUEUE
    w32(Car.QUEUE + 4, 0x10400)
    live()
    menu_resources(True)


menumissing = menuevent = menubad


def gone():
    connected(); live(); menu_resources(True)
    Car.lives = False; running.remove("DiPO.exe"); advance(3000)
    check("DiPO.exe ends", now_is("car", "live") == (0, 0) and Decoder.freed == 1, props)
    menu_resources(False)
    Car.lives = True; running.insert(2, "DiPO.exe"); Car.stop(); Car.begin(); Car.connect()
    check("and is found again", until(lambda: props["car"] == 2 and props["size"] == 0, 5000), props)
    live((10, 244, 748, 480))
    menu_resources(True)


def stale():
    connected(); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    check("the unit's own CarPlay view has the picture", Car.stream and Car.asked_menu)
    n = len(Car.says); press(2, 1)
    check("the menu never said that it is gone: the picture is asked for anew, as it has no beginning", until(lambda: props["live"] == 2, 40000) and Car.says[n:] == [3, 6, 3], (props, Car.says))


def back():
    start(); Car.put(Car.CLIENT + 0x160, *Car.OURS); Car.connect(); advance(700); place(4); advance(500)
    check("the app ended meanwhile, and the iPhone has the full size", now_is("car", "size") == (2, 2), props)
    live()
    check("the menu does not switch to the unit's own CarPlay", len(Car.asked_phone) == 1 and not Car.asked_menu)


def busy():
    connected(); Car.slow = 9000; press(2, 1)
    check("DiPO.exe has something else to do for nine seconds", until(lambda: props["live"] == -2, 8000), props)
    advance(9000); Car.menu(2); advance(3000)
    check("late as it is, it does not ask the phone any more, and the unit's own CarPlay does not come up", not Car.asked_phone and not Car.asked_menu and Car.get(Car.SCREEN + 0x1C) == 0, (Car.asked_phone, Car.says))
    Car.busy = now + 9000; press(2, 1)
    check("nor when it does not even take the call", until(lambda: props["live"] == -2, 8000), props)
    advance(9000); Car.menu(6); advance(3000); check("again nothing comes up", not Car.asked_phone and not Car.asked_menu)
    live()


def exit_sizes():
    connected(); live()
    settings = Car.CLIENT + 0x160
    replacement = Car.TOLD + 0x100
    if STORY == "exitreplaced":
        Car.put(replacement + 0x18, *Car.OURS[:4])
        Car.put(Car.CLIENT + 0x2C, replacement)
        Car.put(Car.CLIENT + 0x260, *Car.OURS)
        Car.put(Car.CLIENT + 0x3C, Car.CLIENT + 0x200)
    elif STORY == "exitunknown":
        Car.put(Car.TOLD + 0x18, 123, 456)
    elif STORY == "exitsettings":
        Car.put(settings, 123, 456)
    elif STORY == "exitunreadable":
        Car.size_unavailable, Car.failed_reads = True, 0
    else:
        Car.put(Car.TOLD + 0x18, *Car.UNIT[:4])
        Car.put(settings, *Car.UNIT)
    old_next, old_settings = told(), picture_size()
    Car.written.clear()
    end_it()
    check("shutdown completed", "exit 0" in the_log() and gui not in threads)
    if STORY == "exitunreadable":
        check("size read actually failed", Car.failed_reads > 0)
    if STORY != "exitsettings":
        check("leave unknown, unreadable or stock phone records untouched",
              told() == old_next and not any(Car.TOLD <= a < Car.TOLD + 0x28 for a, _ in Car.written), Car.written)
    else:
        check("valid phone size restored independently", told() == Car.UNIT[:4])
    if STORY == "exitreplaced":
        check("no writes to replacement records",
              not any(replacement <= a < replacement + 0x28 or a == Car.CLIENT + 0x260 for a, _ in Car.written), Car.written)
    if STORY in ("exitsettings", "exitstock", "exitreplaced"):
        check("leave unexpected or stock settings untouched",
              picture_size() == old_settings and not any(a == settings for a, _ in Car.written), Car.written)
    else:
        check("valid settings restored independently", picture_size() == Car.UNIT)


exitreplaced = exitunknown = exitsettings = exitunreadable = exitstock = exit_sizes


def leave():
    connected(); live(); menu_resources(True)
    timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)
    check("the page is ended: the next iPhone gets the car's own size", picture_size() == Car.UNIT and told() == Car.UNIT[:4], (picture_size(), told()))
    check("and the program does end", "exit 0" in the_log() and gui not in threads)
    menu_resources(False)
    check("no mark is left", not os.path.exists(real(HOME + "data\\full-try")))


def own():
    connected(); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(3000)
    check("the unit's own CarPlay view asks for the large picture: its player gets none of it", Car.stream and len(Car.sent) > 50 and Car.played == 0 and Car.player == "waits", (len(Car.sent), Car.played, Car.player))


# Adapted from alew3 #15–17 and the fresh-tile tests for Northline 0.4.2 (2026-12-28).
def told_the_cars(): return told() == Car.UNIT[:4]


def ownpage(tile=2):
    """the car's own CarPlay is opened from the home screen, and the app goes on running behind it"""
    connected(); live(); advance(2000); Car.menu(Car.OTHER); place(tile); advance(1500)
    check("the home screen: the full size stays", told() == Car.OURS[:4], told())
    Car.menu(3); advance(300)
    check("the car's own CarPlay is opened: iPhones get its size at once, even if the app is ended now", told_the_cars(), told())
    advance(1000); check("and that is kept for the next start", os.path.exists(real(HOME + "data\\theirs")) and not os.path.exists(real(HOME + "data\\full-try")))
    Car.unplug(); advance(1500); Car.menu(Car.OTHER); advance(1500); Car.connect(); advance(2000)
    check("the iPhone is unplugged and connected again: it has the car's size, touches with it", Car.size == Car.UNIT[:2] and picture_size() == Car.UNIT and told_the_cars(), (Car.size, picture_size(), told()))
    n, played = len(Car.sent), Car.played; Car.menu(3); advance(4000)
    check("and the car's own CarPlay shows it", Car.stream and len(Car.sent) - n > 50 and Car.played - played > 50 and Car.player in ("waits", "reads"), (Car.stream, len(Car.sent) - n, Car.played - played, Car.player))
    Car.menu(Car.OTHER); place(4); advance(1000)
    check("this app is in full view again: the next iPhone gets the full size", now_is("size") == (1,) and told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), (props, told()))
    Car.unplug(); advance(1500); Car.connect()
    check("and is shown in full", until(lambda: props["pictureHeight"] == 856, 9000) and Car.size == (748, 856) and picture_size() == Car.OURS, (props, Car.size))
    Car.menu(3); place(tile); advance(1500); end_it()
    check("the car's own CarPlay is opened again, and the app ends: its size is there", picture_size() == Car.UNIT and told_the_cars(), (picture_size(), told()))


def owntile():
    """the same with the app's tile, which is still open behind it"""
    ownpage(3)


def ownopen():
    """after the car's own CarPlay the iPhone is unplugged, this app is opened, and only then the iPhone is plugged in again. The app's page waits for that in its tile, and goes to full view by itself"""
    def opened(): place(3); advance(600); press(2, 1); advance(600)
    def shown(name):
        Car.connect(); until(lambda: props["car"] == 2, 5000); advance(400); place(4); press(2, 1)
        check(name, until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 9000) and Car.size == (748, 856) and picture_size() == Car.OURS, (props, Car.size, picture_size()))
    put(HOME + "data\\theirs"); start(); advance(1500); opened()
    check("opened with nothing plugged in: this app is the page that was used last", not os.path.exists(real(HOME + "data\\theirs")))
    shown("the iPhone that comes then has the full size"); advance(2000)
    Car.menu(Car.OTHER); place(3); advance(1500); Car.menu(3); advance(500); check("the car's own CarPlay is opened with the tile behind it: iPhones get its size", told_the_cars(), told())
    Car.unplug(); advance(1500); Car.menu(Car.OTHER); advance(2000); check("on the home screen again, the tile that had stayed open does not count", told_the_cars(), told())
    Car.menu(3); advance(500); place(2); advance(600); opened(); check("nor does one that is opened while the menu still says that the car's own CarPlay is there", told_the_cars(), told())
    Car.menu(Car.OTHER); advance(600); check("but as soon as it says something else", told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), told())
    shown("and so has the next one")


def ownstale():
    """the menu's last word was "CarPlay" already: it says it again, and DiPO.exe passes over it"""
    connected(); Car.menu(3); advance(1500); place(2); Car.menu(3); advance(500)
    check("full view is left, and the menu's word for it may still come", told() == Car.OURS[:4], told())
    advance(1000); check("none has come, so it is the car's own CarPlay: iPhones get its size", told_the_cars(), told())
    place(4); advance(1000); check("in full view again: ours", told() == Car.OURS[:4], told())
    place(2); advance(300); Car.menu(Car.OTHER); advance(4000)
    check("the home screen, whose word comes a moment later: the full size stays", told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), told())


def ownlast(transient=False):
    """the app was behind the car's own CarPlay when the unit was turned off, and is started again there"""
    def behind(): global layout; layout = (0, 0, 0, 0, 0, 0, 2)
    put(HOME + "data\\theirs"); start(before=(lambda: None) if transient else behind)
    if transient: place(2)
    Car.connect(); advance(2000); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(4000)
    check("the first iPhone has the car's size, and the car's own CarPlay shows it", Car.size == Car.UNIT[:2] and told_the_cars() and Car.played > 50, (Car.size, told(), Car.played))
    Car.menu(Car.OTHER); place(4); advance(1000)
    check("in full view the next one gets the full size", told() == Car.OURS[:4] and picture_size() == Car.UNIT and not os.path.exists(real(HOME + "data\\theirs")), (told(), picture_size()))


def ownturn(tile=2):
    """to the car's own CarPlay and back, and the iPhone is not unplugged: it has the full size all the time"""
    connected(); live(); advance(1000)
    for word in (Car.OTHER, 3):                                                # what the menu says as this app is opened again. 3: nothing new
        Car.menu(Car.OTHER); place(tile); advance(1500); Car.menu(3); advance(3000)
        check("the car's own CarPlay is open, and its player gets none of the large pictures", told_the_cars() and Car.played == 0 and Car.player != "failed", (told(), Car.played, Car.player))
        if word != 3: Car.menu(word)
        place(4); press(2, 1); drawn.pop("at", None)
        check("back in this app: the whole picture", until(lambda: "at" in drawn and props["live"] == 2, 40000) and drawn["at"] == place_of(10, 56, 748, 856) and drawn.get("part", (1, 1)) == (1, 1), (drawn.get("at"), props))
        advance(1000); check("touches land where the finger is, and the next iPhone gets the full size too", tap() and picture_size() == Car.OURS and told() == Car.OURS[:4], (picture_size(), told()))


def ownback():
    """from the car's own CarPlay to this app and straight back, with an iPhone that has the car's size. The menu says "CarPlay" all the time."""
    def shows(what, high=480, limit=5000):
        began = now
        press(2, 1)
        visible = until(lambda: props["live"] == 2, limit)
        check(what, visible and props["pictureHeight"] == high, (now - began, props))
        print("Time to picture (simulated ms)", what, now - began)
    def who(): return props["live"], Car.stream, Car.get(Car.SCREEN + 0x1C)
    def its_page_has_it(live=0): n = Car.played; advance(3000); return who() == (live, True, 3) and Car.played > n + 60
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    check("the car's own CarPlay shows the iPhone", who() == (0, True, 3) and Car.played > 30, (who(), Car.played))
    shows("now this app does"); place(2); Car.menu(3)
    check("back to the car's own: that one has the picture at once", its_page_has_it(), who())
    place(4); shows("this app once more", limit=2500); Car.menu(3); place(2)
    check("the same if the menu is quicker than the page", its_page_has_it(), who())
    place(4); shows("and once more", limit=2500); place(3); Car.menu(3)
    check("and with the app's tile still open", its_page_has_it(2), who())
    place(4); shows("and again"); place(2); Car.menu(Car.OTHER); advance(1500)
    check("to another page: the car has its screen back", who() in ((0, False, 0), (0, False, 1)), who())
    place(4); advance(1000); Car.unplug(); advance(1500); Car.connect(); advance(1500); Car.menu(3); advance(500); shows("an iPhone with the full size", 856)
    place(2); Car.menu(3); advance(1500); check("that page could not show it, so the phone does not go on with it", who() in ((0, False, 0), (0, False, 1)), who())


def ownrace():
    """the same tap closes this page and opens the car's own CarPlay: the menu's word for that one comes at any moment around it."""
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000); lost = []
    for ms in range(94, 118):                                                  # this page is gone at 100
        Car.menu(Car.OTHER); place(4); advance(300); press(2, 1); shown = until(lambda: props["live"] == 2, 9000)
        soon_done.append((now + ms, lambda: Car.menu(3))); place(2); n = Car.played; advance(3000)
        if not (shown and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and Car.played > n + 60): lost.append((ms, shown, Car.stream, Car.get(Car.SCREEN + 0x1C)))
    check("whenever it comes, the car's own CarPlay has the picture", not lost, lost)


def ownend():
    """the car ends the app as it opens its own CarPlay, and the menu's word was "CarPlay" all along."""
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    press(2, 1); check("the app shows it", until(lambda: props["live"] == 2, 40000), props)
    Car.menu(3); end_it(); check("the program has ended", "exit 0" in the_log() and gui not in threads)
    n = Car.played; advance(3000)
    check("the car's own CarPlay has the picture", Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and Car.played > n + 60, (Car.stream, Car.get(Car.SCREEN + 0x1C), Car.played - n))


def guard_return():
    def behind():
        global layout
        layout = (0, 0, 0, 0, 0, 0, 2)
    put(HOME + "data\\theirs"); start(before=behind); Car.menu(Car.OTHER); place(4); advance(1200)
    check("full size is requested after deliberately reopening", picture_size() == Car.OURS, picture_size())
    check("a fresh resize is protected for the first minute", os.path.exists(real(HOME + "data\\full-try")))


def guard_interrupted():
    put(HOME + "data\\theirs"); put(HOME + "data\\full-try"); start(); place(4); advance(1200)
    check("an interrupted resize requires manual retry", picture_size() == Car.UNIT, picture_size())
    press(1, 1); advance(1000)
    check("explicit retry claims full size and clears factory preference",
          picture_size() == Car.OURS and not os.path.exists(real(HOME + "data\\theirs")), picture_size())


def ownlasttile():
    """The first #15 startup sequence briefly showed a tile without a preview request."""
    ownlast(transient=True)


# A closed page can stay resident. Test the next display size separately
# from the persistent choice made by opening Volvo's CarPlay page.
def awayclose():
    connected(); live(); advance(800)
    if STORY == "awayunplug":
        Car.unplug(); advance(1800)
        check("unplug alone keeps the open page full", picture_size() == Car.OURS)
    Car.menu(Car.OTHER); place(2); press(2, 0); advance(1600)
    if STORY != "awayunplug":
        check("no change while connected", told() == Car.OURS[:4], told())
        Car.unplug()
    advance(1800)
    check("idle factory layout", told_the_cars() and picture_size() == Car.UNIT, (told(), picture_size()))
    check("no persistent factory choice from closing", not os.path.exists(real(HOME + "data\\theirs")))
    if STORY == "awayreopen":
        place(3); press(2, 1); advance(900)
        check("reopening the preview prepares fullscreen", picture_size() == Car.OURS and told() == Car.OURS[:4])
        place(2); press(2, 0); advance(1500)
        check("closing it again keeps the preference temporary", not os.path.exists(real(HOME + "data\\theirs")))
        place(4); advance(900); Car.connect(); advance(1500)
        check("the next connection fills Northline", Car.size == Car.OURS[:2], Car.size)
        return
    Car.connect(); advance(1200)
    check("factory view receives its own dimensions", Car.size == Car.UNIT[:2], Car.size)
    before = Car.played; Car.menu(3); advance(3200)
    check("the factory player draws", Car.played > before + 50, Car.played - before)
    check("opening that page explicitly saves the choice", os.path.exists(real(HOME + "data\\theirs")))
    Car.menu(Car.OTHER); place(4); advance(1200)
    check("Northline can be selected again", told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), told())


awayunplug = awayreopen = awayclose


def awaybrief():
    connected(); live(); Car.menu(Car.OTHER); Car.unplug(); place(2); press(2, 0); advance(500)
    check("brief hide does not reset size", picture_size() == Car.OURS)
    place(4); advance(1600)
    check("a cancelled timeout stays cancelled", picture_size() == Car.OURS)


def awaytile():
    connected(); live(); Car.menu(Car.OTHER); place(3); Car.unplug(); advance(2500)
    check("visible preview still prepares full view", told() == Car.OURS[:4], told())


def awayboot():
    start(); place(2); advance(4000); Car.connect()
    check("no previous phone, no idle fallback", Car.size == Car.OURS[:2], Car.size)


def awayguard():
    put(HOME + "data\\full-try"); start(); place(4); advance(1000)
    Car.connect(); advance(1600); Car.menu(Car.OTHER); place(2); Car.unplug(); advance(2300)
    place(4); advance(1200)
    check("idle handling cannot override interrupted startup", picture_size() == Car.UNIT)
    check("idle handling never persisted a factory choice", not os.path.exists(real(HOME + "data\\theirs")))
    press(1, 1); advance(1200)
    check("manual retry still works", picture_size() == Car.OURS)


def awaycancel():
    connected(); live(); Car.menu(Car.OTHER); place(2); press(2, 0); advance(1700)
    Car.unplug(); advance(600); Car.connect(); advance(1800)
    check("prompt reconnect cancels the fallback", Car.size == Car.OURS[:2] and told() == Car.OURS[:4], told())
    Car.unplug(); advance(650); Car.menu(1); advance(1600)
    Car.menu(Car.OTHER); advance(650)
    check("time under a call does not count toward the delay", picture_size() == Car.OURS)
    advance(1100)
    check("fresh idle period restores factory size", picture_size() == Car.UNIT)


def awaycover():
    connected(); live(); Car.menu(0); advance(400); place(2); Car.unplug(); advance(2000)
    for event in (0, 1, 5, 4):
        Car.menu(event); advance(1800)
        check("system overlay does not select a size", picture_size() == Car.OURS and not full_requests, (event, picture_size()))
    Car.menu(Car.OTHER); advance(1800)
    check("idle fallback after dismissal", picture_size() == Car.UNIT, picture_size())


def ownpreview():
    """QML can request a preview 500 ms after startup, then hide before connection."""
    put(HOME + "data\\theirs"); start(); press(2, 1); advance(900)
    check("the open preview prepares full size", picture_size() == Car.OURS, picture_size())
    place(2); press(2, 0)
    check("closing the unused preview restores the factory selection", os.path.exists(real(HOME + "data\\theirs")) and picture_size() == Car.UNIT, picture_size())
    Car.connect(); advance(1500)
    check("the next connection has the factory size", Car.size == Car.UNIT[:2], Car.size)


def owncancel():
    """The tile stays open after a cancelled closing swipe."""
    global layout
    put(HOME + "data\\theirs"); start(); press(2, 1); advance(900)
    previous = layout
    layout = (0, 0, 0, 0, 0, 0, 2)
    emit("notifyWillSetWidgetState()"); advance(100)
    layout = previous
    emit("notifyDidSetWidgetState()"); advance(800)
    check("cancelled close keeps the open preview", picture_size() == Car.OURS, picture_size())


def ownquick(delay=200):
    """Switch back before the first new header, during refresh or just after it."""
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    press(2, 1)
    check("the first handoff completes", until(lambda: props["live"] == 2, 5000), props)
    place(2); Car.menu(3); advance(3000)
    place(4); press(2, 1); advance(delay); place(2); Car.menu(3); advance(3000)
    n = Car.played; advance(1500)
    check("the factory player still draws after a rapid return", Car.stream and Car.played - n > 15, (delay, Car.played - n))


def ownquickgap(): ownquick(650)
def ownquicklate(): ownquick(1250)


def owninterrupt(view=1):
    """The factory player is active when Northline reopens. Interrupt before keyframe recovery."""
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    press(2, 1)
    check("the first handoff completes", until(lambda: props["live"] == 2, 5000), props)
    place(2); Car.menu(3); advance(3000)
    place(4); press(2, 1); advance(300); Car.menu(view); advance(200)
    n = len(Car.asked_phone)
    advance(2500)
    check("the system keeps control without a retry", len(Car.asked_phone) == n and props["live"] != 2 and Car.get(Car.SCREEN + 0x1C) == (2 if view == 1 else 1), (props, Car.asked_phone))


def owncall(): owninterrupt(4)


def faster():
    connected(); signal = Car.signal

    def first():
        Car.signal = signal
        if Car.player == "waits": Car.player = "reads"; soon_done.append((now + .5, Car.play))
        else: signal()
    Car.signal = first; live(); advance(5000)
    check("the unit's player is faster once and fails: the picture stays all the same", Car.player == "failed" and drawn["n"] > 100 and Car.lost == 0, (Car.player, drawn, Car.lost))


def tap(x=300, y=400, told=True):
    Car.touches.clear(); Car.touch(1, (x, y), (x, y)); advance(3)
    if told: press(3, y * 1024 + x)
    advance(700); return Car.touches == [(1, x - 10, y - 56), (0, x - 10, y - 56)]


# Northline 0.4.6. Inject one unavailable part of the IPI touch path at a time.
class TouchFault:
    kind = ""
    attempts = 0


def touchslow():
    TouchFault.kind = "slow"
    connected()
    press(2, 1)
    advance(500)
    check("the touch check is pending", props["live"] == 1 and TouchFault.attempts == 1)
    if STORY == "touchhide":
        place(2); press(2, 0)
    advance(4000)
    check("late success cannot start video after a timeout or dismissal",
          props["live"] == (0 if STORY == "touchhide" else -6) and not Car.says and not Decoder.made,
          (props["live"], Car.says, Decoder.made))
    check("the pending input check does not flood the log", the_log().count("the iPhone's first word has come") <= 1)
    place(4); press(2, 1)
    check("a new request uses the completed check", until(lambda: props["live"] == 2, 5000))
    advance(500)
    check("a fresh tap works", tap() and TouchFault.attempts == 1, Car.touches)


touchhide = touchslow


def touchmissing():
    TouchFault.kind = {"touchdll": "dll", "touchobject": "object"}.get(STORY, "missing")
    connected()
    press(2, 1)
    advance(3500)
    check("unavailable touch is reported before taking the screen",
          props["live"] == -6 and not Car.says and not Decoder.made, (props["live"], Car.says, Decoder.made))
    check("no retries in the background", TouchFault.attempts == 1, TouchFault.attempts)
    if STORY == "touchcancel":
        place(2); press(2, 0); advance(500)
        TouchFault.kind = ""
        advance(2000)
        check("hidden app stays idle", not Car.says and not Car.fingers and not Decoder.made)
        place(4)
    else:
        press(2, 1); advance(1200)
        check("one failed retry", props["live"] == -6 and TouchFault.attempts == 2 and not Car.says)
        TouchFault.kind = ""
    press(2, 1)
    check("retry opens a working session", until(lambda: props["live"] == 2, 5000), props["live"])
    advance(500)
    check("a new tap after recovery arrives once", tap() and len(Car.fingers) == 1, Car.touches)


touchcancel = touchdll = touchobject = touchmissing


# Northline 0.4.7. A page press and its platform samples can arrive in either order.
def presslate():
    global now
    connected(); live(); advance(320)
    if STORY in ("presswrap", "pressreuse"):
        now = (int(now) // 65536 + 1) * 65536 - 504
        advance(300)
    old = (300, 400) if STORY == "pressolder" else (525, 230)
    Car.touch(7 if STORY == "pressreuse" else 9, old, old)
    advance(42 if STORY == "pressnear" else 200)
    check("unclaimed tap stays with Sensus", not Car.fingers and not Car.touches)
    target = (300, 400)
    if STORY == "pressbefore":
        Car.touch(7, target, target)
        advance(36)
    press(3, 400 * 1024 + 300)
    if STORY == "presshide":
        place(2); advance(500)
    if STORY == "presscamera":
        Car.menu(0); advance(200)
    advance(16)
    if STORY != "pressbefore":
        check("no older tap has been replayed", not Car.fingers and not Car.touches, (Car.fingers, Car.touches))
        if STORY != "presslost": Car.touch(7, target, target)
    advance(650)
    if STORY in ("presshide", "presslost", "presscamera", "pressreuse"):
        check("a canceled, ambiguous or missing tap delivers nothing", not Car.fingers and not Car.touches, (Car.fingers, Car.touches))
    else:
        check("only the intended finger reaches CarPlay",
              Car.fingers == [7] and Car.touches == [(1, 290, 344), (0, 290, 344)], (Car.fingers, Car.touches))
    if STORY in ("presslost", "pressreuse"):
        check("a later valid tap works", tap(), Car.touches)


pressreuse = pressnear = pressolder = pressbefore = presswrap = presshide = presslost = presscamera = presslate


def pressrapid():
    connected(); live(); advance(300)
    for x in (150, 630, 150):
        press(3, 320 * 1024 + x); advance(12)
        Car.touch(1, (x, 320), (x, 320)); advance(50)
    check("three rapid taps land separately", Car.fingers == [1, 1, 1] and
          Car.touches == [(d, x - 10, 264) for x in (150, 630, 150) for d in (1, 0)], Car.touches)


def firsttap():
    """Press above the old 480p area as soon as the page reports live video."""
    connected()
    press(2, 1)
    start_at = now
    while props["live"] != 2 and now - start_at < 5000:
        advance(1)
    rects = [struct.unpack_from("<4I", Car.mem, a) for a in (Car.INPUT + 0xC, Car.THREAD + 0xF0)]
    check("first image drawn in fullscreen", drawn.get("at") == place_of(10, 56, 748, 856), drawn)
    check("fullscreen input is ready on the first live tick",
          props["live"] == 2 and rects == [(10, 56, 748, 856)] * 2, rects)
    check("first tap arrives once at the right coordinates",
          tap(320, 180) and Car.fingers == [1], (Car.fingers, Car.touches))


def firstcamera():
    """A system view can take over between first decode and the next menu check."""
    connected()
    press(2, 1)
    start_at = now
    while not Decoder.made and now - start_at < 5000:
        advance(1)
    check("decoded before the first live tick", Decoder.made == 1 and props["live"] == 1, props)
    before = len(Car.written)
    Car.menu(0 if STORY == "firstcamera" else 1)
    advance(300)
    check("system view keeps control", props["lent"] == 1 and not Car.stream and not full_requests, props)
    areas = (Car.INPUT + 0xC, Car.THREAD + 0xF0, Car.INPUT + 0x38)
    writes = [(a, n) for a, n in Car.written[before:] if a in areas]
    check("only disable touches, leaving both rectangles alone",
          writes == [(Car.INPUT + 0x38, 4)] and Car.get(Car.INPUT + 0x38) == 0, writes)
    check("tap stays with the system view", not tap(320, 180) and not Car.fingers and not Car.touches)


firstcall = firstcamera


def clock():
    global now
    connected(); live(); got = []
    for wait in (1, 30000, 34000, 40000, 66000, 100, 20000, 131000): now += wait; advance(300); got.append(tap())      # skipped, not run through
    check("taps arrive at any time, though the unit's touch times begin anew every 65.5 seconds", all(got), got)
    place(3); advance(1500); place(4); until(lambda: props["live"] == 2, 5000); advance(100); check("and after the home screen", tap())
    Car.unplug(); advance(1500); Car.connect(); advance(1500); press(2, 1); until(lambda: props["live"] == 2, 5000); check("and after the iPhone was unplugged", tap())


# Inspired by nis057489 Core oldtouches and otherleft. Count only sample data.
def idlelist():
    Car.reads = []
    connected(); live(); advance(500)
    Car.touch(7, *[(5, y) for y in range(70)])
    advance(3000)
    check("full history retained", Car.get(Car.THREAD + 0x10C) == Car.LIST + 1200)
    Car.reads.clear(); advance(1000)
    print("       history bytes in one idle second", sum(Car.reads), "reads", len(Car.reads))
    check("one small sample per idle poll", 110 <= len(Car.reads) <= 130 and max(Car.reads) <= 20)
    check("nothing replayed", not Car.fingers)
    if STORY == "idlechange":
        # Replacement at the same length, including preceding data needed
        # for the factory timestamp check. Do not trust the old contents.
        Car.touch(4, (225, 335), (225, 335)); advance(20)
        press(3, 335 * 1024 + 225); advance(300)
        check("short tap after idle", Car.fingers == [4] and Car.touches == [(1, 215, 279), (0, 215, 279)], Car.touches)
    else:
        way = [(500 - 10 * i, 500) for i in range(30)]
        Car.touch(4, *way); advance(700)
        check("full history still sees an unannounced swipe from its first point",
              Car.touches == [(int(i < 29), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    check("ordinary tap afterwards", tap())


idlechange = idlelist


def idlecamerahome():
    Car.reads = []
    camera_live()
    Car.touch(7, *[(5, 10)] * 65); advance(2600)
    Car.menu(0); advance(1100); place(3)
    Car.touch(2, (200, 500), (300, 500), (400, 500))
    press(3, 500 * 1024 + 200); advance(80)
    check("Home and touch during camera never take the screen", not full_requests and not Car.fingers and not Car.stream)
    decoded = Decoder.made
    Car.menu(6); advance(3500)
    check("one request only after the menu returns and new video arrives",
          len(full_requests) == 1 and full_requests[0]["status"] == 6 and full_requests[0]["decoded"] > decoded,
          full_requests)
    place(4); advance(500)
    check("no camera input replay on grant", not Car.fingers and not Car.touches)
    check("new tap after the grant", tap())


def overlap():
    connected(); live(); advance(500)
    Car.touch(1, *[(300, 400)] * 20); advance(3); press(3, 400 * 1024 + 300)
    advance(40)
    Car.touch(2, *[(500 - 6 * i, 600) for i in range(10 if STORY == "overlapshort" else 60)])
    advance(950)
    check("second contact never becomes a standalone swipe",
          Car.fingers == [1] and Car.touches == [(1, 290, 344)] * 19 + [(0, 290, 344)], (Car.fingers, len(Car.touches)))
    Car.touches.clear()
    way = [(400, 700 - i * 10) for i in range(25)]
    Car.touch(2, *way); advance(550)
    check("same finger number can start a new swipe",
          Car.touches == [(int(i < 24), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    check("following tap still works", tap())


overlapshort = overlap


def queueidle():
    """A decoder that keeps up should not allocate every queue slot."""
    connected(); live()
    held, frames = sum(sizes.values()), len(Car.sent)
    advance(2400)
    growth = sum(sizes.values()) - held
    print("       additional held bytes", growth, "over", len(Car.sent) - frames, "frames")
    check("steady playback reuses the empty queue", len(Car.sent) - frames > 120 and growth < 256 * 1024, growth)
    check("picture and touch remain live", props["live"] == 2 and tap())


def bezel():
    """A separate infrared channel can report an out-of-bounds point every 10 ms."""
    connected(); live(); advance(500)

    def noisy(finger, points):
        Car.touch(finger, *points)
        Car.touch(4, *[(1, 1)] * len(points))    # same tick, always last, clamped by the mock

    def announced(x):
        noisy(1, [(x, 400)] * 2)
        advance(3); press(3, 400 * 1024 + x); advance(60)

    if STORY == "bezelonly":
        Car.touch(4, *[(1, 1)] * 100); advance(20)
        press(3, 400 * 1024 + 300); advance(1100)
        check("corner releases alone are never taps", not Car.fingers)
    elif STORY == "bezeloverlap":
        noisy(1, [(300, 400)] * 20); advance(3); press(3, 400 * 1024 + 300)
        advance(40); noisy(2, [(500 - 6 * i, 600) for i in range(60)]); advance(950)
        check("a second held contact never turns into a swipe", Car.fingers == [1], Car.fingers)
    elif STORY == "bezeloutside":
        noisy(1, [(300, 400)] * 2); advance(80)
        check("an unannounced tap is not a swipe", not Car.fingers)
        noisy(1, [(500, 400)] * 2); advance(3); press(3, 400 * 1024 + 300); advance(550)
        check("a press elsewhere cannot authorize the tap", not Car.fingers)
    elif STORY == "bezelcamera":
        Car.menu(0); advance(1300)
        announced(300); Car.menu(6); advance(3500)
        check("a camera touch is never replayed", not Car.fingers)
    elif STORY == "bezeledge":
        noisy(3, [(330, 24 + 4 * i) for i in range(155)]); advance(1620)
        check("a swipe from the top bar stays outside even after history rolls", not Car.fingers, Car.fingers)
    elif STORY == "bezelswipe":
        path = [(600 - 10 * i, 500) for i in range(40)]
        noisy(1, path); advance(800)
        check("interleaved swipe arrives in full once", Car.fingers == [1] and
              Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(path)], Car.touches)
    else:
        Car.touch(4, *[(1, 1)] * 65); advance(660)
        xs = [300, 480] if STORY == "bezelquick" else [300]
        for x in xs: announced(x)
        check("only announced taps arrive, once each", Car.fingers == [1] * len(xs) and
              Car.touches == [(d, x - 10, 344) for x in xs for d in (1, 0)], Car.touches)
    advance(500)
    check("the next clean tap works", tap())


bezelswipe = bezeledge = bezeloverlap = bezelonly = bezelquick = bezeloutside = bezelcamera = bezel


def edgehold():
    """A long drag from the top bar outlives the receiver's 60 retained points."""
    connected(); live(); advance(500)
    path = [(330, 24 + 4 * i) for i in range(155)]
    Car.touch(3, *path); advance(1620)
    check("leaving the top bar never starts a map drag", not Car.fingers and not Car.touches, len(Car.touches))
    if STORY == "edgewrap":
        advance(65536)
        check("retained edge drag stays ignored through timestamp rollover", not Car.fingers)
    # Same contact number, with its first point inside the picture.
    inside = [(230 + 5 * i, 380) for i in range(85)]
    Car.touch(3, *inside); advance(940)
    check("a fresh map swipe still arrives once, from its first point",
          Car.fingers == [3] and Car.touches == [(int(i < 84), x - 10, y - 56)
                                                 for i, (x, y) in enumerate(inside)], len(Car.touches))
    check("the next tap works", tap())


edgewrap = edgehold


def swipes():
    connected(); live(); advance(500); named = lambda: len(Car.fingers)
    way = [(600 - 10 * i, 500) for i in range(40)]; Car.touch(1, *way); advance(1000)
    check("a swipe that the page is not told of arrives whole, and once", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)] and named() == 1, Car.touches)
    check("a tap that the page is not told of does not: it may be the unit's own", not tap(told=False) and named() == 1, Car.touches)
    Car.touch(1, *[(700, 20 + 10 * i) for i in range(40)]); advance(1000)
    check("nor a swipe that comes in from outside the picture", named() == 1, Car.touches)
    advance(5000); press(3, 1); advance(1000)
    check("and those are not passed on later", named() == 1, Car.touches)
    check("then a tap as ever", tap())


def broken():
    connected(); live(); advance(2000); Car.stop(); n = len(Car.sent); advance(300)
    check("the stream ends by itself: the page says that it asks again", props["live"] == 1 and props["pictureHeight"] == 0, props)
    check("and the picture is back soon, with touches", until(lambda: props["live"] == 2, 4000) and len(Car.sent) > n and tap(), props)
    Car.phone_sends = False; Car.stop(); advance(3000); Car.unplug(); advance(2000); Car.phone_sends = True; Car.connect()
    check("the iPhone's connection ends too: once it is back, so is the picture, without a tap", until(lambda: props["live"] == 2, 8000), props)


def early():
    begin = Car.begin
    Car.begin = lambda: (begin(), Car.put(Car.SESSION, 2))          # the first iPhone is just connecting, and has not been told a size
    start(); check("the full size is set at once, without a tap", picture_size() == Car.OURS, picture_size())
    Car.connect(); advance(1200); check("so the first iPhone after the unit's start has the full size", Car.size == (748, 856) and now_is("car", "size") == (2, 2), (Car.size, props))
    place(4); live()
    check("a mark says that it is being tried", os.path.exists(real(HOME + "data\\full-try")))
    advance(60000); check("and is gone after a minute", not os.path.exists(real(HOME + "data\\full-try")))


def plainexit():
    marker = HOME + "data\\plain-try"
    if STORY == "plainfallback": put(marker)
    start(settle=0)
    check("pending safety marker", os.path.exists(real(marker)))
    check("surface mode as expected", props.get("samples") == (8 if STORY == "plainfallback" else 0), props)
    timers.clear()
    check("no status tick after drawing", "first frame drawn" not in the_log())
    threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)
    check("clean exit", "exit 0" in the_log() and gui not in threads)
    check("only completed frames were reported", ("first frame drawn" in the_log()) == (STORY != "plainblank"))
    check("only a confirmed plain frame clears the guard", os.path.exists(real(marker)) == (STORY != "plainexit"))


plainblank = plainfallback = plainexit


def again():
    put(HOME + "data\\full-try"); put(HOME + "data\\plain-try"); [put(HOME + "data\\out\\view-000%d.log" % i, b"run %d" % i) for i in (1, 4, 5)]; os.makedirs(real("\\UH3\\Northline-logs")); start(); advance(1000)
    check("the unit went down within a minute of the last start: the size is left alone", not Car.written and props["size"] == 0, Car.written)
    check("nothing was drawn without anti-aliasing at the last start: it is on, and stays so", props.get("samples") == 8 and os.path.exists(real(HOME + "data\\plain-try")), props)
    check("but only this once", not os.path.exists(real(HOME + "data\\full-try")))
    press(1, 1); advance(600); check("and a tap sets it", picture_size() == Car.OURS)
    check("manual retry re-arms guard", os.path.exists(real(HOME + "data\\full-try")))
    advance(12000); to = real("\\UH3\\Northline-logs\\Run001"); check("the logs that are kept go to the stick, the older ones too", sorted(os.listdir(to)) == ["view-000%d.log" % i for i in (1, 4, 5, 6)] and open(to + "/view-0005.log").read() == "run 5", os.listdir(to))


def rectswap():
    """Only restore the touch geometry we changed for this connection."""
    def rect(address):
        return struct.unpack_from("<4I", Car.mem, address)

    connected(); live(); advance(500)
    original = (10, 424, 748, 480)
    other = (8, 320, 748, 576)
    screen, worker = Car.INPUT + 0xC, Car.THREAD + 0xF0
    check("both touch areas follow fullscreen", rect(screen) == rect(worker) == (10, 56, 748, 856))
    Car.unplug()
    if STORY in ("rectsame", "rectthreadsame"):
        other = (10, 56, 748, 856)  # same dimensions, different control
    if STORY in ("rectswap", "rectgone", "rectsame"):
        Car.put(Car.AT_INPUT, 0 if STORY == "rectgone" else Car.INPUT + 0x400)
        screen += 0x400
        Car.put(screen, *other)
    if STORY in ("rectthread", "rectthreadsame"):
        Car.put(Car.INPUT + 8, Car.THREAD + 0x400)
        worker += 0x400
        Car.put(worker, *other)
    if STORY == "rectchanged":
        Car.put(screen, *other); Car.put(worker, *other)
    before = len(Car.written)
    advance(1800)
    check("direct unplug retires video", props["live"] == 0 and Decoder.freed == 1, props)
    writes = {a for a, size in Car.written[before:]}
    if STORY in ("rectswap", "rectgone", "rectchanged", "rectsame"):
        check("replacement or reset area stays intact", rect(screen) == other and screen not in writes, rect(screen))
    else:
        check("original touch area restored", rect(screen) == original, rect(screen))
    if STORY in ("rectthread", "rectchanged", "rectthreadsame"):
        check("new worker geometry stays intact", rect(worker) == other and worker not in writes, rect(worker))
    if STORY in ("rectnormal", "rectnext"):
        check("original worker restored", rect(worker) == original, rect(worker))
    if STORY == "rectnext":
        Car.put(screen, *other); Car.put(worker, *other)
        Car.connect(); advance(1500); press(2, 1)
        check("second session reaches playback", until(lambda: props["live"] == 2, 6000), props)
        advance(400); Car.unplug(); advance(1800)
        check("second session restores its own areas", rect(screen) == rect(worker) == other, rect(screen))


rectthread = rectchanged = rectgone = rectnormal = rectnext = rectsame = rectthreadsame = rectswap


def plughide():
    """System UI can change the waiting page without notifying the widget."""
    global layout
    start(); place(4); advance(9000)
    check("waiting in fullscreen after the layout watch", now_is("layoutState", "car") == (4, 1), props)
    if STORY == "plugclosed":
        place(2); advance(8500)
    closed = (0, 0, 0, 0, 0, 0, 2)
    tile = (8, 320, 748, 576, 8, 499, 3)
    if STORY == "plugwill":
        emit("notifyWillSetWidgetState()")
    if STORY in ("plughide", "plugtile", "plugwill"):
        layout = tile if STORY == "plugtile" else closed
    layout_reads.clear()
    Car.connect()
    check("phone detected", until(lambda: props["car"] == 2, 3000))
    if STORY in ("plughide", "plugtile"):
        check("current layout by the time the page sees the phone", props["layoutState"] == layout[-1], props)
    if STORY == "pluglate":
        advance(350)
        layout = closed
    if STORY == "plugcancel":
        Car.unplug()
        check("disconnect detected", until(lambda: props["car"] == 1, 2000))
        after_unplug = len(layout_reads)
    advance(1600)
    if STORY == "plugclosed":
        check("no polling of a previously closed widget", not layout_reads, layout_reads)
    if STORY == "plugcancel":
        check("disconnect stops extra reads", len(layout_reads) == after_unplug, layout_reads)
    if STORY == "pluglimit":
        check("at most six checks on existing status ticks", 1 <= len(layout_reads) <= 6, layout_reads)
    if STORY == "plugwill":
        check("no premature close during an unfinished layout change", props["layoutState"] == 4, props)
        emit("notifyDidSetWidgetState()")
    check("the waiting page follows the actual layout", props["layoutState"] == layout[-1], props)
    check("connection alone does not take fullscreen", not full_requests, full_requests)
    if STORY in ("plughide", "plugclosed", "pluglate", "plugcancel", "pluglimit"):
        before = len(layout_reads)
        advance(2200)
        check("no continuous layout polling after connection", len(layout_reads) == before, layout_reads)
    if STORY in ("plughide", "plugclosed", "pluglate"):
        check("hidden page receives no video", not Decoder.made and not drawn.get("at"), drawn)
    if STORY == "plugsteady":
        live()


plugtile = pluglate = plugwill = plugsteady = plugclosed = plugcancel = pluglimit = plughide


def fullturn():
    connected(); live(); place(3); advance(800)
    emit("notifyWillSetWidgetState()"); advance(850)
    emit("fullScreenAsked()")
    check("no expansion in a pending widget transaction",
          props.get("transitioning") == 1 and not full_requests, full_requests)
    emit("notifyDidSetWidgetState()"); advance(750)
    emit("fullScreenAsked()")
    check("after the acknowledgement one tap still works",
          props.get("transitioning") == 0 and len(full_requests) == 1, full_requests)


def fulllate():
    global layout
    connected(); live(); place(3); advance(7000)
    layout = (0, 0, 0, 0, 0, 0, 2)
    emit("fullScreenAsked()")
    check("a silent close wins over a queued request",
          props["layoutState"] == 2 and not full_requests, full_requests)


def fullwatch():
    global layout
    connected(); live(); place(3); advance(7000)
    emit("fullScreenAsked()")
    layout = (10, 56, 748, 856, 10, 56, 4)
    advance(600)
    check("a silent grant after a long tile session updates the layout once",
          props["layoutState"] == 4 and len(full_requests) == 1, (props["layoutState"], full_requests))
    emit("fullScreenAsked()")
    check("a queued second tap cannot request an already granted view", len(full_requests) == 1, full_requests)


def tile():
    connected(); live(); advance(1000); place(3); drawn.pop("at", None); n = len(Decoder.given); advance(3000)
    check("on the home screen its lower part goes on, all over the tile and in the same scale", drawn.get("at") == place_of(8, 320, 748, 576) and abs(drawn["part"][1] - 576 / 856) < 1e-6 and now_is("live", "pictureHeight") == (2, 856), (drawn.get("at"), props))
    check("without a new beginning", Car.says == [3] and len(Decoder.given) > n + 150 and Decoder.freed == 0, (Car.says, len(Decoder.given) - n))
    fingers = len(Car.fingers); Car.touch(1, (300, 600), (300, 600)); advance(3); press(3, 1); advance(300)
    Car.touch(1, *[(300, 520 + 8 * i) for i in range(40)]); advance(500)
    check("no touch there is passed on: the unit turns its pages with them", len(Car.fingers) == fingers and not Car.touches, Car.touches)
    place(4); advance(1000); check("nor in full view later", len(Car.fingers) == fingers, Car.touches)
    check("full view has the full size, and touches", drawn["at"] == place_of(10, 56, 748, 856) and drawn["part"] == (1, 1) and tap() and Car.says == [3], (drawn["at"], Car.says))
    Car.menu(0); place(3); advance(2000); Car.menu(6); check("after the reversing camera it comes back in the tile too", until(lambda: Car.says == [3, 3], 5000), Car.says)
    place(2); advance(1500); check("closed, the car has its screen back", props["live"] == 0 and Car.says[-1] == 6 and Decoder.freed == 1, Car.says)
    place(3); advance(1500); Car.menu(3); advance(600); place(3); n = len(Car.says); advance(6000)
    check("in the tile nothing is said against the unit's own CarPlay view", len(Car.says) == n, Car.says[n:])


def smalltile():
    connected(first_size=False); live((10, 56 + 188, 748, 480)); place(3); drawn.pop("at", None); advance(1000)
    check("a picture of the car's own size is there as a whole", drawn.get("at") == place_of(8, 320, 748, 480) and drawn["part"] == (1, 1), drawn)


def swapwait():
    # Two unfinished handshakes with a long gap while the player is hidden.
    def pending():
        Car.connect()
        soon_done.clear()
        Car.hum()
        Car.put(Car.SESSION, 3)

    connected(first_size=False)
    Car.unplug(); advance(1400)
    press(2, 1); pending(); advance(750)
    check("first handshake pending", not Car.says and props["live"] == 1, Car.says)
    place(2); advance(500)
    Car.unplug(); advance(6400)
    pending(); advance(500)
    place(4); advance(3800)
    check("second phone gets its own wait after reopening", not Car.says and props["live"] == 1, Car.says)
    if STORY == "swapcancel":
        Car.unplug(); advance(2300)
        check("unplug during the second wait cancels it", not Car.says and props["live"] == 0, Car.says)
    elif STORY == "swaplate":
        advance(2400)
        check("a stalled second handshake still has a bounded wait", Car.says[:1] == [3], Car.says)
    else:
        Car.put(Car.SESSION, 4); Car.first_word()
        check("one normal request after the second phone connects",
              until(lambda: props["live"] == 2, 6000) and Car.says == [3] and not Car.asked_menu, Car.says)


swaplate = swapcancel = swapwait


def connecting():
    connected(first_size=False); Car.unplug(); advance(1500); place(3); press(2, 1); n = len(Car.says)
    Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(2000)
    check("an iPhone that is still connecting is not asked for its screen yet, and the page says that it is coming", len(Car.says) == n and now_is("car", "live") == (2, 1), (Car.says, props))
    Car.put(Car.SESSION, 4); Car.first_word(); check("once it is connected, it is", until(lambda: props["live"] == 2, 6000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says, props))
    Car.unplug(); advance(1500); Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(1000); Car.unplug(); advance(1000)
    check("unplugged meanwhile: nothing is asked", now_is("car", "live") == (1, 0) and Car.says[n:] == [3], (props, Car.says))
    n = len(Car.says); Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(7000)
    check("one that never gets further is asked after five seconds", Car.says[n:n + 1] == [3], Car.says[n:])


def lateword():
    Car.word_after = 2500; connected(first_size=False); Car.unplug(); advance(1500); place(4); press(2, 1); n = len(Car.says)
    Car.connect(); advance(2500); check("connected, but the iPhone's first word has not come: it is not asked", len(Car.says) == n and props["live"] == 1, (Car.says, props))
    check("it is as soon as that has come, and the unit's own page is not", until(lambda: props["live"] == 2, 3000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says, props, Car.asked_menu))
    Car.word_after = 1e9; Car.unplug(); advance(1500); n = len(Car.says); Car.connect(); advance(4500); check("one whose word never comes", len(Car.says) == n)
    check("is asked after five seconds", until(lambda: props["live"] == 2, 3000), props)


def replug():
    connected(); live(); advance(2000); Car.put(Car.SCREEN + 0x1C, 0); Car.stop(); advance(500); Car.unplug(); advance(2000)
    check("the iPhone is unplugged, and the page does not want its picture", props["live"] == 0, props); n = len(Car.says)
    Car.word_after = 900; Car.connect(); advance(750); press(2, 1); advance(300)      # as in a car: the page asks 0.45 seconds after it has connected
    check("the page asks before the iPhone's first word: it waits", len(Car.says) == n and props["live"] == 1, (Car.says[n:], props))
    check("and has the picture after that", until(lambda: props["live"] == 2, 3000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says[n:], Car.asked_menu, props))


def sametime():
    """the camera at the very moment that the phone is asked: before, between and after all that take() does"""
    connected(); live(); advance(2000)
    for name, first in (("camera", 0), ("a dark screen", 4)):
        for ms in range(0, 24, 2):
            Car.menu(6 if Car.get(Car.STATUS) != 6 else 2); n = len(Car.says)      # the car takes the screen: half a second later the phone is asked again
            until(lambda: len(Car.says) > n, 3000); advance(ms); Car.menu(first); advance(1500)
            quiet = not Car.stream; Car.menu(3); advance(3000)
            check("%s %d ms after the phone was asked" % (name, ms), quiet and not Car.asked_menu and Car.stream and props["live"] == 2 and Car.get(Car.SCREEN + 0x1C) == 3, (quiet, Car.asked_menu, props, Car.says[n:]))
    def half(first, owner): Car.car_takes(owner); Car.event(lambda: Car.put(Car.STATUS, first))      # DiPO.exe has done what belongs to the word, and notes it after our write
    for name, does in (("the camera's word is written over", lambda: Car.said(0)), ("a dark screen's word", lambda: Car.said(4)), ("the camera's word comes just after", lambda: half(0, 2))):
        for after in (3, 6):
            Car.menu(6 if Car.get(Car.STATUS) != 6 else 2); Car.between.append(does); until(lambda: not Car.between, 3000); advance(1500); quiet = not Car.stream
            Car.menu(after); advance(3000)
            check("%s; then %d" % (name, after), quiet and not Car.asked_menu and Car.stream and props["live"] == 2 and Car.get(Car.SCREEN + 0x1C) == 3, (quiet, Car.asked_menu, props, Car.get(Car.STATUS)))
    check("that is noticed", the_log().count("at the same moment") == 6, the_log().count("at the same moment"))


# Startup and handoff cases prompted by the MoudLabs.Borealis desktop audit.
def noivi():
    start()
    check("incomplete UI stays hidden", "window shown" not in the_log(), props)
    Car.connect(); advance(2800)
    check("no receiver changes without a usable page", not Car.written and not Car.says and not full_requests,
          (len(Car.written), Car.says, full_requests))


nowill = nodid = nocmd = nofull = noivi


def noowner():
    start(); place(4); Car.connect(); advance(1200); press(2, 1); advance(3400)
    check("missing ownership proof blocks playback", props["car"] == -1 and not Car.written and not Car.says
          and not Decoder.comp, (props, len(Car.written), Car.says))


noclear = noowner


def slowack():
    connected(); Car.answer_delay = 1200; press(2, 1)
    check("late menu unlock still allows video", until(lambda: props["live"] == 2, 6000), props)
    advance(800)
    check("late reply acknowledged once", Car.says == [3] and not Car.waits and not Car.locked and not u32(Car.QUEUE + 16))


def slowackexit():
    connected(); live(); advance(600); Car.answer_delay = 1200
    took = exits(); advance(2500)
    check("late menu unlock during close", 1200 <= took < 5000 and not Car.waits and not Car.locked
          and not u32(Car.QUEUE + 16), (took, Car.says))


def rival():
    owned.append("CarPlayCoreOwner"); start(); place(4); press(1, 1); press(2, 1); advance(3000)
    check("next to another app on this core nothing is touched", now_is("car", "size", "live") == (-3, 0, 0) and not Car.written and not Car.says, (props, Car.written))
    owned.clear(); running.append("Lysview.exe"); advance(5000)
    check("nor next to Lysview, which does not know of the name", props["car"] == -3 and not Car.written, props)
    running.remove("Lysview.exe")
    for other in ("LysCarPlay.exe", "CarPlayFull.exe", "PanelDrive.exe", "SensusCarPlay.exe"):
        running.append(other); advance(5000)
        check("declines to compete with " + other, props["car"] == -3 and not Car.written, props)
        running.remove(other)
    check("once it is gone, all is as ever", until(lambda: props["car"] == 1 and picture_size() == Car.OURS, 6000), props)


def other():
    start(); place(4); advance(300); Car.connect(); press(1, 1); press(2, 1); advance(3000)
    check("another DiPO.exe is not touched", now_is("car", "size", "live") == (-2, 0, 0) and not Car.written and not Car.says, (props, Car.written))


def wrongplaces():
    start(); place(4); advance(300); Car.connect(); press(1, 1); press(2, 1); advance(3000)
    check("a DiPO.exe whose code does not use our places is not touched, though its sum is known", now_is("car", "size", "live") == (-2, 0, 0) and not Car.written and not Car.says and "it does not use %x" % Car.STREAM in the_log(), (props, Car.written))


def closed():
    start(); place(4); press(1, 1); press(2, 1); advance(3000)
    check("no way in", props["car"] == -1 and not Car.written, props)


def refused():
    start(); place(4); press(1, 1); advance(600)
    check("nothing can be written: said, and nothing more is tried", now_is("car", "size") == (-1, 0), props)
    Car.connect(); advance(700); press(2, 1); advance(3000); check("not by Show CarPlay either", not Car.says and props["live"] == 0)


def look_at(n):
    """the driver display beside what ffmpeg made of picture n, blurred to 16 x 12 dots of brightness: tests/data/map.txt"""
    at = Dim.shown(); s = Dim.screen(at); y = 40
    def light(x0, y0): b = [s[4 * ((y + y0 + j) * 640 + x0 + i):][:3] for j in range(0, 32, 4) for i in range(0, 40, 4)]; return sum((29 * p[0] + 150 * p[1] + 77 * p[2]) / 256 for p in b) / len(b)
    is_ = [light(x, r) for r in range(0, 384, 32) for x in range(0, 640, 40)]
    want = [int(v) for v in open(os.path.join(ROOT, "vendor", "carplay-core", "tests", "data", "map.txt")).read().splitlines()[n].split()]
    return max(abs(a - b) for a, b in zip(is_, want))


# Adapted from alew3 CarPlay Core regression scenarios (GPL-2.0).
def exits():
    """as end_it(), but the program's other threads are gone with it, as on the unit. Gives how long it took"""
    global came, updates
    timers.clear(); threads.append(gui); gui.wake, gui.then, then = now, lambda: 0, now
    while gui in threads and now - then < 20000: advance(1)
    took = now - then
    for x in (threads, pending, born, held): x.clear()
    came = updates = 0; advance(1000); return took


# Adapted from nis057489 Core 34eaa6a, using our process-exit simulation.
def exitbusy():
    connected(); live(); advance(1000)
    Car.busy = now + 4000
    took = exits()
    advance(5000)
    check("factory display worker can continue after exit", not Car.waits and u32(Car.QUEUE + 16) == 0,
          (Car.waits, u32(Car.QUEUE + 16), took))
    check("busy shutdown remains bounded", took < 5500, took)


def led_aside():
    """an earlier start was ended by force with the map on show: the driver display still has its last picture"""
    at, room = Dim.PIECE + 0x800000, 640 * 480 * 4
    put(HOME + "data\\dim-30"); Dim.begin(); w32(Dim.DU + 0x220, at, at); w32(at + 2 * room, 0x4E4F5445, *Dim.CAR, Dim.CAR[0] ^ Dim.CAR[1])


def display_threads(): return the_log().count("[thread] driver display: ")


def mapreport():
    Dim.begin(); start(); place(4); advance(300); Dim.server(); advance(500)
    if STORY == "maphidden": w32(Dim.DU + 0x11024, 0)
    press(4, 30); advance(700); press(7, 1); advance(500)
    Dim.connect(); Car.connect(); advance(1200); live(); advance(3500)
    if STORY == "maphidden":
        check("a hidden map remains hidden", u32(Dim.DU + 0x11024) == 0 and not Dim.led, Dim.led[:4])
    result = 5 if STORY == "mapreport" else 7
    check("stream and actual display output distinguished", props["dim"] == 5 and props["mapResult"] == result, props)
    Dim.alive = False; Car.unplug(); advance(1600)
    check("last result readable after removing phone", props["mapResult"] == result and props["dimRate"] == 30, props)
    import csv
    with open(real(HOME + "data\\out\\stats-0001.csv")) as f:
        rows = list(csv.DictReader(f))
    draws = sum(int(r["cluster_draws"]) for r in rows)
    check("driver map counts in CSV", sum(int(r["map_decoded"]) for r in rows) > 0 and
          ((draws > 0) == (result == 5)) and "[dim] phone 1" in the_log(), (draws, rows[-1]))


maphidden = mapreport


# Northline 0.4.5. Drop the queued Qt notification, never the decoder output.
def lose_notice(count=1):
    notifications["drop"] = count
    missed = notifications["lost"]
    check("a queued signal was lost", until(lambda: notifications["lost"] > missed, 200))


def check_resume():
    prev, decoded, requests, menu = drawn["n"], Decoder.made, list(full_requests), list(Car.says)
    lose_notice()
    advance(650)
    check("decoding continues while drawing stops", Decoder.made > decoded + 8 and drawn["n"] == prev,
          (Decoder.made - decoded, drawn["n"] - prev))
    advance(2100)
    check("new frames are drawing again", drawn["n"] > prev + 12, drawn["n"] - prev)
    check("no new layout or phone request", requests == full_requests and menu == Car.says and props["live"] == 2 and Car.stream,
          (requests, full_requests, Car.says))


def redraw():
    camera_live()
    requests = list(Car.says)
    check_resume()
    check("the phone session never restarted", requests == Car.says)
    check("touch still works", tap())


def redrawsilent():
    global layout
    camera_live(); advance(7500)   # layout watch has stopped
    lose_notice()
    layout = (0, 0, 0, 0, 0, 0, 2)
    n = drawn["n"]; advance(2700)
    check("no retry after a silent Home transition", n == drawn["n"] and not full_requests and
          "[view] stalled" not in the_log())


def redrawdirect():
    put(HOME + r"\data\share-good"); connected(); live(); advance(5000)
    check("using direct buffers", drawn["shared"] and Share.seen[-1] < Share.AT)
    check_resume()
    check("the graphics kept their buffers", not Share.failed and drawn["shared"], Share.failed)


def redrawcamera():
    camera_live()
    Car.menu(0); advance(900)
    check("camera covering full view", props["lent"] == 1 and not Car.stream)
    Car.menu(6)
    check("the picture returns from the camera", until(lambda: props["live"] == 2 and Car.stream, 4200))
    advance(1250)  # let the normal one-shot camera layout update finish
    check_resume()
    check("camera recovery made no fullscreen request", not full_requests)


def redrawdim():
    map_on(60); advance(1200); live()
    check("driver map is running", until(lambda: props["dim"] == 5, 3000))
    advance(800); check_resume()
    check("driver map remains active", props["dim"] == 5)
    press(4, 0); advance(800)
    check("map release still restores the cluster", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before)


def redrawlate():
    camera_live(); lose_notice()
    n = drawn["n"]; advance(700)
    check("no intervention for a delayed signal", drawn["n"] == n)
    emit("came()"); advance(2300)
    check("the delayed signal is enough", drawn["n"] > n + 50 and "[view] stalled" not in the_log())


def redrawhold():
    camera_live(); lose_notice(1000)
    n = drawn["n"]; advance(6400)
    check("only one attempt during persistent signal loss", drawn["n"] == n + 1 and notifications["lost"] == 2,
          (drawn["n"] - n, notifications["lost"]))
    notifications["drop"] = 0
    emit("came()"); advance(700)
    check("delivery works again", drawn["n"] > n + 10)
    check_resume()


def redrawhide():
    camera_live(); lose_notice(); advance(400); place(2); advance(400)
    n = drawn["n"]; advance(2900)
    check("no retry behind Home", n == drawn["n"] and not full_requests and "[view] stalled" not in the_log())


def redrawchanging():
    camera_live(); lose_notice(); advance(400)
    emit("notifyWillSetWidgetState()"); advance(2700)
    check("no recovery in a layout transaction", "[view] stalled" not in the_log() and not full_requests)
    emit("notifyDidSetWidgetState()")
    n = drawn["n"]; advance(2600)
    check("video after layout settles", drawn["n"] > n + 10 and not full_requests)


def redrawcall():
    camera_live(); lose_notice(); advance(400)
    Car.menu(0 if STORY == "redrawreverse" else 1); advance(400); n = drawn["n"]; advance(2600)
    check("call or camera keeps priority", n == drawn["n"] and not full_requests and props["lent"] == 1 and
          "[view] stalled" not in the_log(), props)


redrawreverse = redrawcall


def redrawstill():
    camera_live(); lose_notice(); Car.paused = True
    advance(250); n, decoded = drawn["n"], Decoder.made; advance(2100)
    check("the stream is paused without disconnecting", Car.stream and Decoder.made == decoded)
    check("a quiet stream does not trigger a retry", drawn["n"] == n and "[view] stalled" not in the_log())


# Northline 0.4.19. Exercise both startup pages on the packaged ARM executable.
def pageok():
    start()
    check("normal startup only loads the main page", props["loads"] == ["main.qml"], props)
    check("normal page accepts input", "command(int,int)" in links and "fullScreenAsked()" in links)


def pagefault():
    start(before=Car.connect)
    for state in (4, 2, 3):
        place(state)
        advance(400)
        if STORY == "pagefault":
            check("recovery follows layout %d" % state,
                  now_is("layoutState", "safeWidth", "safeHeight") == (state, layout[2], layout[3]), props)
    advance(7500)
    check("try the independent page exactly once", props["loads"] == ["main.qml", "Recovery.qml"], props)
    check("no interactive page signals", not {"fullScreenAsked()", "command(int,int)"}.intersection(links))
    check("no fullscreen or video request", not full_requests and not Car.says and not Car.asked_menu and not drawn.get("n"))
    if STORY == "pagemissing":
        check("no blank window if both pages fail", "window shown" not in the_log() and "Recovery.qml failed" in the_log())
    else:
        check("recovery page is shown", "window shown" in the_log() and "Recovery.qml loaded" in the_log())


def pagemissing():
    pagefault()


# Northline 0.4.4. Regression cases run against the packaged ARM executable.
def idlework():
    """Count all simulated thread wakeups, including the Qt timers."""
    start(); place(4); advance(3000)
    def count(label, limit):
        previous = work["wakes"]
        advance(4000)
        rate = (work["wakes"] - previous) / 4
        check(label + " wakeups per simulated second", 0 < rate <= limit, rate)
    count("awaiting phone", 70)
    Car.connect(); advance(1200); live(); advance(500)
    check("the first connection still plays and takes touch", tap() and not Car.asked_menu, props)
    place(2); advance(4000)
    count("collapsed", 90)
    Car.unplug(); advance(1300)
    check("unplug noticed while hidden", props["car"] == 1 and not full_requests, props)


def briefreturn():
    """During an overlay the factory menu can return straight to CarPlay."""
    connected(); live(); advance(1300)
    for kind in (0, 5, 1):
        Car.menu(kind); advance(711)
        # A popup can leave the stream running under it. Only the camera
        # and call take ownership in this scenario.
        check("center picture withheld for the overlay", props["live"] == 1 and not props["pictureHeight"]
              and (kind == 5 or props["lent"] == 1) and not full_requests, props)
        Car.menu(3); advance(30)
        check("no factory page within the first 30 ms", not Car.asked_menu and not full_requests, Car.asked_menu)
        # A popup followed by menu 3 also exercises the stale-menu guard.
        advance(5500)
        check("center video resumes without the factory page", Car.stream and props["live"] == 2
              and not Car.asked_menu and not full_requests, (props, Car.asked_menu))


def idlebeat():
    def active(): return sorted(t[0] for t in timers.values() if t[1] != NEVER)
    connected()
    if STORY == "beatcycle":
        live()
        place(2); press(2, 0); advance(900); place(3); advance(7000)
        check("a brief collapse leaves the tile responsive", active() == [10], active())
    place(2); advance(7100)
    log_io["ticks"] = 0
    advance(2000)
    if STORY == "beatdenied":
        check("Qt refusal leaves one fast timer and no retry loop",
              active() == [10] and attempts.count(200) == 1, (attempts, active()))
    else:
        check("ten status ticks in two hidden seconds", log_io["ticks"] == 10 and active() == [200],
              (log_io["ticks"], active()))
    if STORY == "beatconnect":
        Car.unplug(); advance(1300)
        check("the hidden page observes disconnection", props["car"] == 1, props)
        Car.connect(); advance(1900)
        check("reconnection never expands a hidden page",
              props["car"] == 2 and not Car.stream and not full_requests and not Car.asked_menu, props)
    if STORY == "beatreturn": log_io["deny"] = True
    place(4)
    if STORY == "beatreturn":
        check("a rejected restart retains the slow timer", active() == [200, 250], active())
        advance(400)
    check("fullscreen has a fast timer immediately or on the first retry", active().count(10) == 1, active())
    advance(6500)
    check("no duplicate status timer", active() == [10], active())
    # When the phone reconnects to a closed page it gets the factory size.
    if STORY == "beatconnect": live((10, 244, 748, 480))
    else: live()


beatdenied = beatreturn = beatcycle = beatconnect = idlebeat


def timerfirst():
    connected()
    check("the regular timer recovers after one rejection", attempts.count(10) >= 2 and props.get("car") == 2, attempts)
    live()
    check("only one active fast timer", sum(t[0] == 10 and t[1] != NEVER for t in timers.values()) == 1)


def timerwatch():
    connected()
    advance(7500)
    check("connection stays visible past the layout watch", props.get("car") == 2, props)
    press(2, 1)
    check("the slow timer still presents video", until(lambda: props.get("live") == 2 and "at" in drawn, 5500))
    check("no timer retry loop", len(attempts) < 20, len(attempts))


def timerlater():
    start()
    check("no Qt timers were available at launch", not timers)
    log_io["allow"] = True
    place(4); advance(1100); Car.connect(); advance(1500)
    check("layout grant restores connection updates", props.get("car") == 2, props)
    live()


def logshort():
    start(); advance(2000)
    first = log_io["first"]
    data = the_log().encode("latin-1")
    check("partial write and stalled retry injected", len(first) > 13 and log_io.get("stalled"))
    check("first batch preserved exactly once", data.startswith(first) and data.count(first) == 1, data[:90])
    check("flush retried before writing anything else", log_io.get("at", -1) == log_io.get("retry"), log_io.get("retry"))


def logfull():
    os.makedirs(real("\\UH10\\Northline-logs")); start(); advance(8000)
    check("failed internal writes do not report a successful copy", props.get("usbState") == -1, props)
    advance(11000)
    copied = open(real("\\UH10\\Northline-logs\\Run001\\view-0001.log"), "rb").read()
    check("disk recovery retains startup and allows export", props.get("usbState") == 2 and b"[log] run 1," in copied, props)


def rollover(previous, current):
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest)
    for i in previous:
        for fmt in ("view-%04d.log", "stats-%04d.csv", "brief-%04d.txt"):
            put(HOME + "data\\out\\" + fmt % i, b"saved")
    start(); advance(10500)
    folder = os.path.join(dest, "Run001")
    check("current run advances across 9999", "[log] run %d," % current in the_log())
    names = {"view-%04d.log" % current}
    for i in previous[-9:]:
        for fmt in ("view-%04d.log", "stats-%04d.csv", "brief-%04d.txt"):
            names.add(fmt % i)
    check("USB includes exactly nine retained runs and this one", set(os.listdir(folder)) == names, os.listdir(folder))
    check("previous data survives unchanged", all(open(os.path.join(folder, name), "rb").read() == b"saved"
          for name in names if name != "view-%04d.log" % current and os.path.exists(os.path.join(folder, name))))
    check("oldest session retired locally", not os.path.exists(real(HOME + "data\\out\\view-%04d.log" % previous[0])))


def logwrap(): rollover(list(range(9990, 10000)), 1)


def lognext(): rollover(list(range(9991, 10000)) + [1], 2)


def loghistory():
    rollover(list(range(1, 11)), 11)


def logorder():
    for n in range(1, 4):
        put(HOME + "data\\out\\view-%04d.log" % n, b"saved")
    dest = real("\\UH10\\Northline-logs")
    os.makedirs(dest)
    start(); advance(11000)
    check("current session first, short history write pauses export",
          props["usbState"] == -1 and log_io["writes"][:2] == ["view-0004.log", "view-0003.log"], log_io)
    advance(11000)
    check("retry completes in order without repeating a prefix", props["usbState"] == 2
          and log_io["writes"][-3:] == ["view-0003.log", "view-0002.log", "view-0001.log"]
          and open(os.path.join(dest, "Run001", "view-0003.log"), "rb").read() == b"saved", log_io)


def logbudget():
    # The limit includes reports. A single extra byte retires a whole run.
    folder = HOME + "data\\out\\"
    for n in range(1, 6):
        put(folder + "view-%04d.log" % n, b"x")
    put(folder + "brief-0002.txt", b"")
    limit = 75 * 512 * 1024
    for n in (3, 4, 5):
        name = folder + "stats-%04d.csv" % n
        put(name, b"")
        os.truncate(real(name), limit // 3 - 1)
    put(folder + "other.log", b"private")
    start(); advance(1000)
    names = set(os.listdir(real(folder))) - {"SD2#APL#DiPO.exe", "copy-0001.log", "programs.txt"}
    expected = {"view-0006.log", "other.log"} | {fmt % i for i in (3, 4, 5)
                for fmt in ("stats-%04d.csv", "view-%04d.log")}
    check("newest sessions fit exactly and older reports leave with their log", names == expected, names)


def loglarge():
    folder = HOME + "data\\out\\"
    put(folder + "view-0001.log", b"old")
    put(folder + "view-0002.log", b"saved")
    put(folder + "stats-0001.csv", b"")
    os.truncate(real(folder + "stats-0001.csv"), 0xffffffff)
    os.makedirs(real("\\UH10\\Northline-logs"))
    start(); advance(1000)
    names = {"view-0002.log", "view-0003.log"}
    check("huge companion cannot wrap the count", set(os.listdir(real(folder))) == names | {"SD2#APL#DiPO.exe", "copy-0001.log", "programs.txt"})
    if not fails:
        advance(11000)
        check("only retained sessions exported", set(os.listdir(real("\\UH10\\Northline-logs\\Run001"))) == names)


# Northline 0.4.3. A partial decoder output must never count as a fresh picture.
# Reject one upload or one draw without failing the decoder.
def glluma():
    connected()
    GLError.reject = 0x1909 if STORY == "glluma" else 0x190A
    press(2, 1)
    check("renderer tried to allocate", until(lambda: GLError.failures > 0, 3500))
    if STORY == "glrepeat":
        advance(700)
        check("persistent failure has bounded retries", 2 <= GLError.failures <= 6, GLError.failures)
        check("no draw during persistent failure", "at" not in drawn)
        GLError.reject = 0
    check("both planes recovered", until(lambda: len(GLError.planes) >= 2 and drawn.get("n", 0) >= 10, 1200))
    check("Qt alignment restored", GLError.alignment == 8)
    check("one diagnostic for the failure sequence", the_log().count("texture pair rejected") == 1)
    check("no draw without both planes", not GLError.draws_without_pair, GLError.draws_without_pair)
    check("rendering resumed in place", drawn.get("at") == place_of(10, 56, 748, 856) and Car.says == [3])


glchroma = glrepeat = glluma


def glunits():
    # Different Qt texture bindings on every window. No fixed assumptions
    # about which texture unit the scene graph left active.
    gl = GLError
    put(HOME + "data\\share-good"); connected(); live(); advance(5000)
    check("direct images settled", drawn["shared"] and Share.seen[-1] < Share.AT)
    for index in (0, 1, 3):
        original = {0x84C0 + i: 800 + 10 * index + i for i in range(4)}
        gl.unit, gl.bound = 0x84C0 + index, original.copy()
        gl.selections = gl.bindings = gl.queries = 0
        n = drawn["n"]
        if STORY == "glunitsfail":
            gl.reject = -1
        advance(2000)
        count = drawn["n"] - n
        check("Qt active unit and bindings restored from unit %d" % index,
              gl.unit == 0x84C0 + index and gl.bound == original, (gl.unit, gl.bound))
        if STORY == "glunitsfail":
            check("EGL failure returns to paired uploads", gl.failures == 1 and not drawn["shared"] and count > 90)
            break
        check("steady direct frames on unit %d" % index, count >= 115 and drawn["shared"], count)
        calls = gl.selections, gl.queries, gl.bindings
        check("only select and restore the first unit when needed",
              calls == (count * (2 if index else 0), count, 2 * count), (count, calls))
        print("texture calls from unit %d for %d frames: %r" % (index, count, calls))
    end_it()
    check("no early buffer reuse or leaked images", not Share.failed and not Share.images and not Share.pieces)


glunitsfail = glunits


def gldirect():
    put(HOME + "data\\share-good"); connected(); live()
    direct = STORY != "glshared"
    check("EGL path running", until(lambda: drawn.get("shared") and (Share.seen[-1] < Share.AT) == direct, 5000))
    if STORY == "glstale":
        changes = GLError.changes
        GLError.error = 0x502
        advance(400)
        check("direct draws leave Qt alignment untouched", GLError.alignment == 8 and GLError.changes == changes)
        check("an earlier Qt error cannot disable direct drawing",
              drawn["shared"] and Share.seen[-1] < Share.AT and not GLError.error)
        return
    GLError.reject = -1
    check("rejected one draw", until(lambda: GLError.failures == 1, 500))
    check("resumed through copied frames", until(lambda: not drawn.get("shared"), 800))
    n = drawn["n"]; advance(1200)
    check("stays on copied frames without a phone restart", not drawn["shared"] and drawn["n"] >= n + 40 and Car.says == [3])
    check("no premature buffer reuse", not Share.failed, Share.failed[:4])
    check("fallback restores Qt alignment", GLError.alignment == 8)
    check("one fallback recorded", the_log().count("EGL draw failed") == 1)
    if STORY == "glcamera":
        Car.menu(0); advance(1400)
        check("the camera gets priority after fallback", not Car.stream and not full_requests)
        Car.menu(6); advance(4500)
        check("copied playback resumes after the camera", props["live"] == 2 and not drawn["shared"] and not Share.failed)

    end_it()
    check("EGL resources released", not Share.pieces and not Share.images and not Share.failed)


glcamera = glshared = glstale = gldirect


def flagstart():
    connected(); Decoder.damaged = True; press(2, 1)
    check("full buffers were recycled", until(lambda: Decoder.made >= 12, 3000))
    check("no first picture on a decoder error", "at" not in drawn and props["live"] != 2, props)
    Decoder.damaged = False
    check("both good sync and regular pictures play", until(lambda: props["live"] == 2, 900))
    n = drawn.get("n", 0); advance(500)
    check("sustained output", drawn.get("n", 0) >= n + 20)


def flagdirect():
    put(HOME + "data\\share-good"); connected(); live(); advance(5000)
    check("direct drawing active", drawn["shared"] and Share.seen[-1] < Share.AT)
    Decoder.damaged = True; advance(100)
    last, made = drawn["n"], Decoder.made; advance(350)
    check("damaged pictures recycled without replacing the last good frame",
          drawn["n"] == last and Decoder.made - made >= 12, (drawn["n"] - last, Decoder.made - made))
    Decoder.damaged = False; advance(500)
    check("direct playback resumes", drawn["n"] >= last + 20 and not Share.failed)


def flagmap():
    Decoder.damaged = True; map_on(30, way=1)
    check("flagged map frames received", until(lambda: Decoder.made >= 12, 4000))
    check("no damaged map displayed", not Dim.led, len(Dim.led))
    Decoder.damaged = False
    check("valid map frames resume", until(lambda: len(Dim.led) > 10, 1800))


def flagcamera():
    camera_tile()
    check_flagged_return()


def flagcall():
    camera_live()
    Car.menu(1); advance(350); place(3); advance(800)
    check("call retains priority", props["lent"] == 1 and not full_requests and not Car.stream, props)
    check_flagged_return()


def check_flagged_return():
    Decoder.damaged = True
    before = Decoder.made; Car.menu(6)
    check("damaged output arrived after dismissal", until(lambda: Decoder.made >= before + 12, 2200))
    advance(350)
    check("no fullscreen request for damaged output", not full_requests and props["live"] != 2, full_requests)
    Decoder.damaged = False
    check("clean video triggers a return", until(lambda: len(full_requests) == 1, 2000), full_requests)
    advance(700)
    check("one return", len(full_requests) == 1 and props["live"] == 2, full_requests)


def partialstart():
    connected(); Decoder.luma_only = True; press(2, 1)
    check("the decoder returned partial frames", until(lambda: Decoder.made >= 6, 3000))
    check("startup waits for color data", "at" not in drawn and props["live"] != 2, props)
    Decoder.luma_only = False
    check("the first complete picture starts playback", until(lambda: props["live"] == 2, 900) and drawn.get("at") == place_of(10, 56, 748, 856), props)


def visiblebytes():
    connected(); live(); advance(1300)
    check("padded rows allow the visible byte count", drawn["n"] > 40, drawn["n"])


def partialcamera():
    camera_tile()
    Decoder.luma_only = True
    before = Decoder.made
    Car.menu(6)
    check("partial frames arrived after the camera", until(lambda: Decoder.made >= before + 10, 2200))
    advance(350)
    check("no return to fullscreen on incomplete frames", not full_requests and props["live"] != 2, full_requests)
    Decoder.luma_only = False
    check("one return after a complete frame", until(lambda: len(full_requests) == 1, 2000), full_requests)
    advance(700)
    check("no duplicate requests", len(full_requests) == 1, full_requests)


def partialdirect():
    put(HOME + "data\\share-good"); connected(); live(); advance(5000)
    check("direct rendering is active", drawn["shared"] and Share.seen[-1] < Share.AT)
    Decoder.luma_only = True; advance(80)
    last, made = drawn["n"], Decoder.made
    advance(300)
    check("direct rendering holds the last good picture and recycles incomplete frames",
          drawn["n"] == last and Decoder.made - made >= 12, (drawn["n"] - last, Decoder.made - made))
    Decoder.luma_only = False; advance(500)
    check("direct rendering resumes without reconnecting", drawn["n"] >= last + 20 and not Share.failed, drawn["n"] - last)


def partialmap():
    Decoder.luma_only = True; map_on(30, way=1)
    check("the map decoder returned partial frames", until(lambda: Decoder.made >= 6, 4000))
    check("no incomplete map reaches the driver display", not Dim.led, len(Dim.led))
    Decoder.luma_only = False
    check("the next complete map can be drawn", until(lambda: len(Dim.led) > 10, 1800), len(Dim.led))


def slowcopy():
    copying(800)


def copying(hold=40):
    connected(); live(); advance(2500); Copy.hold, then = hold, now
    while Copy.hold and now - then < 1000: advance(1)
    check("a picture is just being copied", not Copy.hold); press(2, 0); advance(1500)
    check("the stream is stopped meanwhile: nothing is read from memory that the decoder has got back", Decoder.freed == 1 and not Copy.late, (Decoder.freed, Copy.late))


def copydirect():
    """the same, while the graphics read the decoder's own buffers"""
    put(HOME + "data\\share-good"); connected(); live(); advance(5000)
    check("the pictures come straight from the decoder", drawn["shared"] and Share.seen[-1] < Share.AT); Copy.hold = 40; press(2, 0); advance(2500)
    check("the stream is stopped: nothing is read from memory that the decoder has got back", Decoder.freed == 1 and not Copy.late, (Decoder.freed, Copy.late))


def longline():
    """a line of the log that has no room for the number at its end"""
    start(more=" " + "x" * 1500); check("it is cut off there, and the program goes on", "arguments: 0x00000004" in the_log() and "x" * 900 in the_log(), the_log()[:300])


def maphandles():
    """each time that the map comes, the driver display gets a thread"""
    def handles(): return sum(f == "thread" for f in files.values())
    map_on(60); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props); advance(500); n = handles()
    for _ in range(5): press(4, 0); advance(500); press(4, 60); until(lambda: props["dim"] == 5, 3000); advance(500)
    check("turned off and on five times: it is there again, and no handle of such a thread stays open", props["dim"] == 5 and display_threads() == 6 and handles() <= n, (props, display_threads(), handles() - n))


def mapkill():
    led_aside(); start(); place(4); advance(3000)
    check("the next start gives the driver display back at once, before any iPhone has come", (u32(Dim.DU + 0x220), u32(Dim.DU + 0x224)) == Dim.CAR, hex(Dim.shown()))


def mapleft():
    """the same, but the car hides the layer at first, and shows it again only as the display's own thread is at work for the new map"""
    led_aside(); w32(Dim.DU + 0x11024, 0); start(); place(4); Dim.server(); advance(1500)
    check("it is tried again quietly", the_log().count("libomxr_core.dll") <= 1, the_log().count("libomxr_core.dll"))
    Dim.connect(); Car.connect(); advance(1200); live()
    n = the_log().count("[screen] output 0:"); until(lambda: the_log().count("[screen] output 0:") > n, 15000); w32(Dim.DU + 0x11024, 0x20); advance(2500)
    check("given back once, and then the new map is on show", the_log().count("given back to") == 1 and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (the_log().count("given back to"), hex(Dim.shown())))
    check("what is led aside now is not taken for what the earlier start has left", "has set the layer up again" not in the_log())


def mapend():
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props); advance(1000); took = exits()
    marks = [f for f in os.listdir(real(HOME + "data")) if f.startswith(("map-try", "soft-try", "key-try"))]
    check("closed soon after the map came: no mark says that something went down", not marks, marks)
    check("the driver display is as it was", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before and Dim.pieces == 0, hex(Dim.shown()))
    check("and it does not take long", took < 1500, took)


def ringlater():
    ring = Car.shared.pop("DIPOQUEUEMEM"); connected(); Car.shared["DIPOQUEUEMEM"] = ring; advance(3000)
    Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(3000)
    check("the ring was made only after the iPhone had come: the unit's player gets none of the large pictures either", len(Car.sent) > 50 and Car.played == 0 and Car.player == "waits", (len(Car.sent), Car.played, Car.player))


def map_on(rate, way=0, paired=1, **more):
    Dim.begin(); start(); place(4); advance(300); Dim.server(); advance(500)
    check("off: nothing of the unit is touched for a map", not Dim.led and u32(Dim.SERVER + 0x1C) == Dim.LIB + 0x74540 and Dim.room_at == Dim.ROOM and now_is("dim", "dimRate") == (0, 0), props)
    if way: press(5, way)
    press(4, rate); advance(600)
    check("on: it waits for the iPhone, and is in the library's server", now_is("dim", "dimRate") == (1, rate) and u32(Dim.SERVER + 0x1C) >= Dim.ROOM and u32(Dim.SERVER + 0x24) >= Dim.ROOM, props)
    Dim.connect(paired, **more); Car.connect()
    check("the code that was put there never left its own memory and the library's", not Dim.strayed, Dim.strayed[:5])
    screen = Dim.told["displays"][-1]
    check("the iPhone is told of a second screen, %d a second" % rate, len(Dim.told["displays"]) == 2 and (screen["widthPixels"], screen["heightPixels"], screen["maxFPS"], screen["features"]) == (640, 384, rate, 0), Dim.told)
    check("with its safe area, inside it", (v := screen["viewAreas"][0]) and v["safeArea"]["originXPixels"] + v["safeArea"]["widthPixels"] <= 640 and v["safeArea"]["originYPixels"] + v["safeArea"]["heightPixels"] <= 384 and screen["initialViewArea"] == 0, screen)
    check("and may ask for a map", Dim.told["extendedFeatures"] == ["altScreen", "viewAreas"] and Dim.features["enabledFeatures"] == ["altScreen", "viewAreas"], (Dim.told, Dim.features))
    check("the stream it asks for has an answer, and the middle screen's is left to the library", Dim.answer.get("streams") == [{"type": 111, "dataPort": 7011}], Dim.answer)


def map():
    if NEW:
        Dim.begin(); start(); place(4); Dim.server(); press(4, 60); advance(1500)
        check("with the other DiPO.exe there is no map yet: said, and nothing is touched", now_is("dim") == (-3,) and Dim.room_at == Dim.ROOM and not Dim.led, props)
        Car.connect(); advance(1500); live(); check("CarPlay itself goes on", props["live"] == 2); return
    map_on(60, pictures=100); advance(1200); live()
    check("the map is on the driver display", until(lambda: props["dim"] == 5, 3000) and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (props, hex(Dim.shown())))
    until(lambda: Dim.given == 100, 9000); advance(400)
    check("decoded on the processor: the last picture is on show, as ffmpeg has it", look_at(99) < 4, look_at(99))
    edges = Dim.screen(Dim.shown()); check("above and below it is black", not any(edges[i] for i in range(0, 640 * 40 * 4, 4)) and not any(edges[i] for i in range(640 * 424 * 4, len(edges), 4)))
    check("the car's own pictures were not drawn in", all(Dim.screen(a) == b"\x77" * (640 * 480 * 4) for a in Dim.CAR))
    times = [t for t, a, _ in Dim.led if a == 0x220]
    check("up to 60 are drawn a second, never two within the display's own time", len(times) > 60 and min(b - a for a, b in zip(times, times[1:])) >= 15, (len(times), min((b - a for a, b in zip(times, times[1:])), default=0)))
    check("only the two addresses of the map's layer are written", {a for _, a, _ in Dim.led} == {0x220, 0x224}, {hex(a) for _, a, _ in Dim.led})
    check("the iPhone is told once to show the map, and never asked for a whole picture", [c["type"] for c in Dim.commands] == ["showUI"], Dim.commands)
    check("nothing of the library's is left behind or let go too often", all(v[1] >= 0 for v in Dim.things.values()))
    check("the middle screen has its 60 a second all the while", re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (59|60) drawn", (advance(11000), the_log())[1]), the_log()[-900:])
    check("the log says what the map takes", re.search(r"\[map\] a second: \d+ came, \d+ ready, \d+ drawn", the_log()), the_log()[-900:])
    press(4, 0); advance(500)
    check("off: the driver display is the car's again, as it was", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before and Dim.pieces == 0 and now_is("dim") == (0,), (hex(Dim.shown()), Dim.pieces, props))
    check("CarPlay goes on", props["live"] == 2)


def mapchip():
    map_on(30, way=1); advance(1200)
    check("decoded by the video chip instead", until(lambda: props["dim"] == 5, 4000) and Decoder.use == "used", props)
    n = len(Dim.led); advance(2000); check("30 a second are drawn", 100 <= len(Dim.led) - n <= 130, len(Dim.led) - n)      # two addresses each
    Dim.alive = False; Car.unplug(); advance(1000)
    check("unplugged: the car has its display back", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before and now_is("dim") == (1,), props)
    Dim.server(); advance(200); Dim.connect(); Car.connect(); check("the next connection has the map again", until(lambda: props["dim"] == 5, 6000), props)


def mapretain():
    """The car hides the map and replaces either buffer before our next display tick."""
    map_on(30)
    check("map has both slots", until(lambda: Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), 3500))
    expected = list(Dim.CAR)
    base_reg = Dim.DU + 0x220
    w32(Dim.DU + 0x11024, 0)
    replaced = {"mapretain": (), "mapretainfirst": (0,), "mapretainsecond": (1,),
                "mapretainboth": (0, 1), "mapretainfactory": (0, 1), "mapretainflags": (), "mapretainzero": (1,)}[STORY]
    for slot in replaced:
        if STORY == "mapretainzero": expected[slot] = 0
        elif STORY != "mapretainfactory": expected[slot] = 0x80D00000 + slot * 0x140000
        w32(base_reg + 4 * slot, expected[slot])
    if STORY == "mapretainflags":
        for offset in (0, 4): w32(base_reg + offset, u32(base_reg + offset) | 3)
    Dim.led.clear()
    advance(600)
    actual = [u32(base_reg), u32(base_reg + 4)]
    check("only our slots return to factory buffers", actual == expected, (actual, expected))
    check("no write to a slot Sensus already reclaimed", not any(a in [0x220 + 4 * i for i in replaced] for _, a, _ in Dim.led), Dim.led[:5])
    check("handoff releases the map surface without showing it again", not Dim.pieces and not u32(Dim.DU + 0x11024), Dim.pieces)


mapretainfirst = mapretainsecond = mapretainboth = mapretainfactory = mapretainflags = mapretainzero = mapretain


def maprecoverzero():
    """The unit cleared the second slot after an interrupted run."""
    led_aside()
    w32(Dim.DU + 0x224, 0)
    start(); place(4); advance(3000)
    check("the old map was released", Dim.shown() == Dim.CAR[0], hex(Dim.shown()))
    check("startup leaves the cleared slot alone", not u32(Dim.DU + 0x224) and
          not any(a == 0x224 for _, a, _ in Dim.led), Dim.led[:5])


def mapkeys():
    map_on(30, paired=0, pictures=20); advance(2500)
    check("an iPhone with the older kind of key", props["dim"] == 5 and look_at(19) < 4, (props, look_at(19)))


def mapalign():
    """Watch the software decoder save the eight 64-bit registers in back.S."""
    # soft_mark saves ten words before vstmia r0, {d8-d15}.
    signature = bytes.fromhex("ec46 a0e8f05f 80ec108b 0020 7047")
    image = uc.mem_read(base, struct.unpack_from("<I", exe, opt + 56)[0])
    check("one soft_mark in the packaged executable", image.count(signature) == 1)
    save = base + image.index(signature) + 6
    targets = []

    def watch(_uc, _pc, _size, _):
        targets.append(arg(0))

    uc.hook_add(UC_HOOK_CODE, watch, begin=save, end=save)
    map_on(30, pictures=20)
    check("twenty map frames sent", until(lambda: Dim.given == 20, 4000))
    advance(500)
    check("final frame decoded", look_at(19) < 4, look_at(19))
    if VERBOSE:
        print("D8-D15 saves", len(targets), sorted(set(hex(a) for a in targets)))
    check("registers saved on each decode", len(targets) >= 20, len(targets))
    check("64-bit saves start on eight-byte boundaries", all(a % 8 == 0 for a in targets),
          sorted(set(hex(a) for a in targets)))


def mapread():
    """Count loads in the middle of the compressed map slot after the initial IDR."""
    map_on(30, pictures=20)
    check("four pictures sent", until(lambda: Dim.given == 4, 4000))
    advance(20)
    slots = [a for a, n in sizes.items() if n == 65536 and bytes(uc.mem_read(a, 5)) == b"\0\0\0\1\x41"]
    check("one warm slot with a P slice", len(slots) == 1, slots)
    # The emulator supplies memcpy, so count its copies separately from
    # direct ARM reads. Each remaining P slice spans the window at 64..127.
    slot = slots[0]
    copies, loads = [], []

    def copy(_uc, _pc, _size, _):
        if arg(1) == slot and arg(2) >= 128:
            copies.append(arg(2))

    def read(_uc, _kind, _addr, size, _value, _):
        loads.append(size)

    memcpy = by_name["memcpy"]
    uc.hook_add(UC_HOOK_CODE, copy, begin=memcpy, end=memcpy)
    uc.hook_add(UC_HOOK_MEM_READ, read, begin=slot + 64, end=slot + 127)
    uc.ctl_flush_tb()  # include code executed before the slot was allocated
    check("sixteen more pictures sent", until(lambda: Dim.given == 20, 2000))
    advance(500)
    check("decoded the final map", look_at(19) < 4, look_at(19))
    check("one input copy per picture", len(copies) == 16, copies)
    check("no repeat scan of the compressed slot", not loads, sum(loads))


def maplog():
    """Only the driver map is playing, so no center decoder samples appear."""
    map_on(60, pictures=100)
    check("received the test map", until(lambda: Dim.given == 100, 9000), Dim.given)
    advance(500)
    log = the_log()
    check("map decoder keeps its performance report", "[video] on the processor: 100 pictures" in log and look_at(99) < 4, props)
    details = [s.split("[video] ")[1] for s in log.splitlines()
               if "[video] picture " in s or "[video] map input " in s]
    check("only three size and timing samples without picture contents",
          len(details) == 3 and all(re.fullmatch(r"map input %d, \d+ bytes, time \d+" % i, s)
                                    for i, s in enumerate(details)), len(details))


def map_burst(word, duration):
    """A slow first decode can leave a temporary backlog on the center display."""
    map_on(30); advance(1200); live()
    check("driver map ready before interruption", until(lambda: props["dim"] == 5, 3000), props)
    advance(4000)
    n = the_log().count("[ring] settings in")
    Car.menu(word); advance(duration)
    check("camera or call has priority", props["lent"] == 1 and not full_requests, props)
    Car.menu(3)
    check("center video restarts", until(lambda: the_log().count("[ring] settings in") > n, 6000), props)
    Decoder.delay = 390
    advance(390)
    Decoder.delay = 0
    advance(4000)
    check("a brief backlog leaves both screens active", now_is("dim", "live") == (5, 2)
          and "falls behind" not in the_log(), props)


def mapburst(): map_burst(0, 2700)
def maplongburst(): map_burst(0, 6000)
def mapcallburst(): map_burst(1, 4000)


def mapslow():
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props)
    advance(4000); Decoder.delay = 25; then = now; behind = until(lambda: props["dim"] == -5, 3000); Decoder.delay = 0; advance(100)
    check("the middle screen falls behind: the map goes, the car has its display back", behind and bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before, props)
    check("before any of the middle screen's pictures is lost", "a picture is lost" not in the_log() and Car.says == [3], (Car.says, now - then))
    n = len(Dim.led); advance(3000); check("and it stays away, while CarPlay goes on", len(Dim.led) == n and now_is("dim", "live") == (-5, 2), props)
    Decoder.delay = 25; until(lambda: "not decoded any more either" in the_log(), 1500); Decoder.delay = 0; advance(2000)
    check("once more: it is not decoded any more either, and CarPlay goes on", "not decoded any more either" in the_log() and props["live"] == 2 and "a picture is lost" not in the_log(), the_log()[-600:])
    Dim.alive = False; Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect(); advance(1200); press(2, 1)
    check("the iPhone's next connection has it again", until(lambda: props["dim"] == 5, 6000), props)


def mapother():
    Dim.begin(); start(); place(4); Dim.server(); press(4, 30); advance(1500)
    check("another DipoClient.dll is not touched", now_is("dim") == (-3,) and Dim.room_at == Dim.ROOM and u32(Dim.SERVER + 0x1C) == Dim.LIB + 0x74540, props)


def mapdown():
    [put(HOME + "data\\" + f) for f in ("dim-60", "map-try", "map-try-2")]; Dim.begin(); start(); place(4); Dim.server(); advance(1500)
    check("the unit went down twice as the iPhone connected: the map is left off", now_is("dim") == (-1,) and Dim.room_at == Dim.ROOM and not os.path.exists(real(HOME + "data\\dim-60")), props)


def lose():
    """the app is behind by more than the ring has: the pictures in between are gone"""
    at = Dim.ROOM + bytes(uc.mem_read(Dim.ROOM, 8192)).index(Dim.settings) + 512; w32(at, u32(at) + 0x200000)
def lost_one(answers):
    map_on(60); advance(1200); live(); until(lambda: props["dim"] == 5, 3000); advance(1500)
    Dim.answers = answers; lose(); check("a picture of the map is gone: that is noticed", until(lambda: "a whole one is needed" in the_log(), 500), the_log()[-600:])
def asked_for(): return [c for c in Dim.commands if c["type"] == "forceKeyFrame"]


def map_pause(word, waiting=False, follow=False, unplug=False):
    map_on(60); advance(1200); live()
    check("both displays ready", until(lambda: props["dim"] == 5, 3000), props)
    advance(1500); Dim.answers = "nothing"
    if waiting:
        lose()
        check("one unanswered map request before parking", until(lambda: len(asked_for()) == 1, 1000), Dim.commands)
    Car.menu(word); advance(500)
    check("the car owns the screen", props["lent"] == 1, props)
    if not waiting: lose()
    advance(2400)
    if follow: Car.menu(1)
    advance(4900)
    check("no extra map request while the car owns the screen", len(asked_for()) == int(waiting), asked_for())
    check("no fullscreen request during the interruption", not full_requests, full_requests)
    if unplug:
        Dim.alive = False; Car.unplug(); advance(5000)
        check("no pending request survives an unplug", not asked_for() and not full_requests, (asked_for(), full_requests))
        return
    Dim.answers = "map"; Car.menu(6); advance(2200)
    check("no request during the return interval", len(asked_for()) == int(waiting), asked_for())
    check("one request after return restores the map", until(lambda: props["dim"] == 5 and props["live"] == 2, 4000)
          and len(asked_for()) == int(waiting) + 1, (props, asked_for(), the_log()[-450:]))
    advance(3000)
    check("no repeat or false wrong-screen warning", len(asked_for()) == int(waiting) + 1 and "of the middle screen instead" not in the_log(), asked_for())


def mappark(): map_pause(0)
def mapcall(): map_pause(1)
def mapdark(): map_pause(4)
def mapchain(): map_pause(0, follow=True)
def mapwaiting(): map_pause(0, waiting=True)
def mapexit(): map_pause(0, unplug=True)


def map_after_pause(answer, count, cause):
    lost_one("nothing")
    check("a request was outstanding", until(lambda: len(asked_for()) == 1, 500), asked_for())
    Car.menu(0); advance(3200)
    Dim.answers = answer; Car.menu(6); advance(13000)
    check("normal limits still apply after the camera", len(asked_for()) == count and cause in the_log()
          and props["dim"] == 2 and props["live"] == 2, (props, asked_for(), the_log()[-600:]))


def mapbudget(): map_after_pause("nothing", 3, "no whole picture came")
def mapbadreply(): map_after_pause("middle", 2, "of the middle screen instead")


def mapback():
    lost_one("map")
    check("the map comes back, without a new connection", until(lambda: props["dim"] == 5, 4000) and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), props)
    check("asked once, and for the map's screen", asked_for() == [{"type": "forceKeyFrame", "params": {"uuid": Dim.told["displays"][-1]["uuid"]}}] and "a whole picture came" in the_log(), Dim.commands)
    check("the code that asks never left its own memory and the library's", not Dim.strayed, Dim.strayed[:5])
    advance(1500); lose(); check("and a second time", until(lambda: len(asked_for()) == 2, 5000) and (advance(500), props["dim"])[1] == 5, (props, Dim.commands))
    check("CarPlay goes on, and nothing is left behind", props["live"] == 2 and "a picture is lost" not in the_log() and not os.path.exists(real(HOME + "data\\key-try")), props)
    lose(); advance(50); Dim.alive = False; Car.unplug(); n = len(asked_for()); advance(5000); check("an iPhone that is gone is not asked", len(asked_for()) == n, asked_for())


def mapwrong():
    lost_one("middle")
    check("a picture of the middle screen comes instead: it says to connect again", until(lambda: props["dim"] == 2, 4000) and "of the middle screen instead" in the_log(), props)
    advance(8000); check("it was asked once, and never again", len(asked_for()) == 1, len(asked_for()))
    check("the car has its display back, and CarPlay goes on", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before and props["live"] == 2, props)


def mapdeaf():
    lost_one("nothing")
    check("no whole picture comes: it says to connect again", until(lambda: props["dim"] == 2, 9000), props)
    advance(8000); check("it was asked three times, and no more", len(asked_for()) == 3 and props["live"] == 2, len(asked_for()))
    Dim.answers = "map"; Dim.alive = False; Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect()
    check("the next connection has the map again", until(lambda: props["dim"] == 5, 6000), props)


def maptaken():
    map_on(30); advance(1200); until(lambda: props["dim"] == 5, 3000); advance(500)
    slowest = 0
    for i in range(130):
        w32(Dim.DU + 0x220, *Dim.CAR); then = now
        while Dim.shown() in Dim.CAR and now - then < 500: advance(5)
        slowest = max(slowest, now - then); advance(150)
    check("the car takes its layer back, again and again: each time it is ours within a moment", slowest <= 20 and props["dim"] == 5, slowest)
    check("which the log says, but not every time", 5 <= len(re.findall("the car has set the layer up again", the_log())) <= 12, len(re.findall("the car has set the layer up again", the_log())))
    check("the car's own pictures were not drawn in", all(Dim.screen(a) == b"\x77" * (640 * 480 * 4) for a in Dim.CAR))
    Car.put(0xD03B0, 0x206000); Car.put(0x206008, 1); advance(300); check("the iPhone guides a route", now_is("route") == (1,), props)
    Car.put(0x206008, 2); advance(300); check("the car's own navigation has taken over", now_is("route") == (2,) and "guided by the car's own navigation" in the_log(), props)
    press(4, 0); advance(500); check("off: the display is as it was", bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before, hex(Dim.shown()))


def mapshort():
    """Core 2aece26f. Reconnect the cable before the 20-second startup guard clears."""
    rate = 60 if STORY == "mapshort60" else 30
    saved = HOME + "data\\dim-" + str(rate)
    put(saved)
    Dim.begin(); start(); place(4); Dim.server(); advance(1000)
    success = STORY in ("mapshort", "mapshort60")
    for attempt in range(5 if success else 4):
        if STORY == "mapbriefempty": Dim.info()
        else: Dim.connect(pictures=6)
        if STORY == "mapbriefpending": Car.put(Car.SESSION, 3)
        else: Car.connect()
        advance(1800)
        if props["dim"] == -1: break
        if STORY != "mapbriefempty":
            check("short session draws a map", props["dim"] == 5 and
                  Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (attempt, props))
        check("the startup guard remains armed", os.path.exists(real(HOME + "data\\map-try")), attempt)
        Dim.alive = False; Car.unplug(); advance(4100); Dim.server(); advance(300)
    if success:
        check("five short working connections keep the chosen map rate",
              attempt == 4 and now_is("dim", "dimRate") == (1, rate) and os.path.exists(real(saved)),
              (attempt, props, the_log()[-500:]))
        end_it()
        check("clean exit clears the startup guard", not os.path.exists(real(HOME + "data\\map-try")))
    else:
        check("four attempts without a connected phone and live map still disable DIM",
              attempt == 3 and props["dim"] == -1 and not os.path.exists(real(saved)), (attempt, props))


mapshort60 = mapbriefempty = mapbriefpending = mapshort


def maptries():
    put(HOME + "data\\key-try"); put(HOME + "data\\dim-60"); Dim.begin(); start(); place(4); Dim.server(); advance(1000)
    check("the last start ended while it asked for a whole picture: noted, so it does not ask", os.path.exists(real(HOME + "data\\key-bad")) and not os.path.exists(real(HOME + "data\\key-try")))
    check("it is remembered from the last start", now_is("dim", "dimRate") == (1, 60) and u32(Dim.SERVER + 0x1C) >= Dim.ROOM, props)
    for _ in range(5):
        if len(Dim.info()["displays"]) < 2: break
        advance(6000)
    check("an iPhone that never gets connected with it: turned off by itself", now_is("dim") == (-1,) and len(Dim.info()["displays"]) == 1, props)


# Adapted from alew3/Sensus-CarPlay-Core PRs 19 and 21 (GPL-2.0).
def nextphone():
    start(before=lambda: [(Car.tell(), Car.unplug()) for _ in range(2)]); place(4); press(1, 1); advance(900)
    check("iPhones came and went before the app was started: the size is set all the same", told() == Car.OURS[:4] and picture_size() == Car.OURS, (told(), picture_size()))
    press(2, 1)
    for i in range(3):
        if i: Car.unplug(); advance(1500)
        Car.connect(); check("it gets the full size, and is shown", Car.size == (748, 856) and until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 6000), (Car.size, props))
    check("the log says at each connection how many screens there are, for a car to show whether it is so", [int(n) for n in re.findall(r"keeps (\d+) screens .*? iPhones are told, \w+: \d+x\d+\. The client's own", the_log())] == [2, 3, 4, 5], the_log()[-900:])
    end_it(); check("the page is ended: the next iPhone gets the car's own size", picture_size() == Car.UNIT and told() == Car.UNIT[:4], (picture_size(), told()))


def its_memory(): return next(bytes(uc.mem_read(a, end + 1 - a)) for a, end, _ in uc.mem_regions() if a == base)


def goes(by_force=False):
    """the app goes, and its threads with it. What it has put into DiPO.exe stays, and so does the thread there that reads the map's stream"""
    global came, updates
    timers.clear()
    if not by_force: threads.append(gui); gui.wake, gui.then = now, lambda: 0; until(lambda: gui not in threads)
    threads[:] = [t for t in threads if Dim.ROOM <= t.pc < Dim.END]; came = updates = 0
    for x in (pending, born, held, locks): x.clear()


def opens(memory):
    """after goes(): the app is opened again, with its memory as it was before the first start. The car's programs have gone on"""
    global gui
    uc.mem_write(base, memory); props.clear(); links.clear(); cmd = alloc(256); wput(cmd, '0x00000004 %s "" "" 0:3:1:0:0x0a:2' % APP_ID)
    gui = Thread(base + entry, (1, 0, cmd), "first thread"); run(gui); advance(3500); place(4); advance(1000)


def leaves(): Dim.alive = False; Car.unplug(); advance(1000)


def told_then(what):
    """a phone is told of the second screen, then something happens, then it goes on to connect"""
    told = Dim.info(); what(); Dim.session(1); features = Dim.setup({"sourceVersion": "1"}); answer = Dim.setup({"streams": [{"type": 110}, {"type": 111, "streamConnectionID": 0x1122334455667788}]})
    check("a phone that was told of the map just before is answered all the same", len(told["displays"]) == 2 and features.get("enabledFeatures") == ["altScreen", "viewAreas"] and answer.get("streams") == [{"type": 111, "dataPort": 7011}], (told, features, answer))
    Dim.alive = True; advance(100); leaves()


def the_cars_own():
    """whoever connects now, while the library still has the same server, as with an adapter for CarPlay without a cable, which stays plugged in"""
    Dim.connect(); check("an iPhone is told what the car itself says, and answered nothing else", (Dim.told, Dim.features, Dim.answer) == ({"displays": [{"uuid": "the middle screen"}]}, {}, {}), (Dim.told, Dim.features, Dim.answer))
    told = Dim.info(); Dim.session(1); Dim.setup({"sourceVersion": "1"}); Dim.setup({"streams": [{"type": 110}]}); Car.connect(); advance(1200)
    if len(told["displays"]) > 1: Car.size = (640, 384)                      # as in the log of a car: told of two screens, the adapter has the first one drawn in the second one's size
    Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(3000)
    check("with an adapter the car's own CarPlay page has a picture that it can show", Car.size == (748, 480) and Car.player != "failed" and Car.played > 100, (Car.size, Car.player, Car.played))


def mapstale():
    """the iPhone with the map was unplugged, which its stream does not notice, and an adapter for CarPlay without a cable is there, which asks for no map"""
    memory = its_memory(); map_on(60, pictures=110); check("the map is there", until(lambda: props["dim"] == 5, 4000), props); advance(4000); goes(); opens(memory)
    check("opened again while the iPhone sends its map: that is there at once", now_is("dim") == (5,) and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (props, hex(Dim.shown()))); advance(4000); Car.unplug(); advance(1000); Dim.server(); advance(200)
    told = Dim.info(); Dim.session(1); Dim.setup({"sourceVersion": "1"}); Dim.setup({"streams": [{"type": 110}]}); Car.connect(); advance(1200); check("the adapter is told of the map, but does not ask for it", len(told["displays"]) == 2 and props["dim"] != 5, (told, props))
    old = lambda: now_is("dim") != (2,) or bytes(uc.mem_read(Dim.DU, 0x70000)) != Dim.before
    goes(); opens(memory); check("the app is opened again: the iPhone's old map is not shown, it says to connect again", not old(), (props, hex(Dim.shown())))
    goes(); lose(); opens(memory); advance(3000); check("nor is the iPhone, which is gone, asked for a whole picture if the old map's first one is gone too", not old() and not asked_for(), (props, asked_for()))


def mapleaves():
    """the app is closed, and CarPlay is the car's own page's again"""
    map_on(60, pictures=20); advance(1200); leaves(); told_then(goes); the_cars_own()


def mapcut():
    """the app is ended by force, so it cannot say that it goes. full-try: it leaves the picture's size alone, which nobody would put back"""
    put(HOME + "data\\full-try"); map_on(60, pictures=20); advance(20000); leaves()
    Dim.connect(pictures=20); check("while the app is there an iPhone is told of the map, however long that is", len(Dim.told["displays"]) == 2, Dim.told); advance(1000); leaves()
    told_then(lambda: goes(by_force=True)); advance(15000); the_cars_own()


def the_map_is_there(when):
    Dim.connect(); Car.connect(); check(when, until(lambda: props["dim"] == 5, 6000) and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (Dim.told, props)); leaves()


def mapcomes():
    """the app is opened again, and the unit has not restarted in between. The iPhone that had the map is gone, which its stream does not notice, and another is there"""
    memory = its_memory(); map_on(60, pictures=110); check("the map is there", until(lambda: props["dim"] == 5, 4000), props); advance(4000); room = Dim.room_at; goes(); opens(memory)
    check("opened again while the iPhone sends its map: that is there at once", now_is("dim") == (5,) and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12C000), (props, hex(Dim.shown()))); advance(4000); goes(); Car.unplug(); advance(1000)
    told = Dim.info(); Dim.session(1); Dim.setup({"sourceVersion": "1"}); Dim.setup({"streams": [{"type": 110}]}); Car.connect(); advance(1200)
    check("the app is closed: an iPhone is not told of a map", len(told["displays"]) == 1, told); opens(memory)
    check("opened again: it does not show the map of the one before, but says to connect again", now_is("dim") == (2,) and bytes(uc.mem_read(Dim.DU, 0x70000)) == Dim.before, (props, hex(Dim.shown()))); leaves()
    the_map_is_there("then the iPhone has the map on the driver display"); check("with what is in DiPO.exe already", Dim.room_at == room, Dim.room_at - room)


def mapolder():
    """the app was updated: what the older version has put into DiPO.exe is there until the unit restarts, and offers the map for ever"""
    memory = its_memory(); map_on(60); advance(1200); leaves(); goes()
    on = Dim.ROOM + bytes(uc.mem_read(Dim.ROOM, 8192)).index(b"maps:/car") - 8; w32(on, int(now) + 0x7F000000); w32(Dim.ROOM, 0x50414D34)      # "on" is right before the map's address, and the version is first of all
    check("the older version's does so though its app has gone", len(Dim.info()["displays"]) == 2); opens(memory)
    the_map_is_there("the new version's takes its place at once: the next iPhone has the map, though nothing was unplugged"); goes()
    check("the app is closed: an iPhone is not told of a map any more", len(Dim.info()["displays"]) == 1)


marks = lambda: sorted(f for f in os.listdir(real(HOME + "data")) if f.startswith("share"))
good_rows = lambda: all(row in {bytes((7 * i + k) % 251 for i in range(748)) for k in range(251)} for row in rows)
def end_it(): timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)


def share():
    connected(); live(); advance(16000)
    check("without handing over it is faster, so it stays", drawn["shared"] and re.search(r"shared memory: 0\.\d ms for each picture, it was \d\.\d: used from now on", the_log()) and marks() == ["share-good"], (marks(), re.findall(r".*\[(?:shared|draw)\].*", the_log())))
    n, t = len(drawn["into"]), drawn["n"]; late.clear(); advance(3000)
    check("nothing is handed over any more, and every picture is drawn at once", len(drawn["into"]) == n and drawn["n"] - t > 170 and max(late) < 1, (len(drawn["into"]) - n, drawn["n"] - t))
    check("each picture is whole, and none is written that the graphics may still read", good_rows() and not Share.failed and len(Share.seen) > 300, (len(Share.seen), Share.failed[:5]))
    place(3); advance(1500); check("in the tile too", drawn["shared"] and drawn["at"] == place_of(8, 320, 748, 576), drawn)
    Car.unplug(); advance(1500); Car.connect(); place(4); check("and with the next connection", until(lambda: props["live"] == 2, 9000) and (advance(500), drawn["shared"])[1], props)
    end_it(); check("the app ends: all of it goes back to the unit", not Share.pieces and not Share.images and marks() == ["share-good"] and "exit 0" in the_log(), (Share.pieces, Share.images, marks()))


def shareknown():
    put(HOME + "data\\share-good"); connected(first_size=False); live((10, 56 + 188, 748, 480)); advance(1000)
    check("known to be good: used from the first moment, with red and blue as these graphics have them, for the small picture too", drawn["shared"] and len(drawn.get("into", [])) < 9 and "order 1" in the_log() and good_rows(), re.findall(r".*\[shared\].*", the_log()))
    advance(2000); check("no trying out in turn", "finished" not in drawn and marks() == ["share-good"] and not Share.failed, (drawn, marks()))


def shareother():
    connected(); live(); advance(12000)
    check("graphics that read it in another way: found out before anything of it is seen, and it goes on as before", not drawn["shared"] and not Share.seen and not Share.pieces and "dots are wrong" in the_log() and drawn["n"] > 600, re.findall(r".*\[shared\].*", the_log()))


def sharedown():
    [put(HOME + "data\\" + f) for f in ("share-good", "share-try")]; connected(); live(); advance(9000)
    check("the last start ended with it: not used this time", not Share.seen and not drawn["shared"] and marks() == ["share-good", "share-try-2"], marks())


def sharetwice():
    [put(HOME + "data\\" + f) for f in ("share-good", "share-try", "share-try-2")]; connected(); live(); advance(9000)
    check("twice: never again", not Share.seen and "share-bad" in marks() and "share-try" not in marks() and "share-try-2" not in marks(), marks())


def direct():
    put(HOME + "data\\share-good"); connected(); live(); advance(5000); seen = lambda: Share.seen[-1] < Share.AT
    check("shared memory is known to be good: after it come the decoder's own buffers, once one was read as it should be", drawn["shared"] and seen() and "read as they should be, used from now on" in the_log() and "direct-good" in os.listdir(real(HOME + "data")), re.findall(r".*\[shared\].*", the_log()))
    w, n, t = work["written"], len(Decoder.given), drawn["n"]; late.clear(); advance(4000); w, n = (work["written"] - w) / (len(Decoder.given) - n), len(Decoder.given) - n
    check("nothing is copied any more, and every picture is drawn at once", w < 60000 and n > 230 and drawn["n"] - t > 230 and max(late) < 1, (w, n, drawn["n"] - t, max(late)))
    ages = [int(x) for x in re.findall(r"a picture is decoded (\d+) ms after it came", the_log())]
    check("the decoder keeps no picture back until the next one comes", "as they are decoded: 0, it was 1" in the_log() and ages and max(ages) < 10, ages)
    check("each picture is whole; the decoder never gets a buffer that is on the screen or was until just now", good_rows() and not Share.failed, Share.failed[:5])
    place(3); advance(1500); check("in the tile too", seen() and drawn["at"] == place_of(8, 320, 748, 576), drawn["at"])
    place(2); advance(3000); check("off the screen: the graphics let go of the buffers before they are gone", Decoder.freed == 1 and not [a for a in Share.images.values() if a < Share.AT], Share.images)
    check("the mark for bad ends is gone", "direct-try" not in marks(), marks())
    place(4); check("back again: the new decoder's buffers", until(lambda: props["live"] == 2, 6000) and (advance(2500), seen())[1] and the_log().count("read as they should be") == 2, re.findall(r".*\[shared\].*", the_log()))
    check("and no mark while it is used again: the power may go at any time", "direct-try" not in marks(), marks())
    Car.unplug(); advance(2000); Car.connect(); check("and after the iPhone was unplugged", until(lambda: props["live"] == 2, 9000) and (advance(3500), seen())[1], props)
    for _ in range(3): Car.menu(0); advance(1500); Car.menu(6); advance(4000)
    check("and after the camera, three times", props["live"] == 2 and good_rows() and not Share.failed, (props, Share.failed[:5]))
    end_it(); check("the app ends while it is so: all is given back", not Share.pieces and not Share.images and "exit 0" in the_log() and marks() == ["share-good"] and "direct-try" not in os.listdir(real(HOME + "data")), (Share.pieces, Share.images))


def directother():
    put(HOME + "data\\share-good"); connected(); live(); advance(6000)
    check("graphics that cannot read the decoder's own buffers: found out unseen, and shared memory stays", drawn["shared"] and min(Share.seen) >= Share.AT and "own buffers: not used" in the_log() and all(a >= Share.AT for a in Share.images.values()) and good_rows() and not Share.failed, re.findall(r".*\[shared\].*", the_log()))


def directfew():
    put(HOME + "data\\share-good"); connected(); live(); advance(6000)
    check("a decoder that gives no more buffers: shared memory stays", drawn["shared"] and min(Share.seen) >= Share.AT and "no more than 6 buffers can be had" in the_log() and drawn["n"] > 300, re.findall(r".*\[(?:shared|video)\].*", the_log())[:9])


def directstart():
    [put(HOME + "data\\" + f) for f in ("share-good", "direct-try")]; connected(); live(); advance(6000)
    check("the last start ended with the decoder's own buffers: this one goes without them, but with shared memory", drawn["shared"] and min(Share.seen) >= Share.AT and "direct-try-2" in os.listdir(real(HOME + "data")) and Decoder.ports[1][4] == 6, os.listdir(real(HOME + "data")))


def sorting():
    connected(); live(); advance(5000); ages = [int(x) for x in re.findall(r"a picture is decoded (\d+) ms after it came", the_log())]
    check("a decoder that insists on sorting: pictures all the same, each a picture later", drawn["n"] > 200 and "as they are decoded: 80001019" in the_log() and ages and min(ages) >= 10, (drawn["n"], ages))


def reversing(name, first, wait):
    connected(); live(); advance(2000)
    ours = lambda: not Car.asked_menu and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and props["live"] == 2 and tap()
    for after in (3, 6, 2):
        Car.menu(first); advance(wait); check(name + ": the picture stops, and the page knows why", not Car.stream and props["lent"] == 1, props); n = len(Decoder.given)
        Car.menu(after); advance(300); check("it ends with %d: the page knows" % after, props["lent"] == 2, props)
        advance(2700); check("ours again, and the unit's own page was not asked for", ours() and len(Decoder.given) > n + 60, (props, Car.asked_menu, Car.says, len(Decoder.given) - n))
        advance(2000); check("and that is over", props["lent"] == 0, props); Car.menu(6); advance(3000); check("the menu says 6: still ours", ours(), props)


def reverse(): reversing("the reversing camera", 0, 6000)
def reverse_call(): reversing("a call", 1, 3000)
def reverse_dark(): reversing("a dark screen", 4, 3000)
def reverse_short(): reversing("a short look back", 0, 250)


def reverse_end():
    connected(); live(); advance(2000)
    ours = lambda: not Car.asked_menu and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and props["live"] == 2 and tap()
    Car.menu(0); advance(2000); Car.menu(1); advance(2000); Car.menu(3); advance(3000); check("a call during the camera", ours(), (props, Car.asked_menu))
    Car.menu(0); advance(2000); press(2, 0); advance(1000); check("ended meanwhile: the note is as it was", Car.get(Car.STATUS) == 0 and props["lent"] == 0, (Car.get(Car.STATUS), props))


def early4():
    put(HOME + "data\\dim-60"); put(HOME + "data\\dim-chip"); put(HOME + "data\\map-try"); Dim.begin(); start(); place(3); press(2, 1); advance(500); Dim.server(); advance(500)
    Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); Dim.connect(); advance(400); Car.put(Car.SESSION, 4); Car.first_word(); then = now
    until(lambda: 3 in Car.says, 4000); check("an iPhone that has just connected is asked a second later: at once, the unit's own CarPlay page came", 950 <= now - then <= 1200, now - then)
    check("the choice of the video chip from 0.3.0 does not count any more", until(lambda: props["dim"] == 5, 5000) and "decoding on the processor" in the_log(), props)
    end_it(); check("an orderly end is not taken for one that the map has caused", not [f for f in os.listdir(real(HOME + "data")) if f.startswith(("map-try", "key-try"))], os.listdir(real(HOME + "data")))


def speed():
    """how much the program does for each picture, and for each second without one: read by test_speed.py. Counts, not times: the same on every PC"""
    def code(_uc, _at, size, _): work["code"] += size
    def write(_uc, _kind, _at, size, _value, _): work["written"] += size

    def measure(name, ms):
        for k in work: work[k] = 0
        late.clear(); came_, decoded, shown = len(Car.sent), len(Decoder.given), drawn.get("n", 0)
        advance(ms)
        got = dict(work, seconds=ms / 1000, came=len(Car.sent) - came_, decoded=len(Decoder.given) - decoded, drawn=drawn.get("n", 0) - shown, latest=max(late, default=0))
        print("count", name, json.dumps(got))

    uc.hook_add(UC_HOOK_BLOCK, code, begin=base, end=base + 0xFFFFFF)       # before anything runs: what is translated already is not counted
    uc.hook_add(UC_HOOK_MEM_WRITE, write, begin=HEAP, end=HEAP + HEAP_SIZE - 1)
    uc.hook_add(UC_HOOK_MEM_WRITE, write, begin=Share.AT, end=Share.AT + Share.SIZE - 1)
    put(HOME + "data\\share-good")                          # as it is from the second start on
    start(); place(4); advance(3000); measure("waiting", 4000)
    Car.connect(); advance(1200); live(); measure("first pictures", 500)      # these are copied in both ways in turn, later ones only in the unit's, as time stands still here
    advance(3000); measure("full view", 2000)
    place(3); advance(2000); measure("tile", 2000)
    place(2); advance(4000); measure("closed", 4000)


print("----", CASE)
globals()[STORY]()
broken = [hex(a) for a, n in sizes.items() if bytes(uc.mem_read(a + n, 16)) != b"\xA5" * 16]
check("no write behind a block of memory", not broken, broken)
errors = [x for x in the_log().splitlines() if "ERROR" in x or " there is no " in x]
if STORY in ("menubad", "menumissing", "menuevent"):
    expected = {"menubad": ["queue has another form"], "menumissing": ["there is no shared memory UI_FUNCDB_QUEUE_FUNCTION_07"], "menuevent": []}[STORY]
    expected += ["given up after"]
    check("only expected setup errors", len(errors) == len(expected) and
          all(part in line for part, line in zip(expected, errors)), errors)
    errors = []
if STORY == "touchslow":
    check("only the timeout was reported", len(errors) == 1 and "[touch] input unavailable" in errors[0], errors)
    errors = []
if STORY in ("touchmissing", "touchdll", "touchobject", "touchcancel"):
    count = 1 if STORY == "touchcancel" else 2
    expected = {"touchobject": [], "touchdll": ["IPILib.dll cannot be loaded"]}.get(STORY, ["there is no ?NotifyTouchEvent@"])
    expected = (expected + ["[touch] input unavailable"]) * count
    check("only the expected touch failures were logged",
          len(errors) == len(expected) and all(e in line for e, line in zip(expected, errors)), errors)
    errors = []
if STORY in ("mapbriefempty", "mapbriefpending"):
    check("only the expected DIM shutdown was logged",
          len(errors) == 1 and "[map] turned off: -1" in errors[0], errors)
    errors = []
if STORY == "exitbusy":
    check("only the injected display timeout was logged",
          len(errors) == 1 and "said that 6 is on the screen, but no answer: 1" in errors[0], errors)
    errors = []
if STORY == "ringlater":
    check("only the initial queue lookup missed", len(errors) == 1 and "there is no shared memory DIPOQUEUEMEM" in errors[0], errors)
    errors = []
if VERBOSE: print(the_log())
check("no errors in the log but those expected", STORY in ("mapbudget", "mapbadreply", "mapslow", "mapwrong", "mapdeaf", "mapother", "mapdown", "maptries", "sharedown", "sharetwice", "directstart", "broken", "silent", "busy", "nothing", "gone", "stale", "other", "wrongplaces", "closed", "refused") or CASE == "map_new" or not errors, errors)
sys.exit(1 if fails else 0)
