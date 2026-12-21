"""One look for every room of The Watch (rebuilt Dec 21 2026).

The founder approved the Security room's look on Dec 20 2026 and asked that
every room behind his sign-in carry the same feel: night colors with a day
switch, the key sections and actions all the way at the top, numbers you can
press, boxes in tiles instead of long lists, and a window for each item with
its actions at the top.

This file holds that look once, so every room uses the very same colors,
buttons, tiles and windows. It is served at /watch/night.css. The day or
night choice is shared by every room (it is kept on the founder's own device
under the same name the Security room already uses).
"""

THEME_KEY = "il-sec-theme"

# Put this first in <head>, before any style, so the page never flashes the
# wrong colors.
HEAD_SCRIPT = ("<script>try{var t=localStorage.getItem('" + THEME_KEY + "');"
               "if(t==='day'||t==='night')document.documentElement.setAttribute('data-theme',t);}catch(e){}</script>")

# A small script for the Day colors / Night colors button (id="theme").
THEME_JS = ("(function(){var b=document.getElementById('theme');if(!b)return;"
            "function lab(){b.textContent=document.documentElement.getAttribute('data-theme')==='day'?'Night colors':'Day colors';}"
            "b.addEventListener('click',function(){var t=document.documentElement.getAttribute('data-theme')==='day'?'night':'day';"
            "document.documentElement.setAttribute('data-theme',t);try{localStorage.setItem('" + THEME_KEY + "',t);}catch(e){}lab();});lab();})();")

