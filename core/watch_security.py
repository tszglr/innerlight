"""
THE WATCH — SECURITY ROOM (rebuilt Dec 17, 2026)

What this adds to the shield that was already here:

1. It LOOKS FOR MORE. Until now only the seven decoy doors, wrong passwords
   and the planted fake key were written down. The server's own records showed
   robots asking for 50+ secret files a minute that were never written down,
   because a "not found" page was not counted as an attempt. This room now
   reads every finished request (after_request, never before it, so nothing is
   slowed or blocked) and writes down:
     - requests for secret files, AI-tool settings, code history, cloud keys,
       debug pages, other site systems, backups and deploy settings
     - many missing pages from one address in a minute (a word-list scan)
     - commands hidden inside a web address (injection)
     - odd request kinds (TRACE, PROPFIND ...)
     - known attack programs by the name they give themselves
     - robots pretending to be Google or Bing while hunting secret files
     - an address that went past the speed limit, and a daily spending
       limit that was reached (both were counted before but never written down)
     - successful sign-ins to The Watch and the partner door, with a note
       when the founder signs in from a device not seen before

2. It SHOWS ALL THE EVIDENCE in plain words, grouped into cases (one address,
   one stretch of time), each with: what happened, what it means, what
   InnerLight already did, and what (if anything) the founder should do, then
   every single event underneath with time, address, what was asked for and
   what that file is, the answer given, the program name, and its seal.

Safety outranks security: everything here runs after the answer is ready,
never delays or refuses anyone, and never runs the slow-down gate on crisis
paths. It records attacker metadata only, never a person's words.

Lawful defense only: nothing here ever touches another computer. The network
owner lookup reads public registration records (RDAP) only when the founder
presses the button.
"""

import gzip
import hashlib
import json
import os
import re
import threading
import time
import urllib.parse

# ---------------------------------------------------------------------------
# What each kind of request is, in plain words
# ---------------------------------------------------------------------------
FAMILIES = [
    # (key, plain name, regex on the lower-case path, what it is)
    ("ai-tools", "AI tool settings",
     r"/\.(claude|cursor|continue|codeium|windsurf|aider|codex|gemini|copilot|vscode)(/|$)|/mcp(-servers?)?(\.json)?$|/mcp/|/sse$|/v1/models|/\.?openai|/anthropic",
     "Settings files of AI coding tools. They often hold paid access keys. Robots hunt them to steal AI budgets."),
    ("secrets", "secret password files",
     r"/\.env|\.env(\.[a-z0-9_-]+)?$|secrets?\.(ya?ml|json|txt)$|credentials|/\.npmrc|/\.pypirc|/\.netrc|/\.pgpass|/\.htpasswd|/\.htaccess|/token\.json|/auth\.json|service[-_]account|google-credentials|/id_(rsa|dsa|ecdsa|ed25519)|/\.ssh/|appsettings|/config\.(php|json|ya?ml|inc)|/api/v1/api_key|/api_key|/apikey|/keys?\.json|/\.boto|/\.s3cfg|/\.git-credentials",
     "Files that, on a careless site, hold passwords and paid keys. InnerLight keeps none of these in its web folder."),
    ("code-history", "code history folders",
     r"/\.(git|svn|hg|bzr)(/|$)|/\.gitignore|/\.ds_store",
     "The hidden folder that records every change to a site's code. If it were open, someone could rebuild the code."),
    ("cloud-keys", "cloud account keys",
     r"/\.aws/|/\.docker/|/\.kube/|/latest/meta-data|/computemetadata|/metadata/v1|/\.gcloud|/\.azure",
     "Keys to cloud accounts (Amazon, Google, Docker). Stolen keys let someone run up bills or take over servers."),
    ("debug", "behind-the-scenes pages",
     r"/actuator|/server-info|/server-status|/debug|/phpinfo|/_profiler|/telescope|/@vite/|/__webpack|/trace\.axd|/elmah|/swagger|/api-docs|/graphql|/_debugbar|/\.well-known/security\.txt\.bak",
     "Pages some sites leave open by mistake that show their settings and inner workings."),
    ("deploy", "hosting and build settings",
     r"render\.ya?ml|vercel\.json|netlify\.toml|wrangler\.toml|railway\.json|firebase\.json|\.firebaserc|docker-compose|dockerfile|/\.github/|/\.circleci|/\.travis|\.gitlab-ci|/procfile|/package(-lock)?\.json|/composer\.(json|lock)|/requirements\.txt|/terraform|\.tfstate|/\.vercel|/\.netlify",
     "Files that describe how a site is built and hosted. They can reveal service names and sometimes keys."),
    ("backups", "backup and database copies",
     r"\.(sql|sql\.gz|bak|old|orig|swp|save|zip|tar|tar\.gz|tgz|7z|rar|dump|sqlite3?|db)$|/backup",
     "Copies of a site's database or files that some owners forget to remove."),
    ("other-systems", "sign-in pages of other kinds of websites",
     r"/wp-|/wordpress|xmlrpc\.php|/joomla|/drupal|/administrator|/typo3|/magento|\.php$|/cgi-bin|\.aspx?$|\.jsp$|/vendor/phpunit|/boaform|/hnap1|/goform|/setup\.cgi|/adminer|/myadmin|/pma/|/manager/html|/solr|/jenkins|/webdav|/owa/|/ecp/|/remote/login|/sslvpn|/geoserver|/console/login",
     "Sign-in pages and known weak spots of other kinds of websites (WordPress, database panels, home routers). InnerLight uses none of them, so there was nothing to find."),
    ("traversal", "attempts to climb out of the web folder",
     r"\.\./|%2e%2e|\.\.%2f|/etc/passwd|/proc/self|win\.ini|boot\.ini",
     "A trick that tries to reach files outside the public folder by adding ../ to the address."),
]
_FAMILY_RX = [(k, n, re.compile(rx), w) for k, n, rx, w in FAMILIES]
FAMILY_NAME = {k: n for k, n, _, _ in FAMILIES}
FAMILY_WHAT = {k: w for k, n, _, w in FAMILIES}

# Specific files the robots asked for most often, in plain words.
PATH_WORDS = {
    "/.env": "the main secret settings file (InnerLight's is a fake trap file with made-up keys)",
    "/.git/config": "the settings of the code history folder",
    "/.git/head": "the code history folder",
    "/.aws/credentials": "Amazon cloud account keys",
    "/.claude/.credentials.json": "an AI coding tool's sign-in key",
    "/.cursor/mcp.json": "an AI coding tool's connection settings",
    "/.continue/config.json": "an AI coding tool's settings",
    "/actuator/env": "a Java program's settings page",
    "/@vite/env": "a web build tool's settings",
    "/xmlrpc.php": "a WordPress page that lets someone run the site from afar",
    "/wp-config.php": "the WordPress password file",
    "/.npmrc": "a JavaScript package account key",
    "/.pypirc": "a Python package account key",
    "/.netrc": "saved sign-ins for other servers",
    "/.pgpass": "a database password file",
    "/.docker/config.json": "Docker account keys",
    "/render.yaml": "hosting settings (InnerLight's host is Render)",
    "/docker-compose.yml": "server setup file",
}

_INJECTION = re.compile(
    r"(<\s*script|javascript:|onerror\s*=|onload\s*=|union(\s|\+)+(all(\s|\+)+)?select|"
    r"'\s*or\s*'?1'?\s*=\s*'?1|\bor\b\s+1\s*=\s*1|sleep\(\s*\d|benchmark\(|waitfor\s+delay|"
    r"\$\{jndi:|\{\{\s*\d+\s*\*\s*\d+\s*\}\}|;\s*(cat|ls|id|wget|curl|uname|whoami)\b|"
    r"\|\s*(cat|id|whoami)\b|`(id|whoami)`|base64_decode|eval\(|/etc/passwd|cmd\.exe|/bin/(ba)?sh)",
    re.I)

