#!/usr/bin/env python3
"""
Utility to generate bcrypt password hashes for users.yaml.
Usage: python scripts/hash_password.py <password>
"""

import sys
import bcrypt


def hash_password(password: str) -> str:
    """Generate a bcrypt hash for the given password."""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/hash_password.py <password>")
        print("  Generates a bcrypt hash to use in config/users.yaml")
        sys.exit(1)

    password = sys.argv[1]
    hashed = hash_password(password)
    print(f"\nPassword hash (copy to users.yaml):\n{hashed}")
