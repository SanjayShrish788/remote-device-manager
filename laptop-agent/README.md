# Laptop Agent

Connects to Firebase Firestore, polls every 5 seconds for a pending command
addressed to this device, validates it, and executes it: `shutdown`, `restart`,
`sleep`, or `lock`. Each poll also reports live CPU/RAM/battery/OS metrics back
to Firestore for the mobile app to display.

## Setup

1. **Create a Firebase project.** Go to the [Firebase console](https://console.firebase.google.com/),
   create a project, then enable **Cloud Firestore** (Native mode, any region) from
   the Firestore Database section.

2. **Download a service account key.** In the Firebase console: Project Settings ->
   Service Accounts -> Generate new private key. Save the downloaded JSON file as
   `config/serviceAccountKey.json` in this folder. **Never commit this file.**

3. **Create the device document.** In Firestore, create a collection named
   `devices`, and inside it a document whose ID matches the device id you'll use
   (default: `laptop-ssanj-01`). Give it these fields:
   - `command` (null)
   - `command_id` (null)
   - `status` (string) = `"idle"`

4. **Configure environment variables.** Copy `config/.env.example` to `config/.env`
   and fill in `DEVICE_ID`, `FIREBASE_CREDENTIALS_PATH`, and `POLL_INTERVAL_SECONDS`
   if you want to change the defaults. `.env` is gitignored.

5. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

6. **Run the agent:**
   ```
   python main.py
   ```
   You should see connection logs followed by `Listening...` repeating every ~5
   seconds, both in the console and in `logs/agent.log`.

## Testing without the mobile app

A small dev-only helper script simulates a command being sent from the phone.
From a second terminal (same `laptop-agent/` folder):

```
python scripts/send_test_command.py shutdown
```

Within one poll cycle (<=5s), the running agent should print exactly one
`Received: shutdown` line, then return to `Listening...`. Run the script again
with a different command (e.g. `restart`) to confirm each send is detected as a
distinct event.

You can also test by manually editing the `devices/{device_id}` document in the
Firebase console: set `command`, a new unique `command_id` (any string), and
`status` to `"pending"`.

## Testing real system actions safely

`shutdown` and `restart` actually power-cycle the machine - test these last, and
only when you're ready:

- Both run with a **10 second delay** (`SHUTDOWN_DELAY_SECONDS` in
  `system_actions.py`). If you trigger one by mistake, immediately open a terminal
  and run `shutdown /a` to cancel it before the delay elapses.
- `lock` and `sleep` are safe to test anytime - `lock` just requires you to type
  your password again; `sleep` is reversible by waking the machine.
- An invalid/unrecognized command (e.g. `python scripts/send_test_command.py
  poweroff` - blocked by the script's own validation, but also enforced again on
  the agent side) is rejected before it ever reaches a system call; the document's
  `status` becomes `"failed"` with `last_error` explaining why.
- If an OS call itself fails (e.g. `shutdown.exe` missing or returns a non-zero
  exit code), `status` becomes `"failed"` with the underlying error in
  `last_error`, and the agent keeps polling normally.

## Device monitoring

No setup needed - `status_monitor.py` reads CPU/RAM/battery/OS info from the
machine the agent runs on (via `psutil`) and the agent writes it to Firestore
every poll cycle alongside the `last_seen_online` heartbeat. `battery_percentage`
will be `null` if you run the agent on a desktop with no battery; everything
else works the same on desktop or laptop.

## Activity log

No setup needed either - every time a command reaches a final outcome
(executed or failed, including rejected invalid commands), the agent appends
an entry to `devices/{device_id}/activity_logs` with the action, outcome, and
error details if any. This is write-only from the app's perspective (see
`firestore-rules/firestore.rules`), so it's a trustworthy record of what the
agent actually did, not something a client could fabricate.

## Security notes

- Never commit `config/serviceAccountKey.json` or `config/.env` - both are
  gitignored by default.
- The agent only logs the *path* to the credentials file, never its contents.