_ODD_METHODS = {"TRACE", "TRACK", "PROPFIND", "PROPPATCH", "MKCOL", "COPY", "MOVE", "LOCK",
                "UNLOCK", "CONNECT", "DEBUG", "SEARCH"}

_ATTACK_TOOLS = re.compile(
    r"(sqlmap|nikto|nuclei|wpscan|gobuster|dirbuster|dirb/|ffuf|feroxbuster|acunetix|nessus|openvas|"
    r"masscan|zgrab|l9scan|l9explore|leakix|jaeles|whatweb|netsparker|appscan|arachni|w3af|"
    r"hydra|medusa|commix|xsstrike|dalfox|katana|httpx|interactsh)", re.I)
_CRAWLER_CLAIM = re.compile(r"(googlebot|bingbot|applebot|duckduckbot|yandexbot|baiduspider|"
                            r"facebookexternalhit|gptbot|claudebot|perplexitybot)", re.I)
_CRAWLER_HOSTS = {
    "googlebot": (".googlebot.com", ".google.com", ".googleusercontent.com"),
    "bingbot": (".search.msn.com",),
    "applebot": (".applebot.apple.com",),
    "duckduckbot": (".duckduckgo.com",),
    "yandexbot": (".yandex.ru", ".yandex.net", ".yandex.com"),
    "baiduspider": (".baidu.com", ".baidu.jp"),
}
# A cut-off desktop name used by the "Gecko" scanner family (tin.computer
# research, 2026): a real browser always continues after AppleWebKit/537.36.
_CUTOFF_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# Paths InnerLight answers for real. A 404 under these is a person or the
# site itself, not a robot, so it is never written down as an attack.
_OWN_PREFIXES = ("/api/checkin", "/api/connect", "/handoff", "/api/chat", "/api/voice",
                 "/static/", "/music/", "/audio/", "/scenes/", "/favicon", "/apple-touch",
                 "/robots.txt", "/sitemap.xml", "/manifest.json", "/sw.js", "/service-worker.js")


def classify_path(path):
    """Return (family_key, plain words) for a path robots hunt, or (None, '')."""
    p = (path or "").lower()
    try:
        pd = urllib.parse.unquote(p)
    except Exception:  # noqa: BLE001
        pd = p
    for key, _name, rx, _w in _FAMILY_RX:
        if rx.search(p) or rx.search(pd):
            return key, PATH_WORDS.get(pd, "")
    return None, ""


def path_words(path):
    p = (path or "").lower()
    if p in PATH_WORDS:
        return PATH_WORDS[p]
    fam, _ = classify_path(p)
    if fam:
        return FAMILY_NAME[fam]
    return ""


# ---------------------------------------------------------------------------
# Severity, titles and steps for each kind of event
# ---------------------------------------------------------------------------
ACT, LOOK, REC = 3, 2, 1
LEVEL_WORDS = {ACT: "Act now", LOOK: "Look today", REC: "For your records"}


def base_kind(reason):
    r = str(reason or "")
    if r == "probe:many-missing":
        return r
    for pre in ("honeypot:", "honeytoken-replay", "probe:", "rate-limit:", "budget-cap:", "team-sign-in"):
        if r.startswith(pre):
            return pre.rstrip(":")
    return r


def event_level(e):
    k = base_kind(e.get("reason"))
    if k == "budget-cap":
        return ACT
    if k in ("honeytoken-replay", "attack:injection"):
        return LOOK
    if k == "admin-login-ok" and "new-device" in str(e.get("note", "")):
        return LOOK
    return REC


# New lessons for the "defenses explained" list (merged into SECURITY_KB).
NEW_KB = {
    "probe": {
        "name": "Hidden-file hunt",
        "what": "A robot asked for a file that only exists on carelessly built sites: secret password files, AI tool settings, code history, cloud keys, backups or hosting settings. InnerLight has none of these in its public folder, so the robot got 'not found'.",
        "attacker_goal": "Find a forgotten file with real passwords or paid keys, then use them within minutes.",
        "why_up": "Writing these down shows who is hunting, what they want, and when a new kind of hunt starts (for example the 2026 wave hunting AI tool settings).",
        "harm_prevented": "Stolen keys, a drained AI budget, or a copied codebase.",
        "our_response": "The robot gets 'not found'. Each request is written down with its seal and counts against the address, so the address is slowed and then locked out of the sign-in pages and trap pages.",
    },
    "probe:many-missing": {
        "name": "Word-list scan",
        "what": "One address asked for many pages that do not exist, very fast. People do not do this; programs that try a long list of guesses do.",
        "attacker_goal": "Map the site to find a forgotten way in.",
        "why_up": "Security research (MITRE ATT&CK T1595.003) names this pattern: many requests from one source in a short time.",
        "harm_prevented": "Finding a weak spot before we do.",
        "our_response": "Written down with a count and a sample of what it asked for.",
    },
    "attack:injection": {
        "name": "Commands hidden in a web address",
        "what": "A request carried computer commands or code inside the web address, hoping the site would run them (SQL injection, script injection, command injection).",
        "attacker_goal": "Make the site run the attacker's command: read the database, show a fake page, or take over the server.",
        "why_up": "InnerLight never runs text from a web address as a command, but each try is evidence of intent.",
        "harm_prevented": "Data theft or takeover.",
        "our_response": "Refused by how the site is built. Written down with the part of the address that held the command.",
    },
    "odd-method": {
        "name": "Unusual request kind",
        "what": "A request used a kind of request that browsers never send (for example TRACE or PROPFIND).",
        "attacker_goal": "Test for old server weak spots.",
        "why_up": "A browser never does this, so it marks a program.",
        "harm_prevented": "Old weak-spot tricks.",
        "our_response": "Refused. Written down.",
    },
    "scanner-tool": {
        "name": "Known attack program",
        "what": "The request named itself as a known attack or scanning program (for example sqlmap, nuclei or LeakIX).",
        "attacker_goal": "Automated searching for weak spots.",
        "why_up": "The program announced itself; worth keeping as evidence.",
        "harm_prevented": "Finding a weak spot.",
        "our_response": "Written down (at most once every 10 minutes per address).",
    },
    "rate-limit": {
        "name": "Speed limit reached",
        "what": "One address sent requests faster than any person could on a part of InnerLight that costs money.",
        "attacker_goal": "Run up InnerLight's bills, or a runaway program.",
        "why_up": "Speed limits keep one address from using up what real people need.",
        "harm_prevented": "A drained budget.",
        "our_response": "The extra requests get a gentle 'very busy' answer that still shows 988. Written down at most once a minute per address.",
    },
    "budget-cap": {
        "name": "Daily spending limit reached",
        "what": "Today's ceiling for a paid service was reached. Nothing more is spent today.",
        "attacker_goal": "If it was an attack: drain the budget so InnerLight stops working.",
        "why_up": "The ceiling means nothing can spend past it, attack or not.",
        "harm_prevented": "A surprise bill.",
        "our_response": "Until the day turns over (4 PM Pacific), this feature answers 'very busy, call or text 988'.",
    },
    "admin-login-ok": {
        "name": "Sign-in to The Watch",
        "what": "Someone signed in to The Watch with the founder password.",
        "attacker_goal": "(Normally this is you.)",
        "why_up": "Security guidance (OWASP 2025) says to write down good sign-ins too, so a stolen password shows up.",
        "harm_prevented": "An unnoticed stranger inside The Watch.",
        "our_response": "Written down. A device not seen before is marked so you can say 'this was me'.",
    },
    "team-sign-in": {
        "name": "Team access link used",
        "what": "Someone opened a team access link you made.",
        "attacker_goal": "(Normally this is the person you gave it to.)",
        "why_up": "You can see when each link was used and from where.",
        "harm_prevented": "A shared link being used by someone else without you knowing.",
        "our_response": "Written down.",
    },
    "partner-login-ok": {
        "name": "Partner sign-in",
        "what": "A partner organization signed in to its page.",
        "attacker_goal": "(Normally this is the partner.)",
        "why_up": "Good sign-ins are written down too.",
        "harm_prevented": "An unnoticed stranger at the partner sign-in.",
        "our_response": "Written down.",
    },
}