CSS = r"""*{box-sizing:border-box}
:root,[data-theme="night"]{--bg:#0b1026;--bg2:#0f1633;--panel:#141c40;--panel2:#1b2452;--line:#2b3672;--ink:#eef1ff;--soft:#aab4e8;--faint:#7f8ac4;
  --act:#ff4d8d;--act-bg:rgba(255,77,141,.14);--look:#5b9dff;--look-bg:rgba(91,157,255,.15);--ok:#34e0a1;--ok-bg:rgba(52,224,161,.13);
  --accent:#22d3ee;--accent-bg:rgba(34,211,238,.13);--violet:#a78bfa;--btn:#232e66;--btn-ink:#eef1ff;--shadow:0 6px 24px rgba(0,0,0,.35)}
[data-theme="day"]{--bg:#eef2ff;--bg2:#e6ebff;--panel:#ffffff;--panel2:#f4f6ff;--line:#d5dbf5;--ink:#121a40;--soft:#4c5788;--faint:#6b75a6;
  --act:#d1135a;--act-bg:#ffe6ef;--look:#2563eb;--look-bg:#e5eeff;--ok:#0f8a5f;--ok-bg:#e1f6ec;
  --accent:#0e7490;--accent-bg:#ddf5fa;--violet:#6d28d9;--btn:#eef1ff;--btn-ink:#1d2766;--shadow:0 4px 18px rgba(18,26,64,.08)}
html,body{margin:0;background:var(--bg);color:var(--ink)}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;font-size:16px;line-height:1.45;-webkit-text-size-adjust:100%}
body.lock{overflow:hidden}
button,input,textarea{font:inherit;color:inherit}
a{color:var(--accent)}
.sr{position:absolute;left:-9999px}
[hidden]{display:none!important}
/* ---------- header ---------- */
.top{position:sticky;top:0;z-index:5;background:var(--bg2);border-bottom:1px solid var(--line);padding:env(safe-area-inset-top) 0 0}
.top-in{max-width:1280px;margin:0 auto;display:flex;align-items:center;gap:10px;padding:8px 16px;min-height:56px;flex-wrap:wrap}
.back{color:var(--accent);font-weight:800;text-decoration:none;white-space:nowrap;min-height:44px;display:inline-flex;align-items:center}
.top h1{font-size:21px;margin:0 6px 0 4px;white-space:nowrap}
.live{display:inline-flex;align-items:center;gap:6px;color:var(--soft);font-size:13.5px;white-space:nowrap}
.live:before{content:'';width:9px;height:9px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 4px var(--ok-bg)}
.grow{flex:1}
.search{flex:0 1 260px;min-width:150px;height:40px;border-radius:12px;border:1px solid var(--line);background:var(--panel);padding:0 12px}
.seg{display:flex;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:3px}
.seg button{border:0;background:none;min-height:34px;border-radius:9px;font-size:13.5px;font-weight:800;color:var(--soft);cursor:pointer;padding:0 10px;white-space:nowrap}
.seg button.on{background:var(--accent-bg);color:var(--accent)}
.ibtn{min-height:40px;border-radius:12px;border:1px solid var(--line);background:var(--panel);color:var(--ink);font-weight:800;font-size:13.5px;cursor:pointer;padding:0 12px;white-space:nowrap}
.wrap{max-width:1280px;margin:0 auto;padding:14px 16px 40px}
/* ---------- panels ---------- */
.row{display:grid;gap:14px;margin:0 0 14px}
.r1{grid-template-columns:1.35fr 1fr}
.r3{grid-template-columns:1fr 330px;align-items:start}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:14px 16px;box-shadow:var(--shadow);min-width:0}
.panel h2{font-size:17px;margin:0;display:flex;align-items:center;gap:8px}
.ph{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.ph .sub{color:var(--soft);font-size:13.5px}
.tag{display:inline-block;font-size:11.5px;font-weight:900;letter-spacing:.06em;text-transform:uppercase;border-radius:999px;padding:2px 8px;background:var(--panel2);color:var(--soft)}
.tag.sug{background:var(--accent-bg);color:var(--accent)}
/* ---------- buttons ---------- */
.b{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:42px;border-radius:12px;border:1px solid var(--line);background:var(--btn);color:var(--btn-ink);font-weight:800;font-size:14.5px;text-decoration:none;cursor:pointer;padding:8px 14px;text-align:center}
.b:hover{filter:brightness(1.08)}
.b.pack{background:var(--act);border-color:var(--act);color:#fff}
.b.go{background:var(--ok);border-color:var(--ok);color:#06281c}
.b.stop{background:var(--act-bg);border-color:var(--act);color:var(--act)}
.b.ghost{background:none}
.b.done{background:var(--ok-bg);border-color:var(--ok);color:var(--ok);cursor:default}
.b.sm{min-height:36px;font-size:13.5px;padding:6px 11px;border-radius:10px}
.b:disabled{opacity:.5;cursor:default}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.linkb{border:0;background:none;color:var(--accent);font-weight:800;cursor:pointer;padding:6px 2px;font-size:14px;text-decoration:underline}
/* ---------- checks ---------- */
.chk{display:grid;grid-template-columns:26px 1fr;gap:2px 10px;padding:8px 0;border-top:1px solid var(--line);align-items:start}
.chk:first-of-type{border-top:0}
.dot{align-self:start;width:22px;height:22px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;margin-top:1px}
.dot.y{background:var(--ok-bg);color:var(--ok)} .dot.n{background:var(--act-bg);color:var(--act)}
.chk .nm{font-weight:800}
.chk .ln{color:var(--soft);font-size:14px}
.chk .fix{font-size:14px;background:var(--panel2);border-radius:10px;padding:8px 10px;margin-top:6px}
.chk .acts{margin-top:6px}
.passlist{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.passlist span{font-size:13px;background:var(--ok-bg);color:var(--ok);border-radius:999px;padding:3px 10px;font-weight:700}
/* ---------- legal ---------- */
.clockline{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.clockline .v{font-size:26px;font-weight:900}
.holds{margin:10px 0 0;padding:0;list-style:none;color:var(--soft);font-size:13.5px;columns:2;column-gap:14px}
.holds li{padding:2px 0 2px 16px;position:relative;break-inside:avoid}
.holds li:before{content:'\2713';position:absolute;left:0;color:var(--ok);font-weight:900}
/* ---------- numbers you can press ---------- */
.nums{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:0 0 14px}
.num{border:1px solid var(--line);background:var(--panel);border-radius:16px;padding:12px;text-align:left;cursor:pointer;min-height:92px;position:relative;box-shadow:var(--shadow)}
.num .n{display:block;font-size:28px;font-weight:900;line-height:1.1}
.num .t{display:block;font-size:13.5px;color:var(--soft);font-weight:700;margin-top:2px}
.num .go{position:absolute;right:10px;top:8px;color:var(--faint);font-size:20px}
.num.act{border-color:var(--act);background:var(--act-bg)} .num.act .n{color:var(--act)}
.num.look{border-color:var(--look);background:var(--look-bg)} .num.look .n{color:var(--look)}
.num.on{outline:3px solid var(--accent);outline-offset:1px}
.num.zero .n{color:var(--faint)}
/* ---------- case board ---------- */
.board .ph h2 span{color:var(--soft);font-weight:700;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.tile{background:var(--panel2);border:1px solid var(--line);border-top:4px solid var(--faint);border-radius:14px;padding:11px 12px;display:flex;flex-direction:column;gap:4px;min-width:0}
.tile.l3{border-top-color:var(--act)} .tile.l2{border-top-color:var(--look)} .tile.addr{border-top-color:var(--violet)}
.tile .chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{font-size:11.5px;font-weight:900;border-radius:999px;padding:2px 8px;background:var(--panel);color:var(--soft);text-transform:uppercase;letter-spacing:.04em}
.chip.l3{background:var(--act-bg);color:var(--act)} .chip.l2{background:var(--look-bg);color:var(--look)} .chip.done{background:var(--ok-bg);color:var(--ok)}
.tile .tt{border:0;background:none;padding:0;text-align:left;font-weight:800;font-size:15.5px;line-height:1.3;cursor:pointer;color:var(--ink)}
.tile .tt:hover{text-decoration:underline}
.tile .gi{font-size:13.5px;color:var(--ok);font-weight:700}
.tile .gi.yes{color:var(--look)}
.tile .mt{font-size:12.5px;color:var(--soft)}
.tile .acts{margin-top:auto;padding-top:6px;gap:6px}
.tile .acts{flex-direction:column}
.tile .acts .b{width:100%}
.pager{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:10px;color:var(--soft);font-size:14px}
.empty{color:var(--soft);padding:16px;background:var(--panel2);border-radius:14px;border:1px dashed var(--line)}
.fbar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;background:var(--accent-bg);border:1px solid var(--accent);color:var(--ink);border-radius:12px;padding:8px 12px;margin:0 0 10px;font-weight:700}
/* ---------- side tools ---------- */
.side{display:grid;gap:14px}
.chart{display:flex;align-items:flex-end;gap:3px;height:96px;margin-top:6px}
.chart button{flex:1;min-width:4px;border:0;border-radius:4px 4px 0 0;background:var(--accent);opacity:.85;cursor:pointer;padding:0}
.chart button:hover,.chart button.on{opacity:1;background:var(--violet)}
.axis{display:flex;justify-content:space-between;color:var(--faint);font-size:11.5px;margin-top:4px}
.toplist button{display:flex;width:100%;justify-content:space-between;gap:8px;border:0;border-top:1px solid var(--line);background:none;padding:8px 2px;cursor:pointer;text-align:left;font-size:14px}
.toplist button:first-child{border-top:0}
.toplist .bar{flex:0 0 70px;height:8px;border-radius:4px;background:var(--panel2);align-self:center;overflow:hidden}
.toplist .bar i{display:block;height:100%;background:var(--act)}
.tools button,.tools a{display:flex;width:100%;justify-content:space-between;border:0;border-top:1px solid var(--line);background:none;padding:10px 2px;cursor:pointer;text-align:left;font-weight:700;font-size:14.5px;color:var(--ink);text-decoration:none}
.tools button:first-child{border-top:0}
.tools .s{color:var(--soft);font-weight:400;font-size:13px}
/* ---------- case window ---------- */
.view{position:fixed;inset:0;z-index:20;background:rgba(5,8,22,.55);display:flex;justify-content:flex-end}
.view[hidden]{display:none}
.win{width:min(860px,100%);height:100%;background:var(--bg);border-left:1px solid var(--line);display:flex;flex-direction:column;box-shadow:-10px 0 40px rgba(0,0,0,.35)}
.winhead{background:var(--bg2);border-bottom:1px solid var(--line);padding:env(safe-area-inset-top) 0 0}
.winhead .in{display:flex;align-items:center;gap:8px;padding:8px 14px;min-height:54px}
.winhead .ttl{flex:1;font-weight:900;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wbody{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:14px 16px 40px}
.cbox{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:14px 16px;margin:0 0 12px}
.cbox h1{font-size:22px;line-height:1.25;margin:6px 0 4px}
.cacts{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 2px}
.cacts .b{flex:1 1 auto}
.qa{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 12px}
.qa .q{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:11px 13px}
.qa .q.wide{grid-column:span 2}
.qa .k{font-size:12px;font-weight:900;letter-spacing:.06em;text-transform:uppercase;color:var(--soft);margin-bottom:3px}
.qa .a.no{color:var(--ok);font-weight:800} .qa .a.yes{color:var(--look);font-weight:800}
.tell{background:var(--panel2);border:1px solid var(--accent);border-radius:14px;padding:10px 12px;margin:10px 0 0}
.tell textarea{width:100%;min-height:76px;border-radius:10px;border:1px solid var(--line);background:var(--panel);padding:8px 10px;resize:vertical}
.notes{margin:8px 0 0;padding:0;list-style:none}
.notes li{font-size:14px;border-left:3px solid var(--accent);padding:4px 0 4px 10px;margin:6px 0;color:var(--ink)}
.notes li span{display:block;color:var(--soft);font-size:12.5px}
.sec{background:var(--panel);border:1px solid var(--line);border-radius:16px;margin:0 0 10px;overflow:hidden}
.sec>button{display:flex;width:100%;justify-content:space-between;align-items:center;min-height:52px;padding:10px 14px;border:0;background:none;font-weight:800;font-size:16px;text-align:left;cursor:pointer}
.sec>button .ar{font-size:20px;color:var(--faint);transition:transform .15s}
.sec.open>button .ar{transform:rotate(90deg)}
.sec .in{display:none;padding:0 14px 14px}
.sec.open .in{display:block}
.day{font-weight:900;color:var(--soft);font-size:13px;margin:10px 0 4px}
.ev{border-top:1px solid var(--line);padding:7px 0;font-size:14.5px}
.ev>button{display:block;width:100%;text-align:left;border:0;background:none;padding:0;cursor:pointer}
.ev .tm{font-weight:900;margin-right:6px}
.ev .raw{display:none;font-family:ui-monospace,Menlo,monospace;font-size:12.5px;background:var(--panel2);border-radius:10px;padding:8px;margin-top:6px;word-break:break-all}
.ev.open .raw{display:block}
.kv{display:grid;grid-template-columns:40% 60%;gap:4px 10px;font-size:15px}
.kv dt{color:var(--soft)} .kv dd{margin:0;font-weight:700;word-break:break-word}
.small{font-size:13.5px;color:var(--soft)}
.para{margin:8px 0}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:10px 16px;border-radius:12px;font-weight:800;z-index:40;max-width:90%;text-align:center}
.toast[hidden]{display:none}
.switch{display:flex;align-items:center;gap:12px;min-height:50px;font-weight:700}
.switch input{width:24px;height:24px}
@keyframes pop{0%{transform:scale(.96)}60%{transform:scale(1.03)}100%{transform:scale(1)}}
.justdone{animation:pop .35s ease-out}
@media (prefers-reduced-motion: reduce){.justdone{animation:none}}
/* ---------- smaller screens: same order, stacked ---------- */
@media (max-width:1100px){ .nums{grid-template-columns:repeat(3,1fr)} .r3{grid-template-columns:1fr} .grid{grid-template-columns:repeat(2,1fr)} }
@media (max-width:760px){ .r1{grid-template-columns:1fr} .qa{grid-template-columns:1fr} .qa .q.wide{grid-column:auto} .holds{columns:1} .search{flex:1 1 100%} }
@media (max-width:540px){ .grid{grid-template-columns:1fr} .nums{grid-template-columns:repeat(2,1fr)} .tile{min-height:0} .win{border-left:0} }

/* ---------- shared extras for every room ---------- */
.row>*,.side,.board{min-width:0}
.win{max-width:100%}
.wbody{overflow-x:hidden}
.tile .tt,.tile .fd,.shelf button,.cbox{overflow-wrap:anywhere}
.wn-acts{display:flex;flex-wrap:wrap;gap:8px}
.wn-lead{color:var(--soft);font-size:14.5px;margin:2px 0 0}
.b.main{background:var(--accent);border-color:var(--accent);color:#04202a}
[data-theme="day"] .b.main{color:#fff}
.md h1,.md h2,.md h3,.md h4,.md .md-h{color:var(--ink);line-height:1.3;margin:14px 0 6px}
.md p{margin:0 0 10px}.md ul,.md ol{margin:6px 0 12px 22px;padding:0}.md li{margin:4px 0}
.md code{background:var(--panel2);padding:1px 6px;border-radius:6px}
.md hr{border:0;border-top:1px solid var(--line);margin:14px 0}
textarea.wn-in,input.wn-in,select.wn-in{width:100%;border-radius:12px;border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:10px 12px;font:inherit}
textarea.wn-in{min-height:110px;resize:vertical}
"""

# Rooms that are served as their own page read the look from here.
def register_watch_night(app):
    from flask import Response

    @app.route("/watch/night.css")
    def watch_night_css():
        r = Response(CSS, mimetype="text/css")
        r.headers["Cache-Control"] = "public, max-age=300"
        return r
