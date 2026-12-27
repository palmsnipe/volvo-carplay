/* screen.c - the iPhone's picture, two OpenGL ES 2 textures (brightness, and colour in pairs), drawn over Qt's own drawing.
 *
 * It runs inside Qt's afterRendering signal, with Qt's context current, and leaves every setting as it was. The
 * functions are looked up in the library that the unit's Qt itself uses. None that takes a float is called: the
 * unit's libraries want those in other registers than this compiler puts them. From SensusAuto. */
#include "internal.h"

enum {
  TRIANGLE_STRIP = 5, UNSIGNED_BYTE = 0x1401, FLOAT = 0x1406, LUMINANCE = 0x1909, LUMINANCE_ALPHA = 0x190A, TEXTURE_2D = 0x0DE1, LINEAR = 0x2601, CLAMP = 0x812F,
  MAG = 0x2800, MIN = 0x2801, WRAP_S = 0x2802, WRAP_T = 0x2803, BLEND = 0x0BE2, DEPTH = 0x0B71, SCISSOR = 0x0C11, CULL = 0x0B44,
  STENCIL = 0x0B90, VIEWPORT = 0x0BA2, PROGRAM = 0x8B8D, ARRAY_BUFFER = 0x8892, ARRAY_BINDING = 0x8894, TEXTURE0 = 0x84C0,
  ACTIVE = 0x84E0, TEX_BINDING = 0x8069, ATTRIB_ENABLED = 0x8622, FRAGMENT = 0x8B30, VERTEX = 0x8B31, COMPILED = 0x8B81, LINKED = 0x8B82,
  ALIGNMENT = 0x0CF5, ROW_LENGTH = 0x0CF2, SKIP_ROWS = 0x0CF3, SKIP_PIXELS = 0x0CF4, EXTENSIONS = 0x1F03
};

#define GL(X) \
  X(unsigned, CreateShader, (unsigned)) X(void, ShaderSource, (unsigned, int, const char *const *, const int *)) \
  X(void, CompileShader, (unsigned)) X(void, GetShaderiv, (unsigned, unsigned, int *)) X(void, GetShaderInfoLog, (unsigned, int, int *, char *)) \
  X(unsigned, CreateProgram, (void)) X(void, AttachShader, (unsigned, unsigned)) X(void, BindAttribLocation, (unsigned, unsigned, const char *)) \
  X(void, LinkProgram, (unsigned)) X(void, GetProgramiv, (unsigned, unsigned, int *)) X(void, UseProgram, (unsigned)) \
  X(int, GetUniformLocation, (unsigned, const char *)) X(void, Uniform1i, (int, int)) X(void, Uniform2fv, (int, int, const float *)) X(void, Uniform3fv, (int, int, const float *)) \
  X(void, GenTextures, (int, unsigned *)) X(void, BindTexture, (unsigned, unsigned)) X(void, ActiveTexture, (unsigned)) \
  X(void, TexParameteri, (unsigned, unsigned, int)) X(void, PixelStorei, (unsigned, int)) \
  X(void, TexImage2D, (unsigned, int, int, int, int, int, unsigned, unsigned, const void *)) \
  X(void, TexSubImage2D, (unsigned, int, int, int, int, int, unsigned, unsigned, const void *)) \
  X(void, Viewport, (int, int, int, int)) X(void, GetIntegerv, (unsigned, int *)) X(unsigned char, IsEnabled, (unsigned)) \
  X(void, Enable, (unsigned)) X(void, Disable, (unsigned)) X(void, BindBuffer, (unsigned, unsigned)) \
  X(void, GetVertexAttribiv, (unsigned, unsigned, int *)) X(void, EnableVertexAttribArray, (unsigned)) X(void, DisableVertexAttribArray, (unsigned)) \
  X(void, VertexAttribPointer, (unsigned, int, unsigned, unsigned char, int, const void *)) X(void, DrawArrays, (unsigned, int, int)) \
  X(unsigned, GetError, (void))
