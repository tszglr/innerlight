/* Zenisys nature: the real sound of the place in the photograph.
 *
 * Every welcome photo has its own soundscape, made from real field recordings
 * (free to use, credits in audio/nature/CREDITS.txt): garden birds and light
 * wind, the Pacific surf, wind in the treetops, evening birds, rain drops,
 * mist, and night crickets. It starts on the person's very first tap anywhere
 * on the page (iPhone allows sound only after a tap), fades in over a few
 * seconds, and changes with the photo. When the music begins it steps back
 * and stays softly underneath.
 *
 * Dec 23, 2026: the sound no longer stops when the language changes. On iPhone,
 * a spoken line in another language (the phone's own voice) can interrupt the
 * page's sound; the sound now heals itself after any interruption. And a
 * visitor can pick one or more nature sounds that play together (the leaf
 * button opens the choices); "The sound of the photo" follows the photo.
 *
 * window.ZN = { setPhoto(src), start(), toStory(), setMuted(bool), toggle(),
 *               setLevel(db), setUnder(db), scene(), state(), heal(),
 *               choose(list), openPicker() }
 */
(function(){
  'use strict';
  if (window.ZN) return;
  var BASE = '/audio/nature/';
  // Each soundscape is a two-minute loop, already mixed soft and even.
  var SCENES = ['garden','coast_garden','pacific','canopy','evening','rain','mist','night'];
  // Which soundscape belongs to which photograph (by file name).
  var PHOTO = {
    photo_1_rosemary:'garden', photo_5_sunflower:'garden', photo_8_lettuce:'garden',
    photo_10_pepper:'garden', photo_11_red_pepper:'garden', photo_12_sunflowers:'garden',
    photo_17_pumpkin_garden:'garden', photo_19_bougainvillea:'garden', photo_22_chilis:'garden',
    photo_21_peaches:'coast_garden',
    photo_9_wave:'pacific',
    photo_16_canopy_sky:'canopy', photo_20_trunks_fronds:'canopy', photo_4_moon_day:'canopy',
    photo_2_sunset_trees:'evening', photo_6_golden_horizon:'evening',
    photo_24_lavender_drops:'rain',
    photo_23_rosemary_mist:'mist',
    // Dec 25 2026, founder's word: crickets left off until the new nature
    // sounds are ready, so the night photos carry the soft wind for now.
    photo_3_moon_night:'canopy', photo_7_moon_leaves:'canopy', photo_13_pine_stars:'canopy', photo_14_moon_haze:'canopy'
  };
  function sceneFor(src){
    var b = String(src || '').split('?')[0].split('/').pop().replace(/\.(jpe?g|webp|png|avif)$/i, '');
    b = b.replace(/_light$/, '');
    if (PHOTO[b]) return PHOTO[b];
    var m = b.match(/^gen_(photo_\d+_[a-z_]+?)_(dawn|dusk|golden|dream|moonlight)$/);
    if (m) {
      if (m[2] === 'moonlight') return 'canopy';   // crickets off for now (Dec 25)
      if (m[2] === 'dusk') return 'evening';
      return PHOTO[m[1]] || 'garden';
    }
    return 'garden';
  }

  // Levels, in decibels, relative to the soundscape file (files sit near -28 LUFS).
  // These are starting points for the founder to tune in the studio.
  var cfg = { level: 0, under: -9, fadeIn: 5, change: 4, loopXf: 3 };
  var KEY = 'il_nature';
  var ctx = null, master = null, under = null, started = false, muted = false, inStory = false, musicMuted = false, startedAt = 0;
  var wantScene = 'garden';
  try { muted = sessionStorage.getItem(KEY) === 'off'; } catch(e){}

  function dbg(x){ return Math.pow(10, x / 20); }
  function now(){ return ctx ? ctx.currentTime : 0; }
  function ramp(param, to, secs){
    try {
      var t = now(); param.cancelScheduledValues(t);
      param.setValueAtTime(param.value, t);
      param.linearRampToValueAtTime(to, t + Math.max(0.02, secs));
    } catch(e){ try { param.value = to; } catch(_){} }
  }
  // equal-power curves for a smooth handover between two copies of a loop
  function curve(up, n){
    var c = new Float32Array(n || 64);
    for (var i = 0; i < c.length; i++) {
      var x = i / (c.length - 1);
      c[i] = up ? Math.sin(x * Math.PI / 2) : Math.cos(x * Math.PI / 2);
    }
    return c;
  }
  function fadeCurve(param, up, secs){
    try {
      var t = now(); param.cancelScheduledValues(t);
      param.setValueCurveAtTime(curve(up), t, Math.max(0.05, secs));
    } catch(e){ ramp(param, up ? 1 : 0, secs); }
  }

  function buildCtx(){
    if (ctx) return true;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    try { ctx = new AC(); } catch(e){ ctx = null; return false; }
    master = ctx.createGain(); master.gain.value = 0;
    under = ctx.createGain(); under.gain.value = 1;
    master.connect(under); under.connect(ctx.destination);
    return true;
  }
  // Two decks, each with two copies of the loop. All four players are woken
  // inside the first tap, then only their file changes, which iPhone allows.
  var decks = [], live = 0, busy = false;
  function makeEl(){
    var el = new Audio();
    el.preload = 'auto';
    el.crossOrigin = 'anonymous';
    el.setAttribute('playsinline', '');
    return el;
  }
  function deck(){ return { scene: null, els: [makeEl(), makeEl()], gs: [null, null], sg: null, act: 0, wired: false }; }
  decks = [deck(), deck()];
  // Extra sounds a visitor picked to play along with the first one.
  var layers = {}, choice = [];
  try { choice = JSON.parse(sessionStorage.getItem('il_nature_pick') || '[]') || []; } catch(e){ choice = []; }
  choice = choice.filter(function(x){ return SCENES.indexOf(x) >= 0; }).slice(0, 3);
  if (choice.length) wantScene = choice[0];
  function wire(d){
    if (d.wired || !ctx) return;
    try {
      d.sg = ctx.createGain(); d.sg.gain.value = 0; d.sg.connect(master);
      for (var i = 0; i < 2; i++) {
        d.gs[i] = ctx.createGain(); d.gs[i].gain.value = i === 0 ? 1 : 0;
        ctx.createMediaElementSource(d.els[i]).connect(d.gs[i]); d.gs[i].connect(d.sg);
      }
      d.wired = true;
    } catch(e){ d.wired = false; }
  }
  function load(d, scene){
    d.scene = scene; d.act = 0;
    for (var i = 0; i < 2; i++) {
      var el = d.els[i];
      if (String(el.src).indexOf('/' + scene + '.mp3') === -1) { el.src = BASE + scene + '.mp3'; try { el.load(); } catch(e){} }
      try { el.currentTime = 0; } catch(e){}
      if (d.gs[i]) d.gs[i].gain.value = i === 0 ? 1 : 0;
    }
  }
  function playEl(el){
    try { var pr = el.play(); if (pr && pr.catch) pr.catch(function(){}); } catch(e){}
  }
  function wakeQuietly(el){
    try { var pr = el.play(); if (pr && pr.then) pr.then(function(){ try { el.pause(); el.currentTime = 0; } catch(e){} }).catch(function(){}); }
    catch(e){}
  }

  // Keep each loop going forever: a few seconds before one copy ends, the
  // other starts from the beginning and they trade places smoothly.
  function tick(){
    if (!started || busy) return;
    var d = decks[live]; if (!d.scene) return;
    var el = d.els[d.act], d0 = el.duration;
    if (!d0 || !isFinite(d0) || el.paused) return;
    if (d0 - el.currentTime > cfg.loopXf + 0.6) return;   // finish the handover before the end
    busy = true;
    var nxI = 1 - d.act, nx = d.els[nxI];
    try { nx.currentTime = 0; } catch(e){}
    playEl(nx);
    if (d.gs[0]) { fadeCurve(d.gs[nxI].gain, true, cfg.loopXf); fadeCurve(d.gs[d.act].gain, false, cfg.loopXf); }
    var oldI = d.act; d.act = nxI;
    setTimeout(function(){ try { if (d.act !== oldI) d.els[oldI].pause(); } catch(e){} busy = false; }, cfg.loopXf * 1000 + 200);
  }
  function tickLayer(L){
    if (!started || L.busy) return;
    var el = L.els[L.act], d0 = el.duration;
    if (!d0 || !isFinite(d0) || el.paused) return;
    if (d0 - el.currentTime > cfg.loopXf + 0.6) return;
    L.busy = true;
    var nxI = 1 - L.act, nx = L.els[nxI];
    try { nx.currentTime = 0; } catch(e){}
    playEl(nx);
    if (L.gs[0]) { fadeCurve(L.gs[nxI].gain, true, cfg.loopXf); fadeCurve(L.gs[L.act].gain, false, cfg.loopXf); }
    var oldI = L.act; L.act = nxI;
    setTimeout(function(){ try { if (L.act !== oldI) L.els[oldI].pause(); } catch(e){} L.busy = false; }, cfg.loopXf * 1000 + 200);
  }
  setInterval(function(){ tick(); for (var k in layers) tickLayer(layers[k]); }, 200);

  function switchTo(scene){
    var d = decks[live];
    if (d.scene === scene) return;
    if (!started) { load(d, scene); return; }
    var nxI = 1 - live, nd = decks[nxI];
    load(nd, scene);
    playEl(nd.els[0]);
    if (nd.sg && d.sg) { fadeCurve(nd.sg.gain, true, cfg.change); fadeCurve(d.sg.gain, false, cfg.change); }
    live = nxI;
    setTimeout(function(){ if (live !== nxI) return; try { d.els[0].pause(); d.els[1].pause(); } catch(e){} d.scene = null; }, cfg.change * 1000 + 300);
  }
  function applyLevel(secs){
    if (!master) return;
    var n = 1 + Object.keys(layers).length;          // sounds playing together
    ramp(master.gain, (muted || musicMuted) ? 0 : dbg(cfg.level) / Math.sqrt(n), secs == null ? 1 : secs);
  }
  function addLayer(scene){
    if (layers[scene] || !ctx) return;
    var L = { scene: scene, els: [makeEl(), makeEl()], gs: [null, null], sg: null, act: 0, busy: false };
    try {
      L.sg = ctx.createGain(); L.sg.gain.value = 0; L.sg.connect(master);
      for (var i = 0; i < 2; i++) {
        L.els[i].src = BASE + scene + '.mp3';
        L.gs[i] = ctx.createGain(); L.gs[i].gain.value = i === 0 ? 1 : 0;
        ctx.createMediaElementSource(L.els[i]).connect(L.gs[i]); L.gs[i].connect(L.sg);
      }
    } catch(e){ return; }
    layers[scene] = L;
    playEl(L.els[0]); wakeQuietly(L.els[1]);
    fadeCurve(L.sg.gain, true, cfg.change);
  }
  function dropLayer(scene){
    var L = layers[scene]; if (!L) return;
    delete layers[scene];
    try { fadeCurve(L.sg.gain, false, cfg.change); } catch(e){}
    setTimeout(function(){ try { L.els[0].pause(); L.els[1].pause(); L.els[0].removeAttribute('src'); L.els[1].removeAttribute('src'); } catch(e){} }, cfg.change * 1000 + 300);
  }
  // Pick the sounds: [] = the sound of the photo; otherwise up to 3 play together.
  function choose(list){
    choice = (list || []).filter(function(x){ return SCENES.indexOf(x) >= 0; }).slice(0, 3);
    try { sessionStorage.setItem('il_nature_pick', JSON.stringify(choice)); } catch(e){}
    if (!started) start();
    var main = choice.length ? choice[0] : wantPhoto;
    wantScene = main;
    switchTo(main);
    var keep = choice.slice(1);
    Object.keys(layers).forEach(function(k){ if (keep.indexOf(k) < 0 || k === main) dropLayer(k); });
    keep.forEach(function(k){ if (k !== main) addLayer(k); });
    applyLevel(1.5);
    paintPicker();
  }
  // After anything interrupts the page's sound (on iPhone, the phone's own
  // voice speaking another language can do this), bring it back.
  function heal(){
    if (!started || muted || musicMuted || !ctx) return;
    try { if (ctx.state !== 'running') { var p = ctx.resume(); if (p && p.catch) p.catch(function(){}); } } catch(e){}
    var d = decks[live];
    if (d.scene) { var el = d.els[d.act]; if (el && el.paused && !busy) playEl(el); }
    for (var k in layers) { var L = layers[k], le = L.els[L.act]; if (le && le.paused && !L.busy) playEl(le); }
  }
  setInterval(heal, 1500);
  function applyUnder(secs){
    if (!under) return;
    ramp(under.gain, inStory ? dbg(cfg.under) : 1, secs == null ? 4 : secs);
  }

  // The first tap anywhere on the page starts the sound of the place.
  function start(){
    if (started) { try { if (ctx && ctx.state !== 'running') ctx.resume(); } catch(e){} return; }
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch(e){}
    if (!buildCtx()) return;
    try { if (ctx.state !== 'running') ctx.resume(); } catch(e){}
    started = true; startedAt = Date.now();
    try { ctx.onstatechange = function(){ if (ctx.state !== 'running') setTimeout(heal, 400); }; } catch(e){}
    wire(decks[0]); wire(decks[1]);
    var d = decks[live], o = decks[1 - live];
    if (!d.scene) load(d, wantScene);
    if (!o.scene) { o.els[0].src = d.els[0].src; o.els[1].src = d.els[0].src; }
    playEl(d.els[0]); wakeQuietly(d.els[1]); wakeQuietly(o.els[0]); wakeQuietly(o.els[1]);
    o.scene = null;
    if (d.sg) d.sg.gain.value = 1;
    choice.slice(1).forEach(function(k){ if (k !== d.scene) addLayer(k); });
    applyLevel(cfg.fadeIn);
    paintButton();
  }
  function onFirst(){
    start();
    if (started) {
      ['pointerup','touchend','click','keydown'].forEach(function(t){ document.removeEventListener(t, onFirst, true); });
    }
  }
  ['pointerup','touchend','click','keydown'].forEach(function(t){ document.addEventListener(t, onFirst, true); });
  ['pointerup','touchend'].forEach(function(t){ document.addEventListener(t, function(){ if (started) heal(); }, true); });
  document.addEventListener('visibilitychange', function(){
    if (!document.hidden) heal();
  });
  window.addEventListener('pageshow', function(){ heal(); });

  var wantPhoto = 'garden';
  function setPhoto(src){
    wantPhoto = sceneFor(src);
    if (choice.length) return;          // the visitor picked their own sounds
    wantScene = wantPhoto;
    switchTo(wantScene);
  }
  function setMuted(m){
    muted = !!m;
    try { sessionStorage.setItem(KEY, muted ? 'off' : 'on'); } catch(e){}
    if (!muted && !started) start();
    applyLevel(muted ? 0.8 : 2);
    if (!muted) heal();
    paintButton();
  }
  // ---- The choices panel (opens from the leaf button) ----
  function L10(k, en){ try { var t = window._ilux ? window._ilux('zn.' + k) : null; return t || en; } catch(e){ return en; } }
  var EN = { title:'Nature sounds', help:'Pick one or more. They play together.', auto:'The sound of the photo',
    on:'Sound on', off:'Sound off', close:'Done', garden:'Garden birds', coast_garden:'Birds by the sea',
    pacific:'Ocean waves', canopy:'Wind in the trees', evening:'Evening birds', rain:'Rain on leaves',
    mist:'Morning mist', night:'Night crickets' };
  var ICON = { garden:'&#128038;', coast_garden:'&#127754;', pacific:'&#127754;', canopy:'&#127795;', evening:'&#127751;',
    rain:'&#127783;', mist:'&#127787;', night:'&#127769;' };
  ICON.coast_garden = '&#128036;';
  function esc(t){ return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;'); }
  function buildPicker(){
    var p = document.getElementById('zn-picker');
    if (p) return p;
    p = document.createElement('div'); p.id = 'zn-picker'; p.setAttribute('role', 'dialog');
    p.style.cssText = 'position:fixed;z-index:99990;top:calc(env(safe-area-inset-top,0px) + 60px);right:10px;left:10px;max-width:420px;margin-left:auto;'
      + 'background:#ffffff;color:#1b2559;border-radius:18px;box-shadow:0 18px 44px -16px rgba(27,37,89,.45);padding:12px 12px 14px;display:none;'
      + 'font-family:inherit;border-top:5px solid #2f6bff;';
    document.body.appendChild(p);
    p.addEventListener('click', function(ev){
      var b = ev.target.closest ? ev.target.closest('[data-zn]') : null; if (!b) return;
      var a = b.getAttribute('data-zn');
      if (a === 'close') { p.style.display = 'none'; return; }
      if (a === 'power') { setMuted(!muted); paintPicker(); return; }
      if (muted) setMuted(false);
      if (a === 'auto') { choose([]); return; }
      var next = choice.slice(), i = next.indexOf(a);
      if (i >= 0) next.splice(i, 1); else { next.push(a); if (next.length > 3) next.shift(); }
      choose(next);
    });
    return p;
  }
  function paintPicker(){
    var p = document.getElementById('zn-picker'); if (!p || p.style.display === 'none') return;
    var tile = function(key, label, icon, on){
      return '<button type="button" data-zn="' + key + '" aria-pressed="' + (on ? 'true' : 'false') + '" style="display:flex;align-items:center;gap:8px;'
        + 'text-align:left;padding:11px 10px;border-radius:14px;border:2px solid ' + (on ? '#6a3df0' : '#d6defa') + ';background:' + (on ? '#efeaff' : '#f6f8ff')
        + ';color:#1b2559;font-size:15px;font-weight:' + (on ? '800' : '600') + ';cursor:pointer;font-family:inherit;min-height:48px;">'
        + '<span aria-hidden="true" style="font-size:20px;">' + icon + '</span><span>' + esc(label) + '</span></button>';
    };
    var h = '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">'
      + '<button type="button" data-zn="power" style="flex:1;padding:10px;border-radius:999px;border:0;font-weight:800;font-size:15px;cursor:pointer;font-family:inherit;'
      + 'background:' + (muted ? '#e8eeff' : 'linear-gradient(90deg,#2f6bff,#6a3df0)') + ';color:' + (muted ? '#1b2559' : '#fff') + ';">'
      + esc(muted ? L10('off', EN.off) : L10('on', EN.on)) + '</button>'
      + '<button type="button" data-zn="close" style="padding:10px 16px;border-radius:999px;border:2px solid #d6defa;background:#fff;color:#1b2559;font-weight:700;font-size:15px;cursor:pointer;font-family:inherit;">'
      + esc(L10('close', EN.close)) + '</button></div>'
      + '<div style="font-weight:800;font-size:17px;margin:4px 2px 2px;">' + esc(L10('title', EN.title)) + '</div>'
      + '<div style="font-size:13.5px;color:#4a5578;margin:0 2px 8px;">' + esc(L10('help', EN.help)) + '</div>'
      + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">'
      + tile('auto', L10('auto', EN.auto), '&#128247;', !choice.length);
    SCENES.forEach(function(k){ h += tile(k, L10(k, EN[k]), ICON[k], choice.indexOf(k) >= 0); });
    p.innerHTML = h + '</div>';
    p.setAttribute('aria-label', L10('title', EN.title));
  }
  function openPicker(){
    var p = buildPicker();
    if (p.style.display === 'block') { p.style.display = 'none'; return; }
    p.style.display = 'block';
    if (!started && !muted) start();
    paintPicker();
  }
  document.addEventListener('pointerdown', function(ev){
    var p = document.getElementById('zn-picker');
    if (!p || p.style.display !== 'block') return;
    if (p.contains(ev.target) || (ev.target.closest && ev.target.closest('#il-nature-btn'))) return;
    p.style.display = 'none';
  }, true);

  function paintButton(){
    var b = document.getElementById('il-nature-btn'); if (!b) return;
    var on = !muted;
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.classList.toggle('off', !on);
  }
  window.ZN = {
    setPhoto: setPhoto,
    start: start,
    toStory: function(){ inStory = true; applyUnder(5); },
    toGate: function(){ inStory = false; applyUnder(2); },
    setMuted: setMuted,
    toggle: function(){ setMuted(!muted); },
    // The leaf button opens the choices (the first tap also starts the sound).
    press: function(){ openPicker(); },
    heal: heal,
    choose: choose,
    openPicker: openPicker,
    choice: function(){ return choice.slice(); },
    // Muting the music quiets the nature sound too; unmuting brings both back.
    follow: function(m){ musicMuted = !!m; applyLevel(musicMuted ? 0.6 : 2); if (!musicMuted) heal(); },
    setLevel: function(db){ cfg.level = Math.max(-40, Math.min(6, +db || 0)); applyLevel(0.5); },
    setUnder: function(db){ cfg.under = Math.max(-40, Math.min(0, +db || 0)); applyUnder(0.5); },
    scene: function(){ return decks[live].scene || wantScene; },
    sceneFor: sceneFor,
    scenes: SCENES.slice(),
    state: function(){ return { started: started, muted: muted, story: inStory, scene: decks[live].scene || wantScene,
      ctx: ctx ? ctx.state : 'none', level: cfg.level, under: cfg.under, choice: choice.slice(), layers: Object.keys(layers) }; }
  };
  try { var gp = document.getElementById('gate-photo'); if (gp && gp.getAttribute('src')) setPhoto(gp.getAttribute('src')); } catch(e){}
  try { paintButton(); } catch(e){}
})();
