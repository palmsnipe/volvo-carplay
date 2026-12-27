#!/usr/bin/env python3
# Modified by palmsnipe for Northline on 2026-12-27. See NOTICE.txt and README.md.
"""Runs Northline.exe, the very file for the unit, in an ARM emulator. Or that of your app, if it has the example's shell.cpp and
the same names for what goes between that and the page: APP_PKG=path/to/MyApp/build/pkg

  python build.py && python tests/test_unit.py [story] [-v]        needs: pip install "unicorn>=2"

Windows CE, Qt, OpenGL ES and the decoder are stand-ins, from SensusAuto's tests/emulate.py (GPL 2.0). The unit's CarPlay program, its menu,
its player and the iPhone are stand-ins too, made after what the programs of an IHU 3.2 do. So this shows that the program does what it
should with them, not that the unit behaves like them. Time is made up."""
import os
import json
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

STORIES = ["ambiguous", "parking", "show", "small", "menu", "jam", "silent", "nothing", "gone", "stale", "other", "closed", "refused", "back", "busy", "leave", "own", "faster", "clock", "swipes", "broken", "early", "again", "tile", "smalltile", "rival", "texturefallback"]
STORIES.extend(("renderthrottle", "fpsidle", "noswapsignal", "input28", "render28", "missingswaps", "queuepressure"))
STORIES.extend(("latecallback", "render8"))
DIRECT = ("direct", "directerror", "directslow", "tightpool", "retryerror")
PAIR_TRIAL = ("pairfast", "pairsame", "pairfail")
STORIES.extend((*DIRECT, "extprefix", *PAIR_TRIAL))
if len(sys.argv) < 2 or sys.argv[1] not in STORIES + ["speed"]:
    with ThreadPoolExecutor(min(len(STORIES), os.cpu_count() or 1)) as pool:       # each story is a program of its own
        done = list(pool.map(lambda s: subprocess.run([sys.executable, __file__, s] + sys.argv[1:], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT), STORIES))
    print("".join(d.stdout for d in done), end="")
    sys.exit("FAILED" if any(d.returncode for d in done) else 0)

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_THUMB  # noqa: E402
from unicorn.arm_const import *  # noqa: E402, F403

STORY, VERBOSE = sys.argv[1], "-v" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.abspath(os.environ.get("APP_PKG") or os.path.join(ROOT, "build", "pkg"))      # another app on this core: its build/pkg
UNIT = os.path.join(os.path.dirname(PKG), "test", STORY)
MANIFEST = open(os.path.join(PKG, "ManifestFile.ini"), "rb").read().decode("utf-16")
EXE, APP_ID = re.search(r'ViewProcessName\s*= "([^"]+)"', MANIFEST).group(1), re.search(r"PackageID\s*= (0x\w+)", MANIFEST).group(1)
FPS_KEYS = ("inputFps", "decodeFps", "bufferFps", "requestFps", "drawFps", "videoFps")
TIMING_KEYS = ("queueMs", "waitMs", "uploadMs", "submitMs", "swapMs")
TRANSFER_KEYS = ("ageMs", "copyMs", "yMs", "uvMs", "pairCount", "directFrames")
with open(os.path.join(PKG, "qml", "main.qml"), encoding="utf-8") as page:
    INT_PROPS = set(re.findall(r"^\s*property\s+int\s+(\w+)\b", page.read(), re.M))
    FPS_PROPS = {name for name in INT_PROPS if name.endswith("Fps")}
HAS_FPS = "videoFps" in FPS_PROPS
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
    n = max(8, (n + 7) & ~7)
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
threads, current, stacks, born, pending = [], None, list(range(32)), [], []


class Thread:
    def __init__(self, fn, args, name):
        self.name, self.wake, self.on, self.then, self.waits_for = name, now, None, None, None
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
        if t in threads: threads.remove(t); stacks.append(t.place)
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
files, events, next_handle, locks, last_error, held, soon_done = {}, {}, 100, {}, 0, [], []
props, links, timers, drawn, updates, tiles = {}, {}, {}, {}, 0, []
fps_writes = []
priorities = []
out_at, late, rows = None, [], []
layout = (0, 0, 0, 0, 0, 0, 0)
running, free_mb = ["nk.exe", "QtArbiter.exe", "DiPO.exe", EXE], 2000
owned = []                                                                   # names that other programs have
MAY_WRITE = re.compile(re.escape(HOME) + r"data|^\\UH\d+\\Northline-logs\\Run\d{3}(?:\\view-\d+\.log)?$", re.I)


class Decoder:
    comp, cb, state, ports, buffers, inputs, free_out, given, made, freed, delay, deaf, ready = 0, 0, 1, {}, {0: [], 1: []}, [], [], [], 0, 0, 0, False, 0
    use, open_ = "", 0
    # A buffer is unavailable to GLES as soon as it is returned or released.
    client = {}

    @classmethod
    def recycle(cls, b):
        assert b != Textures.reading, "OMX recycled a picture between the two client-memory uploads"
        cls.client.pop(b, None)


def nv12_fixture():
    """Distinct visible planes, right-edge padding and an eight-row gap before UV."""
    visible, padded = [], bytearray()
    for plane, height in enumerate((856, 428)):
        rows = []
        for j in range(height):
            row = bytes([(j + 53 * plane) % 251]) * 748
            if not j: row = (b"\xc0" if plane else b"\x51") * 8 + row[8:]
            rows.append(row)
            padded.extend(row + b"\xfa" * 20)
        visible.append(b"".join(rows))
        padded.extend(b"\xfb" * (768 * (4 if plane else 8)))
    return visible, bytes(padded)


if STORY in DIRECT:
    visible_planes, padded_picture = nv12_fixture()


class PictureSignal:
    """The GUI timer can still run while an earlier queued picture signal is delayed."""
    delay = 77 if STORY == "latecallback" else 0
    due = None
    queued = delivered = requests = 0

    @classmethod
    def post(cls):
        assert links["came()"][2] == 2, "not queued: it would run on the decoder's thread"
        assert cls.due is None, "more than one queued picture signal in flight"
        cls.queued += 1
        cls.due = now + cls.delay

    @classmethod
    def deliver(cls):
        if cls.due is not None and now >= cls.due:
            cls.due = None
            cls.delivered += 1
            emit("came()")


