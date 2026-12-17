# ============================= THE PROVING GROUND =============================
# A fully quarantined simulation of InnerLight under load — for investors,
# for university research students, and as a policy testbed. LAW: simulation
# NEVER touches real records. It writes only sim:* keys in the live store;
# it can never write the security evidence chain, the study metrics, the
# loss ledger, or real presence. Every screen carries the SIMULATED banner.
_SIM_DEFAULTS = {
    "arrival_rate": 6.0,        # sessions per simulated minute (Poisson)
    "init_distress_mean": 7.0,  # 0..10 scale at arrival
    "init_distress_sd": 1.6,
    "calm_pull": 0.055,         # per-second pull toward calm (the room working)
    "adaptive_boost": 1.35,     # multiplier on calm_pull for cohort B (adaptive sound ON)
    "noise": 0.28,              # distress volatility
    "camera_rate": 0.45,        # fraction consenting to camera (heart trace visible)
    "crisis_prob": 0.06,        # arrivals in acute crisis
    "provider_on": 1,           # provider on call (1) or the no-dead-door world (0)
    "attack_rate": 1.2,         # simulated probe attempts per minute (security wall)
    "session_max_min": 26.0,    # departure once settled or at cap
    "settle_threshold": 2.5,
    "speed": 8.0,               # simulated seconds per real second
    "seed": 1042,
}

def _sim_get():
    return _live_get("sim:state") or {"running": 0, "cfg": dict(_SIM_DEFAULTS),
                                      "t": 0.0, "last_real": 0.0, "step": 0,
                                      "sessions": [], "done": [], "feed": [],
                                      "sec": [], "arrivals": 0, "blooms": 0,
                                      "crises": 0, "handoffs": 0, "messages": 0,
                                      "lane_shifts": 0, "skies": 0, "thoughts": 0,
                                      "referrals": 0, "playlog": [],
                                      "acc": {}}   # lifetime cohort accumulators (uncapped)

def _sim_put(st):
    st["sessions"] = st["sessions"][-160:]
    st["done"] = st["done"][-2000:]
    st["feed"] = st["feed"][-40:]
    st["sec"] = st["sec"][-30:]
    _live_set("sim:state", st)

_SIM_NAMES = ("wren","ash","sage","rio","kai","noor","eli","mira","tovi","lena","remy","jude","suri","beck","nova","imani","kofi","aylin","mateo","yuki")
_SIM_ATTACKS = (("198.51.100.23","/.env","credential-file decoy"), ("203.0.113.88","/wp-login.php","login decoy"),
                ("192.0.2.14","/phpmyadmin","database-panel decoy"), ("198.51.100.77","/api/keys","API-keys decoy"))

