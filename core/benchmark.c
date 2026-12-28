// Northline 0.4.0 · palmsnipe, 2026-12-28. GPL-2.0-only.
// The GUI samples cumulative counters. No file operations on the GL or GUI thread.
#include "internal.h"
#include "benchmark.h"

enum { OFF, ARMED, RUNNING, DONE, PARTIAL };
typedef struct { u32 input, decoded, drawn, swaps[3], maps, cluster; } totals;
static u32 incoming, presented[3];
static totals first, last;
static int state, result, elapsed_s;
static u32 began, prior, number, next_row, started_dim, width, height, worst, gaps;
static int lost_rows;
static u32 last_swap, largest_gap, long_gaps, measuring;
enum { CAP = 96, ROW = 320 };
static struct { int summary; char text[ROW]; } rows[CAP];
static u32 produced, consumed;

void bench_input(void) { __atomic_add_fetch(&incoming, 1u, __ATOMIC_RELAXED); }
void bench_swap(int path)
{
  __atomic_add_fetch(&presented[path], 1u, __ATOMIC_RELAXED);
  if (!__atomic_load_n(&measuring, __ATOMIC_ACQUIRE)) return;
  u32 now = GetTickCount();
  u32 prev = __atomic_exchange_n(&last_swap, now, __ATOMIC_RELAXED);
  if (!prev) return;
  u32 gap = now - prev;
  if (gap > 100) __atomic_add_fetch(&long_gaps, 1u, __ATOMIC_RELAXED);
  if (gap > __atomic_load_n(&largest_gap, __ATOMIC_RELAXED))
    __atomic_store_n(&largest_gap, gap, __ATOMIC_RELAXED);
}

static totals sample(void)
{
  totals s;
  s.input = __atomic_load_n(&incoming, __ATOMIC_RELAXED);
  s.decoded = video_pictures;
  s.drawn = screen_drawn;
  s.maps = map_pictures;
  s.cluster = display_drawn;
  for (int i = 0; i < 3; ++i) s.swaps[i] = __atomic_load_n(&presented[i], __ATOMIC_RELAXED);
  return s;
}
static u32 swaps(totals a, totals b)
{
  u32 n = 0;
  for (int i = 0; i < 3; ++i) n += a.swaps[i] - b.swaps[i];
  return n;
}
static void row(int summary, const char *format, ...)
{
  u32 put = __atomic_load_n(&produced, __ATOMIC_RELAXED);
  if (put - __atomic_load_n(&consumed, __ATOMIC_ACQUIRE) >= CAP) { lost_rows++; return; }
  va_list ap;
  va_start(ap, format);
  fmt_v(rows[put % CAP].text, ROW, format, ap);
  va_end(ap);
  rows[put % CAP].summary = summary;
  __atomic_store_n(&produced, put + 1, __ATOMIC_RELEASE);
}
int bench_pending(void)
{
  return __atomic_load_n(&consumed, __ATOMIC_ACQUIRE) != __atomic_load_n(&produced, __ATOMIC_ACQUIRE);
}
void bench_flush(void)
{
  // Only the existing log writer consumes these records.
  while (bench_pending()) {
    u32 get = __atomic_load_n(&consumed, __ATOMIC_RELAXED);
    unsigned i = get % CAP;
    report_line(rows[i].summary, rows[i].text);
    __atomic_store_n(&consumed, get + 1, __ATOMIC_RELEASE);
  }
}
int bench_state(void) { return state; }
int bench_seconds(void) { return elapsed_s; }
int bench_fps(void) { return result; }

