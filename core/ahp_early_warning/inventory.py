"""
What InnerLight is made of, so every warning can be checked against it.

A warning only matters if it touches something InnerLight actually runs, uses
or signs in to. This file builds that list ("the inventory") from the truth
on the machine it runs on:

  * Software packages: read from the packages installed in this Python, with
    their exact versions (the running truth). If that cannot be read, the
    pinned versions in requirements.txt are used.
  * The parts that face the public internet (the web server and its pieces).
  * The locking methods the Axiom Harmony Protocol (AHP) relies on.
  * Outside services InnerLight has accounts with. These are found from the
    NAMES of the settings that hold their keys (never the key values).
"""

from __future__ import annotations

import os
import re

# Parts of the site that answer requests from the open internet.
PUBLIC_FACING = {"flask", "werkzeug", "jinja2", "gunicorn", "itsdangerous",
                 "markupsafe", "click", "blinker", "python"}

# The locking methods AHP uses today, in its several parts (the live lock,
# Omega, E.D.E.N. and the integration language). Words used to match news and
# advisories that talk about a weakness in one of them.
AHP_METHODS = {
    "aes-gcm": ["aes-gcm", "aes gcm", "galois/counter", "gcm mode"],
    "scrypt": ["scrypt"],
    "pbkdf2": ["pbkdf2"],
    "hkdf": ["hkdf"],
    "x25519": ["x25519", "curve25519"],
    "ed25519": ["ed25519"],
    "ml-kem": ["ml-kem", "kyber", "fips 203"],
    "ml-dsa": ["ml-dsa", "dilithium", "fips 204"],
    "chacha20": ["chacha20", "poly1305"],
    "sha-2": ["sha-256", "sha-384", "sha256", "sha384"],
}

# Words that tie a vulnerability or a news story to the kind of system
# InnerLight is: a Python web app on a managed Linux host.
STACK_WORDS = {
    "python": ["python", "pypi", "pip "],
    "flask": ["flask", "werkzeug", "jinja"],
    "gunicorn": ["gunicorn"],
    "openssl": ["openssl"],
    "cryptography": ["pyca", "cryptography package", "python cryptography"],
    "render": ["render.com", "render hosting", "render platform"],
    "container": ["container escape", "container breakout"],
}

# Setting names (not values) that show InnerLight holds an account with a
# service. If the setting is present, that service is watched for breaches.
ACCOUNT_SETTINGS = {
    "PUSHOVER_APP_TOKEN": ("pushover", ["pushover.net", "pushover"]),
    "TWILIO_AUTH_TOKEN": ("twilio", ["twilio.com", "twilio"]),
    "ELEVENLABS_API_KEY": ("elevenlabs", ["elevenlabs.io", "elevenlabs"]),
    "DEEPGRAM_API_KEY": ("deepgram", ["deepgram.com", "deepgram"]),
    "HUME_API_KEY": ("hume", ["hume.ai"]),
    "STRIPE_SECRET_KEY": ("stripe", ["stripe.com", "stripe"]),
    "SENDGRID_API_KEY": ("sendgrid", ["sendgrid.com", "sendgrid"]),
    "DAILY_API_KEY": ("daily", ["daily.co"]),
}
# Always watched: the places the founder's code and site live.
ALWAYS_ACCOUNTS = {
    "github": ["github.com", "github"],
    "render": ["render.com", "render"],
    "google": ["google.com", "gmail", "google workspace"],
}

_REQ_LINE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([A-Za-z0-9_.\-+!]+)")


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def installed_packages() -> dict[str, str]:
    """Exact versions installed in this Python (the running truth)."""
    out: dict[str, str] = {}
    try:
        from importlib import metadata
        for dist in metadata.distributions():
            name = dist.metadata.get("Name")
            if name and dist.version:
                out[_norm(name)] = dist.version
    except Exception:
        pass
    return out


def pinned_packages(requirements_path: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not requirements_path or not os.path.isfile(requirements_path):
        return out
    with open(requirements_path, encoding="utf-8") as f:
        for line in f:
            m = _REQ_LINE.match(line)
            if m:
                out[_norm(m.group(1))] = m.group(2)
    return out


def build(requirements_path: str | None = None, env: dict | None = None,
          use_installed: bool = True) -> dict:
    """The inventory, as plain data."""
    env = os.environ if env is None else env
    pinned = pinned_packages(requirements_path)
    installed = installed_packages() if use_installed else {}
    packages = dict(pinned)
    source = "requirements.txt" if pinned else "none"
    # When the app's own packages are installed here, the installed versions
    # are what is really running, so they win.
    if installed and pinned and all(n in installed for n in pinned):
        packages = installed
        source = "installed"
    accounts = {k: list(v) for k, v in ALWAYS_ACCOUNTS.items()}
    for setting, (name, words) in ACCOUNT_SETTINGS.items():
        if env.get(setting):
            accounts[name] = list(words)
    return {
        "packages": packages,
        "packages_from": source,
        "public_facing": sorted(PUBLIC_FACING),
        "ahp_methods": AHP_METHODS,
        "stack_words": STACK_WORDS,
        "accounts": accounts,
    }
