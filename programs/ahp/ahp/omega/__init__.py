"""The Omega lock (birth-timestamp key, PBKDF2) and its sharing packages.

Copied unchanged from ahp_omega/ in the InnerLight repository (main 93ea714).
Records made by the Omega lock and by the main AHP lock do not open each other;
each opens only with its own recipe.
"""
from . import omega_lock, sharing  # noqa: F401