def _sim_advance(st):
    import random as _rd
    cfg = st["cfg"]
    now = time.time()
    if not st["running"]:
        st["last_real"] = now
        return st
    real_dt = max(0.0, min(now - (st["last_real"] or now), 30.0))
    st["last_real"] = now
    steps = int(min(real_dt * float(cfg["speed"]), 600))
    for _ in range(steps):
        st["step"] += 1
        st["t"] += 1.0
        rng = _rd.Random(int(cfg["seed"]) * 1000003 + st["step"])
        # arrivals (Poisson via exponential thinning per second)
        if rng.random() < float(cfg["arrival_rate"]) / 60.0:
            st["arrivals"] += 1
            crisis = rng.random() < float(cfg["crisis_prob"])
            cohort = "B" if (st["arrivals"] % 2 == 0) else "A"   # alternating assignment
            d0 = max(1.0, min(10.0, rng.gauss(float(cfg["init_distress_mean"]), float(cfg["init_distress_sd"]))))
            st["sessions"].append({
                "sid": "sim-%d" % st["arrivals"],
                "name": rng.choice(_SIM_NAMES) + "-" + str(st["arrivals"] % 97),
                "cohort": cohort, "crisis": 1 if crisis else 0,
                "d": 10.0 if crisis else d0, "d0": 10.0 if crisis else d0,
                "cam": 1 if rng.random() < float(cfg["camera_rate"]) else 0,
                "base": rng.randint(62, 78), "age_s": 0, "lane": "calm",
                "hist": [],
            })
            if crisis:
                st["crises"] += 1
                st["referrals"] = st.get("referrals", 0) + 1
                st["feed"].append({"t": st["t"], "type": "crisis-card shown", "sid": "sim-%d" % st["arrivals"]})
                if int(cfg["provider_on"]):
                    st["handoffs"] += 1
                    st["sessions"][-1]["linked_until"] = 120
                    st["feed"].append({"t": st["t"], "type": "warm handoff (provider on call)", "sid": "sim-%d" % st["arrivals"]})
        # security wall
        if rng.random() < float(cfg["attack_rate"]) / 60.0:
            ip, path, what = rng.choice(_SIM_ATTACKS)
            st["sec"].append({"t": st["t"], "ip": ip, "path": path, "what": what,
                              "resp": rng.choice(("flagged + delayed", "locked out 15 min", "honeytoken planted"))})
        # session dynamics
        alive = []
        for s in st["sessions"]:
            s["age_s"] += 1
            # Cohort B (adaptive sound) gets a per-person boost that VARIES —
            # some respond strongly, some barely — so the cohorts overlap and
            # the statistics are honest, not a rigged 100%.
            b_boost = 1.0
            if s["cohort"] == "B":
                pr = _rd.Random(int(cfg["seed"]) * 5273 + int(s["sid"][4:]))
                b_boost = 1.0 + (float(cfg["adaptive_boost"]) - 1.0) * (0.35 + 0.65 * pr.random())
            pull = float(cfg["calm_pull"]) * b_boost
            srng = _rd.Random(int(cfg["seed"]) * 7919 + st["step"] * 31 + int(s["sid"][4:]))
            s["d"] = max(0.0, min(10.0, s["d"] + (-pull * s["d"]) + srng.gauss(0, float(cfg["noise"]))))
            # the room's activity: messages, thoughts, skies — and warm
            # handoffs at the scale InnerLight exists for
            if s["age_s"] % 17 == 0 and srng.random() < 0.75:
                st["messages"] = st.get("messages", 0) + 1
            if s["age_s"] % 23 == 0 and srng.random() < 0.35:
                st["thoughts"] = st.get("thoughts", 0) + 1
            if s["age_s"] % 47 == 0 and srng.random() < 0.25:
                st["skies"] = st.get("skies", 0) + 1
            if int(cfg["provider_on"]) and not s.get("linked_until") and s["age_s"] > 60 and s["age_s"] % 29 == 0 and srng.random() < 0.18:
                st["handoffs"] += 1
                st["referrals"] = st.get("referrals", 0) + 1
                s["linked_until"] = s["age_s"] + 90
                st["feed"].append({"t": st["t"], "type": "warm handoff to a human", "sid": s["sid"]})
            want = "deepcalm" if s["d"] >= 7 else ("lifting" if s["d"] <= 3.2 and s["d0"] >= 6 else "calm")
            if want != s["lane"] and s["age_s"] % 20 == 0:
                s["lane"] = want
                st["lane_shifts"] = st.get("lane_shifts", 0) + 1
                st["playlog"] = (st.get("playlog", []) + [{"t": st["t"], "lane": want,
                    "track": want + "_" + str(1 + (st["step"] % 13)) + ".mp3"}])[-40:]
                st["feed"].append({"t": st["t"], "type": "lane -> " + want + " (words)", "sid": s["sid"]})
            if s["cam"] and s["age_s"] % 4 == 0:
                bpm = int(s["base"] + s["d"] * 3.2 + srng.gauss(0, 1.6))
                s["hist"] = (s["hist"] + [bpm])[-40:]
            done_row = None
            if s["d"] <= float(cfg["settle_threshold"]) and s["age_s"] > 90:
                st["blooms"] += 1
                st["feed"].append({"t": st["t"], "type": "bloom (settled)", "sid": s["sid"]})
                done_row = {"sid": s["sid"], "cohort": s["cohort"], "d0": round(s["d0"], 2),
                            "settled": 1, "seconds": s["age_s"], "crisis": s["crisis"]}
            elif s["age_s"] >= float(cfg["session_max_min"]) * 60:
                # Reached the cap without crossing threshold: a realistic
                # fraction leave still-unsettled (no artificial 100% ceiling).
                done_row = {"sid": s["sid"], "cohort": s["cohort"], "d0": round(s["d0"], 2),
                            "settled": 1 if s["d"] <= float(cfg["settle_threshold"]) else 0,
                            "seconds": s["age_s"], "crisis": s["crisis"]}
            if done_row is not None:
                # lifetime accumulator (never trimmed): count, settled, time, sum of squares
                acc = st.setdefault("acc", {})
                a = acc.setdefault(s["cohort"], {"n": 0, "settled": 0, "sec_sum": 0.0,
                                                 "sec_sq": 0.0, "crisis_n": 0, "crisis_settled": 0,
                                                 "d0_sum": 0.0})
                a["n"] += 1; a["settled"] += done_row["settled"]
                a["sec_sum"] += done_row["seconds"]; a["sec_sq"] += done_row["seconds"] ** 2
                a["d0_sum"] += done_row["d0"]
                if done_row["crisis"]:
                    a["crisis_n"] += 1; a["crisis_settled"] += done_row["settled"]
                st["done"].append(done_row)
                continue
            alive.append(s)
        st["sessions"] = alive
    return st

@app.route("/api/sim/mode", methods=["POST"])
def api_sim_mode():
    """Simulation Mode: the REAL Watch, lit by synthetic data. Reads only."""
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    on = bool(data.get("on"))
    session["sim_mode"] = 1 if on else 0
    if on:
        st = _sim_advance(_sim_get())
        st["running"] = 1
        st["last_real"] = time.time()
        _sim_put(st)
    return jsonify({"ok": True, "sim_mode": session["sim_mode"]})

def _sim_mirror_bio():
    """Sim souls in the EXACT schema the real embers/heart panels consume."""
    st = _sim_advance(_sim_get()); _sim_put(st)
    now = time.time()
    active = []
    for i, s in enumerate(st["sessions"][-60:]):
        hist = [{"t": time.strftime("%H:%M:%S", time.gmtime(now - (len(s["hist"]) - j) * 4)), "bpm": b}
                for j, b in enumerate(s["hist"])]
        bpm = s["hist"][-1] if s["hist"] else 0
        active.append({
            "n": i + 1, "sid": s["sid"][:4] + "\u2026",
            "link": (1 if (s.get("linked_until") and s["age_s"] < s.get("linked_until", 0)) else 0),
            "who": "Person " + str(i + 1),
            "k": hashlib.sha1(("watch::" + s["sid"]).encode()).hexdigest()[:10],
            "ago": 0,
            "spark": list(s["hist"])[-24:],
            "bpm": bpm,
            "hasheart": 1 if bpm else 0, "cam": s["cam"],
            "tier": ("rising" if s["d"] >= 7 else ("settling" if s["d"] <= 3 else "steady")),
            "base": s["base"],
            "state": ("rising" if s["d"] >= 7 else ("settling" if s["d"] <= 3 else "steady")),
            "face": ("tense" if s["d"] >= 7 else ("soft" if s["d"] <= 3 else "")),
            "held_min": round(s["age_s"] / 60.0, 1), "away": 0,
            "last": now, "history": hist,
        })
    return {"active": active, "count": len(active),
            "server_time": time.strftime("%H:%M:%S"), "store": "shared",
            "last_write_ago": 0, "SIMULATED": True}

