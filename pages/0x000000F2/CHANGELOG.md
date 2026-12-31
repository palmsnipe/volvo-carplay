## 0.4.38

- Wait for Sensus layout and page controls. Leave factory CarPlay alone when exclusive access is uncertain.
- Wait for the decoder reader to finish and check menu lock ownership before clearing a reply.
- Bench testing only. Startup may take longer. DIM stays off by default and media priority stays at 0.

## 0.4.37

- Keep the driver map setting after repeated short connections that successfully show the map.
- Keep the protection against failed connections and interrupted starts. A previously disabled map stays off.
- Bench testing only. DIM remains optional and media priority stays at 0.

## 0.4.36

- Ask once to return to fullscreen if Sensus moves live CarPlay into the tile during a message.
- Cancel the return if a camera, a call or another view intervenes. A Home press during the message can resemble an automatic move.
- Bench testing only. Keep DIM off by default and media priority 0.

## 0.4.35

- Release the old menu queue on receiver restart, failed setup and exit.
- Check for a completed frame on clean exit before leaving the graphics fallback enabled.
- Bench testing only. Keep DIM off by default, media priority 0 and existing camera and call priority.

## 0.4.34

- Align register saves in the optional driver map decoder, following tykim3493’s Sensus Play 2.2.20.
- Keep DIM off by default, audio priority 0 and existing camera and call priority.
- Bench testing only. Vehicle reboot reports remain unresolved.

## 0.4.33

- Fix a missed first tap as fullscreen opens.
- Keep camera and call priority. DIM stays off by default and audio priority remains 0.
- Bench testing only. Camera and Park Assist reports remain unresolved.

## 0.4.32

- Skip a repeated keyframe search while the driver map software decoder is synchronized.
- DIM stays off by default and audio priority remains 0. The priority 1 baseline is now in the GitHub archive.
- Bench testing only. Camera and Park Assist reports remain unresolved.

## 0.4.31

- Reduce idle wakeups when no driver map rate has been selected.
- Keep the existing timing during playback, calls and camera use. DIM stays off by default and audio priority remains 0.
- Bench testing only. Camera and Park Assist reports remain unresolved.

## 0.4.30

- Limit software map input logging to three samples per stream. Keep timing summaries and errors.
- DIM stays off by default. Audio priority remains 0.
- Bench testing only. Postpone in-car testing. Camera and Park Assist reports remain unresolved.

## 0.4.29

- Pause driver map requests during a camera or call. Keep retry limits after return.
- DIM stays off by default. Audio priority remains 0.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.28

- Stop Northline USB writes after a completed log snapshot. Wait for the message to clear after removal before reinserting.
- Other apps may still write. The message applies only to Northline.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.27

- Reduce Qt timer callbacks while collapsed. Keep the visible tile and fullscreen responsive.
- DIM stays off by default. Audio priority remains 0. Use 0.4.19 for priority 1.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.26

- Leave driver display buffers alone when Sensus has already reclaimed them. DIM stays optional and off by default.
- Audio priority stays at 0. Use 0.4.19 for priority 1.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.25

- Filter repeated infrared corner releases that hide taps and swipes.

## 0.4.24

- Leave replaced and factory display sizes alone during cleanup.

## 0.4.23

- Restore the previous touch layout only if the controls still match.

## 0.4.22

- Check the tile state again when a phone connects after a long wait.

## 0.4.21

- Ignore finger lifts from a previous layout when returning Home.

## 0.4.20

- Bench testing only. Compare Sensus track notifications with 0.4.19.
- Audio priority changes from 1 to 0. FM may stop when Northline opens.
- Return to 0.4.19 from Versions. The Park Assist and camera reports remain unresolved.

## 0.4.19

- If the main screen fails to load, a separate page explains how to reinstall Northline or choose an older version in Homebrew.
- If both pages fail, Northline keeps its window hidden. Neither path asks for fullscreen.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.18

- Keep a long swipe from the Sensus top bar from scrolling CarPlay.
- Reuse video buffers when the decoder catches up.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.17

- Ignore an unintended swipe when two fingers overlap. Northline still uses single-finger input.
- Reduce touch history reads when idle.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.16

- Pause USB exports while a phone connects or the receiver state is unknown. Use the phone and log stick separately.
- Wait for the display handoff when closing the app with a busy factory receiver.
- Bench testing only. The Park Assist incident reported with Lysview 0.1.0 remains unexplained.

## 0.4.15

- Reduced OpenGL calls for direct and shared video. The simulator verified texture handling. Actual frame rate and touch latency remain unmeasured.
- Added this page and version history for Homebrew 1.7.
- Bench testing only. The Park Assist report remains unresolved.

## 0.4.14

Wait for the Home tile to settle before requesting fullscreen. Recognize a fullscreen grant even if the usual notification is missing.

## 0.4.13

Reset the connection timeout when switching phones.

## 0.4.12

Keep up to nine previous diagnostic sessions within a shared storage limit.

## 0.4.11

Check both video textures and fall back to uploads if EGL drawing fails.

## 0.4.10

Restore the factory layout after closing Northline and unplugging.

## 0.4.9

Skip frames the decoder marks as damaged.

## 0.4.8

Stop submitting video from a session that has ended.

## 0.4.7

Reject stale or ambiguous touch samples.

## 0.4.6

Check touch availability before starting playback.

## 0.4.5

Recover from a missed video notification.

## 0.4.4

Improve timer recovery and diagnostic writes.

## 0.4.3

Skip incomplete decoder frames.

## 0.4.2

Improve factory handoff, startup and video recovery.

## 0.4.1

Improve fullscreen reconnection and driver map cleanup.

## 0.4.0

Fullscreen wired CarPlay with optional driver display support.