# The room's own plain-words version of each defense (Dec 17, 2026). The main
# SECURITY_KB stays as it is for the rest of the site; the room shows these.
PLAIN_KB = {
    "honeypot:wordpress": {
        "name": "Fake WordPress sign-in page",
        "what": "A fake sign-in page at /wp-login.php and /wp-admin. InnerLight is not built on WordPress, and nothing on the site links there. Only break-in robots go there.",
        "attacker_goal": "Robots look for WordPress sites all over the internet and try stolen or guessed passwords, so they can take the site over and use it to send spam or harmful programs.",
        "why_up": "A real visitor can never find this page, so anyone who opens it shows they are looking for a way to break in. They are caught before they reach anything real.",
        "harm_prevented": "Someone taking over a crisis website, changing what it says, or using InnerLight's name to harm people.",
        "our_response": "The address is marked as hostile. Each later request from it is made slower. If it keeps going, it is locked out for up to 15 minutes. One sealed record is written for a lawyer or the police.",
    },
    "honeypot:dotenv": {
        "name": "Fake secret settings file",
        "what": "A fake file at /.env that looks like the site's secret passwords and keys were left out by mistake. Every value in it is made up.",
        "attacker_goal": "Robots look for this file more than anything else, because a real one holds passwords and paid keys they can steal and use within minutes.",
        "why_up": "Anyone who downloads it shows they meant harm. They also carry away a made-up key that is marked. If that key is ever used, it proves they took it from this trap.",
        "harm_prevented": "Real passwords being stolen, someone else running up InnerLight's AI bill, and details about the servers getting out.",
        "our_response": "The address is marked, slowed, locked out if it keeps going, and a sealed record is written. The marked key is watched in case it ever comes back.",
    },
    "honeypot:phpmyadmin": {
        "name": "Fake database page",
        "what": "A fake page that looks like a tool for running a database. InnerLight has no such page. Only robots looking for unprotected databases ask for it.",
        "attacker_goal": "An open database page gives someone everything a site stores. They copy it, hold it for ransom, or sell it.",
        "why_up": "Only someone trying to break in would ever open it. It catches them and keeps them away from where the real data lives.",
        "harm_prevented": "Someone trying to reach stored data. InnerLight also locks code-protected conversations, so even a stolen copy cannot be read without each person's own code.",
        "our_response": "The address is marked, slowed, locked out if it keeps going, and a sealed record is written.",
    },
    "honeypot:api-keys": {
        "name": "Fake keys page",
        "what": "A fake page at /api/keys that hands out made-up keys, each one marked.",
        "attacker_goal": "Steal working keys to use InnerLight's paid AI time or pretend to be InnerLight.",
        "why_up": "No real visitor or program ever asks for it, and the marked keys show who took them.",
        "harm_prevented": "Someone quietly using up the money that keeps InnerLight free for people in crisis.",
        "our_response": "The address is marked, slowed, locked out if it keeps going, and a sealed record is written. The marked keys are watched.",
    },
    "honeytoken-replay": {
        "name": "A stolen fake key was used",
        "what": "One of the marked, made-up keys from the trap pages came back in a request. Only someone who took it from a trap page could have it, so this is proof, not a guess.",
        "attacker_goal": "Use what they thought was a real stolen key to reach paid services or the founder's controls.",
        "why_up": "Having the key at all proves where it came from, so the request works like a signed admission.",
        "harm_prevented": "A break-in with a stolen key, caught the first time it is tried, with a record a prosecutor can follow.",
        "our_response": "The address is locked out at once, with no warnings first, and an urgent sealed record is written.",
    },
    "admin-login-fail": {
        "name": "Wrong password at The Watch sign-in",
        "what": "Someone typed a wrong password at The Watch's sign-in.",
        "attacker_goal": "Guess the founder password over and over until one works, to get into The Watch.",
        "why_up": "Each wrong try makes the next one slower, and after 5 the address is locked out for a while. Guessing becomes too slow to work.",
        "harm_prevented": "A stranger getting into The Watch and its controls.",
        "our_response": "The try is written down, the address is slowed, it is locked out after 5 wrong tries, and a sealed record is written. If it was you mistyping, signing in correctly clears it, and the lockout ends on its own.",
    },
    "partner-login-fail": {
        "name": "Wrong password at the partner sign-in",
        "what": "Someone typed a wrong name or code at the sign-in for partner providers.",
        "attacker_goal": "Pretend to be an approved provider to see what only approved providers can see.",
        "why_up": "It works the same way as The Watch sign-in: each wrong try is slower, and repeated tries are locked out.",
        "harm_prevented": "A stranger posing as a provider inside the space meant only for checked, real people.",
        "our_response": "The try is written down, the address is slowed, it is locked out if it keeps going, and a sealed record is written.",
    },
    "lockout-hit": {
        "name": "A locked-out address tried again",
        "what": "An address that is already locked out kept trying during its lockout.",
        "attacker_goal": "Keep trying automatically in case the lockout ended.",
        "why_up": "It shows the lockout is holding back the pressure instead of letting it through.",
        "harm_prevented": "Nonstop guessing at the sign-in pages and trap pages.",
        "our_response": "It gets a short busy answer that costs the server nothing, and the lockout keeps running. Each try is counted here.",
    },
    "legal-ledger": {
        "name": "The sealed evidence records",
        "what": "Every record in this room is saved with a seal, like a fingerprint, and each record also holds the fingerprint of the one before it. If anyone changes or removes a record, the fingerprints stop matching from that point on.",
        "attacker_goal": "People who attack websites count on the records being too messy to hold up in court.",
        "why_up": "The seals let a lawyer and a court check that nothing was changed after it was written. That is what turns records into evidence.",
        "harm_prevented": "Losing a case before it starts. Sealed records keep open the path to a lawsuit under federal and California computer-crime laws, a report to the FBI's internet crime center, and a court order that makes a network owner name who used an address.",
        "our_response": "One tap makes the lawyer package: the seal check, a page for each address with who owns its network, the laws that apply, and a letter asking the network owner to keep its records.",
    },
    "rate-limit": {
        "name": "Speed limit on paid features",
        "what": "One address asked too many times in a minute or an hour for something that costs money, like AI replies, voice, or saving.",
        "attacker_goal": "Flood the site with requests to use up the AI budget, or a broken program stuck repeating itself.",
        "why_up": "Each address has a limit, and the whole site has a daily spending limit, so even a large flood cannot spend past the day's limit.",
        "harm_prevented": "The money running out, which would take InnerLight away from real people in the middle of a crisis.",
        "our_response": "The request gets a gentle 'very busy' answer that still shows 988. Real people are never blocked on crisis pages, because the limits there are far above how fast a person can type.",
    },
}

GLOSSARY = [
    ("Address (IP address)", "A number that shows which internet connection a request came from, like a return address on an envelope. Many people can share one, and it can be hidden behind a rented server."),
    ("Robot (scanner)", "A program, not a person, that visits thousands of sites a minute looking for mistakes."),
    ("Trap page (honeypot)", "A fake page no real visitor can find. Anyone who opens it shows they are looking for a way to break in."),
    ("Fake key (honeytoken)", "A made-up key placed inside the trap pages. If it ever comes back, it proves the sender took it from a trap page."),
    ("Not found (404)", "The answer a site gives when a file does not exist. The robots asking for secret files here got this answer."),
    ("Program name (user agent)", "The name a program gives itself, like Chrome on an iPhone. It can be faked."),
    ("Seal (hash chain)", "Each record carries a fingerprint of the record before it. Change or delete one line and every seal after it breaks, which proves the records were not edited."),
    ("Network owner", "The company that owns the address, from public internet registration records."),
    ("Speed limit (rate limit)", "The most requests one address may send in a minute or an hour."),
    ("Injection", "Hiding computer commands inside a web address or form, hoping the site will run them."),
    ("Warning count and lockout", "Each hostile request counts against the address. After five, that address is turned away from the sign-in pages and trap pages for up to 15 minutes. Crisis pages are never affected."),
]