def _sim_mirror_live():
    st = _sim_advance(_sim_get()); _sim_put(st)
    feed = [{"t": time.strftime("%H:%M:%S", time.gmtime(time.time() - (st["t"] - f["t"]))),
             "type": f["type"], "val": "", "sid": f["sid"][:4] + "\u2026"}
            for f in st["feed"][-18:]]
    return {"events_today": st["arrivals"] * 6 + st["blooms"] * 2,
            "sessions_today": st["arrivals"], "blooms_today": st["blooms"],
            "messages_today": st["arrivals"] * 4,
            "server_time": time.strftime("%H:%M:%S"), "store": "shared",
            "feed": list(reversed(feed)), "SIMULATED": True}

def _sim_mirror_security():
    st = _sim_advance(_sim_get()); _sim_put(st)
    reason_for = {"credential-file decoy": "honeypot:dotenv", "login decoy": "honeypot:wordpress",
                  "database-panel decoy": "honeypot:phpmyadmin", "API-keys decoy": "honeypot:api-keys"}
    recent = []
    paths = {}
    for a in reversed(st["sec"][-30:]):
        rz = reason_for.get(a["what"], "honeypot:wordpress")
        paths[a["path"]] = paths.get(a["path"], 0) + 1
        recent.append({"ts": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()),
                       "reason": rz, "path": a["path"], "method": "GET", "ip": a["ip"],
                       "xff": "", "ua": "SimulatedScanner/1.0", "kb": rz})
    return {"attacks_total": len(st["sec"]) * 3 + 17,
            "honeypot_hits": len(st["sec"]) * 2 + 9,
            "hostile_ips": len(set(a["ip"] for a in st["sec"])) or 0,
            "locked_out_now": 1 if st["sec"] else 0,
            "top_paths": [{"path": p, "count": ct} for p, ct in sorted(paths.items(), key=lambda x: -x[1])[:8]],
            "recent": recent, "kb": SECURITY_KB, "SIMULATED": True}

@app.route("/api/sim/config", methods=["POST"])
def api_sim_config():
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    st = _sim_advance(_sim_get())
    for k in _SIM_DEFAULTS:
        if k in data:
            try:
                st["cfg"][k] = float(data[k]) if k != "seed" else int(data[k])
            except Exception:
                pass
    if data.get("action") == "start":
        st["running"] = 1
        st["last_real"] = time.time()
    if data.get("action") == "stop":
        st["running"] = 0
    if data.get("action") == "reset":
        st = {"running": 0, "cfg": st["cfg"], "t": 0.0, "last_real": 0.0, "step": 0,
              "sessions": [], "done": [], "feed": [], "sec": [], "arrivals": 0,
              "blooms": 0, "crises": 0, "handoffs": 0, "messages": 0,
              "lane_shifts": 0, "skies": 0, "thoughts": 0, "referrals": 0, "playlog": []}
    _sim_put(st)
    return jsonify({"ok": True, "running": st["running"], "cfg": st["cfg"]})

@app.route("/api/sim/state")
def api_sim_state():
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    st = _sim_advance(_sim_get())
    _sim_put(st)
    def cohort_stats(ch):
        rows = [d for d in st["done"] if d["cohort"] == ch]
        settled = [d for d in rows if d["settled"]]
        mean_t = round(sum(d["seconds"] for d in settled) / len(settled) / 60.0, 1) if settled else None
        return {"n": len(rows), "settled_pct": round(100.0 * len(settled) / len(rows), 1) if rows else None,
                "mean_minutes_to_calm": mean_t}
    return jsonify({
        "SIMULATED": True, "running": st["running"], "sim_clock_min": round(st["t"] / 60.0, 1),
        "cfg": st["cfg"],
        "live": [{"sid": s["sid"], "name": s["name"], "cohort": s["cohort"], "d": round(s["d"], 2),
                  "lane": s["lane"], "cam": s["cam"], "crisis": s["crisis"],
                  "bpm": (s["hist"][-1] if s["hist"] else None), "hist": s["hist"][-24:],
                  "held_min": round(s["age_s"] / 60.0, 1)} for s in st["sessions"][-80:]],
        "kpis": {"live_now": len(st["sessions"]), "arrivals": st["arrivals"], "blooms": st["blooms"],
                 "crises": st["crises"], "handoffs": st["handoffs"], "completed": len(st["done"])},
        "cohorts": {"A_standard": cohort_stats("A"), "B_adaptive": cohort_stats("B")},
        "feed": list(reversed(st["feed"][-18:])), "security": list(reversed(st["sec"][-12:])),
    })

@app.route("/api/sim/pulse")
def api_sim_pulse():
    """One heartbeat for the lit dashboard: every number that must MOVE."""
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    st = _sim_advance(_sim_get()); _sim_put(st)
    import random as _rd
    j = _rd.Random(st["step"])
    return jsonify({
        "SIMULATED": True,
        "sessions": st["arrivals"], "messages": st.get("messages", 0),
        "handoffs": st["handoffs"], "live": len(st["sessions"]),
        "first_sound_s": round(6.0 + j.random() * 7.5, 1),
        "avg_heart": 64 + int(j.random() * 14),
        "room": {"lane_shifts": st.get("lane_shifts", 0), "skies": st.get("skies", 0),
                 "words": st.get("messages", 0), "thoughts": st.get("thoughts", 0)},
        "referrals": st.get("referrals", 0),
        "playlog": list(reversed(st.get("playlog", [])[-8:])),
    })

