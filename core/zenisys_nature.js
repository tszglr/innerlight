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
 * window.ZN = { setPhoto(src), start(), toStory(), setMuted(bool), toggle(),
 *               setLevel(db), setUnder(db), scene(), state() }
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
    photo_3_moon_night:'night', photo_7_moon_leaves:'night', photo_13_pine_stars:'night', photo_14_moon_haze:'night'
  };
  function sceneFor(src){
    var b = String(src || '').split('?')[0].split('/').pop().replace(/\.(jpe?g|webp|png|avif)$/i, '');
    b = b.replace(/_light$/, '');
    if (PHOTO[b]) return PHOTO[b];
    var m = b.match(/^gen_(photo_\d+_[a-z_]+?)_(dawn|dusk|golden|dream|moonlight)$/);
    if (m) {
      if (m[2] === 'moonlight') return 'night';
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
  setInterval(tick, 200);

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
    ramp(master.gain, (muted || musicMuted) ? 0 : dbg(cfg.level), secs == null ? 1 : secs);
  }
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
    wire(decks[0]); wire(decks[1]);
    var d = decks[live], o = decks[1 - live];
    if (!d.scene) load(d, wantScene);
    if (!o.scene) { o.els[0].src = d.els[0].src; o.els[1].src = d.els[0].src; }
    playEl(d.els[0]); wakeQuietly(d.els[1]); wakeQuietly(o.els[0]); wakeQuietly(o.els[1]);
    o.scene = null;
    if (d.sg) d.sg.gain.value = 1;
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
  document.addEventListener('visibilitychange', function(){
    if (!document.hidden && ctx && ctx.state !== 'running') { try { ctx.resume(); } catch(e){} }
  });

  function setPhoto(src){
    wantScene = sceneFor(src);
    switchTo(wantScene);
  }
  function setMuted(m){
    muted = !!m;
    try { sessionStorage.setItem(KEY, muted ? 'off' : 'on'); } catch(e){}
    if (!muted && !started) start();
    applyLevel(muted ? 0.8 : 2);
    paintButton();
  }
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
    // The leaf button: the tap that first starts the sound leaves it on.
    press: function(){ if (started && Date.now() - startedAt < 800) { paintButton(); return; } setMuted(!muted); },
    // Muting the music quiets the nature sound too; unmuting brings both back.
    follow: function(m){ musicMuted = !!m; applyLevel(musicMuted ? 0.6 : 2); },
    setLevel: function(db){ cfg.level = Math.max(-40, Math.min(6, +db || 0)); applyLevel(0.5); },
    setUnder: function(db){ cfg.under = Math.max(-40, Math.min(0, +db || 0)); applyUnder(0.5); },
    scene: function(){ return decks[live].scene || wantScene; },
    sceneFor: sceneFor,
    scenes: SCENES.slice(),
    state: function(){ return { started: started, muted: muted, story: inStory, scene: decks[live].scene || wantScene,
      ctx: ctx ? ctx.state : 'none', level: cfg.level, under: cfg.under }; }
  };
  try { var gp = document.getElementById('gate-photo'); if (gp && gp.getAttribute('src')) setPhoto(gp.getAttribute('src')); } catch(e){}
  try { paintButton(); } catch(e){}
})();