#define X(ret, name, args) static ret (*gl##name) args;
GL(X)
#undef X

static volatile int px, py, pw, ph, prows, hx, hy, hr;
static int state;                                      /* 0 not set up, 1 ready, -1 it cannot be done */
typedef struct { unsigned id; int part, hole; } shader_program;
typedef struct { unsigned id[2]; int w, h; } planes;
static shader_program plain, masked;
static planes textures[3];                            /* one Y/UV pair per in-flight frame */
static int current, pairs = 2, mask_failed, unpack_rows;
static const char *(*extension_string)(unsigned);
static struct {
  u32 warm, packed_cost, packed_gl, direct_n, direct_cost;
  u32 samples, cost, baseline;
  int no_direct, pair_tested;
} trial;
typedef struct { u32 y, uv; int allocated; } transfer;
static void (*delete_textures)(int, const unsigned *);
volatile unsigned screen_drawn;
static lock timing_lock;
static screen_timing times;

void screen_read_timing(screen_timing *out)
{
  lock_in(&timing_lock);
  *out = times;
  memset(&times, 0, sizeof times);
  lock_out(&timing_lock);
}

int screen_start(void)
{
  lock_init(&timing_lock);
  HANDLE dll = LoadLibraryW(L"libGLESv2.dll");
  if (!dll) { LOGE("[screen] libGLESv2.dll cannot be loaded, error %u", GetLastError()); return 0; }
#define X(ret, name, args) if (!(gl##name = GetProcAddressW(dll, L"gl" L## #name))) { LOGE("[screen] no gl%s", #name); return 0; }
  GL(X)
#undef X
  delete_textures = GetProcAddressW(dll, L"glDeleteTextures"); /* optional, also used to retire a trial pair */
  extension_string = GetProcAddressW(dll, L"glGetString");
  return 1;
}

static int has_extension(const char *s, const char *name)
{
  size_t n = strlen(name);
  while (s && *s) {
    while (*s == ' ') ++s;
    const char *begin = s;
    while (*s && *s != ' ') ++s;
    if ((size_t)(s - begin) == n && !memcmp(begin, name, n)) return 1;
  }
  return 0;
}

/* Query only in Qt's current context. No native buffer type, ownership or
 * EGL image source can be inferred from an extension string. */
static void probe_extensions(void)
{
  const char *ext = extension_string ? extension_string(EXTENSIONS) : 0;
  unpack_rows = has_extension(ext, "GL_EXT_unpack_subimage");
  int image = has_extension(ext, "GL_OES_EGL_image");
  int external = has_extension(ext, "GL_OES_EGL_image_external");
  int base = -1;
  if (image || external) {
    HANDLE egl = LoadLibraryW(L"libEGL.dll");
    if (egl) {
      void *(*display)(void) = GetProcAddressW(egl, L"eglGetCurrentDisplay");
      const char *(*query)(void *, int) = GetProcAddressW(egl, L"eglQueryString");
      void *d = display ? display() : 0;
      const char *e = d && query ? query(d, 0x3055) : 0;
      if (e) base = has_extension(e, "EGL_KHR_image") || has_extension(e, "EGL_KHR_image_base");
    }
  }
  LOG("[transfer] unpack_rows=%d gl_image=%d external=%d egl_image_base=%d", unpack_rows, image, external, base);
}

static void screen_place(int x, int y, int w, int h, int rows) { pw = 0; px = x; py = y; ph = h; prows = rows; pw = w; }
void screen_hole(int x, int y, int r) { hr = 0; hx = x; hy = y; hr = r; }

static const char vertex_text[] =
  "attribute highp vec2 p; uniform highp vec2 part; varying highp vec2 v;"
  "void main() { v = vec2(p.x * 0.5 + 0.5, 1.0 - (p.y * 0.5 + 0.5) * part.y); gl_Position = vec4(p, 0.0, 1.0); }";
