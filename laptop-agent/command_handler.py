"""Decides whether a Firestore device document represents a new, unseen command.

Pure logic, no Firestore/network calls - this keeps it easy to unit test and keeps
firebase_service.py focused purely on I/O.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class CommandHandler:
    def __init__(self) -> None:
        self._last_processed_command_id: Optional[str] = None

    def check_for_new_command(self, device_doc: Optional[dict]) -> Optional[dict]:
        """Returns {"command", "command_id"} if a new pending command is found, else None.

        "New" means status == "pending" and command_id differs from the last one we
        already processed. A fresh command_id (not the command string) is what
        distinguishes repeats of the same command from already-handled ones.
        """
        if not device_doc:
            return None

        if device_doc.get("status") != "pending":
            return None

        command = device_doc.get("command")
        command_id = device_doc.get("command_id")

        if not command or not command_id:
            logger.warning(
                "Device document has status='pending' but is missing 'command' or "
                "'command_id'; ignoring malformed entry."
            )
            return None

        if command_id == self._last_processed_command_id:
            return None

        self._last_processed_command_id = command_id
        return {"command": command, "command_id": command_id}
