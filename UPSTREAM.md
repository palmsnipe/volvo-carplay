# Northline 0.4.0 integration notes

Reviewed 28 December 2026. Northline is a wired, full-view player for Sensus IHU 3.2. The factory receiver still connects to the phone. Keep one fullscreen player installed. There is no dashboard, new pairing service, automatic startup requirement or firmware image in this project.

## Repository update on 28 December

The first Homebrew catalog distributes the [0.4.0 source build](https://github.com/palmsnipe/volvo-carplay/tree/19b23fc6abc282a020c213bf1f14accf0c529d95). It keeps the same executable and version code.

* [CarPlay Full 0.6.7](https://github.com/nis057489/Sensus_Fullscreen_Carplay/commit/aefdc5d8c5) and [Core after our pin](https://github.com/nis057489/Sensus-CarPlay-Core/compare/59d4c5e...fd06a1d) focus on the IHU 3.0 rendering path.
* [Shrimpwoo 0.1.28](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/d556ce1eb4) adds parked touch diagnostics. Northline retains its existing gesture handling.
* Track alew3’s [map cleanup](https://github.com/alew3/Sensus-CarPlay-Core/commit/9b90e1e952) and [adapter map sizes](https://github.com/alew3/Sensus-CarPlay-Core/commit/e5683a1c0c) separately. Check shutdown, reconnect and return of the Volvo map before adopting changes to display ownership.

## What changed

| Source | What Northline uses | Limits |
| --- | --- | --- |
| [Core 59d4c5e](https://github.com/nis057489/Sensus-CarPlay-Core/tree/59d4c5e1fb3eccef2a0c214d3071ce632841992c) and [CarPlay Full testing 0.6.6](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/0e722cbb7a2c67df07830c68d3e16c96264b9149) | Core's length-aware H.264 reader on both streams. The manifest requests the same non-media audio priority as Full. | Northline retains its 3.2-only session code, renderer, recovery guards, USB writer and Qt shell. No 3.0 video plane or forced reconnect. |
| [alew3's Core work](https://github.com/alew3/Sensus-CarPlay-Core/pulls) | Bounded retry when the video queue appears late, wait for the decoder copy during shutdown, prevent a full log line from stalling, release display handles, stop the map on normal exit and try to restore the previous layer on next start. See [individual credits](README.md#sources-and-credits). | Only selected changes. No blanket merge of the [combined test branch](https://github.com/alew3/Sensus-CarPlay-Core/pull/14). The local [patch](core/driver-display.patch) also skips a hidden instrument map. |
| [Shrimpwoo CarPlay Full 0.1.24](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/b8e22f5) and [Lysview 2.1.7](https://github.com/Shrimpwoo/lysviewv2.1/tree/32aca33) | Retained the earlier EGL trial and presentation counters. Northline logs separate map decoding and cluster drawing. | New per-buffer experiments, QR reports, diagnostic gesture modes and alternate map geometry need separate comparison. Direct rendering remains optional. |
| [Lysview CarPlay 1.0.0](https://github.com/Zephyre195/lysviewv2.0/tree/8baa44f/carplay), [Pure](https://github.com/Aegon1113/Lysview-Pure/tree/0616a61) and [Apex](https://github.com/Enzo-Amorim/apex/tree/565c158) | Interface comparison. Keep the phone picture as the entire active view. | No sport instruments, replacement gauges or separate dashboard. |
| [SensusCarPlay 1.0.11 beta](https://github.com/klusekP/SensusCarPlay/releases/tag/v1.0.11-beta), [source](https://github.com/klusekP/SensusCarPlay-Source/tree/e9e8c5f), [Aster](https://github.com/KristupasTrr/SensusCarPlay-Source/tree/5e58228) and [CN](https://github.com/LuSuAllen/SensusCarPlay-CN) | Separate receivers and their derivatives are references for UX and diagnostics. | Their USB ownership, audio, pairing and app lifecycles are different. Their feature claims do not transfer to Northline. |
| [Danie-dup](https://github.com/Danie-dup/lysviewv2.0/tree/dim-navigation), [mazzarin](https://github.com/mazzarin/Sensus-CarPlay-Core/tree/ihu30-camera-reconnect) and [Volvo_carplay](https://github.com/georgeradu85/Volvo_carplay) | Compatibility and packaging comparison only. | No 3.0 port or direct USB installer. Install the Northline app package in Homebrew. |

## What remains open

* **Cold connection.** The phone can negotiate 748 × 480 or a single screen before Northline starts. Reconnect once with the app open. A [2021 XC40 report](https://github.com/nis057489/Sensus_Fullscreen_Carplay/issues/2) confirms center video on a different build and explicitly leaves DIM untested.
* **Driver map.** The phone, factory player, navigation configuration and display must all cooperate. The app requests a separate 640 × 384 picture. Sensus must already show the map layer. [Lysview owner reports](https://github.com/Zephyre195/lysviewv2.0/issues/4) concern a different version. Whether a particular phone shows the map and turn card, and how long it stays stable, needs a parked test.
* **Returning to factory CarPlay.** The original page can stay blank or keep the wrong size. [Handoff changes](https://github.com/alew3/Sensus-CarPlay-Core/pull/17) remain experimental. Do not switch players repeatedly. Stop the trial if the camera, audio or either display misbehaves.
* **Repeated launches.** [Allocation reuse](https://github.com/alew3/Sensus-CarPlay-Core/pull/11) is still under review. Northline does not persist a process address for reuse between launches. Repeated app restarts can therefore consume additional memory in the factory process until the unit restarts.
* **Hardware.** Call audio, microphone, steering controls, camera priority, actual map visibility, long trips, wake from sleep, real frame rate and touch latency have no Northline 0.4.0 vehicle validation. There is no HUD projection, native wireless receiver or Android Auto mode.

## Reading a parked test

Use the [parked benchmark](README.md#parked-benchmark). No benchmark is needed for ordinary use. Leave automatic startup disabled. When disconnected the settings page shows the last map result for the current app run. Check the cluster with your own eyes before treating a draw count as a visible map.

| Evidence | Meaning |
| --- | --- |
| `view-####.log` lines labeled `[dim]` | Changes of connection, map state, requested rate, decoder, navigation source, display state and cumulative counters. No touch coordinates in new touch events. |
| `stats-####.csv` | Per-interval counts. `map_decoded` counts map decoder outputs. `cluster_draws` counts draw operations, including any redraws. Separate them from center screen swaps. |
| `brief-####.txt` | Completed or interrupted sample totals. A single app run can include multiple tests. |
| `dim` | 0 off, 1 waiting for phone, 2 reconnect, 3 requested, 4 no stream, 5 receiving map. Negative values describe errors or fallback. |
| `display` | −1 unavailable, 0 inactive, 1 display worker running. A running worker alone proves no visible output. |
| `route` | 0 none, 1 phone, 2 Volvo. End the Volvo route before testing. |
| `dim_rate` | Requested map rate. A previous request can remain here while the map is off. |
| Map decoder outputs with no cluster draws | Check the factory Show Map setting and whether the standard Volvo map is visible without a destination. |
| Map draws but nothing visible | Save the logs, note the phone app and what the cluster showed, then turn DIM off. |

## Rechecking changes

The [build](build.py) applies the patch in a disposable directory under `build/`. The tracked submodule stays on official Core. When moving the pin, check every patch hunk, compare the three local C overrides to Core, and run the [test commands](README.md#build-and-test). The upstream H.264 comparison also runs with `python vendor/carplay-core/tests/test_h264.py`. Keep private vehicle logs and firmware out of commits.
