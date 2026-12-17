
# ===================================================================== #
#  Adapter part (generated for one partner; the core above is unchanged) #
# ===================================================================== #
import os as _os
import sys as _sys
import urllib.request as _url

_CORE_BEGIN = "# ---8<--- AHP core begins ---"
_CORE_END = "# ---8<--- AHP core ends ---"


def self_check() -> dict:
    """Check this file and its charter before anything is sent:
    the embedded charter is signed by the pinned AHP root, its id is right,
    and the protocol code in this file is exactly the code it was made for."""
    text = open(__file__, "rb").read()
    start = text.index(_CORE_BEGIN.encode()) + len(_CORE_BEGIN) + 1
    end = text.index(_CORE_END.encode())
    core = text[start:end]
    got = b64e(hashlib.sha3_256(core).digest())
    body = verify_charter(CHARTER, PINNED_ROOT)
    if CHARTER["id"] != EXPECTED_CHARTER_ID:
        raise LanguageError("this is not the charter this adapter was made for")
    if got != body["core"]["sha3_256"]:
        raise LanguageError("the protocol code in this file was changed")
    return body


def _http_post(base_url: str):
    def post(path: str, obj: dict, handle: str | None):
        data = json.dumps(obj).encode()
        req = _url.Request(base_url.rstrip("/") + path, data=data, method="POST",
                           headers={"Content-Type": "application/json", **({"AHP-Handle": handle} if handle else {})})
        try:
            with _url.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read()), r.headers.get("AHP-Handle")
        except _url.HTTPError as e:  # refusals come back as JSON too
            return e.code, json.loads(e.read() or b"{}"), None
    return post


class Connection:
    """Talk to AHP in this charter's language.

        with Connection("https://example.org/ahp-il", "partner_keys.json") as c:
            answer = c.send({"hello": "world"})
    """

    def __init__(self, base_url_or_post, keys="partner_keys.json", now=None):
        self._post = _http_post(base_url_or_post) if isinstance(base_url_or_post, str) else base_url_or_post
        self._keys = keys if isinstance(keys, KeySet) else KeySet.from_secret_json(open(keys).read())
        self._now = now
        self.session = None
        self._handle = None

    def open(self):
        self_check()
        ini = Initiator(CHARTER, PINNED_ROOT, self._keys, self._now)
        code, reply, handle = self._post("/greet", ini.hello(), None)
        if code != 200:
            ini.on_reply(reply)  # raises with AHP's reason when it is a refusal
            raise LanguageError("AHP refused the greeting")
        finish = ini.on_reply(reply)
        code, ok, _ = self._post("/greet", finish, handle)
        if code != 200:
            raise LanguageError("AHP refused the finish: " + str(ok.get("refused")))
        self.session, self._handle = ini.session, handle
        return self

    def send(self, value, kind="data"):
        if self.session is None:
            self.open()
        code, wire, _ = self._post("/frame", self.session.seal(value, kind), self._handle)
        if code != 200:
            raise LanguageError("AHP refused the message")
        if "ok" in wire and len(wire) == 1:
            return None
        return self.session.open(wire)[1]

    def ping(self, value="ping"):
        return self.send(value, "ping")

    def close(self):
        if self.session is not None and not self.session.closed:
            self._post("/frame", self.session.seal("bye", "close"), self._handle)
        self.session = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()


def _main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__ if False else _USAGE)
        return 0
    cmd = argv[0]
    if cmd == "keys":
        path = argv[1] if len(argv) > 1 else "partner_keys.json"
        if _os.path.exists(path):
            print("Not replacing", path, "- it already exists.")
            return 1
        ks = KeySet.generate(("ed25519", "mldsa87"))
        with open(path, "w") as f:
            f.write(ks.to_secret_json())
        print("Made", path, "(keep it private). Send AHP these PUBLIC keys:")
        print(json.dumps(ks.public(), indent=1))
        return 0
    if cmd == "check":
        body = self_check()
        print("Charter OK:", CHARTER["name"], "| partner:", body["partner"]["name"])
        print("Issued by AHP root:", body["issuer"]["spoken"])
        print("Suites, strongest first:", ", ".join(s["name"] for s in body["suites"]))
        print("Greeting words:", json.dumps(CHARTER["greeting_words"]["fields"]))
        return 0
    if cmd == "send" and len(argv) >= 3:
        keys = argv[3] if len(argv) > 3 else "partner_keys.json"
        with Connection(argv[1], keys) as c:
            print("Session words:", c.session.session_words, "| suite:", c.session.suite)
            print(json.dumps(c.send(argv[2]), indent=1))
        return 0
    print(_USAGE)
    return 1


_USAGE = """AHP adapter commands:
  python ahp_adapter.py keys [file]             make your private keys (once)
  python ahp_adapter.py check                   check this file and its charter
  python ahp_adapter.py send URL "message" [keys file]   open a session and send one message"""

if __name__ == "__main__":
    _sys.exit(_main(_sys.argv[1:]))
