<!doctype html><html lang="en" data-theme="night"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>Security - The Watch - InnerLight</title>
<script>try{var t=localStorage.getItem('il-sec-theme');if(t==='day'||t==='night')document.documentElement.setAttribute('data-theme',t);}catch(e){}</script>
<style>
/* Security command room, rebuilt from a blank page (Dec 21 2026).
   One screen holds every activity: checks and legal response first, then
   numbers you can press, then the case board in tiles. A case opens in its
   own window with its actions at the top of that window. */
*{box-sizing:border-box}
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
</style></head><body>

<div id="main">
 <div class="top"><div class="top-in">
  <a class="back" href="/watch">&#8249; The Watch</a>
  <h1>Security</h1>
  <span class="live" id="live">Loading&hellip;</span>
  <span class="grow"></span>
  <input class="search" id="search" type="search" placeholder="Find an address or case number" aria-label="Find an address or case number">
  <div class="seg" id="range" role="group" aria-label="How far back">
   <button data-r="24h">24 hours</button><button data-r="7d" class="on">7 days</button><button data-r="30d">30 days</button><button data-r="all">Everything</button>
  </div>
  <button class="ibtn" id="theme" aria-label="Switch between night and day colors">Day colors</button>
 </div></div>

 <div class="wrap">
  <!-- 1. checks and legal response, at the very top -->
  <div class="row r1">
   <section class="panel" id="pChecks" aria-labelledby="h-checks">
    <div class="ph"><h2 id="h-checks">What The Watch checks</h2><span class="sub" id="checkedAt"></span><span class="grow"></span><button class="b sm" data-recheck>Check again</button></div>
    <div id="checkList"><p class="small">Loading&hellip;</p></div>
   </section>
   <section class="panel" id="pLegal" aria-labelledby="h-legal">
    <div class="ph"><h2 id="h-legal">Legal response</h2></div>
    <div id="legal"><p class="small">Loading&hellip;</p></div>
   </section>
  </div>

  <!-- 2. every number opens what it counts -->
  <div class="nums" id="nums" role="group" aria-label="Numbers you can press"></div>

  <!-- 3. the case board, in tiles, a page at a time -->
  <div class="row r3">
   <section class="panel board" aria-labelledby="h-board">
    <div class="ph"><h2 id="h-board">Cases <span id="boardCount"></span></h2><span class="grow"></span><span class="sub">Each box is one address over one stretch of time.</span></div>
    <div id="fbar"></div>
    <div class="grid" id="grid"></div>
    <div class="pager" id="pager"></div>
   </section>
   <div class="side">
    <section class="panel" aria-labelledby="h-act">
     <div class="ph"><h2 id="h-act">Activity</h2><span class="tag sug">New</span><span class="grow"></span><span class="sub" id="actSub"></span></div>
     <div class="chart" id="chart" role="group" aria-label="Records over time. Press a bar to see those cases."></div>
     <div class="axis" id="axis"></div>
    </section>
    <section class="panel" aria-labelledby="h-topa">
     <div class="ph"><h2 id="h-topa">Busiest addresses</h2><span class="tag sug">New</span></div>
     <div class="toplist" id="topList"></div>
    </section>
    <section class="panel tools" aria-labelledby="h-tools">
     <div class="ph"><h2 id="h-tools">More tools</h2></div>
     <div>
      <button data-tool="alerts"><span>Phone alerts<br><span class="s" id="t-alerts-s"></span></span><span>&#8250;</span></button>
      <button data-tool="records"><span>Raw records and archives<br><span class="s">For a lawyer or an expert</span></span><span>&#8250;</span></button>
      <button data-tool="watching"><span>What the room watches for<br><span class="s">Every check that runs all the time</span></span><span>&#8250;</span></button>
      <button data-tool="kb"><span>How each defense works<br><span class="s">Trap pages, alarms and limits</span></span><span>&#8250;</span></button>
      <button data-tool="words"><span>Words explained<br><span class="s">Address, robot, seal and more</span></span><span>&#8250;</span></button>
      <button data-tool="keys"><span>Keyboard shortcuts<br><span class="s">Faster on a computer</span></span><span>&#8250;</span></button>
     </div>
    </section>
   </div>
  </div>
  <p class="small">Crisis pages are never slowed or blocked by anything in this room. Records hold no visitor's words, only what was asked for, when and from which address.</p>
 </div>
</div>

<!-- the case window: its actions are at the top of the window -->
<div class="view" id="caseView" role="dialog" aria-modal="true" aria-labelledby="cv-title" hidden>
 <div class="win">
  <div class="winhead"><div class="in">
   <button class="b sm ghost" data-close>&#10005; Close</button>
   <div class="ttl" id="cv-num">Case</div>
   <button class="b sm ghost" id="cv-prev" aria-label="Previous case in this list">&#8249; Previous</button><button class="b sm ghost" id="cv-next" aria-label="Next case in this list">Next &#8250;</button>
  </div></div>
  <div class="wbody" id="cv"></div>
 </div>
</div>

<!-- one tool at a time -->
<div class="view" id="toolView" role="dialog" aria-modal="true" aria-labelledby="tv-title" hidden>
 <div class="win">
  <div class="winhead"><div class="in">
   <button class="b sm ghost" data-close>&#8249; Back to Security</button>
   <div class="ttl" id="tv-title">Tool</div>
  </div></div>
  <div class="wbody" id="tv"></div>
 </div>
</div>
<div class="toast" id="toast" role="status" hidden></div>