/* The normal app never opens a hole. Keep distance/discard out of its shader. */
#define SAMPLERS "uniform sampler2D y; uniform sampler2D c; varying highp vec2 v;"
#define CONVERT_BT601 \
  "  mediump float l = (texture2D(y, v).r - 0.0627) * 1.1644; mediump vec2 d = texture2D(c, v).ra - 0.502;" \
  "  gl_FragColor = vec4(l + 1.596 * d.y, l - 0.3918 * d.x - 0.813 * d.y, l + 2.0172 * d.x, 1.0);"
static const char fragment_text[] = SAMPLERS "void main() {" CONVERT_BT601 "}";
static const char hole_text[] = SAMPLERS "uniform highp vec3 hole; void main() {"
  "  if (distance(gl_FragCoord.xy, hole.xy) < hole.z) discard;" CONVERT_BT601 "}";

static unsigned shader(unsigned kind, const char *text)
{
  static char why[256];
  int ok = 0;
  unsigned s = glCreateShader(kind);
  glShaderSource(s, 1, &text, 0);
  glCompileShader(s);
  glGetShaderiv(s, COMPILED, &ok);
  if (!ok) { glGetShaderInfoLog(s, sizeof why, 0, why); LOGE("[screen] shader: %s", why); }
  return ok ? s : 0;
}

static int make(shader_program *program, const char *fragment)
{
  int ok = 0;
  unsigned v = shader(VERTEX, vertex_text), f = shader(FRAGMENT, fragment);
  if (!v || !f) { LOGE("[screen] a shader does not compile"); return 0; }
  unsigned p = glCreateProgram();
  glAttachShader(p, v);
  glAttachShader(p, f);
  glBindAttribLocation(p, 0, "p");
  glLinkProgram(p);
  glGetProgramiv(p, LINKED, &ok);
  if (!ok) { LOGE("[screen] the shaders do not link"); return 0; }
  glUseProgram(p);
  glUniform1i(glGetUniformLocation(p, "y"), 0);
  glUniform1i(glGetUniformLocation(p, "c"), 1);
  program->id = p;
  program->part = glGetUniformLocation(p, "part");
  program->hole = glGetUniformLocation(p, "hole");
  return 1;
}

static int create_planes(planes *p)
{
  glGenTextures(2, p->id);
  if (!p->id[0] || !p->id[1]) return 0;
  for (int i = 0; i < 2; i++) {
    glBindTexture(TEXTURE_2D, p->id[i]);
    glTexParameteri(TEXTURE_2D, MIN, LINEAR);
    glTexParameteri(TEXTURE_2D, MAG, LINEAR);
    glTexParameteri(TEXTURE_2D, WRAP_S, CLAMP);
    glTexParameteri(TEXTURE_2D, WRAP_T, CLAMP);
  }
  return 1;
}

/* Same cropped texture size and shaders for both paths. With the unpack
 * extension GL counts pixels, so the interleaved UV plane uses half the pitch. */
static int upload(planes *p, const video_frame *f, transfer *cost)
{
  int w = f->w, h = f->h, resize = w != p->w || h != p->h;
  if ((!f->fresh && resize) || (f->pitch != w && !unpack_rows)) return 0;
  if (!p->id[0] && !create_planes(p)) { glGetError(); return 0; }
  if (resize) cost->allocated = 1;
  for (int i = 1; i >= 0; --i) {
    glActiveTexture(TEXTURE0 + i);
    glBindTexture(TEXTURE_2D, p->id[i]);
    if (!f->fresh) continue;
    const u8 *data = i ? f->uv : f->y;
    unsigned format = i ? LUMINANCE_ALPHA : LUMINANCE;
    if (unpack_rows) glPixelStorei(ROW_LENGTH, f->pitch == w ? 0 : f->pitch >> i);
    u32 t = GetTickCount();
    if (resize) glTexImage2D(TEXTURE_2D, 0, format, w >> i, h >> i, 0, format, UNSIGNED_BYTE, data);
    else glTexSubImage2D(TEXTURE_2D, 0, 0, 0, w >> i, h >> i, format, UNSIGNED_BYTE, data);
    u32 span = GetTickCount() - t;
    if (i) cost->uv += span; else cost->y += span;
  }
  if (f->fresh) {
    unsigned error = glGetError();
    if (resize) LOG("[screen] textures of %dx%d, OpenGL error %u", w, h, error);
    if (error) {
      /* Even a subimage update may have changed just one plane. Neither
       * a repaint nor a subsequent retry may treat it as a complete pair. */
      p->w = p->h = 0;
      return 0;
    }
    p->w = w; p->h = h;
  }
  return 1;
}

