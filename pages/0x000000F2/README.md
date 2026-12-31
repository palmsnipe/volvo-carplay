# Northline

**Bench testing only. Postpone in-car testing.** A 2019 XC40 owner running Lysview 0.1.0 reported a head-unit reboot and later loss of engine and instrument display operation following repeated Park Assist alerts. An XC60 owner using Lysview 2.1.0 reported reboots around camera dismissal and while stopped without pressing Home on IHU 3.2. Both causes remain unknown. Northline uses related code.

## Startup and shutdown

Northline waits for a working page and checks access before using CarPlay. Startup can take longer. A missing Sensus interface can leave the tile blank. Closing now allows more time for picture copies and menu replies. Vehicle reboot reports remain unresolved.

## Short connections

A short connection with an active driver map now clears the failed attempt count. A previously disabled map stays off until you select a rate again. Startup safeguards remain active.

## Returning from a Sensus message

If a message moves live fullscreen CarPlay into its tile, Northline waits for the message to clear and video to resume before asking to expand once. Pressing Home during the message can trigger the same return. If the tile appears after the message, tap it to expand.

## Receiver restart and quick exit

Northline releases old menu resources after the receiver stops or setup fails. A quick, normal exit after the first frame no longer leaves a false graphics failure marker. An unconfirmed start keeps its fallback.

## Driver map decoder

The software decoder saves 64-bit registers on eight-byte boundaries. The ARM simulation confirms the layout change. There is no measured gain in a vehicle. DIM stays off by default.

## First tap

Northline adjusts the touch area earlier when fullscreen opens. A tap near the top could otherwise be lost just after the picture appeared. Camera and call priority are unchanged.

## Driver map decoding

While the map is playing, the software decoder skips a redundant scan of each picture. It still checks for a keyframe at startup and during recovery. This change only applies when the optional driver map uses software decoding.

## Idle timing

Northline wakes less often while waiting for a phone or sitting idle with the tile closed. This applies before a driver map rate is selected. Camera and call behavior is unchanged.

## Driver map logs

The software decoder now logs the size and timing of the first three map inputs per stream. This leaves more room for other diagnostics. DIM stays off by default.

## Collapsed page

After six seconds in the collapsed state, Northline uses a slower timer. The visible tile and fullscreen keep the fast timer. Call recovery is unchanged. In simulation CarPlay could stay closed if the phone gave up the screen just before a call.

## Driver display

A camera or call can interrupt a map request. Northline waits through the return interval and keeps the existing retry limits. With the optional map enabled, Northline checks each buffer separately when handing the display back to Sensus. It leaves a buffer alone if the car has already replaced or cleared it. DIM stays off by default. This change was tested in simulation only.

## Touch input

Northline filters repeated releases from an infrared bezel that could hide taps and swipes. Input remains single-finger. Tested in simulation only.

## Display size cleanup

When closing or returning to factory CarPlay, Northline now leaves replaced, unreadable or unfamiliar display sizes alone. A skipped restore can leave the previous size on the next connection.

## Media priority test

0.4.38 keeps media priority 0 from 0.4.20. Opening Northline may interrupt FM. Check for the native song title over fullscreen Maps after changing tracks. No new banner is built in. The comparison builds 0.4.19 and 0.4.20 are archived on GitHub. All versions currently listed here use priority 0.

## Wired CarPlay for Sensus IHU 3.2

Northline uses the factory CarPlay connection. It requires working wired CarPlay and a compatible IHU 3.2 software build. Use only one fullscreen player. Leave automatic startup off.

- Connect an iPhone and open Northline for a 748 x 856 view.
- Home shows the lower part of the same video. Lift your finger and tap the tile again to return to fullscreen. A touch held during the move to Home no longer reopens the app.
- If Sensus switches screens as the phone connects, Northline checks its new position. If it closes, reopen Northline manually.
- The driver map is optional and off by default. It requires compatible navigation hardware. Open the tile with the phone disconnected to see the settings and diagnostics.

For diagnostics, disconnect the phone or adapter before inserting the log stick. Wait for “Logs copied · Northline finished” and for all activity to stop. Northline stops writing after one snapshot. Other apps may still write. Remove the stick before reconnecting. For another snapshot, keep the phone disconnected and wait for the USB message to clear before reinserting the stick.

If the main screen fails to load, a separate page points you to Homebrew. Press Home, open Homebrew and reinstall Northline or choose an earlier version. This requires a working Homebrew installation.

## Before updating

Save any logs you need. A fallback installation can lose app data if Homebrew cannot restore its data folder. Switching versions requires a working Homebrew installation.

Read the limitations and recovery notes at github.com/palmsnipe/volvo-carplay before bench testing.
