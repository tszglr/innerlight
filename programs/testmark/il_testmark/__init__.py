"""InnerLight test-person marking, as its own program.

A visit counts as a Crisis Test Lab test ONLY when it carries a secret made
fresh at every start that never leaves the running site. Outside visitors can
never pretend to be tests, and test visits never count as real people.
Same header and the same comparison as InnerLight's main program.
"""
from __future__ import annotations

import hmac
import secrets

PROGRAM = "InnerLight test-person marking"
VERSION = "standalone-1 (same header and check as InnerLight main)"
HEADER = "X-IL-Test"


def new_token() -> str:
    return secrets.token_hex(24)


class TestMarker:
    __test__ = False  # not a unit test class

    def __init__(self, token: str | None = None):
        self.token = token or new_token()

    def is_test(self, header_value) -> bool:
        """True only when the visit's X-IL-Test header carries this run's secret."""
        try:
            return hmac.compare_digest(header_value if header_value is not None else "", self.token)
        except Exception:
            return False

    def headers(self) -> dict:
        """The header the lab adds to its own practice visits."""
        return {HEADER: self.token}


def self_check():
    import sys
    m = TestMarker()
    return [("a practice visit with the secret counts as a test", m.is_test(m.token)),
            ("an outside visit without it never does", not m.is_test("") and not m.is_test(None)),
            ("a guessed secret never does", not m.is_test(new_token())),
            ("odd characters are refused, not an error", not m.is_test("é" * 48)),
            ("runs with no web framework loaded", "flask" not in sys.modules)]