static void record(u32 now, const char *stop)
{
  u32 dt = now - prior, elapsed = now - began;
  totals s = sample();
  if (dt) {
    row(0, "%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%d,%d,%d,%u,%u,%d,%d,%d\r\n",
        number, elapsed, dt, s.input-last.input, s.decoded-last.decoded, s.drawn-last.drawn,
        swaps(s,last), s.swaps[0]-last.swaps[0], s.swaps[1]-last.swaps[1], s.swaps[2]-last.swaps[2],
        dim_state, carplay_live, carplay_lent,
        s.maps-last.maps, s.cluster-last.cluster, display_state, carplay_route, dim_rate);
    last = s; prior = now;
  }
  if (!stop && elapsed < 60000) return;
  __atomic_store_n(&measuring, 0, __ATOMIC_RELEASE);
  state = stop ? PARTIAL : DONE;
  worst = __atomic_load_n(&largest_gap, __ATOMIC_RELAXED);
  gaps = __atomic_load_n(&long_gaps, __ATOMIC_RELAXED);
  u32 tail = now - __atomic_load_n(&last_swap, __ATOMIC_RELAXED);
  if (tail <= elapsed && tail > worst) worst = tail;
  if (tail <= elapsed && tail > 100) gaps++;
  u32 total = swaps(s,first);
  if (!stop && !total) { state = PARTIAL; stop = "Partial - no swaps"; }
  result = elapsed ? (int)((total * 10000u + elapsed/2) / elapsed) : 0;
  row(1, "Northline " APP_VERSION "  |  Test %u  |  %s\r\n%u x %u, %u ms, DIM state %d to %d\r\n",
      number, stop ? stop : "Complete", width, height, elapsed, started_dim, dim_state);
  row(1, "Frames received %u, decoder outputs %u, drawn %u, fresh swaps %u (%d.%d fps)\r\n",
      s.input-first.input, s.decoded-first.decoded, s.drawn-first.drawn, total, result/10, result%10);
  row(1, "Driver map: %u decoder outputs, %u cluster draws. Display state %d, route %d.\r\n",
      s.maps-first.maps, s.cluster-first.cluster, display_state, carplay_route);
  row(1, "Direct %u, shared %u, uploaded %u. Longest swap gap %u ms, gaps over 100 ms %u. Missing rows %d.\r\n\r\n",
      s.swaps[2]-first.swaps[2], s.swaps[1]-first.swaps[1], s.swaps[0]-first.swaps[0], worst, gaps, lost_rows);
  LOG("[benchmark] %u %s in %u ms: %u swaps, %d.%d fps, %u ms max gap, %d missing rows",
      number, stop ? stop : "complete", elapsed, total, result/10, result%10, worst, lost_rows);
}
void bench_command(int armed)
{
  if (state == RUNNING) {
    if (!armed) record(GetTickCount(), "Partial - cancelled");
    return;
  }
  if (armed && carplay_link != LINK_READY) return;
  state = armed ? ARMED : OFF;
  elapsed_s = result = 0;
  LOG("[benchmark] %s", armed ? "armed for next full picture" : "cancelled");
}
void bench_tick(int fullscreen)
{
  if (state != ARMED && state != RUNNING) return;
  u32 now = GetTickCount();
  int live = fullscreen && carplay_live == LIVE_YES && carplay_link == LINK_PHONE &&
             carplay_w == FULL_W && carplay_h == FULL_H && carplay_lent != 1;
  if (state == ARMED) {
    if (!live) return;
    first = last = sample();
    began = prior = now; number++; next_row = 1000;
    width = carplay_w; height = carplay_h; started_dim = dim_state; lost_rows = 0;
    __atomic_store_n(&last_swap, now, __ATOMIC_RELAXED);
    __atomic_store_n(&largest_gap, 0, __ATOMIC_RELAXED);
    __atomic_store_n(&long_gaps, 0, __ATOMIC_RELAXED);
    __atomic_store_n(&measuring, 1, __ATOMIC_RELEASE);
    state = RUNNING;
    LOG("[benchmark] test %u started at %ux%u", number,width,height);
    return;
  }
  u32 elapsed = now - began;
  elapsed_s = (int)(elapsed / 1000);
  if (!live || elapsed >= next_row) {
    const char *why = !fullscreen ? "Partial - left fullscreen" :
        carplay_link != LINK_PHONE ? "Partial - disconnected" :
        carplay_lent == 1 ? "Partial - system view" : !live ? "Partial - video stopped" :
        now - prior > 2500 ? "Partial - sampling paused" : 0;
    record(now, why);
    next_row = (elapsed / 1000 + 1) * 1000;
  }
}
void bench_exit(void)
{
  if (state == RUNNING) record(GetTickCount(), "Partial - app closed");
}

// Keep the last phone session's result available after the USB port is freed.
// DIM_LIVE means the phone sent data. A separate thread draws the cluster.
int dim_report(void)
{
  static int phone, last, prev_state = -99, prev_layer, prev_route, prev_rate;
  static u32 base;
  int connected = carplay_link == LINK_PHONE;
  int state = dim_state, layer = display_state, route = carplay_route, rate = dim_rate;
  if (connected && !phone) { last = 0; base = display_drawn; }
  if (connected && state != DIM_WAITS && state != DIM_OFF) {
    if (state < 0) last = state;
    else if (route == 2) last = 6;
    else if (state == DIM_LIVE && display_drawn != base) last = 5;
    else if (state == DIM_LIVE) last = 7;
    else if (last != 5) last = state;
  }
  if (state != prev_state || layer != prev_layer || route != prev_route || phone != connected || rate != prev_rate) {
    LOG("[dim] phone %d, state %d, request %d, chip %d, route %d, display %d, decoded %u, drawn %u, result %d",
        connected, state, rate, dim_chip, route, layer, map_pictures, display_drawn, last);
    prev_state = state; prev_layer = layer; prev_route = route; prev_rate = rate;
  }
  phone = connected;
  return last;
}
