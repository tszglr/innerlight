"""InnerLight local help finder, as its own program.

A person can type where they are (a ZIP code or a town) and see nearby places
they can reach on their own time. This is NAVIGATION, not treatment, and it
never replaces 988 or 911.

Same steps and same answers as InnerLight's live /api/facilities:
  1) turn the place into map coordinates (OpenStreetMap's Nominatim),
  2) ask FindTreatment.gov, the federal directory of licensed mental-health
     facilities, for the nearest 12 within about 15 miles,
  3) if that finds nothing, ask OpenStreetMap for nearby health places.

The "careful mode" switch (off by default, so answers match the live site
exactly) is Claude's suggestion for the founder's approval, not his rule. It
remembers each place's coordinates for a day in memory only and keeps
Nominatim to one request a second, as Nominatim's usage policy asks.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent.parent.parent
for _p in ("shield", "testmark"):
    if (_here / _p).is_dir() and str(_here / _p) not in sys.path:
        sys.path.append(str(_here / _p))

PROGRAM = "InnerLight local help finder"
VERSION = "standalone-1 (same steps and answers as InnerLight main /api/facilities)"
USER_AGENT = "InnerLight/1.0 (support@getinnerlight.com)"
RATE_SCOPE, RATE_LIMIT, RATE_WINDOW = "facilities", 20, 3600


class CarefulMode:
    """Claude's suggestion (off unless switched on): polite to Nominatim."""

    def __init__(self, cache_seconds: float = 86400, min_gap: float = 1.0, max_items: int = 2000):
        self.cache_seconds, self.min_gap, self.max_items = cache_seconds, min_gap, max_items
        self.cache: dict = {}
        self.last = 0.0
        self.lock = threading.Lock()

    def cached(self, place):
        hit = self.cache.get(place.lower())
        if hit and time.time() - hit[0] < self.cache_seconds:
            return hit[1]
        return None

    def remember(self, place, coords):
        with self.lock:
            if len(self.cache) >= self.max_items:
                self.cache.clear()
            self.cache[place.lower()] = (time.time(), coords)

    def wait_turn(self):
        with self.lock:
            gap = self.min_gap - (time.time() - self.last)
            if gap > 0:
                time.sleep(gap)
            self.last = time.time()


