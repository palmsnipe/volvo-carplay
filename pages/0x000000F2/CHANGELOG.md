## 0.4.25

- Keep taps and swipes working when another infrared channel sends repeated corner releases.
- Keep audio priority 0, camera and call priority and optional DIM unchanged.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.24

- Restore only matching fullscreen dimensions when closing or handing back to factory CarPlay. Leave existing factory sizes alone.
- Keep audio priority 0. No change to camera handling or optional DIM.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.23

- On disconnect, Northline checks that the touch controls and their layout still match what it changed before restoring the previous layout.
- Each connection keeps its own touch settings. Audio priority stays at 0.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.22

- When a phone connects after a long wait, Northline checks whether Sensus has moved the app to a tile or closed it. If closed, open it again manually.
- Audio priority remains 0. Choose 0.4.19 in Versions for priority 1.
- Bench testing only. The Park Assist and camera reports remain unresolved.

## 0.4.21

- Lifting a finger after leaving fullscreen no longer counts as a new tap on the Home tile. Tap the tile again to expand.
- Audio priority stays at 0. Choose 0.4.19 in Versions for priority 1.
- Bench testing only. The Park Assist and reversing camera reports remain unresolved.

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
