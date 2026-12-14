/* Zenisys live music maker.
 * Writes new music while it plays, with recorded instruments (Versilian Community
 * Sample Library, CC0): a Steinway piano, concert harp, soft vibraphone, hand chimes,
 * a quiet pipe organ, bowed psaltery, wine glass, kalimba, an ocean drum and mark trees.
 * Two parts: compose() writes a piece as a list of notes (pure, the same seed always
 * gives the same piece, tested on its own), and Player plays those notes in the browser.
 * Works in the browser (window.ZG) and in node (module.exports) for the tests.
 */
(function (root) {
  'use strict';

  // ---------- seeded randomness ----------
  function rng(seed) {
    var a = (seed >>> 0) || 1;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function choose(r, arr) { return arr[Math.floor(r() * arr.length) % arr.length]; }
  function weighted(r, pairs) {
    var tot = 0, i; for (i = 0; i < pairs.length; i++) tot += pairs[i][1];
    var x = r() * tot;
    for (i = 0; i < pairs.length; i++) { x -= pairs[i][1]; if (x <= 0) return pairs[i][0]; }
    return pairs[pairs.length - 1][0];
  }
  // 1/f ("pink") wobble for human timing: the sum of slow and fast random steps
  function pink(r, n) {
    var rows = [0, 0, 0, 0, 0], out = [], sum = 0, k;
    for (k = 0; k < rows.length; k++) { rows[k] = r() * 2 - 1; sum += rows[k]; }
    for (var i = 0; i < n; i++) {
      for (k = 0; k < rows.length; k++) {
        if ((i % (1 << k)) === 0) { sum -= rows[k]; rows[k] = r() * 2 - 1; sum += rows[k]; }
      }
      out.push(sum / rows.length);
    }
    return out;
  }

  // ---------- harmony ----------
  var MODES = {
    major:      [0, 2, 4, 5, 7, 9, 11],
    lydian:     [0, 2, 4, 6, 7, 9, 11],
    mixolydian: [0, 2, 4, 5, 7, 9, 10],
    dorian:     [0, 2, 3, 5, 7, 9, 10]
  };
  // chord moves (scale degrees 0..6), weighted toward the smooth, settled ones
  var MOVES = {
    0: [[3, 3], [5, 3], [4, 2], [1, 1], [2, 1]],
    1: [[4, 4], [3, 1], [6, 1]],
    2: [[5, 3], [3, 2], [1, 1]],
    3: [[0, 3], [4, 3], [1, 2], [5, 1]],
    4: [[0, 5], [5, 2], [3, 1]],
    5: [[3, 3], [1, 2], [4, 2], [2, 1]],
    6: [[0, 3], [2, 1]]
  };
  function chordTones(mode, deg) {   // three notes stacked in thirds inside the mode, as pitch classes from the key
    var s = MODES[mode];
    return [s[deg % 7], s[(deg + 2) % 7], s[(deg + 4) % 7]];
  }
  function progression(r, mode, bars) {
    // a cadence lands at the end of every 8 bars: the chord before home, then home
    var out = [], cur = 0;
    for (var b = 0; b < bars; b++) {
      var pos = b % 8;
      if (b === 0) cur = 0;
      else if (pos === 6) cur = (mode === 'dorian' || mode === 'mixolydian') ? 3 : choose(r, [4, 4, 3]);
      else if (pos === 7) cur = 0;
      else if (pos === 0) cur = 0;
      else cur = weighted(r, MOVES[cur]);
      out.push(cur);
    }
    return out;
  }
  function nearestVoicing(pcs, keyRoot, prev, lo, hi) {
    // three pad notes that move as little as possible from the last chord
    var best = null, bestCost = 1e9;
    for (var base = lo; base <= hi; base++) {
      var v = [];
      for (var i = 0; i < 3; i++) {
        var pc = (keyRoot + pcs[i]) % 12, n = base;
        while (((n % 12) + 12) % 12 !== pc) n++;
        v.push(n);
      }
      v.sort(function (a, b) { return a - b; });
      if (v[2] > hi) continue;
      var cost = 0;
      if (prev) for (var j = 0; j < 3; j++) cost += Math.abs(v[j] - prev[j]);
      else cost = Math.abs(v[1] - (lo + hi) / 2);
      if (cost < bestCost) { bestCost = cost; best = v; }
    }
    return best || nearestVoicing(pcs, keyRoot, prev, lo - 6, hi + 6);
  }

  // ---------- the music styles ----------
  var LANES = {
    spa: {
      name: 'Spa', levelDb: -0.9, bpm: [60, 66], modes: ['major', 'major', 'lydian'], keys: [0, 2, 3, 5, 7, 8],
      lead: 'piano', leadRange: [64, 81], arp: 'harp', arpRange: [48, 72], arpEvery: 1, pad: 'organ', padRange: [52, 67],
      bass: 'piano', bassRange: [36, 48], color: 'vibes', colorOdds: 0.18, fx: 'ocean', leadDensity: 0.5, leadVel: 0.62
    },
    deepcalm: {
      name: 'Deep calm', levelDb: -0.3, bpm: [50, 56], modes: ['major', 'dorian'], keys: [0, 2, 3, 5, 7, 10],
      lead: 'piano', leadRange: [57, 74], arp: 'harp', arpRange: [43, 64], arpEvery: 2, pad: 'organ', padRange: [50, 64],
      bass: 'piano', bassRange: [33, 45], color: 'bowed', colorOdds: 0.14, fx: 'ocean', leadDensity: 0.38, leadVel: 0.52
    },
    lifting: {
      name: 'Lifting', levelDb: 0.2, bpm: [72, 80], modes: ['major', 'mixolydian', 'lydian'], keys: [0, 2, 4, 5, 7, 9],
      lead: 'kalimba', leadRange: [62, 80], arp: 'harp', arpRange: [50, 76], arpEvery: 1, pad: 'organ', padRange: [55, 71],
      bass: 'piano', bassRange: [38, 50], color: 'chimes', colorOdds: 0.22, fx: 'marktree', leadDensity: 0.68, leadVel: 0.66
    },
    escape: {
      name: 'Escape', levelDb: 0.6, bpm: [56, 62], modes: ['lydian', 'lydian', 'major'], keys: [1, 3, 6, 8, 10],
      lead: 'vibes', leadRange: [60, 84], arp: 'harp', arpRange: [48, 74], arpEvery: 1, pad: 'glass', padRange: [76, 86],
      bass: 'piano', bassRange: [36, 48], color: 'marktree', colorOdds: 0.12, fx: 'ocean', leadDensity: 0.44, leadVel: 0.58
    },
    symphony: {   // fuller at first, then eases down into spa (the iso glide)
      name: 'Symphony to spa', levelDb: 1.0, bpm: [74, 78], endBpm: 60, modes: ['major'], keys: [0, 2, 5, 7],
      lead: 'piano', leadRange: [64, 84], arp: 'harp', arpRange: [48, 76], arpEvery: 0.5, pad: 'organ', padRange: [48, 67],
      bass: 'piano', bassRange: [33, 45], color: 'chimes', colorOdds: 0.25, fx: 'marktree', leadDensity: 0.66, leadVel: 0.7, thinOut: true
    }
  };
  // other names people use for the same styles
  var ALIAS = { calm: 'spa', made: 'spa', all: 'spa', auto: 'spa' };

  // ---------- melody ----------
  function scaleNotes(keyRoot, mode, lo, hi) {
    var s = MODES[mode], out = [];
    for (var n = lo; n <= hi; n++) if (s.indexOf(((n - keyRoot) % 12 + 12) % 12) !== -1) out.push(n);
    return out;
  }
  function makeRhythm(r, beats, density) {
    // onsets for one motif (beats from its start) and how long each note is held
    var grid = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5], on = [];
    for (var bar = 0; bar < beats / 4; bar++) {
      for (var g = 0; g < grid.length; g++) {
        var strong = (grid[g] % 1 === 0), p = strong ? density : density * 0.35;
        if (grid[g] === 0) p = Math.max(p, 0.85);
        if (r() < p) on.push(bar * 4 + grid[g]);
      }
    }
    if (!on.length) on.push(0);
    var out = [];
    for (var i = 0; i < on.length; i++) {
      var end = (i + 1 < on.length) ? on[i + 1] : beats;
      out.push({ t: on[i], dur: Math.max(0.5, end - on[i]) });
    }
    return out;
  }
  function makeContour(r, n) {
    // steps 48%, repeats 25%, small leaps 25%, octave 2%; the line heads home at the end
    var c = [0];
    for (var i = 1; i < n; i++) {
      var move = weighted(r, [['step', 48], ['rep', 25], ['skip', 25], ['oct', 2]]);
      var dir = r() < 0.5 ? -1 : 1, d = 0;
      if (move === 'step') d = dir;
      else if (move === 'skip') d = dir * (r() < 0.6 ? 2 : 3);
      else if (move === 'oct') d = dir * 7;
      c.push(d);
    }
    return c;
  }
  function realize(motif, contour, startIdx, scale, chordAt, keyRoot, mode, r, endHome) {
    // turn steps-in-the-scale into notes; strong beats are pulled onto a chord note
    var idx = startIdx, out = [];
    for (var i = 0; i < motif.length; i++) {
      idx += contour[i] || 0;
      if (idx < 2) idx = 2 + (2 - idx); if (idx > scale.length - 3) idx = (scale.length - 3) - (idx - (scale.length - 3));   // turn back at the edges
      idx = Math.max(1, Math.min(scale.length - 2, idx));
      var n = scale[idx], ev = motif[i];
      var strong = (ev.t % 2 === 0);
      if (strong || (endHome && i === motif.length - 1)) {
        var pcs = chordTones(mode, chordAt(ev.t)).map(function (p) { return (keyRoot + p) % 12; });
        if (endHome && i === motif.length - 1) pcs = [keyRoot % 12, (keyRoot + MODES[mode][2]) % 12];
        var bestJ = idx, bestD = 99;
        for (var j = Math.max(0, idx - 3); j <= Math.min(scale.length - 1, idx + 3); j++) {
          if (pcs.indexOf(scale[j] % 12) !== -1 && Math.abs(j - idx) < bestD) { bestD = Math.abs(j - idx); bestJ = j; }
        }
        idx = bestJ; n = scale[idx];
      }
      out.push({ t: ev.t, dur: ev.dur, midi: n });
    }
    return { notes: out, endIdx: idx };
  }

  // ---------- one whole piece ----------
  function compose(seed, laneName, opts) {
    opts = opts || {};
    var L = LANES[laneName] || LANES[ALIAS[laneName]] || LANES.spa;
    var r = rng(seed);
    var mode = choose(r, L.modes);
    var keyRoot = (opts.key != null) ? opts.key : choose(r, L.keys);
    var bpm = L.bpm[0] + Math.round(r() * (L.bpm[1] - L.bpm[0]));
    // form: intro, A, A', B, A'', outro (8-bar sections, 4-bar ends)
    var form = [['intro', 4], ['A', 8], ['A2', 8], ['B', 8], ['A3', 8], ['outro', 4]];
    var bars = 0; form.forEach(function (f) { bars += f[1]; });
    var prog = progression(r, mode, bars);
    var chordAt = function (absBeat) { return prog[Math.min(bars - 1, Math.floor(absBeat / 4))]; };
    var ev = [];
    var push = function (inst, t, dur, midi, vel, part) { ev.push({ t: t, dur: dur, midi: midi, vel: vel, inst: inst, part: part }); };

    // pad and bass: every bar, voice-led
    var prevV = null;
    for (var b = 0; b < bars; b++) {
      var pcs = chordTones(mode, prog[b]);
      var v = nearestVoicing(pcs, keyRoot, prevV, L.padRange[0], L.padRange[1]); prevV = v;
      var last = (b === bars - 1), first = (b === 0);
      var padVel = 0.32 * (first ? 0.6 : 1) * (last ? 0.8 : 1);
      if (L.pad === 'glass') { if (b % 2 === 0) push(L.pad, b * 4, 8, v[2], padVel * 0.8, 'pad'); }
      else v.forEach(function (n) { push(L.pad, b * 4, 4, n, padVel, 'pad'); });
      var rootPc = (keyRoot + pcs[0]) % 12, bn = L.bassRange[0];
      while (bn % 12 !== rootPc) bn++;
      if (!(b === 0)) push(L.bass, b * 4, last ? 8 : 4, bn, 0.42, 'bass');
    }
    // broken chords on the harp (rest in the intro's first two bars)
    var arpScale = scaleNotes(keyRoot, mode, L.arpRange[0], L.arpRange[1]);
    for (b = 2; b < bars; b++) {
      var tones = chordTones(mode, prog[b]).map(function (p) { return (keyRoot + p) % 12; });
      var ch = arpScale.filter(function (n) { return tones.indexOf(n % 12) !== -1; });
      if (!ch.length) continue;
      var step = L.arpEvery, k = 0, startAt = Math.floor(ch.length / 3);
      var outroThin = (b >= bars - 4) ? 2 : 1;
      for (var t = 0; t < 4; t += step * outroThin) {
        var n2 = ch[(startAt + k) % ch.length]; k++;
        push(L.arp, b * 4 + t, step * 2, n2, (t === 0 ? 0.46 : 0.36) * (b >= bars - 2 ? 0.7 : 1), 'arp');
      }
    }
    // the tune: a 2-bar idea, repeated and varied the way songs do
    var scale = scaleNotes(keyRoot, mode, L.leadRange[0], L.leadRange[1]);
    var home = Math.floor(scale.length / 2);
    var motifA = makeRhythm(r, 8, L.leadDensity), contourA = makeContour(r, motifA.length);
    var motifB = makeRhythm(r, 8, L.leadDensity * 0.8), contourB = makeContour(r, motifB.length);
    var sec0 = 0;
    form.forEach(function (f) {
      var name = f[0], len = f[1];
      if (name === 'intro' || name === 'outro') { sec0 += len; return; }
      var idx = (name === 'B') ? Math.max(2, home - 3) : home;
      for (var ph = 0; ph < len; ph += 2) {
        var useB = (name === 'B');
        var motif = useB ? motifB : motifA, contour = (useB ? contourB : contourA).slice();
        // vary the repeats: second half of each 4-bar phrase answers the first
        if ((ph / 2) % 2 === 1) { contour = contour.map(function (c, i) { return i === 0 ? -c : c; }); }
        if (name === 'A2' && (ph / 2) % 2 === 1) contour = contour.map(function (c) { return c === 0 && r() < 0.4 ? 1 : c; });
        if (name === 'A3' && ph >= len - 2) contour = contour.map(function (c, i) { return i > contour.length - 3 ? -Math.abs(c) : c; });
        var phraseEnd = ((ph + 2) % 4 === 0);
        var startBeat = (sec0 + ph) * 4;
        var res = realize(motif, contour, idx, scale, function (t) { return chordAt(startBeat + t); }, keyRoot, mode, r, phraseEnd && (sec0 + ph + 2) % 8 === 0);
        idx = res.endIdx;
        var keep = res.notes;
        if (phraseEnd) {   // the end of every 4-bar phrase: a held note, then a breath of at least one beat
          keep = res.notes.filter(function (nn) { return nn.t < 6; });
          if (!keep.length) keep = [res.notes[0]];
        }
        keep.forEach(function (nn, i) {
          var isLast = (i === keep.length - 1);
          var dur = nn.dur;
          if (isLast && phraseEnd) dur = Math.max(1.5, 7 - nn.t);   // phrase ends linger, then rest
          var vel = L.leadVel * (nn.t % 4 === 0 ? 1 : 0.86) * (useB ? 0.92 : 1);
          push(L.lead, startBeat + nn.t, dur, nn.midi, vel, 'lead');
        });
      }
      sec0 += len;
    });
    // color: a few bell-like notes on chord tones, high and rare
    for (b = 4; b < bars - 2; b++) {
      if (r() < L.colorOdds) {
        if (L.color === 'marktree') { push('marktree', b * 4 + 2, 6, 0, 0.35, 'color'); continue; }
        var ct = chordTones(mode, prog[b]).map(function (p) { return (keyRoot + p) % 12; });
        var hi = scaleNotes(keyRoot, mode, 72, 88).filter(function (n) { return ct.indexOf(n % 12) !== -1; });
        if (hi.length) push(L.color, b * 4 + choose(r, [1, 2, 3]), 4, choose(r, hi), 0.34, 'color');
      }
    }
    // the sea or the chimes underneath, now and then
    for (b = 0; b < bars; b += 8) push(L.fx, b * 4, 16, 0, 0.5, 'fx');

    // the iso glide: start fuller and faster, end slower and lighter
    var endBpm = L.endBpm || bpm;
    var totalBeats = bars * 4;
    ev.sort(function (a, c) { return a.t - c.t || (a.part === 'lead' ? -1 : 1); });
    if (L.thinOut) {
      ev = ev.filter(function (e) {
        var p = e.t / totalBeats;
        if (e.part === 'arp' && p > 0.5 && (e.t % 1) !== 0) return false;   // fewer harp notes in the second half
        if (e.part === 'color' && p > 0.6) return false;
        return true;
      });
    }
    // beats to seconds, with the tempo gliding if this style asks for it
    var secOf = function (beat) {
      if (endBpm === bpm) return beat * 60 / bpm;
      // tempo moves in a straight line from bpm to endBpm across the piece
      var b0 = bpm, b1 = endBpm, T = totalBeats, x = Math.min(beat, T);
      var k = (b1 - b0) / T;   // bpm change per beat
      return 60 * Math.log((b0 + k * x) / b0) / k + Math.max(0, beat - T) * 60 / b1;
    };
    // human timing: slow 1/f drift, tune notes 25 ms ahead of the rest
    var wob = pink(r, ev.length);
    var out = ev.map(function (e, i) {
      var t0 = secOf(e.t), t1 = secOf(e.t + e.dur);
      var lead = e.part === 'lead' ? -0.025 : 0;
      var jitter = wob[i] * 0.012;
      var vel = Math.max(0.05, Math.min(1, e.vel * (1 + (r() - 0.5) * 0.12)));
      if (L.thinOut) vel *= 1 - 0.3 * (e.t / totalBeats);
      return { time: Math.max(0, +(t0 + lead + jitter).toFixed(4)), dur: +(t1 - t0).toFixed(4), midi: e.midi, vel: +vel.toFixed(3), inst: e.inst, part: e.part, beat: e.t };
    });
    out.sort(function (a, c) { return a.time - c.time; });
    return {
      seed: seed, lane: laneName, name: L.name, levelDb: L.levelDb || 0, mode: mode, key: keyRoot, bpm: bpm, endBpm: endBpm,
      bars: bars, form: form.map(function (f) { return f[0]; }), progression: prog,
      length: +secOf(totalBeats).toFixed(3), events: out
    };
  }

  // ---------- reverb: a made-up room, so no outside file is needed ----------
  function makeIR(ctx, seconds, seed) {
    var r = rng(seed || 7), rate = ctx.sampleRate, len = Math.floor(rate * seconds);
    var buf = ctx.createBuffer(2, len, rate);
    for (var ch = 0; ch < 2; ch++) {
      var d = buf.getChannelData(ch), lp = 0;
      for (var i = 0; i < len; i++) {
        var t = i / rate;
        var env = Math.exp(-3.2 * t / seconds * 2.3);           // about 60 dB down at the end
        var x = (r() * 2 - 1) * env;
        lp += (x - lp) * (0.55 - 0.4 * (t / seconds));          // darker as it fades, like a real hall
        d[i] = lp * (i < rate * 0.012 ? i / (rate * 0.012) : 1); // a short gap before the first echoes
      }
    }
    return buf;
  }

  // ---------- the player ----------
  function Player(ctx, dest, base) {
    this.ctx = ctx; this.dest = dest; this.base = (base || '/audio/inst/').replace(/\/?$/, '/');
    this.man = null; this.buffers = {}; this.loading = {};
    this.out = ctx.createGain(); this.out.gain.value = 1;
    this.dry = ctx.createGain(); this.dry.gain.value = 0.78;
    this.wet = ctx.createGain(); this.wet.gain.value = 0.32;
    this.verb = ctx.createConvolver();
    try { this.verb.buffer = makeIR(ctx, 3.6, 11); } catch (e) {}
    this.dry.connect(this.out); this.wet.connect(this.verb); this.verb.connect(this.out); this.out.connect(dest);
    this.piece = null; this.pieceGain = null; this.t0 = 0; this.cursor = 0; this.timer = null;
    this.lane = 'spa'; this.seed = (Date.now() % 100000) + 1; this.playing = false; this.onpiece = null;
    this.pans = { piano: -0.08, harp: 0.28, vibes: -0.3, chimes: 0.35, organ: 0, bowed: -0.2, glass: 0.22, kalimba: -0.15, ocean: 0, marktree: 0.4 };
  }
  Player.prototype.load = function () {
    var self = this;
    if (self.man) return Promise.resolve(self.man);
    return fetch(self.base + 'manifest.json').then(function (r) { return r.json(); }).then(function (m) { self.man = m; return m; });
  };
  Player.prototype.rowsFor = function (inst, midis) {
    // only the recordings nearest to the notes this piece plays (a smaller, faster download)
    var rows = (this.man.instruments[inst] || []), pick = {};
    if (!midis || !midis.length || rows.length && rows[0].sounding_midi == null) return rows;
    midis.forEach(function (m) {
      var best = null, bd = 1e9;
      rows.forEach(function (r) { var sm = r.sounding_midi != null ? r.sounding_midi : r.midi; var d = Math.abs(sm - m) + (sm > m ? 0.1 : 0); if (d < bd) { bd = d; best = r; } });
      if (best) pick[best.file] = best;
    });
    return Object.keys(pick).map(function (k) { return pick[k]; });
  };
  Player.prototype.need = function (insts, piece) {
    // fetch and decode only the recordings this piece uses
    var self = this, jobs = [], want = {};
    if (piece) piece.events.forEach(function (e) { (want[e.inst] = want[e.inst] || {})[e.midi] = 1; });
    insts.forEach(function (inst) {
      var rows = self.rowsFor(inst, want[inst] ? Object.keys(want[inst]).map(Number) : null);
      rows.forEach(function (row) {
        if (self.buffers[row.file] || self.loading[row.file]) { if (self.loading[row.file]) jobs.push(self.loading[row.file]); return; }
        var p = fetch(self.base + row.file).then(function (r) { return r.arrayBuffer(); }).then(function (ab) {
          return new Promise(function (res, rej) { var q = self.ctx.decodeAudioData(ab, res, rej); if (q && q.then) q.then(res, rej); });
        }).then(function (buf) { self.buffers[row.file] = buf; delete self.loading[row.file]; })
          .catch(function () { delete self.loading[row.file]; });
        self.loading[row.file] = p; jobs.push(p);
      });
    });
    return Promise.all(jobs);
  };
  Player.prototype.sampleFor = function (inst, midi) {
    var rows = (this.man && this.man.instruments[inst]) || [], best = null, bd = 1e9;
    for (var i = 0; i < rows.length; i++) {
      if (!this.buffers[rows[i].file]) continue;
      var sm = (rows[i].sounding_midi != null) ? rows[i].sounding_midi : rows[i].midi;
      if (sm == null) { best = rows[i]; break; }   // a sound effect
      var dd = Math.abs(sm - midi) + (sm > midi ? 0.1 : 0);   // a sample slowed a little sounds more natural than one sped up
      if (dd < bd) { bd = dd; best = rows[i]; }
    }
    return best;
  };
  Player.prototype.note = function (e, when, bus) {
    var row = this.sampleFor(e.inst, e.midi);
    if (!row) return;
    var ctx = this.ctx, src = ctx.createBufferSource(), g = ctx.createGain(), pan = null;
    src.buffer = this.buffers[row.file];
    var sm = (row.sounding_midi != null) ? row.sounding_midi : null;
    if (sm != null && e.midi) src.playbackRate.value = Math.pow(2, (e.midi - sm) / 12);
    var amp = Math.pow(10, (row.gain_db || 0) / 20) * Math.pow(e.vel, 1.6) * 0.1;   // 0.1 = -14 dB: lands near -16 LUFS, the same loudness as the matched songs
    var hold = Math.max(0.3, e.dur), rel = (e.inst === 'ocean' || e.inst === 'marktree') ? 3 : 1.4;
    var bufLen = src.buffer.duration / (src.playbackRate.value || 1);
    var end = Math.max(when + 0.06, Math.min(when + hold + rel, when + bufLen));
    rel = Math.min(rel, end - when - 0.02);
    g.gain.setValueAtTime(0, when);
    g.gain.linearRampToValueAtTime(amp, when + (e.inst === 'ocean' ? 1.2 : 0.004));
    g.gain.setValueAtTime(amp, Math.max(when + 0.01, end - rel));
    g.gain.exponentialRampToValueAtTime(0.0001, end);
    src.connect(g);
    if (ctx.createStereoPanner) { pan = ctx.createStereoPanner(); pan.pan.value = this.pans[e.inst] || 0; g.connect(pan); pan.connect(bus); }
    else g.connect(bus);
    src.start(when); src.stop(end + 0.05);
  };
  Player.prototype.instsOf = function (piece) {
    var s = {}; piece.events.forEach(function (e) { s[e.inst] = 1; }); return Object.keys(s);
  };
  Player.prototype.begin = function (piece, fadeIn) {
    var ctx = this.ctx, self = this;
    var bus = ctx.createGain(); bus.gain.value = 0;
    bus.connect(this.dry); bus.connect(this.wet);
    var now = ctx.currentTime + 0.12;
    var lvl = Math.pow(10, (piece.levelDb || 0) / 20);
    bus.gain.setValueAtTime(0, now); bus.gain.linearRampToValueAtTime(lvl, now + (fadeIn || 0.5));
    if (this.pieceGain) {   // blend away from the piece that was playing
      var old = this.pieceGain;
      try { old.gain.cancelScheduledValues(now); old.gain.setValueAtTime(old.gain.value, now); old.gain.linearRampToValueAtTime(0.0001, now + 3); } catch (e) {}
      setTimeout(function () { try { old.disconnect(); } catch (e) {} }, 3500);
    }
    this.piece = piece; this.pieceGain = bus; this.t0 = now; this.cursor = 0;
    if (this.onpiece) try { this.onpiece(piece); } catch (e) {}
  };
  Player.prototype.tick = function () {
    if (!this.piece || !this.playing) return;
    var ctx = this.ctx, hidden = (typeof document !== 'undefined' && document.hidden);
    var ahead = hidden ? 1.5 : 0.15, horizon = ctx.currentTime + ahead;
    var ev = this.piece.events;
    while (this.cursor < ev.length && this.t0 + ev[this.cursor].time < horizon) {
      var e = ev[this.cursor++], when = this.t0 + e.time;
      if (when >= ctx.currentTime - 0.02) this.note(e, Math.max(when, ctx.currentTime), this.pieceGain);
    }
    // the next piece starts as this one's last notes ring out
    if (this.t0 + this.piece.length - 2 < horizon && !this._queued) {
      this._queued = true;
      var self = this;
      this.prepare(this.lane).then(function (p) { self._queued = false; if (self.playing) self.begin(p, 2.5); },
        function () { setTimeout(function () { self._queued = false; }, 3000); });   // a sample failed to load: try again in a moment
    }
  };
  Player.prototype.prepare = function (lane) {
    var self = this;
    this.seed = (this.seed * 48271) % 2147483647;
    var p = compose(this.seed, lane);
    return this.load().then(function () { return self.need(self.instsOf(p), p); }).then(function () {
      if (!Object.keys(self.buffers).length) throw new Error('no instrument recordings could be loaded');
      return p;
    });
  };
  Player.prototype.start = function (lane) {
    var self = this;
    this.lane = lane || this.lane; this.playing = true; this._queued = false;
    if (!this.timer) this.timer = setInterval(function () { self.tick(); }, 25);
    return this.prepare(this.lane).then(function (p) { if (self.playing) self.begin(p, 2); return p; });
  };
  Player.prototype.next = function (lane) {   // a new piece now, blended over 3 seconds
    var self = this; if (lane) this.lane = lane;
    if (!this.playing) return this.start(this.lane);
    return this.prepare(this.lane).then(function (p) { if (self.playing) self.begin(p, 2.5); return p; });
  };
  Player.prototype.stop = function (fade) {
    this.playing = false;
    var now = this.ctx.currentTime, g = this.pieceGain;
    if (g) { try { g.gain.cancelScheduledValues(now); g.gain.setValueAtTime(g.gain.value, now); g.gain.linearRampToValueAtTime(0.0001, now + (fade || 2)); } catch (e) {} }
    if (this.timer) { clearInterval(this.timer); this.timer = null; }
  };

  var ZG = { compose: compose, Player: Player, LANES: LANES, MODES: MODES, makeIR: makeIR, rng: rng, laneFor: function (k) { return LANES[k] ? k : (ALIAS[k] || 'spa'); } };
  if (typeof module !== 'undefined' && module.exports) module.exports = ZG; else root.ZG = ZG;
})(typeof window !== 'undefined' ? window : this);
