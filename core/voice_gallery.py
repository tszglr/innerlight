"""
Voices room (founder only): hear every voice the site offers, in every
language, and hide any voice that does not feel right. Hidden voices are
never offered to anyone. December 15, 2026.
"""

from __future__ import annotations

import threading
import time

try:
    import voice_library as _library
except ImportError:  # imported as core.voice_gallery
    from core import voice_library as _library  # type: ignore

LANG_NAMES = {"en": "English", "es": "Spanish", "zh": "Chinese", "hi": "Hindi", "pa": "Punjabi",
              "bn": "Bengali", "tl": "Tagalog (Filipino)", "sw": "Swahili", "am": "Amharic",
              "ha": "Hausa", "ru": "Russian", "uk": "Ukrainian", "bs": "Bosnian"}

# The site's own "This is the voice I will use." line in each language.
TRY_LINE = {
    "en": "This is the voice I will use.", "es": "Esta es la voz que usaré.",
    "zh": "我将使用这个声音。", "hi": "मैं यही आवाज़ इस्तेमाल करूँगा।", "pa": "ਮੈਂ ਇਹੀ ਆਵਾਜ਼ ਵਰਤਾਂਗਾ।",
    "bn": "আমি এই কণ্ঠই ব্যবহার করব।", "tl": "Ito ang boses na gagamitin ko.",
    "sw": "Hii ndiyo sauti nitakayotumia.", "am": "የምጠቀመው ድምፅ ይህ ነው።",
    "ha": "Wannan ita ce muryar da zan yi amfani da ita.", "ru": "Этим голосом я буду говорить.",
    "uk": "Цим голосом я говоритиму.", "bs": "Ovim glasom ću govoriti.",
}