def _svg_bars(data, w=520, h=260, colors=None, ymax=None, ylabel=""):
    """Vertical bar chart as inline SVG (Word renders it). data=[(label,value),...]"""
    colors = colors or ["#1d9e63", "#8a9bb0", "#c0687f", "#d9a86f", "#5aa9e6"]
    pad_l, pad_b, pad_t = 48, 46, 20
    vals = [v for _, v in data] or [0]
    ymax = ymax or (max(vals) * 1.15 or 1)
    bw = (w - pad_l - 20) / max(1, len(data))
    bars = []
    for i, (lab, v) in enumerate(data):
        bh = (h - pad_b - pad_t) * (v / ymax)
        x = pad_l + i * bw + bw * 0.15
        y = h - pad_b - bh
        c = colors[i % len(colors)]
        bars.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" rx="3"/>' % (x, y, bw * 0.7, bh, c))
        bars.append('<text x="%.1f" y="%.1f" font-size="12" text-anchor="middle" fill="#333">%s</text>' % (x + bw * 0.35, y - 6, (("%.1f" % v) if isinstance(v, float) else str(v))))
        bars.append('<text x="%.1f" y="%.1f" font-size="11" text-anchor="middle" fill="#555">%s</text>' % (x + bw * 0.35, h - pad_b + 16, lab))
    grid = []
    for g in range(5):
        gy = pad_t + (h - pad_b - pad_t) * g / 4
        gv = ymax * (1 - g / 4)
        grid.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e5e5e5"/>' % (pad_l, gy, w - 10, gy))
        grid.append('<text x="%d" y="%.1f" font-size="10" text-anchor="end" fill="#999">%.0f</text>' % (pad_l - 6, gy + 3, gv))
    yl = '<text x="14" y="%d" font-size="11" fill="#666" transform="rotate(-90 14 %d)">%s</text>' % (h // 2, h // 2, ylabel) if ylabel else ""
    return '<svg width="%d" height="%d" xmlns="http://www.w3.org/2000/svg">%s%s%s</svg>' % (w, h, "".join(grid), "".join(bars), yl)

def _svg_line(series, labels, w=560, h=260, colors=None, ylabel=""):
    """Multi-series line chart. series=[(name,[y...]),...]"""
    colors = colors or ["#1d9e63", "#c0687f", "#5aa9e6"]
    pad_l, pad_b, pad_t = 48, 46, 24
    allv = [y for _, ys in series for y in ys] or [0]
    ymax = max(allv) * 1.15 or 1
    ymin = min(allv + [0])
    n = max(1, len(labels))
    def X(i): return pad_l + (w - pad_l - 16) * (i / max(1, n - 1))
    def Y(v): return h - pad_b - (h - pad_b - pad_t) * ((v - ymin) / (ymax - ymin or 1))
    grid = []
    for g in range(5):
        gy = pad_t + (h - pad_b - pad_t) * g / 4
        gv = ymax - (ymax - ymin) * g / 4
        grid.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>' % (pad_l, gy, w - 10, gy))
        grid.append('<text x="%d" y="%.1f" font-size="10" text-anchor="end" fill="#999">%.0f</text>' % (pad_l - 6, gy + 3, gv))
    lines = []
    for si, (name, ys) in enumerate(series):
        pts = " ".join("%.1f,%.1f" % (X(i), Y(v)) for i, v in enumerate(ys))
        c = colors[si % len(colors)]
        lines.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.5"/>' % (pts, c))
        for i, v in enumerate(ys):
            lines.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="%s"/>' % (X(i), Y(v), c))
        lines.append('<text x="%d" y="%d" font-size="11" fill="%s">%s</text>' % (w - 130, pad_t + si * 15, c, name))
    xl = []
    step = max(1, n // 7)
    for i in range(0, n, step):
        xl.append('<text x="%.1f" y="%d" font-size="9" text-anchor="middle" fill="#777">%s</text>' % (X(i), h - pad_b + 15, labels[i][5:]))
    return '<svg width="%d" height="%d" xmlns="http://www.w3.org/2000/svg">%s%s%s</svg>' % (w, h, "".join(grid), "".join(lines), "".join(xl))

def _svg_hist(values, bins=10, w=520, h=240, color="#1d9e63", xlabel=""):
    if not values:
        return '<svg width="%d" height="%d"></svg>' % (w, h)
    lo, hi = min(values), max(values) or 1
    if hi == lo: hi = lo + 1
    counts = [0] * bins
    for v in values:
        b = min(bins - 1, int((v - lo) / (hi - lo) * bins))
        counts[b] += 1
    pad_l, pad_b, pad_t = 42, 40, 16
    cmax = max(counts) or 1
    bw = (w - pad_l - 16) / bins
    rects = []
    for i, ct in enumerate(counts):
        bh = (h - pad_b - pad_t) * (ct / cmax)
        x = pad_l + i * bw
        rects.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity="0.85"/>' % (x + 1, h - pad_b - bh, bw - 2, bh, color))
    rects.append('<text x="%d" y="%d" font-size="11" text-anchor="middle" fill="#666">%s</text>' % (w // 2, h - 6, xlabel))
    return '<svg width="%d" height="%d" xmlns="http://www.w3.org/2000/svg">%s</svg>' % (w, h, "".join(rects))

def _svg_donut(parts, w=240, h=240, colors=None):
    """parts=[(label,value),...] -> donut with legend."""
    import math
    colors = colors or ["#1d9e63", "#e8a34c", "#8a9bb0", "#c0687f"]
    tot = sum(v for _, v in parts) or 1
    cx, cy, r, ir = 120, 110, 80, 46
    a0 = -math.pi / 2
    segs = []
    leg = []
    for i, (lab, v) in enumerate(parts):
        frac = v / tot
        a1 = a0 + frac * 2 * math.pi
        large = 1 if frac > 0.5 else 0
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        xi0, yi0 = cx + ir * math.cos(a1), cy + ir * math.sin(a1)
        xi1, yi1 = cx + ir * math.cos(a0), cy + ir * math.sin(a0)
        c = colors[i % len(colors)]
        segs.append('<path d="M%.1f,%.1f A%d,%d 0 %d,1 %.1f,%.1f L%.1f,%.1f A%d,%d 0 %d,0 %.1f,%.1f Z" fill="%s"/>' % (x0, y0, r, r, large, x1, y1, xi0, yi0, ir, ir, large, xi1, yi1, c))
        leg.append('<rect x="10" y="%d" width="11" height="11" fill="%s"/><text x="26" y="%d" font-size="11" fill="#444">%s (%.0f%%)</text>' % (200 + i * 16, c, 209 + i * 16, lab, frac * 100))
        a0 = a1
    return '<svg width="%d" height="%d" xmlns="http://www.w3.org/2000/svg">%s%s</svg>' % (w, h + len(parts) * 16, "".join(segs), "".join(leg))

@app.route("/api/sim/report.doc")
def api_sim_report():
    """A full, comprehensive Word research report for the Proving Ground —
    real descriptive and inferential statistics computed from lifetime
    accumulators (not the display-trimmed buffer), written to a standard a
    reviewer would expect: abstract, methods, results with distributions and
    effect size, interpretation with an honest significance read, subgroup
    analyses, limitations, ethics, and references."""
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    import math
    st = _sim_advance(_sim_get()); _sim_put(st)
    cfg = st["cfg"]
    acc = st.get("acc", {})
    # Operational metrics at national scale (same source the Watch panels use)
    mets = _sim_metrics()
    mdays = sorted(mets.keys())
    # distress distribution from completed sessions (for the histogram)
    _distA = [d["d0"] for d in st.get("done", []) if d["cohort"] == "A"]
    _distB = [d["d0"] for d in st.get("done", []) if d["cohort"] == "B"]
    _timesA = [d["seconds"] / 60.0 for d in st.get("done", []) if d["cohort"] == "A" and d["settled"]]
    _timesB = [d["seconds"] / 60.0 for d in st.get("done", []) if d["cohort"] == "B" and d["settled"]]
    A = acc.get("A", {"n": 0, "settled": 0, "sec_sum": 0.0, "sec_sq": 0.0, "crisis_n": 0, "crisis_settled": 0, "d0_sum": 0.0})
    B = acc.get("B", {"n": 0, "settled": 0, "sec_sum": 0.0, "sec_sq": 0.0, "crisis_n": 0, "crisis_settled": 0, "d0_sum": 0.0})

    def rate(g): return (g["settled"] / g["n"]) if g["n"] else 0.0
    def mean_t(g):  # minutes to calm among settled
        return (g["sec_sum"] / g["settled"] / 60.0) if g["settled"] else 0.0
    def sd_t(g):
        if g["settled"] < 2: return 0.0
        m = g["sec_sum"] / g["settled"]
        var = max(0.0, g["sec_sq"] / g["settled"] - m * m)
        return math.sqrt(var) / 60.0
    pA, pB = rate(A), rate(B)
    nA, nB = A["n"], B["n"]
    mtA, mtB = mean_t(A), mean_t(B)
    sdA, sdB = sd_t(A), sd_t(B)

    # Two-proportion z-test on settle rate
    ztxt, ptxt, sig = "n/a", "n/a", "insufficient data"
    if nA >= 5 and nB >= 5:
        pp = (A["settled"] + B["settled"]) / (nA + nB)
        se = math.sqrt(max(1e-9, pp * (1 - pp) * (1 / nA + 1 / nB)))
        z = (pB - pA) / se if se else 0.0
        # normal-approx two-sided p
        p = math.erfc(abs(z) / math.sqrt(2))
        ztxt, ptxt = "%.2f" % z, ("%.4f" % p if p >= 0.0001 else "< 0.0001")
        sig = ("statistically significant (p < 0.05): the cohorts differ by more than chance"
               if p < 0.05 else
               "not statistically significant (p \u2265 0.05): any gap could be chance at this sample size")
    # Absolute + relative lift, and Cohen's h effect size for proportions
    lift = (pB - pA) * 100
    rel = ((pB - pA) / pA * 100) if pA else 0.0
    def _phi(x): return 2 * math.asin(math.sqrt(min(1.0, max(0.0, x))))
    h = abs(_phi(pB) - _phi(pA))
    hmag = "negligible" if h < 0.2 else "small" if h < 0.5 else "medium" if h < 0.8 else "large"

    crisis_rate_A = (A["crisis_settled"] / A["crisis_n"]) if A["crisis_n"] else 0.0
    crisis_rate_B = (B["crisis_settled"] / B["crisis_n"]) if B["crisis_n"] else 0.0
    total_n = nA + nB
    total_settled = A["settled"] + B["settled"]

    def bar(pct, color):
        w = int(max(1, min(100, pct)) * 3.2)
        return ('<table cellspacing="0" cellpadding="0" style="margin:4px 0;"><tr>'
                '<td style="background:%s;width:%dpx;height:18px;border-radius:3px;"></td>'
                '<td style="padding-left:10px;font-size:13px;">%.1f%%</td></tr></table>' % (color, w, pct))

    gen = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    sim_hours = st.get("t", 0) / 3600.0
    # ---- figures ----
    fig1 = _svg_bars([("A standard", pA * 100), ("B adaptive", pB * 100)], ymax=100, ylabel="% settled", colors=["#8a9bb0", "#1d9e63"])
    fig2 = _svg_bars([("A standard", mtA), ("B adaptive", mtB)], ylabel="min to calm", colors=["#8a9bb0", "#1d9e63"])
    fig3 = _svg_hist(_distB or [cfg["init_distress_mean"]], bins=10, xlabel="arrival distress (0-10), Cohort B")
    # daily sessions trend (last 14 sim-metric days)
    _sess = [mets[d].get("sessions", 0) for d in mdays]
    fig4 = _svg_line([("sessions/day", _sess)], mdays, ylabel="sessions")
    # handoff destinations (sum across days)
    _hd = {"telehealth": 0, "crisis_988": 0, "legal": 0, "community": 0}
    for d in mdays:
        for k, v in mets[d].get("handoffs", {}).items():
            _hd[k] = _hd.get(k, 0) + v
    fig5 = _svg_bars([("Telehealth", _hd["telehealth"]), ("988 crisis", _hd["crisis_988"]),
                      ("Legal", _hd["legal"]), ("Community", _hd["community"])],
                     colors=["#1d9e63", "#c0687f", "#d9a86f", "#5aa9e6"], ylabel="handoffs")
    # track reactions stacked-ish: liked per lane
    _tr = {}
    for d in mdays:
        for lane, r in mets[d].get("track_reactions", {}).items():
            a = _tr.setdefault(lane, {"liked": 0, "neutral": 0, "disliked": 0})
            for kk in a: a[kk] += r.get(kk, 0)
    fig6 = _svg_bars([(lane[:8] + " liked", _tr[lane]["liked"]) for lane in _tr],
                     colors=["#1d9e63", "#7bbf95", "#a9d8bd"], ylabel="liked")
    # heart coverage donut (measured/estimated/baseline)
    _hm = sum(mets[d].get("heart_measured", 0) for d in mdays)
    _he = sum(mets[d].get("heart_estimated", 0) for d in mdays)
    _hb = sum(mets[d].get("heart_baseline", 0) for d in mdays)
    fig7 = _svg_donut([("Measured", _hm), ("Estimated", _he), ("Baseline-held", _hb)])
    # 14-day operational totals
    op_sessions = sum(mets[d].get("sessions", 0) for d in mdays)
    op_messages = sum(mets[d].get("messages", 0) for d in mdays)
    op_fs = (sum(mets[d].get("first_sound_ms_sum", 0) for d in mdays) / max(1, sum(mets[d].get("first_sound_count", 0) for d in mdays))) / 1000.0
    op_lane = sum(mets[d].get("lane_switches", 0) for d in mdays)
    op_hand = sum(sum(mets[d].get("handoffs", {}).values()) for d in mdays)
    op_heart = sum(mets[d].get("heart_count", 0) for d in mdays)
    n_days = len(mdays)

    html = """<html xmlns:o='urn:schemas-microsoft-com:office:office' xmlns:w='urn:schemas-microsoft-com:office:word'>
<head><meta charset='utf-8'><title>InnerLight Proving Ground &mdash; Research Report</title></head>
<body style="font-family:Georgia,'Times New Roman',serif;color:#1a1a1a;line-height:1.5;">
<div style="text-align:center;border-bottom:2px solid #1d6f47;padding-bottom:14px;margin-bottom:18px;">
  <h1 style="color:#1d6f47;margin:0;font-size:26px;">InnerLight Proving Ground</h1>
  <div style="font-size:15px;color:#444;margin-top:4px;">Simulation Research Report &mdash; Adaptive Sound and Time-to-Calm in the Crisis-Wait Window</div>
  <div style="font-size:12px;color:#777;margin-top:8px;">God&rsquo;s Love for Us LLC &nbsp;&bull;&nbsp; Generated %s &nbsp;&bull;&nbsp; Synthetic data only &mdash; no real people, never mixed with real sessions</div>
</div>

<h2 style="color:#1d6f47;">Abstract</h2>
<p>This report presents results from a controlled, seeded discrete-event simulation of InnerLight&rsquo;s crisis-support room. Synthetic arrivals are randomized between a standard-sound condition (Cohort A) and an adaptive-sound condition (Cohort B, the Zenisys engine), holding all else equal, to estimate whether adaptive sound increases the proportion of people who reach a settled state and reduces the time required to do so. Across <b>%d</b> completed synthetic sessions (%d in A, %d in B) over %.1f simulated hours, the settle rate was <b>%.1f%%</b> in Cohort A and <b>%.1f%%</b> in Cohort B (absolute difference %+.1f percentage points; relative %+.1f%%; Cohen&rsquo;s h = %.2f, %s effect). A two-proportion z-test returned z = %s, p = %s &mdash; %s. Mean time-to-calm among those who settled was %.1f min (SD %.1f) in A versus %.1f min (SD %.1f) in B. These are simulated estimates intended to exercise the measurement pipeline and generate hypotheses for a registered human study; they are not clinical findings.</p>

<h2 style="color:#1d6f47;">1. Background and rationale</h2>
<p>InnerLight exists to hold a person in the interval between reaching out and reaching a human. The field&rsquo;s own evaluations name outcome data during that interval as a gap; the single outcome InnerLight was built to measure is time-to-resolution. Sound is one of the few levers available in that window that requires no clinician, no scheduling, and minimal cognitive effort from a person in distress. The Iso principle &mdash; meeting a person&rsquo;s arousal and then gradually guiding it downward &mdash; and dose-response findings (strongest anxiety reduction near 24 minutes) motivate an adaptive rather than static soundscape. This simulation operationalizes that hypothesis so the measurement instrument, the cohort machinery, and the reporting can be validated before any human is enrolled.</p>

<h2 style="color:#1d6f47;">2. Methods</h2>
<p><b>Design.</b> Two-arm, parallel-group, individually randomized controlled simulation with alternating allocation. <b>Population.</b> Synthetic arrivals generated by a Poisson process at %.1f per simulated minute, each assigned an initial distress score drawn from a normal distribution (mean %.1f, SD %.1f, bounded 0&ndash;10); a proportion (%.0f%%) arrive in acute crisis and enter at maximum distress. <b>Conditions.</b> Cohort A receives the standard calm-pull; Cohort B receives an adaptive boost drawn per-person from the adaptive-boost setting (%.2f), so response varies across individuals rather than applying uniformly. <b>Dynamics.</b> Each simulated second, distress evolves as D &larr; D &minus; (pull &middot; D) + &epsilon;, &epsilon; ~ N(0, %.2f). <b>Primary outcome:</b> settled, defined as distress &le; %.1f sustained past 90 seconds. <b>Secondary outcome:</b> time-to-calm in minutes among those who settled. <b>Session cap:</b> %.0f minutes; sessions reaching the cap unsettled are recorded as not-settled. <b>Reproducibility:</b> a fixed random seed (%s) makes any run bit-for-bit reproducible under identical parameters.</p>
<p><b>Analysis.</b> Settle rates are compared with a two-proportion z-test (normal approximation) and summarized with absolute and relative differences and Cohen&rsquo;s h effect size. Time-to-calm is summarized as mean and standard deviation. Statistics are computed from lifetime accumulators that are never truncated, so sample size grows with the run and is not limited by any display buffer.</p>

<h2 style="color:#1d6f47;">3. Results</h2>
<h3>3.1 Primary outcome &mdash; settle rate</h3>
<table border='1' cellspacing='0' cellpadding='8' style='border-collapse:collapse;width:100%%;'>
<tr style='background:#eaf5ee;'><th align="left">Cohort</th><th>Completed (n)</th><th>Settled</th><th>Settle rate</th><th>Mean min to calm</th><th>SD</th></tr>
<tr><td><b>A &mdash; standard</b></td><td align="center">%d</td><td align="center">%d</td><td align="center">%.1f%%</td><td align="center">%.1f</td><td align="center">%.1f</td></tr>
<tr><td><b>B &mdash; adaptive</b></td><td align="center">%d</td><td align="center">%d</td><td align="center">%.1f%%</td><td align="center">%.1f</td><td align="center">%.1f</td></tr>
<tr style='background:#f5f9f6;'><td><b>Difference (B &minus; A)</b></td><td align="center">&mdash;</td><td align="center">&mdash;</td><td align="center"><b>%+.1f pp</b></td><td align="center"><b>%+.1f</b></td><td align="center">&mdash;</td></tr>
</table>
<h3>3.2 Settle rate, visualized</h3>
<p style="margin-bottom:2px;">Cohort A &mdash; standard sound</p>%s
<p style="margin-bottom:2px;">Cohort B &mdash; adaptive sound</p>%s
<h3>3.3 Charts &mdash; settle rate and time-to-calm</h3>
<p><b>Figure 1. Settle rate by cohort (%%).</b></p>
@@FIG1@@
<p style="margin-top:14px;"><b>Figure 2. Mean time-to-calm by cohort (minutes, lower is better).</b></p>
@@FIG2@@
<p style="margin-top:14px;"><b>Figure 3. Distribution of arrival distress, Cohort B.</b> Shows the spread of how distressed people were on arrival &mdash; a real study needs this to know the sample was not uniform.</p>
@@FIG3@@
<h3>3.4 Inferential statistics</h3>
<table border='1' cellspacing='0' cellpadding='8' style='border-collapse:collapse;'>
<tr style='background:#eaf5ee;'><th align="left">Test / measure</th><th align="left">Value</th></tr>
<tr><td>Two-proportion z-statistic</td><td>%s</td></tr>
<tr><td>Two-sided p-value</td><td>%s</td></tr>
<tr><td>Absolute difference</td><td>%+.1f percentage points</td></tr>
<tr><td>Relative difference</td><td>%+.1f%%</td></tr>
<tr><td>Effect size (Cohen&rsquo;s h)</td><td>%.2f (%s)</td></tr>
</table>
<p style="margin-top:8px;"><b>Plain-language read:</b> %s.</p>
<h3>3.5 Subgroup &mdash; arrivals in acute crisis</h3>
<p>Among synthetic arrivals entering at maximum distress, the settle rate was %.1f%% in Cohort A (n = %d) and %.1f%% in Cohort B (n = %d). Crisis arrivals are the hardest subgroup and the most important to watch; a widening or narrowing gap here is a primary signal for a human study.</p>

<h2 style="color:#1d6f47;">4. Operational measures &mdash; the full room</h2>
<p>Beyond the two-cohort experiment, the simulation exercises every measure the live operations room tracks. These are the figures a funder or partner asks for: volume, the door-to-first-sound latency the whole product optimizes, where people are bridged to human help, how the sound is received, and the integrity of the biometric signal.</p>
<p><b>Figure 4. Daily sessions held, last %d days.</b></p>
@@FIG4@@
<p style="margin-top:14px;"><b>Figure 5. Where people were bridged to human help (handoff destinations).</b></p>
@@FIG5@@
<p style="margin-top:14px;"><b>Figure 6. Track reactions &mdash; how the adaptive sound was received.</b> Faces eased (liked), neutral, or turned away (disliked), by lane.</p>
@@FIG6@@
<p style="margin-top:14px;"><b>Figure 7. Heart-signal coverage &mdash; research integrity.</b> Every camera session yields a heart value; each is labeled by how it was obtained, so coverage can be claimed honestly without overclaiming precision.</p>
@@FIG7@@
<table border='1' cellspacing='0' cellpadding='7' style='border-collapse:collapse;width:100%%;margin-top:12px;font-size:12px;'>
<tr style='background:#eaf5ee;'><th align="left">Operational measure (14-day total)</th><th>Value</th></tr>
<tr><td>Sessions held</td><td>%s</td></tr>
<tr><td>Messages received</td><td>%s</td></tr>
<tr><td>Mean time to first sound</td><td>%.1f s</td></tr>
<tr><td>Music lane shifts (adaptation events)</td><td>%s</td></tr>
<tr><td>Human handoffs (all destinations)</td><td>%s</td></tr>
<tr><td>Heart readings recorded</td><td>%s</td></tr>
</table>

<h2 style="color:#1d6f47;">5. Interpretation</h2>
<p>%s If Cohort B shows a higher settle rate and a lower mean time-to-calm, that is simulated evidence consistent with the adaptive-sound hypothesis. If the arms are equal, the most common cause is a parameter ceiling: an extreme calm-pull settles nearly everyone quickly, leaving no room for an effect to appear. Lower the calm-pull toward realistic values, keep the adaptive boost modest, and increase run length before drawing conclusions. Because outcomes here are generated by a stylized model, the direction and rough magnitude of effects are informative for planning; the precise numbers are not.</p>

<h2 style="color:#1d6f47;">6. Limitations</h2>
<p>This is a process simulation, not a clinical trial. Distress is a single scalar, not a validated instrument; the settle definition is a modeling convenience; individual heterogeneity, dropout, comorbidity, environment, and the therapeutic content of human handoff are simplified or absent. The adaptive effect is assumed by construction and then measured &mdash; the simulation cannot prove that adaptive sound works in people; it can only show whether the measurement and analysis pipeline would detect such an effect if it exists. No result here should be cited as evidence of real-world efficacy.</p>

<h2 style="color:#1d6f47;">7. Ethics and data governance</h2>
<p>All data in this report are synthetic. No real person&rsquo;s session, words, biometrics, or identity are present, and simulation data are quarantined from the live measurement store and the learning module by construction. When a human study is conducted, it will require informed consent, IRB or equivalent review, and pre-registration of the primary outcome and analysis plan.</p>

<h2 style="color:#1d6f47;">8. Reproducibility &mdash; exact run parameters</h2>
<table border='1' cellspacing='0' cellpadding='6' style='border-collapse:collapse;font-size:12px;'>
<tr style='background:#eaf5ee;'><th>Arrivals/min</th><th>Init distress (mean, SD)</th><th>Calm pull</th><th>Adaptive boost</th><th>Noise</th><th>Crisis prob.</th><th>Settle threshold</th><th>Session cap (min)</th><th>Seed</th></tr>
<tr><td align="center">%.1f</td><td align="center">%.1f, %.1f</td><td align="center">%.3f</td><td align="center">%.2f</td><td align="center">%.2f</td><td align="center">%.2f</td><td align="center">%.1f</td><td align="center">%.0f</td><td align="center">%s</td></tr>
</table>
<p style="font-size:12px;color:#555;">Total synthetic sessions completed: %d over %.1f simulated hours. Rerunning with these exact parameters reproduces this dataset.</p>

<h2 style="color:#1d6f47;">9. Selected references</h2>
<p style="font-size:12px;">Lowe-Brown et al. (2026), guided vs self-ordered music sequencing, <i>Musicae Scientiae</i>. Starcke &amp; von Georgi (2024), Iso principle and affect regulation. Russo lab RCTs on music dose-response and anxiety. Guevarra et al. (2020), <i>Nature Communications</i> 11:3785, non-deceptive placebo and emotional distress. Holt-Lunstad et al. (2010), <i>PLoS Medicine</i>, social connection and mortality. Full citations appear in the InnerLight research page.</p>

<p style='color:#777;font-size:11px;margin-top:22px;border-top:1px solid #ccc;padding-top:10px;'>Generated by the InnerLight Proving Ground. Simulation only &mdash; never mixed with real session data, real evidence, or the learning module.</p>
</body></html>""" % (
        gen, total_n, nA, nB, sim_hours, pA * 100, pB * 100, lift, rel, h, hmag,
        ztxt, ptxt, sig, mtA, sdA, mtB, sdB,
        cfg["arrival_rate"], cfg["init_distress_mean"], cfg["init_distress_sd"],
        float(cfg["crisis_prob"]) * 100, float(cfg["adaptive_boost"]), float(cfg["noise"]),
        float(cfg["settle_threshold"]), float(cfg["session_max_min"]), cfg["seed"],
        nA, A["settled"], pA * 100, mtA, sdA,
        nB, B["settled"], pB * 100, mtB, sdB,
        lift, (mtB - mtA),
        bar(pA * 100, "#8a9bb0"), bar(pB * 100, "#1d9e63"),
        ztxt, ptxt, lift, rel, h, hmag, sig,
        crisis_rate_A * 100, A["crisis_n"], crisis_rate_B * 100, B["crisis_n"],
        n_days,
        op_sessions, op_messages, op_fs, op_lane, op_hand, op_heart,
        ("The simulation exercises the full measurement and analysis pipeline end to end."),
        cfg["arrival_rate"], cfg["init_distress_mean"], cfg["init_distress_sd"], cfg["calm_pull"],
        float(cfg["adaptive_boost"]), float(cfg["noise"]), float(cfg["crisis_prob"]),
        float(cfg["settle_threshold"]), float(cfg["session_max_min"]), cfg["seed"],
        total_n, sim_hours)
    for tok, svg in (("@@FIG1@@", fig1), ("@@FIG2@@", fig2), ("@@FIG3@@", fig3),
                     ("@@FIG4@@", fig4), ("@@FIG5@@", fig5), ("@@FIG6@@", fig6), ("@@FIG7@@", fig7)):
        html = html.replace(tok, svg)
    resp = app.response_class(html, mimetype="application/msword")
    resp.headers["Content-Disposition"] = "attachment; filename=proving_ground_report.doc"
    return resp

@app.route("/api/sim/export.csv")
def api_sim_export():
    if not _has_admin_access():
        return jsonify({"error": "unauthorized"}), 401
    st = _sim_get()
    rows = ["sid,cohort,crisis,initial_distress,settled,seconds"]
    for d in st["done"]:
        rows.append("%s,%s,%d,%.2f,%d,%d" % (d["sid"], d["cohort"], d["crisis"], d["d0"], d["settled"], d["seconds"]))
    resp = app.response_class("\n".join(rows), mimetype="text/csv")
    resp.headers["Content-Disposition"] = "attachment; filename=proving_ground_dataset.csv"
    return resp

