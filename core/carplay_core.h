// Modified by palmsnipe for Northline on 2026-12-27. Documentation paths updated.
/* carplay_core.h - all that an app needs to show CarPlay by itself on a Volvo Sensus head unit (IHU 3.2).
 *
 * The unit's own programs go on doing the talking with the iPhone. This makes them ask it for a larger picture at up to 60 a second, reads the
 * H.264 stream along with them, decodes it, draws it into your window and passes touches on. The upstream CarPlay Core documentation says how.
 *
 * In the order in which shell/ uses it:
 *
 *   core_start(&app);                    the log. First of all, as everything else writes into it
 *   carplay_start();                     as early as you can, before Qt: the iPhone may connect meanwhile
 *   screen_start();                      then connect screen_draw to QQuickWindow::afterRendering, as a direct connection
 *   video_came = f;                      f: have the window drawn again
 *   carplay_show(1);                     you want CarPlay on the screen
 *   carplay_place(PLACE_FULL, ...);      each time that your app's place on the screen, or carplay_live, has changed
 *   carplay_press();                     from your MouseArea's onPressed
 *   carplay_end();                       when your app ends: the unit gets its own size back
 *
 * Everything is C and may be called from the window's thread; none of it waits, except carplay_end (2 seconds at most) and log_sync. */
#pragma once
#include <ihu/ihu.h>
#ifdef __cplusplus
extern "C" {
#endif

/* ---- start ---- */
typedef struct {
  const wchar_t *data;                                 /* a folder that your app may write to, with a \ at its end. It has to be there already */
  const wchar_t *stick_logs;                           /* the logs are copied to a USB stick that has a folder of this name; 0: never */
} core_app;
void core_start(const core_app *app);                  /* app has to stay where it is */

/* ---- how things stand. Read them whenever you like; nothing calls you when they change ---- */
enum {
  LINK_RIVAL = -3,                                     /* another app shows CarPlay in this way already. Goes on by itself when that has ended */
  LINK_OTHER,                                          /* this unit has another DiPO.exe than the one this was made for. Nothing was changed */
  LINK_CLOSED,                                         /* DiPO.exe cannot be read or written */
  LINK_NONE, LINK_READY, LINK_PHONE                    /* not found yet; there; there, with an iPhone */
};
extern volatile int carplay_link;
extern volatile int carplay_size;                      /* the iPhone's picture. 0: the unit's own size; 1: large from the next connection on; 2: large; 3: the unit's own from the next connection on */
enum { LIVE_NO_DECODER = -4, LIVE_NO_PICTURE, LIVE_NO_ANSWER, LIVE_NO_RING, LIVE_NO, LIVE_ASKED, LIVE_YES };
extern volatile int carplay_live;                      /* LIVE_YES: there is a picture. Below 0: why it ended; carplay_show(1) tries once more */
extern volatile int carplay_x, carplay_y, carplay_w, carplay_h;      /* the picture, and where it is in full view. carplay_w 0: there is none */

/* ---- CarPlay ---- */
void carplay_start(void);
void carplay_resize(void);                             /* the large size from the next connection on. carplay_start does it too, unless the last start ended badly */
void carplay_show(int on);                             /* 1: shown whenever your app is on the screen, until 0 or until it fails */
void carplay_end(void);

/* ---- the picture ---- */
enum { FULL_X = 10, FULL_Y = 56, FULL_W = 748, FULL_H = 856 };       /* the place that an app gets in full view, and the size that the iPhone is asked for */
enum { PLACE_NONE, PLACE_TILE, PLACE_FULL };           /* not on the screen, opened on the home screen, full view */

/* Where the picture goes, in pixels of the screen; gives 1 if there is one now.
 * PLACE_FULL: the whole picture, in the middle of the full view, whatever x, y, w and h are.
 * PLACE_TILE: as wide as w, and as much of its lower part as fits into h, because the iPhone cannot be asked for another shape before it connects
 * anew. No touches are passed on there: the unit turns the pages of its home screen with the same swipes (The upstream CarPlay Core documentation). */
int carplay_place(int place, int x, int y, int w, int h);
int screen_start(void);                                /* 0: OpenGL ES cannot be had */
void screen_draw(void);                                /* on the drawing thread, with Qt's context: draws over what Qt has drawn, and leaves its settings alone */
void screen_requested(void);                           /* GUI thread, before scheduling a video redraw */
void screen_swapped(void);                             /* drawing thread, direct frameSwapped signal */
typedef struct {
  unsigned swaps, waits, wait, upload, submit, swap;
  unsigned age, copies, copy, y, uv, pairs, direct;
} screen_timing;
void screen_read_timing(screen_timing *out);           /* GUI sample, totals in elapsed milliseconds */
/* Monotonic totals, sampled from the GUI thread. Take unsigned differences.
 * The input is read from the head unit's ring, not measured on the phone. */
unsigned carplay_inputs(void);                         /* H.264 records with picture data, excluding configuration-only records */
unsigned carplay_queue_stalls(void);                   /* read passes stopped by the decoder queue with unread data */
unsigned video_decoded(void);                          /* nonempty decoder outputs, before dropping older frames */
unsigned video_buffered(void);                         /* frames published for display, packed or direct */
unsigned screen_fresh_draws(void);                     /* new frames submitted to GL */
unsigned screen_fresh_swaps(void);                     /* completed swaps containing a new video frame */
void screen_fps_corner(int on);                        /* reserve the 288 x 48 top right corner for the QML counter in full view */
void screen_hole(int x, int y, int r);                 /* a round place left out of the picture, for a button of yours; r 0: none */
extern void (*volatile video_came)(void);              /* called for each decoded picture, on the decoder's thread: only pass a signal on */
extern volatile unsigned video_pictures, screen_drawn; /* how many have been decoded, and drawn */

/* ---- touches ---- */
void carplay_press(void);                              /* a finger has come down on the picture in full view; where, the core finds out itself */

/* ---- the log: <data>out\view-NNNN.log, of the last three runs. %d %u %x %s %c, and %S for 16-bit text ---- */
enum { LOG_ERROR, LOG_INFO, LOG_DETAIL };
void log_line(int level, const char *f, ...);          /* from any thread, never waits for the disk. Nothing private belongs into it */
void log_sync(void);                                   /* waits until all of it is on the disk, a second at most: before a step that may end badly */
#define LOGE(...) log_line(LOG_ERROR, __VA_ARGS__)
#define LOG(...) log_line(LOG_INFO, __VA_ARGS__)
#define LOGD(...) log_line(LOG_DETAIL, __VA_ARGS__)
#ifdef __cplusplus
}
#endif