VOICES_PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Voices &middot; The Watch</title>
<style>
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#0d1330;color:#fff;}
.wrap{max-width:820px;margin:0 auto;padding:18px 16px 60px;}
a.back{color:#9fd8ff;text-decoration:none;font-weight:700;}
h1{font-size:26px;margin:14px 0 4px;}
.lead{color:#dfe6ff;font-size:15px;line-height:1.5;margin:0 0 14px;}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0 16px;}
select,button{font-size:16px;border-radius:12px;border:0;padding:11px 16px;font-weight:700;}
select{background:#fff;color:#1b1f4a;}
button{cursor:pointer;}
.b-sample{background:linear-gradient(90deg,#2fc4c9,#2f6bff);color:#fff;}
.b-try{background:linear-gradient(90deg,#ff5f8f,#ffb800);color:#fff;}
.b-hide{background:#ffffff;color:#5b2fd6;}
.b-show{background:#12b76a;color:#fff;}
.b-refresh{background:linear-gradient(90deg,#6d5df0,#b04dff);color:#fff;}
.count{background:linear-gradient(135deg,#5b3df0,#2f6bff 60%,#00a9c9);border-radius:16px;padding:14px 16px;margin:10px 0;font-size:15px;line-height:1.5;}
details{background:#1a2257;border:1px solid #3b4aa8;border-radius:16px;margin:10px 0;padding:4px 14px;}
summary{cursor:pointer;font-weight:800;font-size:17px;padding:10px 0;}
.v{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;border-top:1px solid #33407f;padding:10px 0;}
.v .who{font-size:16px;font-weight:700;}
.v .who small{display:block;font-weight:500;color:#c9d3ff;font-size:13px;}
.v.hidden .who{opacity:.5;text-decoration:line-through;}
.btns{display:flex;gap:6px;flex-wrap:wrap;}
.btns button{font-size:14px;padding:8px 12px;}
.note{color:#c9d3ff;font-size:13.5px;line-height:1.5;}
#msg{color:#7dffb8;font-weight:700;min-height:20px;}
</style></head><body><div class="wrap">
<a class="back" href="/watch">&larr; The Watch</a>
<h1>Voices</h1>
<p class="lead">Every natural voice the site offers, in each language. Press <b>Sample</b> to hear the speaker's own free sample, or <b>Hear it here</b> to hear the voice say a line on InnerLight. Press <b>Hide</b> on any voice that does not feel right. A hidden voice is never offered to anyone.</p>
<div class="bar">
  <select id="lang"></select>
  <button class="b-refresh" id="refresh">Refresh the voice list</button>
</div>
<div class="count" id="count">Loading&hellip;</div>
<div id="msg"></div>
<div id="list"></div>
<p class="note">Samples cost nothing. <b>Hear it here</b> uses about 30 to 60 voice credits each time. Tongan has no natural voice yet, because no voice service speaks it; the person's own device voice is used.</p>
</div>
<script>
var D=null, cur=null;
function esc(t){return String(t==null?'':t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function stop(){ if(cur){ try{cur.pause();}catch(e){} cur=null; } }
function play(src){ stop(); cur=new Audio(src); cur.play().catch(function(){ msg('This sample could not play.'); }); }
function msg(t){ document.getElementById('msg').textContent=t||''; }
async function load(){
  var r=await fetch('/api/voices/all'); if(r.status===403){ location.href='/admin'; return; }
  D=await r.json();
  var sel=document.getElementById('lang'), keep=sel.value||'en';
  sel.innerHTML=D.langs.map(function(l){return '<option value="'+l.code+'">'+esc(l.name)+' ('+l.count+')</option>';}).join('');
  sel.value=keep; draw();
}
function draw(){
  var code=document.getElementById('lang').value, L=D.langs.find(function(l){return l.code===code;})||D.langs[0];
  var w=0,m=0; L.voices.forEach(function(v){ if(!v.hidden&&!v.broken){ if(v.gender==='female')w++; else if(v.gender==='male')m++; }});
  document.getElementById('count').innerHTML='<b>'+D.total+' voices</b> in '+D.langs.filter(function(l){return l.count;}).length+' languages: '+D.women+' women and '+D.men+' men.<br>'+esc(L.name)+': '+w+' women and '+m+' men offered now.'+(D.built?'<br>List last refreshed '+esc(D.built)+'.':'<br>The list is being built. This takes a minute or two.')+(D.building?' Refreshing now&hellip;':'');
  var groups={}; L.voices.forEach(function(v){ (groups[v.group]=groups[v.group]||[]).push(v); });
  var html=Object.keys(groups).sort(function(a,b){return a.toLowerCase()<b.toLowerCase()?-1:1;}).map(function(g){
    var rows=groups[g].map(function(v){
      var state=v.broken?' (set aside: the service would not speak with it)':(v.hidden?' (hidden)':'');
      return '<div class="v'+(v.hidden||v.broken?' hidden':'')+'"><div class="who">'+esc(v.label)+'<small>'+esc(v.gender==='female'?'Woman':(v.gender==='male'?'Man':'Voice'))+' &middot; '+esc(g)+esc(state)+'</small></div>'
        +'<div class="btns"><button class="b-sample" onclick="sample(\''+esc(v.id)+'\')">Sample</button>'
        +'<button class="b-try" onclick="tryit(\''+esc(v.id)+'\')">Hear it here</button>'
        +(v.hidden?'<button class="b-show" onclick="hide(\''+esc(v.id)+'\',false)">Show</button>':'<button class="b-hide" onclick="hide(\''+esc(v.id)+'\',true)">Hide</button>')+'</div></div>';
    }).join('');
    return '<details open><summary>'+esc(g)+' ('+groups[g].length+')</summary>'+rows+'</details>';
  }).join('');
  document.getElementById('list').innerHTML=html||'<p class="note">No voices for this language yet.</p>';
}
function sample(id){ msg(''); play('/api/voices/sample/'+encodeURIComponent(id)); }
async function tryit(id){
  msg('Making the line…');
  var code=document.getElementById('lang').value;
  var r=await fetch('/api/voices/try',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,lang:code})});
  var d=await r.json();
  if(d.audio_b64){ msg(''); play('data:'+(d.mime||'audio/mpeg')+';base64,'+d.audio_b64); } else msg('The voice service did not answer just now.');
}
async function hide(id,h){
  await fetch('/api/voices/hide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,hidden:h})});
  msg(h?'Hidden. It will not be offered to anyone.':'Shown again.'); load();
}
document.getElementById('lang').onchange=function(){ stop(); msg(''); draw(); };
document.getElementById('refresh').onclick=async function(){
  await fetch('/api/voices/rebuild',{method:'POST'}); msg('Refreshing the list. This takes a minute or two.');
  setTimeout(load,90000);
};
load();
</script></body></html>
"""


def register_voice_gallery(app, G):
    from flask import jsonify, render_template_string, request, Response

    def _auth():
        return G["_has_admin_access"]()

    @app.route("/watch/voices")
    def voices_room():
        if not _auth():
            return render_template_string(G["LOGIN_PAGE"]), 200
        resp = Response(VOICES_PAGE, mimetype="text/html")
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.route("/api/voices/all")
    def voices_all():
        if not _auth():
            return jsonify({"error": "auth"}), 403
        cat = _library.catalog()
        ch = _library.choices()
        langs, total, women, men = [], 0, 0, 0
        for code, name in LANG_NAMES.items():
            vs = []
            for v in cat.get("langs", {}).get(code, []):
                hidden = v["id"] in ch["hidden"]
                broken = v["id"] in ch["broken"]
                vs.append({"id": v["id"], "label": v["label"], "gender": v["gender"],
                           "group": v.get("group") or "", "hidden": hidden, "broken": broken})
                if not hidden and not broken:
                    total += 1
                    women += v["gender"] == "female"
                    men += v["gender"] == "male"
            langs.append({"code": code, "name": name, "count": len(vs), "voices": vs})
        built = cat.get("built") or 0
        return jsonify({"langs": langs, "total": total, "women": women, "men": men,
                        "building": bool(_library._building),
                        "built": time.strftime("%B %d, %Y at %H:%M UTC", time.gmtime(built)) if built else ""})

    @app.route("/api/voices/hide", methods=["POST"])
    def voices_hide():
        if not _auth():
            return jsonify({"error": "auth"}), 403
        d = request.get_json(force=True, silent=True) or {}
        vid = str(d.get("id", ""))[:64]
        if not _library.find(vid):
            return jsonify({"ok": False}), 404
        _library.set_hidden(vid, bool(d.get("hidden")))
        return jsonify({"ok": True})

    @app.route("/api/voices/sample/<vid>")
    def voices_sample(vid):
        if not _auth():
            return jsonify({"error": "auth"}), 403
        audio = _library.preview_audio(vid[:64])
        if not audio:
            return jsonify({"ok": False}), 404
        resp = Response(audio, mimetype="audio/mpeg")
        resp.headers["Cache-Control"] = "private, max-age=3600"
        return resp

    @app.route("/api/voices/try", methods=["POST"])
    def voices_try():
        if not _auth():
            return jsonify({"error": "auth"}), 403
        d = request.get_json(force=True, silent=True) or {}
        vid = str(d.get("id", ""))[:64]
        lang = str(d.get("lang", "en"))[:2]
        if not _library.find(vid) or lang not in TRY_LINE:
            return jsonify({"ok": False}), 404
        return jsonify(G["voice_synthesize"](TRY_LINE[lang], vid, lang))

    @app.route("/api/voices/rebuild", methods=["POST"])
    def voices_rebuild():
        if not _auth():
            return jsonify({"error": "auth"}), 403
        if not _library._building:
            threading.Thread(target=_library.build, name="voice-library", daemon=True).start()
        return jsonify({"ok": True})