static void release_pair(int index)
{
  planes *p = &textures[index];
  if (delete_textures && (p->id[0] || p->id[1])) delete_textures(2, p->id);
  memset(p, 0, sizeof *p);
}

static void stop_direct(void)
{
  trial.no_direct = 1;
  video_direct(0);
}

/* The original decoder buffer is still owned here. Retry the same picture on
 * a driver error, without allowing a partially changed texture to be drawn. */
static int repack(video_frame *f)
{
  static u8 *recovery;
  if (!recovery) recovery = ihu_alloc(FULL_W * FULL_H * 3 / 2);
  if (!recovery || f->w != FULL_W || f->h != FULL_H) return 0;
  u32 t = GetTickCount();
  u8 *uv = recovery + FULL_W * FULL_H;
  for (int i = 0; i < FULL_H; ++i) copy_fast(recovery + i * FULL_W, f->y + i * f->pitch, FULL_W);
  for (int i = 0; i < FULL_H / 2; ++i) copy_fast(uv + i * FULL_W, f->uv + i * f->pitch, FULL_W);
  f->copy = GetTickCount() - t;
  f->y = recovery; f->uv = uv; f->pitch = FULL_W; f->direct = 0;
  return 1;
}

static int bind_picture(video_frame *f, transfer *cost)
{
  int next = f->fresh && textures[current].w ? (current + 1) % pairs : current;
  for (;;) {
    if (upload(&textures[next], f, cost)) break;
    if (f->direct) {
      stop_direct();
      LOG("[transfer] direct upload rejected, retrying packed");
      if (!repack(f)) return 0;
      continue;
    }
    if (!f->fresh || pairs == 1) return 0;
    if (next == 0 && !textures[1].id[0] && !textures[2].id[0]) return 0;
    /* Reclaim optional storage even when the primary resize failed. */
    int retain = next == 2 ? 2 : 1;
    for (int i = retain; i < 3; ++i) release_pair(i);
    trial.pair_tested = 1;
    pairs = retain;
    if (pairs == 1) LOG("[screen] single texture pair fallback");
    else LOG("[screen] third texture pair unavailable");
    next = 0;
  }
  current = next;
  /* Keep the last complete textures for idle repaints until replaced. */
  if (pairs < 3 && current != 2 && textures[2].id[0]) release_pair(2);
  return 1;
}

/* Compare client-side transfer costs. Never stall GL to time GPU completion.
 * Ignore allocation frames. Two pairs win a tie. No continuing reallocation. */
