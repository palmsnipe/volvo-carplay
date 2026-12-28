# Northline · Fullscreen CarPlay for Volvo Sensus

Northline is a single-purpose CarPlay app for **Volvo Sensus IHU 3.2** with factory wired CarPlay enabled. It requests a **748 × 856** picture on the center display. Open the app with a connected iPhone and it requests full view automatically. Without a phone it shows connection status. The home tile previews the picture and a tap returns to full view.

**Experimental 0.3.0 · Build from source · Not yet validated in a vehicle**

> [!CAUTION]
> Unofficial software can damage the head unit. Northline relies on the factory projection session and changes its running display settings in memory. A crash can interrupt cleanup. The factory view can stay black while another player is active. No recovery from a head-unit boot loop has been demonstrated. Keep automatic startup disabled and test only while parked. Do not run multiple CarPlay players together.

## Northline 0.3.0

This version uses the CarPlay Core revision shipped with CarPlay Full 0.5.1. It follows phone connections while the tile is closed and tracks when the car borrows the display. Northline keeps its Home and camera checks and adds similar handling for calls.

On compatible graphics drivers, Northline now tries EGL image sharing on the first full-size picture. It checks pixels before using decoder buffers directly and waits for the GPU before releasing them. Shrimpwoo 0.1.17 requires direct rendering at full size. Northline keeps the shared and texture-upload fallbacks for units where direct rendering fails. The benchmark reports which paths actually ran.

| Area | Behavior |
| --- | --- |
| Video | Requests up to 60 fps. The renderer can use decoder buffers directly, shared textures or a copy depending on the unit. The decoder can present frames without waiting to reorder them. The actual phone and hardware determine throughput. |
| Parking camera | Waits for the camera to leave and a fresh full-size stream to arrive. If Sensus has returned a previously fullscreen session to its tile, Northline requests fullscreen once. Sensus can decline. Closing the app, disconnecting the phone or a competing overlay cancels that return. |
| Calls and pop-ups | A call can return to a previously fullscreen session after a fresh picture. Suppresses stale pictures and touches during interruptions. A stalled picture has a bounded retry. |
| Touch | Full view forwards taps and swipes. The home tile leaves gestures to Sensus. |
| Driver display (DIM) | An optional second iPhone navigation picture, off on first use. The center screen has priority. If it falls behind, the map can drop out for that connection. |
| Diagnostics | With the phone unplugged, choose **Show FPS** in full view for a session-only badge. Arm the optional 60-second test to record fresh frame swaps, stalls and transfer paths. A marked USB stick receives the log and benchmark reports. |
| Startup | A guard left by an interrupted first minute suppresses one automatic resize. The app checks for other players and known factory program versions. |

This app uses factory wired CarPlay. It has no dashboard, browser, wireless receiver or Android Auto.

### Optional driver display

**Start with DIM off.** Check center-screen video, touch, sound and returning from system screens while parked. For a separate experiment, disconnect the phone and open **Map and diagnostics** in Northline's tile. In full view choose **On**. In Sensus select **Settings → My Car → Displays → Driver Display Information → Show Map**. Names vary. Reconnect the iPhone. Avoid running a route in the car's own navigation at the same time.

The choice persists. Unplug and choose **Off** to disable it. The driver display is experimental. It can stutter, freeze, interrupt CarPlay or restart Sensus. It needs a compatible instrument cluster and factory software. Core supports center-screen playback on two known factory player builds. The second build, `0F5D5C05`, lacks map support. A successful center-screen check does not establish DIM compatibility.

## Build and test

Use Python 3.12. The pinned [CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/cfc112a080e8433a178b9aaf8fbda6e5094c952a) submodule supplies the base renderer, driver display, codec and ARM test fixtures. Northline builds its own lifecycle, renderer, benchmark and log writer from `core/`. A GitHub source ZIP omits it. For an existing checkout run `git submodule update --init --recursive`. For a new checkout on macOS or Linux, run the following.

~~~sh
git clone --recurse-submodules https://github.com/palmsnipe/volvo-carplay.git
cd volvo-carplay
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python build.py
python tests/test_page.py
python tests/test_unit.py
python tests/test_speed.py
~~~

For a build alone, install [requirements.txt](requirements.txt) and run `python build.py`. This produces the ARM app in `build/pkg`, an offline repository ZIP and a Homebrew USB package.

### Homebrew on the car

