# Northline · Fullscreen CarPlay for Volvo Sensus

Northline is a single-purpose CarPlay app for **Volvo Sensus IHU 3.2** with factory wired CarPlay enabled. It requests a **748 × 856** picture on the center display. Open the app with a connected iPhone and it requests full view automatically. Without a phone it shows connection status. The home tile previews the picture and a tap returns to full view.

**Experimental 0.1.0 · Source only · No in-car validation of this build**

> [!CAUTION]
> Unofficial software can damage the head unit. Northline relies on the factory projection session and changes its running display settings in memory. A crash can interrupt cleanup. The factory view can stay black while another player is active. No recovery from a head-unit boot loop has been demonstrated. Keep automatic startup disabled and test only while parked. Do not run multiple CarPlay players together.

## What changed

| Area | Behavior |
| --- | --- |
| Display | CarPlay fills the available area without a dashboard or permanent FPS overlay. A 748 × 480 stream stays centered at its native size until the next connection. |
| Video | The app requests up to 60 fps. It schedules redraws on frame arrival, coalesces work when rendering falls behind, and can fall back from direct NV12 transfer to a buffered copy. |
| Touch | Full view forwards taps and swipes. The home tile leaves gestures to Sensus. |
| Camera, calls and pop-ups | The app clears the old picture and waits for the system surface to leave. When the app still has the view, recovery waits for a new frame and allows a bounded retry. Closing the view cancels recovery. |
| Startup | A guard left by an interrupted first minute suppresses one automatic resize. Choosing a manual resize starts a new guard period. A compatibility check rejects unfamiliar factory player builds. |
| Diagnostics | On the disconnected screen, the diagnostics button cycles through frame rates, timings, copy and upload, and off. It starts off. Measurements are also written to a local log. |

The phone and the factory software still handle the CarPlay connection. There is no replacement receiver, wireless pairing stack, Android Auto, browser, media dashboard, driver display integration or automatic installer in this tree.

## Build and test

Use Python 3.12. From the repository root on macOS or Linux, run the following in a fresh environment.

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python build.py
python tests/test_page.py
python tests/test_unit.py
python tests/test_speed.py
~~~

For a build alone, install [requirements.txt](requirements.txt). The build produces a Windows CE ARM application in `build/pkg` and a Homebrew package in `build/0x000000F2-0.1.0.zip`. Package ID `0x000000F2` and part number `86486272AA` are provisional. Verify availability on the intended unit. Stop if an unrelated app would be replaced. This source repository does not serve a Homebrew catalog.

### What the tests establish

* The Qt page tests exercise the layout, connection prompts, tap routing and optional counters using PySide6.
* The 45 ARM scenarios run the built executable in Unicorn. They cover interruptions, reconnects, competing players, recovery guards, unsupported players, USB selection, frame scheduling and transfer fallback. The phone, vehicle, decoder, and graphics calls are simulated.
* The work counters in [tests/speed.json](tests/speed.json) track this fork with Zig 0.17.1. The full-view sample delivered 120 simulated pictures and drew all 120. These counters do not measure real frame rate, GPU time or touch latency.
* In a separate Windows CE 7 QEMU lab with an XC40 display profile, Northline started and transitioned through expanded, fullscreen, collapsed, reopened and hidden states. That lab supplied the IVI interface. The factory session, physical camera, actual USB storage and iPhone were absent. The lab image and vehicle files are excluded.

## Diagnostics and recovery

To opt in to USB copying, create an empty folder named `Northline-logs` at the root of one USB stick. The app looks for a single matching numeric UH mount about every ten seconds while running. It creates a new numbered folder, copies up to three retained logs and appends to the current one. For example, look for `Northline-logs/Run001/view-0001.log`. The latest lines can still be buffered when power is lost. A log may contain touch coordinates, program names, timing data and crash addresses. Review it privately before sharing any excerpt.

Home can leave the app running. Normal exit attempts to restore the factory size for the next phone connection. After an interrupted run, collect diagnostics before relaunching or uninstalling. If the unit remains responsive, disconnect the phone, disable autostart, remove the app in Homebrew if needed and let the head unit fully restart without Northline. Verify stock operation before any further tests. Stop if normal operation does not return.

## Sources and credits

