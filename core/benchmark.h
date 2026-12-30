// Northline 0.4.0, GPL-2.0-only
#pragma once
#ifdef __cplusplus
extern "C" {
#endif
enum { BENCH_UPLOAD, BENCH_SHARED, BENCH_DIRECT };
void bench_swap(int path);
void bench_input(void);
void bench_command(int armed);
void bench_tick(int fullscreen);
void bench_exit(void);
int bench_state(void);
int bench_seconds(void);
int bench_fps(void);
int bench_pending(void);
int usb_result(void);
void usb_idle_sample(unsigned idle_at);  /* zero closes the USB export gate */
int dim_report(void);
void report_line(int summary, const char *text);
void bench_flush(void);
#ifdef __cplusplus
}
#endif