static void tune_transfer(const video_frame *f, u32 ms)
{
  if (f->w != FULL_W || f->h != FULL_H) return;
  if (trial.warm < 16) {
    trial.packed_gl += ms;
    trial.packed_cost += ms + f->copy;
    if (++trial.warm == 16 && !trial.no_direct) video_direct(unpack_rows ? 2 : 1);
    return;
  }
  if (f->direct && !trial.no_direct && trial.direct_n < 16) {
    trial.direct_cost += ms;
    if (++trial.direct_n == 16) {
      /* Worker copies can overlap rendering. Do not move that work onto
       * an already overloaded render thread just to lower aggregate time. */
      if (trial.direct_cost > trial.packed_cost + 16 || trial.direct_cost > 16 * 48 ||
          (trial.direct_cost > 266 && trial.direct_cost > trial.packed_gl + 16)) stop_direct();
      LOG("[transfer] 16 frames packed=%u packed_gl=%u direct=%u enabled=%d",
          trial.packed_cost, trial.packed_gl, trial.direct_cost, !trial.no_direct);
      trial.samples = trial.cost = 0;
    }
    return;
  }
  if (trial.pair_tested || pairs == 1 || !delete_textures) return;
  trial.cost += ms;
  if (++trial.samples < 24) return;
  if (pairs == 2 && trial.cost >= 24 * 8) {
    trial.baseline = trial.cost;
    pairs = 3;
    LOG("[transfer] testing third pair, baseline=%u ms for 24 transfers", trial.baseline);
  } else if (pairs == 3) {
    if (trial.cost + 24 > trial.baseline) pairs = 2;
    trial.pair_tested = 1;
    LOG("[transfer] 24 transfers double=%u triple=%u selected=%d", trial.baseline, trial.cost, pairs);
  }
  trial.samples = trial.cost = 0;
}

/* Draw and swap are direct callbacks from the same render loop. The
 * GUI reads atomic counters and a short locked snapshot of the times. */
static u32 requested, fresh_swaps, fps_corner;
unsigned screen_fresh_draws(void) { return __atomic_load_n(&screen_drawn, __ATOMIC_RELAXED); }
unsigned screen_fresh_swaps(void) { return __atomic_load_n(&fresh_swaps, __ATOMIC_RELAXED); }
void screen_fps_corner(int on) { __atomic_store_n(&fps_corner, !!on, __ATOMIC_RELAXED); }
static struct {
  u32 ready, end, wait, upload, submit, age, copy, y, uv, pairs;
  int waited, direct;
} pending;
static struct {
  u32 start, last, fresh, gaps, late, idle, max, waits, wait, upload, submit, swap;
} pace;

void screen_requested(void)
{
  u32 empty = 0, now = GetTickCount();
  __atomic_compare_exchange_n(&requested, &empty, now, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED);
}

static u32 average(u32 total, u32 count) { return count ? (total + count / 2) / count : 0; }

void screen_swapped(void)
{
  if (!pending.ready) return;
  pending.ready = 0;
  /* Never count a repaint of the counter itself, or a repeat of the last frame. */
  __atomic_add_fetch(&fresh_swaps, 1u, __ATOMIC_RELAXED);
  u32 now = GetTickCount();
  /* Host elapsed time only. Never force completion of asynchronous GL work. */
  lock_in(&timing_lock);
  times.swaps++;
  if (pending.waited) { times.waits++; times.wait += pending.wait; }
  times.upload += pending.upload;
  times.submit += pending.submit;
  times.swap += now - pending.end;
  times.age += pending.age;
  times.y += pending.y;
  times.uv += pending.uv;
  times.pairs = pending.pairs;
  if (pending.direct) ++times.direct;
  else { ++times.copies; times.copy += pending.copy; }
  lock_out(&timing_lock);
  /* Count intervals, not both endpoints. Carry the last swap into the
   * next window and start over after a long pause or a switch of apps. */
  u32 gap = now - pace.last;
  if (!pace.start || gap > 5000) {
    memset(&pace, 0, sizeof pace);
    pace.start = pace.last = now;
    return;
  }
  if (gap > 100) pace.idle++;
  else {
    pace.gaps++;
    if (gap >= 25) pace.late++;
    if (gap > pace.max) pace.max = gap;
  }
  pace.last = now;
  pace.fresh++;
  if (pending.waited) { pace.waits++; pace.wait += pending.wait; }
  pace.upload += pending.upload;
  pace.submit += pending.submit;
  pace.swap += now - pending.end;
  u32 span = now - pace.start;
  if (span < 5000) return;
  LOG("[pace] span=%u fresh=%u gaps=%u late=%u idle=%u wait=%u upload=%u submit=%u swap=%u max=%u pairs=%u",
      span, pace.fresh, pace.gaps, pace.late, pace.idle, average(pace.wait, pace.waits),
      average(pace.upload, pace.fresh), average(pace.submit, pace.fresh), average(pace.swap, pace.fresh),
      pace.max, (unsigned)pairs);
  memset(&pace, 0, sizeof pace);
  pace.start = pace.last = now;
}

