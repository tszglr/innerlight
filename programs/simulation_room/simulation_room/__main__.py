"""python -m simulation_room   -> self-check: the simulation runs on its own, in its own sim:* space."""
import sys
import tempfile
import time

import simulation_room
import il_storage


def self_check():
    store = il_storage.LiveStore(tempfile.mkdtemp() + "/sim_check.db")
    store.connect()
    app = simulation_room.create_app(admin_key="self-check-key", store=store)
    outsider, founder = app.test_client(), app.test_client()
    with founder.session_transaction() as s:
        s["founder_ok"] = True
    founder.post("/api/sim/config", json={"action": "start"})
    time.sleep(2)
    st = founder.get("/api/sim/state").get_json() or {}
    rows = [
        ("an outsider cannot open it", outsider.get("/api/sim/state").status_code == 401),
        ("the founder can start it and it moves", founder.get("/api/sim/state").status_code == 200 and bool(st)),
        ("the research report downloads", founder.get("/api/sim/report.doc").status_code == 200),
        ("it writes only its own sim:* records", set(store.all("").keys()) <= {"sim:state"}),
    ]
    print("InnerLight simulation room self-check")
    for label, ok in rows:
        print("  %s  %s" % ("yes" if ok else "NO ", label))
    return all(ok for _, ok in rows)


def main(argv=None):
    return 0 if self_check() else 1


if __name__ == "__main__":
    sys.exit(main())
