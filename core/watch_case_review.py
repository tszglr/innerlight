"""The Watch case review room: /watch/case-review (rebuilt from a blank page, Dec 21 2026).

The founder's rules for this room, in his words to the Security room on
Dec 20 2026, which he applies to every room of The Watch:
  * pressing Look (or any number) opens only the cases it names;
  * every number at the top is a button that opens what it counts;
  * cases sit in boxes, tiled, never one long scrolling list, the most
    urgent first;
  * opening a case shows its actions at the top of that case's window;
  * the key sections and actions sit all the way at the top of the page.

This file only serves the page. The readings, the spending stops and the
saved choices stay in case_review.py and the existing /api/admin/case-review
routes, so nothing about how cases are read or stored changes.
"""
import os


def register_watch_case_review(app, G):
    from flask import Response, render_template_string

    here = os.path.dirname(os.path.abspath(__file__))
    page_path = os.path.join(here, "watch_case_review_page.html")

    def _page():
        # Read on each request so an uploaded page shows without a restart.
        with open(page_path, encoding="utf-8") as f:
            return f.read()

    @app.route("/watch/case-review")
    def watch_case_review_page():
        if not G["_has_admin_access"]():
            return render_template_string(G["LOGIN_PAGE"]), 200
        resp = Response(_page(), mimetype="text/html")
        resp.headers["Cache-Control"] = "no-store"
        return resp

    print("[case-review-room] case review room loaded")
