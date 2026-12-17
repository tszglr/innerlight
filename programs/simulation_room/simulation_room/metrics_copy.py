def _sim_metrics():
    """A complete synthetic metrics dataset at national scale so EVERY
    server-rendered Watch panel lights in simulation mode: daily ledger,
    sessions-per-day, person-by-person, track reactions, sub-zones,
    handoffs. Derives from the running sim where possible; never persisted,
    never mixed with real metrics."""
    import random as _rd
    st = _sim_advance(_sim_get()); _sim_put(st)
    seed = int(st.get("cfg", {}).get("seed", 1042))
    R = _rd.Random(seed * 131 + 7)
    m = {}
    tracks = ["deepcalm", "lifting", "calm"]
    for i in range(14):
        day = time.strftime("%Y-%m-%d", time.gmtime(time.time() - i * 86400))
        base = int(8000 + R.random() * 4000) if i < 7 else int(4000 + R.random() * 3000)
        sessions = base
        by = {}
        for k in range(min(40, sessions)):   # a representative person-by-person sample
            by["sim%04d" % k] = {
                "expression_shifts": R.randint(0, 22), "messages": R.randint(1, 30),
                "hesitations": R.randint(0, 9), "scene_changes": R.randint(0, 6),
                "distractions": R.randint(0, 5), "word_plays": R.randint(0, 8),
                "lane_switches": R.randint(0, 7),
            }
        tr = {}
        for t in tracks:
            tr[t] = {"liked": R.randint(200, 1400), "neutral": R.randint(120, 700),
                     "disliked": R.randint(10, 130)}
        sub = {}
        for z in ("under_eye_l", "under_eye_r", "mouth_corner_l", "mouth_corner_r", "nasal_bridge"):
            sub[z] = {"sum": R.randint(55, 96) * R.randint(20, 90), "n": R.randint(20, 90)}
        heart_meas = int(sessions * 0.06); heart_est = int(sessions * 0.34)
        m[day] = {
            "sessions": sessions, "messages": int(sessions * 3.4),
            "first_sound_ms_sum": int(sessions * R.randint(5000, 13000)),
            "first_sound_count": sessions,
            "lane_switches": int(sessions * 0.4), "scene_changes": int(sessions * 0.22),
            "hesitations": int(sessions * 0.3),
            "handoffs": {"telehealth": int(sessions * 0.18), "crisis_988": int(sessions * 0.07),
                         "legal": int(sessions * 0.05), "community": int(sessions * 0.04)},
            "track_reactions": tr,
            "track_dislikes": {t: tr[t]["disliked"] for t in tracks},
            "by_session": by,
            "subzones": sub,
            "heart_sum": int(sessions * 66), "heart_count": sessions,
            "heart_measured": heart_meas, "heart_estimated": heart_est,
            "heart_baseline": sessions - heart_meas - heart_est,
        }
    return m

# ---- SITE UPDATE LOG: every change to the site and why, shown on the admin page ----
# The list lives in core/update_log.json (oldest first). Add one entry with every update.