Reviewed on 27 December 2026. The links identify the source revisions and distinguish integrated work from related projects.

| Source | Contribution |
| --- | --- |
| [Lystic317 / Lysview](https://github.com/Lystic317/lysviewv2.0/tree/3d4481f) and [Zephyre195 / Lysview 2.0 and Lysview CarPlay](https://github.com/Zephyre195/lysviewv2.0/tree/517243d/carplay) | Original fullscreen approach, guard and display lifecycle. The newer standalone app was a comparison for the direct opening flow. |
| [nis057489 / Lysview branches](https://github.com/nis057489/lysviewv2.0/branches), [CarPlay Full](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/1867f7e) and [Sensus CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/fae240d) | The CarPlay-only frontend, core split, tile, 60 fps request, redraw scheduling, logs, tests and performance counters. See also the [Homebrew catalog](https://github.com/nis057489/SPAppstore-Repo). |
| [Shrimpwoo / Volvo Sensus CarPlay Full 0.1.10](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/a16ed14) | Direct source base for the frontend, artwork, bundled core, NV12 transfers, texture rotation, late redraws, timing counters and tests. |
| [kamilch2110 / PanelLab, Panel Drive](https://github.com/kamilch2110/PanelLab/tree/64e1eb0/PanelDrive) | Adapted the overlay recovery logic and parking test scenarios. |
| [meatmetal / Lysview fixes](https://github.com/meatmetal/lysviewv2.0/blob/79fe4de/.github/workflows/build-vbf.yml) | Adapted touch availability checks, H.264 bounds checks, resource cleanup, shutdown and circular-buffer handling. |
| [aaayd / Homebrew](https://github.com/aaayd/SPAppstore), [SampleRepo](https://github.com/aaayd/SPAppstore-SampleRepo) and [SPAppstore-Repo](https://github.com/aaayd/SPAppstore-Repo/tree/beta) | SensusAuto and SensusMirror contributed the window, video, H.264, logging and emulator foundations. Homebrew supplies packaging conventions and build tools. |
| [X119 and OpenIHU contributors](https://github.com/x119/OpenIHU), [sls13n / sensus-capture](https://github.com/sls13n/sensus-capture) and [sensus-ihu](https://github.com/sls13n/sensus-ihu) | CE runtime and SDK, screen geometry, and research on the Sensus Qt interfaces. |

### Other projects reviewed

* [kaamo5's IHU 3.0 work](https://github.com/Lystic317/lysviewv2.0/pull/6) and [zengchao0215's additional player build](https://github.com/Lystic317/lysviewv2.0/pull/2) target other hardware or software versions. This fork keeps the original IHU 3.2 compatibility check.
* [klusekP / CarPlayFull](https://github.com/klusekP/CarPlayFull) packages CarPlay Full 0.1.4. [SensusCarPlay-Source](https://github.com/klusekP/SensusCarPlay-Source), [SensusCarPlay](https://github.com/klusekP/SensusCarPlay) and [SensusPlay](https://github.com/klusekP/SensusPlay) explore separate receiver and projection work. Northline does not bundle their receiver.
* [Android Auto+](https://github.com/aaayd/SensusAndroidAutoPlus) and [lamlazy's IHUPRO](https://github.com/kamilch2110/PanelLab/blob/64e1eb0/PanelDrive/NOTICE.txt) are credited by the dashboard and driver-display projects. Those features are outside this build.
* Earlier XC40 development used [sasdallas / Sensus](https://github.com/sasdallas/Sensus), [WinXPlay](https://github.com/Peterinor/WinXPlay) and [QEMU](https://www.qemu.org/) for separate experiments. These projects are separate from the runtime.

## License

The app is licensed under [GPL-2.0-only](LICENSE). Preserve [NOTICE.txt](NOTICE.txt) and [CORE-NOTICE.txt](CORE-NOTICE.txt). The [OpenIHU runtime and SDK subset](ihu/openihu/LICENSE) retain their MIT license. The separate Python tooling from aaayd under `ihu/` retains its [PolyForm Noncommercial terms and required notice](ihu/LICENSE.md). No Volvo firmware, Apple software, vehicle dumps, owner logs or proprietary Qt libraries are distributed here.

Independent community project. Neither Volvo nor Apple endorses Northline.
