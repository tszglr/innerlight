"""Action first, on every page (built Dec 17, 2026 at the founder's request).

The founder's rule, in his words (Dec 16 2026, 8:20 PM Pacific): the first
thing on a page should say what it is, and "the action buttons should be on
top or readily accesible instead of scrolling all the way to the bottom for
actions and this should be site wide".

How this layer keeps that rule on every page, without touching what each
page says:

1. A slim "actions" bar pinned near the top of the screen, under the page's
   own top bar. It holds the page's main buttons, so they are always in reach
   while the person scrolls. It shows only while those buttons are out of
   sight, and when it shows on arrival it makes room for itself once, so it
   never covers the page's title and nothing jumps while scrolling.
2. A page names its main buttons by giving them data-act (and data-act-main
   for the one most important button). Where a page names none, the bar
   finds page-wide buttons that sit below the first screen by itself, so no
   page is missed. Buttons that repeat on every item of a list (one per case,
   one per person) stay on their item, which puts them at the top of that
   item instead.
3. A button that sends a form is never pressed from the bar; the bar's
   button takes the person to the form and its button, because a form is
   filled in first.
4. The page is told how tall the bar is (scroll-padding-top), so a button
   the keyboard lands on is never hidden under it (WCAG 2.2, 2.4.11).
5. Nothing moves or blinks: with Reduce Motion on, scrolling is instant.

Research behind it (Dec 17 2026): NN/g's eyetracking found 57% of viewing
time stays on the first screen (2018), so the main actions belong there;
the UK Ministry of Justice design system puts page-wide actions in the page
header when content is long, and moves them under the heading on phones;
tests of buttons kept in reach while scrolling (Conversion Rate Experts'
sticky-button test: every version beat no button) favor a pinned bar; the
counter-research (UX Movement) warns that a top bar is missed for the LAST
step of a form, which is why a form's own button is reached, not pressed,
from the bar; and the bar sits at the top, not the bottom, so it never
covers 988 or the phone's own bottom bar.
"""
import re

# Pages that keep their own careful flow: the crisis start page, crisis
# hand-off and telehealth pages, the live console, demonstrations, and
# responders mid-call. Nothing is added there. The founder's Watch rooms
# (/admin, /watch) are built room by room with their own buttons on top,
# so this bar stays on the public pages.
SKIP_EXACT = {"/", "/console", "/zenisys", "/admin", "/watch"}
SKIP_PREFIX = ("/handoff/", "/telehealth/", "/demo/", "/responder/", "/api/",
               "/admin/", "/watch/",
               "/scenes/", "/audio/", "/vendor/", "/static/")

