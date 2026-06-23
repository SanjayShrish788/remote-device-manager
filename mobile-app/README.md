# Mobile App (Milestone 6: Activity Log)

Flutter/Android app that shows the laptop's live status (from
[laptop-agent/](../laptop-agent/)'s Firestore document), sends it
shutdown/restart/sleep/lock commands, and shows its activity history - gated
behind Firebase Authentication and per-device ownership. Screenshot/webcam/
file-transfer features are on hold; see docs/architecture.md for why.

## Prerequisites

- Flutter SDK (stable channel) on your PATH.
- Android SDK + an emulator or physical device with USB debugging enabled.
- Windows: enable **Developer Mode** (Settings > Privacy & security > For
  developers) - Flutter's plugin system needs symlink support to build.

## Firebase setup

1. In the [Firebase console](https://console.firebase.google.com/), open the
   same project the laptop agent uses, then **Project settings > Your apps >
   Add app > Android**.
2. Package name: `com.shutdownlaptop.mobile_app` (must match
   `android/app/build.gradle.kts`'s `applicationId`).
3. Download the generated `google-services.json` and place it at
   `android/app/google-services.json`. This file isn't a secret on its own
   (Google's guidance is that it's safe to ship inside a client app), but
   it's gitignored in this repo since it's tied to *your* Firebase project -
   each self-hoster has their own.
4. **Authentication > Sign-in method > Email/Password > Enable.**
5. **Firestore Database > Rules** - paste in
   [../firestore-rules/firestore.rules](../firestore-rules/firestore.rules) and
   **Publish**. Without this, every read/write from the app fails with
   `permission-denied` regardless of sign-in state.
6. Open `lib/services/app_config.dart` and set `kDeviceId` to match the
   `DEVICE_ID` you'll use in the laptop agent's `.env` (see
   [../laptop-agent/README.md](../laptop-agent/README.md)).

## Running

```
flutter pub get
flutter devices          # confirm an emulator/device is attached
flutter run -d <device-id>
```

You'll land on a Sign In / Sign Up screen first. After authenticating, the app
watches `devices/laptop-ssanj-01` (see `lib/services/app_config.dart` for the
hardcoded device id - a future milestone could replace this with per-user
device selection) and shows:

- **Unclaimed device:** a "Claim this device" prompt - tap it to set yourself
  as owner (one-time; see Authentication and security below).
- **Claimed by someone else:** "This device belongs to another account, or you
  don't have access to it." - the app never even receives the device's data,
  because Firestore's rules deny the read outright.
- **Claimed by you:** the normal Home Screen - 🟢/🔴 online indicator (from the
  agent's `last_seen_online` heartbeat, offline if none in the last 15s),
  device name, OS version, live CPU/RAM usage, battery, last-seen ("Xs/m/h
  ago"), and the four command buttons. Buttons disable themselves and show
  "Waiting for device to respond..." while a command is in flight; a SnackBar
  reports success/failure once the agent updates the command's status. The
  logout icon (top-right) signs out. The history icon (top-right) opens the
  **Activity Log** - a read-only list of every executed/failed action the
  agent has recorded for this device, newest first.

All the monitoring fields update every ~5s as the agent polls - no manual
refresh needed; the screen just rebuilds when Firestore pushes a new snapshot.

## Authentication and security

Firebase Authentication (email/password) gates the app, but the rules in
[../firestore-rules/firestore.rules](../firestore-rules/firestore.rules) are
what actually enforce access - they're the difference between "the UI hides
the button" and "the server refuses the request." Specifically: an unclaimed
device can be claimed (once) by any signed-in user; after that, only the
owning uid can read or write it at all, and even the owner can only ever set
`status: "pending"` directly - never `"executed"`/`"failed"`, which stays the
agent's job via the Admin SDK.

## Testing without a physical phone

An Android Virtual Device (AVD) works fine for everything here - create one
via `avdmanager` or Android Studio's Device Manager, boot it, then
`flutter run -d <emulator-id>`. To verify a command round-trip end-to-end:
make sure `laptop-agent/main.py` is running, sign in, claim the device, tap a
button (Lock is the safest/most reversible to test live), and watch both the
agent's logs and the app's UI update within one poll cycle. To verify access
control, sign out and sign up with a second account - it should be denied
rather than shown a claim prompt or any device data.
