# Northline · Fullscreen CarPlay for Volvo Sensus

Northline brings together the latest improvements and bug fixes from [community contributors](#sources-and-credits) to make **fullscreen wired CarPlay reliable on Volvo Sensus IHU 3.2**. We review each change for this hardware, test it alongside the others and credit the original project. [Integration notes](UPSTREAM.md) explain what we adopted and what still needs testing.

The goal is simple. Plug in your iPhone and tap **Northline**. CarPlay fills the available **748 × 856** center view, with no extra dashboard. The Home tile previews the lower part of the picture at full width, so the top is cropped. Tap it to return to fullscreen. The app requires factory wired CarPlay and targets **IHU 3.2 only**.

**0.4.38 · Startup and shutdown safeguards · Bench testing only · Not yet validated in a vehicle**

> [!CAUTION]
> **Park Assist warning, updated 31 December 2026.** We recommend postponing in-car testing of all versions. A [2019 XC40 owner using Lysview 0.1.0](https://github.com/Lystic317/lysviewv2.0/issues/10) reported a head-unit reboot and later loss of engine and dashboard operation following repeated Park Assist alerts. The cause, head-unit revision and relevance to Northline are unknown. Do not attempt to reproduce this in a vehicle. Keep automatic startup disabled.
>
> A [2019 XC60 owner using Lysview 2.1.0](https://github.com/Zephyre195/lysviewv2.0/issues/14) also reported freezes and head-unit reboots when pressing Home during or just after reversing camera dismissal on wired IHU 3.2. The same owner [later reported a reboot without pressing Home](https://github.com/Zephyre195/lysviewv2.0/issues/14#issuecomment-8223338519) while stopped in Drive. The cause remains unknown. Northline can also ask for fullscreen after the camera closes. The simulator cannot rule out this failure.
>
> The [CarPlay Full 0.8.2 developer](https://github.com/nis057489/Sensus_Fullscreen_Carplay/pull/20) also reported an XC40 IHU 3.2 reboot just after requesting CarPlay. A separate diagnostic program may have contributed. The cause is unknown. There is no evidence connecting it to decoder alignment.
>
> Unofficial software can damage the head unit. Northline relies on the factory projection session and changes its running display settings in memory. A crash can interrupt cleanup. The factory view can stay black while another player is active. No recovery from a head-unit boot loop has been demonstrated. Do not run multiple CarPlay players together.

## Compare media priority on a bench

Version 0.4.20 tests whether Sensus shows its own song title over fullscreen Maps when the steering wheel skips a track. It adds no notification of its own. Both versions use factory wired CarPlay and the same package ID. Installing either replaces the other.

| Version | AudioOutputPriority | Role |
| --- | --- | --- |
| 0.4.19 | 1 | Baseline, other |
| 0.4.20 | 0 | Media, may interrupt FM when opened |

Use the same phone, music app, Maps view, driver map setting and connection order. Compare 0.4.19, then 0.4.20, then 0.4.19 again. Record whether the song changes, a title appears over Maps and FM continues playing when Northline opens. Logs can confirm the startup priority and some system overlays. They cannot identify a song banner.

Both comparison builds are archived on GitHub. See [0.4.19](packages/0x000000F2-0.4.19.zip), [0.4.20](packages/0x000000F2-0.4.20.zip) and [checksums](archive.json). All versions currently listed in Homebrew use priority 0. Choosing 0.4.37 under **Northline → Versions** removes the latest startup and shutdown safeguards and keeps priority 0.

## Install through Homebrew

Use an isolated test bench while the Park Assist report remains unresolved.

**Before updating**, save any logs you need. [Homebrew PR #41](https://github.com/aaayd/SPAppstore/pull/41) reports that the fallback installer can lose app data if it fails to move the data folder back. The author reproduced this in an emulator. Our normal downgrade and upgrade test did not simulate that failure.

If you already use the default repository, refresh **Repositories**. If you previously selected the temporary media branch, return to **main**. Both published copies of 0.4.20 have the same checksum.

With [Sensus Homebrew](https://github.com/aaayd/SPAppstore) already installed and online, open **Repositories → Add repository** and enter this address.

```text
palmsnipe/volvo-carplay
```

1. Park first, disconnect the iPhone and leave automatic startup disabled. Confirm **IHU 3.2** and working factory wired CarPlay. Do not override an incompatibility warning or install alongside Lysview or another fullscreen player.
2. Check that **Northline for Volvo Sensus** loads. Refresh the repository if necessary. In the app list, select **Northline 0.4.38** from this source. Choose **Install** for a first installation or **Update** for a verified earlier Northline. Cancel if another app uses the same ID or the source is unexpected.
3. Wait for Homebrew to finish and follow any restart prompt. Open **Northline** and plug in the iPhone. Check center video and touch before trying the [optional driver map](#optional-driver-display).

The [catalog](spappstore.json) is public and deliberately omitted from Discover during vehicle testing. No USB stick, build tools or separate download are needed. This is package `0x000000F2`, version code `42`, part `86486272BP`. Homebrew lists the 12 most recent previous releases under **Versions**. Earlier ZIPs stay in [packages](packages/) with their [checksums](archive.json). Reinstalling an older package requires a functioning Homebrew installation. For updates check the source under **Apps → Manage** in Homebrew 1.7 or **Installed** in 1.6, then refresh **Repositories**. [Homebrew tracks the installation source](https://github.com/aaayd/SPAppstore/blob/main/docs/repositories.md). Adding a repository alone does not install an app or switch its source.

## What changed in 0.4.38

Northline now waits for the Sensus layout signals and a working page before starting the CarPlay worker. If it cannot confirm exclusive access, it leaves factory CarPlay alone. This can delay startup when a phone is already connected. The decoder also waits for a picture copy to finish before releasing its buffers, and Northline checks that it owns the menu lock before clearing a reply.

The [MoudLabs.Borealis stability audit](https://github.com/mabdelhafizstudio/MoudLabs.Borealis/blob/17f046fd6ad22f3701d8739ce7dcde9b9353e84e/docs/stability.md) by mabdelhafizstudio prompted these checks. All 14 new cases failed on 0.4.37 in simulation. The reported vehicle reboots remain unexplained. [Tests and limitations](UPSTREAM.md#0438--startup-and-shutdown)

## What changed in 0.4.37

Northline could turn off the driver map on the fourth short connection even when the map had worked each time. A connected iPhone with an active map now resets the failed attempt count. The separate startup safeguards remain in place.

DIM stays off by default. If an earlier version switched it off, this update respects that setting. Selecting a map rate again is a manual choice. This fix does not address the reported reboots.

Thanks to [nis057489’s CarPlay Core fix](https://github.com/nis057489/Sensus-CarPlay-Core/commit/2aece26fdbdfb0b088acca18300fde9b63373eed). [Tests and limitations](UPSTREAM.md#0437--short-driver-map-connections)

## What changed in 0.4.36

A Sensus message can move live fullscreen CarPlay into the Home tile. If Northline sees that move while the message is visible, it now waits for the normal menu and a fresh full-size picture, then asks Sensus once to restore fullscreen. If Sensus declines, the tile stays live.

Home before or after the message still takes priority. A Home press during the message can look exactly like an automatic move. If the tile appears only after dismissal, tap it to expand. This change does not add a song banner or address the reported reboots.

Thanks to [iPlayView #154](https://github.com/ZsomborRajki/iPlayView/pull/154) and [CarPlay Core #7](https://github.com/nis057489/Sensus-CarPlay-Core/pull/7). [Tests and limitations](UPSTREAM.md#0436--sensus-messages)

## What changed in 0.4.35

* When the factory CarPlay receiver restarts, Northline releases the old menu queue before it opens another one. It also cleans up after an incomplete setup and on exit.
* If the app closes normally just after drawing its first frame, it now records that success before exiting. This prevents a quick exit from unnecessarily switching future launches to the heavier graphics mode. A start with no confirmed frame still keeps the fallback.

Thanks to [iPlayView’s menu cleanup](https://github.com/ZsomborRajki/iPlayView/pull/147) and [graphics fallback investigation](https://github.com/ZsomborRajki/iPlayView/pull/151). [ARM tests and limitations](UPSTREAM.md#0435--receiver-and-window-cleanup) cover both changes. Neither addresses the reported vehicle reboots.

## What changed in 0.4.34

The software decoder for the optional driver map now saves 64-bit registers on eight-byte boundaries. This is a small internal change. There is no measured speed or stability gain in a vehicle. The center display, camera and call handling are unchanged. DIM stays off by default.

Thanks to [tykim3493’s Sensus Play 2.2.20](https://github.com/tykim3493/SPAppstore-KR/commit/a3dc6499bb588afb6118a1d65737d535af14d8ae) for the alignment change. [ARM test and limits](UPSTREAM.md#0434--driver-map-alignment)

## What changed in 0.4.33

A tap near the top of the screen could disappear just as fullscreen CarPlay opened. The video was already visible while the touch area still covered only the lower part of the display. Northline now updates the touch area before reporting live video on a normal fullscreen start.

Thanks to [nis057489’s CarPlay Core fix](https://github.com/nis057489/Sensus-CarPlay-Core/commit/745040d09d05e9fb8e56a049888e3051c61e8cd3). We reproduced the missed tap on both simulated IHU 3.2 profiles. [First frame tests](UPSTREAM.md#0433--first-tap) also cover an incoming call and camera takeover. The fix still needs hardware validation.

## What changed in 0.4.32

When the optional driver map uses software decoding, Northline now searches for a keyframe only at startup and during recovery. This saves a scan of each compressed picture while the map is playing. DIM stays off by default. Center video, touch, camera and call behavior are unchanged.

Thanks to [nis057489’s CarPlay Core PR #16](https://github.com/nis057489/Sensus-CarPlay-Core/pull/16). The [ARM comparison](UPSTREAM.md#0432--driver-map-decoding) measures the extra reads that were removed. We have no in-car latency measurements for this version.

## What changed in 0.4.31

Northline wakes less often while waiting for the phone or sitting idle with the tile closed. In the ARM simulator, wakeups fell from 93.8 to 65.8 per second while waiting and from 111.8 to 84.0 with the tile closed. Fullscreen playback and the visible tile still measured 12.3 wakeups per frame. These counts do not measure battery use or actual vehicle performance.

This change applies only before a driver map rate has been selected in the current run. DIM stays off by default. The active playback, camera and call paths are unchanged. Thanks to [nis057489’s CarPlay Core 0.8.1 work](https://github.com/nis057489/Sensus-CarPlay-Core/pull/15) for the idea. [Timing tests and limitations](UPSTREAM.md#0431--idle-timing)

## What changed in 0.4.30

The software decoder for the optional driver map kept logging every frame as its first. That could use up the space for detailed diagnostics early in a trip. In a 100-frame ARM test, 0.4.29 wrote 100 picture entries. Northline now records the size and time of only the first three inputs per software map stream, without the picture bytes. Timing summaries and error reporting remain available.

Thanks to [ediKh3n](https://github.com/ediKh3n/Sensus-CarPlay-Core/commit/d06e8911e6e3fe769028b46bbbc179aa0ebd709b) for identifying the counter issue. [Regression tests and limitations](UPSTREAM.md#0430--driver-map-logging)

DIM stays off by default. This change does not address the [disconnect reported with CarPlay Full 0.7.0](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/9eff2c59be361bfc9a19275c0b3685c8ff902a7e) or the camera and Park Assist reports above.

## What changed in 0.4.29

With the driver map enabled, a lost map frame can prompt Northline to ask the iPhone for a complete frame. In 0.4.28, a reversing camera interruption during that request could leave the map off until the phone reconnected. We reproduced this in the ARM simulator.

Northline now pauses those requests for the camera, calls and other system views. It waits through the existing return interval before trying again within the original limits. DIM remains off by default. The camera and Park Assist reports above remain unresolved.

Thanks to [ppftt’s map recovery experiment](https://github.com/ppftt/carplay-test/commit/136f3d9946) for the lead. [Tests and limitations](UPSTREAM.md#0429--interrupted-map-requests)

## What changed in 0.4.28

Northline used to reopen its USB log every ten seconds, even after confirming a copy. Now it finishes one snapshot, flushes and closes the output and stops writing. New log entries stay on the head unit. To collect another snapshot, leave the phone disconnected, remove the stick, wait for the USB message to clear and then insert it again. A new numbered folder preserves the first snapshot.

**Logs copied · Northline finished** covers Northline alone. Other apps such as Homebrew can still write to USB. The message does not eject the stick. Keep automatic startup disabled and testing on the bench.

Thanks to [daifuku-labs](https://github.com/aaayd/SPAppstore/issues/66) and [samazak](https://github.com/aaayd/SPAppstore/pull/67) for identifying a related issue in Homebrew. [Tests and limitations](UPSTREAM.md#0428--usb-log-snapshots)

## What changed in 0.4.27

Once the collapsed page has settled for six seconds, Northline checks status five times a second without waking its Qt timer 100 times a second. Opening the tile or fullscreen restores the fast timer. In two simulated seconds, the page received 10 timer callbacks, down from 200. We have no in-car CPU or battery measurements.

Thanks to [iPlayView PR #114](https://github.com/ZsomborRajki/iPlayView/pull/114) for the idea. [Tests and limitations](UPSTREAM.md#0427--collapsed-page-timer)

Call and camera handling are unchanged. In simulations where the phone released the screen shortly before a call, CarPlay sometimes stayed closed afterward. Automatic retries could interrupt a system view. Keep vehicle testing on hold.

## What changed in 0.4.26

When Sensus takes the driver display back, it can replace one map buffer before the other. In our simulation, 0.4.25 sometimes undid that change. Northline now checks each buffer separately and leaves any slot Sensus has reclaimed or cleared alone.

Thanks to [ZsomborRajki’s iPlayView review](https://github.com/ZsomborRajki/iPlayView/pull/105) for prompting the check. DIM remains optional and off by default. This change does not resolve the reported vehicle reboots. Audio priority remains 0.

## What changed in 0.4.25

On some infrared screens, the bezel can produce a stream of release events at the corner of the picture. In our simulation that made taps and swipes disappear. Northline now filters those events from other finger IDs while keeping the active finger’s own releases. A drag from the Sensus top bar stays outside CarPlay.

Thanks to [sanchoo1](https://github.com/sanchoo1/Sensus-CarPlay-Core/commit/9b92f788f9d4d27540421eec12b7beb844a1bdd3) for the IHU 3.2 report. We tested the change with simulated input on two profiles. We have no confirmation that the XC40 has this interference. Camera and call priority, optional DIM and audio priority 0 are unchanged.

### Carried forward from 0.4.24

When Northline closes or returns control to factory CarPlay, it now restores each display size only if the same record still holds the Northline dimensions. It skips records that have changed, disappeared, become unreadable or already returned to the factory size. If Northline skips a record, the next connection may keep the previous size.

[nis057489’s CarPlay Core fix](https://github.com/nis057489/Sensus-CarPlay-Core/commit/1580863db0ba44dc04f86502a4c38075334b3590) prompted the review. We reproduced unwanted changes in the simulator. We have no evidence linking them to the reported reboots. Camera behavior and audio priority 0 are unchanged.

### Carried forward from 0.4.23

When an iPhone disconnects, Sensus may already have replaced or reset the touch controls. Northline now checks each control and its current layout before restoring its original touch area. It discards saved coordinates when the session ends. [ZsomborRajki’s iPlayView investigation](https://github.com/ZsomborRajki/iPlayView/pull/92) led to this fix.

We reproduced the issue in simulation. We have no evidence linking it to the reported reboots. Audio priority remains 0.

### Carried forward from 0.4.22

If Sensus moves or hides Northline while the iPhone connects, the app can miss the change after a long wait. Northline now checks its position when it detects the phone and briefly afterwards. If Sensus closes the app, open it again manually. [ZsomborRajki’s iPlayView investigation](https://github.com/ZsomborRajki/iPlayView/pull/91) prompted this fix.

Audio priority remains 0. The camera reports remain unresolved.

### Carried forward from 0.4.21

If you hold a finger on CarPlay while returning Home, lifting it over the tile used to request fullscreen again. Northline now waits for a fresh tap on the tile. Thanks to [nis057489](https://github.com/nis057489/Sensus-CarPlay-Core/commit/b2d1802fdb7608992401f078bba3586280a063d9) for identifying the problem on IHU 3.2. This change does not address the unresolved camera reports.

Audio priority stays at 0. Use the 0.4.19 and 0.4.20 pair above to isolate the effect of audio priority.

### Carried forward from 0.4.20

In 0.4.20 only the audio priority and release identifiers changed. The [comparison notes](UPSTREAM.md) describe how to check the packages. Whether this setting affects native notifications remains unknown.

### Carried forward from 0.4.19

Northline now tries a separate help page if Qt cannot load the main screen. This can happen if an interface file is missing. Press Home and use Homebrew to reinstall Northline or choose an earlier version. The help page does not ask for fullscreen or start video. If neither page loads, Northline logs the failure and keeps its window hidden.

This requires working Qt and Homebrew installations. It cannot recover a failed boot or fix a black video stream on a working page. [Reproduction and credits](UPSTREAM.md#0419--startup-recovery-page)

### Carried forward from 0.4.18

A long swipe from the Sensus top bar could scroll the map after the first part of the gesture dropped out of the touch history. Northline now remembers that the swipe started outside CarPlay. The next swipe inside the picture still works.

When the decoder catches up, Northline reuses its existing video buffers. In both simulated IHU 3.2 profiles this avoided about 1.3 MiB of additional allocations over 144 frames. A backlog can still use the full queue. [Test details and credits](UPSTREAM.md#0418--edge-gestures-and-video-memory)

### Carried forward from 0.4.17

Northline now filters out an unintended swipe that could follow a two-finger touch. On 0.4.16, lifting one finger could send the other finger’s movement to CarPlay as a new gesture. This release keeps single-finger input. Pinch zoom remains experimental upstream.

When the touch history is full and idle, Northline now checks the newest sample before reading the rest. That reduced the simulated transfer from 150,000 to 2,500 bytes in one idle second. The polling rate is unchanged. We have no measurement of latency on hardware. [Touch tests and limitations](UPSTREAM.md#0417--touch-input)

### Carried forward from 0.4.16

**Use the phone and the diagnostics stick separately.** [alew3 reported damage to a USB directory](https://github.com/alew3/Sensus-CarPlay-Core/pull/30) while a logging stick and an adapter were connected together. The cause is unknown. Northline now keeps logging locally and pauses exports while the factory receiver reports a connection or its state is uncertain. An operation already in progress can finish. Unplug the phone or adapter before inserting the marked stick.

Northline also waits for the display handoff before exiting. When the factory receiver was busy in simulation, 0.4.15 could close early and leave the receiver waiting. The fix covers both supported software profiles. [Tests and limitations](UPSTREAM.md#0416--usb-export-and-shutdown)

### Carried forward from 0.4.15

The center display now uses fewer OpenGL calls when drawing video from an EGL image. In the ARM simulator, direct playback saved six to eight texture calls per frame. We have no measurement of frame rate or touch latency in the car. [Measurements and limits](UPSTREAM.md#0415--video-textures)

[Homebrew 1.7](https://github.com/aaayd/SPAppstore/releases/tag/1.7.0) can now display Northline’s [app page](pages/0x000000F2/README.md) and [version history](pages/0x000000F2/CHANGELOG.md). The manual repository address is unchanged.

### Carried forward from 0.4.14

When you open Northline, it waits for the phone and a stable Home tile for 700 ms before asking Sensus for fullscreen. Previously it waited 400 ms and could still ask after an unplug or while the tile was closing. Tapping an open tile still requests fullscreen immediately. Northline now checks whether Sensus granted the request even if the usual notification never arrives.

Home still shows the lower part of the video. Northline asks once and leaves the tile in place if Sensus declines. [Fullscreen tests and limits](UPSTREAM.md#0414--fullscreen-requests)

### Carried forward from 0.4.13

If an iPhone was still connecting when Northline went into the background, a second phone could inherit its timeout. Reopening Northline could then request CarPlay before the second phone was ready. Each new attempt now gets its own wait. A phone that connects normally can still start as soon as the existing readiness checks pass.

[alew3’s CarPlay Core work](https://github.com/nis057489/Sensus-CarPlay-Core/pull/8) identified the scenario. We reproduced it on both simulated IHU 3.2 profiles. [Reconnect tests and limits](UPSTREAM.md#0413--wired-reconnect)

### Carried forward from 0.4.12

A few restarts could erase the session you wanted to diagnose. Following [alew3’s log retention work](https://github.com/alew3/Sensus-CarPlay-Core/pull/22), Northline now keeps up to nine earlier sessions. Their logs and benchmark reports share a 37.5 MiB limit. The current session is separate. Longer sessions leave room for fewer earlier ones.

USB export remains opt-in. It starts with the current session and copies only Northline’s own logs and reports. Export important logs before downgrading because older versions keep less history. [Storage tests and limits](UPSTREAM.md#0412--diagnostic-history)

### Carried forward from 0.4.11

Northline skips a picture when the graphics driver rejects either its brightness or color texture during allocation. It retries on a later picture and slows down repeated attempts. If a shared or direct EGL draw reports an OpenGL error, Northline switches to copying video frames for the rest of that run. The simulated phone stayed connected through the change.

This fallback can cost extra CPU time. A persistent driver failure can still leave a blank or frozen screen. [Graphics tests and limits](UPSTREAM.md#0411--graphics-recovery)

### Carried forward from 0.4.10

After a wired session, closing Northline and unplugging the phone could leave Volvo’s CarPlay page blank on the next connection. The phone was still sending the taller picture. Northline now prepares **748 × 480** for the factory page once it observes the app hidden and the phone disconnected for at least a second on an ordinary menu. Either action can come first.

This temporary change leaves the saved startup preference alone. Reopening Northline before plugging in prepares **748 × 856** again. A phone that already connected can keep the smaller picture until it reconnects. [Tests and limitations](UPSTREAM.md#0410--factory-layout-on-reconnect)

### Carried forward from 0.4.9

Northline now skips pictures that the hardware decoder marks as damaged, even when the buffer holds the expected number of bytes. In simulation, 0.4.8 could show these pictures and request fullscreen too early after a call or the reversing camera. In 0.4.16 the app waits for usable video. Repeated errors can leave a blank view or a frozen picture.

This change covers the center display and optional hardware map decoder. It does not resolve the Park Assist report. [Decoder checks and limits](UPSTREAM.md#049--damaged-frames)

### Carried forward from 0.4.8

When the hardware decoder was busy, Northline could continue submitting video for an old session after a stop, disconnect or picture size change. It now wakes the waiting decoder and checks that the session is still current before retrying. The repair addresses delayed shutdown in simulation. The Park Assist report remains unresolved. [Decoder checks and limits](UPSTREAM.md#048--decoder-cancellation)

### Carried forward from 0.4.7

A fullscreen tap could activate an earlier control if the page received a press before Sensus supplied its touch samples. Northline now checks the press time and position against those samples. It drops ambiguous taps, including a reused finger ID at a clock rollover. This can cause missed taps. If input lands in the wrong place or stops responding, stop the parked test and collect diagnostics.

We reproduced the original problem in simulation. The timing and coordinate tolerances still need a parked check on IHU 3.2. [How tap matching works](UPSTREAM.md#047--fullscreen-taps)

### Carried forward from 0.4.6

Northline checks that the car’s touch interface is available before it starts video. If the check fails or takes longer than two seconds, the app shows **CarPlay touch input is unavailable**. Tap **Try again** once while parked. If the message persists, stop testing and collect the logs. A late reply cannot start video by itself.

This fixes a simulated failure where the picture played but taps never reached CarPlay. The check cannot tell whether a physical tap reaches your iPhone. [Touch checks and limitations](UPSTREAM.md#046--touch-readiness)

### Carried forward from 0.4.5

If Qt loses a picture notification, fullscreen video can freeze even while the decoder keeps producing frames. Northline now requests one redraw after about two seconds of continued decoding without drawing. It first checks that Sensus still gives it the fullscreen view. The retry leaves the phone session and optional driver map alone.

We reproduced this failure by dropping an event in the ARM simulator. Camera recovery and graphics faults on a real IHU remain unverified. See [what the retry covers](UPSTREAM.md#045--fullscreen-redraw).

### Carried forward from 0.4.4

* **Startup.** If Qt refuses the main timer, Northline retries and uses the slower layout timer to keep connection status and playback responsive. Updates can take longer in this mode.
* **Diagnostics.** Northline retries unfinished writes and flushes. It reports a storage problem if logging is still stalled during a USB copy. After run 9999, numbering wraps to 0001 and advances normally, keeping up to nine earlier runs available for export.

We reproduced these failures in the ARM simulator. See the [test conditions and limits](UPSTREAM.md#044--startup-and-diagnostics).

### Carried forward from 0.4.3

Northline now skips hardware decoder frames that report too little data for a full picture. A frame with only brightness data could previously start fullscreen playback, including after the camera closed. Northline waits for a usable picture and applies the same check to the optional hardware driver map. DIM stays off by default.

We reproduced this in simulation. How often it happens in a car is unknown. See the [decoder checks and limitations](UPSTREAM.md#043--hardware-video).

### Carried forward from 0.4.2

* **Back to factory CarPlay.** Northline restores the factory size for the next connection when you open Volvo’s CarPlay page. If the current picture already fits the factory player, Northline can leave it running. It waits up to a second for a late menu change when you leave.
* **Startup.** A tile that briefly appears and disappears during startup no longer overrides the saved factory selection. Opening Northline before connecting the phone still prepares fullscreen. After an interrupted startup, the automatic resize stays disabled for that launch until you retry manually.
* **Returning to Northline.** If the phone is already streaming but the decoder needs a new keyframe, Northline can request a fresh stream sooner. [Simulated timings and limitations](UPSTREAM.md#042--factory-carplay) cover both directions.

### Carried forward from 0.4.1

* **Fullscreen after reconnecting.** With [alew3’s reconnect fix](https://github.com/alew3/Sensus-CarPlay-Core/pull/19), Northline checks which screen size the phone receives after earlier connections. If the expected screen history is unavailable, it keeps the previous behavior.
* **Driver map cleanup.** With [alew3’s DIM fix](https://github.com/alew3/Sensus-CarPlay-Core/pull/21), Northline stops offering a second screen to new connections when it exits. After a forced stop, the offer expires about 15 seconds after the last activity signal. Northline also discards stale map sessions when the phone changes.

A phone that already negotiated its screens keeps that layout until it reconnects. If CarPlay starts at 748 × 480 or the map is missing, reconnect the cable once with Northline open. Returning to the home tile can leave Northline running.

## Features

On compatible graphics drivers, Northline tries EGL image sharing on the first full-size picture. It checks pixels before using decoder buffers directly and waits for the GPU before releasing them. Shrimpwoo 0.1.17 requires direct rendering at full size. Northline keeps the shared and texture-upload fallbacks for units where direct rendering fails. The benchmark reports which paths actually ran.

| Area | Behavior |
| --- | --- |
| Video | Requests up to 60 fps. The renderer can use decoder buffers directly, shared textures or a copy depending on the unit. The decoder can present frames without waiting to reorder them. The actual phone and hardware determine throughput. |
| Parking camera | Waits for the camera to leave and a fresh full-size stream to arrive. If Sensus has returned a previously fullscreen session to its tile, Northline requests fullscreen once. Sensus can decline. Closing the app, disconnecting the phone or a competing overlay cancels that return. |
| Calls and pop-ups | A call can return to a previously fullscreen session after a fresh picture. Suppresses stale pictures and touches during interruptions. A stalled picture has a bounded retry. |
| Audio | Factory CarPlay handles music, Siri, calls and the microphone. This comparison build requests media priority and may silence the radio. Actual audio routing is unverified. |
| Touch | Full view forwards taps and swipes. The home tile leaves gestures to Sensus. |
| Driver display (DIM) | An optional second iPhone navigation picture, off on first use. The center screen has priority. If it falls behind, the map can drop out for that connection. |
| Diagnostics | With the phone unplugged, choose **Show FPS** in full view for a session-only badge. Arm the optional 60-second test to record fresh frame swaps, stalls and transfer paths. Export to a marked USB stick after disconnecting the phone. |
| Startup | A guard left by an interrupted first minute suppresses one automatic resize. The app checks for other players and known factory program versions. |

This app uses factory wired CarPlay. It has no dashboard, browser, wireless receiver or Android Auto.

### Optional driver display

The center display works independently. The instrument map is experimental and **off on first use**. It can freeze, interrupt CarPlay or restart Sensus. Check the center display first and test only while parked.

1. On cars with Sensus Navigation, select **Settings → My Car → Displays → Driver Display Information → Show Map**. Check that the Volvo map appears between the dials **without a destination**. Cancel any Volvo route. See [Volvo's XC40 2022 guide](https://www.volvocars.com/en-ca/support/car/xc40/article/0b47f12ac7feaf5fc0a81f6f385a2414/316601fea386055fc0a801515302dc5c/). If the setting or map is missing, leave DIM off. The app cannot enable a missing factory feature.
2. With the phone disconnected, open Northline. Tap **Driver map · Off / Diagnostics** in the tile. Under **Map on the driver display** select **On · 30 fps** for a first trial. **On · 60 fps** requests a higher rate from the phone. Actual rates vary. This choice persists and does not cap the center screen.
3. Connect the phone, start a route in Apple Maps and check both screens. The phone controls map content and turn guidance. Some navigation apps may provide no second picture. Disconnect to check the last result or select **Off**. Changes to screen negotiation take effect on a fresh wired connection.

**Map drawn** means the app drew a frame for the cluster. Only a visual check confirms it was visible. **Map received** without draws means the phone delivered a stream but the app has no confirmed cluster draw. Check Show Map. If the center screen falls behind, Core can pause the map until reconnect. The alternate factory player build `0F5D5C05` supports center video only.

## Build and test

Use Git and Python 3.12. The pinned [CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/59d4c5e1fb3eccef2a0c214d3071ce632841992c) submodule supplies the base renderer, driver display, codec and ARM test fixtures. Northline builds its own lifecycle, renderer, benchmark and log writer from `core/`. The build applies the driver display and decoder patches to temporary copies in `build/core32` and `build/obj-h264`. It leaves the submodule clean. A GitHub source ZIP omits it. For an existing checkout run `git submodule update --init --recursive`. For a new checkout on macOS or Linux, run the following.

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
python tests/test_catalog.py -v
~~~

For a build alone, install [requirements.txt](requirements.txt) and run `python build.py`. This produces the ARM app in `build/pkg`, a ZIP for the repository and a local VBF. Only the ZIP goes in the catalog. See [Publishing updates](RELEASING.md).

### What the tests establish

* The Homebrew 1.6.0 and 1.7.0 desktop services each read the catalog, installed all 17 files and both icons on simulated storage, switched from 0.4.38 to 0.4.37 and back, then removed the app. A sample data file survived both changes. Homebrew 1.7.0 also returned the complete app page and version history. This checks packaging. Vehicle registration and startup remain unverified.
* The 359 Qt page checks exercise releases across the move to Home, the recovery instructions, layout, connection prompts, tap routing and optional counters using PySide6.
* The 370 ARM scenarios run the built executable in Unicorn. They cover missing display and ownership checks, delayed menu replies, slow picture copies, short driver map connections, fullscreen recovery after a Sensus message, menu queue cleanup, quick exits after drawing, register alignment in the software decoder, taps and system interruptions on the first frame, driver map input reads, idle wakeups, direct returns from system views, driver map logging, short video backlogs after calls and camera use, interrupted DIM requests and bounded retries, USB completion and removal, collapsed page timing, partial driver display handoffs, infrared touch interference, display size cleanup, touch control replacement on disconnect, silent layout changes while connecting, failed page loads, long edge drags, queue reuse, overlapping touches, idle touch history, shutdown with a busy receiver, USB interruption and recovery, texture state restoration, pending widget transitions, phone swaps during connection, texture allocation failures, EGL draw errors, canceled decoder work, repeated system overlays, stale and delayed taps, clock rollover, unavailable touch input, missed picture notifications, timer failures, interrupted log writes, log numbering, history limits, incomplete and corruption-flagged decoder output, factory handoffs, disconnects before and after closing, briefly visible startup tiles, camera and Home timing, a camera return with DIM active, reconnects, competing players, recovery guards, USB selection and retry, completed and interrupted benchmarks, driver display fallback and direct or copied rendering. The phone, vehicle, decoder, and graphics calls are simulated.
* The work counters in [tests/speed.json](tests/speed.json) track this fork with Zig 0.17.1. The full-view sample delivered 120 simulated pictures and drew all 120. These counters do not measure real frame rate, GPU time or touch latency.
* In a separate Windows CE 7 QEMU lab with an XC40 display profile, the 0.4.19 through 0.4.38 apps installed by the Homebrew desktop service started and transitioned through expanded, fullscreen, collapsed, reopened and hidden states. The simulated IVI read priority 1 for 0.4.19 and 0 for the nineteen later builds from the installed manifests. Removing Key.qml from a 0.4.19 test copy produced the recovery instructions in both layouts. Removing Recovery.qml as well kept the window hidden. The lab supplied the IVI interface and recorded the Qt properties. It did not verify physical screen output. The factory session, physical camera, actual USB storage and iPhone were absent. The lab image and vehicle files are excluded.

## Parked benchmark

Defer vehicle benchmarking while the Park Assist warning above applies.

1. Open Northline with the iPhone unplugged. Tap **Driver map / Diagnostics** in the tile to enter full view. If the startup guard offers **Use the full size**, investigate the previous shutdown first. Leave the driver display off for the first run.
2. Tap **Arm 60 s test**. Tap again to cancel. Connect the iPhone and open full view if needed. The timer starts only with a live 748 × 856 picture. Keep that view open for the countdown. Use the same moving content for comparisons. A static screen may receive few new pictures.
3. When the countdown ends, unplug the phone and leave Northline open in full view. The button shows the result. A system interruption, loss of video, leaving full view, a long sampling pause or an orderly early exit can produce a partial report. A crash may leave only the log and some samples.
4. **Optional log export.** Disconnect the phone or adapter first. Insert a stick with an empty **Northline-logs** folder at its root. Wait for **Logs copied · Northline finished** and let all USB activity settle before removing it. Other apps can still write to the stick. Remove the stick before reconnecting the phone. A retry resumes at the last byte. With multiple marked sticks, copying pauses until only one remains.

Each session has a numbered log. **stats-####.csv** records roughly one row per second, with elapsed and interval milliseconds, received pictures, decoder output, fresh draws, swaps by path and the DIM, live and borrowed-display states. Driver display columns include decoder outputs, cluster draws, display state, route source and requested rate. See [the log key](UPSTREAM.md#reading-a-parked-test). Rows are counts during each interval. **brief-####.txt** gives the test number, duration, size, completion status, average swaps per second, totals, longest gap and gaps over 100 ms including the edges of the sample. Several tests in one app session share files. A fresh swap is a Qt frame-swapped callback following a new picture. It cannot establish physical panel refresh or touch latency. The separate **Show FPS** badge counts draws. Northline uses USB text reports instead of Shrimpwoo's QR format.

## Diagnostics and recovery

To opt in to USB copying, create an empty folder named `Northline-logs` at the root of one USB stick. The app looks for a single matching numeric UH mount about every ten seconds while running with a recent idle reading from the factory receiver. It creates a new numbered folder, copies the current session first, then up to nine earlier sessions starting with the newest, and stops after the snapshot completes. It checks for removal once a second while the receiver is idle. Wait for the message to clear before reinserting. A quick swap can go undetected. Restarting the app starts a new export if a marked stick is still present. For example, look for `Northline-logs/Run001/view-0001.log`. The latest lines can still be buffered when power is lost. Current touch logs omit coordinates. Logs can include program names, timing, crash addresses and older runs with touch coordinates. Review it privately before sharing any excerpt.

Home can leave the app running. Normal exit attempts to restore the factory size for the next phone connection. After an interrupted run, collect diagnostics before relaunching or uninstalling. If the unit remains responsive, disconnect the phone, disable autostart, remove the app in Homebrew if needed and let the head unit fully restart without Northline. Verify stock operation before any further tests. Stop if normal operation does not return.

## Sources and credits

Reviewed on 29 December 2026. The links identify the source revisions and distinguish integrated work from related projects.

| Source | Contribution |
| --- | --- |
| [Lystic317 / Lysview](https://github.com/Lystic317/lysviewv2.0/tree/3d4481f) and [Zephyre195 / Lysview 2.0 and Lysview CarPlay](https://github.com/Zephyre195/lysviewv2.0/tree/517243d/carplay) | Original fullscreen approach, guard and display lifecycle. The optional map comes from Lysview via CarPlay Core. The standalone app informed the direct opening flow. |
| [nis057489 / Lysview branches](https://github.com/nis057489/lysviewv2.0/branches), [CarPlay Full](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/81d508be6bb0748cdb5a423283f75166843d1a45) and [Sensus CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/59d4c5e1fb3eccef2a0c214d3071ce632841992c) | CarPlay Full 0.5.1 reference app, phone connection and display ownership changes, map controls, shared Core, direct rendering, driver display, startup handling, timing and tests. See also the [Homebrew catalog](https://github.com/nis057489/SPAppstore-Repo). |
| [Shrimpwoo / Volvo Sensus CarPlay Full 0.1.10](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/a16ed14) | Initial frontend, artwork, rendering and tests. The [0.1.13 fork](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/daec8325c17cc5e76bcdd2edb8f97618898ee145) contributed the camera state machine, Home timing and test cases. [0.1.16](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/c475f45) and [0.1.17](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/adfe60b79862479d1b555bd9c2ee671718853f8d) informed the early EGL trial, decoder buffer reservation and counting fresh swaps by rendering path. |
| [kamilch2110 / PanelLab, Panel Drive](https://github.com/kamilch2110/PanelLab/tree/64e1eb0/PanelDrive) | Adapted the overlay recovery logic and parking test scenarios. |
| [ZsomborRajki / iPlayView](https://github.com/ZsomborRajki/iPlayView) | The [OpenGL work](https://github.com/ZsomborRajki/iPlayView/pull/85) prompted the texture changes. The [fullscreen startup fix and review](https://github.com/ZsomborRajki/iPlayView/pull/68) informed our timing and layout checks. The [texture checks](https://github.com/ZsomborRajki/iPlayView/pull/47) and [EGL fallback](https://github.com/ZsomborRajki/iPlayView/commit/f24ce92546519d7f94e80e35378dc4dee881c860) prompted our rendering fixes. The [touch readiness proposal](https://github.com/ZsomborRajki/iPlayView/pull/10) and [stale tap report](https://github.com/ZsomborRajki/iPlayView/issues/14) informed our input checks and regression tests. The [decoder cancellation proposal](https://github.com/ZsomborRajki/iPlayView/pull/43) prompted tests and a separate fix for Northline’s input queue. |
| [armaganozturk2 / Lysview Dual D04](https://github.com/Zephyre195/lysviewv2.0/pull/11) | The redraw experiments inspired a Northline test for a lost Qt notification and an independent recovery mechanism. |
| [Aegon1113 / Lysview Pure 0.2.15](https://github.com/Aegon1113/Lysview-Pure/commit/f2a913dfde66757fb0437cec47c1c308bc224625) | Reported timer registration and logging problems. Northline has independent recovery logic and regression tests. |
| [supergua’s Lysview experiment](https://github.com/supergua/lysviewv2.0/commit/6b32c8944e4f1d88f59d5986225e3b182a8afee6) | Highlighted incomplete video frames and [decoder error flags](https://github.com/supergua/lysviewv2.0/commit/1aad2ffa3282a4be150144acdd7c63a38bdcd48d). Northline implements its own checks and ARM tests. |
| [meatmetal / Lysview fixes](https://github.com/meatmetal/lysviewv2.0/blob/79fe4de/.github/workflows/build-vbf.yml) | Adapted touch availability checks, H.264 bounds checks, resource cleanup, shutdown and circular-buffer handling. |
| [aaayd / Homebrew](https://github.com/aaayd/SPAppstore), [SampleRepo](https://github.com/aaayd/SPAppstore-SampleRepo) and [SPAppstore-Repo](https://github.com/aaayd/SPAppstore-Repo/tree/beta) | SensusAuto and SensusMirror contributed the window, video, H.264, logging and emulator foundations. Homebrew supplies packaging conventions and build tools. |
| [X119 and OpenIHU contributors](https://github.com/x119/OpenIHU), [sls13n / sensus-capture](https://github.com/sls13n/sensus-capture) and [sensus-ihu](https://github.com/sls13n/sensus-ihu) | CE runtime and SDK, screen geometry, and research on the Sensus Qt interfaces. |
| [alew3 / Core fixes](https://github.com/alew3/Sensus-CarPlay-Core/tree/6ea9029ddd1f2d3d143a5db54474b95454b74eff) | Adapted [idle layout restoration](https://github.com/alew3/Sensus-CarPlay-Core/commit/7caa1f6fe98151042afc68d2f854ca22b526309f), [delayed queue](https://github.com/alew3/Sensus-CarPlay-Core/pull/5), [decoder shutdown](https://github.com/alew3/Sensus-CarPlay-Core/pull/6), [formatting](https://github.com/alew3/Sensus-CarPlay-Core/pull/7), [map recovery](https://github.com/alew3/Sensus-CarPlay-Core/pull/9), [clean exit](https://github.com/alew3/Sensus-CarPlay-Core/pull/10), [display thread cleanup](https://github.com/alew3/Sensus-CarPlay-Core/pull/12), [factory sizing](https://github.com/alew3/Sensus-CarPlay-Core/pull/15), [stream continuity](https://github.com/alew3/Sensus-CarPlay-Core/pull/16), [late menu events](https://github.com/alew3/Sensus-CarPlay-Core/pull/17), [fullscreen reconnect](https://github.com/alew3/Sensus-CarPlay-Core/pull/19), [DIM cleanup](https://github.com/alew3/Sensus-CarPlay-Core/pull/21) and related ARM tests. |
| [CarPlay Full 0.6.6](https://github.com/nis057489/Sensus_Fullscreen_Carplay/tree/0e722cbb7a2c67df07830c68d3e16c96264b9149) | Audio priority and lifecycle reference. [Pinned Core](https://github.com/nis057489/Sensus-CarPlay-Core/tree/59d4c5e1fb3eccef2a0c214d3071ce632841992c) supplies the H.264 update. |

### Other projects reviewed

* [Zephyre195's standalone CarPlay](https://github.com/Zephyre195/lysviewv2.0/tree/8baa44f/carplay), [Lysview Pure](https://github.com/Aegon1113/Lysview-Pure) and [Apex](https://github.com/Enzo-Amorim/apex) informed the interface comparison. [Shrimpwoo's Lysview 2.1](https://github.com/Shrimpwoo/lysviewv2.1) explores cluster geometry. [CarPlay Full 0.1.24](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/b8e22f5) explores touch and display diagnostics.
* [mazzarin’s Stormbreaker](https://github.com/mazzarin/sensus-apps/commit/4d424b5faa1b759de19e38ea9463a62563e94aed) inspired the independent startup recovery page in 0.4.19.
* [Aster](https://github.com/KristupasTrr/SensusCarPlay-Source), [SensusCarPlay-CN](https://github.com/LuSuAllen/SensusCarPlay-CN), [Volvo_carplay](https://github.com/georgeradu85/Volvo_carplay), [Danie-dup](https://github.com/Danie-dup/lysviewv2.0/tree/dim-navigation) and [mazzarin](https://github.com/mazzarin/Sensus-CarPlay-Core) cover distinct receiver, packaging and IHU 3.0 work. See [the comparison](UPSTREAM.md).

* [kaamo5's IHU 3.0 work](https://github.com/Lystic317/lysviewv2.0/pull/6) and [zengchao0215's additional player build](https://github.com/Lystic317/lysviewv2.0/pull/2) target other hardware or software versions. Core incorporates the second player check. Northline targets IHU 3.2.
* [klusekP / CarPlayFull](https://github.com/klusekP/CarPlayFull) packages CarPlay Full 0.1.4. [SensusCarPlay-Source](https://github.com/klusekP/SensusCarPlay-Source), [SensusCarPlay](https://github.com/klusekP/SensusCarPlay) and [SensusPlay](https://github.com/klusekP/SensusPlay) explore separate receiver and projection work. Northline does not bundle their receiver.
* [Android Auto+](https://github.com/aaayd/SensusAndroidAutoPlus) and [lamlazy's IHUPRO](https://github.com/kamilch2110/PanelLab/blob/64e1eb0/PanelDrive/NOTICE.txt) are credited by the dashboard and driver-display projects. Those features are outside this build.
* Earlier XC40 development used [sasdallas / Sensus](https://github.com/sasdallas/Sensus), [WinXPlay](https://github.com/Peterinor/WinXPlay) and [QEMU](https://www.qemu.org/) for separate experiments. These projects are separate from the runtime.

## License

The app is licensed under [GPL-2.0-only](LICENSE). Preserve [NOTICE.txt](NOTICE.txt) and [CORE-NOTICE.txt](CORE-NOTICE.txt). The [OpenIHU runtime and SDK subset](ihu/openihu/LICENSE) retain their MIT license. The [FFmpeg 7.1.6](https://ffmpeg.org/) subset used for the map is licensed under LGPL-2.1-or-later. Its source, notices and license are in the pinned submodule under `third_party/ffmpeg`. The separate Python tooling from aaayd under `ihu/` retains its [PolyForm Noncommercial terms and required notice](ihu/LICENSE.md). No Volvo firmware, Apple software, vehicle dumps, owner logs or proprietary Qt libraries are distributed here.

Independent community project. Neither Volvo nor Apple endorses Northline.