1. Verify the VBF with `(cd build/Homebrew-0.3.0 && shasum -a 256 -c SHA256SUMS)`. Copy the **contents** of `build/Homebrew-0.3.0/USB` to a FAT32 stick. Omit the empty `Northline-logs` folder to skip log copying.
2. While parked, unplug the iPhone. Leave automatic startup disabled. Follow [CarPlay Full's compatibility guidance](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/81d508be6bb0748cdb5a423283f75166843d1a45) about other players. Do not install alongside Lysview or another fullscreen player.
3. Open **Homebrew → Repositories → Install from USB → Northline** and inspect `Northline-0.3.0.vbf`. Package ID `0x000000F2`, version code 3 and part `86486272AC` identify this build. The ID is provisional. Proceed only for **Not installed yet** or a verified update of Northline 0.1.0 or 0.2.0. A conflict can still have an Install button. Cancel any unrelated replacement or unexpected state.
4. After Homebrew finishes, open Northline and then connect the iPhone. If it stays at 748 × 480, try one reconnect. If needed let the head unit restart without the phone before opening Northline again.

This repository does not publish a Homebrew catalog. Use the app-only VBF through Homebrew.

### What the tests establish

* The Qt page tests exercise the layout, connection prompts, tap routing and optional counters using PySide6.
* The 101 ARM scenarios run the built executable in Unicorn. They cover camera and Home timing, a camera return with DIM active, reconnects, competing players, recovery guards, USB selection and retry, completed and interrupted benchmarks, driver display fallback and direct or copied rendering. The phone, vehicle, decoder, and graphics calls are simulated.
* The work counters in [tests/speed.json](tests/speed.json) track this fork with Zig 0.17.1. The full-view sample delivered 120 simulated pictures and drew all 120. These counters do not measure real frame rate, GPU time or touch latency.
* In a separate Windows CE 7 QEMU lab with an XC40 display profile, Northline from the Homebrew import started and transitioned through expanded, fullscreen, collapsed, reopened and hidden states. That lab supplied the IVI interface. The factory session, physical camera, actual USB storage and iPhone were absent. The lab image and vehicle files are excluded. A separate macOS harness used Homebrew 1.1.5’s USB reader to verify all 16 files and five simulated installation states.

## Parked benchmark

1. Open Northline with the iPhone unplugged. Tap **Map and diagnostics** in the tile to enter full view. If the startup guard offers **Use the full size**, investigate the previous shutdown first. Leave the driver display off for the first run.
2. Tap **Arm 60 s test**. Tap again to cancel. Connect the iPhone and open full view if needed. The timer starts only with a live 748 × 856 picture. Keep that view open for the countdown. Use the same moving content for comparisons. A static screen may receive few new pictures.
3. When the countdown ends, unplug the phone and leave Northline open in full view. The button shows the result. A system interruption, loss of video, leaving full view, a long sampling pause or an orderly early exit can produce a partial report. A crash may leave only the log and some samples.
4. Insert the stick with the **Northline-logs** folder. Wait for **Logs copied to USB** and let USB activity settle before removing it. If the phone and stick share a port they can be used in sequence. A retry resumes at the last byte. With multiple marked sticks, copying pauses until only one remains.

Each session has a numbered log. **stats-####.csv** records roughly one row per second, with elapsed and interval milliseconds, received pictures, decoder output, fresh draws, swaps by path and the DIM, live and borrowed-display states. Rows are counts during each interval. **brief-####.txt** gives the test number, duration, size, completion status, average swaps per second, totals, longest gap and gaps over 100 ms including the edges of the sample. Several tests in one app session share files. A fresh swap is a Qt frame-swapped callback following a new picture. It cannot establish physical panel refresh or touch latency. The separate **Show FPS** badge counts draws. Northline uses USB text reports instead of Shrimpwoo's QR format.

## Diagnostics and recovery

To opt in to USB copying, create an empty folder named `Northline-logs` at the root of one USB stick. The app looks for a single matching numeric UH mount about every ten seconds while running. It creates a new numbered folder, copies up to three retained sessions and appends to the current one. For example, look for `Northline-logs/Run001/view-0001.log`. The latest lines can still be buffered when power is lost. A log may contain touch coordinates, program names, timing data and crash addresses. Review it privately before sharing any excerpt.

Home can leave the app running. Normal exit attempts to restore the factory size for the next phone connection. After an interrupted run, collect diagnostics before relaunching or uninstalling. If the unit remains responsive, disconnect the phone, disable autostart, remove the app in Homebrew if needed and let the head unit fully restart without Northline. Verify stock operation before any further tests. Stop if normal operation does not return.

## Sources and credits

Reviewed on 28 December 2026. The links identify the source revisions and distinguish integrated work from related projects.

| Source | Contribution |
| --- | --- |
| [Lystic317 / Lysview](https://github.com/Lystic317/lysviewv2.0/tree/3d4481f) and [Zephyre195 / Lysview 2.0 and Lysview CarPlay](https://github.com/Zephyre195/lysviewv2.0/tree/517243d/carplay) | Original fullscreen approach, guard and display lifecycle. The optional map comes from Lysview via CarPlay Core. The standalone app informed the direct opening flow. |
| [nis057489 / Lysview branches](https://github.com/nis057489/lysviewv2.0/branches), [CarPlay Full](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/81d508be6bb0748cdb5a423283f75166843d1a45) and [Sensus CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/cfc112a080e8433a178b9aaf8fbda6e5094c952a) | CarPlay Full 0.5.1 reference app, phone connection and display ownership changes, map controls, shared Core, direct rendering, driver display, startup handling, timing and tests. See also the [Homebrew catalog](https://github.com/nis057489/SPAppstore-Repo). |
| [Shrimpwoo / Volvo Sensus CarPlay Full 0.1.10](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/a16ed14) | Initial frontend, artwork, rendering and tests. The [0.1.13 fork](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/daec8325c17cc5e76bcdd2edb8f97618898ee145) contributed the camera state machine, Home timing and test cases. [0.1.16](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/c475f45) and [0.1.17](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/adfe60b79862479d1b555bd9c2ee671718853f8d) informed the early EGL trial, decoder buffer reservation and counting fresh swaps by rendering path. |
| [kamilch2110 / PanelLab, Panel Drive](https://github.com/kamilch2110/PanelLab/tree/64e1eb0/PanelDrive) | Adapted the overlay recovery logic and parking test scenarios. |
| [meatmetal / Lysview fixes](https://github.com/meatmetal/lysviewv2.0/blob/79fe4de/.github/workflows/build-vbf.yml) | Adapted touch availability checks, H.264 bounds checks, resource cleanup, shutdown and circular-buffer handling. |
| [aaayd / Homebrew](https://github.com/aaayd/SPAppstore), [SampleRepo](https://github.com/aaayd/SPAppstore-SampleRepo) and [SPAppstore-Repo](https://github.com/aaayd/SPAppstore-Repo/tree/beta) | SensusAuto and SensusMirror contributed the window, video, H.264, logging and emulator foundations. Homebrew supplies packaging conventions and build tools. |
| [X119 and OpenIHU contributors](https://github.com/x119/OpenIHU), [sls13n / sensus-capture](https://github.com/sls13n/sensus-capture) and [sensus-ihu](https://github.com/sls13n/sensus-ihu) | CE runtime and SDK, screen geometry, and research on the Sensus Qt interfaces. |

### Other projects reviewed

* [kaamo5's IHU 3.0 work](https://github.com/Lystic317/lysviewv2.0/pull/6) and [zengchao0215's additional player build](https://github.com/Lystic317/lysviewv2.0/pull/2) target other hardware or software versions. Core incorporates the second player check. Northline targets IHU 3.2.
* [klusekP / CarPlayFull](https://github.com/klusekP/CarPlayFull) packages CarPlay Full 0.1.4. [SensusCarPlay-Source](https://github.com/klusekP/SensusCarPlay-Source), [SensusCarPlay](https://github.com/klusekP/SensusCarPlay) and [SensusPlay](https://github.com/klusekP/SensusPlay) explore separate receiver and projection work. Northline does not bundle their receiver.
* [Android Auto+](https://github.com/aaayd/SensusAndroidAutoPlus) and [lamlazy's IHUPRO](https://github.com/kamilch2110/PanelLab/blob/64e1eb0/PanelDrive/NOTICE.txt) are credited by the dashboard and driver-display projects. Those features are outside this build.
* Earlier XC40 development used [sasdallas / Sensus](https://github.com/sasdallas/Sensus), [WinXPlay](https://github.com/Peterinor/WinXPlay) and [QEMU](https://www.qemu.org/) for separate experiments. These projects are separate from the runtime.

## License

The app is licensed under [GPL-2.0-only](LICENSE). Preserve [NOTICE.txt](NOTICE.txt) and [CORE-NOTICE.txt](CORE-NOTICE.txt). The [OpenIHU runtime and SDK subset](ihu/openihu/LICENSE) retain their MIT license. The [FFmpeg 7.1.6](https://ffmpeg.org/) subset used for the map is licensed under LGPL-2.1-or-later. Its source, notices and license are in the pinned submodule under `third_party/ffmpeg`. The separate Python tooling from aaayd under `ihu/` retains its [PolyForm Noncommercial terms and required notice](ihu/LICENSE.md). No Volvo firmware, Apple software, vehicle dumps, owner logs or proprietary Qt libraries are distributed here.

Independent community project. Neither Volvo nor Apple endorses Northline.
