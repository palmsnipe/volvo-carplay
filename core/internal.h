/* internal.h - what the files of the core share among themselves. Apps use carplay_core.h only. */
#pragma once
#include "carplay_core.h"
#include "util.h"

/* ---- log.c ---- */
extern const core_app *core;
typedef struct { int cs[8]; } lock;                    /* CRITICAL_SECTION */
#define lock_init(l) InitializeCriticalSection(l)
#define lock_in(l) EnterCriticalSection(l)
#define lock_out(l) LeaveCriticalSection(l)
HANDLE thread_start(const char *name, DWORD (*fn)(void *), void *arg, DWORD stack, int priority);     /* 251: normal; smaller is more urgent */
void *dll_function(HANDLE dll, const char *name);      /* with a line in the log if it is not there */
HANDLE dll_load(const char *name);
extern void *(*copy_fast)(void *, const void *, size_t);    /* the unit's own memcpy */
void touch_stack(int pages);                           /* before a function with large frames runs on a thread */

/* ---- carplay.c ---- */
void carplay_on(int place);                            /* PLACE_... Only in full view are touches passed on */
void set_start_codes(u8 *p, u32 n);                    /* in place of each unit's length */

/* ---- video.c ---- */
extern volatile int video_failed;                      /* 1: the decoder cannot be had */
void video_start(int width, int height, int crop_x, int crop_y, int crop_w, int crop_h);     /* a new stream */
void video_push(const u8 *p, u32 n, u32 ts, int config);
int video_room(void);                                  /* how many more video_push takes now */
void video_stop(void);
void video_drawn(void);                                /* the picture that video_take gave has been drawn: for the log */
typedef struct {
  const u8 *y, *uv;
  int w, h, pitch, fresh, direct;
  u32 age, copy;
} video_frame;
/* Render thread only. A direct frame borrows an OMX output. Call
 * video_uploaded after both client-memory reads, including failure paths. */
int video_take(video_frame *frame);
void video_uploaded(void);
void video_direct(int mode);  /* 0 packed copy, 1 contiguous OMX, 2 also strided */