AF_JS = r"""(function(){
'use strict';
if (window.__afLoaded) return; window.__afLoaded = true;
var BTN = 'button, a.btn, a.il-btn, a.button, a[role=button], input[type=submit], input[type=button], .w-btn, .chip-btn';
var reduce = false;
try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e){}
var css = ''
 + '.af-dock{position:fixed;left:0;right:0;z-index:8500;display:flex;gap:8px;align-items:center;overflow-x:auto;-webkit-overflow-scrolling:touch;'
 + 'padding:8px 12px;margin:0;background:rgba(255,255,255,.96);border-bottom:1px solid #d9def5;box-shadow:0 4px 14px rgba(40,50,120,.08);'
 + 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}'
 + '.af-dock[hidden]{display:none}'
 + '.af-dock .af-lbl{flex:none;font-size:13px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;color:#4b55a0;margin-right:2px}'
 + '.af-dock button{flex:none;min-height:44px;max-width:260px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;border-radius:12px;'
 + 'border:2px solid #6d4dff;background:#fff;color:#3f2bc4;font:800 15px/1.2 inherit;padding:8px 14px;cursor:pointer}'
 + '.af-dock button.af-main{background:#6d4dff;color:#fff}'
 + '.af-dock button:focus-visible{outline:3px solid #1f6fd1;outline-offset:2px}'
 + '.af-here{outline:3px solid #6d4dff !important;outline-offset:3px !important;border-radius:12px}'
 + 'html[data-il-theme="evening"] .af-dock{background:rgba(24,22,48,.96);border-bottom-color:#3b3870}'
 + 'html[data-il-theme="evening"] .af-dock .af-lbl{color:#c9c4ff}'
 + 'html[data-il-theme="evening"] .af-dock button{background:#1c1a3a;color:#e6e2ff;border-color:#9b8cff}'
 + 'html[data-il-theme="evening"] .af-dock button.af-main{background:#7c66ff;color:#fff}'
 + '@media print{.af-dock{display:none !important}}';
var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

function visible(el){
  if (!el || el.disabled) return false;
  if (el.closest('.af-dock,[hidden],[aria-hidden="true"]')) return false;
  var d = el.closest('details'); if (d && !d.open && !el.closest('summary')) return false;
  var r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0;
}
function words(el){
  var t = el.getAttribute('data-act');
  if (!t || t === '' || t === '1') t = el.getAttribute('aria-label') || el.value || el.textContent || '';
  return t.replace(/\s+/g, ' ').trim();
}
function isSubmit(el){
  var tag = el.tagName;
  if (tag === 'INPUT') return el.type === 'submit';
  if (tag === 'BUTTON') return !!el.form && (el.getAttribute('type') || 'submit').toLowerCase() === 'submit';
  return false;
}
function topBars(){
  // the page's own pinned top bars, so the dock sits under them
  var best = 0, all = document.body.querySelectorAll('body > *, body > * > *, header, nav, .w-top, #il-top');
  for (var i = 0; i < all.length && i < 4000; i++){
    var el = all[i]; if (el.classList.contains('af-dock')) continue;
    var cs = getComputedStyle(el); if (cs.position !== 'fixed' && cs.position !== 'sticky') continue;
    var r = el.getBoundingClientRect();
    if (r.top <= 2 && r.height > 0 && r.height < 170 && r.width > window.innerWidth * 0.6) best = Math.max(best, r.bottom);
  }
  return Math.round(best);
}
function pick(){
  var named = [].slice.call(document.querySelectorAll('[data-act]')).filter(visible);
  if (named.length){
    named.sort(function(a,b){ return (b.hasAttribute('data-act-main')?1:0) - (a.hasAttribute('data-act-main')?1:0); });
    return named.slice(0, 4);
  }
  // nothing named: page-wide buttons below the first screen
  var all = [].slice.call(document.querySelectorAll(BTN)).filter(visible), count = {}, out = [], seen = {};
  all.forEach(function(el){ var w = words(el).toLowerCase(); count[w] = (count[w] || 0) + 1; });
  var fold = window.innerHeight * 0.95, y0 = window.pageYOffset;
  all.forEach(function(el){
    if (out.length >= 3) return;
    if (el.closest('header, nav, footer, .il-foot, .w-bar, .w-top, summary, [data-act-skip], [role=dialog], [role=tablist]')) return;
    var w = words(el), k = w.toLowerCase();
    if (w.length < 2 || w.length > 48 || count[k] > 1 || seen[k]) return;
    if (/^(close|cancel|x|×|back|stop|undo|more|less|hide|show)$/i.test(w)) return;
    var r = el.getBoundingClientRect(); if (r.top + y0 < fold) return;
    seen[k] = 1; out.push(el);
  });
  return out;
}
var dock = null, spacer = null, lastSig = '', srcs = [], inView = {}, io = null, firstShow = true;
function build(){
  var list = pick(), sig = list.map(words).join('|');
  if (sig === lastSig && dock) return; lastSig = sig;
  srcs = list; inView = {};
  if (io){ io.disconnect(); io = null; }
  if (!dock){
    dock = document.createElement('div'); dock.className = 'af-dock'; dock.setAttribute('role', 'toolbar');
    dock.setAttribute('aria-label', 'Actions on this page'); dock.hidden = true;
    document.body.insertBefore(dock, document.body.firstChild);
  }
  dock.innerHTML = '<span class="af-lbl">Actions</span>';
  list.forEach(function(el, i){
    var b = document.createElement('button'); b.type = 'button';
    var w = words(el), form = isSubmit(el);
    b.textContent = form ? ('Go to: ' + w) : w;
    if (el.hasAttribute('data-act-main') || (i === 0 && !form)) b.className = 'af-main';
    b.addEventListener('click', function(){
      if (form || el.hasAttribute('data-act-go')){ go(el); return; }
      el.click();
    });
    dock.appendChild(b);
  });
  if (!list.length){ show(false); return; }
  // the bar shows only while the page's own buttons are out of sight
  var top = topBars();
  if ('IntersectionObserver' in window){
    io = new IntersectionObserver(function(es){
      es.forEach(function(e){ inView[srcs.indexOf(e.target)] = e.isIntersecting; });
      show(!srcs.some(function(_, i){ return inView[i]; }));
    }, {rootMargin: '-' + top + 'px 0px 0px 0px'});
    list.forEach(function(el){ io.observe(el); });
  } else { show(true); }
}
function show(on){
  if (!dock) return;
  var top = topBars();
  dock.style.top = top + 'px';
  dock.hidden = !on;
  if (on && firstShow && window.pageYOffset < 40){
    // shown on arrival: make room once, so it never covers the page title
    firstShow = false;
    spacer = document.createElement('div'); spacer.className = 'af-space';
    spacer.style.height = dock.getBoundingClientRect().height + 'px';
    document.body.insertBefore(spacer, dock.nextSibling);
  } else if (on) { firstShow = false; }
  var h = on ? dock.getBoundingClientRect().height : 0;
  document.documentElement.style.scrollPaddingTop = (top + h + 12) + 'px';
}
function go(el){
  try { el.scrollIntoView({block:'center', behavior: reduce ? 'auto' : 'smooth'}); } catch(e){ el.scrollIntoView(); }
  el.classList.add('af-here'); setTimeout(function(){ el.classList.remove('af-here'); }, 2500);
  var f = el.form && el.form.querySelector('input:not([type=hidden]):not([disabled]), textarea, select');
  try { (f && !f.value ? f : el).focus({preventScroll:true}); } catch(e){}
}
var t = null;
function soon(){ clearTimeout(t); t = setTimeout(build, 500); }
function start(){
  build(); setTimeout(build, 1500); setTimeout(build, 4000);
  try { new MutationObserver(function(ms){
    for (var i = 0; i < ms.length; i++){ if (!dock || !dock.contains(ms[i].target)) { soon(); return; } }
  }).observe(document.body, {childList:true, subtree:true, attributes:true, attributeFilter:['open','hidden','disabled']}); } catch(e){}
  document.addEventListener('toggle', soon, true);
  window.addEventListener('resize', function(){ lastSig = ''; soon(); });
  window.addEventListener('hashchange', soon);
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
"""

_TAG = '<script src="/af.js?v=1" defer></script>'


def _skip(path):
    return path in SKIP_EXACT or path.startswith(SKIP_PREFIX)


def register_action_first(app, G=None):
    from flask import Response, request

    @app.route("/af.js")
    def af_js():
        r = Response(AF_JS, mimetype="application/javascript")
        r.headers["Cache-Control"] = "public, max-age=3600"
        return r

    @app.after_request
    def _af_inject(resp):
        try:
            if resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
                return resp
            if not (resp.mimetype or "").startswith("text/html"):
                return resp
            if _skip(request.path or "/"):
                return resp
            body = resp.get_data(as_text=True)
            if "/af.js" in body or "</body>" not in body.lower():
                return resp
            i = body.lower().rfind("</body>")
            resp.set_data(body[:i] + _TAG + body[i:])
        except Exception:
            pass
        return resp
