"""
Set or change the password for a TD user in Argus.

Usage:
    python set_password.py <username>

Example:
    python set_password.py arjun.a
    python set_password.py arumugam.i
"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argus.db as db


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python set_password.py <username>")
        sys.exit(1)

    username = sys.argv[1].strip().lower()

    db.init_db()

    user = db.get_user(username)
    if not user:
        print(f"User '{username}' not found in Argus. They must log in at least once before a password can be set.")
        sys.exit(1)

    print(f"Setting password for: {user['display_name']} ({username})  [role: {user['role']}]")

    password = getpass.getpass("New password: ")
    if len(password) < 6:
        print("Password must be at least 6 characters.")
        sys.exit(1)

    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        sys.exit(1)

    db.set_password(username, password)
    print(f"Password set. '{username}' will be prompted for it on next login.")


if __name__ == "__main__":
    main()