def find_help(place, careful: CarefulMode | None = None, log=print) -> dict:
    """The answer the live site gives, as a dict (before it becomes JSON)."""
    place = str(place or "").strip()[:120]
    if not place:
        return {"status": "empty"}
    results = []
    lat = lon = None
    hit = careful.cached(place) if careful else None
    if hit:
        lat, lon = hit
    else:
        try:
            params = {"q": place, "format": "json", "limit": 1}
            if re.fullmatch(r"\d{5}(-\d{4})?", place):
                params["countrycodes"] = "us"
            q = urllib.parse.urlencode(params)
            geo_req = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + q,
                                             headers={"User-Agent": USER_AGENT})
            if careful:
                careful.wait_turn()
            with urllib.request.urlopen(geo_req, timeout=8) as r:
                geo = json.loads(r.read().decode("utf-8"))
            if geo:
                lat = geo[0]["lat"]; lon = geo[0]["lon"]
                if careful:
                    careful.remember(place, (lat, lon))
        except Exception as e:
            log("[InnerLight] facilities geocode issue:", e)
    if lat is not None:
        try:
            ft_q = urllib.parse.urlencode({
                "sAddr": "%s,%s" % (lat, lon),   # lat,lng: what the live service accepts
                "limitType": "2", "limitValue": "24140",
                "sType": "MH", "pageSize": "12", "page": "1", "sort": "0"})
            ft_req = urllib.request.Request(
                "https://findtreatment.gov/locator/exportsAsJson/v2?" + ft_q,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(ft_req, timeout=12) as r:
                ft = json.loads(r.read().decode("utf-8"))
            for row in (ft.get("rows") or []):
                name = (row.get("name1") or "").strip()
                if not name:
                    continue
                addr = ", ".join(filter(None, [
                    (row.get("street1") or "").strip(),
                    (row.get("city") or "").strip(),
                    (row.get("state") or "").strip()]))
                miles = row.get("miles")
                try:
                    if miles is not None:
                        addr = (addr + (" — %.1f miles" % float(miles))).strip(" —")
                except (TypeError, ValueError):
                    pass
                svc = {}
                for s in (row.get("services") or []):
                    k = (s.get("f1") or "").strip()
                    v = (s.get("f3") or "").strip()
                    if k and v:
                        svc[k] = v[:300]
                details = {
                    "type": svc.get("Facility Type", ""),
                    "setting": svc.get("Service Setting", ""),
                    "care": svc.get("Type of Care", ""),
                    "payment": svc.get("Payment/Insurance/Funding Accepted", ""),
                    "assistance": svc.get("Payment Assistance Available", ""),
                    "languages": svc.get("Language Services", ""),
                    "emergency": svc.get("Emergency Mental Health Services", ""),
                    "ages": svc.get("Age Groups Accepted", ""),
                    "programs": svc.get("Special Programs/Groups Offered", ""),
                }
                results.append({
                    "name": name[:80], "address": addr[:140],
                    "phone": (row.get("phone") or "")[:24],
                    "website": (row.get("website") or "").strip()[:200],
                    "intake": (row.get("intake1") or "").strip()[:24],
                    "hotline": (row.get("hotline1") or "").strip()[:24],
                    "lat": row.get("latitude"), "lon": row.get("longitude"),
                    "details": {k: v for k, v in details.items() if v},
                })
                if len(results) >= 12:
                    break
        except Exception as e:
            log("[InnerLight] facilities FindTreatment issue:", e)
    if lat is not None and not results:
        try:
            overpass = (
                '[out:json][timeout:12];('
                'nwr["healthcare"~"centre|counselling|psychiatry|psychotherapist"](around:15000,%s,%s);'
                'nwr["healthcare:speciality"~"psychiatry|mental_health"](around:15000,%s,%s);'
                'nwr["amenity"="social_facility"](around:15000,%s,%s);'
                ');out center 30;' % (lat, lon, lat, lon, lat, lon)
            )
            op_req = urllib.request.Request("https://overpass-api.de/api/interpreter",
                    data=urllib.parse.urlencode({"data": overpass}).encode(),
                    headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(op_req, timeout=14) as r2:
                op = json.loads(r2.read().decode("utf-8"))
            seen = set()
            for el in op.get("elements", []):
                tags = el.get("tags", {})
                name = tags.get("name")
                if not name or name in seen:
                    continue
                seen.add(name)
                addr = " ".join(filter(None, [tags.get("addr:housenumber", ""), tags.get("addr:street", ""),
                                              tags.get("addr:city", "")])).strip()
                results.append({"name": name[:80], "address": addr[:140],
                                "phone": tags.get("phone", tags.get("contact:phone", ""))[:24]})
                if len(results) >= 12:
                    break
        except Exception as e:
            log("[InnerLight] facilities lookup issue:", e)
    return {"status": "ok", "place": place, "results": results}


def blueprint(limiter=None, marker=None, careful: CarefulMode | None = None):
    """The /api/facilities web address, with the Shield's limit and the Test Lab mark."""
    from flask import Blueprint, jsonify, request
    import il_shield
    import il_testmark
    limiter = limiter or il_shield.RateLimiter()
    marker = marker or il_testmark.TestMarker()
    bp = Blueprint("help_finder", __name__)

    @bp.route("/api/facilities", methods=["POST"])
    def facilities_lookup():
        ip = il_shield.client_ip(request.headers.get("X-Forwarded-For"), request.remote_addr)
        if not limiter.allow(RATE_SCOPE, ip, RATE_LIMIT, RATE_WINDOW,
                             is_test=marker.is_test(request.headers.get(il_testmark.HEADER))):
            return jsonify(il_shield.GENTLE_BUSY), 429
        data = request.get_json(silent=True) or {}
        return jsonify(find_help(data.get("place", ""), careful=careful)), 200

    bp.limiter, bp.marker = limiter, marker
    return bp


def create_app(careful: bool = False):
    from flask import Flask
    app = Flask("innerlight_help_finder")
    app.register_blueprint(blueprint(careful=CarefulMode() if careful else None))
    return app