<script>
(function(){
  var DATA = null, LEDGER = null, RANGE = '7d', CASES = [], OPEN = null, TOOL = null, LOOKED = {}, NOTES = {}, JUST = null;
  var FILTER = {k:'all'}, PAGE = 0, PER = 9, QUERY = '', LIST = [], LOADED_AT = 0;
  function $(id){ return document.getElementById(id); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function plural(n, a, b){ return n + ' ' + (n === 1 ? a : (b || a + 's')); }
  var TZ = 'America/Los_Angeles';
  function when(ts, withDay){
    var d = new Date(ts); if(isNaN(d)) return String(ts || '');
    var t = d.toLocaleTimeString('en-US', {timeZone:TZ, hour:'numeric', minute:'2-digit'});
    return withDay === false ? t : (d.toLocaleDateString('en-US', {timeZone:TZ, month:'short', day:'numeric'}) + ', ' + t);
  }
  function dayOf(ts){ var d = new Date(ts); return isNaN(d) ? '' : d.toLocaleDateString('en-US', {timeZone:TZ, weekday:'long', month:'long', day:'numeric'}); }
  function ago(ts){
    var s = (Date.now() - new Date(ts).getTime()) / 1000; if(isNaN(s)) return '';
    if(s < 90) return 'just now'; if(s < 3600) return Math.round(s/60) + ' min ago';
    if(s < 86400) return plural(Math.round(s/3600), 'hour') + ' ago'; return plural(Math.round(s/86400), 'day') + ' ago';
  }
  function toast(m){ var t = $('toast'); t.textContent = m; t.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(function(){ t.hidden = true; }, 3000); }
  function get(u){ return fetch(u, {credentials:'same-origin'}).then(function(r){ return r.json(); }); }
  function post(u, b){ return fetch(u, {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body:JSON.stringify(b)}).then(function(r){ return r.json(); }); }

  // ---------- facts about a case ----------
  function isDone(c){ return !!(c.reviewed || LOOKED[c.id]); }
  function rev(c){ return c.reviewed || LOOKED[c.id] || null; }
  function status(c){ var r = rev(c); if(r && r.was_me) return 'You said this was you'; if(r) return 'Looked at'; return c.level >= 2 ? 'New' : 'Recorded'; }
  function name(c){ return c.seal ? 'Seal note' : 'Case ' + c.num; }
  function isLogin(c){ return c.main === 'admin-login-ok'; }
  function packHref(c){ return c.seal ? '/watch/legal/package?back=room' : '/watch/legal/package?ip=' + encodeURIComponent(c.ip) + '&case=' + c.num + '&back=' + encodeURIComponent(c.id); }
  function packLabel(c){ return c.seal ? 'Prepare attorney package (all records)' : 'Prepare attorney package for ' + name(c); }
  function packBtn(c, cls, short){ return isLogin(c) ? '' : '<a class="b pack ' + (cls || '') + '" data-pack="' + esc(c.id) + '" href="' + esc(packHref(c)) + '">' + esc(short ? 'Prepare attorney package' : packLabel(c)) + '</a>'; }
  function gotShort(c){ var g = String(c.got_in || ''); var i = g.indexOf('. '); return i > 0 ? g.slice(0, i + 1) : g; }
  function hasReason(c, r){ return (c.events || []).some(function(e){ return e.reason === r; }); }
  function byId(id){ return LIST_ALL().filter(function(x){ return x.id === id; })[0] || null; }
  function hoursFor(c){ var s = LEDGER && LEDGER.per_target_seconds ? (LEDGER.per_target_seconds[c.ip] || 0) : 0; return s / 3600; }
  function clockOnFor(c){ return !!(LEDGER && LEDGER.in_progress && LEDGER.live_ip === (c ? c.ip : '')); }
  function clockWhere(){ if(!LEDGER || !LEDGER.in_progress) return ''; if(!LEDGER.live_ip) return 'general work';
    var o = CASES.filter(function(x){ return x.ip === LEDGER.live_ip; })[0]; return o ? name(o) + ' (' + LEDGER.live_ip + ')' : LEDGER.live_ip; }
  function story(c){
    var a = when(c.first), b = when(c.last), span = (a === b) ? ('at ' + a) : ('between ' + a + ' and ' + when(c.last, dayOf(c.first) !== dayOf(c.last)));
    return 'From the address ' + c.ip + ', ' + plural(c.total, 'record') + ' ' + span + ' (Pacific time).';
  }

  // The seal note is a case of its own, so it can be opened, packaged, marked and told about like any case
  var SEAL = undefined;
  function sealCase(){ if(SEAL === undefined) SEAL = makeSeal(); return SEAL; }
  function makeSeal(){
    var ch = DATA && DATA.chain; if(!ch || ch.intact !== false) return null;
    var serious = !ch.content_ok;
    var owner = null;
    if(ch.break_ip){ var byIp = CASES.filter(function(x){ return x.ip === ch.break_ip; });
      owner = byIp.filter(function(x){ return (x.events || []).some(function(e){ return e.ts === ch.break_ts; }); })[0] || byIp[0] || null; }
    return {id:ch.id, seal:true, level:serious ? 3 : 2, level_words:serious ? 'Act now' : 'Look today', reviewed:ch.reviewed || null,
      title:serious ? 'An evidence record does not match its seal' : 'Two evidence records were saved out of order',
      ip:ch.break_ip || '', last:ch.break_ts || '', first:ch.break_ts || '', total:ch.order_count || 1, owner:owner, chain:ch, events:[],
      got_in:serious ? 'A record may have been changed or damaged. Save an attorney package now so the records are kept exactly as they are.' : 'No. Every record still matches its own seal, so nothing was changed.'};
  }
  function LIST_ALL(){ var s = sealCase(); return s ? [s].concat(CASES) : CASES.slice(); }
  function needList(level){ return LIST_ALL().filter(function(c){ return !isDone(c) && (level ? c.level === level : c.level >= 2); })
    .sort(function(a, b){ return (b.level - a.level) || (new Date(b.last) - new Date(a.last)); }); }

  // ---------- 1. checks ----------
  function notesHtml(id){
    var n = NOTES[id] || []; if(!n.length) return '';
    return '<ul class="notes">' + n.slice(-3).reverse().map(function(x){ return '<li>' + esc(x.text) + '<span>You told The Watch, ' + esc(when(x.at)) + '</span></li>'; }).join('') + '</ul>';
  }
  function tellBox(id, label){
    return '<div class="tell" id="tell-' + esc(id) + '" hidden><label class="small" for="tt-' + esc(id) + '">Tell The Watch about ' + esc(label) + '. It is kept with the record, dated.</label>'
      + '<textarea id="tt-' + esc(id) + '" maxlength="1000" placeholder="For example: I changed the password to a longer one. Or: this was me testing."></textarea>'
      + '<div class="acts"><button class="b go sm" data-tellsave="' + esc(id) + '">Save what I told The Watch</button><button class="b sm ghost" data-tell="' + esc(id) + '">Cancel</button></div></div>';
  }
  var SHOWPASS = false, OPENFIX = {};
  function renderChecks(){
    var cs = DATA.checks || [], bad = cs.filter(function(x){ return !x.ok; }), good = cs.filter(function(x){ return x.ok; });
    $('checkedAt').textContent = 'Checked ' + when(DATA.checked_at, false);
    var seal = sealCase();
    var html = bad.map(function(x){
      var id = 'check-' + x.id, extra = '';
      if(x.id === 'seal' && seal) extra = '<button class="b pack sm" data-open="' + esc(seal.id) + '">Open the seal case</button>';
      return '<div class="chk"><span class="dot n">!</span><div><div class="nm">' + esc(x.name) + '</div><div class="ln">' + esc(x.line) + '</div>'
        + '<div class="acts">' + extra + (x.fix && x.id !== 'seal' ? '<button class="b sm" data-fix="' + esc(x.id) + '">How to fix it</button>' : '') + '<button class="b sm" data-tell="' + esc(id) + '">Tell The Watch</button></div>'
        + (x.fix && x.id !== 'seal' ? '<div class="fix" id="fix-' + esc(x.id) + '"' + (OPENFIX[x.id] ? '' : ' hidden') + '><b>How to fix it:</b> ' + esc(x.fix) + (x.id === 'password' ? ' The check reads the password the moment this room loads, so press Check again at the top of this box after Render finishes.' : '') + '</div>' : '')
        + tellBox(id, x.name) + notesHtml(id) + '</div></div>';
    }).join('');
    if(!bad.length) html = '<div class="chk"><span class="dot y">&#10003;</span><div><div class="nm">All ' + cs.length + ' checks pass</div><div class="ln">Nothing here needs you.</div></div></div>';
    if(good.length){
      html += '<div class="passlist">' + (SHOWPASS ? '' : good.map(function(x){ return '<span>&#10003; ' + esc(x.name) + '</span>'; }).join('')) + '</div>'
        + '<button class="linkb" data-showpass>' + (SHOWPASS ? 'Hide the details of the checks that pass' : 'Show what each passing check found') + '</button>';
      if(SHOWPASS) html += good.map(function(x){ return '<div class="chk"><span class="dot y">&#10003;</span><div><div class="nm">' + esc(x.name) + '</div><div class="ln">' + esc(x.line) + '</div></div></div>'; }).join('');
    }
    $('checkList').innerHTML = html;
  }

  // ---------- 1. legal response ----------
  function renderLegal(){
    var L = LEDGER, run = L && L.in_progress;
    $('legal').innerHTML = '<div class="clockline"><span class="v">' + (L ? (L.total_hours || 0) : 0) + ' hours</span><span class="small">investigation time written down' + (L && L.sessions ? ' across ' + plural(L.sessions.length, 'session') : '') + '</span></div>'
      + '<div class="small">' + (run ? 'The clock is running on ' + esc(clockWhere()) + '.' : 'The clock is stopped. It counts only while this room is open.') + '</div>'
      + '<div class="acts">' + (run ? '<button class="b stop" data-clock="stop" data-ip="">Stop investigation clock</button>' : '<button class="b go" data-clock="start" data-ip="">Start investigation clock</button>')
      + '<button class="b" data-tool="clock">Time log</button></div>'
      + '<div class="acts"><a class="b pack" href="/watch/legal/package?back=room">Prepare attorney package for all cases</a><button class="b" data-tool="records">Raw records</button></div>'
      + '<p class="small para">To package one case alone, open that case. Its Prepare attorney package button is at the top of its window.</p>'
      + '<ul class="holds"><li>Every record in time order with its seal</li><li>The seal check</li><li>Who owns each address</li><li>Your time log</li><li>The laws that apply</li><li>A letter asking the network owner to keep its records</li></ul>';
  }

  // ---------- 2. numbers you can press ----------
  var NUMDEF = [
    {k:'act', t:'to act on now', cls:'act'},
    {k:'look', t:'to look at today', cls:'look'},
    {k:'attempts', t:'attempts stopped'},
    {k:'addresses', t:'addresses seen'},
    {k:'wrong', t:'wrong passwords at your sign-in'},
    {k:'locked', t:'addresses locked out now'}
  ];
  function numValue(k){
    var c = DATA.counts || {};
    return {act:needList(3).length, look:needList(2).length, attempts:c.robots || 0, addresses:c.addresses || 0, wrong:c.wrong_passwords || 0, locked:c.locked_now || 0}[k];
  }
  function renderNums(){
    $('nums').innerHTML = NUMDEF.map(function(d){ var v = numValue(d.k);
      return '<button class="num ' + (v ? (d.cls || '') : 'zero') + (FILTER.k === d.k ? ' on' : '') + '" data-filter="' + d.k + '" aria-pressed="' + (FILTER.k === d.k) + '"><span class="go">&#8250;</span><span class="n">' + v + '</span><span class="t">' + esc(d.t) + '</span></button>';
    }).join('');
  }

  // ---------- 3. the case board ----------
  var FLABEL = {act:'Cases to act on now', look:'Cases to look at today', attempts:'Cases where attempts were stopped', addresses:'Every address seen', wrong:'Cases with wrong passwords at your sign-in', locked:'Addresses locked out right now'};
  function filtered(){
    var k = FILTER.k, all = LIST_ALL(), out;
    if(k === 'act') out = needList(3);
    else if(k === 'look') out = needList(2);
    else if(k === 'attempts') out = CASES.filter(function(c){ return !isLogin(c) && c.main !== 'admin-login-fail'; });
    else if(k === 'wrong') out = CASES.filter(function(c){ return hasReason(c, 'admin-login-fail'); });
    else if(k === 'locked'){ var L = DATA.locked_ips || []; out = CASES.filter(function(c){ return L.indexOf(c.ip) >= 0; }); }
    else if(k === 'addresses') out = addressGroups();
    else if(k === 'ip') out = CASES.filter(function(c){ return c.ip === FILTER.v; });
    else if(k === 'time'){ var a = FILTER.a, b = FILTER.b; out = CASES.filter(function(c){ var f = new Date(c.first).getTime(), l = new Date(c.last).getTime(); return l >= a && f < b; }); }
    else { var need = needList(), rest = all.filter(function(c){ return need.indexOf(c) < 0; });
      rest.sort(function(x, y){ return (isDone(x) - isDone(y)) || (new Date(y.last) - new Date(x.last)); }); out = need.concat(rest); }
    if(QUERY){ var q = QUERY.toLowerCase().trim(), cm = q.match(/^(?:case\s*)?(\d{1,4})$/);
      out = cm ? out.filter(function(c){ return String(c.num) === cm[1]; })
        : out.filter(function(c){ return (c.ip || '').indexOf(q) >= 0 || (c.title || '').toLowerCase().indexOf(q) >= 0; }); }
    return out;
  }
  function addressGroups(){
    var m = {};
    CASES.forEach(function(c){ var g = m[c.ip] || (m[c.ip] = {addr:true, id:'ip-' + c.ip, ip:c.ip, cases:[], total:0, last:c.last, level:1});
      g.cases.push(c); g.total += c.total; if(new Date(c.last) > new Date(g.last)) g.last = c.last; if(!isDone(c) && c.level > g.level) g.level = c.level; });
    return Object.keys(m).map(function(k){ return m[k]; }).sort(function(a, b){ return b.total - a.total; });
  }
  function tile(c){
    if(c.addr){
      var latest = c.cases.slice().sort(function(a, b){ return new Date(b.last) - new Date(a.last); })[0];
      return '<div class="tile addr"><div class="chips"><span class="chip">Address</span>' + (c.level >= 2 ? '<span class="chip l' + c.level + '">' + (c.level === 3 ? 'Act now' : 'Look today') + '</span>' : '') + '</div>'
        + '<button class="tt" data-ipf="' + esc(c.ip) + '">' + esc(c.ip) + '</button>'
        + '<div class="mt">' + plural(c.cases.length, 'case') + ' &middot; ' + plural(c.total, 'record') + ' &middot; last ' + esc(ago(c.last)) + '</div>'
        + '<div class="acts"><button class="b sm" data-open="' + esc(latest.id) + '">Open its latest case</button><button class="b sm" data-ipf="' + esc(c.ip) + '">Show its ' + plural(c.cases.length, 'case') + '</button></div></div>';
    }
    var meBtn = isLogin(c) && c.level >= 2 && !isDone(c) && DATA.can_change ? '<button class="b go sm" data-me="' + esc(c.id) + '">This was me</button>' : '';
    return '<div class="tile l' + (isDone(c) ? 1 : c.level) + '"><div class="chips"><span class="chip l' + c.level + '">' + esc(c.level_words) + '</span>' + (isDone(c) ? '<span class="chip done">' + esc(status(c)) + '</span>' : '') + '</div>'
      + '<button class="tt" data-open="' + esc(c.id) + '">' + esc(name(c)) + ': ' + esc(c.title) + '</button>'
      + (c.got_in ? '<div class="gi' + (/^Yes|^A record may/.test(c.got_in) ? ' yes' : '') + '">' + esc(gotShort(c)) + '</div>' : '')
      + '<div class="mt">' + (c.seal ? (c.owner ? 'In ' + esc(name(c.owner)) + ' &middot; ' : '') + esc(when(c.last)) : 'Address ' + esc(c.ip) + ' &middot; ' + plural(c.total, 'record') + ' &middot; last ' + esc(ago(c.last))) + '</div>'
      + '<div class="acts">' + (meBtn || packBtn(c, 'sm', true)) + '<button class="b sm" data-open="' + esc(c.id) + '">Open ' + esc(name(c)) + '</button></div></div>';
  }
  function renderBoard(){
    LIST = filtered();
    var pages = Math.max(1, Math.ceil(LIST.length / PER)); if(PAGE >= pages) PAGE = pages - 1;
    var k = FILTER.k;
    var lab = k === 'ip' ? 'Cases from the address ' + FILTER.v : (k === 'time' ? 'Cases between ' + when(new Date(FILTER.a).toISOString()) + ' and ' + when(new Date(FILTER.b).toISOString(), false) : (FLABEL[k] || ''));
    $('fbar').innerHTML = (lab || QUERY) ? '<div class="fbar">Showing: ' + esc(lab || 'all cases') + (QUERY ? ' matching &ldquo;' + esc(QUERY) + '&rdquo;' : '') + ' (' + LIST.length + ')<span class="grow"></span><button class="b sm" data-filter="all">Show all cases</button></div>' : '';
    $('boardCount').textContent = '(' + LIST.length + (k === 'addresses' ? ' addresses' : '') + ')';
    var slice = LIST.slice(PAGE * PER, PAGE * PER + PER);
    $('grid').innerHTML = slice.length ? slice.map(tile).join('') : '<div class="empty" style="grid-column:1/-1">' + (k === 'act' ? 'Nothing to act on now.' : (k === 'look' ? 'Nothing to look at today.' : 'No cases here.')) + '</div>';
    $('pager').innerHTML = pages > 1 ? '<button class="b sm" data-page="-1"' + (PAGE ? '' : ' disabled') + '>&#8249; Previous page</button><span>Page ' + (PAGE + 1) + ' of ' + pages + '</span><button class="b sm" data-page="1"' + (PAGE < pages - 1 ? '' : ' disabled') + '>Next page &#8250;</button>' : '';
    if(DATA.cases_cut) $('pager').innerHTML += '<span class="small">' + DATA.cases_cut + ' older cases are in the attorney package and raw records.</span>';
  }
  function setFilter(k, extra, openSingle){
    FILTER = {k:k}; if(extra) for(var x in extra) FILTER[x] = extra[x];
    PAGE = 0; renderNums(); renderBoard(); renderSide();
    if(openSingle && (k === 'act' || k === 'look') && LIST.length === 1){ openCase(LIST[0].id); return; }
    if(k !== 'all'){ var g = document.querySelector('.board'); if(g && g.scrollIntoView) g.scrollIntoView({block:'start'}); }
  }

  // ---------- side: activity and busiest addresses ----------
  function renderSide(){
    var a = DATA.activity || {counts:[]}, mx = Math.max.apply(null, [1].concat(a.counts)), total = a.counts.reduce(function(s, x){ return s + x; }, 0);
    $('actSub').textContent = plural(total, 'record') + (a.step === 3600 ? ', by hour' : ', by day');
    $('chart').innerHTML = a.counts.map(function(n, i){ var s = (a.start + i * a.step) * 1000, e = s + a.step * 1000;
      var lab = a.step === 3600 ? when(new Date(s).toISOString(), false) : new Date(s).toLocaleDateString('en-US', {timeZone:TZ, month:'short', day:'numeric'});
      var on = FILTER.k === 'time' && FILTER.a === s;
      return '<button style="height:' + Math.max(3, Math.round(n / mx * 100)) + '%"' + (on ? ' class="on"' : '') + ' data-bucket="' + i + '" aria-label="' + esc(lab + ': ' + plural(n, 'record')) + '" title="' + esc(lab + ': ' + plural(n, 'record')) + '"></button>'; }).join('');
    var first = (a.start || 0) * 1000, last = ((a.start || 0) + (a.counts.length - 1) * (a.step || 0)) * 1000;
    $('axis').innerHTML = a.counts.length ? '<span>' + esc(a.step === 3600 ? when(new Date(first).toISOString(), false) : new Date(first).toLocaleDateString('en-US', {timeZone:TZ, month:'short', day:'numeric'})) + '</span><span>Press a bar to see those cases</span><span>' + esc(a.step === 3600 ? 'now' : 'today') + '</span>' : '';
    var g = addressGroups().slice(0, 6), top = g.length ? g[0].total : 1;
    $('topList').innerHTML = g.length ? g.map(function(x){ return '<button data-ipf="' + esc(x.ip) + '"><span>' + esc(x.ip) + '<br><span class="small">' + plural(x.total, 'record') + ' &middot; ' + plural(x.cases.length, 'case') + '</span></span><span class="bar"><i style="width:' + Math.round(x.total / top * 100) + '%"></i></span></button>'; }).join('') : '<p class="small">No addresses in this time.</p>';
    $('t-alerts-s').textContent = !DATA.is_founder ? 'Only the founder can change this' : (!DATA.pushover_ready ? 'Not set up yet' : (DATA.push_act_now ? 'On: "Act now" reaches your phone' : 'Off'));
  }

  function renderAll(){ renderChecks(); renderLegal(); renderNums(); renderBoard(); renderSide(); liveLine(); }
  function liveLine(){ if(!LOADED_AT) return; var s = Math.round((Date.now() - LOADED_AT) / 1000); $('live').textContent = 'Updated ' + (s < 60 ? 'just now' : Math.round(s / 60) + ' min ago'); }

  // ---------- the case window ----------
  function sec(id, label, inner, open){
    return '<div class="sec' + (open ? ' open' : '') + '" id="' + id + '"><button aria-expanded="' + (open ? 'true' : 'false') + '" data-sec><span>' + label + '</span><span class="ar">&#8250;</span></button><div class="in">' + inner + '</div></div>';
  }
  function kbName(r){ r = String(r || ''); var kb = DATA.kb || {}; if(kb[r]) return kb[r].name;
    var k = Object.keys(kb).filter(function(x){ return r.indexOf(x) === 0; }).sort(function(a,b){ return b.length - a.length; })[0]; return k ? kb[k].name : r; }
  function timeline(c, limit){
    var evs = (c.events || []).slice().reverse(), shown = evs.slice(0, limit), out = '', lastDay = '';
    shown.forEach(function(e){
      var dy = dayOf(e.ts); if(dy !== lastDay){ out += '<div class="day">' + esc(dy) + '</div>'; lastDay = dy; }
      var what = e.words || kbName(e.reason);
      out += '<div class="ev"><button data-ev aria-expanded="false"><span class="tm">' + esc(when(e.ts, false)) + '</span>'
        + esc((e.method || '') + ' ' + (e.path || '')) + (what ? ' &middot; <span class="small">' + esc(what) + '</span>' : '') + '</button>'
        + '<div class="raw">Time (UTC): ' + esc(e.ts) + '<br>Reason: ' + esc(e.reason) + '<br>Answer given: ' + esc(e.status == null ? '-' : e.status)
        + '<br>Address: ' + esc(e.ip) + ' (protected header ' + esc(e.cf || '-') + ', forwarded ' + esc(e.xff || '-') + ')'
        + '<br>Program name: ' + esc(e.ua || '-') + (e.note ? '<br>Note: ' + esc(e.note) : '')
        + '<br>Seal of this record: ' + esc(e.hash || '-') + '<br>Seal of the record before: ' + esc(e.prev_hash || '-') + '</div></div>';
    });
    if(evs.length > limit) out += '<button class="b" data-moreev="' + esc(c.id) + '">Show all ' + plural(evs.length, 'record') + '</button>';
    if(c.events_cut) out += '<p class="small">' + c.events_cut + ' earlier records in this case are in the text copy and the attorney package.</p>';
    return out || '<p class="small">No records.</p>';
  }
  function markBtn(c){
    if(!DATA.can_change) return '';
    if(isDone(c)){ var r = rev(c) || {};
      return '<span class="b done' + (JUST === c.id ? ' justdone' : '') + '" role="status" data-donestate="' + esc(c.id) + '">&#10003; ' + (r.was_me ? 'You said ' + esc(name(c)) + ' was you' : 'You marked ' + esc(name(c)) + ' as looked at') + '</span>'
        + '<button class="b ghost sm" data-undo="' + esc(c.id) + '">Undo</button>'; }
    return '<button class="b" data-done="' + esc(c.id) + '">Mark as looked at</button>';
  }
  function actionRow(c){
    var me = isLogin(c) && c.level >= 2 && !isDone(c) && DATA.can_change ? '<button class="b go" data-me="' + esc(c.id) + '">This was me</button>' : '';
    return '<div class="cacts">' + packBtn(c) + me + markBtn(c)
      + '<button class="b" data-tell="' + esc(c.id) + '">Tell The Watch</button>'
      + (c.seal ? '' : (clockOnFor(c) ? '<button class="b stop" data-clock="stop" data-ip="' + esc(c.ip) + '">Stop clock</button>' : '<button class="b" data-clock="start" data-ip="' + esc(c.ip) + '">Start clock on ' + esc(name(c)) + '</button>'))
      + '</div>' + tellBox(c.id, name(c)) + notesHtml(c.id);
  }
  function navList(){ return LIST.length && !LIST[0].addr ? LIST : LIST_ALL(); }
  function renderCase(c, evLimit){
    var nav = navList(), i = nav.indexOf(c);
    $('cv-num').textContent = name(c) + (i >= 0 ? ' \u00b7 ' + (i + 1) + ' of ' + nav.length + ' in this list' : '');
    $('cv-prev').disabled = i <= 0; $('cv-next').disabled = i < 0 || i >= nav.length - 1;
    var html = '<div class="cbox"><div class="chips"><span class="chip l' + c.level + '">' + esc(c.level_words) + '</span><span class="chip' + (isDone(c) ? ' done' : '') + '">' + esc(status(c)) + '</span></div>'
      + '<h1 id="cv-title">' + esc(name(c)) + ': ' + esc(c.title) + '</h1>' + actionRow(c) + '</div>';
    if(c.seal){
      var ch = c.chain, serious = c.level === 3;
      html += '<div class="qa">'
        + '<div class="q"><div class="k">What happened</div><div class="a">' + (serious
            ? 'Every record is locked with a seal, like a fingerprint. Record ' + esc(ch.break_at) + ' no longer matches its own fingerprint, so it may have been changed or damaged after it was written.'
            : 'Every record is locked with a seal, like a fingerprint, and each record also holds the fingerprint of the one before it. In ' + plural(ch.order_count || 1, 'place') + ', two records were saved at the same instant and landed out of order. The first is at record ' + esc(ch.break_at) + '.') + '</div></div>'
        + '<div class="q"><div class="k">Was any record changed?</div><div class="a ' + (serious ? 'yes' : 'no') + '">' + (serious ? 'Possibly. One record does not match its own seal.' : 'No. Every record still matches its own seal, so nothing was changed.') + '</div></div>'
        + '<div class="q"><div class="k">What InnerLight already did</div><div class="a">Found it on the seal check that runs every time this room opens' + (serious ? '' : ', and the way records are saved was fixed so they are sealed one at a time') + '.</div></div>'
        + '<div class="q"><div class="k">What you need to do</div><div class="a">' + (serious ? 'Press Prepare attorney package now so the records are kept as they are today. Then tell The Watch anything you know, and mark it as looked at.' : 'Nothing is required. Mark it as looked at so it stops asking for you. You can still save an attorney package if you want a copy.') + '</div></div>'
        + '<div class="q wide"><div class="k">Where it is</div><div class="a">Record ' + esc(ch.break_at) + (ch.break_ts ? ', written ' + esc(when(ch.break_ts)) + ' (Pacific time)' : '') + (ch.break_ip ? ', from the address ' + esc(ch.break_ip) : '') + '.'
        + (c.owner ? ' <button class="b sm" data-open="' + esc(c.owner.id) + '">Open ' + esc(name(c.owner)) + ', the case it belongs to</button>' : '') + '</div></div></div>';
      $('cv').innerHTML = html; return;
    }
    var hrs = hoursFor(c), chainOk = DATA.chain && DATA.chain.intact;
    html += '<div class="qa">'
      + '<div class="q"><div class="k">What happened</div><div class="a">' + esc(c.means || '') + '</div></div>'
      + '<div class="q"><div class="k">Did anyone get in or take anything?</div><div class="a ' + (/^Yes/.test(c.got_in || '') ? 'yes' : 'no') + '">' + esc(c.got_in || '') + '</div></div>'
      + '<div class="q"><div class="k">What InnerLight already did</div><div class="a">' + esc(c.did || '') + '</div></div>'
      + '<div class="q"><div class="k">What you need to do</div><div class="a">' + esc(c.todo || 'Nothing.') + '</div></div>'
      + '<div class="q"><div class="k">When and from where</div><div class="a small">' + esc(story(c)) + '</div></div>'
      + '<div class="q"><div class="k">Time and seals</div><div class="a small">' + hrs.toFixed(1) + ' hours of investigation time on this address. Evidence seals: ' + (chainOk ? 'all ' + plural(DATA.chain.checked, 'record') + ' match.' : (DATA.chain && DATA.chain.intact === false ? 'see the seal note.' : 'no records yet.')) + '</div></div>'
      + '</div>';
    html += sec('s-tl', 'Every record, in order (' + plural(c.total, 'record') + ')', '<p class="small">Newest first. Press a line to see the full record and its seal.</p>' + timeline(c, evLimit || 25), true)
      + sec('s-own', 'Who owns this address', '<div id="own-out"><p class="small">Looks up public records only: the name the address gives itself and the network it belongs to.</p><button class="b" data-look="' + esc(c.ip) + '">Look up ' + esc(c.ip) + '</button></div>')
      + (c.family_words && c.family_words.length ? sec('s-hunt', 'What it was looking for', c.family_words.map(function(f){ return '<p class="para"><b>' + esc(f.name) + '.</b> ' + esc(f.what) + '</p>'; }).join('')) : '')
      + (c.signs && c.signs.length ? sec('s-signs', 'Signs it was a robot', '<ul>' + c.signs.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('') + '</ul>') : '')
      + sec('s-prog', 'Program names it used', '<dl class="kv">' + (c.agents || []).map(function(a){ return '<dt>' + plural(a[1], 'time') + '</dt><dd>' + esc(a[0] || '(none given)') + '</dd>'; }).join('') + '</dl>')
      + sec('s-raw', 'Text copy of every record', '<p class="small">One plain text page with every record in ' + esc(name(c)) + ' and its seal. Good for an email to a lawyer.</p><a class="b" href="/api/admin/security/case.txt?id=' + encodeURIComponent(c.id) + '" target="_blank" rel="noopener">Open the text copy of ' + esc(name(c)) + '</a>');
    $('cv').innerHTML = html;
  }

  // ---------- tools, each in its own window ----------
  var TOOLS = {
    clock: ['Investigation time log', function(){
      var L = LEDGER || {sessions:[]};
      return '<div class="cbox"><div style="font-size:24px;font-weight:900">' + (L.total_hours || 0) + ' hours recorded</div><p class="para">The clock is ' + (L.in_progress ? 'running now.' : 'stopped.') + ' It counts only while this room is open and in view, and never counts a gap of more than 10 minutes.</p>'
        + '<div class="acts">' + (L.in_progress ? '<button class="b stop" data-clock="stop" data-ip="">Stop investigation clock</button>' : '<button class="b go" data-clock="start" data-ip="">Start investigation clock</button>') + '</div></div>'
        + '<div class="cbox">' + ((L.sessions || []).length ? (L.sessions || []).slice(0, 80).map(function(s){ return '<div class="ev"><b>' + esc(s.started) + '</b><br><span class="small">Address ' + esc(s.ip) + ' &middot; ' + Math.round((s.seconds || 0) / 60) + ' min &middot; ended ' + esc(s.ended) + '</span></div>'; }).join('') : '<p class="small">No sessions yet.</p>') + '</div>'
        + (L.basis ? '<p class="small">' + esc(L.basis) + '</p>' : '');
    }],
    alerts: ['Phone alerts', function(){
      if(!DATA.is_founder) return '<div class="cbox"><p class="para">Only the founder can change phone alerts.</p></div>';
      return '<div class="cbox"><label class="switch"><input type="checkbox" id="pushToggle"' + (DATA.push_act_now ? ' checked' : '') + (DATA.pushover_ready ? '' : ' disabled') + '> Send "Act now" matters to my phone right away</label>'
        + '<p class="small para">' + (DATA.pushover_ready ? 'Alerts go through Pushover to your iPhone, at most one of each kind an hour.' : 'Pushover is not set up, so this switch is off. Its two keys go in Render: InnerLight service > Environment > PUSHOVER_APP_TOKEN and PUSHOVER_USER_KEY.') + '</p></div>';
    }],
    records: ['Raw records and archives', function(){
      var ar = DATA.archives || [];
      return '<div class="cbox"><p class="para">Every sealed record, with the network owner looked up, as one file a lawyer or expert can read.</p><a class="b" href="/api/admin/legal/evidence?enrich=1" target="_blank" rel="noopener">Open all raw records</a></div>'
        + '<div class="cbox"><p class="para"><b>Older records.</b> ' + (ar.length ? ('When the live file grows large, older sealed records move into an archive file. ' + plural(ar.length, 'archive file') + ' saved:') : 'All saved records are still in the live file. There are no archives yet.') + '</p>'
        + ar.map(function(a){ return DATA.is_founder ? '<a class="b" style="margin:4px 0" href="/api/admin/security/archive/' + encodeURIComponent(a.name) + '">Download ' + esc(a.name) + '</a>' : '<p class="small">' + esc(a.name) + '</p>'; }).join('') + '</div>';
    }],
    watching: ['What the room watches for', function(){
      return '<div class="cbox">' + (DATA.watching || []).map(function(w){ return '<div class="chk"><span class="dot y">&#10003;</span><div>' + esc(w) + '</div></div>'; }).join('') + '</div>';
    }],
    kb: ['How each defense works', function(){
      var kb = DATA.kb || {};
      return Object.keys(kb).map(function(k, i){ var x = kb[k];
        return sec('kb-' + i, esc(x.name), '<p class="para"><b>What it is.</b> ' + esc(x.what) + '</p><p class="para"><b>What attackers want.</b> ' + esc(x.attacker_goal) + '</p><p class="para"><b>Why it is there.</b> ' + esc(x.why_up) + '</p><p class="para"><b>The harm it prevents.</b> ' + esc(x.harm_prevented) + '</p><p class="para"><b>What happens.</b> ' + esc(x.our_response) + '</p>');
      }).join('') || '<div class="empty">None.</div>';
    }],
    words: ['Words explained', function(){
      return '<div class="cbox">' + (DATA.glossary || []).map(function(g){ return '<p class="para"><b>' + esc(g[0]) + '.</b> ' + esc(g[1]) + '</p>'; }).join('') + '</div>';
    }],
    keys: ['Keyboard shortcuts', function(){
      return '<div class="cbox"><dl class="kv"><dt>A</dt><dd>Show the cases to act on now</dd><dt>L</dt><dd>Show the cases to look at today</dd><dt>/</dt><dd>Find an address or case number</dd><dt>Left and right arrows</dt><dd>Previous and next case, when a case is open</dd><dt>Esc</dt><dd>Close the open window</dd></dl></div>';
    }]
  };

  // ---------- opening and closing (phone Back closes) ----------
  function showView(which){
    $('caseView').hidden = which !== 'case'; $('toolView').hidden = which !== 'tool';
    document.body.classList.toggle('lock', !!which);
    $('main').setAttribute('aria-hidden', which ? 'true' : 'false');
  }
  function openCase(id, push){
    var c = byId(id); if(!c) return false;
    TOOL = null; OPEN = c; JUST = null; renderCase(c); showView('case'); $('cv').scrollTop = 0;
    if(push !== false && location.hash !== '#case-' + id) history.pushState({c:id}, '', '#case-' + id);
    var t = $('caseView').querySelector('[data-close]'); if(t) t.focus();
    return true;
  }
  function openTool(k, push){
    if(!TOOLS[k]) return; OPEN = null; TOOL = k;
    $('tv-title').textContent = TOOLS[k][0]; $('tv').innerHTML = TOOLS[k][1](); showView('tool'); $('tv').scrollTop = 0;
    if(push !== false && location.hash !== '#tool-' + k) history.pushState({t:k}, '', '#tool-' + k);
  }
  function closeAll(fromPop){
    var was = OPEN; OPEN = null; TOOL = null; showView(null);
    if(!fromPop && /^#(case|tool)-/.test(location.hash)) history.back();
    if(was){ var el = document.querySelector('[data-open="' + was.id + '"]'); if(el) el.focus(); }
  }
  function route(fromPop){
    var h = location.hash;
    if(h.indexOf('#case-') === 0){ if(!openCase(h.slice(6), false)) closeAll(true); }
    else if(h.indexOf('#tool-') === 0) openTool(h.slice(6), false);
    else { if(OPEN || TOOL) closeAll(true);
      if(h === '#act' || h === '#look'){ history.replaceState(null, '', location.pathname); setFilter(h.slice(1), null, true); } }
  }
  window.addEventListener('popstate', function(){ route(true); });
  function stepCase(d){ var nav = navList(), i = nav.indexOf(OPEN) + d; if(nav[i]){ history.replaceState({c:nav[i].id}, '', '#case-' + nav[i].id); OPEN = nav[i]; JUST = null; renderCase(OPEN); $('cv').scrollTop = 0; } }
  document.addEventListener('keydown', function(e){
    if(e.key === 'Escape' && (OPEN || TOOL)){ closeAll(); return; }
    var typing = /INPUT|TEXTAREA/.test((e.target && e.target.tagName) || '');
    if(typing || e.metaKey || e.ctrlKey || e.altKey) return;
    if(OPEN && e.key === 'ArrowRight'){ stepCase(1); return; }
    if(OPEN && e.key === 'ArrowLeft'){ stepCase(-1); return; }
    if(OPEN || TOOL || !DATA) return;
    if(e.key === 'a' || e.key === 'A'){ setFilter('act', null, true); }
    else if(e.key === 'l' || e.key === 'L'){ setFilter('look', null, true); }
    else if(e.key === '/'){ e.preventDefault(); $('search').focus(); }
  });

  // ---------- loading ----------
  function number(cases){
    var byFirst = cases.slice().sort(function(a,b){ return new Date(a.first) - new Date(b.first); });
    byFirst.forEach(function(c, i){ c.num = i + 1; });
    return cases;
  }
  function loadLedger(){
    return get('/api/admin/legal/ledger').then(function(l){
      LEDGER = l || {};
      var live = (l && l.sessions || []).filter(function(s){ return s.ended === 'in progress'; })[0];
      LEDGER.live_ip = live ? (live.ip === '(general)' ? '' : live.ip) : null;
      if(DATA) renderLegal();
      if(OPEN) renderCase(OPEN); else if(TOOL === 'clock') $('tv').innerHTML = TOOLS.clock[1]();
    }).catch(function(){ LEDGER = null; if(DATA) renderLegal(); });
  }
  function load(){
    return get('/api/admin/security/room?range=' + RANGE).then(function(d){
      if(d && d.error){ $('checkList').innerHTML = '<p class="para">Please sign in to The Watch again.</p>'; return; }
      DATA = d; CASES = number(d.cases || []); LOOKED = {}; NOTES = d.notes || {}; LOADED_AT = Date.now(); SEAL = undefined;
      renderAll();
      if(OPEN){ var still = byId(OPEN.id); if(still){ OPEN = still; renderCase(still); } }
      else if(!TOOL) route(true);
    }).catch(function(){ $('checkList').innerHTML = '<p class="para">The room could not load. Reload the page to try again.</p>'; });
  }

  // ---------- presses ----------
  document.addEventListener('click', function(ev){
    var t = ev.target.closest('button, a'); if(!t) return;
    if(t.id === 'theme'){ var nt = document.documentElement.getAttribute('data-theme') === 'day' ? 'night' : 'day'; document.documentElement.setAttribute('data-theme', nt); try{ localStorage.setItem('il-sec-theme', nt); }catch(e){} themeLabel(); return; }
    if(t.hasAttribute('data-open')){ var oid = t.getAttribute('data-open');
      if(OPEN){ var oc = byId(oid); if(oc){ history.replaceState({c:oid}, '', '#case-' + oid); OPEN = oc; JUST = null; renderCase(oc); $('cv').scrollTop = 0; } return; }
      openCase(oid); return; }
    if(t.hasAttribute('data-close')){ closeAll(); return; }
    if(t.id === 'cv-prev' || t.id === 'cv-next'){ stepCase(t.id === 'cv-next' ? 1 : -1); return; }
    if(t.hasAttribute('data-tool')){ openTool(t.getAttribute('data-tool')); return; }
    if(t.hasAttribute('data-filter')){ var fk = t.getAttribute('data-filter'); if(fk === 'all'){ QUERY = ''; $('search').value = ''; } setFilter(FILTER.k === fk && fk !== 'all' ? 'all' : fk, null, true); return; }
    if(t.hasAttribute('data-ipf')){ if(OPEN || TOOL) closeAll(); setFilter('ip', {v:t.getAttribute('data-ipf')}); return; }
    if(t.hasAttribute('data-bucket')){ var a = DATA.activity, i = +t.getAttribute('data-bucket'), s = (a.start + i * a.step) * 1000;
      if(FILTER.k === 'time' && FILTER.a === s) setFilter('all'); else setFilter('time', {a:s, b:s + a.step * 1000}); return; }
    if(t.hasAttribute('data-page')){ PAGE += +t.getAttribute('data-page'); renderBoard(); return; }
    if(t.hasAttribute('data-fix')){ var fx = t.getAttribute('data-fix'); OPENFIX[fx] = !OPENFIX[fx]; var fe = $('fix-' + fx); if(fe) fe.hidden = !OPENFIX[fx]; return; }
    if(t.hasAttribute('data-showpass')){ SHOWPASS = !SHOWPASS; renderChecks(); return; }
    if(t.hasAttribute('data-recheck')){ t.disabled = true; t.textContent = 'Checking\u2026';
      load().then(function(){ var bad = (DATA.checks || []).filter(function(x){ return !x.ok; });
        toast('Checked again at ' + when(DATA.checked_at, false) + '. ' + (bad.length ? plural(bad.length, 'check') + (bad.length === 1 ? ' needs' : ' need') + ' you.' : 'Every check passes.')); }); return; }
    if(t.hasAttribute('data-sec')){ var sc = t.parentNode; sc.classList.toggle('open'); t.setAttribute('aria-expanded', sc.classList.contains('open') ? 'true' : 'false'); return; }
    if(t.hasAttribute('data-ev')){ var e = t.parentNode; e.classList.toggle('open'); t.setAttribute('aria-expanded', e.classList.contains('open') ? 'true' : 'false'); return; }
    if(t.hasAttribute('data-moreev')){ renderCase(OPEN, 100000); return; }
    if(t.hasAttribute('data-r')){ RANGE = t.getAttribute('data-r'); [].forEach.call(document.querySelectorAll('#range button'), function(b){ b.classList.toggle('on', b === t); }); FILTER = {k:'all'}; PAGE = 0; load(); return; }
    if(t.hasAttribute('data-tell')){ var box = $('tell-' + t.getAttribute('data-tell')); if(box){ box.hidden = !box.hidden; if(!box.hidden){ var ta = box.querySelector('textarea'); if(ta) ta.focus(); } } return; }
    if(t.hasAttribute('data-tellsave')){ var tid = t.getAttribute('data-tellsave'), txt = ($('tt-' + tid) || {}).value || '';
      if(!txt.trim()){ toast('Type what you want to tell The Watch first.'); return; }
      post('/api/admin/security/review', {id:tid, note:txt}).then(function(r){
        if(!r || r.error){ toast('That did not save. Try again.'); return; }
        (NOTES[tid] = NOTES[tid] || []).push(r.note || {text:txt, at:new Date().toISOString()});
        toast('Saved. The Watch keeps this with the record, dated.');
        if(OPEN) renderCase(OPEN); renderChecks();
      }).catch(function(){ toast('That did not save. Try again.'); });
      return; }
    if(t.hasAttribute('data-pack')){ // making a package is investigation work: start the clock on this address first
      var pc = byId(t.getAttribute('data-pack'));
      if(pc && !pc.seal && !(LEDGER && LEDGER.in_progress)){ ev.preventDefault(); var href = t.getAttribute('href');
        post('/api/admin/legal/investigation', {action:'start', ip:pc.ip, note:'Attorney package for ' + name(pc)}).then(loadLedger).then(function(){ location.href = href; }, function(){ location.href = href; }); }
      return;
    }
    if(t.hasAttribute('data-clock')){
      var act = t.getAttribute('data-clock'), ip = t.getAttribute('data-ip') || '';
      var body = {action:act}; if(act === 'start'){ body.ip = ip; body.note = ip ? ('Work on ' + (OPEN ? name(OPEN) : 'address') + ', ' + ip) : 'General security work'; }
      post('/api/admin/legal/investigation', body).then(function(r){
        toast(act === 'start' ? (r && r.already ? 'The clock was already running.' : 'Clock started' + (ip ? ' for ' + ip : '') + '.') : 'Clock stopped.');
        return loadLedger();
      }).catch(function(){ toast('The clock could not be reached. Try again.'); });
      return;
    }
    if(t.hasAttribute('data-done') || t.hasAttribute('data-me') || t.hasAttribute('data-undo')){
      var id = t.getAttribute('data-done') || t.getAttribute('data-me') || t.getAttribute('data-undo'), undo = t.hasAttribute('data-undo'), me = t.hasAttribute('data-me');
      post('/api/admin/security/review', {id:id, was_me:me, undo:undo}).then(function(){
        var c = byId(id);
        if(c){ if(undo){ c.reviewed = null; if(c.seal) DATA.chain.reviewed = null; delete LOOKED[id]; JUST = null; }
          else { LOOKED[id] = {was_me:me}; c.reviewed = {was_me:me}; if(c.seal) DATA.chain.reviewed = {was_me:false}; JUST = id; } }
        toast(undo ? name(c) + ' is marked new again.' : (me ? 'Saved: ' + name(c) + ' was you.' : name(c) + ' marked as looked at.'));
        var y = OPEN ? $('cv').scrollTop : 0;
        renderChecks(); renderNums(); renderBoard(); if(OPEN){ OPEN = byId(OPEN.id) || OPEN; renderCase(OPEN); $('cv').scrollTop = y; }
      }).catch(function(){ toast('That did not save. Try again.'); });
      return;
    }
    if(t.hasAttribute('data-look')){
      var lip = t.getAttribute('data-look'); t.disabled = true; t.textContent = 'Looking up ' + lip + '\u2026';
      get('/api/admin/security/lookup?ip=' + encodeURIComponent(lip)).then(function(o){
        var out = $('own-out'); if(!out) return;
        if(o.error){ out.innerHTML = '<p class="para">' + esc(o.message || 'The lookup did not work. Try again later.') + '</p>'; return; }
        out.innerHTML = '<dl class="kv"><dt>Network owner</dt><dd>' + esc(o.org || 'Not listed') + '</dd><dt>Network</dt><dd>' + esc(o.network || 'Not listed') + '</dd>'
          + '<dt>Name it gives itself</dt><dd>' + esc(o.name || 'None') + (o.name ? (o.name_confirmed ? ' (checked both ways)' : ' (could not be confirmed)') : '') + '</dd>'
          + (o.real_crawler ? '<dt>Real search engine?</dt><dd>Yes, a real ' + esc(o.real_crawler) + ' robot</dd>' : '')
          + '<dt>Looked up</dt><dd>' + esc(when(o.looked_up)) + '</dd></dl><p class="small para">An address is a lead, not a person. Only a court order to the network owner can name who used it.</p>';
      }).catch(function(){ t.disabled = false; t.textContent = 'Try the lookup again'; });
      return;
    }
  });
  $('search').addEventListener('input', function(){ QUERY = this.value.trim(); PAGE = 0; if(DATA) renderBoard(); });
  document.addEventListener('change', function(ev){
    if(ev.target.id === 'pushToggle'){ var on = ev.target.checked;
      post('/api/admin/security/settings', {push_act_now:on}).then(function(r){ DATA.push_act_now = !!(r && r.push_act_now); renderSide(); toast(DATA.push_act_now ? 'Phone alerts on.' : 'Phone alerts off.'); }).catch(function(){ toast('That did not save.'); }); }
  });
  function themeLabel(){ $('theme').textContent = document.documentElement.getAttribute('data-theme') === 'day' ? 'Night colors' : 'Day colors'; }
  themeLabel();
  // the clock counts only while this room is open and in view
  setInterval(function(){ if(LEDGER && LEDGER.in_progress && !document.hidden) post('/api/admin/legal/investigation', {action:'tick'}).catch(function(){}); }, 60000);
  setInterval(function(){ if(!document.hidden && !OPEN && !TOOL) load(); else liveLine(); }, 90000);
  setInterval(liveLine, 20000);
  load().then(loadLedger);
})();
</script>
</body></html>
