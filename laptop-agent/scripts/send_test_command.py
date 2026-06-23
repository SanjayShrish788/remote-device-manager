"""Dev-only helper: pushes a fake command into Firestore to simulate the mobile app.

Usage (from laptop-agent/):
    python scripts/send_test_command.py shutdown
    python scripts/send_test_command.py restart

Dev convenience only - not part of any milestone deliverable, just a stand-in for
the Flutter app before it exists.
"""

import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import ConfigError, load_config  # noqa: E402
from firebase_service import FirebaseService  # noqa: E402
from system_actions import VALID_COMMANDS  # noqa: E402


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "shutdown"
    if command not in VALID_COMMANDS:
        print(f"Unknown command '{command}'. Valid: {', '.join(sorted(VALID_COMMANDS))}")
        sys.exit(1)

    try:
        config = load_config()
    except ConfigError as exc:
        print(f"[FATAL] Configuration error: {exc}")
        sys.exit(1)

    firebase_service = FirebaseService(config.firebase_credentials_path)
    command_id = str(uuid.uuid4())
    firebase_service.send_command(config.device_id, command, command_id)

    print(f"Sent command='{command}' command_id='{command_id}' to device '{config.device_id}'")


if __name__ == "__main__":
    main()
