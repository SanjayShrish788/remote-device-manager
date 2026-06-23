# Remote Device Manager

Control and monitor your Windows laptop from your Android phone — shut it
down, restart it, put it to sleep, or lock it from anywhere, without setting
up a full remote-desktop session.

A small Python agent runs on your laptop and a Flutter app runs on your
phone. They never talk to each other directly — both just read and write to
a shared Firebase Firestore document, so there's nothing to port-forward and
no inbound connection to your home network to secure.

```
┌──────────────┐        writes command         ┌──────────────────┐
│  Android App │ ─────────────────────────────▶ │                   │
│  (Flutter)   │                                │  Firebase         │
│              │ ◀───────────────────────────── │  Firestore        │
└──────────────┘     reads status / activity    │                   │
                                                  │                   │
┌──────────────┐        polls + executes        │                   │
│ Laptop Agent │ ◀───────────────────────────── │                   │
│  (Python)    │ ─────────────────────────────▶ │                   │
└──────────────┘     writes status / activity   └──────────────────┘
```

## Features

- **Remote power control** — shutdown, restart, sleep, and lock, with a
  cancellable delay on shutdown/restart
- **Live device monitoring** — CPU usage, RAM usage, battery percentage, OS
  version, and online/offline status, refreshed every few seconds
- **Activity log** — a tamper-proof history of every command the agent
  actually executed or failed, written only by the agent and only ever
  readable by the device's owner
- **Authentication & ownership** — sign up/sign in with email and password;
  the first account to open a fresh device becomes its permanent owner.
  Every rule is enforced server-side by Firestore Security Rules, not just
  hidden in the app's UI
- **Resilient by design** — the agent backs off and retries on connection
  errors, never crashes outright, and rejects invalid commands before they
  ever reach the operating system

## Try the app

Grab the latest APK from
**[Releases](https://github.com/SanjayShrish788/remote-device-manager/releases/latest)**
and install it on your phone (you'll need to allow "install from unknown
sources" since it isn't on the Play Store).

This prebuilt APK is a **demo build** — it's compiled against the original
author's Firebase project and a specific device, so installing it lets you
see the sign-up/sign-in flow, but you won't be able to control your own
laptop with it. To actually connect your own machine, follow the self-hosting
guide below and build your own APK — it only takes a few minutes and is
completely free.

## Self-hosting: control your own laptop

This project is a template: everyone runs their own copy of the agent
against their own free Firebase project. Nothing is shared between users.

### Prerequisites

- A Windows laptop (this is what gets controlled)
- An Android phone
- [Python 3.10+](https://www.python.org/downloads/) on the laptop
- [Flutter SDK](https://docs.flutter.dev/get-started/install) (only needed if
  you're building the app yourself instead of installing the demo APK)
- A free [Firebase](https://console.firebase.google.com/) account (no credit
  card needed for anything this project uses)

### 1. Clone this repo

```
git clone https://github.com/SanjayShrish788/remote-device-manager.git
cd remote-device-manager
```

### 2. Create your own Firebase project

1. Go to the [Firebase console](https://console.firebase.google.com/) and
   create a new project (the free Spark plan is all you need).
2. **Build → Firestore Database** → create a database (Native mode, any
   region).
3. **Build → Authentication → Sign-in method** → enable **Email/Password**.
4. **Firestore Database → Rules** → paste in the contents of
   [firestore-rules/firestore.rules](firestore-rules/firestore.rules) and
   click **Publish**. This is what actually enforces device ownership — skip
   it and every read/write will fail with `permission-denied`.

### 3. Set up the laptop agent

Full details in [laptop-agent/README.md](laptop-agent/README.md). Short
version:

1. **Project settings → Service accounts → Generate new private key**, save
   it as `laptop-agent/config/serviceAccountKey.json`.
2. In Firestore, create a `devices` collection with a document whose ID is
   your chosen device id (e.g. `my-laptop`), with fields `command: null`,
   `command_id: null`, `status: "idle"`.
3. Copy `laptop-agent/config/.env.example` to `.env` and fill in your
   `DEVICE_ID`.
4. ```
   cd laptop-agent
   pip install -r requirements.txt
   python main.py
   ```
   Leave this running — it's what listens for commands and reports status.

### 4. Set up and build the mobile app

Full details in [mobile-app/README.md](mobile-app/README.md). Short version:

1. In the same Firebase project: **Project settings → Add app → Android**,
   package name `com.shutdownlaptop.mobile_app`. Download the generated
   `google-services.json` and place it at
   `mobile-app/android/app/google-services.json`.
2. Open `mobile-app/lib/services/app_config.dart` and set `kDeviceId` to the
   same device id you used in step 3.2.
3. Build your own APK:
   ```
   cd mobile-app
   flutter pub get
   flutter build apk --release
   ```
   The APK is created at
   `mobile-app/build/app/outputs/flutter-apk/app-release.apk`. Copy it to
   your phone and install it (or run `flutter run` instead, with the phone
   connected over USB with debugging enabled, to skip the manual install
   step).

### 5. Use it

Open the app, sign up with any email/password, and you'll see a "Claim this
device" prompt — tap it once, and from then on only your account can see or
control that device. Make sure `python main.py` is still running on the
laptop, then try **Lock** first (the safest, most reversible command) before
trying shutdown/restart.

## Project layout

```
remote-device-manager/
├── laptop-agent/        Python agent — polls Firestore, executes commands
├── mobile-app/          Flutter/Android app — sends commands, shows status
├── firestore-rules/     Security rules shared by both Firebase setup steps
└── docs/                Architecture and data-model reference
```

See [docs/architecture.md](docs/architecture.md) for the full Firestore data
model and the reasoning behind each design decision.

## Roadmap

1. **Laptop Agent Communication** — connect to Firestore, poll, detect commands
2. **Execute Device Commands** — validate and run shutdown/restart/sleep/lock
3. **Flutter Mobile Application** — send commands and view device status from a phone
4. **Authentication and Security** — Firebase Auth, device ownership, Firestore rules
5. **Device Monitoring** — CPU/RAM/battery/online status reported in real time
6. **Advanced Features** — activity log done; screenshot capture, file transfer, and
   webcam snapshot are on hold (they need to move binary data off the laptop,
   and Firebase Cloud Storage now requires a paid plan — see
   [docs/architecture.md](docs/architecture.md) for the alternatives considered)

## Security notes

- `laptop-agent/config/serviceAccountKey.json` and `.env` are gitignored —
  never commit them, they grant full admin access to your Firestore data.
- `mobile-app/android/app/google-services.json` is also gitignored in this
  repo (each self-hoster has their own project), though Google's own guidance
  is that this particular file isn't sensitive on its own.
- All access control is enforced by Firestore Security Rules on the server
  side, not just hidden in the app's UI — verified by testing with a second,
  unauthorized account during development.