/* afterRendering paints over QML. Leave exactly the opaque QML badge uncovered,
 * without adding a full-screen fragment test, another draw call or a rescale.
 * UVs are derived from position in the vertex shader, including the two bends. */
#define CUT_X (1.0f - 2.0f * 288 / FULL_W)
#define CUT_Y (1.0f - 2.0f * 48 / FULL_H)
static const float with_counter[] = { -1, 1, CUT_X, 1, -1, -1, CUT_X, CUT_Y, 1, -1, 1, CUT_Y };

void screen_draw(void)
{
  static const float corners[] = { -1, -1, 1, -1, -1, 1, 1, 1 };
  static const unsigned switches[] = { BLEND, DEPTH, SCISSOR, CULL, STENCIL };
  static u32 told, slow;
  int fresh = 0, w = pw, h = ph, rows = prows, cw = 0, ch = 0, view[4], prog, buffer, unit, bound, bound1, attrib, align;
  unsigned char on[5];
  video_frame f;
  transfer cost = {0};
  int old_row = 0, old_rows = 0, old_pixels = 0;
  u32 request = __atomic_exchange_n(&requested, 0, __ATOMIC_RELAXED);
  pending.ready = 0;
  if (state < 0 || w <= 0 || h <= 0) return;
  if (!video_take(&f)) return;
  int borrowed = f.direct;
  fresh = f.fresh; cw = f.w; ch = f.h;
  u32 t = GetTickCount(), upload_ms = 0;

  glGetIntegerv(VIEWPORT, view);
  glGetIntegerv(PROGRAM, &prog);
  glGetIntegerv(ARRAY_BINDING, &buffer);
  glGetIntegerv(ACTIVE, &unit);
  glGetIntegerv(ALIGNMENT, &align);
  glActiveTexture(TEXTURE0 + 1);
  glGetIntegerv(TEX_BINDING, &bound1);
  glActiveTexture(TEXTURE0);
  glGetIntegerv(TEX_BINDING, &bound);
  glGetVertexAttribiv(0, ATTRIB_ENABLED, &attrib);
  for (int i = 0; i < 5; i++) if ((on[i] = glIsEnabled(switches[i]))) glDisable(switches[i]);

  int first = !state;
  if (first) {
    probe_extensions();
    state = make(&plain, fragment_text) || make(&masked, hole_text) ? 1 : -1;
    LOG("[screen] set up, OpenGL error %u", glGetError());
  }
  if (state > 0) {
    int radius = hr;
    if (radius && !masked.id && !mask_failed) mask_failed = !make(&masked, hole_text);
    shader_program *program = (radius && masked.id) || !plain.id ? &masked : &plain;
    glUseProgram(program->id);
    glPixelStorei(ALIGNMENT, cw & 3 ? 1 : 4);
    if (unpack_rows && fresh) {
      glGetIntegerv(ROW_LENGTH, &old_row);
      glGetIntegerv(SKIP_ROWS, &old_rows);
      glGetIntegerv(SKIP_PIXELS, &old_pixels);
      if (old_rows) glPixelStorei(SKIP_ROWS, 0);
      if (old_pixels) glPixelStorei(SKIP_PIXELS, 0);
    }
    u32 begin = GetTickCount();
    int ok = bind_picture(&f, &cost);
    upload_ms = GetTickCount() - begin;
    if (borrowed) { video_uploaded(); borrowed = 0; }
    if (unpack_rows && fresh) {
      glPixelStorei(ROW_LENGTH, old_row);
      if (old_rows) glPixelStorei(SKIP_ROWS, old_rows);
      if (old_pixels) glPixelStorei(SKIP_PIXELS, old_pixels);
    }
    if (!ok) {
      LOGE("[screen] texture allocation failed");
      goto restore;
    }
    if (fresh && !cost.allocated) tune_transfer(&f, upload_ms);
    const float part[2] = { 1.0f, rows > 0 && rows < ch ? (float)rows / (float)ch : 1.0f };
    glUniform2fv(program->part, 1, part);
    if (program == &masked) {
      const float hole[3] = { (float)hx, (float)(view[3] - hy), (float)radius };
      glUniform3fv(program->hole, 1, hole);
    }
    glViewport(px, view[3] - py - h, w, h);            /* OpenGL counts from the bottom */
    glBindBuffer(ARRAY_BUFFER, 0);
    glEnableVertexAttribArray(0);
    int counter = !rows && w == FULL_W && h == FULL_H && px == FULL_X && py == FULL_Y
                  && __atomic_load_n(&fps_corner, __ATOMIC_RELAXED);
    glVertexAttribPointer(0, 2, FLOAT, 0, 0, counter ? with_counter : corners);
    glDrawArrays(TRIANGLE_STRIP, 0, counter ? 6 : 4);
    if (fresh) {
      __atomic_add_fetch(&screen_drawn, 1u, __ATOMIC_RELAXED);
      video_drawn();
      pending.age = f.age; pending.copy = f.copy; pending.direct = f.direct;
      pending.y = cost.y; pending.uv = cost.uv;
      pending.pairs = 0;
      for (int i = 0; i < 3; ++i)
        if (textures[i].w == cw && textures[i].h == ch) ++pending.pairs;
      pending.ready = 1;
    }
    if (first) LOG("[screen] first picture drawn at %d,%d %dx%d, window %dx%d, OpenGL error %u", px, py, w, h, view[2], view[3], glGetError());
  }

restore:
  if (borrowed) video_uploaded();
  if (!attrib) glDisableVertexAttribArray(0);
  for (int i = 0; i < 5; i++) if (on[i]) glEnable(switches[i]);
  glPixelStorei(ALIGNMENT, align);
  glActiveTexture(TEXTURE0 + 1);
  glBindTexture(TEXTURE_2D, (unsigned)bound1);
  glActiveTexture(TEXTURE0);
  glBindTexture(TEXTURE_2D, (unsigned)bound);
  glActiveTexture((unsigned)unit);
  glBindBuffer(ARRAY_BUFFER, (unsigned)buffer);
  glUseProgram((unsigned)prog);
  glViewport(view[0], view[1], view[2], view[3]);
  u32 end = GetTickCount();
  if (pending.ready) {
    pending.end = end;
    pending.wait = t - request;
    pending.waited = request && pending.wait < 1000;
    pending.upload = upload_ms;
    pending.submit = end - t - upload_ms;
  }
  t = end - t;
  if (t > 25) slow++;
  if (++told == 600) { LOGD("[screen] of 600 pictures %u took more than 25 ms to hand to OpenGL", slow); told = slow = 0; }
}

int carplay_place(int place, int x, int y, int w, int h)
{
  int cw = carplay_w, ch = carplay_h;                  /* the other thread takes carplay_w away first */
  carplay_on(place);
  if (place == PLACE_NONE || carplay_live != LIVE_YES || !cw || w <= 0 || h <= 0) { screen_place(0, 0, 0, 0, 0); return 0; }
  if (place == PLACE_FULL) { screen_place(carplay_x, carplay_y, cw, ch, 0); return 1; }
  int rows = (int)((u32)(h * cw) / (u32)w);
  if (rows > ch) { rows = ch; h = (int)((u32)(w * ch) / (u32)cw); }
  screen_place(x, y, w, h, rows);
  return 1;
}
