"""Invite codes for the things one player opens by a code or link (shared grove, bottle messages, badge cards):
12 symbols without 0/O/1/I, the same shape as the co-op forest's code (60 bits, far past guessing with the lookup
limiters in front of it)."""

import secrets

from sqlalchemy.orm import Session

from coop import clean_code, CODE_ALPHABET, CODE_LENGTH, show_code  # noqa: F401  (re-exported)


def new_code(db: Session, column) -> str:
    """A code no row holds in `column` yet."""
    for _ in range(8):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.query(column).filter(column == code).first() is None:
            return code
    raise RuntimeError("could not make a unique invite code")