class Textures:
    """Qt leaves both texture units in use and the second one active."""
    active, bound, alignment = 1, [7, 8], 8
    next_id, error, failed = 11, 0, None
    images, allocations, uploaded, fresh = {}, [], [], []
    last_pair = None
    next_render = 0
    rate = {"render28": 28, "render8": 8}.get(STORY, 0)
    fresh_at = []
    # A valid extension changes Qt's pre-existing pixel-store state. An almost
    # matching name must never authorize touching any of the three parameters.
    qt_unpack = {0x0CF2: 991, 0x0CF3: 2, 0x0CF4: 3} if STORY in DIRECT else {}
    unpack = qt_unpack.copy()
    extensions = (b"GL_EXT_unpack_subimage GL_OES_EGL_image" if STORY in DIRECT else
                  b"GL_EXT_unpack_subimageX XGL_EXT_unpack_subimage GL_OES_EGL_image" if STORY == "extprefix" else b"")
    extension_ptr = extension_queries = 0
    reading, planes = None, set()
    direct_draws, upload_sources = [], {}
    slow_uploads, trial_started = 0, None
    retry_failed = False

    @classmethod
    def check_plane(cls, data, height):
        # Require an exact live decoder address, or one of the packed NV12 planes.
        # In particular, accepting a returned buffer just because its bytes still
        # look intact would mask a lifetime bug.
        uv = cls.active == 1
        origin = data - (768 * 864 if uv else 0)
        owner = next((b for b, base in Decoder.client.items() if base == origin), None)
        if owner is not None:
            assert STORY in DIRECT and cls.failed is None, "unexpected direct upload"
            assert owner not in Decoder.free_out and owner in Decoder.buffers[1]
            assert cls.reading in (None, owner) and cls.active not in cls.planes
            cls.reading = owner
            cls.planes.add(cls.active)
            if len(cls.planes) == 2:
                cls.reading = None
                cls.planes.clear()
        elif STORY in DIRECT or STORY == "extprefix":
            assert sizes.get(data - (748 * 856 if uv else 0)) == 748 * 856 * 3 // 2, "unknown packed plane"
        pixels = (384 if uv else 768) if owner is not None else 0
        if cls.qt_unpack:
            assert cls.unpack == {0x0CF2: pixels, 0x0CF3: 0, 0x0CF4: 0}, (cls.unpack, pixels)
        pitch = 768 if owner is not None else 748
        row = bytes(uc.mem_read(data + pitch * 3, 748))
        if STORY in DIRECT:
            raw = bytes(uc.mem_read(data, pitch * height))
            image = raw if pitch == 748 else b"".join(raw[i:i+748] for i in range(0, len(raw), pitch))
            base = visible_planes[cls.active]
            assert image == base[:3*748] + row + base[4*748:], "damaged visible plane or padding leak"
            assert row == bytes((7 * i + row[0]) % 251 for i in range(748))
        return row, owner

    @classmethod
    def upload(cls, allocate):
        global now
        tex = cls.bound[cls.active]
        fmt, data = arg(6), arg(8)
        assert 11 <= tex < cls.next_id and fmt == (0x1909, 0x190A)[cls.active], (tex, fmt, cls.active)
        assert cls.alignment in (1, 2, 4), "748-byte rows need unpack alignment <= 4"
        if allocate:
            size = (arg(3), arg(4))
            cls.allocations.append((tex, size))
        else:
            size = (arg(4), arg(5))
            assert (arg(2), arg(3)) == (0, 0) and cls.images[tex][:2] == size, (tex, size)
        # A whole nonuniform row includes the 44 bytes after the last 64-byte block.
        row, owner = cls.check_plane(data, size[1])
        if allocate and STORY == "pairfail" and tex >= 15 and cls.failed is None:
            cls.error, cls.failed = 0x0505, (len(cls.fresh), row)
            return
        if allocate and STORY == "texturefallback" and tex >= 13 and cls.failed is None:
            cls.error, cls.failed = 0x0505, (len(cls.fresh), row)   # GL_OUT_OF_MEMORY, once
            return
        if not allocate and STORY in PAIR_TRIAL:
            # Deliberately spend virtual time in the GL calls, not in the
            # preceding read or the swap. The trial accelerates both planes.
            quick = STORY == "pairfast" and cls.trial_started is not None
            now += ((2, 1) if quick else (8, 4))[cls.active]
            if cls.trial_started is None and cls.uploaded: cls.slow_uploads += 1
        if STORY == "directslow" and owner is not None:
            now += 5
        if not allocate and STORY in ("directerror", "retryerror") and owner is not None and cls.reading is None:
            # The first plane succeeded. Both planes must now be retried from
            # staging memory before allowing a draw, with this exact row.
            cls.error, cls.failed = 0x0502, (len(cls.fresh), row)
            cls.uploaded.clear()
            return
        if STORY == "retryerror" and cls.failed and not cls.retry_failed and cls.active == 0:
            assert owner is None and row == cls.failed[1]
            cls.error, cls.retry_failed = 0x0505, True
            cls.uploaded.clear()
            return
        head = bytes(uc.mem_read(data, 8))
        assert head == (b"\x51" if cls.active == 0 else b"\xC0") * 8, (tex, head)
        cls.images[tex] = (*size, row)
        cls.upload_sources[tex] = owner
        cls.uploaded.append(tex)
        if allocate: drawn[fmt] = (*size, head)
        else: rows.append(row)

    @classmethod
    def draw(cls):
        pair = tuple(cls.bound)
        y, uv = (cls.images[t] for t in pair)
        assert y[0] == 748 and uv[:2] == (374, y[1] // 2) and y[2] == uv[2], "Y and UV are from different frames"
        if cls.uploaded:
            assert all(t in cls.uploaded for t in pair), "draw uses a stale texture"
            assert cls.reading is None and len({cls.upload_sources[t] for t in pair}) == 1
            if cls.upload_sources[pair[0]] is not None:
                cls.direct_draws.append(len(cls.fresh))
            cls.fresh.append((pair, y[2]))
            cls.fresh_at.append(now)
            cls.uploaded.clear()
        else:
            assert cls.last_pair == pair, "redraw switched textures without uploading"
        cls.last_pair = pair


def arg(i): return uc.reg_read(R[i]) if i < 4 else u32(uc.reg_read(UC_ARM_REG_SP) + 4 * (i - 4))


def handle(v):
    global next_handle
    next_handle += 4
    files[next_handle] = v
    return next_handle


def changes(path):
    assert MAY_WRITE.match(path), "it writes to " + path
    return real(path)


def find_data(a, d, name):
    p = os.path.join(d, name)
    uc.mem_write(a, b"\0" * 560)
    w32(a, 0x10 if os.path.isdir(p) else 0x80); w32(a + 28, 0, os.stat(p).st_size)
    wput(a + 40, name)


def omx_state(d, new): d.state = new; pending.append((u32(d.cb), (d.comp, 0, 0, 0, new, 0)))


work = dict.fromkeys(("wakes", "calls", "gl", "written", "uploaded", "looks", "log", "code", "redraws"), 0)      # what the program did, for speed()

def on_call(_uc, at, _size, _):
    global updates, last_error, out_at
    n = names[(at - STUBS) // 4]
    if n not in ("EnterCriticalSection", "LeaveCriticalSection"): work["calls"] += 1
    if n[:2] == "gl": work["gl"] += 1
    if n == "memcpy": work["written"] += arg(2)
    elif n == "glTexSubImage2D": work["uploaded"] += arg(4) * arg(5) * {0x1909: 1, 0x190A: 2}.get(arg(6), 4)
    elif n == "ReadProcessMemory": work["looks"] += 1
    elif n == "WriteFile": work["log"] += arg(2)
    r = 0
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
    elif n == "memcpy": uc.mem_write(arg(0), bytes(uc.mem_read(arg(1), arg(2)))); return
    elif n == "Sleep": return pause("Sleep", now + max(1, arg(0)))
    elif n == "CreateEventW": r = handle("event " + (wstr(arg(3)) if arg(3) else "")); events[r] = bool(arg(2))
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
    elif n == "MapViewOfFile": r = Car.shared[files[arg(0)]]
    elif n == "UnmapViewOfFile": assert arg(0) in Car.shared.values(); r = 1
    # files
    elif n == "CreateFileW":
        name, w, how = wstr(arg(0)), arg(1) & 0x40000000, arg(4)
        p = changes(name) if w else real(name)
        try:
            r = handle(open(p, "rb" if not w else "r+b" if how == 3 or how == 4 and os.path.exists(p) else "w+b"))
        except OSError: r, last_error = 0xFFFFFFFF, 2
    elif n == "ReadFile": d = files[arg(0)].read(arg(2)); uc.mem_write(arg(1), d); w32(arg(3), len(d)); r = 1
    elif n == "WriteFile": files[arg(0)].write(bytes(uc.mem_read(arg(1), arg(2)))); w32(arg(3), arg(2)); r = 1
    elif n == "SetFilePointer": files[arg(0)].seek(s32(arg(1)), arg(3)); r = files[arg(0)].tell()
    elif n == "GetFileSize":
        f = files[arg(0)]
        if f.writable(): f.flush()
        r = os.fstat(f.fileno()).st_size
    elif n == "FlushFileBuffers": files[arg(0)].flush(); r = 1
    elif n in ("CloseHandle", "CloseToolhelp32Snapshot", "FindClose"):
        f = files.pop(arg(0), None); r = 1
        if hasattr(f, "close"): f.close()
    elif n in ("DeleteFileW", "MoveFileW", "CreateDirectoryW"):
        p = changes(wstr(arg(0)))
        try: os.remove(p) if n[0] == "D" else os.mkdir(p) if n[0] == "C" else os.rename(p, changes(wstr(arg(1)))); r = 1
        except OSError: pass
    elif n == "GetFileAttributesW": p = real(wstr(arg(0))); r = 0xFFFFFFFF if not os.path.exists(p) else 0x10 if os.path.isdir(p) else 0x80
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
    elif n == "CreateThread": r = handle("thread"); born.append((arg(2), arg(3))); arg(5) and w32(arg(5), 0x500)
    elif n == "CeSetThreadPriority":
        assert files[arg(0)] == "thread"
        priorities.append(arg(1)); r = 1
    elif n == "AddVectoredExceptionHandler": r = 1
    elif n == "LoadLibraryW": r = handle(wstr(arg(0)))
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
        if Car.lives and Car.LOW <= a and a + size <= Car.HIGH: uc.mem_write(arg(2), bytes(Car.mem[a:a + size])); w32(arg(4), size); r = 1
    elif n == "WriteProcessMemory":
        a, size = arg(1), arg(3); assert files[arg(0)] == "DiPO.exe"
        assert a >= 0xC0000, "it writes into the code: %x" % a
        if Car.lives and STORY != "refused": Car.mem[a:a + size] = uc.mem_read(arg(2), size); Car.written.append((a, size)); w32(arg(4), size); r = 1
    elif n == "?NotifyTouchEvent@IPI_DiPO@@SA?AW4IPI_RESULT@@EPAKK@Z":
        assert Car.interface, "IPILib without its object: the program would end here"
        Car.name_finger(arg(0), u32(arg(1)), arg(2))
    # the decoder
    elif n == "OMX_FreeHandle": dec = Decoder; assert dec.comp == arg(0); assert not any(dec.buffers.values()); dec.freed += 1; dec.use = ""
    elif n == "OMX_GetHandle":
        assert cstr(arg(1)) == "OMX.RENESAS.VIDEO.DECODER.H264"
        dec = Decoder; assert not dec.use; dec.use = "used"
        c = dec.comp = alloc(0x80); dec.cb = arg(3); dec.state = 1; dec.inputs = []; dec.free_out = []; dec.buffers = {0: [], 1: []}
        dec.ports = {0: [0x60, 0, 0, 0, 4, 2, 0x80000] + [0] * 17, 1: [0x60, 0, 1, 1, 6, 4, 1 << 20] + [0] * 17}
        if STORY == "tightpool": dec.ports[1][5] = 5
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
                p[:] = struct.unpack("<24I", uc.mem_read(a, 96))
                if p[2]: p[6] = p[14] * p[15] * 3 // 2
    elif n == "omx.allocate":
        b = alloc(0x4C); w32(b, 0x4C, 0, alloc(arg(4)), arg(4)); w32(arg(1), b); dec.buffers[arg(2)].append(b)
        if sum(len(x) for x in dec.buffers.values()) == 10: omx_state(dec, 2)
    elif n == "omx.free":
        assert dec.state == 1
        b = arg(2)
        if arg(1): dec.recycle(b)
        dec.buffers[arg(1)].remove(b)
        for x in (u32(b + 8), b): spare.setdefault(sizes.pop(x), []).append(x)
    elif n == "omx.fill":
        b = arg(1)
        assert b in dec.buffers[1] and b not in dec.free_out, "duplicate or closed output buffer"
        assert current is not gui, "decoder refill on the render thread"
        dec.recycle(b)
        dec.free_out.append(b)
    elif n == "omx.empty": b = arg(1); assert dec.state == 3; dec.inputs.append((bytes(uc.mem_read(u32(b + 8), u32(b + 0x10))), b)); assert u32(b + 0x40) == 0x10
    # Qt
    elif n == "?fromWCharArray@QString@@SA?AV1@PBGH@Z": t = wstr(arg(1), arg(2)); a = alloc(2 * len(t) + 2); wput(a, t); w32(arg(0), a); r = arg(0)
    elif n.startswith("?utf16@"): r = u32(arg(0))
    elif n.startswith("?fromLocalFile"): w32(arg(0), u32(arg(1))); r = arg(0)
    elif n.startswith("?setSource"):
        props["source"] = wstr(u32(arg(1)))
        for key in FPS_PROPS: props[key] = -2 if key == "videoFps" else -1
    elif n == "??0QVariant@@QAA@H@Z": w32(arg(0), arg(1)); r = arg(0)
    elif n == "??0QVariant@@QAA@ABVQString@@@Z": w32(arg(0), u32(arg(1))); r = arg(0)
    # the unit's network framework
    elif n.startswith("?GetInstance@QVICIF"): r = 0x7000F100
    elif n.startswith("?setProperty"):
        key, value = cstr(arg(1)), i32(arg(2))
        props[key] = value
        if key in FPS_KEYS: fps_writes.append((now, key, value))
        r = key not in FPS_KEYS or key in FPS_PROPS   # setProperty returns false for dynamic properties
    elif n.startswith("?rootObject"): r = 0x7000F000
    elif n.startswith("?connect@"):
        signal = cstr(arg(2))[1:]
        connected = not (STORY == "noswapsignal" and signal == "frameSwapped()")
        if connected: links[signal] = (arg(3), cstr(arg(4))[1:], arg(5))
        w32(arg(0), int(connected)); r = arg(0)
    elif n.startswith("?startTimer"): timers[len(timers) + 1] = [arg(1), now + arg(1), arg(0)]; r = len(timers)
    elif n.startswith("?killTimer"): timers[arg(1)][1] = NEVER
    elif n.startswith("?timerId"): r = u32(arg(0))
    elif n.startswith("?update@"): updates += 1; work["redraws"] += 1; PictureSignal.requests += 1
    elif n.startswith("?activate@"): PictureSignal.post()
    elif n.startswith("?exec@"): return pause("exec", NEVER)
    elif n == "?getWidgetAttribute@QIVIBuiltInSystemUI@@QBA?AUSystemUI_LayoutInfo@@XZ": w32(arg(1), *layout); r = arg(1)
    elif n.startswith("?requestGetStartUp"): w32(arg(1), 0, 0, 0, 0); r = arg(1)
    elif n.startswith("?registerApp"): tiles.append(wstr(u32(arg(1))))
    elif n.startswith("??0"): r = arg(0)
    # OpenGL ES
    elif n == "glGetString":
        assert arg(0) == 0x1F03 and current is gui and in_call
        Textures.extension_queries += 1
        if Textures.extensions:
            if not Textures.extension_ptr:
                Textures.extension_ptr = alloc(len(Textures.extensions) + 1)
                uc.mem_write(Textures.extension_ptr, Textures.extensions + b"\0")
            r = Textures.extension_ptr
    elif n == "eglGetCurrentDisplay": r = 0  # Some systems have no EGL display available to the probe.
    elif n in ("glGetShaderiv", "glGetProgramiv"): w32(arg(2), 1)
    elif n == "glGetIntegerv":
        values = {0x0BA2: (0, 0, 768, 1024), 0x0CF5: (Textures.alignment,), 0x84E0: (0x84C0 + Textures.active,),
                  0x8069: (Textures.bound[Textures.active],)}
        if arg(0) in (0x0CF2, 0x0CF3, 0x0CF4):
            assert arg(0) in Textures.unpack, "queried an unsupported unpack parameter"
            values[arg(0)] = (Textures.unpack[arg(0)],)
        w32(arg(1), *values.get(arg(0), (7,)))
    elif n == "glGetVertexAttribiv": w32(arg(2), 0)
    elif n in ("glCreateShader", "glCreateProgram"): r = 5
    elif n == "glGenTextures":
        if STORY in PAIR_TRIAL and Textures.next_id >= 15:
            assert Textures.trial_started is None and Textures.slow_uploads >= 12, Textures.slow_uploads
            Textures.trial_started = len(Textures.fresh)
        w32(arg(1), *range(Textures.next_id, Textures.next_id + arg(0)))
        Textures.next_id += arg(0)
    elif n == "glActiveTexture": Textures.active = arg(0) - 0x84C0
    elif n == "glBindTexture": Textures.bound[Textures.active] = arg(1)
    elif n == "glPixelStorei":
        if arg(0) == 0x0CF5: Textures.alignment = arg(1)
        else:
            assert arg(0) in Textures.unpack, "set an unsupported unpack parameter"
            Textures.unpack[arg(0)] = arg(1)
    elif n == "glTexImage2D": Textures.upload(True)
    elif n == "glTexSubImage2D": Textures.upload(False)
    elif n == "glGetError": r, Textures.error = Textures.error, 0
    elif n.startswith("?setSamples@"): props["samples"] = arg(1)
    elif n == "glUniform3fv": drawn["hole"] = struct.unpack("<3f", uc.mem_read(arg(2), 12))
    elif n == "glUniform2fv": drawn["part"] = struct.unpack("<2f", uc.mem_read(arg(2), 8))
    elif n == "glViewport": drawn["last"] = tuple(arg(i) for i in range(4))
    elif n == "glVertexAttribPointer":
        assert (arg(0), arg(1), arg(2), arg(4)) == (0, 2, 0x1406, 0)   # tightly packed GL_FLOAT xy
        drawn["vertex_ptr"] = arg(5)
    elif n == "glDrawArrays":
        assert arg(0) == 5 and arg(1) == 0 and arg(2) in (4, 6)   # GL_TRIANGLE_STRIP
        drawn["vertices"] = struct.unpack("<%df" % (2 * arg(2)), uc.mem_read(drawn["vertex_ptr"], 8 * arg(2)))
        Textures.draw()
        drawn["at"] = drawn["last"]; drawn["n"] = drawn.get("n", 0) + 1; drawn["when"] = now; out_at is not None and late.append(now - out_at); out_at = None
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


class Car:
    paused = False
    LOW, HIGH, ID, RING = 0x10000, 0x300000, 0x102, 0x70800
    CLIENT, SCREEN, INPUT, THREAD, LIST, TOLD = 0x200000, 0x201000, 0x202000, 0x203000, 0x204000, 0x205000
    UNIT, OURS = (748, 480, 134, 86, 8, 60), (748, 856, 134, 153, 8, 60)
    mem, lives, written, says, asked_menu, asked_phone, fingers, sent, lost = bytearray(HIGH), True, [], [], [], [], [], [], 0
    signalled, woken, locked, waits, todo, busy, slow = False, False, False, False, [], 0, 0
    answers, plays, phone_sends, stream, size, touches = True, True, True, False, None, []
    interface, event_set, player, played = 0, False, "none", 0      # player: "waits" for the ring's event, "reads", "failed", "none"
    shared = {"UI_FUNCDB_SHAREDINFO_MEMORY": SHARED, "UI_FUNCDB_QUEUE_FUNCTION_07": SHARED + 0x8000, "DIPOQUEUEMEM": SHARED + 0x20000}
    LISTED, QUEUE, DATA = SHARED + 4, SHARED + 0x8000, SHARED + 0x20000

    def get(a): return struct.unpack_from("<I", Car.mem, a)[0]
    def put(a, *v): struct.pack_into("<%dI" % len(v), Car.mem, a, *v)

    def begin():
        c, total = Car, 0x811C9DC5
        for i in range(0x1A000 // 4 - 1): total = total * 0x01000193 & 0xFFFFFFFF                      # its code is zeros here, and a last word that makes the sum right
        c.put(0x38000 - 4, total ^ (0x4971FD1F * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF) if STORY != "other" else 1)
        c.put(0xC2ADC, 6); c.put(0xD038C, c.CLIENT); c.put(0xD0390, 1); c.put(0xD03A8, c.SCREEN, c.INPUT); c.mem[0xD03BC] = 1
        c.put(c.CLIENT + 0x2C, 0); c.put(c.CLIENT + 0x3C, c.CLIENT + 0x100); c.put(c.CLIENT + 0x160, *c.UNIT); c.put(c.INPUT + 0xC, 10, 424, 748, 480)
        c.locked, c.waits, c.todo = False, False, []; c.hum()
        w32(c.LISTED + 0x80, 9)
        for i in range(9): wput(c.LISTED + 0x88 + 128 * i, "DIPO" if i == 7 else "PROGRAM%d" % i); wput(c.LISTED + 0x1488 + 128 * i, "EVHANDLER_EVNAME_%d" % i); w32(c.LISTED + 0x2888 + 4 * i, c.ID if i == 7 else 0x200 + i)
        w32(c.QUEUE, 0x10410, 0x10400, 12, 12, 0)                   # as the last call left it
        w32(c.DATA, 0x11435612, 0x70700, 0x70700, 0, 2)             # so that the first pictures go over its end

    def connect():
        """the first iPhone is told what the settings say; that is noted down (_SetupAirPlay), and all that follow are told what is noted"""
        c = Car
        if not c.get(c.CLIENT + 0x2C): w, h, wm, hm, _, rate = struct.unpack_from("<6I", c.mem, c.CLIENT + 0x160); c.put(c.TOLD + 0xC, 8, rate, 0, w, h, wm, hm); c.put(c.CLIENT + 0x2C, c.TOLD)
        c.size = struct.unpack_from("<2I", c.mem, c.TOLD + 0x18); c.put(0xD0390, 2)
        soon_done.append((now + 300, lambda: c.put(0xD0390, 4)))
    def unplug(): Car.put(0xD0390, 1); Car.put(Car.SCREEN + 0x1C, 0); Car.stop()
    def phone(): return Car.get(0xD0390) in (3, 4)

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
            c.locked = True; soon_done.append((now + 2, c.answered)); return
        c.woken = False
        while c.todo and now >= c.busy: c.todo.pop(0)()
        c.woken = bool(c.todo)

    def hum(): Car.woken = True; soon_done.append((now + 700, Car.hum))      # there is always something else for it
    def answered(): Car.signalled = Car.locked = False; Car.waits = True
    def event(what): Car.todo.append(what); Car.woken = True
    def menu(v): Car.waits = False; Car.event(lambda: Car.said(v))      # the menu's own call, with both signals

    def said(v):
        """notifyApplicationScreenStatus"""
        c, before = Car, Car.get(0xC2ADC)
        if v != before:
            owner, popup = c.get(c.SCREEN + 0x1C), c.get(c.SCREEN + 0x58) == 3 and v == 5
            if popup: pass
            elif v in (2, 4, 6): c.car_takes(0)
            elif v in (0, 1): c.car_takes(2)
            elif v == 3 and owner != 3: c.mem[0xD03B9] = 1
            if not popup: c.put(c.SCREEN + 0x58, v)
            c.put(0xC2ADC, v)
        if not c.phone(): return
        c.put(c.INPUT + 0x38, int(v == 3))
        if v == 3 and not c.get(c.INPUT + 8): c.put(c.INPUT + 8, c.THREAD); c.mem[c.THREAD + 0xF0:c.THREAD + 0x100] = c.mem[c.INPUT + 0xC:c.INPUT + 0x1C]; c.put(c.THREAD + 0x108, c.LIST, c.LIST, c.LIST + 2000)
        if c.mem[0xD03B9]:
            c.mem[0xD03B9] = 0
            if not c.mem[0xD03BC] and c.get(0xD0398) == 0: c.asked_phone.append(now); soon_done.append((now + 300, lambda: c.event(c.phone_takes)))
        if v != 3 or not c.mem[0xD03ED]: c.mem[0xD03BC] = 0

    def car_takes(owner): Car.put(Car.SCREEN + 0x1C, owner); Car.stop()

    def phone_takes():
        """notifyModesChanged: the phone has the screen"""
        c = Car
        if not c.phone(): return
        if c.get(c.SCREEN + 0x1C) in (0, 1): c.asked_menu.append(True); c.put(c.SCREEN + 0x1C, 3)      # the menu would switch to the unit's own CarPlay view
        if not c.phone_sends or c.stream: return
        c.stream, c.mem[0xD03ED], c.player = True, 1, "waits"
        assert not u32(c.DATA + 20), "the player would end at once: the last one's stop is still set"
        sent = [0]

        def picture():
            if not c.stream: return
            if c.paused: soon_done.append((now + 20, picture)); return   # static display, still connected
            n = sent[0]; sent[0] += 1
            units = (settings(*c.size) if not n else []) + [(b"\x21" if n else b"\x25") + bytes([1 + (len(c.sent) * 7 + i) % 255 for i in range(200)]) * (n % 7 * 9 + 1 if n else 150) + b"\7" * (n % 4)]
            records = []
            if STORY == "input28" and n and n % 4 == 0:
                # Seven extra SPS/PPS-only records per second must not inflate the input counter.
                records.extend((struct.pack("<Q", 0), b"".join(struct.pack(">I", len(u)) + u for u in settings(*c.size))))
            wait = c.write(*records, struct.pack("<Q", 0), b"".join(struct.pack(">I", len(u)) + u for u in units))      # each with its length in front
            if not wait: c.sent.append(b"".join(b"\0\0\0\1" + u for u in units))
            rate = 28 if STORY == "input28" else (c.get(c.TOLD + 0x10) or 60)
            soon_done.append((now + (wait or 1000 / rate), picture))
        soon_done.append((now + 200, picture))

    def stop():
        c = Car
        if c.stream and c.player == "waits": w32(c.DATA + 20, 1); c.signal(); soon_done.append((now + 40, c.stopped))
        c.stream = False; c.mem[0xD03ED] = 0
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


uc.hook_add(UC_HOOK_CODE, on_call, begin=STUBS, end=STUBS + 0xEFFF)


def decode(d_):
    global out_at
    while d_.state == 3 and d_.inputs and d_.free_out and now >= d_.ready:
        d_.ready = now + d_.delay
        d, b = d_.inputs.pop(0)
        d_.given.append(d)
        pending.append((u32(d_.cb + 4), (d_.comp, 0, b)))
        if d_.deaf: continue
        out, p = d_.free_out.pop(0), d_.ports[1]
        assert out not in d_.client
        d_.client[out] = u32(out + 8)
        if STORY in DIRECT:
            assert p[14:16] == [768, 864] and p[6] == len(padded_picture)
            uc.mem_write(u32(out + 8), padded_picture)
        else:
            for i in range(0, p[14] * p[13], p[14] * 100): uc.mem_write(u32(out + 8) + i, b"\x51" * 8)
            uc.mem_write(u32(out + 8) + p[14] * p[15], b"\xC0" * 8)
        for at in (0, p[14] * p[15]): uc.mem_write(u32(out + 8) + at + p[14] * 3, bytes((7 * i + d_.made) % 251 for i in range(p[14])))      # a row of its own in each picture
        w32(out + 0x10, p[14] * p[15] * 3 // 2); w32(out + 0x38, u32(b + 0x38), u32(b + 0x3C)); w32(out + 0x40, 0x10); d_.made += 1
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
    if signal == "afterRendering()":
        assert (Textures.active, Textures.bound, Textures.alignment) == (1, [7, 8], 8), "Qt's texture state changed"
        assert Textures.unpack == Textures.qt_unpack, ("Qt's unpack state changed", Textures.unpack)
        assert Textures.reading is None, "partial direct upload"


def advance(ms):
    """lets the unit run for this long"""
    global now, updates
    end = now + ms
    while True:
        decode(Decoder)
        Car.round()
        for x in sorted((x for x in soon_done if x[0] <= now), key=lambda x: x[0]): soon_done.remove(x); x[1]()
        while pending: fn, a = pending.pop(0); threads.append(Thread(fn, a, "callback"))
        while born: fn, a = born.pop(0); threads.append(Thread(fn, (a,), "thread at %x" % fn))
        ran = False
        for t in list(threads):
            if t in threads and (t.wake <= now or (t.on and t.on())):
                then, t.on, t.then = t.then, None, None
                run(t, then() if then else None); ran = True
        for i, t in list(timers.items()):
            if t[1] <= now: t[1] = now + t[0]; w32(SCRATCH + 128, i); call(u32(u32(t[2]) + 24), t[2], SCRATCH + 128)
        PictureSignal.deliver()
        if updates and now >= Textures.next_render:
            updates = 0
            emit("afterRendering()")
            if "frameSwapped()" in links and (STORY != "missingswaps" or len(Textures.fresh) % 2 == 0):
                emit("frameSwapped()")
            if STORY == "renderthrottle": Textures.next_render = now + 33
            if Textures.rate: Textures.next_render = now + 1000 / Textures.rate
        if ran and any(t.wake <= now or (t.on and t.on()) for t in threads) or born or pending: continue
        if now >= end: return
        soon = [end] + [t.wake for t in threads if t.wake > now] + [t[1] for t in timers.values() if t[1] > now] + [x[0] for x in soon_done]
        soon += [Decoder.ready] * (Decoder.ready > now)
        if PictureSignal.due is not None and PictureSignal.due > now: soon.append(PictureSignal.due)
        if Textures.rate and updates and Textures.next_render > now: soon.append(Textures.next_render)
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


def start(before=lambda: None):
    global gui, layout
    os.makedirs(real("\\HDD7\\Qt"));
    for old in ("SD2#APL#DiPO.exe", "programs.txt", "copy-0001.log"): put(HOME + "data\\out\\" + old, b"old")
    layout = (8, 320, 748, 576, 8, 499, 3)
    cmd = alloc(256); wput(cmd, '0x00000004 %s "" "" 0:3:1:0:0x0a:2' % APP_ID)
    Car.begin(); before()
    gui = Thread(base + entry, (1, 0, cmd), "first thread")
    check(EXE + " starts", run(gui) == "exec")
    advance(3500)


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
    check("the picture comes, in its place", until(lambda: "at" in drawn, 5000) and drawn["at"] == place_of(*where) and now_is("live", "pictureWidth", "pictureHeight") == (2, where[2], where[3]), (drawn, props))


def check_textures(height):
    expected = {11: (748, height), 12: (374, height // 2), 13: (748, height), 14: (374, height // 2)}
    sizes = {tex: data[:2] for tex, data in Textures.images.items()}
    check("both texture pairs match the %d-row image" % height, sizes == expected, sizes)


def check_strip(where, cutout):
    vertices = drawn.get("vertices", ())
    if cutout:
        x, y = 1 - 2 * 288 / 748, 1 - 2 * 48 / 856
        expected = (-1, 1, x, 1, -1, -1, x, y, 1, -1, 1, y)
    else:
        expected = (-1, -1, 1, -1, -1, 1, 1, 1)
    check(where + (" leaves exactly 288x48 pixels at top right" if cutout else " keeps the complete video quad"),
          len(vertices) == len(expected) and all(abs(a - b) < 1e-6 for a, b in zip(vertices, expected)), vertices)


def check_fps(what, expected, tolerance=0):
    if isinstance(expected, int): expected = (expected,) * len(FPS_KEYS)
    actual = tuple(props.get(key, -1) for key in FPS_KEYS)
    assert len(expected) == len(FPS_KEYS)
    check(what, all(abs(a - b) <= tolerance for a, b in zip(actual, expected)), (FPS_KEYS, actual, expected, fps_writes[-6:]))


def check_slow_render(rate):
    if not HAS_FPS: return
    source, decoded, copied, requested, submitted, swapped = values = now_is(*FPS_KEYS)
    check("input and decoder sustain 60 fps without backpressure",
          abs(source - 60) <= 1 and abs(decoded - 60) <= 1 and props.get("queueBlocked") == 0, values)
    check("copying and requests keep up with the available render slots",
          abs(submitted - rate) <= 1 and abs(swapped - rate) <= 1 and
          submitted - 1 <= requested <= copied + 1 and submitted - 1 <= copied <= decoded + 1, values)


def check_last_picture():
    # The nonuniform row is unique within 251 frames. Check the whole row including its 44-byte tail.
    last = bytes((7 * i + Decoder.made - 1) % 251 for i in range(748))
    check("after input pauses the last decoded picture reaches the screen",
          Decoder.made == len(Car.sent) and Textures.fresh[-1][1] == last, (Decoder.made, len(Car.sent)))


def show():
    connected()
    check("shown on the page: size and iPhone", now_is("car", "size", "live") == (2, 2, 0), props)
    check("only this run's log is there", sorted(os.listdir(real(HOME + "data\\out"))) == ["view-0001.log"])
    check("nothing is said to the unit unasked", not Car.says and not any(a < 0x200000 for a, n in Car.written), (Car.says, Car.written))
    live(); advance(20000)
    check("the unit is told once that CarPlay is on the screen, and its menu is not asked to switch", Car.says == [3] and not Car.asked_menu, (Car.says, Car.asked_menu))
    check("and still knows what the menu itself said", Car.get(0xC2ADC) == 6)
    check("the unit's player gets none of the large pictures, and goes on waiting", Car.played == 0 and Car.player == "waits" and Car.lost == 0, (Car.played, Car.player, Car.lost))
    n = len(Decoder.given)
    check("every picture reaches the decoder, whole and in order, also over the end of the ring", n > 1100 and Decoder.given == Car.sent[:n] and len(Car.sent) - n < 4, (n, len(Car.sent)))
    check("60 a second on the screen, in whole blocks for the decoder", drawn["n"] > 1100 and Decoder.ports[1][12:14] == [752, 864] and drawn[0x1909][:2] == (748, 856), (drawn["n"], Decoder.ports[1]))
    check("each picture is drawn as soon as it is decoded, not at the next look", len(late) > 1100 and max(late[5:]) < 1, (len(late), max(late), sum(late) / len(late)))
    check_textures(856)
    check_strip("full view", False)
    press(4, 1); advance(200); check_strip("optional diagnostics", HAS_FPS)
    press(4, 0); advance(200); check_strip("clean view", False)
    if HAS_FPS:
        check_fps("full view reports the 60 fresh swaps per second", 60, 1)
        check("the page declares the complete transfer and timing counters",
              set(TIMING_KEYS + TRANSFER_KEYS) <= INT_PROPS, INT_PROPS)
        check("instant mock pipeline reports zero elapsed times and two packed texture pairs",
              now_is(*TIMING_KEYS) == (0,) * 5 and now_is(*TRANSFER_KEYS) == (0, 0, 0, 0, 2, 0), props)
    check("null GL extension string retains packed uploads", Textures.extension_queries == 1 and not Textures.direct_draws)
    pairs = [pair for pair, _ in Textures.fresh]
    check("fresh frames alternate between two texture pairs without reallocating",
          len(pairs) > 1100 and len(Textures.allocations) == 4 and all(pair == ((11, 12), (13, 14))[i % 2] for i, pair in enumerate(pairs)),
          (pairs[:8], len(pairs), Textures.allocations[:8]))
    count = drawn["n"]
    emit("afterRendering()"); emit("frameSwapped()")
    check("an extra Qt repaint reuses the last frame without uploading it again",
          drawn["n"] == count + 1 and len(Textures.fresh) == len(pairs) and Textures.last_pair == pairs[-1])
    area = (10, 56, 748, 856)
    check("touches are taken where the picture is", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == area == struct.unpack_from("<4I", Car.mem, Car.THREAD + 0xF0))
    Car.touch(5, (110, 156), (110, 156)); advance(3); press(3, 1); advance(300)
    check("a short tap", Car.touches == [(1, 100, 100), (0, 100, 100)] and Car.fingers == [5], (Car.touches, Car.fingers))
    Car.touches.clear(); way = [(200 + 5 * i, 700 - 10 * i) for i in range(40)]
    Car.touch(5, *way); advance(25); press(3, 1); advance(600)
    check("a swipe of the same finger, from its very start, and nothing of the tap", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    Car.touches.clear(); press(3, 1); advance(1000); check("a press that the unit does not have does nothing", not Car.touches and len(Car.fingers) == 2)
    place(2); advance(1500)
    check_fps("closing the tile clears the sample", -1)
    check("closed, the car takes the screen back, and the phone stops", Car.says == [3, 6] and Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream and Car.get(0xC2ADC) == 6, Car.says)
    check("the touches' place is as before", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == (10, 424, 748, 480) and Decoder.freed == 1 and props["live"] == 0)
    place(4); check("back in full view it goes on by itself", until(lambda: props["live"] == 2, 5000) and Car.says == [3, 6, 3])
    os.makedirs(real("\\UH1")); place(3); advance(7000); advance(4000); check("nothing is written to a stick", not os.listdir(real("\\UH1")))
    folder = "\\UH10\\Northline-logs"
    put(folder + "\\Run001\\view-0001.log", b"keep")
    os.makedirs(real("\\UHfake\\Northline-logs"))
    advance(25000)
    check("old USB session untouched", open(real(folder + "\\Run001\\view-0001.log"), "rb").read() == b"keep")
    check("ignores nonnumeric mount", not os.listdir(real("\\UHfake\\Northline-logs")))
    check("but to one with the folder for it: this log, once, with the speed", (t := open(real("\\UH10\\Northline-logs\\Run002\\view-0001.log"), encoding="latin-1", newline="").read()) and len(t) > 2000 and the_log().startswith(t) and "large pieces" in t and re.search(r"\[delay\] a picture is decoded \d ms after it came \(at most \d+\), and drawn after \d ms", t) and re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (59|60) drawn", t), t[-600:])
    check("direct rendering and swap timing", links["afterRendering()"][2] == links["frameSwapped()"][2] == 1)
    check("frame pacing and copy measurements reach the USB log",
          re.search(r"\[pace\] span=50\d\d fresh=30[01] gaps=30[01] late=0 idle=0 .* pairs=2", t)
          and re.search(r"\[copy\] n=200 .* skipped=0 replaced=0", t), t[-600:])
    check("decoder and picture worker request priorities 246 and 250",
          re.search(r"\[thread\] decoder: .*priority 246", t) and re.search(r"\[thread\] pictures: .*priority 250", t)
          and 246 in priorities and 250 in priorities, priorities)
    if HAS_FPS:
        check("pipeline rates, timings and transfer samples reach the USB log",
              "[pipeline]" in t and "[timing]" in t and t.count("[transfer]") > 1)
    check("DiPO.exe is called with both signals, and let go at once", not Car.waits and max(int(x) for x in re.findall(r"(?:done|taken in) after (\d+) ms", the_log())) < 20, re.findall(r".* after \d+ ms", the_log()))
    Car.unplug(); advance(600)
    check("the player was let go", Car.player == "none")
    good = {bytes((7 * i + k) % 251 for i in range(748)) for k in range(251)}
    check("all pictures are whole, copied in either way", len(rows) > 2000 and all(row in good for row in rows), (len(rows), [i for i, row in enumerate(rows) if row not in good][:20]))
    check("anti-aliasing explicitly off after a successful start", props.get("samples") == 0 and not os.path.exists(real(HOME + "data\\plain-try")), props)


def renderthrottle():
    """60 Hz input and a simulated slow compositor: identify losses after copying."""
    connected(); live(); advance(11500)
    log = the_log()
    pace = re.findall(r"\[pace\] span=(\d+) fresh=(\d+) gaps=(\d+) late=(\d+) idle=(\d+)", log)
    check("a slow GUI is visible in the swap intervals", len(pace) >= 2 and
          all(26 <= int(n)*1000/int(span) <= 31 and n == gaps == late and idle == "0"
              for span, n, gaps, late, idle in pace), pace)
    if pace:
        span, fresh = map(int, pace[-1][:2])
        check_slow_render(round(fresh * 1000 / span))
    check("the decoder keeps up even when the GUI is throttled",
          re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (2[6-9]|30) drawn", log), log[-600:])
    counts = re.findall(r"\[copy\] n=(\d+) .* skipped=(\d+) replaced=(\d+)", log)
    check("each decoder output is either skipped or copied and each copy is drawn or replaced",
          counts and all(360 <= int(n) + int(skip) <= 475 and abs(int(n) - int(lost) - 200) < 3
                         for n, skip, lost in counts), counts)


def input28():
    connected(); live(); advance(3500)
    check("the phone sends fewer pictures than requested and includes separate settings",
          Car.get(Car.TOLD + 0x10) == 60 and 90 <= len(Textures.fresh) <= 105 and the_log().count("the stream's settings") >= 20)
    if HAS_FPS: check_fps("28 fps input propagates through all six stages, excluding setup records", 28, 1)


def render28():
    connected(); live(); advance(3500)
    check("rendering at 28 fps coalesces updates from a 60 fps source",
          len(Decoder.given) >= 200 and 90 <= len(Textures.fresh) <= 105, (len(Decoder.given), len(Textures.fresh)))
    check_slow_render(28)


def latecallback():
    """Signal delivery is delayed 77 ms, while the 20 ms GUI timer can still run."""
    connected(); live(); advance(800)
    first, delivered, requested = len(Textures.fresh), PictureSignal.delivered, PictureSignal.requests
    advance(3000)
    times = Textures.fresh_at[first:]
    signals = PictureSignal.delivered - delivered
    requests = PictureSignal.requests - requested
    check("the GUI timer continues to show fresh frames while the queued callback waits",
          20 <= signals <= 40 and len(times) >= 2 * signals and max(b - a for a, b in zip(times, times[1:])) <= 50,
          (signals, requests, len(times)))
    check("timer and late callback do not request the same generation twice", requests == len(times), (requests, len(times)))
    if HAS_FPS:
        check("queue timing reports the delayed signal even after a timer redraw",
              76 <= props.get("queueMs", -1) <= 78, props)
    Car.paused = True; advance(200)
    check_last_picture()
    check("the pending callback drains exactly once", PictureSignal.queued == PictureSignal.delivered and PictureSignal.due is None)
    before = PictureSignal.requests
    advance(500)
    check("no requests for unchanged video", PictureSignal.requests == before)
    PictureSignal.delay = 0; Car.paused = False; advance(2600)
    if HAS_FPS: check_fps("immediate signal delivery recovers 60 fps", 60, 1)


def render8():
    """The GUI receives signals immediately but rendering is held to eight slots per second."""
    connected(); live(); advance(500)
    first, delivered = len(Textures.fresh), PictureSignal.delivered
    advance(3000)
    copies = PictureSignal.delivered - delivered  # immediate dispatch, one signal for each published copy
    frames = len(Textures.fresh) - first
    check("an 8 fps compositor makes progress with fewer than 48 copies per second",
          23 <= frames <= 25 and frames <= copies < 3 * 48, (frames, copies))
    check_slow_render(8)
    if HAS_FPS:
        check("wait covers the oldest pending request, simulated GL and swap take zero time",
              60 <= props.get("waitMs", -1) <= 130 and
              all(props.get(key) == 0 for key in ("uploadMs", "submitMs", "swapMs")), props)
    if HAS_FPS: check("the reported buffer rate reflects the reduced copying", 7 <= props["bufferFps"] < 48, props)
    # Stop partway through a render interval with a newer decoded frame waiting.
    advance(Textures.next_render - now + 47)
    Car.paused = True; advance(200)
    check_last_picture()
    count = len(Textures.fresh)
    advance(400)
    check("the idle picture stays put without fresh uploads", len(Textures.fresh) == count)
    # Disconnect with pending work and recover at normal speed.
    Car.paused = False; advance(350); Car.unplug(); advance(1500)
    check("a slow renderer releases the decoder on disconnect", Decoder.freed == 1 and props["live"] == 0, props)
    Textures.rate = Textures.next_render = 0
    first = len(Textures.fresh)
    Car.connect()
    check("new pictures after reconnect", until(lambda: len(Textures.fresh) > first, 6000))
    advance(2400)
    if HAS_FPS: check_fps("full speed after reconnect", 60, 1)


def missingswaps():
    connected(); live(); advance(3500)
    check("all fresh pictures reach GL despite intermittent swap callbacks", len(Textures.fresh) >= 200)
    if HAS_FPS: check_fps("a missing swap callback reduces only the last counter", (60, 60, 60, 60, 60, 30), 1)


def queuepressure():
    connected(); live(); advance(1400)
    Decoder.delay = 42
    advance(2200)
    if HAS_FPS:
        check("a full decoder queue flags reduced input as backpressure", props.get("queueBlocked") == 1, props)
    Decoder.delay = 0
    advance(3000)
    if HAS_FPS:
        check("backpressure clears after the queue drains", props.get("queueBlocked") == 0, props)
        check_fps("all stages recover after queue pressure", 60, 1)


def fpsidle():
    connected(); live(); advance(400)
    check("CarPlay Full declares all six FPS properties", EXE != "CarPlayFull.exe" or set(FPS_KEYS) <= FPS_PROPS, FPS_PROPS)
    check_fps("the first partial second has no FPS estimate", -1)
    advance(1700)
    check_strip("live video", False)
    if not HAS_FPS:
        check_fps("a page without the counter keeps it disabled", -1)
        return
    check_fps("the first complete samples reflect the incoming video", 60, 1)
    Car.paused = True
    advance(150)    # drain pictures already in the queue
    fresh, count = len(Textures.fresh), drawn["n"]
    for _ in range(120):
        emit("afterRendering()"); emit("frameSwapped()"); advance(20)
    check("QML-only swaps keep the current image", len(Textures.fresh) == fresh and drawn["n"] >= count + 120)
    check_fps("a connected but idle stream reads zero despite QML repaints", 0)
    check("no timing sample on an idle stream",
          all(props.get(key) == -1 for key in ("queueMs", "waitMs", "uploadMs", "submitMs", "swapMs")), props)
    Car.paused = False
    advance(2400)
    check_fps("new video restores the live counter", 60, 1)


def noswapsignal():
    connected(); live(); advance(2400)
    check("rendering continues without frameSwapped", "frameSwapped()" not in links and len(Textures.fresh) > 120)
    check_strip("without frameSwapped", False)
    if HAS_FPS: check_fps("without frameSwapped all counters remain hidden", (-1, -1, -1, -1, -1, -2))
    check("no synthetic rate was published", not fps_writes, fps_writes[:6])


def extprefix():
    connected(); live(); advance(2600)
    check("extension names are matched as whole tokens", Textures.extension_queries == 1
          and not Textures.direct_draws and len(Textures.fresh) > 140 and "[transfer] unpack_rows=0" in the_log())
    check_textures(856)
    if HAS_FPS:
        check("no direct transfers with only prefix matches", now_is("pairCount", "directFrames") == (2, 0), props)


def direct():
    connected(); live(); advance(2600)
    check("warm-up uses packed pictures before the first padded direct upload",
          Textures.extension_queries == 1 and len(Textures.direct_draws) > 50
          and 18 <= Textures.direct_draws[0] <= 35, Textures.direct_draws[:5])
    check_textures(856)
    if HAS_FPS:
        check("successful direct uploads reach the HUD", props.get("directFrames", 0) > 0 and props.get("pairCount") == 2, props)
    Car.paused = True; advance(200)
    check_last_picture()
    count, pair = len(Textures.fresh), Textures.last_pair
    for _ in range(20):
        emit("afterRendering()"); emit("frameSwapped()"); advance(10)
    check("idle redraws use the previous textures after returning the borrowed buffer",
          not Decoder.client and len(Textures.fresh) == count and Textures.last_pair == pair, Decoder.client)
    # Hold off the next render so a live offer must be cancelled on disconnect.
    Textures.next_render = now + 500
    Car.paused = False; advance(90)
    check("a new decoder picture is pending without a render", bool(Decoder.client) and len(Textures.fresh) == count)
    Car.unplug(); advance(1500)
    check("disconnect releases all decoder buffers including the pending offer",
          Decoder.freed == 1 and not Decoder.client and not any(Decoder.buffers.values()), Decoder.client)
    first = len(Textures.direct_draws)
    Car.connect()
    check("reconnect resumes direct uploads from the new session",
          until(lambda: len(Textures.direct_draws) >= first + 20, 6000))
    Car.paused = True; advance(200)
    check_last_picture()


def directerror():
    connected(); live(); advance(3200)
    failure = Textures.failed
    check("a direct subimage error retries the same Y and UV frame from packed storage",
          failure is not None and len(Textures.fresh) > failure[0] and Textures.fresh[failure[0]][1] == failure[1]
          and not Textures.error)
    # One plane may have been modified. Reinitialize both on the failed
    # target, without generating another pair or changing the rotation.
    allocs = Textures.allocations
    check("both planes of the damaged pair alone are reinitialized once",
          failure is not None and len(allocs) == 6 and Textures.next_id == 15 and
          allocs[4:] == [a for a in allocs[:4] if a[0] in Textures.fresh[failure[0]][0]], allocs)
    check("the rest of the session stays packed with both original texture pairs",
          failure is not None and len(Textures.fresh) > failure[0] + 100 and not Textures.direct_draws
          and all(pair == ((11, 12), (13, 14))[i % 2] for i, (pair, _) in enumerate(Textures.fresh)),
          (len(Textures.fresh), Textures.allocations))
    if HAS_FPS:
        check("failed direct uploads are excluded from the counter", now_is("pairCount", "directFrames") == (2, 0), props)
    Car.paused = True; advance(200)
    check_last_picture()
    check("failed upload leaves no outstanding decoder buffer", not Decoder.client, Decoder.client)


def directslow():
    connected(); live(); advance(3200)
    check("a slower direct trial is retired and packed uploads resume",
          len(Textures.direct_draws) == 16 and len(Textures.fresh) > 160
          and "enabled=0" in the_log(), Textures.direct_draws)
    if HAS_FPS: check("slow path retires from the HUD", now_is("copyMs", "directFrames") == (0, 0), props)
    Car.paused = True; advance(200)
    check_last_picture()


def tightpool():
    connected(); live(); advance(2700)
    check("one spare OMX output is not enough to borrow a buffer",
          Textures.extension_queries == 1 and not Textures.direct_draws and len(Textures.fresh) > 140)
    Car.paused = True; advance(200)
    check_last_picture()


def retryerror():
    connected(); live(); advance(3000)
    failed = Textures.failed
    check("a second upload error cannot mix two frames",
          failed and Textures.retry_failed and not Textures.error and
          len(Textures.fresh) > failed[0] and Textures.fresh[failed[0]][1] == failed[1])
    Car.paused = True; advance(200)
    check_last_picture()


def pair_trial(wanted):
    connected(); live(); advance(4000)
    pairs = [pair for pair, _ in Textures.fresh]
    third = (15, 16)
    check("a third pair was tested only after sustained slow uploads",
          Textures.trial_started is not None and Textures.slow_uploads >= 12 and len(pairs) > 140, Textures.trial_started)
    if STORY == "pairfail":
        failure = Textures.failed
        check("failed third allocation retries the same frame on the existing pairs",
              failure is not None and len(pairs) > failure[0] and Textures.fresh[failure[0]][1] == failure[1]
              and third not in pairs and not Textures.error)
    else:
        check("the trial actually drew from three pairs", third in pairs, pairs[:30])
    expected = {(11, 12), (13, 14)} | ({third} if wanted == 3 else set())
    check("the final rotation uses exactly %d pairs" % wanted,
          len(pairs) >= 30 and all(set(pairs[i:i+wanted]) == expected for i in range(len(pairs)-30, len(pairs)-wanted+1)),
          pairs[-12:])
    if HAS_FPS:
        check("Y and UV times and active pair count reflect the selected path",
              now_is("yMs", "uvMs", "uploadMs", "pairCount", "directFrames") ==
              ((2, 1, 3, 3, 0) if wanted == 3 else (8, 4, 12, 2, 0)), props)
    Car.paused = True; advance(200)
    check_last_picture()


def pairfast(): pair_trial(3)
def pairsame(): pair_trial(2)
def pairfail(): pair_trial(2)


def texturefallback():
    connected(); live(); advance(1200)
    failure = Textures.failed
    check("out of memory on the second pair retries the same frame on the first pair",
          failure is not None and len(Textures.fresh) > failure[0] and Textures.fresh[failure[0]] == ((11, 12), failure[1]))
    check("the first pair keeps working with no further attempts to allocate the second",
          len(Textures.fresh) > 60 and all(pair == (11, 12) for pair, _ in Textures.fresh)
          and 3 <= len(Textures.allocations) <= 4 and Textures.next_id == 15, Textures.allocations[:8])
    check("fallback is logged once", the_log().count("[screen] single texture pair fallback") == 1)


def small():
    connected(first_size=False)
    check("an iPhone that was there before keeps its size, touches with it, and that is said", now_is("car", "size") == (2, 1) and picture_size() == Car.UNIT and told() == Car.OURS[:4], (props, told()))
    live((10, 56 + 188, 748, 480))
    Car.touch(9, (10, 244), (757, 723)); advance(3); press(3, 1); advance(200)
    check("touches count from the small picture's corner", Car.touches == [(1, 0, 0), (0, 747, 479)], Car.touches)
    check("the unit's player gets every picture of its own size", len(Car.sent) - Car.played < 2 and Car.player in ("waits", "reads"), (Car.played, len(Car.sent)))
    check_textures(480)
    advance(1200)
    check_strip("748x480", False)
    check_fps("the stock 480-row picture has no FPS counter", -1)
    Car.unplug(); advance(1500)
    check("the iPhone is pulled out: now the size is set", now_is("car", "size", "live") == (1, 2, 0) and picture_size() == Car.OURS and Decoder.freed == 1 and Car.says == [3], (props, Car.says))
    Car.connect(); check("and comes back with the full size, shown at once", until(lambda: props["pictureHeight"] == 856, 6000) and drawn["at"] == place_of(10, 56, 748, 856), props)
    advance(200); check_textures(856)
    check_strip("reconnection at 748x856", False)
    check_fps("reconnection starts with a fresh sample window", -1)


def ambiguous():
    for mount in ("UH10", "UH11"): os.makedirs(real("\\" + mount + "\\Northline-logs"))
    start(); advance(12000)
    check("ambiguous sticks left untouched", all(not os.listdir(real("\\" + m + "\\Northline-logs")) for m in ("UH10", "UH11")))
    os.rmdir(real("\\UH11\\Northline-logs")); advance(11000)
    check("one USB destination remains", os.path.isfile(real("\\UH10\\Northline-logs\\Run001\\view-0001.log")))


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


def menu():
    connected()
    w32(Car.QUEUE + 8, 4, 0, 0); soon_done.append((now + 40, lambda: w32(Car.QUEUE + 8, 8, 0, 2))); soon_done.append((now + 90, lambda: w32(Car.QUEUE + 8, 0, 0, 0)))
    live(); advance(1000)
    for name, first, wait in (("the reversing camera", 0, 5000), ("a call", 1, 3000), ("a message over the picture", 5, 2000)):
        n = len(Car.says); Car.menu(first); advance(wait)
        check(name + ": left alone", len(Car.says) == n and Car.get(0xC2ADC) == first, Car.says)
        check("overlay hides the previous frame", props["live"] == 1 and props["pictureHeight"] == 0, props)
        Car.menu(6); given = len(Decoder.given); advance(4000)
        check("and after it the picture comes back", Car.says[n:] == [3] and len(Decoder.given) > given + 60 and Decoder.given[-1] in Car.sent[-3:], (Car.says[n:], len(Decoder.given) - given))
    Car.car_takes(0); advance(1500)
    check("the phone gives the screen back: the page is there again", props["live"] == 0 and Car.says[-1] == 3 and Decoder.freed == 4, (props, Car.says, Decoder.freed))
    advance(5000); check("and it stays", props["live"] == 0 and not Car.stream)
    live(); Car.menu(3); place(2); advance(1500)
    check("the unit's own CarPlay view comes: nothing is said against it", Car.says[-1] == 3 and Car.get(0xC2ADC) == 3 and Car.stream, Car.says)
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


def gone():
    connected(); live(); Car.lives = False; running.remove("DiPO.exe"); advance(3000)
    check("DiPO.exe ends", now_is("car", "live") == (0, 0) and Decoder.freed == 1, props)
    Car.lives = True; running.insert(2, "DiPO.exe"); Car.stop(); Car.begin(); Car.connect()
    check("and is found again", until(lambda: props["car"] == 2 and props["size"] == 0, 5000), props)


def stale():
    connected(); Car.mem[0xD03BC] = 0; Car.menu(3); advance(2000)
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


def leave():
    connected(); live()
    timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)
    check("the page is ended: the next iPhone gets the car's own size", picture_size() == Car.UNIT and told() == Car.UNIT[:4], (picture_size(), told()))
    check("and the program does end", "exit 0" in the_log() and gui not in threads)
    check("no mark is left", not os.path.exists(real(HOME + "data\\full-try")))


def own():
    connected(); Car.mem[0xD03BC] = 0; Car.menu(3); advance(3000)
    check("the unit's own CarPlay view asks for the large picture: its player gets none of it", Car.stream and len(Car.sent) > 50 and Car.played == 0 and Car.player == "waits", (len(Car.sent), Car.played, Car.player))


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
    if told: press(3, 1)
    advance(700); return Car.touches == [(1, x - 10, y - 56), (0, x - 10, y - 56)]


def clock():
    global now
    connected(); live(); got = []
    for wait in (1, 30000, 34000, 40000, 66000, 100, 20000, 131000): now += wait; advance(300); got.append(tap())      # skipped, not run through
    check("taps arrive at any time, though the unit's touch times begin anew every 65.5 seconds", all(got), got)
    place(3); advance(1500); place(4); until(lambda: props["live"] == 2, 5000); advance(100); check("and after the home screen", tap())
    Car.unplug(); advance(1500); Car.connect(); advance(1500); press(2, 1); until(lambda: props["live"] == 2, 5000); check("and after the iPhone was unplugged", tap())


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
    Car.begin = lambda: (begin(), Car.put(0xD0390, 2))          # the first iPhone is just connecting, and has not been told a size
    start(); check("the full size is set at once, without a tap", picture_size() == Car.OURS, picture_size())
    Car.connect(); advance(1200); check("so the first iPhone after the unit's start has the full size", Car.size == (748, 856) and now_is("car", "size") == (2, 2), (Car.size, props))
    place(4); live()
    check("a mark says that it is being tried", os.path.exists(real(HOME + "data\\full-try")))
    advance(60000); check("and is gone after a minute", not os.path.exists(real(HOME + "data\\full-try")))


def again():
    put(HOME + "data\\full-try"); put(HOME + "data\\plain-try"); [put(HOME + "data\\out\\view-000%d.log" % i, b"run %d" % i) for i in (1, 4, 5)]; os.makedirs(real("\\UH3\\Northline-logs")); start(); advance(1000)
    check("the unit went down within a minute of the last start: the size is left alone", not Car.written and props["size"] == 0, Car.written)
    check("nothing was drawn without anti-aliasing at the last start: it is on, and stays so", props.get("samples") == 8 and os.path.exists(real(HOME + "data\\plain-try")), props)
    check("but only this once", not os.path.exists(real(HOME + "data\\full-try")))
    press(1, 1); advance(600); check("and a tap sets it", picture_size() == Car.OURS)
    check("manual retry re-arms the guard", os.path.exists(real(HOME + "data\\full-try")))
    advance(12000); to = real("\\UH3\\Northline-logs\\Run001"); check("the logs that are kept go to the stick, the older ones too", sorted(os.listdir(to)) == ["view-000%d.log" % i for i in (4, 5, 6)] and open(to + "/view-0005.log").read() == "run 5", os.listdir(to))


def tile():
    connected(); live(); advance(1500)
    if HAS_FPS: check_fps("the counter is active before leaving full view", 60, 1)
    place(3); drawn.pop("at", None); n = len(Decoder.given); advance(3000)
    check_strip("home tile", False)
    check_fps("tile video clears the FPS sample", -1)
    check("on the home screen its lower part goes on, all over the tile and in the same scale", drawn.get("at") == place_of(8, 320, 748, 576) and abs(drawn["part"][1] - 576 / 856) < 1e-6 and now_is("live", "pictureHeight") == (2, 856), (drawn.get("at"), props))
    check("without a new beginning", Car.says == [3] and len(Decoder.given) > n + 150 and Decoder.freed == 0, (Car.says, len(Decoder.given) - n))
    fingers = len(Car.fingers); Car.touch(1, (300, 600), (300, 600)); advance(3); press(3, 1); advance(300)
    Car.touch(1, *[(300, 520 + 8 * i) for i in range(40)]); advance(500)
    check("no touch there is passed on: the unit turns its pages with them", len(Car.fingers) == fingers and not Car.touches, Car.touches)
    place(4); advance(250)
    check_strip("restored full view", False)
    check_fps("the tile's swaps do not affect the next sample", -1)
    advance(1500)
    if HAS_FPS: check_fps("the counter restarts after returning to full view", 60, 1)
    check("nor in full view later", len(Car.fingers) == fingers, Car.touches)
    check("full view has the full size, and touches", drawn["at"] == place_of(10, 56, 748, 856) and drawn["part"] == (1, 1) and tap() and Car.says == [3], (drawn["at"], Car.says))
    Car.menu(0); place(3); advance(2000); Car.menu(6); check("after the reversing camera it comes back in the tile too", until(lambda: Car.says == [3, 3], 5000), Car.says)
    place(2); advance(1500); check("closed, the car has its screen back", props["live"] == 0 and Car.says[-1] == 6 and Decoder.freed == 1, Car.says)
    place(3); advance(1500); Car.menu(3); advance(600); place(3); n = len(Car.says); advance(6000)
    check("in the tile nothing is said against the unit's own CarPlay view", len(Car.says) == n, Car.says[n:])


def smalltile():
    connected(first_size=False); live((10, 56 + 188, 748, 480)); place(3); drawn.pop("at", None); advance(1000)
    check("a picture of the car's own size is there as a whole", drawn.get("at") == place_of(8, 320, 748, 480) and drawn["part"] == (1, 1), drawn)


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


def closed():
    start(); place(4); press(1, 1); press(2, 1); advance(3000)
    check("no way in", props["car"] == -1 and not Car.written, props)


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
    start(); place(4); advance(3000); measure("waiting", 4000)
    Car.connect(); advance(1200); live(); measure("first pictures", 500)      # these are copied in both ways in turn, later ones only in the unit's, as time stands still here
    advance(3000); measure("full view", 2000)
    place(3); advance(2000); measure("tile", 2000)
    place(2); advance(4000); measure("closed", 4000)



def refused():
    start(); place(4); press(1, 1); advance(600)
    check("nothing can be written: said, and nothing more is tried", now_is("car", "size") == (-1, 0), props)
    Car.connect(); advance(700); press(2, 1); advance(3000); check("not by Show CarPlay either", not Car.says and props["live"] == 0)


print("----", STORY)
globals()[STORY]()
broken = [hex(a) for a, n in sizes.items() if bytes(uc.mem_read(a + n, 16)) != b"\xA5" * 16]
check("no write behind a block of memory", not broken, broken)
errors = [x for x in the_log().splitlines() if "ERROR" in x or " there is no " in x]
if STORY == "texturefallback": errors = [x for x in errors if "[screen] single texture pair fallback" not in x]
if VERBOSE: print(the_log())
check("no errors in the log but those expected", STORY in ("broken", "silent", "busy", "nothing", "gone", "stale", "other", "closed", "refused") or not errors, errors)
sys.exit(1 if fails else 0)
