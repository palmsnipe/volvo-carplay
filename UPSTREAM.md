# Northline 0.4.38 integration notes

Reviewed 31 December 2026. Northline is a wired, full-view player for Sensus IHU 3.2. The factory receiver still connects to the phone. Keep one fullscreen player installed. There is no dashboard, new pairing service, automatic startup requirement or firmware image in this project.

## 0.4.38 · Startup and shutdown

The [MoudLabs.Borealis stability audit](https://github.com/mabdelhafizstudio/MoudLabs.Borealis/blob/17f046fd6ad22f3701d8739ce7dcde9b9353e84e/docs/stability.md) by mabdelhafizstudio prompted four independent checks against the packaged Northline 0.4.37 executable. All 14 added ARM scenarios failed on that build and passed on 0.4.38. The tests simulate faults and timing on a desktop.

* Without the system UI, either layout callback or either required page signal, the window stays hidden and the CarPlay worker stays stopped. The recovery page can still explain a QML load failure when layout services work. An early phone connection can now precede fullscreen preparation. A real cold start still needs verification.
* If Northline cannot create the shared owner mutex or distinguish a new handle from an existing one, it leaves the receiver alone. The check only covers cooperating players.
* A simulated 800 ms picture copy outlasted the old 500 ms shutdown wait. The decoder thread now waits for its last reader. The outer close timeout remains bounded. A stalled reader can delay resource cleanup indefinitely.
* With a simulated 1.2 second delay before the menu unlocked, Northline previously attempted to release an unowned lock. It now uses the remaining reply time to acquire the lock and leaves the queue alone if that fails. A stuck menu can still prevent a complete handoff.

These checks cannot establish the cause of the reported reboots or guarantee recovery after a hang. Camera and call priority, the DIM default and media priority are unchanged.

## 0.4.37 · Short driver map connections

[CarPlay Core 2aece26f](https://github.com/nis057489/Sensus-CarPlay-Core/commit/2aece26fdbdfb0b088acca18300fde9b63373eed) by nis057489 identified a connection counter shared by short sessions. A [CarPlay Full report](https://github.com/aaayd/SPAppstore-Repo/pull/31) describes a wireless symptom on IHU 3.0. We reproduced the counter problem with simulated cable connections on the DIM-capable IHU 3.2 profile. The original symptom has no confirmed cause.

Northline 0.4.36 disabled DIM on the fourth attempt at both 30 and 60 fps. Now a live map with the map display active and the phone fully connected clears the in-memory failure count. A pending connection alone cannot clear it. The persistent guard for interrupted starts keeps its original 20-second timing and normal exit cleanup.

The ARM tests `mapshort` and `mapshort60` each check five short connections, the selected rate, the startup marker and a clean exit. `mapbriefempty` and `mapbriefpending` check that repeated attempts without map data or without a completed connection still switch DIM off. These tests do not establish what the physical cluster displays. No change to wireless support, map layout, camera or call priority.

## 0.4.36 · Sensus messages

[CarPlay Core #7](https://github.com/nis057489/Sensus-CarPlay-Core/pull/7) and [iPlayView #154](https://github.com/ZsomborRajki/iPlayView/pull/154) describe a Sensus message that sends a fullscreen player to its Home tile. On both simulated IHU 3.2 profiles, 0.4.35 resumed video there without asking to expand. The new ARM test models a message appearing over live fullscreen video, the tile opening about 1.2 seconds later and the message clearing while the tile remains open.

Northline now remembers the transition only if it observes both layouts during the message. It reuses the existing five-second video recovery window and asks once after fresh video resumes. It leaves a delayed Home transition alone and skips retries, startup, waiting for a phone and attempts to bring a closed app forward. A camera or call interrupting this sequence cancels the message return. There is no change to the phone session or DIM configuration.

Thirteen ARM scenarios cover recovery, refusal, Home timing, calls, camera, display off, closure, unplugging, missing video and a return to fullscreen before playback resumes. If someone presses Home while the message is up, Sensus can report the same transition. The emulator cannot distinguish those events or verify physical menu timing. The vehicle test hold remains in effect.

## 0.4.35 · Receiver and window cleanup

[iPlayView #147](https://github.com/ZsomborRajki/iPlayView/pull/147) and [#146](https://github.com/ZsomborRajki/iPlayView/pull/146) prompted a review of menu queue ownership. Northline already closes the mapping handle when it maps the queue. The worker now also releases the view, two events and mutex on receiver loss, on incomplete setup and after the final menu request on shutdown. This leaves the separately shared video ring alone.

In the ARM tests, one receiver restart left two sets of menu resources on 0.4.34. Both simulated profiles now release the first set and play video with just one set after reconnecting. We also tested a missing queue, a queue with an unexpected layout and a failed event creation. In all three cases Northline sends no menu request, releases what it acquired and succeeds on a later manual retry.

[iPlayView #151](https://github.com/ZsomborRajki/iPlayView/pull/151) describes an interrupted start that can permanently enable multisampling. Northline takes a narrower approach. A frame swap can occur before the GUI timer observes it. If the event loop exits normally in that interval, Northline now checks the same frame counter one last time. The `plainexit` case left the marker behind on 0.4.34. The `plainblank` and `plainfallback` cases verify that a missing frame or an existing fallback still keeps the marker. A forced stop can still leave the fallback enabled. We kept the startup safeguards and did not add automatic retries.

These changes concern Northline’s own resources. The [green screen after a radar alert](https://github.com/nis057489/Sensus_Fullscreen_Carplay/issues/10#issuecomment-8248189129) and reboot reports in related apps remain unresolved.

## 0.4.34 · Driver map alignment

[tykim3493’s Sensus Play 2.2.20](https://github.com/tykim3493/SPAppstore-KR/tree/a3dc6499bb588afb6118a1d65737d535af14d8ae/sources) aligned the register buffer in `h264/decoder.c`. Northline applies the same eight-byte alignment with C11 `_Alignas` to a temporary copy. The pinned Core checkout and FFmpeg sources stay unchanged. We kept the existing camera, call, startup and video queue handling. The Sensus Play background guard assumes a separate launcher that continues to run when the view closes.

The ARM test `mapalign` watches the store in `soft_mark` in the packaged executable. The assembly saves ten 32-bit words before it saves D8 through D15. Those 40 bytes preserve the alignment of the buffer. Across 20 map frames we observed 21 saves starting at 0xDD07C on 0.4.33 and 0xDD080 on 0.4.34. The final frame decoded in both builds. The test checks eight-byte alignment regardless of where the linker puts the buffer. Only this particular build also puts the 64-byte register block on a 64-byte boundary.

These measurements establish memory layout only. They do not show that the previous layout caused faults, that frame rate improved, or that the reported vehicle reboots have been resolved.

## 0.4.33 · First tap

[CarPlay Core 745040d](https://github.com/nis057489/Sensus-CarPlay-Core/commit/745040d09d05e9fb8e56a049888e3051c61e8cd3) and [CarPlay Full PR #20](https://github.com/nis057489/Sensus_Fullscreen_Carplay/pull/20) identified a gap between the first frame and the next menu check. Northline checks the menu at 40 ms intervals during playback. It now places the touch area before announcing the first live frame on a normal fullscreen start. Between checks, that early adjustment requires the same menu and input object, with touches unpaused and no recovery in progress. Enabling input and returning from a system view still follow the regular checks.

The ARM tests `firsttap` and `firsttap_new` press at (320, 180) as soon as the page reports live video. On 0.4.32 both input rectangles still started at y = 424 and the tap was lost. On 0.4.33 both start at y = 56 and the phone receives one press and release at (310, 124). The `firstcamera` and `firstcall` tests insert a system view after decode and before the first live update. Both versions leave touch areas unchanged and pass no tap to the phone during those interruptions. These simulations do not resolve the vehicle reboot reports.

## 0.4.32 · Driver map decoding

[CarPlay Core PR #16](https://github.com/nis057489/Sensus-CarPlay-Core/pull/16) and [CarPlay Full PR #20](https://github.com/nis057489/Sensus_Fullscreen_Carplay/pull/20) are experimental 0.8.2 changes. Northline adopted the software decoder change that skips a redundant search for an H.264 IDR picture once the decoder is synchronized. Opening the decoder or a failed decode still requires an IDR. The hardware path is unchanged.

The new `mapread` ARM scenario watches bytes 64 through 127 of the compressed input slot across 16 consecutive predicted pictures. Both versions copied the input once per picture and matched the last reference image within the existing tolerance. In addition to those copies, 0.4.31 read 1,031 bytes from that window and 0.4.32 read zero. This is a count of sampled memory reads, not an estimate of CPU use or end-to-end latency.

Northline already limits software map logs and consumes complete padded records on the current pass. The upstream latency comparison starts from a reader that waits an extra pass. Its reported 6 ms improvement does not transfer directly. We left the center reader, polling interval, thread signaling and map transport unchanged. The Park Assist and camera reports remain unresolved.

## 0.4.31 · Idle timing

[CarPlay Core PR #15](https://github.com/nis057489/Sensus-CarPlay-Core/pull/15) and [CarPlay Full 0.8.1](https://github.com/nis057489/Sensus_Fullscreen_Carplay/pull/19) prompted a narrower timing change here. The first 20 ms trial delayed the route indicator in `maptaken`. Northline now uses 18 ms while the player is ready and idle with no map rate selected. Both 18 and 12 ms divide the simulated 252 ms interval between status reads. The worker keeps 12 ms after a map rate is selected because decoding can continue in the background. It keeps 4 ms during active playback and system interruptions. Discovery before the player is ready is unchanged. An idle iteration can take up to 6 ms longer by design. Vehicle scheduling may differ.

The new `idlework` tests on both profiles count simulated thread wakeups over four seconds, then check initial playback, touch and hidden disconnection. Both versions play correctly. Only the new version meets both idle budgets. The separate performance run measured 313.2 system calls per second while waiting and 300.5 with the tile closed, down from 369.2 and 356.0 respectively. The measured fullscreen call count stayed at 87.1 per frame.

[JasonPanhz’s Lysview report](https://github.com/Zephyre195/lysviewv2.0/issues/14#issuecomment-8239824637) prompted `briefreturn` on both profiles. The tests check for an unwanted factory page during the first 30 ms after a camera, popup or call returns directly to CarPlay, then check that video resumes. Both versions passed. The simulator does not reproduce the reported vehicle timing or establish why the head unit rebooted. We made no camera changes. Keep vehicle testing on hold.

## 0.4.30 · Driver map logging

[ediKh3n’s Core fork](https://github.com/ediKh3n/Sensus-CarPlay-Core/commit/d06e8911e6e3fe769028b46bbbc179aa0ebd709b) identified a counter that stayed at zero during software decoding. Northline uses a separate counter for software map input samples. It resets with each new stream and stops at three even when the decoder skips input while waiting for a keyframe. The hardware decoder, log size limits, display resolution and frame rates are unchanged.

The ARM test `maplog` runs the software map without center video. With 100 inputs, 0.4.29 logged 100 picture samples numbered zero. The new build logs three metadata samples and retains the 100-picture timing summary. The last decoded map still matches the reference image within the existing tolerance. This test measures log entries. It cannot predict storage wear or frame rate in a car.

[neexbeast’s Core PR #13](https://github.com/nis057489/Sensus-CarPlay-Core/pull/13) prompted three additional tests. `mapburst`, `maplongburst` and `mapcallburst` delay center decoding for 390 ms after a camera or call interruption. Both versions retain the map in these simulations. Northline already resets the overload timer when a system view interrupts playback. The existing `mapslow` test still checks that sustained overload releases the driver display. No camera or automatic recovery logic changed.

## 0.4.29 · Interrupted map requests

[ppftt’s mapback experiment](https://github.com/ppftt/carplay-test/commit/136f3d9946) prompted the `mapwaiting` regression. In the 0.4.28 ARM build the camera stopped the center picture while the driver map was waiting for a keyframe. Northline counted that as a failed response and gave up on the map. An interruption could also cause the first new center frame to be mistaken for an answer to the earlier request.

Northline stops judging the outstanding request when the car takes the screen. It keeps the request count, spacing and session limits. The next request waits until the system view and the existing three-second return interval have ended. A wrong-screen response to that new request still stops further requests. We left the center-screen fallback, startup guard and single fullscreen return unchanged. We did not adopt automatic map restarts or repeated fullscreen requests.

Eight ARM tests cover a camera, call, dark screen, camera followed by a call, pending request, unplug, exhausted retry budget and a wrong reply after return. The results concern simulated map recovery only. They cannot establish the cause of a vehicle freeze or verify the physical camera.

## 0.4.28 · USB log snapshots

[Homebrew issue #66](https://github.com/aaayd/SPAppstore/issues/66) and [PR #67](https://github.com/aaayd/SPAppstore/pull/67) prompted an independent check. In `usbdone` and `usbdone_new`, the 0.4.27 ARM executable reopened the completed log for writing on both simulated profiles. The new copy worker waits after a successful flush and close. An interrupted transfer can still resume. If a benchmark report changes during a copy, the worker checks again on the next pass.

The app checks the mount and marker once per second while the receiver is idle. Two consecutive readings must report both paths missing. Transient errors, a second marked drive and a phone cycle must leave a completed snapshot alone. An observed removal permits a new numbered folder. The tests also cover a failed output close and retry. They use simulated storage. A brief swap can go unseen, and a persistent fault that reports both paths missing can look like a removal. The app cannot detect writes by other programs or guarantee filesystem durability.

## 0.4.27 · Collapsed page timer

[ZsomborRajki’s iPlayView PR #114](https://github.com/ZsomborRajki/iPlayView/pull/114) prompted a check of the idle Qt timer. Northline already skipped 19 of every 20 status updates, but still ran the callback. The shell now requests 200 ms only after its six-second layout watch settles in state 2. State 3 (the visible tile) and state 4 (fullscreen) retain 10 ms. The old timer stays active if Qt refuses the new one. On reopening the layout watch can retry a failed fast timer once. The receiver, video worker, driver display and system menu polling are unchanged.

Six ARM cases check both supported profiles, a brief collapse, reconnect while closed and timer refusal in each direction. In a stable collapsed window, `idlebeat` and `idlebeat_new` counted 200 Qt callbacks in two seconds with 0.4.26 and 10 with 0.4.27. The separate performance test includes part of the settling time. It counted 356 simulated system calls per second while closed, down from 407.8. These figures do not measure vehicle power use or actual scheduling.

[Nordlys’s call return change](https://github.com/mortymortmort/Nordlys/commit/cd3f4b9c403ab2eefe3cffbdac5aed2840738e07) targets a different interface. A simulated release just before the call can leave Northline idle. Artificially removing the system’s display ownership during a call can look like a dismissal. Neither sequence is confirmed in the XC40. This release adds no automatic retries.

## 0.4.26 · Driver display handoff

[ZsomborRajki’s iPlayView PR #105](https://github.com/ZsomborRajki/iPlayView/pull/105) describes checking ownership separately for each display buffer. We applied that idea to Northline’s existing optional map. The experimental map player and its provider are outside the scope of this change.

The ARM harness first gave Northline the map, then hid it and simulated Sensus replacing or clearing one or both slots. The old executable wrote both saved addresses during cleanup. It also overwrote a cleared second slot during startup recovery. Six of eight new cases failed on 0.4.25.

The normal, emergency and startup cleanup paths now check each slot against both Northline pictures before restoring it. The tests cover an ordinary return, either slot replaced, both replaced, both already restored, low address flags, and a cleared slot during handoff or startup. They exercise the normal and startup paths. The emergency handler shares the same check but was not triggered on hardware. The check and write are separate operations, so a simultaneous change remains possible. These tests cannot establish whether a vehicle reboot is related.

## 0.4.25 · Infrared touch interference

[sanchoo1’s report](https://github.com/sanchoo1/Sensus-CarPlay-Core/commit/9b92f788f9d4d27540421eec12b7beb844a1bdd3) describes a second infrared channel continuously reporting releases at the picture origin. A 100 Hz simulated stream reproduced missed taps and swipes in 0.4.24 on both profiles.

Northline filters the local sample list before identifying a gesture. It keeps the newest active contact’s own releases, every press and releases away from the corner. It also checks for a held second finger when a corner event could hide it. This can require an extra history read during contact. No finger coordinates are added to the logs. The build keeps single-finger input.

Ten ARM cases cover taps, two quick taps, swipes, drags from the top bar, overlap, release-only input, mismatched presses and a camera interruption. These tests model one kind of interference. Hardware response times remain unknown.

[iPlayView PR #104](https://github.com/ZsomborRajki/iPlayView/pull/104) also prompted a separate check of Home during camera dismissal. On both simulated profiles we varied the phone response after interruption from 100 to 900 ms. The simulated factory page stayed closed in all ten runs. We made no camera changes. These runs cannot rule out a reboot or distorted video on real hardware.

## 0.4.24 · Display size cleanup

[nis057489’s CarPlay Core change](https://github.com/nis057489/Sensus-CarPlay-Core/commit/1580863db0ba44dc04f86502a4c38075334b3590) prompted an independent review. Northline 0.4.23 already refreshed the display records on exit. Its normal polling routine could reapply scaling during that refresh, and cleanup could overwrite replacement or unexpected dimensions even after polling rejected them.

Northline now reads the two records without running the normal scaling logic during cleanup. It checks the active settings and the size for the next phone independently against the previous record and the expected fullscreen dimensions. A failed read of the next phone’s dimensions during normal polling also no longer borrows the active size. If a requested change cannot be validated, reopening the app may be necessary.

Ten ARM cases cover replacement, unexpected dimensions in either record, an unreadable phone record and settings already restored on both simulated profiles. The checks cannot detect reuse of the same record with identical dimensions or exclude a change after the last check. Hardware behavior remains unverified. No two-finger gesture or IHU 3.0 change was included.

## 0.4.23 · Touch cleanup on disconnect

[ZsomborRajki’s direct unplug work in iPlayView](https://github.com/ZsomborRajki/iPlayView/pull/92) prompted a check of the touch layout in Northline. On both simulated profiles, 0.4.22 restored the previous area to a replacement control. It could also overwrite a newer layout on the same control or reuse the first connection’s coordinates on a later connection.

Northline now records the input and worker rectangles separately after successful changes. Restoration checks the object identities and the last applied rectangle. The saved state expires after cleanup. Nine ARM cases cover replacement, unchanged dimensions on new controls, removal, a layout reset, normal cleanup and a second session. The checks and restoration are separate operations. The simulator cannot rule out another change between them, or detect all reuse of an address on real hardware.

The factory audio path, camera return and USB export policy are unchanged. The separate [iPlayView diagnostic restart report](https://github.com/ZsomborRajki/iPlayView/releases/tag/v1.2.5) has no confirmed cause.

## 0.4.22 · Layout check on wired connection

[ZsomborRajki’s iPlayView PR #91](https://github.com/ZsomborRajki/iPlayView/pull/91) describes a change of screen when a phone connects after the startup layout checks have stopped. On both simulated IHU 3.2 profiles, the packaged 0.4.21 app kept reporting fullscreen after a silent close. We also reproduced stale geometry when the window shrank to a tile and when Sensus closed it shortly after connection.

On a change from ready to connected, Northline reads the visible widget layout before reporting the phone to QML. It checks for delayed changes for five more status ticks, normally about one second. It reuses the existing layout timer when available. A hidden widget, a pending transition, a disconnected phone or an active interruption ends these extra checks. This adds no timer and makes no fullscreen request. The existing startup and camera rules still apply. A closed page needs a manual reopen.

Nine ARM scenarios exercise these cases with simulated widget and phone events. They do not establish how often the physical unit omits a signal or how long it takes to settle. The separate camera reboot reports remain unresolved.

## 0.4.21 · Home tile touch

[nis057489](https://github.com/nis057489/Sensus-CarPlay-Core/commit/b2d1802fdb7608992401f078bba3586280a063d9) observed that a finger lifted after the layout changed could reopen fullscreen. Northline reproduced the same problem with a single held press in its packaged 0.4.20 Qt page. The shell already checks for a valid tile when processing a fullscreen request. By then Home can have finished moving the tile, so that check alone cannot tell where the press began.

The page now checks that both press and click occur in the settled tile. A fresh tap still expands it. The upstream two-finger gesture and Home request experiments are outside this change. The desktop test uses simulated layouts and cannot establish the cause of reported camera reboots.

## 0.4.20 · Media priority comparison

[CarPlay Full 0.5.1](https://github.com/nis057489/Sensus_Fullscreen_Carplay/blob/effc739d9af590c82c520187f2d67cc783127fa0/app.conf) used priority 0. [CarPlay Full 0.6.11](https://github.com/nis057489/Sensus_Fullscreen_Carplay/blob/c0d0e85cd0d21aca058df94582b32fbc2ccc0d76/app.conf) uses 1. [CarPlay Core](https://github.com/nis057489/Sensus-CarPlay-Core/blob/60beb7c6493e0f0d2417dc506e989ca593303d85/docs/how-it-works.md#L290) reports FM interruption at 0 on IHU 3.0. That report does not establish notification behavior on IHU 3.2.

Run the catalog tests to compare the published ZIPs. The category remains 3 and the app requests priority 0 through its manifest. The display and receiver code are unchanged. A controlled comparison needs a real Sensus audio and notification service. The offline emulator only verifies how Northline receives the manifest values and handles simulated overlays.

## 0.4.19 · Startup recovery page

[mazzarin’s Stormbreaker 0.1.15](https://github.com/mazzarin/sensus-apps/commit/4d424b5faa1b759de19e38ea9463a62563e94aed) suggested using a small, independent Qt Quick page if the main page fails. In the offline XC40 profile we removed Key.qml from a temporary copy of 0.4.18. Qt rejected the main page. The app showed an empty window and logged a first frame even though there was no root item.

Northline tries Recovery.qml once on the same view. It uses only Qt Quick 2.0. The shell supplies the layout and skips the usual page commands, touch placement, video presentation and automatic fullscreen request. If both loads fail, the window stays hidden. Through 0.4.37 the normal receiver started before Qt loaded the page. Version 0.4.38 changes that order. This change cannot undo that startup or repair an installation. It includes no automatic startup, reconnection or network reporting from Stormbreaker.

## 0.4.18 · Edge gestures and video memory

[dkholode’s Mjolnir review](https://github.com/mazzarin/sensus-apps/pull/1) identified two issues that we independently reproduced on both simulated IHU 3.2 profiles. The display timing change in that proposal concerns IHU 3.0 only.

* A 155-point drag from above the picture sent 147 points to CarPlay on 0.4.17. Once the receiver dropped the original edge marker, the movement looked like a new swipe. Northline tracks the contact while the retained samples overlap. The new tests check zero deliveries, a subsequent 85-point map swipe with the same finger number, a tap and timestamp rollover. Detecting the original marker still requires observing it before it leaves the history.
* The decoder has 24 compressed input slots. In steady playback the old queue kept allocating until it had used all 24, then leveled off. We measured 1,376,256 additional bytes held by the simulated allocator over 144 frames after the first picture, compared with zero in 0.4.18. The decoder resets the two indices together under its lock only after consuming the last slot of the current session. A busy decoder can still use all 24 slots. Real hardware memory use remains unmeasured.

[CarPlay Full 0.6.11](https://github.com/nis057489/Sensus_Fullscreen_Carplay/commit/c0d0e85cd0) reports pinch zoom working in a car. The slide gesture is still under development. Northline retains the single-finger path. The Park Assist and camera reports remain open. Keep testing on an isolated bench.

## 0.4.17 · Touch input

[nis057489’s touch history change](https://github.com/nis057489/Sensus-CarPlay-Core/commit/d4264ae20e86be9ef55ff6bac685f3971785df30) inspired an idle check. With more than four samples and no pending press, Northline checks the last timestamp first. If it is older than the existing 1.5 second gesture window, the worker skips the full read. A possible swipe or tap still uses a fresh snapshot, even if the list length is unchanged. During active input this can cost an extra read. With 60 retained samples, the ARM tests counted 125 reads of 20 bytes each in one idle second, down from 125 reads of 1,200 bytes. These figures count only touch sample payloads.

[Core’s gesture work](https://github.com/nis057489/Sensus-CarPlay-Core/commit/0cf1c57cd7ec218a29d6ed2b352d2d022ef796c5) also exposed a single-finger problem. The old executable forwarded a second, unintended swipe in both release orders. Northline now ignores the observed overlapping contact through release and accepts a later swipe with the same finger number. An overlap that falls entirely between polls can go undetected. We left two-finger zoom and navigation gestures out because the upstream testing build lacks vehicle validation.

The [Home and camera report](https://github.com/Zephyre195/lysviewv2.0/issues/14) describes Lysview 2.1.0. Our two ARM profiles simulate a Home transition with a full touch history and motion under the camera. In those tests Northline sent no touches or fullscreen request during the camera and replayed no contact after it. Northline still requested fullscreen once after the menu returned and a fresh picture arrived. The app cannot always distinguish a deliberate Home action from the system moving it into the tile. The cause of the reported reboot remains unknown. Keep testing on the bench.

## 0.4.16 · USB export and shutdown

[alew3’s Core PR #30](https://github.com/alew3/Sensus-CarPlay-Core/pull/30) prompted the USB checks. The 0.4.15 ARM executable wrote to the simulated stick while a phone was connecting and while connected. We did not reproduce filesystem damage. Northline now requires an idle reading less than a second old. The USB worker rechecks before opening a destination and before each write of at most 16 KiB. It closes the files on interruption and resumes from the saved length on a later poll. Local logging continues. These checks use the factory session state, which can lag physical changes or miss an unrecognized device.

The ARM tests cover connecting and connected states on both profiles, an unknown state, a stalled observer and a connection during the first block of a saved log. The latter test verifies that the worker closes the files, waits to copy the companion report and resumes without duplicating the prefix. Physical USB behavior and abrupt removal remain untested.

[nis057489’s shutdown fix](https://github.com/nis057489/Sensus-CarPlay-Core/commit/b70a488833dbf84eba624b65b402306b3997c72b) and [regression tests](https://github.com/nis057489/Sensus-CarPlay-Core/commit/34eaa6a7f47b06b625193ad6dff3514ae2bda618) exposed an additional ordering problem here. Northline advertised completion before the display worker finished returning the screen. In both ARM profiles, 0.4.15 exited in 22 simulated milliseconds while the receiver was busy. When the receiver resumed four seconds later, it waited for a reply from the closed app. The worker now reports completion after display handoff and decoder stop requests. The app gives that worker up to five seconds, allowing for the two-second reply timeout and cleanup. Separate decoder waits can extend total shutdown time. The tests require the simulated receiver to be free and the app to exit within 5.5 seconds in this scenario. A forced kill can still interrupt cleanup.

## 0.4.15 · Video textures

[ZsomborRajki’s iPlayView PR #85](https://github.com/ZsomborRajki/iPlayView/pull/85) prompted a comparison of texture operations. Northline draws both shared and direct EGL images on texture unit zero. It now leaves unit one alone on that path and switches the active unit only when necessary. The two-plane upload path still saves both bindings and the unpack alignment. The renderer reads Qt’s current state on every draw, including the first draw after an error. Shader uniforms still update for every frame because the probes and the Home crop use the same programs.

The ARM tests count calls to `glActiveTexture`, `glGetIntegerv(GL_TEXTURE_BINDING_2D)` and `glBindTexture` over 120 steady direct frames. The 0.4.14 package made 1,320 such calls. The 0.4.15 package made 360 when Qt started on unit zero and 600 when Qt started on unit one or three. The harness models per-unit bindings. It checks the original bindings and active unit after each window and after an injected EGL failure followed by two-plane uploads. Both supported profiles passed. These counts measure API calls only. Real GPU time, power use and latency remain unknown.

The [Homebrew 1.7 repository guide](https://github.com/aaayd/SPAppstore/blob/1.7.0/docs/repositories.md) describes the two optional Markdown files in the catalog. The desktop service returned both files unchanged. Text layout on a physical head unit remains unverified.

## 0.4.14 · Fullscreen requests

[ZsomborRajki’s iPlayView PR #68](https://github.com/ZsomborRajki/iPlayView/pull/68) described early fullscreen requests and a stale layout. We reproduced three problems in the packaged 0.4.13 ARM executable. A request could go out between the start and end of a widget transition, a queued tap could raise a silently closed tile, and a fullscreen grant without a notification could go unnoticed after the six-second layout watch had expired. The packaged Qt page also requested fullscreen after an unplug during the opening delay.

Northline now waits 700 ms with both the tile and phone present. A widget change pauses automatic expansion until the shell acknowledges the completed transition and a new delay elapses. The shell reads the current layout before requesting fullscreen and watches for the result for six seconds. Tapping a stable tile still works with the phone absent for diagnostics. Camera and call checks remain in force. We omit repeated requests because Sensus may deliberately leave another view in front.

The ARM cases `fullturn`, `fullturn_new`, `fulllate` and `fullwatch` cover the transition on both supported profiles, silent closure, a silent grant and a second tap. Qt checks cover unplugging, restarting the delay, a single request and staying on Home. The delay is a conservative choice from iPlayView. The actual timing on an XC40 is unverified. The video geometry and DIM path are unchanged.

## 0.4.13 · Wired reconnect

[alew3’s phone replacement case](https://github.com/nis057489/Sensus-CarPlay-Core/commit/1d4c4c5c0a2750b736f24a9ad06d7c6824650395) in [Core PR #8](https://github.com/nis057489/Sensus-CarPlay-Core/pull/8) exposed a stale timer. In the packaged 0.4.12 executable, a second simulated phone still negotiating when the player reopened received an early screen request on both supported profiles.

The worker now clears the unfinished connection timer when playback is no longer requested, the page is hidden, the link disappears, the factory player exits or touch setup fails. The normal connection checks and the five-second fallback for a continuously pending connection remain in place.

The ARM cases `swapwait` and `swapwait_new` cover the two profiles. `swaplate` checks the fallback and `swapcancel` checks that disconnecting cancels the second wait. These tests use simulated phone events. Actual wired reconnect timing, driver display continuity and camera handoffs still need vehicle validation. The Home tile retains its existing crop.

## 0.4.12 · Diagnostic history

[alew3’s Core PR #22](https://github.com/alew3/Sensus-CarPlay-Core/pull/22) reports losing a useful log after several restarts. We reproduced this with the packaged Northline 0.4.11 executable on simulated storage. Northline implements its own rotation and export rules in [log.c](core/log.c).

* At startup Northline counts the prior nine run numbers, starting with the most recent. Each log, CSV and summary counts together. At the first group that exceeds the remaining 37.5 MiB budget, that group and all older ones expire. This budget applies to logical file sizes of retained sessions. The active session, filesystem overhead, failed deletions and existing copies on the stick are separate.
* A single marked USB destination still gets a fresh numbered folder for each launch. The current log goes first. The worker retries an incomplete historical copy from its last byte before continuing to older runs. Shared system logs and other apps’ files stay out of the export.
* ARM tests cover small logs, exact fit, oversized reports, rollover through 9999, and a short write to an earlier log. Real flash latency and power loss during a copy remain untested. The player, display handoff and optional driver map are unchanged.

## 0.4.11 · Graphics recovery

[ZsomborRajki’s texture proposal](https://github.com/ZsomborRajki/iPlayView/pull/47) and [EGL draw recovery](https://github.com/ZsomborRajki/iPlayView/commit/f24ce92546519d7f94e80e35378dc4dee881c860) prompted eight ARM scenarios. With a simulated single-plane allocation failure, the published 0.4.10 app attempted 40 draws without a complete texture pair. A failed direct draw left it using the same rendering path.

Northline now records the dimensions only after both texture allocations succeed. The next picture can retry. After two consecutive failures, attempts are spaced by at least 250 ms. The first failure in a sequence is logged. Normal updates still use subimages. For shared and direct draws, the renderer separates old errors from the current draw, waits for graphics work to finish on the tested paths, and switches to ordinary uploads on failure. Skipped frames do not count as successful draws. EGL images need no pixel unpack alignment changes, so the renderer leaves Qt’s setting alone there.

The tests cover both planes, repeated failures, direct drawing on two simulated profiles, shared drawing, an earlier error in the Qt context, and camera priority after fallback. They exercise simulated GL errors. They cannot establish recovery from lost contexts, exhausted memory, driver hangs or failures that return no error. Copying can increase CPU load. The decoder, DIM settings and display ownership rules are unchanged.

## 0.4.10 · Factory layout on reconnect

[alew3’s factory page follow-up](https://github.com/alew3/Sensus-CarPlay-Core/commit/7caa1f6fe98151042afc68d2f854ca22b526309f) identified a gap when the application stays resident. We reproduced it with the published 0.4.9 ARM app on both simulated IHU 3.2 profiles. The factory player received 748 × 856 on reconnect and displayed zero frames. In 0.4.10 the simulated player receives 748 × 480 and draws more than 50 frames in the same test window.

Northline reuses its existing size restoration only after a connected phone was present on the page. The worker waits until the page is hidden, playback is idle, the phone is disconnected and a normal menu has remained visible for at least a second. Polling adds some delay. A rapid reconnect may still receive the larger size. A camera, call, popup or dark screen interrupts the wait. The temporary choice stays in memory. A subsequent factory page selection still saves the preference.

Eleven ARM tests cover both disconnect orders on two profiles, startup, a brief hide, an open preview, system overlays, reopening, interrupted startup and a cancelled timeout. This release leaves DIM, touch, decoding and fullscreen request timing unchanged. The simulator cannot establish the timing of a real head unit. Keep testing on the bench while the Park Assist warning applies.

## 0.4.9 · Damaged frames

[supergua’s Lysview work](https://github.com/supergua/lysviewv2.0/commit/1aad2ffa3282a4be150144acdd7c63a38bdcd48d) prompted a test of full-length NV12 buffers with the [OpenMAX IL DATACORRUPT flag](https://android.googlesource.com/platform/frameworks/native/+/481ec5ccde/headers/media_plugin/media/openmax/OMX_Core.h). Five new ARM scenarios failed with the published 0.4.8 executable. Damaged output counted as a first picture, replaced a good picture during direct drawing, reached the hardware map display and triggered early fullscreen requests after camera and call dismissals.

Northline checks the flag before publishing a frame or signaling readiness. Rejected buffers go back to the decoder through the existing refill path. The log records the first rejected buffer’s flags and byte counts, then the number skipped when valid output resumes. The tests alternate sync and ordinary frames, check that decoding continues and verify a single return to fullscreen after usable video arrives.

This is an independent change to the hardware output check. The software map decoder, session negotiation, overlay priority and startup timing are unchanged. A driver can return damaged pictures without setting the flag. Hardware behavior and any connection to reports of green frames remain unverified. Keep testing on the bench.

## 0.4.8 · Decoder cancellation

[ZsomborRajki’s iPlayView PR 43](https://github.com/ZsomborRajki/iPlayView/pull/43) led us to test retirement of a busy decoder in the packaged 0.4.7 ARM app. With all input buffers occupied, the decoder could wait up to one second. A temporary refusal could trigger retries for half a second. Five simulated stop, disconnect and resize cases missed a 150 ms shutdown target.

Northline now signals the input wait on stop and stream replacement. The decoder checks the session before taking a buffer and before each submission attempt. It returns unaccepted buffers to the local pool and discards obsolete failure results. Accepted buffers still follow OMX ownership rules. Calls already executing inside a hardware driver cannot be interrupted. The five simulated sessions now close within 150 ms, and a sixth test checks recovery from a temporary refusal without a session change. These are simulated times.

Two further cases model five popup cycles, a camera interruption and another popup. Both supported factory profiles yielded to the overlays and returned once after the last dismissal. The [Lysview Park Assist report](https://github.com/Lystic317/lysviewv2.0/issues/10) concerns another app and remains unexplained. The simulation only supplies menu events. It cannot reproduce sensors, vehicle controllers or power loss. No change to camera priority or automatic return timing is included.

## 0.4.7 · Fullscreen taps

[ZsomborRajki’s iPlayView issue 14](https://github.com/ZsomborRajki/iPlayView/issues/14) described a race between a new Qt press and the vehicle’s touch history. In the packaged Northline 0.4.6 ARM app, the simulated iPhone got a tap left over from 200 ms earlier when the new samples arrived 16 ms after the press. It missed the intended tap.

Northline now records the press time and a four-pixel cell in display coordinates together in memory. It omits the point from the command log. The input thread accepts a start within 24 pixels of the cell center on each axis and between 96 ms before and 120 ms after the press. A pending press expires after 400 ms. The thread checks the layout, session and pause state again before delivery. Swipes without a Qt press keep their separate motion check. If older samples of the same finger could be replayed across the 16-bit clock rollover, the app drops the ambiguous input. That finger may stay unavailable until the platform clears the history.

Eleven new ARM scenarios cover both factory builds, both event orders, earlier taps nearby in time or at the same position, rapid taps, missing samples, leaving the app, camera takeover and clock rollover with distinct or repeated finger IDs. Qt verifies the center and an off-center position. The timing and distance limits are engineering choices. Actual vehicle scheduling and calibration may differ. Two taps very close in time and position may remain indistinguishable.

## 0.4.6 · Touch readiness

[ZsomborRajki’s iPlayView proposal](https://github.com/ZsomborRajki/iPlayView/pull/10) raised the possibility of live video without touch. In the packaged 0.4.5 ARM app, withholding the touch function produced 159 simulated decoder outputs and no working taps. Restoring the function did not help because the input thread had already finished its only lookup.

The Northline input thread now checks the library, required functions and interface object on the first playback request with a connected phone. The session worker continues monitoring the phone and layout while it waits up to two seconds. It can prepare the usual connection size during this time. It requires a successful check before asking for video. The input thread keeps a working interface for the process lifetime. A failed lookup can run again on the next start request. A pending lookup is never duplicated. A late success can serve a new request after timeout or dismissal.

Seven ARM cases exercise a missing function on both supported factory builds, a missing library, a missing interface object, dismissal after a failure, a timeout and dismissal while the library loads. Qt exercises the retry prompt. These tests cannot verify the timing of the physical library, input delivery after startup or a dead touch panel. No driver map, camera priority or factory connection changes are included.

## 0.4.5 · Fullscreen redraw

[armaganozturk2’s Lysview Dual D04 experiment](https://github.com/Zephyre195/lysviewv2.0/pull/11#issuecomment-8180304822) looked at a gap between decoding and drawing. In Northline 0.4.4 we could freeze the center picture by dropping one queued Qt notification in the ARM simulator. The decoder still produced pictures, but it waited for the window to consume the pending signal before queuing another. This also happened after a simulated camera return and with the driver map active.

Northline now samples the pending signal and the decode and draw counts on the existing status timer. Nine consecutive samples must show new pictures without draw progress. That spans about 1.6 seconds, or 2 seconds on the fallback timer. The window checks the current Sensus layout before clearing the pending flag and requesting one redraw. A new delivery must reach the window before another retry is allowed. This path never requests fullscreen, restarts projection or sends touch events.

Thirteen ARM scenarios cover both supported factory builds, direct buffers, a camera return, DIM, a late signal, repeated signal loss, Home with and without notification, a call, reverse, a paused stream and an unfinished layout change. The simulation exercises notification delivery. It cannot establish whether a physical IHU loses such events. A stopped decoder, an unresponsive Qt event loop, graphics context loss or color corruption after reverse can still interrupt video.

## 0.4.4 · Startup and diagnostics

[Aegon1113’s Lysview Pure 0.2.15](https://github.com/Aegon1113/Lysview-Pure/commit/f2a913dfde66757fb0437cec47c1c308bc224625) prompted seven ARM regressions. Each failed on the published 0.4.3 executable. Northline implements these fixes independently.

* The Qt tests reject the first 10 ms timer, reject every fast timer, or reject all timers until a layout change. The 250 ms layout timer can continue updating the page after its usual six-second watch. A new layout can retry the fast timer. If Qt cannot register either timer, updates can still stall until a later layout event. The decoder continues to signal pictures separately.
* The log tests inject a short write, a zero-byte write, a failed flush and a simulated full disk. The worker keeps its place in the current batch and retries on its next wake. The USB status reflects an ongoing local write failure at the next copy check. Memory is finite. Prolonged failure, power loss or an interrupted shutdown can still lose logs.
* Two tests cross the four-digit run boundary with logs, CSV files and summaries. They check the retained files and the copy on simulated USB storage.

[The Lysview 3.2 map proposal](https://github.com/Zephyre195/lysviewv2.0/pull/10) restores an older map implementation. Northline already passes the requested mode into the display thread, handles an exception separately from the car reclaiming the layer and checks for an active stream. DIM remains optional and off by default. No changes to display ownership, input routing or the decoder in this release.

## 0.4.3 · Hardware video

[supergua’s Lysview experiment](https://github.com/supergua/lysviewv2.0/commit/6b32c8944e4f1d88f59d5986225e3b182a8afee6) highlighted incomplete NV12 pictures. Northline uses an independent check in the OpenMAX output thread. No code or binary from that experiment is included. In a simulated 0.4.2 session, reporting only the brightness plane still triggered startup and allowed drawing on the center and driver displays.

The decoder now gets the buffer back without presenting it if it reports fewer bytes than the visible NV12 picture requires or if the cropped rows do not fit in the allocation. The check accepts visible byte counts that omit alignment padding. It cannot detect every truncated or corrupted picture, or a driver reporting a full count for stale color data. The log records the first rejected output in a sequence and the count when playback resumes. The software map decoder is unchanged.

Five ARM scenarios cover startup, direct drawing, the hardware driver map, return from the camera and padded rows. Actual decoder byte counts and recovery still need verification in a parked car. If valid pictures are rejected repeatedly, playback may stay blank. Keep automatic startup off and use Homebrew’s **Versions** menu to return to 0.4.2 if needed.

## 0.4.2 · Factory CarPlay

Northline adapts three changes from alew3 for the IHU 3.2 player. The [ARM tests](tests/test_unit.py) run the packaged executable against a simulated menu, clock, phone and decoder.

| Change | What the tests cover |
| --- | --- |
| [#15 · Factory size](https://github.com/alew3/Sensus-CarPlay-Core/pull/15) and [fresh tile handling](https://github.com/alew3/Sensus-CarPlay-Core/commit/a0127003382a3493077f950d8e79ec069069ad8e) | Opening the factory page restores 748 × 480 for the next connection. Both the hidden and transient-tile versions of `ownlast` pass. A preview with no phone can prepare 748 × 856. Closing that unused preview restores the previous factory selection. A cancelled close keeps the preview. |
| [#16 · Stream continuity](https://github.com/alew3/Sensus-CarPlay-Core/pull/16) | `ownback` and `ownend` leave a compatible stream with the factory player during a direct return or app exit. Three quick reversals cover leaving before, during and after a keyframe refresh. |
| [#17 · Menu timing](https://github.com/alew3/Sensus-CarPlay-Core/pull/17) | `ownrace` checks all 24 offsets from 94 through 117 ms around a 100 ms layout transition. Northline also checks camera and call interruption during re-entry. |

In `ownback`, the first switch from an active factory picture took 3.6 simulated seconds. Two direct returns to Northline each took 1.6 seconds, down from 8.6 seconds in the first combined port. The timer starts at the preview request and ends when playback reports a picture. The original 0.4.1 took 2.6 seconds on those returns but lost the factory picture. These numbers measure the simulated startup sequence only. QEMU checks the offline Windows CE window and IVI lifecycle separately.

Northline keeps the initial menu delay for an unfamiliar session. In fullscreen, if at least eight pictures arrive over half a second without a usable keyframe, it can request one stream restart. A known compatible handoff allows a shorter wait. System views take priority. The interrupted-start guard still requires an explicit retry for that launch. Northline skips automatic recovery from an interrupted resize.

A phone that has already negotiated 748 × 856 may still need a reconnect for the factory page. The car decides when to report a layout change. A connection that negotiates before the app sees the new layout can retain the previous size.

## 0.4.1 · IHU 3.2 reconnects and driver map

We selected two changes from alew3 and retained the Northline lifecycle, camera behavior and hidden-map guard. The driver map stays off by default. The older factory player variant identified as `0F5D5C05` still uses the previous sizing path and supports center video only.

| Change | Regression test on the packaged ARM app |
| --- | --- |
| [Reconnect sizing, 0b369b4](https://github.com/alew3/Sensus-CarPlay-Core/commit/0b369b47a57e4b8bf91e8afc8c5468524f949749) | In `nextphone`, two earlier connections precede launch. All three new connections got 748 × 856, followed by a return to the factory size on exit. This depends on the emulator’s model of screen history. |
| [DIM cleanup, 9b90e1e](https://github.com/alew3/Sensus-CarPlay-Core/commit/9b90e1e952850c7f3b84d44be79533b7a03dc91c) | `mapleaves` and `mapcut` cover normal exit, abrupt termination and a phone already negotiating. `mapcomes`, `mapolder` and `mapstale` cover reopening the app, updating from an older version and switching phones without restoring an old route picture. |

These six scenarios run in [the ARM emulator tests](tests/test_unit.py). Separate checks at 30 and 60 fps found one advertised screen 16 seconds after exit in both shutdown cases. Windows CE QEMU checked launch and IVI view changes offline. Neither environment verifies the XC40’s physical displays, phone or return to factory CarPlay.

The [mixed-up wireless adapter fix](https://github.com/alew3/Sensus-CarPlay-Core/pull/18) and the [combined test branch](https://github.com/alew3/Sensus-CarPlay-Core/pull/14) are outside this release.

## Initial 0.4.0 catalog

The first Homebrew catalog distributes the [0.4.0 source build](https://github.com/palmsnipe/volvo-carplay/tree/19b23fc6abc282a020c213bf1f14accf0c529d95). It keeps the same executable and version code.

* [CarPlay Full 0.6.7](https://github.com/nis057489/Sensus_Fullscreen_Carplay/commit/aefdc5d8c5) and [Core after our pin](https://github.com/nis057489/Sensus-CarPlay-Core/compare/59d4c5e...fd06a1d) focus on the IHU 3.0 rendering path.
* [Shrimpwoo 0.1.28](https://github.com/Shrimpwoo/Volvo_Sensus_Carplay_Fullscreen_60fps/tree/d556ce1eb4) adds parked touch diagnostics. Northline retains its existing gesture handling.

## Earlier integration choices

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
* **Hardware.** Call audio, microphone, steering controls, camera priority, actual map visibility, long trips, wake from sleep, real frame rate and touch latency have no Northline 0.4.23 vehicle validation. There is no HUD projection, native wireless receiver or Android Auto mode.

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