# ---------------------------------------------------------------------------
# Reading the evidence file quickly
# ---------------------------------------------------------------------------
def _tail_lines(path, max_bytes=12 * 1024 * 1024):
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            f.readline()          # drop the partial first line
        data = f.read()
    return data.decode("utf-8", "ignore").splitlines()


def _parse_ts(ts):
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
    except Exception:  # noqa: BLE001
        return 0.0


def register_watch_security(app, G):
    from flask import jsonify, request, session, Response

    data_dir = G.get("_DATA_DIR", "/tmp")
    LOG_FILE = G["_SECURITY_LOG_FILE"]
    LOG_LOCK = G["_SECURITY_LOG_LOCK"]
    sec_log = lambda *a, **k: G["_security_log"](*a, **k)   # noqa: E731
    REVIEW_FILE = os.path.join(data_dir, "innerlight_security_reviews.json")
    DEVICE_FILE = os.path.join(data_dir, "innerlight_security_devices.json")
    SETTINGS_FILE = os.path.join(data_dir, "innerlight_security_settings.json")
    PAGE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "watch_security_page.html"),
                encoding="utf-8").read()
    FLOCK = threading.Lock()
    MEM = {"ip_min": {}, "ip_404": {}, "throttle": {}, "fails": [], "pushed": {}}
    MEM_LOCK = threading.Lock()
    CACHE = {"key": None, "events": []}

    try:
        G["SECURITY_KB"].update(NEW_KB)
    except Exception:  # noqa: BLE001
        pass

    def _watch():
        return G["_has_watch_access"]()

    def _admin():
        return G["_has_admin_access"]()

    def _founder():
        return bool(session.get("founder_ok"))

    def _jload(path, default):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:  # noqa: BLE001
            return default

    def _jsave(path, obj):
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False)
            os.replace(tmp, path)
        except Exception as e:  # noqa: BLE001
            print("[watch-security] save failed:", str(e)[:120])

    # -------------------------------------------------- volume control
    def _room_for(ip, now):
        """At most 120 records a minute per address, so a flood cannot fill
        the disk. Returns (ok, skipped_since_last)."""
        with MEM_LOCK:
            m = MEM["ip_min"]
            b = m.get(ip)
            if not b or now - b[0] > 60:
                skipped = b[2] if b else 0
                m[ip] = [now, 1, 0]
                if len(m) > 20000:
                    for k in list(m.keys())[:5000]:
                        m.pop(k, None)
                return True, skipped
            if b[1] >= 120:
                b[2] += 1
                return False, 0
            b[1] += 1
            return True, 0

    def _once(key, every):
        now = time.time()
        with MEM_LOCK:
            t = MEM["throttle"]
            if now - t.get(key, 0) < every:
                return False
            t[key] = now
            if len(t) > 20000:
                for k in list(t.keys())[:5000]:
                    t.pop(k, None)
            return True

    def _strike(reason, note, fields):
        """Same strike as the existing shield (slows and then locks the address
        out at the sign-in doors and decoys only), with a fuller record."""
        try:
            G["_flag_hostile"](reason, extra=note, fields=fields, count_abuse=False)
        except TypeError:
            sec_log(reason, extra=note)

    # -------------------------------------------------- phone alert (off unless he turns it on)
    def _alert(kind, text):
        st = _jload(SETTINGS_FILE, {})
        if not st.get("push_act_now"):
            return
        now = time.time()
        with MEM_LOCK:
            if now - MEM["pushed"].get(kind, 0) < 3600:
                return
            MEM["pushed"][kind] = now

        def go():
            try:
                tok, user = os.environ.get("PUSHOVER_APP_TOKEN"), os.environ.get("PUSHOVER_USER_KEY")
                if not (tok and user):
                    return
                import urllib.request
                base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
                data = {"token": tok, "user": user, "title": "InnerLight security", "message": text, "priority": "1"}
                if base.startswith("https://"):
                    data["url"] = base + "/watch/security"
                req = urllib.request.Request("https://api.pushover.net/1/messages.json",
                                             data=urllib.parse.urlencode(data).encode(), method="POST")
                with urllib.request.urlopen(req, timeout=15) as r:
                    r.read(2048)
            except Exception as e:  # noqa: BLE001
                print("[watch-security] phone alert failed:", str(e)[:120])
        threading.Thread(target=go, daemon=True).start()

    # -------------------------------------------------- the new eyes
    @app.after_request
    def _ws_watch(resp):
        # Fail open: nothing here may ever change or delay an answer.
        try:
            _ws_watch_inner(resp)
        except Exception:  # noqa: BLE001
            pass
        return resp

    def _ws_watch_inner(resp):
        if G.get("_is_test_req") and G["_is_test_req"]():
            return
        path = request.path or "/"
        status = int(resp.status_code)
        method = request.method or "GET"
        if path in ("/.env", "/wp-login.php", "/wp-admin", "/admin.php", "/phpmyadmin",
                    "/phpmyadmin/index.php", "/api/keys", "/api/v1/keys"):
            return   # the decoys already wrote their own record
        ua = request.headers.get("User-Agent", "")
        qs = (request.query_string or b"").decode("latin-1", "ignore")
        ip = G["_client_ip"]()
        now = time.time()
        tags = []
        claim = _CRAWLER_CLAIM.search(ua)
        if ua.strip() == _CUTOFF_UA:
            tags.append("cut-off program name used by a known scanner family")
        if _ATTACK_TOOLS.search(ua):
            tags.append("names itself as an attack program")
        if not claim and not request.headers.get("Accept-Language") and ua.startswith("Mozilla/"):
            tags.append("claims to be a browser but sends no language (browsers always do)")

        events = []   # (reason, note, fields, strike)
        fam = None
        if status in (404, 405) and not path.startswith(_OWN_PREFIXES):
            fam, words = classify_path(path)
            if fam:
                if claim:
                    tags.append("claims to be %s, but real search engines do not hunt secret files" % claim.group(1))
                events.append(("probe:" + fam, words or FAMILY_NAME[fam], {}, True))
            else:
                with MEM_LOCK:
                    q = MEM["ip_404"].setdefault(ip, [])
                    q.append((now, path[:120]))
                    while q and now - q[0][0] > 60:
                        q.pop(0)
                    hit = len(q) >= 25
                    sample = ", ".join(p for _, p in q[-6:])
                    count = len(q)
                    if hit:
                        MEM["ip_404"][ip] = []
                    if len(MEM["ip_404"]) > 20000:
                        for k in list(MEM["ip_404"].keys())[:5000]:
                            MEM["ip_404"].pop(k, None)
                if hit:
                    events.append(("probe:many-missing", "%d missing pages in one minute, last ones: %s" % (count, sample), {}, True))
        blob = path + "?" + qs
        try:
            blob_d = urllib.parse.unquote_plus(blob)
        except Exception:  # noqa: BLE001
            blob_d = blob
        m = _INJECTION.search(blob_d) or _INJECTION.search(blob)
        if m and not path.startswith(("/api/checkin", "/api/chat", "/handoff")):
            events.append(("attack:injection", "held: " + blob_d[max(0, m.start() - 40):m.end() + 40][:200], {"query": qs[:300]}, False))
        if method.upper() in _ODD_METHODS:
            events.append(("odd-method", method.upper() + " request", {}, False))
        if not events and _ATTACK_TOOLS.search(ua) and _once("tool|" + ip, 600):
            events.append(("scanner-tool", "program name: " + ua[:120], {}, False))
        if not events:
            return
        ok, skipped = _room_for(ip, now)
        if not ok:
            return
        for reason, note, fields, strike in events:
            f = dict(fields)
            f["status"] = status
            if tags:
                f["tags"] = tags[:5]
            if skipped:
                f["skipped_before"] = skipped
                skipped = 0
            if strike:
                _strike(reason, note, f)
            else:
                sec_log(reason, extra=note, fields=f)

    # -------------------------------------------------- speed limits and spending limits
    orig_rate_ok = G.get("_rate_ok")
    if callable(orig_rate_ok):
        def _rate_ok(scope, limit, window_sec):
            ok = orig_rate_ok(scope, limit, window_sec)
            if not ok:
                try:
                    ip = G["_client_ip"]()
                    if _once("rl|%s|%s" % (scope, ip), 60):
                        sec_log("rate-limit:" + str(scope)[:40],
                                extra="limit %s per %s seconds" % (limit, window_sec),
                                fields={"status": 429})
                except Exception:  # noqa: BLE001
                    pass
            return ok
        _rate_ok.__wrapped__ = orig_rate_ok
        G["_rate_ok"] = _rate_ok

    orig_budget_ok = G.get("_budget_ok")
    if callable(orig_budget_ok):
        def _budget_ok(kind):
            ok = orig_budget_ok(kind)
            if not ok:
                try:
                    if _once("bc|%s|%s" % (kind, time.strftime("%Y-%m-%d")), 86400):
                        sec_log("budget-cap:" + str(kind)[:30], extra="daily limit reached", fields={"status": 429})
                        _alert("budget-" + str(kind), "Today's spending limit for %s was reached. Open The Watch security room." % kind)
                except Exception:  # noqa: BLE001
                    pass
            return ok
        _budget_ok.__wrapped__ = orig_budget_ok
        G["_budget_ok"] = _budget_ok

    # -------------------------------------------------- sign-ins
    def _device_is_new():
        """True when the founder signs in from a device not seen before.
        A device here is the program name with its version numbers removed, so
        a phone update does not count as a new device. The first sign-in after
        this goes live is learned quietly."""
        ua = re.sub(r"[\d_.]+", "", request.headers.get("User-Agent", ""))[:200]
        fp = hashlib.sha256(ua.encode("utf-8")).hexdigest()[:20]
        with FLOCK:
            d = _jload(DEVICE_FILE, None)
            first = d is None
            d = d or {"devices": {}}
            new = fp not in d["devices"]
            d["devices"][fp] = {"last": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                "first": d["devices"].get(fp, {}).get("first") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            _jsave(DEVICE_FILE, d)
        return new and not first

    G["_security_device_new"] = _device_is_new

    def _note_admin_fail():
        now = time.time()
        with MEM_LOCK:
            MEM["fails"] = [t for t in MEM["fails"] if now - t < 3600] + [now]
            n = len(MEM["fails"])
        if n == 5:
            _alert("pw-guess", "5 wrong passwords at The Watch sign-in in the last hour. Open The Watch security room.")
    G["_security_admin_fail"] = _note_admin_fail

    # -------------------------------------------------- building cases
    def _events():
        try:
            st = os.stat(LOG_FILE)
            key = (st.st_mtime, st.st_size)
        except OSError:
            return []
        if CACHE["key"] == key:
            return CACHE["events"]
        with LOG_LOCK:
            lines = _tail_lines(LOG_FILE)
        out = []
        for ln in lines:
            try:
                r = json.loads(ln)
            except Exception:  # noqa: BLE001
                continue
            r["_t"] = _parse_ts(r.get("ts"))
            out.append(r)
        CACHE["key"], CACHE["events"] = key, out
        return out

    CHAIN = {"key": None, "v": None}

    def _chain():
        try:
            st = os.stat(LOG_FILE)
            key = (st.st_mtime, st.st_size)
        except OSError:
            return {"intact": None, "checked": 0, "break_at": None}
        if CHAIN["key"] == key:
            return CHAIN["v"]
        try:
            with LOG_LOCK:
                lines = _tail_lines(LOG_FILE, 30 * 1024 * 1024)
            ok, brk = G["_sec_chain_verify"](lines)
            v = {"intact": bool(ok), "checked": len(lines), "break_at": brk}
            if not ok and G.get("_sec_chain_detail"):
                v.update(G["_sec_chain_detail"](lines))
        except Exception:  # noqa: BLE001
            v = {"intact": None, "checked": 0, "break_at": None}
        CHAIN["key"], CHAIN["v"] = key, v
        return v

    def _got_in(k, level):
        """One plain answer to the first thing a person asks: did anyone get in?"""
        if k == "admin-login-ok":
            if level >= LOOK:
                return "Yes, someone signed in to The Watch with your password. If it was you on a new phone or browser, everything is fine."
            return "Yes, this was a normal sign-in to The Watch."
        if k in ("partner-login-ok", "team-sign-in"):
            return "Yes, with a partner code or team link you made. That is expected."
        if k == "budget-cap":
            return "No one broke in. This is InnerLight's own daily spending limit doing its job."
        if k == "rate-limit":
            return "No. The extra requests were turned away and nothing extra was spent."
        if k == "honeytoken-replay":
            return "No. The key it used is fake and opens nothing."
        if k == "attack:injection":
            return "No. InnerLight never runs commands hidden in a web address."
        if k in ("admin-login-guess", "admin-login-fail"):
            return "No. A wrong password does not let anyone in."
        if k == "partner-login-fail":
            return "No. A wrong code does not let anyone in."
        if k == "honeypot":
            return "No. It only got fake files made for programs like it."
        return "No. Nothing was found and nothing was taken."

    def _case_text(c):
        k = c["main"]
        n = c["count"]
        fams = c["families"]
        if k == "budget-cap":
            return ("Today's spending limit was reached",
                    "A paid part of InnerLight reached its daily ceiling. Nothing more will be spent today, and people who use that part get a gentle 'very busy, call or text 988' answer until the day turns over at 4 PM Pacific.",
                    "Stopped all further spending for today and wrote down when it happened.",
                    "Open the evidence in this case to see whether one address caused it. If it was one address, nothing else to do: the ceiling held. If it was many real people, InnerLight is growing and the ceiling may need raising (ask me).")
        if k == "admin-login-guess":
            return ("%d wrong passwords at The Watch sign-in" % n,
                    "Someone typed 5 or more wrong passwords at your sign-in within an hour. If it was not you mistyping, someone is guessing your password.",
                    "Each wrong try slowed the address down, and after 5 it was locked out for up to 15 minutes.",
                    "If this was not you: change ADMIN_KEY in Render to a new long password (Render dashboard > your InnerLight service > Environment > ADMIN_KEY > Save). The site restarts on its own in about a minute.")
        if k == "honeytoken-replay":
            return ("Someone used the fake key from a trap page",
                    "The made-up key planted in a trap page came back. This proves the sender took it from a trap page and tried to use it.",
                    "Locked the address out at once. The key is fake, so it opened nothing.",
                    "Nothing on the site needs changing. If you want to report it, press the pink Lawyer package button at the top of this case.")
        if k == "attack:injection":
            return ("Someone hid commands inside a web address (%d time%s)" % (n, "" if n == 1 else "s"),
                    "The address carried computer commands, hoping the site would run them. InnerLight never runs text from a web address.",
                    "Answered normally without running anything, and wrote down the exact part that held the command.",
                    "Nothing to change. Keep it for your records. If it keeps coming from the same network, press the pink Lawyer package button at the top of this case.")
        if k == "admin-login-ok":
            if c["level"] >= LOOK:
                return ("A sign-in to The Watch from a device not seen before",
                        "Someone signed in with your founder password from a phone or computer The Watch has not seen before.",
                        "Wrote it down with the address and device name.",
                        "If this was you (a new phone or browser), press 'This was me'. If it was not you, change ADMIN_KEY in Render now (Render dashboard > InnerLight service > Environment > ADMIN_KEY).")
            return ("You signed in to The Watch",
                    "A sign-in with your founder password from a device seen before.",
                    "Wrote it down.", "Nothing.")
        if k == "admin-login-fail":
            return ("%d wrong password%s at The Watch sign-in" % (n, "" if n == 1 else "s"),
                    "A wrong password was typed at your sign-in.",
                    "Each wrong try slows that address down; after 5 it is locked out for up to 15 minutes.",
                    "Nothing, if it was you mistyping.")
        if k == "partner-login-fail":
            return ("%d wrong code%s at the partner sign-in" % (n, "" if n == 1 else "s"),
                    "Someone typed a wrong organization name or code at the partner sign-in.",
                    "Each wrong try slows that address down; after 5 it is locked out for up to 15 minutes.",
                    "Nothing, unless a partner tells you they cannot get in.")
        if k in ("partner-login-ok", "team-sign-in"):
            return ("A %s signed in" % ("partner" if k == "partner-login-ok" else "team member"),
                    "Someone used a partner code or a team access link you made.",
                    "Wrote it down.", "Nothing, if you expected it.")
        if k == "rate-limit":
            return ("One address went past the speed limit",
                    "It sent requests faster than a person can on a part of InnerLight that costs money.",
                    "The extra requests got a gentle 'very busy' answer that still shows 988. Nothing extra was spent.",
                    "Nothing. The limit held.")
        if k == "probe:many-missing" and not c["families"]:
            m = re.match(r"(\d+)", str(c.get("note", "")))
            many = int(m.group(1)) if m else 25
            return ("A robot tried %d made-up page names in one minute" % many,
                    "A computer program guessed page names from a long list, trying to find a page that was left open by mistake. People do not do this; programs do. It found nothing.",
                    "InnerLight answered 'not found' each time, slowed the program down, blocked it after 5 tries, and saved the count and the last names it tried.",
                    "Nothing. It found nothing.")
        if k in ("probe", "probe:many-missing"):
            names = [FAMILY_NAME[f] for f in fams if f in FAMILY_NAME]
            what = ", ".join(names[:4]) or "pages that do not exist"
            return ("A scanning robot looked for %d hidden file%s in %s" % (n, "" if n == 1 else "s", c["span_words"]),
                    "A computer program, not a person, asked InnerLight for %s. Programs like this try thousands of websites a day, looking for files that owners left open by mistake. InnerLight does not have these files, so it found nothing." % what,
                    "InnerLight answered 'not found' each time, slowed the program down, blocked it after 5 tries, and saved a sealed record of every request.",
                    "Nothing. It was stopped.")
        if k == "honeypot":
            return ("A robot opened %d trap page%s" % (n, "" if n == 1 else "s"),
                    "InnerLight keeps a few fake pages that no real visitor can find. Only programs searching for weak spots open them. This program opened one and got only fake files.",
                    "InnerLight marked the address as hostile, slowed it down, and saved a sealed record. The fake files hold a made-up key; if that key is ever used, it proves who took it.",
                    "Nothing. It only got the fakes.")
        if k == "lockout-hit":
            return ("A locked-out address kept knocking (%d time%s)" % (n, "" if n == 1 else "s"),
                    "An address already locked out tried again during its lockout.",
                    "Gave the busy answer with no work spent.", "Nothing.")
        if k in ("odd-method", "scanner-tool"):
            return ("A known attack program visited" if k == "scanner-tool" else "Unusual request kinds",
                    "A program, not a person, tested the site.", "Refused and wrote it down.", "Nothing.")
        return (str(k), "", "Wrote it down.", "Nothing.")

    def _span_words(sec):
        sec = int(sec)
        if sec < 60:
            sec = max(sec, 1)
            return "%d second%s" % (sec, "" if sec == 1 else "s")
        if sec < 3600:
            return "%d minute%s" % (sec // 60, "" if sec // 60 == 1 else "s")
        return "%.1f hours" % (sec / 3600.0)

    def _build(range_sec):
        evs = _events()
        now = time.time()
        if range_sec:
            evs = [e for e in evs if e["_t"] >= now - range_sec]
        reviews = _jload(REVIEW_FILE, {})
        # group: one address, gaps under 30 minutes
        by_ip = {}
        for e in evs:
            by_ip.setdefault(e.get("ip", "?"), []).append(e)
        cases = []
        for ip, lst in by_ip.items():
            lst.sort(key=lambda x: x["_t"])
            cur = []
            for e in lst:
                if cur and e["_t"] - cur[-1]["_t"] > 1800:
                    cases.append(cur)
                    cur = []
                cur.append(e)
            if cur:
                cases.append(cur)
        # password guessing counts across addresses in a rolling hour
        fails = sorted(e["_t"] for e in evs if e.get("reason") == "admin-login-fail")
        guess_hours = set()
        for i, t in enumerate(fails):
            j = i
            while j < len(fails) and fails[j] - t <= 3600:
                j += 1
            if j - i >= 5:
                guess_hours.add(t)
        out = []
        for grp in cases:
            kinds = {}
            fams = []
            level = REC
            for e in grp:
                k = base_kind(e.get("reason"))
                kinds[k] = kinds.get(k, 0) + 1
                level = max(level, event_level(e))
                r = str(e.get("reason", ""))
                if r.startswith("probe:") and r[6:] in FAMILY_NAME and r[6:] not in fams:
                    fams.append(r[6:])
                e["words"] = path_words(e.get("path", ""))
                if e.get("reason") == "admin-login-fail" and any(abs(e["_t"] - t) <= 3600 for t in guess_hours):
                    level = max(level, ACT)
                    kinds["admin-login-guess"] = kinds.get("admin-login-guess", 0) + 1
            if kinds.get("partner-login-fail", 0) >= 3:
                level = max(level, LOOK)
            if kinds.get("rate-limit", 0) >= 20:
                level = max(level, LOOK)
            order = ["budget-cap", "admin-login-guess", "honeytoken-replay", "attack:injection", "admin-login-ok",
                     "partner-login-fail", "admin-login-fail", "probe", "probe:many-missing", "honeypot",
                     "rate-limit", "lockout-hit", "scanner-tool", "odd-method", "partner-login-ok", "team-sign-in"]
            main = next((k for k in order if kinds.get(k)), max(kinds, key=kinds.get))
            if main in ("probe", "probe:many-missing", "honeypot"):
                cnt = kinds.get("probe", 0) + kinds.get("honeypot", 0) + kinds.get("probe:many-missing", 0)
            elif main == "admin-login-guess":
                cnt = kinds.get("admin-login-fail", 0)
            else:
                cnt = kinds.get(main, 0)
            cid = hashlib.sha1((str(grp[0].get("ip")) + "|" + str(grp[0].get("ts"))).encode()).hexdigest()[:12]
            span = grp[-1]["_t"] - grp[0]["_t"]
            mm = [e for e in grp if e.get("reason") == "probe:many-missing"]
            c = {"note": (mm[-1].get("note", "") if mm else ""), "id": cid, "ip": grp[0].get("ip", "?"), "first": grp[0].get("ts"), "last": grp[-1].get("ts"),
                 "count": cnt, "total": len(grp), "kinds": kinds, "families": fams, "main": main,
                 "level": level, "span_words": _span_words(span)}
            title, means, did, todo = _case_text(c)
            got_in = _got_in(main, level)
            agents = {}
            tagset = []
            for e in grp:
                agents[e.get("ua", "")] = agents.get(e.get("ua", ""), 0) + 1
                for t in e.get("tags") or []:
                    if t not in tagset:
                        tagset.append(t)
            rv = reviews.get(cid)
            c.update({"title": title, "means": means, "did": did, "todo": todo, "got_in": got_in,
                      "level_words": LEVEL_WORDS[level], "reviewed": rv,
                      "agents": sorted(agents.items(), key=lambda x: -x[1])[:6],
                      "signs": tagset[:6],
                      "family_words": [{"name": FAMILY_NAME[f], "what": FAMILY_WHAT[f]} for f in fams],
                      "events": [{k: v for k, v in e.items() if k != "_t"} for e in grp[-400:]],
                      "events_cut": max(0, len(grp) - 400)})
            out.append(c)
        out.sort(key=lambda c: (-(c["level"] if not c["reviewed"] else 0), -_parse_ts(c["last"])))
        return out, evs

    def _checks(chain):
        def env_ok(name, minlen=1):
            v = os.environ.get(name, "")
            return len(v) >= minlen
        ak = os.environ.get("ADMIN_KEY", "")
        try:
            disk_ok = os.path.isdir(data_dir) and os.access(data_dir, os.W_OK) and data_dir.startswith("/var/data")
        except Exception:  # noqa: BLE001
            disk_ok = False
        ew = None
        try:
            ew = G.get("_early_warning_current") and G["_early_warning_current"]()
        except Exception:  # noqa: BLE001
            ew = None
        cf = bool(request.headers.get("CF-Connecting-IP"))
        rows = [
            ("Evidence seals unbroken", chain.get("intact") is True,
             "Checked %d records. Every seal matches." % chain.get("checked", 0) if chain.get("intact") else
             (("Every record's own seal matches, so no record was changed. In %d place%s two records were written at the same moment, so their links are out of order. That was a timing fault in how records were saved, and it is fixed." % (chain.get("order_count", 0), "" if chain.get("order_count", 0) == 1 else "s"))
              if (chain.get("intact") is False and chain.get("content_ok")) else
              ("A record's contents do not match its seal at record %s. Open the seal case to save an attorney package and tell The Watch what you know." % chain.get("break_at"))
              if chain.get("intact") is False else "No records yet.")),
            ("Evidence kept on the saved disk", disk_ok,
             "Records survive restarts." if disk_ok else "Records are on a temporary folder and would be lost on restart."),
            ("Founder password is long", len(ak) >= 16,
             "Your password is set and long enough (it is never shown here)." if len(ak) >= 16 else
             ("Your password is shorter than 16 characters. A longer one is much harder to guess: Render > InnerLight service > Environment > ADMIN_KEY." if ak else "ADMIN_KEY is not set, so The Watch cannot be signed in to.")),
            ("Sign-in keeper key set", env_ok("AHP_UNIFIED_SECRET", 16),
             "Sign-ins stay valid across restarts." if env_ok("AHP_UNIFIED_SECRET", 16) else "Not set: everyone is signed out whenever the site restarts. Not a danger, just a bother."),
            ("Encryption keys set", env_ok("AHP_DATA_SECRET") and env_ok("AHP_PEPPER"),
             "AHP's data secret and pepper are both in Render." if env_ok("AHP_DATA_SECRET") and env_ok("AHP_PEPPER") else "One of AHP_DATA_SECRET or AHP_PEPPER is missing."),
            ("Phone alerts can reach you", env_ok("PUSHOVER_APP_TOKEN") and env_ok("PUSHOVER_USER_KEY"),
             "Pushover is set up." if env_ok("PUSHOVER_APP_TOKEN") else "Pushover is not set up."),
            ("Reading true visitor addresses", cf,
             "Addresses come from the protected header the hosting network sets, so a robot cannot fake its address." if cf else
             "This request did not carry the protected address header, so addresses come from the older header that a robot can fake."),
            ("Early warning level", (ew or {}).get("level", 1) <= 2 if ew else True,
             ("Level %s, %s." % (ew.get("level"), ew.get("name", ""))) if ew else "Early warning is not reporting."),
        ]
        watching = [
            "7 trap pages and the fake-key alarm",
            "Hunts for secret files, AI tool settings, code history, cloud keys, backups and hosting settings",
            "Word-list scans (25+ missing pages a minute from one address)",
            "Commands hidden in web addresses",
            "Unusual request kinds and known attack programs",
            "Robots pretending to be Google or other search engines",
            "Wrong and right sign-ins at The Watch and the partner sign-in, and team links",
            "Speed limits and daily spending limits",
        ]
        ids = ["seal", "disk", "password", "keeper", "keys", "pushover", "address-header", "early-warning"]
        fixes = {
            "seal": "Open the seal case. It names the record, saves an attorney package, and lets you mark it as looked at.",
            "disk": "In Render: your InnerLight service > Disks > add a disk mounted at /var/data, then save.",
            "password": "In Render: your InnerLight service > Environment > ADMIN_KEY > Edit, type a password of 16 or more characters, Save changes. Render restarts the site, which takes about a minute. Sign in again with the new password, then press Check again.",
            "keeper": "In Render: your InnerLight service > Environment > Add Environment Variable. Name it AHP_UNIFIED_SECRET and give it a long random value of 32 or more characters, then Save changes.",
            "keys": "In Render: your InnerLight service > Environment. Check that both AHP_DATA_SECRET and AHP_PEPPER are there.",
            "pushover": "In Render: your InnerLight service > Environment. Add PUSHOVER_APP_TOKEN and PUSHOVER_USER_KEY from your Pushover account.",
            "address-header": "This one is set by the hosting network, not by you. If it stays red, tell The Watch and it will be looked at.",
            "early-warning": "Open the Early warning page from The Watch to see what raised the level.",
        }
        out = []
        for (n, o, l), cid in zip(rows, ids):
            out.append({"id": cid, "name": n, "ok": bool(o), "line": l, "fix": "" if o else fixes.get(cid, "")})
        return out, watching

    def _range():
        r = request.args.get("range", "7d")
        return {"24h": 86400, "7d": 7 * 86400, "30d": 30 * 86400, "all": 0}.get(r, 7 * 86400), r

    @app.route("/api/admin/security/room")
    def ws_room():
        if not _watch():
            return jsonify({"error": "auth"}), 403
        rs, rkey = _range()
        cases, evs = _build(rs)
        chain = _chain()
        checks, watching = _checks(chain)
        open_cases = [c for c in cases if not c["reviewed"]]
        act = sum(1 for c in open_cases if c["level"] == ACT)
        look = sum(1 for c in open_cases if c["level"] == LOOK)
        if chain.get("intact") is False:
            # a changed record is serious; records only written out of order are a timing fault to note,
            # and once the founder has looked at that note it stops asking for him
            chain = dict(chain)
            chain["id"] = hashlib.sha1(("chain|%s|%s" % (chain.get("break_ts"), chain.get("order_count"))).encode()).hexdigest()[:12]
            chain["reviewed"] = _jload(REVIEW_FILE, {}).get(chain["id"])
            if not chain["reviewed"]:
                if chain.get("content_ok"):
                    look += 1
                else:
                    act += 1
        with G["_HOSTILE_LOCK"]:
            now = time.time()
            locked_ips = [k for k, h in G["_HOSTILE"].items() if h.get("block_until", 0) > now]
            locked = len(locked_ips)
        robots = sum(1 for e in evs if str(e.get("reason", "")).startswith(("probe:", "honeypot:", "attack:", "odd-method", "scanner-tool", "lockout-hit", "honeytoken")))
        archives = []
        try:
            d = os.path.dirname(LOG_FILE)
            for fn in sorted(os.listdir(d)):
                if fn.startswith("innerlight_security-archive-") and fn.endswith(".jsonl.gz"):
                    archives.append({"name": fn, "size": os.path.getsize(os.path.join(d, fn))})
        except Exception:  # noqa: BLE001
            pass
        lite = request.args.get("lite") == "1"
        # activity over time, for the room's chart: hourly for a day, daily otherwise
        step = 3600 if rkey == "24h" else 86400
        nb = 24 if rkey == "24h" else (7 if rkey == "7d" else 30)
        end = int(time.time() // step + 1) * step
        start = end - nb * step
        hist = [0] * nb
        for e in evs:
            i = int((e["_t"] - start) // step)
            if 0 <= i < nb:
                hist[i] += 1
        return jsonify({
            "activity": {"start": start, "step": step, "counts": hist},
            "range": rkey,
            "act": act, "look": look,
            "level": ACT if act else (LOOK if look else REC),
            "counts": {"events": len(evs), "robots": robots, "addresses": len({e.get("ip") for e in evs}),
                       "locked_now": locked, "cases": len(cases),
                       "wrong_passwords": sum(1 for e in evs if e.get("reason") == "admin-login-fail")},
            "cases": [] if lite else cases[:300],
            "cases_cut": max(0, len(cases) - 300),
            "chain": chain, "checks": checks, "watching": watching,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "locked_ips": locked_ips[:500],
            "notes": {k[5:]: v[-5:] for k, v in _jload(REVIEW_FILE, {}).items() if k.startswith("note:") and isinstance(v, list)},
            "glossary": GLOSSARY, "kb": dict(G.get("SECURITY_KB", {}), **PLAIN_KB),
            "archives": archives,
            "can_change": _admin(), "is_founder": _founder(),
            "push_act_now": bool(_jload(SETTINGS_FILE, {}).get("push_act_now")),
            "pushover_ready": bool(os.environ.get("PUSHOVER_APP_TOKEN") and os.environ.get("PUSHOVER_USER_KEY")),
        })

    @app.route("/api/admin/security/review", methods=["POST"])
    def ws_review():
        if not _admin():
            return jsonify({"error": "auth"}), 403
        b = request.get_json(silent=True) or {}
        raw_id = str(b.get("id", ""))
        if re.fullmatch(r"check-[a-z-]{1,30}", raw_id):
            cid = raw_id
        elif not re.fullmatch(r"[a-f0-9]{1,40}", raw_id):
            return jsonify({"error": "id"}), 400
        else:
            cid = re.sub(r"[^a-f0-9]", "", raw_id)[:12]
        if not cid:
            return jsonify({"error": "id"}), 400
        note = " ".join(str(b.get("note", "")).split())[:1000]
        with FLOCK:
            d = _jload(REVIEW_FILE, {})
            if note:
                # "Tell The Watch": a dated note kept with the case, the seal note or the check
                lst = d.get("note:" + cid)
                lst = lst if isinstance(lst, list) else []
                entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                         "by": "founder" if _founder() else (session.get("admin_label") or "admin"), "text": note}
                lst.append(entry)
                d["note:" + cid] = lst[-50:]
                _jsave(REVIEW_FILE, d)
                return jsonify({"status": "ok", "note": entry})
            if b.get("undo"):
                d.pop(cid, None)
            else:
                d[cid] = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                          "by": "founder" if _founder() else (session.get("admin_label") or "admin"),
                          "was_me": bool(b.get("was_me"))}
            if len(d) > 5000:
                for k in sorted((k for k in d if not k.startswith("note:")), key=lambda k: d[k].get("at", ""))[:1000]:
                    d.pop(k, None)
            _jsave(REVIEW_FILE, d)
        return jsonify({"status": "ok"})

    @app.route("/api/admin/security/settings", methods=["POST"])
    def ws_settings():
        if not _founder():
            return jsonify({"error": "auth"}), 403
        b = request.get_json(silent=True) or {}
        with FLOCK:
            d = _jload(SETTINGS_FILE, {})
            if "push_act_now" in b:
                d["push_act_now"] = bool(b["push_act_now"])
            _jsave(SETTINGS_FILE, d)
        return jsonify({"status": "ok", "push_act_now": bool(d.get("push_act_now"))})

    LOOKUPS = {}

    @app.route("/api/admin/security/lookup")
    def ws_lookup():
        """Public records only: the name the address gives itself (reverse DNS,
        checked forward), and its network owner (RDAP). Read-only, lawful."""
        if not _watch():
            return jsonify({"error": "auth"}), 403
        ip = str(request.args.get("ip", ""))[:45]
        if not re.fullmatch(r"[0-9a-fA-F:.]{3,45}", ip):
            return jsonify({"error": "address"}), 400
        if ip in LOOKUPS and time.time() - LOOKUPS[ip]["at"] < 86400:
            return jsonify(LOOKUPS[ip]["v"])
        if not G["_rate_ok"]("sec-lookup", 40, 3600):
            return jsonify({"error": "busy", "message": "Too many lookups this hour. Try again later."}), 429
        name = G["_rdns"](ip)
        confirmed = False
        crawler = ""
        if name:
            try:
                import socket
                confirmed = ip in {a[4][0] for a in socket.getaddrinfo(name, None)}
            except Exception:  # noqa: BLE001
                confirmed = False
            for bot, ends in _CRAWLER_HOSTS.items():
                if name.lower().endswith(ends):
                    crawler = bot if confirmed else ""
        owner = G["_rdap_owner"](ip)
        v = {"ip": ip, "name": name, "name_confirmed": confirmed, "real_crawler": crawler,
             "network": owner.get("network", ""), "org": owner.get("org", ""),
             "looked_up": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        LOOKUPS[ip] = {"at": time.time(), "v": v}
        if len(LOOKUPS) > 2000:
            LOOKUPS.clear()
        return jsonify(v)

    @app.route("/api/admin/security/case.txt")
    def ws_case_text():
        if not _watch():
            return jsonify({"error": "auth"}), 403
        cid = re.sub(r"[^a-f0-9]", "", str(request.args.get("id", "")))[:12]
        cases, _ = _build(0)
        c = next((x for x in cases if x["id"] == cid), None)
        if not c:
            return Response("Case not found.", mimetype="text/plain"), 404
        lines = ["InnerLight security case " + c["id"],
                 "Prepared " + time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
                 "", c["title"], "Level: " + c["level_words"],
                 "Address: " + str(c["ip"]), "First: " + str(c["first"]) + "   Last: " + str(c["last"]),
                 "", "What it means: " + c["means"], "What InnerLight did: " + c["did"], "", "Every event:"]
        for e in c["events"]:
            lines.append("- %s | %s %s | answer %s | %s | address %s (cf %s, forwarded %s) | program: %s | seal %s"
                         % (e.get("ts"), e.get("method"), e.get("path"), e.get("status", "-"), e.get("reason"),
                            e.get("ip"), e.get("cf", "-"), e.get("xff", "-"), e.get("ua", ""), e.get("hash", "")))
            if e.get("note"):
                lines.append("    note: " + str(e.get("note")))
        lines += ["", "Records are metadata only. No visitor's words are ever recorded.",
                  "Each record carries the seal (SHA-256) of the record before it."]
        return Response("\n".join(lines), mimetype="text/plain")

    @app.route("/api/admin/security/archive/<name>")
    def ws_archive(name):
        if not _founder():
            return jsonify({"error": "auth"}), 403
        if not re.fullmatch(r"innerlight_security-archive-[0-9TZ-]+\.jsonl\.gz", name or ""):
            return jsonify({"error": "name"}), 400
        p = os.path.join(os.path.dirname(LOG_FILE), name)
        if not os.path.exists(p):
            return jsonify({"error": "missing"}), 404
        with open(p, "rb") as f:
            data = f.read()
        return Response(data, mimetype="application/gzip",
                        headers={"Content-Disposition": "attachment; filename=" + name})

    @app.route("/watch/security")
    def ws_page():
        if not _watch():
            from flask import render_template_string
            return render_template_string(G["LOGIN_PAGE"]), 200
        return Response(PAGE, mimetype="text/html")

    print("[watch-security] security room loaded")


def archive_rotate(log_file, keep_lines):
    """Called by the main app when the evidence file grows past its size cap.
    The older half is saved as a compressed archive next to it, never thrown
    away, and the newer half stays in the live file. The seal chain carries on
    across the cut: the first kept record still names the seal of the last
    archived one."""
    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    if len(lines) <= keep_lines:
        return
    old, keep = lines[:-keep_lines], lines[-keep_lines:]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    arch = os.path.join(os.path.dirname(log_file), "innerlight_security-archive-%s.jsonl.gz" % stamp)
    with gzip.open(arch, "wt", encoding="utf-8") as g:
        g.writelines(old)
    tmp = log_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(tmp, log_file)
    # keep the newest 40 archives (about 40 x 1 MB); older ones are the only thing ever removed
    try:
        d = os.path.dirname(log_file)
        arcs = sorted(fn for fn in os.listdir(d) if fn.startswith("innerlight_security-archive-"))
        for fn in arcs[:-40]:
            os.remove(os.path.join(d, fn))
    except Exception:  # noqa: BLE001
        pass
