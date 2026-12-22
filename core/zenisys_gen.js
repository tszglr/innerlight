/* Zenisys live music maker, version 2.
 * Writes new calm music while it plays, with real recorded instruments: a full
 * orchestra (strings, woodwinds, French horn, soft brass), saxophones, guitars, electric
 * piano, basses and the first set (piano, harp, vibraphone, chimes, organ, glass, kalimba).
 * Thirteen styles, from Symphony, Pops and Spa to Gospel, Quiet storm R&B and K-ballad.
 *
 * Every piece comes from a small "recipe" (seed, style, settings). The same recipe always
 * gives the same piece, so a piece made for one person can be saved and played again.
 *
 * The music follows the person: it starts near their heart rate (or 78 beats a minute
 * with no reading) and slows about 1.5 beats a minute toward 60-66, never speeding up on
 * its own. How tense the person feels sets how full and how strong it starts; it always
 * eases down from there. Fixed safety rules keep every piece from ever pushing a person
 * up: no drums or cymbals that hit hard, no sudden loud notes, no key changes upward,
 * no more than 4 new sounds a second, a hard tempo ceiling of 92.
 *
 * compose() writes a piece as a list of notes (pure; tested on its own in node).
 * Player plays those notes in the browser with Web Audio.
 */
(function (root) {
  'use strict';
  var ENGINE = 'zg2.0';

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
    if (tot <= 0) return pairs.length ? pairs[0][0] : null;
    var x = r() * tot;
    for (i = 0; i < pairs.length; i++) { x -= pairs[i][1]; if (x <= 0) return pairs[i][0]; }
    return pairs[pairs.length - 1][0];
  }
  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
  function pink(r, n) {   // 1/f wobble for human timing
    var rows = [0, 0, 0, 0, 0], out = [], sum = 0, k;
    for (k = 0; k < rows.length; k++) { rows[k] = r() * 2 - 1; sum += rows[k]; }
    for (var i = 0; i < n; i++) {
      for (k = 0; k < rows.length; k++) if ((i % (1 << k)) === 0) { sum -= rows[k]; rows[k] = r() * 2 - 1; sum += rows[k]; }
      out.push(sum / rows.length);
    }
    return out;
  }
  function pc(n) { return ((n % 12) + 12) % 12; }

  // ---------- the instruments ----------
  // range: notes it plays comfortably (sounding MIDI). sus: holds its sound (bowed, blown).
  // atk/rel: seconds to fade in and out. trim: dB so every instrument sits at the same loudness.
  var INST = {
    piano:    { range: [36, 86], sus: 0, atk: 0.004, rel: 1.4, pan: -0.08, trim: 0 },
    harp:     { range: [36, 88], sus: 0, atk: 0.004, rel: 1.6, pan: 0.30, trim: -0.8 },
    vibes:    { range: [53, 89], sus: 0, atk: 0.004, rel: 1.6, pan: -0.30, trim: -5.5 },
    chimes:   { range: [60, 96], sus: 0, atk: 0.004, rel: 2.0, pan: 0.35, trim: -2.5 },
    organ:    { range: [48, 84], sus: 1, atk: 0.35, rel: 1.2, pan: 0, trim: -5.0 },
    bowed:    { range: [70, 90], sus: 1, atk: 0.4, rel: 1.4, pan: -0.2, trim: -0.6 },
    glass:    { range: [75, 86], sus: 1, atk: 0.5, rel: 1.6, pan: 0.22, trim: -2.8 },
    kalimba:  { range: [59, 82], sus: 0, atk: 0.004, rel: 1.2, pan: -0.15, trim: 5.4 },
    flute:    { range: [62, 93], sus: 1, atk: 0.12, rel: 0.6, pan: 0.18, trim: 0 },
    clarinet: { range: [52, 86], sus: 1, atk: 0.10, rel: 0.6, pan: -0.12, trim: 0 },
    oboe:     { range: [60, 86], sus: 1, atk: 0.10, rel: 0.5, pan: 0.08, trim: -1 },
    bassoon:  { range: [36, 67], sus: 1, atk: 0.10, rel: 0.6, pan: 0.10, trim: -1 },
    horn:     { range: [41, 74], sus: 1, atk: 0.18, rel: 0.8, pan: 0.22, trim: -2 },
    mutedtpt: { range: [60, 79], sus: 1, atk: 0.10, rel: 0.5, pan: 0.15, trim: -4 },
    trombone: { range: [40, 65], sus: 1, atk: 0.15, rel: 0.7, pan: 0.18, trim: -3 },
    violin:   { range: [57, 93], sus: 1, atk: 0.20, rel: 0.8, pan: -0.22, trim: 0 },
    violins:  { range: [55, 86], sus: 1, atk: 0.30, rel: 1.0, pan: -0.32, trim: 0 },
    violas:   { range: [48, 81], sus: 1, atk: 0.30, rel: 1.0, pan: 0.12, trim: 0 },
    cellos:   { range: [36, 72], sus: 1, atk: 0.30, rel: 1.0, pan: 0.28, trim: 0 },
    cello:    { range: [36, 76], sus: 1, atk: 0.18, rel: 0.8, pan: 0.20, trim: 0 },
    basses:   { range: [28, 52], sus: 1, atk: 0.25, rel: 0.9, pan: 0.30, trim: -1 },
    pizzbass: { range: [28, 55], sus: 0, atk: 0.004, rel: 0.6, pan: 0.10, trim: -2 },
    ebass:    { range: [28, 55], sus: 0, atk: 0.004, rel: 0.5, pan: 0, trim: -3 },
    altosax:  { range: [52, 78], sus: 1, atk: 0.10, rel: 0.6, pan: 0.12, trim: -2 },
    tenorsax: { range: [46, 74], sus: 1, atk: 0.10, rel: 0.6, pan: 0.10, trim: -2 },
    sopsax:   { range: [58, 84], sus: 1, atk: 0.10, rel: 0.6, pan: 0.14, trim: -2 },
    nylon:    { range: [40, 83], sus: 0, atk: 0.004, rel: 0.9, pan: -0.18, trim: 0 },
    steelgtr: { range: [40, 83], sus: 0, atk: 0.004, rel: 0.9, pan: -0.20, trim: -1 },
    egtr:     { range: [40, 84], sus: 0, atk: 0.004, rel: 0.8, pan: 0.20, trim: -2 },
    epiano:   { range: [36, 88], sus: 0, atk: 0.004, rel: 1.0, pan: -0.05, trim: -1 },
    glock:    { range: [79, 103], sus: 0, atk: 0.004, rel: 1.6, pan: 0.30, trim: -4 },
    pulse:    { fx: 1, sus: 0, atk: 0.004, rel: 0.8, pan: 0, trim: 0 },
    shaker:   { fx: 1, sus: 0, atk: 0.004, rel: 0.2, pan: 0.25, trim: -6 },
    ocean:    { fx: 1, sus: 0, atk: 1.2, rel: 3, pan: 0, trim: 0 },
    marktree: { fx: 1, sus: 0, atk: 0.004, rel: 3, pan: 0.4, trim: 0 }
  };
  // a strings "section" is three instruments: violins on top, violas in the middle, cellos below
  var SECTION = { strings: ['cellos', 'violas', 'violins', 'violins'] };

  // ---------- chords ----------
  // A chord is written the way musicians write it: I, ii7, IVmaj7, V13, vi9, bVII, VI7, Isus2 ...
  var NUM = { I: 0, II: 2, III: 4, IV: 5, V: 7, VI: 9, VII: 11 };
  var QUAL = {
    '':     { M: [0, 4, 7], m: [0, 3, 7] },
    '7':    { M: [0, 4, 7, 10], m: [0, 3, 7, 10] },
    'maj7': { M: [0, 4, 7, 11], m: [0, 3, 7, 11] },
    '9':    { M: [0, 4, 7, 10, 14], m: [0, 3, 7, 10, 14] },
    'maj9': { M: [0, 4, 7, 11, 14], m: [0, 3, 7, 11, 14] },
    'add9': { M: [0, 4, 7, 14], m: [0, 3, 7, 14] },
    '6':    { M: [0, 4, 7, 9], m: [0, 3, 7, 9] },
    '69':   { M: [0, 4, 7, 9, 14], m: [0, 3, 7, 9, 14] },
    '11':   { M: [0, 4, 7, 10, 14, 17], m: [0, 3, 7, 10, 14, 17] },
    '13':   { M: [0, 4, 10, 14, 21], m: [0, 3, 10, 14, 21] },
    'sus':  { M: [0, 5, 7], m: [0, 5, 7] },
    'sus2': { M: [0, 2, 7], m: [0, 2, 7] },
    '9sus': { M: [0, 5, 7, 10, 14], m: [0, 5, 7, 10, 14] }
  };
  function parseChord(tok, key) {
    var m = /^(b?)(VII|VI|V|IV|III|II|I|vii|vi|v|iv|iii|ii|i)(.*)$/.exec(tok);
    if (!m) throw new Error('chord? ' + tok);
    var up = m[2] === m[2].toUpperCase(), q = QUAL[m[3]] ? m[3] : '';
    var root = pc(key + NUM[m[2].toUpperCase()] - (m[1] ? 1 : 0));
    var iv = QUAL[q][up ? 'M' : 'm'];
    return { tok: tok, root: root, iv: iv, pcs: iv.map(function (x) { return pc(root + x); }), minor: !up };
  }
  // harmony richness for the song creator. simple: plain three-note chords. lush: soft sevenths and ninths that stay
  // inside the key (major 9 on I and IV, minor 9 on ii and vi, minor 7 on iii, a soft suspended V). Never diminished or clashing chords.
  function reharm(tok, mode) {
    if (!mode || mode === 'warm') return tok;
    var m = /^(b?)(VII|VI|V|IV|III|II|I|vii|vi|v|iv|iii|ii|i)(.*)$/.exec(tok);
    if (!m) return tok;
    var head = m[1] + m[2], q = m[3], up = m[2] === m[2].toUpperCase(), deg = m[2].toUpperCase();
    if (deg === 'VII' && !up && !m[1]) return mode === 'simple' ? 'V' : 'V9sus';   // no diminished chord
    if (mode === 'simple') { if (q === 'sus' || q === 'sus2') return tok; if (q === '9sus') return head + 'sus'; return head; }
    if (['', '7', 'add9', '6'].indexOf(q) === -1) return tok;   // already rich
    if (m[1]) return head + 'add9';
    if (!up) return (deg === 'II' || deg === 'VI') ? head + '9' : head + '7';
    if (deg === 'I' || deg === 'IV') return head + 'maj9';
    if (deg === 'V') return 'V9sus';
    return head + (q === '6' ? '6' : 'add9');
  }
  // the notes a pad plays: leave the root to the bass, keep the colour (3rd, 7th, 9th, 13th) first
  function padPcs(ch, n) {
    var iv = ch.iv.slice(), order = [];
    var pri = [4, 3, 10, 11, 14, 21, 9, 2, 5, 17, 7, 0];   // 3rds, 7ths, 9th, 13th, 6th, sus, 11th, 5th, root
    pri.forEach(function (p) { if (iv.indexOf(p) !== -1) order.push(p); });
    var pick = order.slice(0, n);
    if (pick.length < n && pick.indexOf(0) === -1) pick.push(0);
    while (pick.length < n) pick.push(pick[pick.length % Math.max(1, pick.length)] + 12);
    return pick.map(function (x) { return pc(ch.root + x); });
  }
  function voiceLead(pcs, prev, lo, hi, open) {
    // the voicing that moves least from the last chord (all voices inside lo..hi)
    var n = pcs.length, best = null, bestCost = 1e9;
    for (var rot = 0; rot < n; rot++) {
      var order = pcs.slice(rot).concat(pcs.slice(0, rot));
      for (var base = lo; base <= hi; base++) {
        var v = [], cur = base - 1;
        for (var i = 0; i < n; i++) { var x = cur + 1; while (pc(x) !== order[i]) x++; v.push(x); cur = x; }
        var cands = [v];
        if (open && n >= 3) { var d = v.slice(); d[n - 2] -= 12; d.sort(function (a, b) { return a - b; }); cands.push(d); }
        for (var c = 0; c < cands.length; c++) {
          var w = cands[c];
          if (w[0] < lo || w[n - 1] > hi) continue;
          var cost = 0;
          if (prev && prev.length === n) for (var j = 0; j < n; j++) cost += Math.abs(w[j] - prev[j]);
          else cost = Math.abs((w[0] + w[n - 1]) / 2 - (lo + hi) / 2);
          for (var k = 1; k < n; k++) if (w[k] - w[k - 1] < 2) cost += 3;   // no clashing seconds inside the pad
          if (cost < bestCost) { bestCost = cost; best = w; }
        }
      }
    }
    return best || voiceLead(pcs.slice(0, Math.max(1, n - 1)), null, lo - 5, hi + 5, false);
  }
  function scaleAt(key, ch) {
    // the notes a tune may use over this chord: the key's major scale, bent to fit any borrowed chord note
    var s = [0, 2, 4, 5, 7, 9, 11].map(function (x) { return pc(key + x); });
    ch.pcs.forEach(function (c) {
      if (s.indexOf(c) !== -1) return;
      for (var i = 0; i < s.length; i++) if (Math.abs(pc(s[i] - c + 6) - 6) === 1) { s[i] = c; break; }
    });
    return s;
  }
  function notesIn(pcs, lo, hi) { var o = []; for (var n = lo; n <= hi; n++) if (pcs.indexOf(pc(n)) !== -1) o.push(n); return o; }

  // ---------- the 13 styles ----------
  // bpm: the felt beat. sub: 2 = plain eighths, 3 = the rolling 12/8 (triplet) feel. hr: bars per chord.
  // prog: phrases, one chord per slot; B: the middle section's phrases; cad: how each 8 bars closes.
  // Roles list instruments with weights; the person can switch instruments on or off.
  var STYLES = {
    symphony: { name: 'Symphony', level: 5.1, bpm: [50, 72], settle: 60, sub: 2, hr: 1, bpb: 4,
      prog: [['I', 'IV', 'I', 'V'], ['I', 'vi', 'IV', 'V'], ['I', 'iii', 'IV', 'I'], ['I', 'IV', 'vi', 'V']],
      B: [['vi', 'IV', 'I', 'V'], ['IV', 'I', 'ii', 'V'], ['vi', 'iii', 'IV', 'I']], cad: [['IV', 'I'], ['Vsus', 'I'], ['IV', 'I']],
      melody: [['violins', 3], ['flute', 2], ['clarinet', 2], ['oboe', 1], ['horn', 1]], melody2: [['flute', 2], ['clarinet', 2], ['cello', 2], ['horn', 1]],
      counter: [['cello', 3], ['horn', 2], ['clarinet', 1], ['bassoon', 1]], pad: 'strings', padRange: [48, 79], padVoices: 4,
      arp: [['harp', 3], ['piano', 1]], arpPat: 'harp', bass: [['basses', 3], ['cellos', 1]], bassPat: 'long', pulse: 'pizz',
      color: [['glock', 1], ['chimes', 1]], colorOdds: 0.08, fx: 'none', density: 0.5, melRange: [62, 84] },
    pops: { name: 'Pops', level: 7.2, bpm: [60, 80], settle: 64, sub: 2, hr: 1, bpb: 4,
      prog: [['Iadd9', 'V', 'vi7', 'IVmaj7'], ['Imaj7', 'vi7', 'IVmaj7', 'V'], ['IVmaj7', 'Iadd9', 'V', 'vi7']],
      B: [['vi7', 'IVmaj7', 'Iadd9', 'V'], ['IVmaj7', 'V', 'iii7', 'vi7']], cad: [['IVmaj7', 'Iadd9'], ['Vsus', 'Iadd9']],
      melody: [['flute', 2], ['violins', 2], ['piano', 2], ['horn', 1]], melody2: [['violins', 2], ['clarinet', 1], ['flute', 1]],
      counter: [['horn', 2], ['cello', 2], ['violas', 1]], pad: 'strings', padRange: [50, 79], padVoices: 3,
      arp: [['piano', 3], ['harp', 2]], arpPat: 'block', bass: [['ebass', 2], ['basses', 2], ['pizzbass', 1]], bassPat: 'half', pulse: 'kick',
      shaker: 0.10, color: [['glock', 2], ['vibes', 1]], colorOdds: 0.12, fx: 'none', density: 0.6, melRange: [62, 84] },
    spa: { name: 'Spa', level: 5.3, bpm: [50, 64], settle: 56, sub: 2, hr: 2, bpb: 4,
      prog: [['Imaj7', 'IVadd9'], ['Iadd9', 'IIadd9'], ['Isus2', 'IVmaj7'], ['Imaj7', 'vi7']],
      B: [['IVmaj7', 'Iadd9'], ['vi7', 'IVmaj7']], cad: [['IVmaj7', 'Iadd9']],
      melody: [['piano', 3], ['flute', 2], ['harp', 1]], melody2: [['flute', 2], ['piano', 2], ['kalimba', 1]],
      counter: [['cello', 1], ['clarinet', 1]], pad: 'strings', padRange: [52, 77], padVoices: 3,
      arp: [['harp', 3], ['piano', 1]], arpPat: 'harp', bass: [['cellos', 2], ['piano', 1]], bassPat: 'long', pulse: 'none',
      color: [['chimes', 2], ['kalimba', 1], ['vibes', 1]], colorOdds: 0.14, fx: 'ocean', density: 0.4, melRange: [62, 81] },
    gospel: { name: 'Gospel calm', level: 5.0, bpm: [56, 76], settle: 60, sub: 3, hr: 1, bpb: 4,
      prog: [['I', 'IV', 'I', 'IV'], ['I', 'bVII', 'IV', 'I'], ['I', 'ii7', 'IV', 'I'], ['I', 'V', 'vi7', 'IV']],
      B: [['IV', 'V', 'vi7', 'vi7'], ['IVmaj7', 'iii7', 'vi9', 'ii9']], cad: [['ii9', 'V9sus', 'I'], ['IV', 'I']],
      melody: [['piano', 2], ['violins', 2], ['cello', 1], ['altosax', 1]], melody2: [['violins', 2], ['flute', 1]],
      counter: [['cello', 2], ['violas', 1]], pad: 'organ', padRange: [52, 72], padVoices: 3,
      arp: [['piano', 3], ['epiano', 1]], arpPat: 'gospel', bass: [['ebass', 3], ['basses', 1]], bassPat: 'soul', pulse: 'kick',
      color: [['vibes', 1]], colorOdds: 0.06, fx: 'none', density: 0.5, melRange: [60, 81] },
    quietstorm: { name: 'Quiet storm R&B', level: 7.1, bpm: [60, 76], settle: 62, sub: 3, hr: 1, bpb: 4,
      prog: [['Imaj7', 'vi9', 'ii9', 'V9sus'], ['Imaj7', 'vi7', 'IVmaj7', 'V9sus'], ['IVmaj7', 'iii7', 'vi9', 'ii9']],
      B: [['ii9', 'V13', 'Imaj7', 'vi9'], ['IVmaj7', 'V9sus', 'iii7', 'vi9']], cad: [['ii9', 'V13', 'Imaj9']],
      melody: [['altosax', 2], ['sopsax', 2], ['epiano', 1], ['violins', 1]], melody2: [['violins', 2], ['egtr', 1], ['flute', 1]],
      counter: [['violins', 2], ['cello', 1]], pad: 'strings', padRange: [52, 76], padVoices: 3,
      arp: [['epiano', 3], ['piano', 1]], arpPat: 'comp', bass: [['ebass', 3]], bassPat: 'soul', pulse: 'kick',
      color: [['vibes', 1], ['egtr', 1]], colorOdds: 0.08, fx: 'none', density: 0.45, melRange: [60, 79] },
    neosoul: { name: 'Neo-soul', level: 7.7, bpm: [68, 84], settle: 68, sub: 3, hr: 1, bpb: 4, late: 0.035,
      prog: [['ii7', 'V9', 'Imaj7', 'VI7'], ['IVmaj7', 'iii7', 'ii7', 'Imaj7'], ['Imaj9', 'IVmaj9', 'iii7', 'vi9']],
      B: [['ii9', 'V13', 'iii7', 'VI7'], ['IVmaj9', 'V9sus', 'Imaj9', 'vi9']], cad: [['ii9', 'V13', 'Imaj9']],
      melody: [['flute', 2], ['vibes', 2], ['egtr', 1]], melody2: [['egtr', 2], ['flute', 1]],
      counter: [['epiano', 1]], pad: 'epiano', padRange: [52, 74], padVoices: 4,
      arp: [['egtr', 2], ['epiano', 1]], arpPat: 'comp', bass: [['pizzbass', 2], ['ebass', 2]], bassPat: 'soul', pulse: 'kick',
      shaker: 0.08, color: [['vibes', 1]], colorOdds: 0.06, fx: 'none', density: 0.5, melRange: [62, 81] },
    lofi: { name: 'Lo-fi', level: 8.2, bpm: [70, 84], settle: 70, sub: 3, hr: 1, bpb: 4, late: 0.02,
      prog: [['ii9', 'V13', 'Imaj7', 'vi9'], ['IVmaj7', 'iii7', 'ii9', 'Imaj7'], ['Imaj7', 'vi9', 'ii9', 'V9sus']],
      B: [['IVmaj7', 'V9sus', 'iii7', 'vi9']], cad: [['ii9', 'V13', 'Imaj7']],
      melody: [['epiano', 2], ['vibes', 2], ['piano', 1], ['egtr', 1]], melody2: [['vibes', 2], ['flute', 1]],
      counter: [], pad: 'epiano', padRange: [48, 67], padVoices: 4,
      arp: [['egtr', 1]], arpPat: 'sparse', bass: [['ebass', 3]], bassPat: 'soul', pulse: 'kick',
      shaker: 0.10, color: [['vibes', 1]], colorOdds: 0.05, fx: 'none', density: 0.45, melRange: [60, 79] },
    kballad: { name: 'K-ballad', level: 5.3, bpm: [60, 76], settle: 62, sub: 2, hr: 1, bpb: 4,
      prog: [['IVmaj7', 'V7', 'iii7', 'vi7'], ['Iadd9', 'V', 'vi7', 'IVadd9'], ['IVmaj7', 'V', 'iii7', 'vi7']],
      B: [['IVmaj7', 'V7', 'iii7', 'vi7'], ['ii7', 'V', 'Iadd9', 'vi7']], cad: [['IVmaj7', 'Vsus', 'Iadd9']],
      melody: [['piano', 3], ['violin', 2]], melody2: [['violin', 3], ['cello', 1]],
      counter: [['cello', 2], ['violin', 1]], pad: 'strings', padRange: [50, 77], padVoices: 3,
      arp: [['piano', 2], ['steelgtr', 2]], arpPat: 'harp', bass: [['cellos', 2], ['basses', 1]], bassPat: 'long', pulse: 'none',
      color: [['glock', 2]], colorOdds: 0.08, fx: 'none', density: 0.5, melRange: [62, 84] },
    bossa: { name: 'Bossa and bolero', level: 9.0, bpm: [56, 69], settle: 58, sub: 2, hr: 1, bpb: 4,
      prog: [['Imaj7', 'ii7', 'V7', 'Imaj7'], ['ii7', 'V7', 'Imaj7', 'VI7'], ['Imaj7', 'vi7', 'ii7', 'V9']],
      B: [['IVmaj7', 'iv6', 'iii7', 'VI7'], ['ii7', 'V9', 'iii7', 'vi7']], cad: [['ii7', 'V9', 'Imaj9']],
      melody: [['flute', 3], ['clarinet', 1], ['mutedtpt', 1]], melody2: [['clarinet', 2], ['piano', 1]],
      counter: [['clarinet', 1]], pad: 'none', padRange: [52, 74], padVoices: 3,
      arp: [['nylon', 4]], arpPat: 'bossa', bass: [['pizzbass', 3]], bassPat: 'bossa', pulse: 'none',
      shaker: 0.12, color: [['vibes', 1]], colorOdds: 0.05, fx: 'none', density: 0.5, melRange: [62, 84] },
    afrosoul: { name: 'Afro-soul calm', level: 7.0, bpm: [70, 84], settle: 70, sub: 3, hr: 1, bpb: 4,
      prog: [['Imaj9', 'IVmaj9', 'Imaj9', 'IVmaj9'], ['I69', 'IVmaj7', 'ii9', 'V9sus'], ['vi9', 'IVmaj9', 'Imaj9', 'V9sus']],
      B: [['ii9', 'V9sus', 'Imaj9', 'IVmaj9']], cad: [['IV', 'I69']],
      melody: [['kalimba', 2], ['flute', 2], ['steelgtr', 1]], melody2: [['flute', 2], ['piano', 1]],
      counter: [['piano', 1]], pad: 'epiano', padRange: [52, 72], padVoices: 3,
      arp: [['steelgtr', 3]], arpPat: 'fingerpick', bass: [['ebass', 3]], bassPat: 'soul', pulse: 'kick',
      shaker: 0.14, color: [['kalimba', 1]], colorOdds: 0.06, fx: 'none', density: 0.5, melRange: [60, 81] },
    country: { name: 'Acoustic country', level: 8.0, bpm: [60, 80], settle: 62, sub: 2, hr: 1, bpb: 4,
      prog: [['I', 'IV', 'I', 'V'], ['I', 'vi', 'IV', 'V'], ['I', 'IV', 'vi', 'Vsus']],
      B: [['IV', 'I', 'V', 'vi'], ['vi', 'IV', 'I', 'V']], cad: [['Vsus', 'I'], ['IV', 'I']],
      melody: [['violin', 3], ['piano', 1]], melody2: [['piano', 2], ['violin', 1]],
      counter: [['cello', 2]], pad: 'none', padRange: [52, 74], padVoices: 3,
      arp: [['steelgtr', 4], ['nylon', 1]], arpPat: 'fingerpick', bass: [['pizzbass', 2], ['basses', 1]], bassPat: 'half', pulse: 'none',
      color: [], colorOdds: 0, fx: 'none', density: 0.5, melRange: [62, 84] },
    ambient: { name: 'Ambient', level: 7.5, bpm: [50, 60], settle: 52, sub: 2, hr: 4, bpb: 4,
      prog: [['Imaj7', 'IVmaj7'], ['Iadd9', 'IIadd9'], ['Isus2', 'Imaj7']],
      B: [['IVmaj7', 'Iadd9'], ['vi7', 'IVmaj7']], cad: [['IVmaj7', 'Iadd9']],
      melody: [['piano', 3], ['vibes', 1]], melody2: [['vibes', 2], ['piano', 1]],
      counter: [], pad: 'strings', padRange: [52, 76], padVoices: 3,
      arp: [['harp', 1]], arpPat: 'sparse', bass: [['cellos', 2]], bassPat: 'long', pulse: 'none',
      color: [['chimes', 2], ['vibes', 1]], colorOdds: 0.12, fx: 'ocean', density: 0.28, melRange: [62, 81] },
    game: { name: 'Rest area', level: 6.4, bpm: [60, 80], settle: 62, sub: 2, hr: 1, bpb: 4,
      prog: [['IVmaj7', 'V', 'iii7', 'vi7'], ['Iadd9', 'IVadd9', 'Iadd9', 'IVadd9'], ['Imaj7', 'IVmaj7', 'Imaj7', 'V']],
      B: [['vi7', 'IVmaj7', 'Imaj7', 'V'], ['IVmaj7', 'iii7', 'ii7', 'Vsus']], cad: [['IVmaj7', 'Iadd9']],
      melody: [['kalimba', 2], ['glock', 1], ['flute', 2], ['clarinet', 1]], melody2: [['flute', 2], ['vibes', 1]],
      counter: [['clarinet', 1], ['bassoon', 1]], pad: 'none', padRange: [52, 72], padVoices: 3,
      arp: [['nylon', 2], ['piano', 2]], arpPat: 'fingerpick', bass: [['pizzbass', 2], ['piano', 1]], bassPat: 'half', pulse: 'none',
      shaker: 0.08, color: [['chimes', 1], ['glock', 1]], colorOdds: 0.08, fx: 'none', density: 0.5, melRange: [64, 86] }
  };
  // the older style names the player still uses, and the friendly names people may say
  var ALIAS = { calm: 'spa', made: 'symphony', all: 'symphony', auto: 'symphony', deepcalm: 'ambient', lifting: 'pops', escape: 'game',
    classical: 'symphony', rnb: 'quietstorm', 'r&b': 'quietstorm', kpop: 'kballad', 'k-pop': 'kballad', latin: 'bossa', bolero: 'bossa',
    afro: 'afrosoul', amapiano: 'afrosoul', chill: 'lofi', 'lo-fi': 'lofi', 'new age': 'ambient' };
  function styleKey(name) { name = String(name || '').toLowerCase(); return STYLES[name] ? name : (ALIAS[name] || 'symphony'); }

  // ---------- fixed safety rules (the founder can see them; nothing here can be turned off) ----------
  var ROTATE = ['symphony', 'spa', 'pops'];
  var TARGET_LUFS = -18;   // made pieces sit 2 dB under his songs (-16): one step calmer, never a jump
  var RULES = {
    bpmCeiling: 92,            // never faster, whatever anyone sets
    bpmFloor: 40,
    startCeiling: 84,          // the first piece starts at the heart rate, but never above this
    glidePerMin: 1.5,          // slows this many beats a minute until it settles
    userBiasMax: 8,            // a visitor may ask for up to 8 beats faster than the style's own pace
    maxOnsetsPerSec: 4,        // no more than 4 new sounds a second
    spikeDb: 6,                // no note more than 6 dB above the last 3 seconds
    swellDbPer8Bars: 1.5,      // sections swell or fade gently
    upwardKeyChange: false     // the next piece never steps up into a brighter key
  };

  // ---------- melody shapes ----------
  function grid(sub) { return sub === 3 ? [0, 1 / 3, 2 / 3] : [0, 0.5]; }
  function makeRhythm(r, beats, density, sub, minGap) {
    var g = grid(sub), on = [];
    minGap = minGap || 0;
    for (var b = 0; b < beats; b++) {
      for (var i = 0; i < g.length; i++) {
        var strong = (i === 0), p = strong ? density * ((b % 2 === 0) ? 1.15 : 0.85) : density * (sub === 3 ? 0.22 : 0.3);
        if (b === 0 && i === 0) p = Math.max(p, 0.9);
        if (sub === 3 && i === 1) p *= 0.4;   // in the rolling feel, the middle note of each beat is rare
        if (r() < p && (!on.length || b + g[i] - on[on.length - 1] >= minGap - 1e-9)) on.push(b + g[i]);
      }
    }
    if (!on.length) on.push(0);
    var out = [];
    for (var k = 0; k < on.length; k++) {
      var end = (k + 1 < on.length) ? on[k + 1] : beats;
      out.push({ t: on[k], dur: Math.max(0.5, end - on[k]) });
    }
    return out;
  }
  function makeContour(r, n) {   // steps 50%, repeats 24%, small leaps 24%, an octave 2%
    var c = [0];
    for (var i = 1; i < n; i++) {
      var mv = weighted(r, [['step', 50], ['rep', 24], ['skip', 24], ['oct', 2]]), dir = r() < 0.5 ? -1 : 1, d = 0;
      if (mv === 'step') d = dir; else if (mv === 'skip') d = dir * (r() < 0.6 ? 2 : 3); else if (mv === 'oct') d = dir * 7;
      c.push(d);
    }
    return c;
  }

  // ---------- one whole piece ----------
  // opts (the recipe): tension 0..1, hr, startBpm, prevKey, pieceIndex, include[], exclude[], tempoBias, density, brightness
  function compose(seed, laneName, opts) {
    opts = opts || {};
    var styleName = styleKey(opts.style || laneName), S = STYLES[styleName];
    var r = rng(seed);
    var include = opts.include || [], exclude = opts.exclude || [];
    function pickInst(list, fallback) {
      if (!list || !list.length) return fallback || null;
      var ok = list.filter(function (p) { return exclude.indexOf(p[0]) === -1; });
      var wanted = ok.filter(function (p) { return include.indexOf(p[0]) !== -1; });
      if (wanted.length) return weighted(r, wanted);
      if (!ok.length) return fallback || null;
      return weighted(r, ok);
    }
    // how full and strong: meet the person where they are, then ease down piece by piece
    var tension = clamp(opts.tension != null ? +opts.tension : 0.35, 0, 1);
    var idx = Math.max(0, opts.pieceIndex | 0);
    var a0 = clamp((0.2 + 0.5 * tension) * Math.pow(0.85, idx), 0.15, 0.7);
    var densityUser = clamp(opts.density != null ? +opts.density : 1, 0.5, 1.3);
    var bright = clamp(opts.brightness != null ? +opts.brightness : 0, -1, 1);
    // the song creator's choices (all off unless given, so every older piece stays note for note the same)
    var ext = {
      seconds: opts.seconds != null && isFinite(+opts.seconds) ? clamp(+opts.seconds, 45, 150) : null,
      harmony: ['simple', 'warm', 'lush'].indexOf(opts.harmony) !== -1 ? opts.harmony : null,
      voicing: ['close', 'open'].indexOf(opts.voicing) !== -1 ? opts.voicing : null,
      doubling: ['none', 'octave', 'thirds'].indexOf(opts.doubling) !== -1 ? opts.doubling : null,
      blend: ['glow', 'conversation'].indexOf(opts.blend) !== -1 ? opts.blend : null,
      secondDb: opts.secondDb != null && isFinite(+opts.secondDb) ? clamp(+opts.secondDb, -9, 0) : null
    };

    // key: the same key, or a calmer step (down, or to the key of IV); never up a step
    var keys = [0, 2, 3, 5, 7, 8, 10];
    var key;
    if (opts.key != null) key = pc(opts.key);
    else if (opts.prevKey != null) key = pc(opts.prevKey + weighted(r, [[0, 3], [5, 3], [-2, 2], [-3, 1], [-5, 1]]));
    else key = choose(r, keys);

    // tempo: start at the given pace (heart rate or the last piece's end), glide down, never up
    var bias = clamp(opts.tempoBias || 0, -RULES.userBiasMax, RULES.userBiasMax);
    var bpm;
    if (opts.startBpm != null) bpm = +opts.startBpm;
    else bpm = S.bpm[0] + Math.round(r() * (S.bpm[1] - S.bpm[0]) * 0.6);
    bpm = clamp(bpm + (opts.startBpm != null ? 0 : bias), RULES.bpmFloor, Math.min(RULES.bpmCeiling, Math.max(S.bpm[1] + RULES.userBiasMax, opts.startBpm || 0)));
    var settle = Math.max(S.bpm[0], Math.min(S.settle + bias, S.bpm[1]));

    // form: intro, A, A again, B, A once more, outro (about 3 to 5 minutes)
    var form = [['intro', 4], ['A', 8], ['A2', 8], ['B', 8], ['A3', 8], ['outro', 4]];
    var BPB = S.bpb || 4;
    if (ext.seconds) {   // the person chose a short song: the form closest to that length, always ending on its soft outro
      var avgBpm = (bpm + Math.max(settle, bpm - 2)) / 2, wantBars = ext.seconds * avgBpm / 60 / BPB;
      var FORMS = [];
      [[['A', 8]], [['A', 8], ['B', 8]], [['A', 8], ['A2', 8], ['B', 8]], [['A', 8], ['A2', 8], ['B', 8], ['A3', 8]]].forEach(function (core) {
        [2, 4].forEach(function (i) { [4, 6].forEach(function (o) { FORMS.push([['intro', i]].concat(core, [['outro', o]])); }); });
      });
      form = FORMS.reduce(function (best, f) {
        var n = f.reduce(function (a, x) { return a + x[1]; }, 0), nb = best.reduce(function (a, x) { return a + x[1]; }, 0);
        return Math.abs(n - wantBars) < Math.abs(nb - wantBars) ? f : best;
      }, FORMS[0]).map(function (f) { return f.slice(); });
    } else if (40 * BPB / ((bpm + Math.max(settle, bpm - 4)) / 2) < 2.8) form.splice(5, 0, ['B2', 8], ['A4', 8]);   // under about 3 minutes: one more B and A
    var bars = 0; form.forEach(function (f) { bars += f[1]; });
    var totalBeats = bars * BPB;
    var estMin = totalBeats / bpm;   // close enough to set the glide
    var endBpm = bpm <= settle ? bpm : Math.max(settle, bpm - RULES.glidePerMin * estMin);
    endBpm = Math.min(endBpm, bpm);

    // chords, bar by bar
    var H = function (tok) { return reharm(tok, ext.harmony); }, HL = function (a) { return ext.harmony ? a.map(H) : a; };
    var progA = HL(choose(r, S.prog)), progB = HL(choose(r, S.B)), progA2 = r() < 0.5 ? progA : HL(choose(r, S.prog));
    var chordsByBar = [], secOfBar = [];
    form.forEach(function (f) {
      var name = f[0], len = f[1], p = (name === 'B' || name === 'B2') ? progB : (name === 'A2' || name === 'A4' ? progA2 : progA);
      var slots = Math.ceil(len / S.hr), toks = [];
      for (var s = 0; s < slots; s++) toks.push(p[s % p.length]);
      if (name !== 'intro' && name !== 'outro') {
        var cad = HL(choose(r, S.cad));
        if (cad.length <= slots) for (var c = 0; c < cad.length; c++) toks[slots - cad.length + c] = cad[c];
      }
      if (name === 'outro') { var cad0 = HL(S.cad[0]); toks = []; for (s = 0; s < slots; s++) toks.push(s === slots - 1 ? cad0[cad0.length - 1] : (s % 2 ? p[0] : cad0[0])); }
      for (var b = 0; b < len; b++) { chordsByBar.push(parseChord(toks[Math.floor(b / S.hr)], key)); secOfBar.push(name); }
    });
    var chordAt = function (beat) { return chordsByBar[clamp(Math.floor(beat / BPB), 0, bars - 1)]; };

    // the band for this piece
    var band = {
      melody: pickInst(S.melody, ['piano', 'vibes', 'flute', 'clarinet', 'nylon', 'violin', 'harp', 'altosax', 'horn', 'oboe', 'epiano', 'steelgtr', 'egtr', 'sopsax', 'mutedtpt', 'cello', 'kalimba', 'glock', 'tenorsax', 'organ'].filter(function (x) { return exclude.indexOf(x) === -1; })[0] || 'piano'), melody2: pickInst(S.melody2, null), counter: pickInst(S.counter, null),
      arp: pickInst(S.arp, null), bass: pickInst(S.bass, null), color: pickInst(S.color, null)
    };
    if (band.melody2 === band.melody) band.melody2 = null;
    var padInst = S.pad;
    if (padInst === 'strings' && ['violins', 'violas', 'cellos'].every(function (x) { return exclude.indexOf(x) !== -1; })) padInst = 'none';
    if (padInst !== 'strings' && padInst !== 'none' && exclude.indexOf(padInst) !== -1) padInst = 'none';
    // something must always sound from the first beat: a left-out instrument never leaves the piece without its held chords,
    // and with no held chords and no rolling notes, a gentle plucked part or a soft held part comes in
    var freeOf = function (x) { return exclude.indexOf(x) === -1; };
    var freePad = function () {
      if (['violins', 'violas', 'cellos'].some(freeOf)) return 'strings';
      return ['organ', 'epiano', 'bowed', 'clarinet', 'flute', 'horn', 'altosax', 'bassoon', 'vibes', 'harp', 'nylon', 'egtr', 'steelgtr', 'glass', 'kalimba', 'piano'].filter(freeOf)[0] || 'none';
    };
    if (padInst === 'none' && S.pad && S.pad !== 'none') padInst = freePad();
    if (padInst === 'none' && !band.arp) {
      band.arp = ['harp', 'nylon', 'vibes', 'epiano', 'piano', 'steelgtr', 'kalimba'].filter(freeOf)[0] || null;
      if (!band.arp) padInst = freePad();
    }
    // the person's own band, chosen in the lesson: the tune, the chords, the bass and the sparkle
    var ob = opts.band || {}, usable = function (x) { return x && INST[x] && !INST[x].fx && exclude.indexOf(x) === -1; };
    if (usable(ob.melody)) { band.melody = ob.melody; if (band.melody2 === ob.melody) band.melody2 = null; }
    if (usable(ob.bass)) band.bass = ob.bass;
    if (usable(ob.second) && ob.second !== band.melody) band.counter = ob.second;
    if (ob.color === 'none') band.color = null; else if (usable(ob.color)) band.color = ob.color;
    if (ob.pad === 'strings' || usable(ob.pad)) padInst = ob.pad;
    if (include.length && band.counter && include.indexOf(band.counter) === -1 && S.counter.some(function (p) { return include.indexOf(p[0]) !== -1; })) band.counter = pickInst(S.counter, null);

    var ev = [];
    var push = function (inst, t, dur, midi, vel, part) { if (inst) ev.push({ t: t, dur: dur, midi: midi, vel: vel, inst: inst, part: part }); };
    var dbv = function (db) { return Math.pow(10, db / 32); };   // a note's strength to its loudness: vel^1.6 makes 32 dB per 10x
    var baseVel = (40 * a0 + 60) / 127;

    // which parts play in which section (at most one new instrument joins at each 8-bar line)
    var plays = {
      intro: { pad: 1, arp: 1, bass: 0, melody: 0, counter: 0, pulse: 0 },
      A:     { pad: 1, arp: 1, bass: 1, melody: 1, counter: 0, pulse: 1 },
      A2:    { pad: 1, arp: 1, bass: 1, melody: 1, counter: 1, pulse: 1 },
      B:     { pad: 1, arp: 1, bass: 1, melody: 2, counter: 1, pulse: 1 },
      B2:    { pad: 1, arp: 1, bass: 1, melody: 2, counter: 0, pulse: 1 },
      A4:    { pad: 1, arp: 1, bass: 1, melody: 1, counter: 0, pulse: 1 },
      A3:    { pad: 1, arp: 1, bass: 1, melody: 1, counter: 1, pulse: 1 },
      outro: { pad: 1, arp: 1, bass: 1, melody: 0, counter: 0, pulse: 0 }
    };
    // section loudness in dB: gentle, and the end is the softest part
    var SECDB = { intro: -3, A: 0, A2: 0.5, B: (styleName === 'spa' || styleName === 'ambient') ? -1 : 1, A3: 0, B2: -0.5, A4: -1, outro: -4 };

    // pad: a sustained chord each chord change, voice-led
    var prevV = null, padN = S.padVoices || 3;
    if (ext.harmony === 'simple') padN = 3; else if (ext.harmony === 'lush') padN = Math.min(5, padN + 1);
    var openV = ext.voicing ? ext.voicing === 'open' : padInst === 'strings';
    var pr = [S.padRange[0] + Math.round(bright * 2), S.padRange[1] + Math.round(bright * 2)];
    for (var b = 0; b < bars; b += S.hr) {
      if (padInst === 'none') break;
      var ch = chordsByBar[b];
      var v = ext.voicing ? voiceLead(padPcs(ch, padN), prevV, openV ? pr[0] : Math.max(pr[0], 55), Math.min(pr[1], 84), openV)
                          : voiceLead(padPcs(ch, padN), prevV, pr[0], pr[1], padInst === 'strings'); prevV = v;
      var len = Math.min(S.hr, bars - b) * BPB, padVel = baseVel * dbv(-9);
      for (var i = 0; i < v.length; i++) {
        var inst = padInst;
        if (padInst === 'strings') {
          inst = SECTION.strings[Math.min(i, 3)];
          if (v.length === 3) inst = ['cellos', 'violas', 'violins'][i];
          if (v[i] < INST[inst].range[0]) inst = 'cellos';
          if (v[i] > INST[inst].range[1]) inst = 'violins';
          if (exclude.indexOf(inst) !== -1) continue;
        }
        push(inst, b * BPB, len, v[i], padVel * (i === v.length - 1 ? 1.05 : 0.95), 'pad');
      }
    }

    // bass
    var bassR = band.bass ? INST[band.bass].range : [36, 50];
    var bassNote = function (pcn, near) {
      var lo = Math.max(bassR[0], 31), hi = Math.min(bassR[1], 52), best = null, bd = 1e9;
      for (var n = lo; n <= hi; n++) if (pc(n) === pcn) { var d = Math.abs(n - (near || 40)); if (d < bd) { bd = d; best = n; } }
      return best;
    };
    var lastBass = 40;
    for (b = 0; b < bars; b++) {
      if (!band.bass || !plays[secOfBar[b]].bass) continue;
      ch = chordsByBar[b];
      var root = bassNote(ch.root, lastBass); if (root == null) continue; lastBass = root;
      var fifth = bassNote(pc(ch.root + 7), root);
      var bv = baseVel * dbv(-5), t0 = b * BPB, lastBar = (b === bars - 1);
      var nextRoot = b + 1 < bars ? chordsByBar[b + 1].root : ch.root;
      if (S.bassPat === 'long') {
        if (b % S.hr === 0) push(band.bass, t0, Math.min(S.hr, bars - b) * BPB, root, bv, 'bass');
      } else if (S.bassPat === 'half') {
        push(band.bass, t0, 2, root, bv, 'bass');
        if (!lastBar) push(band.bass, t0 + 2, 2, (r() < 0.5 && fifth) ? fifth : root, bv * 0.85, 'bass');
      } else if (S.bassPat === 'soul') {
        push(band.bass, t0, lastBar ? BPB : 2.5, root, bv, 'bass');
        if (!lastBar && nextRoot !== ch.root && r() < 0.6) {   // a step leading into the next chord
          var tgt = bassNote(nextRoot, root), appr = tgt + (tgt > root ? -1 : 1) * (r() < 0.5 ? 1 : 2);
          var aT = S.sub === 3 ? t0 + 3 + 2 / 3 : t0 + 3.5;
          push(band.bass, aT, BPB - (aT - t0), appr, bv * 0.8, 'bass');
        } else if (!lastBar) push(band.bass, t0 + 3, 1, fifth || root, bv * 0.75, 'bass');
      } else if (S.bassPat === 'bossa') {
        push(band.bass, t0, 1.5, root, bv, 'bass');
        if (!lastBar) push(band.bass, t0 + 1.5, 0.5, fifth || root, bv * 0.7, 'bass'), push(band.bass, t0 + 2, 2, fifth || root, bv * 0.85, 'bass');
      }
    }

    // accompaniment patterns
    var arpI = band.arp;
    var arpR = arpI ? [Math.max(INST[arpI].range[0], 48), Math.min(INST[arpI].range[1], 79)] : [48, 79];
    var prevC = null;
    for (b = (padInst === 'none' ? 0 : 1); b < bars; b++) {   // with no held chords, the rolling notes open the piece
      if (!arpI || !plays[secOfBar[b]].arp) continue;
      if (secOfBar[b] === 'intro' && b < 2 && padInst !== 'none') continue;
      ch = chordsByBar[b]; t0 = b * BPB;
      var tones = notesIn(ch.pcs, arpR[0], arpR[1]);
      if (!tones.length) continue;
      var av = baseVel * dbv(-7), outroThin = (secOfBar[b] === 'outro') ? 0.6 : 1;
      if (S.arpPat === 'harp') {
        var step = (bpm > 66 || S.sub === 3) ? 1 : 0.5, k0 = Math.floor(tones.length / 4), up = (b % 2 === 0);
        for (var t = 0, k = 0; t < BPB; t += step * (outroThin < 1 ? 2 : 1), k++) {
          var ix = up ? (k0 + k) % tones.length : (k0 + tones.length - 1 - (k % tones.length));
          push(arpI, t0 + t, step * 2.5, tones[clamp(ix, 0, tones.length - 1)], av * (t === 0 ? 1.1 : 0.9) * outroThin, 'arp');
        }
      } else if (S.arpPat === 'block' || S.arpPat === 'comp') {
        var cv = voiceLead(padPcs(ch, 3), prevC, 55, 74, false); prevC = cv;
        var hits = S.arpPat === 'block' ? [[0, 2, 1], [2, 2, 0.8]] : (S.sub === 3 ? [[0, 2, 1], [2 + 2 / 3, 1.33, 0.7]] : [[0, 2, 1], [2.5, 1.5, 0.7]]);
        hits.forEach(function (h) { cv.forEach(function (n) { push(arpI, t0 + h[0], h[1], n, av * h[2] * outroThin * 0.8, 'arp'); }); });
      } else if (S.arpPat === 'gospel') {
        var gv = voiceLead(padPcs(ch, 3), prevC, 55, 74, false); prevC = gv;
        for (var bt = 0; bt < BPB; bt++) {
          push(arpI, t0 + bt, 1, gv[0], av * (bt % 2 === 0 ? 1 : 0.85) * outroThin, 'arp');
          push(arpI, t0 + bt + 1 / 3 * 2, 0.6, gv[1 + (bt % 2)], av * 0.6 * outroThin, 'arp');
        }
      } else if (S.arpPat === 'fingerpick') {
        var lowR = bassNote(ch.root, 45), fp = tones.filter(function (n) { return n >= 55; });
        if (!fp.length) fp = tones;
        var pat = S.sub === 3 ? [[0, 'b'], [2 / 3, 0], [1 + 1 / 3, 1], [2, 'b'], [2 + 2 / 3, 2], [3 + 1 / 3, 1]] : [[0, 'b'], [0.5, 0], [1, 1], [1.5, 2], [2, 'b'], [2.5, 0], [3, 1], [3.5, 2]];
        pat.forEach(function (p, j) {
          if (outroThin < 1 && j % 2) return;
          var n = p[1] === 'b' ? (lowR ? lowR + 12 * (lowR < 40 ? 1 : 0) : fp[0]) : fp[(p[1] + (b % 2)) % fp.length];
          push(arpI, t0 + p[0], 1.2, n, av * (p[1] === 'b' ? 1 : 0.75) * outroThin, 'arp');
        });
      } else if (S.arpPat === 'bossa') {
        var bv2 = voiceLead(padPcs(ch, 4), prevC, 52, 71, false); prevC = bv2;
        var bossaHits = (b % 2 === 0) ? [[0, 1], [1.5, 0.8], [3, 0.85]] : [[0.5, 0.8], [2, 0.85], [3.5, 0.75]];
        bossaHits.forEach(function (h) { bv2.forEach(function (n) { push(arpI, t0 + h[0], 1.1, n, av * h[1] * 0.75 * outroThin, 'arp'); }); });
      } else if (S.arpPat === 'sparse') {
        if (r() < 0.55) push(arpI, t0 + choose(r, [0, 1, 2]), 3, choose(r, tones), av * 0.8, 'arp');
      }
    }

    // the tune: a 2-bar idea, repeated and answered the way songs do
    var melR = [Math.max(S.melRange[0], INST[band.melody].range[0]) + Math.round(bright * 2), Math.min(S.melRange[1], INST[band.melody].range[1]) + Math.round(bright * 2)];
    if (melR[1] - melR[0] < 12) {   // a lower voice (cello, horn, sax): sing in the middle of its own range, the calmest part of it
      var ir = INST[band.melody].range, mid = Math.round((ir[0] + ir[1]) / 2);
      melR = [Math.max(ir[0] + 2, mid - 7), Math.min(ir[1] - 2, mid + 7)];
    }
    var dens = S.density * densityUser * (0.8 + 0.5 * a0);
    var gap = 0.34 * bpm / 60;   // tune notes at least a third of a second apart
    var motifA = makeRhythm(r, 2 * BPB, dens, S.sub, gap), contourA = makeContour(r, motifA.length);
    var motifB = makeRhythm(r, 2 * BPB, dens * 0.85, S.sub, gap), contourB = makeContour(r, motifB.length);
    var melEvents = [];
    var bar0 = 0;
    form.forEach(function (f) {
      var name = f[0], lenB = f[1], mode = plays[name].melody;
      if (!mode) { bar0 += lenB; return; }
      var inst = (mode === 2 && band.melody2) ? band.melody2 : band.melody;
      var R = [Math.max(melR[0], INST[inst].range[0]), Math.min(melR[1], INST[inst].range[1])];
      if (R[1] - R[0] < 12) R = [INST[inst].range[0], Math.min(INST[inst].range[0] + 19, INST[inst].range[1])];
      var cur = Math.round((R[0] + R[1]) / 2) - ((name === 'B' || name === 'B2') ? 3 : 0);
      for (var ph = 0; ph < lenB; ph += 2) {
        var useB = (name === 'B' || name === 'B2'), motif = useB ? motifB : motifA, contour = (useB ? contourB : contourA).slice();
        if ((ph / 2) % 2 === 1) contour = contour.map(function (c, i) { return i === 0 ? -c : c; });
        if (name === 'A2' && (ph / 2) % 2 === 1) contour = contour.map(function (c) { return c === 0 && r() < 0.4 ? 1 : c; });
        if (name === 'A3' && ph >= lenB - 2) contour = contour.map(function (c, i) { return i > contour.length - 3 ? -Math.abs(c) : c; });
        var phraseEnd = ((ph + 2) % 4 === 0), sectionEnd = (ph + 2 === lenB);
        var start = (bar0 + ph) * BPB;
        var notes = [];
        for (var m = 0; m < motif.length; m++) {
          var at = start + motif[m].t, chm = chordAt(at), sc = scaleAt(key, chm);
          var line = notesIn(sc, R[0], R[1]);
          // move by scale steps from the last note
          var ci = 0, bestD = 1e9;
          for (var q = 0; q < line.length; q++) { var dd = Math.abs(line[q] - cur); if (dd < bestD) { bestD = dd; ci = q; } }
          ci = clamp(ci + (contour[m] || 0), 0, line.length - 1);
          if (ci <= 1 && contour[m] < 0) ci = Math.min(line.length - 1, ci + 2);
          if (ci >= line.length - 2 && contour[m] > 0) ci = Math.max(0, ci - 2);
          var n = line[ci];
          var strong = (Math.abs(motif[m].t % 1) < 1e-6) && (Math.round(motif[m].t) % 2 === 0);
          var last = (m === motif.length - 1);
          if (strong || (sectionEnd && last)) {   // strong beats land on a chord note; a section's last note lands home
            var target = (sectionEnd && last) ? [key, pc(key + 4)] : chm.pcs;
            var bn = n, bd2 = 99;
            for (var y = n - 4; y <= n + 4; y++) if (y >= R[0] && y <= R[1] && target.indexOf(pc(y)) !== -1 && Math.abs(y - n) < bd2) { bd2 = Math.abs(y - n); bn = y; }
            n = bn;
          }
          notes.push({ t: at, dur: motif[m].dur, midi: n, strong: strong });
          cur = n;
        }
        if (phraseEnd) {   // every 4-bar phrase ends on a held note, then a breath
          var keep = notes.filter(function (nn) { return nn.t - start < 2 * BPB - 2; });
          if (!keep.length) keep = [notes[0]];
          keep[keep.length - 1].dur = Math.max(1.5, start + 2 * BPB - 1 - keep[keep.length - 1].t);
          notes = keep;
        }
        notes.forEach(function (nn) {
          var vel = baseVel * (nn.strong ? 1 : 0.87) * (useB ? 0.95 : 1);
          push(inst, nn.t, nn.dur, nn.midi, vel, 'melody');
          melEvents.push({ t: nn.t, midi: nn.midi, dur: nn.dur, vel: vel });
        });
      }
      bar0 += lenB;
    });

    // the person's own blend: the second instrument sings along with the tune, an octave or a harmony below, a little softer
    var sDb = (ext.secondDb != null ? ext.secondDb : 0) + (ext.blend === 'glow' ? -1.5 : 0);
    if (ext.doubling && ext.doubling !== 'none' && band.counter) {
      var dI = band.counter, dR = INST[dI].range;
      melEvents.forEach(function (m) {
        var n;
        if (ext.doubling === 'octave') n = m.midi - 12;
        else {   // a third below, on the notes of the key and chord: the way two voices sing in harmony
          var sc = scaleAt(key, chordAt(m.t)), below = notesIn(sc, m.midi - 5, m.midi - 1);
          n = below.length >= 2 ? below[below.length - 2] : (below.length ? below[0] : m.midi - 12);
        }
        while (n < dR[0]) n += 12;
        while (n > dR[1]) n -= 12;
        if (n < dR[0] || n >= m.midi) return;   // always below the tune, never above it
        push(dI, m.t, m.dur, n, m.vel * dbv(-4 + sDb), 'counter');
      });
    }
    // the second voice: slower notes below the tune, moving against it
    if (band.counter && !(ext.doubling && ext.doubling !== 'none')) {
      var cR = INST[band.counter].range, cr = [Math.max(cR[0], 45), Math.min(cR[1], 69)];
      var curC = Math.round((cr[0] + cr[1]) / 2), melAt = function (t) {
        var best = null; for (var i = 0; i < melEvents.length; i++) { if (melEvents[i].t <= t + 1e-6) best = melEvents[i].midi; else break; } return best;
      };
      for (b = 0; b < bars; b++) {
        var sn = secOfBar[b];
        if (!plays[sn].counter) continue;
        for (var half = 0; half < 2; half++) {
          if (half === 1 && r() < 0.5) continue;
          var tt = b * BPB + half * 2, chc = chordAt(tt);
          var cands = notesIn(half === 0 ? chc.pcs : scaleAt(key, chc), cr[0], cr[1]);
          var mNow = melAt(tt), mPrev = melAt(tt - 2), mDir = (mNow != null && mPrev != null) ? Math.sign(mNow - mPrev) : 0;
          var bestN = null, bestCost = 1e9;
          cands.forEach(function (n) {
            var cost = Math.abs(n - curC);
            if (mDir !== 0 && Math.sign(n - curC) === mDir) cost += 2;   // move against the tune
            if (mNow != null && (n >= mNow - 2)) cost += 20;           // stay below the tune
            if (mNow != null && pc(mNow - n) === 0) cost += 3;         // avoid doubling it
            if (cost < bestCost) { bestCost = cost; bestN = n; }
          });
          if (bestN == null) continue;
          curC = bestN;
          if (ext.blend === 'conversation' && b % 2 === 0) continue;   // conversation: the second voice answers in the other bar
          push(band.counter, tt, half === 0 ? (r() < 0.5 ? 4 : 2) : 2, bestN, baseVel * dbv(-4 + sDb + (ext.blend === 'conversation' ? 1 : 0)), 'counter');
        }
      }
    }

    // the soft pulse: plucked basses or a felt kick, under everything, on the strong beats
    for (b = 0; b < bars; b++) {
      if (!plays[secOfBar[b]].pulse || S.pulse === 'none' || exclude.indexOf('pulse') !== -1) continue;
      t0 = b * BPB;
      if (S.pulse === 'pizz' && exclude.indexOf('pizzbass') === -1) {
        if (b % 2 === 0) { var pr2 = bassNote(chordsByBar[b].root, 40); if (pr2) push('pizzbass', t0, 1, pr2, baseVel * dbv(-10), 'pulse'); }
      } else if (S.pulse === 'kick') {
        push('pulse', t0, 1, 0, baseVel * dbv(-12), 'pulse');
        if (b % 2 === 1) push('pulse', t0 + 2, 1, 0, baseVel * dbv(-15), 'pulse');
      }
    }
    // a shaker, very low, on the eighths, only where the style has one
    if (S.shaker && exclude.indexOf('shaker') === -1) {
      for (b = 0; b < bars; b++) {
        if (!plays[secOfBar[b]].pulse) continue;
        var g2 = grid(S.sub);
        for (var bt2 = 0; bt2 < BPB; bt2++) for (var gi = 0; gi < g2.length; gi += (S.sub === 3 ? 2 : 1))
          push('shaker', b * BPB + bt2 + g2[gi], 0.3, 0, baseVel * dbv(-16) * (gi === 0 ? 1 : 0.8), 'shaker');
      }
    }
    // colour: a few high bell notes on chord tones, rare
    if (band.color) {
      var colR = INST[band.color].range;
      for (b = 4; b < bars - 4; b++) {
        if (r() >= S.colorOdds) continue;
        var ct = notesIn(chordsByBar[b].pcs, Math.max(colR[0], 72), Math.min(colR[1], 91));
        if (ct.length) push(band.color, b * BPB + choose(r, [1, 2, 3]), 3, choose(r, ct), baseVel * dbv(-8), 'color');
      }
    }
    if (S.fx === 'ocean' && exclude.indexOf('ocean') === -1) for (b = 0; b < bars; b += 8) push('ocean', b * BPB, 16, 0, 0.5, 'fx');

    // the person's extra instruments (the song creator): up to two more on the tune and two more on the voice with it.
    // Each extra plays the same line, softer than the one before it (followers sit softer than the lead), inside its own range.
    // A plucked or struck extra under a held line plays an octave up, as a sparkle, where it fits.
    var moreOf = function (list, not) { return (Array.isArray(list) ? list : []).filter(function (x, i, a) { return usable(x) && a.indexOf(x) === i && x !== not; }).slice(0, 2); };
    var tuneMore = moreOf(ob.melodyMore, band.melody), voiceMore = moreOf(ob.secondMore, band.counter);
    var layerOn = function (part, base, extras) {
      if (!extras.length) return;
      var src = ev.filter(function (e) { return e.part === part && (part !== 'melody' || e.inst === base || e.inst === band.melody2); });
      var held = base && INST[base] && INST[base].sus;
      extras.forEach(function (x, k) {
        var R = INST[x].range, up = held && !INST[x].sus ? 12 : 0, cut = dbv(k === 0 ? -6 : -8);
        src.forEach(function (e) {
          var n = e.midi + up;
          if (up && n > R[1]) n -= 12;
          while (n < R[0]) n += 12;
          while (n > R[1]) n -= 12;
          if (n < R[0]) return;
          if (part === 'counter') {   // the voice with it stays below the tune
            var top = null; ev.forEach(function (m) { if (m.part === 'melody' && Math.abs(m.t - e.t) < 0.01) top = top == null ? m.midi : Math.max(top, m.midi); });
            if (top != null && n >= top) n -= 12;
            if (n < R[0]) return;
          }
          push(x, e.t, e.dur, n, e.vel * cut, part);
        });
      });
    };
    layerOn('melody', band.melody, tuneMore);
    layerOn('counter', band.counter, voiceMore);

    // ----- shape and safety -----
    // section loudness, smoothed so nothing jumps
    var secDbAtBar = [];
    for (b = 0; b < bars; b++) secDbAtBar.push(SECDB[secOfBar[b]]);
    var smooth = [];
    for (b = 0; b < bars; b++) {   // limit the change to swellDbPer8Bars over each 8 bars
      var prevDb = b ? smooth[b - 1] : secDbAtBar[0] - 2;
      smooth.push(clamp(secDbAtBar[b], prevDb - RULES.swellDbPer8Bars / 8 * 2, prevDb + RULES.swellDbPer8Bars / 8));
    }
    ev.forEach(function (e) {
      var bb = clamp(Math.floor(e.t / BPB), 0, bars - 1), frac = (e.t / BPB) - bb;
      var db = smooth[bb] + (bb + 1 < bars ? (smooth[bb + 1] - smooth[bb]) * frac : 0);
      // within a piece the music grows a little calmer from start to end
      db += -2 * (e.t / totalBeats) * a0;
      e.vel *= dbv(db);
    });
    ev.sort(function (x, y) { return x.t - y.t || (x.part === 'melody' ? -1 : 1); });

    // beats to seconds, with the tempo gliding straight from bpm to endBpm
    var secOf = function (beat) {
      if (Math.abs(endBpm - bpm) < 1e-6) return beat * 60 / bpm;
      var k = (endBpm - bpm) / totalBeats, x = Math.min(beat, totalBeats);
      return 60 * Math.log((bpm + k * x) / bpm) / k + Math.max(0, beat - totalBeats) * 60 / endBpm;
    };
    // timing wobble shared by everything on the same beat, so a chord stays together
    var beatsList = [], beatIx = {};
    ev.forEach(function (e) { var kb = Math.round(e.t * 12); if (beatIx[kb] == null) { beatIx[kb] = beatsList.length; beatsList.push(kb); } });
    var wob = pink(r, beatsList.length);
    var out = ev.map(function (e, i) {
      var t0s = secOf(e.t), t1s = secOf(e.t + e.dur);
      var lead = e.part === 'melody' ? -0.02 : 0, late = (S.late && (e.part === 'arp' || e.part === 'pulse')) ? S.late : 0;
      var vel = clamp(e.vel * (1 + (r() - 0.5) * 0.1), 0.04, 0.85);
      return { time: Math.max(0, +(t0s + lead + late + wob[beatIx[Math.round(e.t * 12)]] * 0.012).toFixed(4)), dur: +(t1s - t0s).toFixed(4), midi: e.midi, vel: +vel.toFixed(3), inst: e.inst, part: e.part, beat: +e.t.toFixed(4) };
    });
    out.sort(function (x, y) { return x.time - y.time; });
    out = enforce(out);
    var insts = {}; out.forEach(function (e) { insts[e.inst] = 1; });
    var recipe = { v: 2, engine: ENGINE, seed: seed, style: styleName, tension: tension, hr: opts.hr != null ? opts.hr : null,
      startBpm: opts.startBpm != null ? +opts.startBpm : null, prevKey: opts.prevKey != null ? opts.prevKey : null, key: opts.key != null ? opts.key : null, pieceIndex: idx, include: include.slice(), exclude: exclude.slice(),
      tempoBias: bias, density: densityUser, brightness: bright };
    if (opts.band) recipe.band = { melody: ob.melody || null, pad: ob.pad || null, bass: ob.bass || null, color: ob.color || null };
    if (opts.band && ob.second) recipe.band.second = ob.second;
    if (opts.band && tuneMore.length) recipe.band.melodyMore = tuneMore.slice();
    if (opts.band && voiceMore.length) recipe.band.secondMore = voiceMore.slice();
    Object.keys(ext).forEach(function (k) { if (ext[k] != null) recipe[k] = ext[k]; });
    return {
      v: 2, engine: ENGINE, seed: seed, lane: laneName, style: styleName, name: S.name, levelDb: S.level || 0, mode: 'major', key: key,
      bpm: +bpm.toFixed(2), endBpm: +endBpm.toFixed(2), bars: bars, form: form.map(function (f) { return f[0]; }),
      progression: chordsByBar.map(function (c) { return c.tok; }), band: band, insts: Object.keys(insts),
      length: +secOf(totalBeats).toFixed(3), events: out, recipe: recipe,
      band: { melody: band.melody, pad: padInst, bass: band.bass, color: band.color, second: band.counter || null, melodyMore: tuneMore.slice(), secondMore: voiceMore.slice() },
      parts: out.reduce(function (o, e) { o[e.part] = 1; return o; }, {})
    };
  }

  // ---------- the never-provoke check, run on every piece ----------
  var DROP_ORDER = ['shaker', 'color', 'pulse', 'arp', 'counter'];
  function onsetGroups(evts) {   // notes within 50 ms of each other are heard as one sound
    var g = [], last = -1;
    evts.forEach(function (e) { if (e.inst === 'ocean') return; if (last < 0 || e.time - last > 0.05) { g.push(e.time); last = e.time; } });
    return g;
  }
  function worstWindow(evts) {
    var g = onsetGroups(evts), worst = 0, at = 0, j = 0;
    for (var i = 0; i < g.length; i++) { while (g[i] - g[j] >= 1) j++; if (i - j + 1 > worst) { worst = i - j + 1; at = g[j]; } }
    return { count: worst, at: at };
  }
  function enforce(evts) {
    // 1) no more than 4 new sounds a second: thin the extras, least important first
    for (var guard = 0; guard < 400; guard++) {
      var w = worstWindow(evts);
      if (w.count <= RULES.maxOnsetsPerSec) break;
      var removed = false;
      for (var d = 0; d < DROP_ORDER.length && !removed; d++) {
        for (var i = 0; i < evts.length; i++) {
          var e = evts[i];
          if (e.part === DROP_ORDER[d] && e.time >= w.at - 1e-6 && e.time < w.at + 1 && !(e.part !== 'shaker' && e.part !== 'color' && Math.abs(e.beat % 1) < 1e-6 && d >= 3)) {
            var tm = e.time;   // drop the whole chord at that moment, so no part is left half-sounding
            evts = evts.filter(function (x) { return !(x.part === e.part && Math.abs(x.time - tm) < 0.05); });
            removed = true; break;
          }
        }
      }
      if (!removed) {   // as a last step, drop any off-beat accompaniment
        var k = -1;
        for (i = 0; i < evts.length; i++) if (evts[i].time >= w.at && evts[i].time < w.at + 1 && (evts[i].part === 'arp' || evts[i].part === 'counter')) { k = i; break; }
        if (k < 0) break;
        var tk = evts[k].time, pk = evts[k].part;
        evts = evts.filter(function (x) { return !(x.part === pk && Math.abs(x.time - tk) < 0.05); });
      }
    }
    // 2) no note more than 6 dB above what came in the last 3 seconds
    var hist = [];
    evts.forEach(function (e) {
      if (e.inst === 'ocean') return;
      var db = 32 * Math.log10(Math.max(1e-4, e.vel)) + ((INST[e.inst] && INST[e.inst].trim) || 0);
      while (hist.length && hist[0].t < e.time - 3) hist.shift();
      if (hist.length >= 3) {
        var pow = 0; hist.forEach(function (h) { pow += Math.pow(10, h.db / 10); });
        var avg = 10 * Math.log10(pow / hist.length);
        if (db > avg + RULES.spikeDb) { var cut = db - (avg + RULES.spikeDb); e.vel = Math.floor(e.vel * Math.pow(10, -cut / 32) * 1000) / 1000; db = 32 * Math.log10(Math.max(1e-4, e.vel)) + ((INST[e.inst] && INST[e.inst].trim) || 0); }
      }
      hist.push({ t: e.time, db: db });
    });
    return evts;
  }
  // the same checks, as a report (used by the tests and the founder's studio)
  function audit(piece) {
    var w = worstWindow(piece.events), spikes = 0, hist = [];
    piece.events.forEach(function (e) {
      if (e.inst === 'ocean') return;
      var db = 32 * Math.log10(Math.max(1e-4, e.vel)) + ((INST[e.inst] && INST[e.inst].trim) || 0);
      while (hist.length && hist[0].t < e.time - 3) hist.shift();
      if (hist.length >= 3) { var p = 0; hist.forEach(function (h) { p += Math.pow(10, h.db / 10); }); if (db > 10 * Math.log10(p / hist.length) + RULES.spikeDb + 0.05) spikes++; }
      hist.push({ t: e.time, db: db });
    });
    var outOfRange = piece.events.filter(function (e) { var I = INST[e.inst]; return I && I.range && (e.midi < I.range[0] - 0.01 || e.midi > I.range[1] + 0.01); }).length;
    return { maxOnsetsPerSec: w.count, spikes: spikes, bpm: piece.bpm, endBpm: piece.endBpm, speedsUp: piece.endBpm > piece.bpm + 1e-6,
      overCeiling: piece.bpm > RULES.bpmCeiling, outOfRange: outOfRange, trumpetOpen: piece.events.some(function (e) { return e.inst === 'trumpet'; }) };
  }

  // ---------- reverb: a made-up hall, so no outside file is needed ----------
  function makeIR(ctx, seconds, seed) {
    var r = rng(seed || 7), rate = ctx.sampleRate, len = Math.floor(rate * seconds);
    var buf = ctx.createBuffer(2, len, rate);
    for (var ch = 0; ch < 2; ch++) {
      var d = buf.getChannelData(ch), lp = 0;
      for (var i = 0; i < len; i++) {
        var t = i / rate, env = Math.exp(-3.2 * t / seconds * 2.3), x = (r() * 2 - 1) * env;
        lp += (x - lp) * (0.55 - 0.4 * (t / seconds));
        d[i] = lp * (i < rate * 0.012 ? i / (rate * 0.012) : 1);
      }
    }
    return buf;
  }

  // ---------- the player ----------
  var PARTS = ['melody', 'counter', 'pad', 'arp', 'bass', 'pulse', 'shaker', 'color', 'fx'];
  // a channel strip of the soundboard, top to bottom, like a studio console
  var ZG_readLevel = null;
  var STRIP = { trim: 0, hpOn: 0, hpHz: 80, low: 0, mid: 0, midHz: 1000, high: 0, send: 1, pan: 0, mute: 0, solo: 0 };
  var STRIP_LIMITS = { trim: [-12, 12], hpHz: [20, 1000], low: [-12, 12], mid: [-12, 12], midHz: [200, 5000], high: [-12, 12], send: [0, 1.5], pan: [-1, 1] };
  function cleanStrip(o) {
    var out = {}; o = o || {};
    Object.keys(STRIP).forEach(function (k) {
      var v = o[k] == null ? STRIP[k] : +o[k];
      if (!isFinite(v)) v = STRIP[k];
      if (k === 'hpOn' || k === 'mute' || k === 'solo') v = v ? 1 : 0;
      else if (STRIP_LIMITS[k]) v = clamp(v, STRIP_LIMITS[k][0], STRIP_LIMITS[k][1]);
      out[k] = v;
    });
    return out;
  }
  // move a dial smoothly (no clicks), and never with a value a browser would refuse
  function glide(param, v, ctx, tc) {
    if (!isFinite(v)) return;
    try { var t = ctx.currentTime; param.cancelScheduledValues(t); param.setTargetAtTime(v, t, tc || 0.03); } catch (e) { try { param.value = v; } catch (e2) {} }
  }
  function fadeOut(list, now, sec, keep) {
    list.forEach(function (g) { try { g.gain.cancelScheduledValues(now); g.gain.setValueAtTime(g.gain.value, now); g.gain.linearRampToValueAtTime(0.0001, now + sec); } catch (e) {} });
    if (!keep) setTimeout(function () { list.forEach(function (g) { try { g.disconnect(); } catch (e) {} }); }, sec * 1000 + 500);
  }
  var MAKEUP_DB = 5;
  function Player(ctx, dest, base, more) {
    this.ctx = ctx; this.dest = dest;
    this.base = (base || '/audio/inst/').replace(/\/?$/, '/');
    this.more = more || ['manifest.json', 'manifest2.json'];   // the first instruments, then the orchestra
    this.man = null; this.buffers = {}; this.loading = {}; this.fileBase = {};
    // master: a gentle low cut and high cut (no rumble, no harsh highs), then the room
    // made music is written softer than the songs (about -21 to -26 LUFS): 5 dB of makeup brings it near the songs' -16 LUFS
    this.out = ctx.createGain(); this.out.gain.value = Math.pow(10, MAKEUP_DB / 20);
    this.hp = ctx.createBiquadFilter ? ctx.createBiquadFilter() : null;
    this.lp = ctx.createBiquadFilter ? ctx.createBiquadFilter() : null;
    var tail = this.out;
    if (this.hp && this.lp) {
      this.hp.type = 'highpass'; this.hp.frequency.value = 40; this.lp.type = 'lowpass'; this.lp.frequency.value = 11000;
      this.out.connect(this.hp); this.hp.connect(this.lp); tail = this.lp;
    }
    // a safety ceiling: it only acts if a rare chord would come within 3 dB of the top, so nothing can ever jump out
    this.limit = ctx.createDynamicsCompressor ? ctx.createDynamicsCompressor() : null;
    if (this.limit) {
      try { this.limit.threshold.value = -2; this.limit.knee.value = 2; this.limit.ratio.value = 20; this.limit.attack.value = 0.003; this.limit.release.value = 0.3; } catch (e) {}
      tail.connect(this.limit); tail = this.limit;
    }
    tail.connect(dest);
    this.dry = ctx.createGain(); this.dry.gain.value = 0.78;
    this.wet = ctx.createGain(); this.wet.gain.value = 0.32;
    this.verb = ctx.createConvolver();
    try { this.verb.buffer = makeIR(ctx, 3.6, 11); } catch (e) {}
    this.dry.connect(this.out); this.wet.connect(this.verb); this.verb.connect(this.out);
    this.piece = null; this.pieceGain = null; this.roleGains = null; this.t0 = 0; this.cursor = 0; this.timer = null;
    this.lane = 'symphony'; this.seed = (Date.now() % 100000) + 1; this.playing = false; this.onpiece = null;
    // the studio's dials: each part's level in dB, and settings that shape the next piece
    this.roleDb = { melody: 0, counter: 0, pad: 0, arp: 0, bass: 0, pulse: 0, shaker: 0, color: 0, fx: 0 };
    this.opts = { style: null, include: [], exclude: [], tempoBias: 0, density: 1, brightness: 0 };
    this.session = { started: null, index: 0, bpm: null, key: null };
    this.history = [];   // every recipe played in this visit, newest last
    this.readTension = function () {
      try {
        var L = root._threeLens;
        if (L && L.self != null && Date.now() - (L.at || 0) < 10 * 60e3) return +L.self;
        var s = root._selfCalm;
        if (s && s.v != null && Date.now() - (s.at || 0) < 10 * 60e3) return 1 - (+s.v > 1 ? +s.v / 10 : +s.v);
      } catch (e) {}
      return null;
    };
    this.readHeart = function () {
      try { if (root._heartBPM && (root._heartTier === 'measured' || root._heartTier === 'estimated')) return +root._heartBPM; } catch (e) {}
      return null;
    };
  }
  Player.prototype.load = function () {
    var self = this;
    if (self.man) return Promise.resolve(self.man);
    var merged = { instruments: {} };
    return Promise.all(self.more.map(function (f) {
      return fetch(self.base + f).then(function (r) { if (r.ok === false) throw new Error(f); return r.json(); }).then(function (m) {
        Object.keys(m.instruments || {}).forEach(function (k) { if (!merged.instruments[k]) merged.instruments[k] = m.instruments[k]; });
      }).catch(function () {});
    })).then(function () { self.man = merged; return merged; });
  };
  Player.prototype.rowsFor = function (inst, midis) {
    var rows = (this.man.instruments[inst] || []), pick = {};
    if (!midis || !midis.length || (rows.length && rows[0].sounding_midi == null)) return rows.slice(0, rows.length && rows[0].sounding_midi == null ? 2 : rows.length);
    midis.forEach(function (m) {
      var best = null, bd = 1e9;
      rows.forEach(function (r) { var d = Math.abs(r.sounding_midi - m) + (r.sounding_midi > m ? 0.1 : 0); if (d < bd) { bd = d; best = r; } });
      if (best) pick[best.file] = best;
    });
    return Object.keys(pick).map(function (k) { return pick[k]; });
  };
  Player.prototype.need = function (insts, piece) {
    var self = this, jobs = [], want = {};
    if (piece) piece.events.forEach(function (e) { (want[e.inst] = want[e.inst] || {})[e.midi] = 1; });
    insts.forEach(function (inst) {
      var rows = self.rowsFor(inst, want[inst] ? Object.keys(want[inst]).map(Number) : null);
      rows.forEach(function (row) {
        if (self.buffers[row.file]) return;
        if (self.loading[row.file]) { jobs.push(self.loading[row.file]); return; }
        var p = fetch(self.base + row.file).then(function (r) { return r.arrayBuffer(); }).then(function (ab) {
          return new Promise(function (res, rej) { var q = self.ctx.decodeAudioData(ab, res, rej); if (q && q.then) q.then(res, rej); });
        }).then(function (buf) { self.buffers[row.file] = buf; delete self.loading[row.file]; })
          .catch(function () { delete self.loading[row.file]; self.failed = (self.failed || 0) + 1; });
        self.loading[row.file] = p; jobs.push(p);
      });
    });
    return Promise.all(jobs);
  };
  Player.prototype.sampleFor = function (inst, midi) {
    var rows = (this.man && this.man.instruments[inst]) || [], best = null, bd = 1e9;
    for (var i = 0; i < rows.length; i++) {
      if (!this.buffers[rows[i].file]) continue;
      var sm = rows[i].sounding_midi;
      if (sm == null) { best = rows[i]; break; }
      var dd = Math.abs(sm - midi) + (sm > midi ? 0.1 : 0);   // slowed a little sounds more natural than sped up
      if (dd < bd) { bd = dd; best = rows[i]; }
    }
    return best;
  };
  Player.prototype.note = function (e, when, roles) {
    var row = this.sampleFor(e.inst, e.midi);
    if (!row) return;
    var I = INST[e.inst] || { atk: 0.004, rel: 1.2, pan: 0, trim: 0 };
    var ctx = this.ctx, buf = this.buffers[row.file];
    var rate = (row.sounding_midi != null && e.midi) ? Math.pow(2, (e.midi - row.sounding_midi) / 12) : 1;
    var amp = Math.pow(10, ((row.gain_db || 0) + (I.trim || 0)) / 20) * Math.pow(e.vel, 1.6) * 0.1;
    var bus = (roles && roles[e.part]) || (roles && roles.melody);
    var outNode = bus, pan = null;
    if (ctx.createStereoPanner) { pan = ctx.createStereoPanner(); pan.pan.value = I.pan || 0; pan.connect(bus); outNode = pan; }
    var hold = Math.max(0.25, e.dur), rel = Math.max(0.15, I.rel), bufLen = buf.duration / rate;
    var atk = Math.min(I.atk, Math.max(0.004, hold * 0.4));
    if (I.sus && hold + rel > bufLen - 0.2) {
      // a long held note: overlap fresh copies of the sustain so it never runs out (like a new bow stroke, without the attack)
      var seg = Math.max(1.2, bufLen - 1.6), xf = 0.9, start = when, n = 0;
      while (start < when + hold && n < 40) {
        var segEnd = Math.min(start + seg, when + hold), isLast = segEnd >= when + hold - 1e-6;
        var src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = buf; src.playbackRate.value = rate;
        var off = n === 0 ? 0 : Math.min(0.8, bufLen * 0.25) * rate;
        var a0 = n === 0 ? atk : xf, stopAt = isLast ? segEnd + rel : segEnd + xf;
        stopAt = Math.min(stopAt, start + (buf.duration - off) / rate);
        g.gain.setValueAtTime(0, start); g.gain.linearRampToValueAtTime(amp, start + a0);
        g.gain.setValueAtTime(amp, Math.max(start + a0, stopAt - (isLast ? rel : xf)));
        g.gain.linearRampToValueAtTime(0.0001, stopAt);
        src.connect(g); g.connect(outNode); src.start(start, off); src.stop(stopAt + 0.05);
        if (isLast) break;
        start = segEnd; n++;
      }
      return;
    }
    var s2 = ctx.createBufferSource(), g2 = ctx.createGain();
    s2.buffer = buf; s2.playbackRate.value = rate;
    var end = Math.max(when + 0.06, Math.min(when + hold + rel, when + bufLen));
    rel = Math.min(rel, end - when - 0.02);
    g2.gain.setValueAtTime(0, when);
    g2.gain.linearRampToValueAtTime(amp, when + atk);
    g2.gain.setValueAtTime(amp, Math.max(when + atk, end - rel));
    g2.gain.exponentialRampToValueAtTime(0.0001, end);
    s2.connect(g2); g2.connect(outNode);
    s2.start(when); s2.stop(end + 0.05);
  };
  Player.prototype.instsOf = function (piece) { var s = {}; piece.events.forEach(function (e) { s[e.inst] = 1; }); return Object.keys(s); };
  Player.prototype.begin = function (piece, fadeIn) {
    var ctx = this.ctx, self = this;
    // each piece has its own fade on every part, in front of the shared channel strips (the soundboard)
    var roles = {}, fades = [];
    var now = ctx.currentTime + 0.12, lvl = Math.pow(10, (piece.levelDb || 0) / 20);
    PARTS.forEach(function (p) {
      var g = ctx.createGain(); g.gain.value = 0; g.connect(self.strip(p).inp); roles[p] = g; fades.push(g);
      g.gain.setValueAtTime(0, now); g.gain.linearRampToValueAtTime(lvl, now + Math.max(2, fadeIn || 2));   // every entry fades in over at least 2 s
    });
    if (this.pieceGain) fadeOut(this.pieceGain, now, 3);
    this.piece = piece; this.pieceGain = fades; this.roleGains = roles; this.t0 = now; this.cursor = 0;
    this.session.index++; this.session.bpm = piece.endBpm; this.session.key = piece.key;
    this.history.push(piece.recipe); if (this.history.length > 50) this.history.shift();
    if (this.onpiece && !this._quiet) try { this.onpiece(piece); } catch (e) {}
    try { if (root.dispatchEvent && root.CustomEvent) root.dispatchEvent(new root.CustomEvent('zg-piece', { detail: piece.recipe })); } catch (e) {}
  };
  Player.prototype.tick = function () {
    if (!this.piece || !this.playing) return;
    var ctx = this.ctx, hidden = (typeof document !== 'undefined' && document.hidden);
    var horizon = ctx.currentTime + (hidden ? 1.5 : 0.15), ev = this.piece.events;
    while (this.cursor < ev.length && this.t0 + ev[this.cursor].time < horizon) {
      var e = ev[this.cursor++], when = this.t0 + e.time;
      if (when >= ctx.currentTime - 0.02) this.note(e, Math.max(when, ctx.currentTime), this.roleGains);
    }
    if (this.single) {   // one piece between two of his songs: tell the site 8 s before the end, then let it go
      var sg = this.single;
      if (!sg.fired && this.t0 + this.piece.length - 8 < horizon) { sg.fired = true; if (sg.onEnding) try { sg.onEnding(this.piece); } catch (e) {} }
      if (this.t0 + this.piece.length + 1 < ctx.currentTime) { this.single = null; this.stop(2); }
      return;
    }
    if (this.t0 + this.piece.length - 2 < horizon && !this._queued) {
      this._queued = true;
      var self = this;
      this.prepare(this.lane).then(function (p) { self._queued = false; if (self.playing) self.begin(p, 2.5); },
        function () { setTimeout(function () { self._queued = false; }, 3000); });
    }
  };
  // the recipe for the next piece, from the person's state and the dials
  Player.prototype.nextRecipe = function (lane) {
    var o = this.opts, s = this.session, ln = o.style || lane || this.lane;
    if (ln === 'rotate') ln = ROTATE[s.index % ROTATE.length];   // his three channels in turn: Symphony, Spa, Pops
    var style = styleKey(ln), S = STYLES[style];
    this.seed = (this.seed * 48271) % 2147483647;
    var hr = this.readHeart(), tension = this.readTension();
    var start;
    if (s.bpm == null) {   // the first piece: near the heart rate, never above 84, or 78 with no reading
      start = hr ? Math.min(hr, RULES.startCeiling) : 78;
      start = Math.min(start, S.bpm[1] + 12);
    } else start = s.bpm;   // carry on from where the last piece ended: never faster on its own
    start = clamp(start + (o.tempoBias || 0), Math.max(RULES.bpmFloor, S.bpm[0]), Math.min(RULES.bpmCeiling, Math.max(S.bpm[1] + RULES.userBiasMax, s.bpm == null ? start : s.bpm)));
    return { seed: this.seed, style: style, tension: tension != null ? tension : 0.35, hr: hr, startBpm: start,
      prevKey: s.key, pieceIndex: s.index, include: (o.include || []).slice(), exclude: (o.exclude || []).slice(),
      tempoBias: o.tempoBias || 0, density: o.density || 1, brightness: o.brightness || 0 };
  };
  Player.prototype.ready = function (p) {
    var self = this;
    return this.load().then(function () { return self.need(self.instsOf(p), p); }).then(function () {
      if (!Object.keys(self.buffers).length) throw new Error('no instrument recordings could be loaded');
      return p;
    });
  };
  Player.prototype.prepare = function (lane) {
    var rc = this.nextRecipe(lane);
    return this.ready(compose(rc.seed, rc.style, rc));
  };
  Player.prototype.start = function (lane) {
    var self = this;
    this.lane = lane || this.lane; this.playing = true; this._queued = false; this.single = null;
    if (this.session.started == null) this.session.started = Date.now();
    if (!this.timer) this.timer = setInterval(function () { self.tick(); }, 25);
    return this.prepare(this.lane).then(function (p) { if (self.playing) self.begin(p, 2); return p; });
  };
  Player.prototype.next = function (lane) {
    var self = this; if (lane) this.lane = lane;
    if (!this.playing) return this.start(this.lane);
    return this.prepare(this.lane).then(function (p) { if (self.playing) self.begin(p, 2.5); return p; });
  };
  // one made piece between his songs. near = {key: the song's key as 0-11, minor: true|false, bpm: the song's beat}
  // the piece starts in a key close to the song (same, or one step round the circle) and never faster than the song or the session
  Player.prototype.prepareOne = function (lane, near) {   // write it and load its instruments ahead, while the song still plays
    near = near || {};
    var rc = this.nextRecipe(lane || this.lane);
    if (near.key != null && near.key !== '') rc.prevKey = ((+near.key + (near.minor ? 3 : 0)) % 12 + 12) % 12;
    if (near.bpm) {
      var cap = Math.min(+near.bpm, this.session.bpm != null ? this.session.bpm : RULES.startCeiling, RULES.startCeiling);
      rc.startBpm = clamp(Math.min(rc.startBpm, cap), Math.max(RULES.bpmFloor, Math.min(cap, STYLES[rc.style].bpm[0])), RULES.bpmCeiling);   // a slow song is never followed by a faster piece, even below the style's usual range
    }
    return this.ready(compose(rc.seed, rc.style, rc));
  };
  Player.prototype.playPrepared = function (p, onEnding) {
    var self = this;
    this.playing = true; this._queued = false;
    if (this.session.started == null) this.session.started = Date.now();
    if (!this.timer) this.timer = setInterval(function () { self.tick(); }, 25);
    this.single = { onEnding: onEnding, fired: false };
    this.begin(p, 4);
    return p;
  };
  // one made piece between his songs. near = {key: the song's key as 0-11, minor: true|false, bpm: the song's beat}
  // the song creator: swap in a changed version of the song that is playing, at the same place, with a short soft crossfade.
  // Nothing starts over: the new version picks up the same distance through the song, on the next beat.
  Player.prototype.morph = function (p, fade) {
    if (!this.piece || !this.playing) return this.playPrepared(p, this.single && this.single.onEnding);
    var ctx = this.ctx, old = this.piece, el = Math.max(0, ctx.currentTime + 0.12 - this.t0);
    var at = Math.min(el * (p.length / Math.max(1, old.length)), Math.max(0, p.length - 10));
    var beat = 60 / Math.max(40, p.bpm || 60); at = Math.ceil(at / beat) * beat;
    var sg = this.single; this.single = sg ? { onEnding: sg.onEnding, fired: sg.fired } : null;
    this._quiet = true; try { this.begin(p, fade != null ? fade : 1.2); } finally { this._quiet = false; }
    this.t0 = this.t0 - at;
    var ev = p.events, i = 0; while (i < ev.length && ev[i].time < at) i++; this.cursor = i;
    return p;
  };
  // how far the song has played, 0 to 1 (for the line under the Play button)
  Player.prototype.progress = function () { if (!this.piece || !this.playing) return 0; return clamp((this.ctx.currentTime - this.t0) / Math.max(1, this.piece.length), 0, 1); };
  // the piece starts in a key close to the song (same, or one step round the circle) and never faster than the song or the session
  Player.prototype.playOne = function (lane, near, onEnding) {
    var self = this;
    if (lane) this.lane = lane;
    return this.prepareOne(this.lane, near).then(function (p) { return self.playPrepared(p, onEnding); });
  };
  Player.prototype.replay = function (recipe, fadeIn) {   // play a saved piece again, note for note
    var self = this, p = compose(recipe.seed, recipe.style, recipe), my = (this._replays = (this._replays || 0) + 1);
    this.playing = true; this.single = null;
    if (!this.timer) this.timer = setInterval(function () { self.tick(); }, 25);
    return this.ready(p).then(function () { if (self.playing && my === self._replays) self.begin(p, fadeIn != null ? fadeIn : 2.5); return p; });
  };
  // get a piece's instruments ready ahead of time, so a later Play starts at once
  Player.prototype.preload = function (recipe) { var p = compose(recipe.seed, recipe.style, recipe); return this.ready(p); };
  // hear one instrument alone: a few soft notes, about four seconds, on its own (used to choose instruments)
  Player.prototype.audition = function (inst, midis) {
    var self = this, I = INST[inst];
    if (!I || I.fx) return Promise.reject(new Error('unknown instrument'));
    var mid = Math.round((I.range[0] + I.range[1]) / 2), base = mid - (mid % 12);
    midis = midis || [base, base + 4, base + 7, base + 12].filter(function (m) { return m >= I.range[0] && m <= I.range[1]; });
    if (midis.length < 3) midis = [mid - 5, mid - 1, mid + 2];
    var p = { events: midis.map(function (m, i) { return { inst: inst, midi: m, time: i * 0.7, dur: i === midis.length - 1 ? 1.6 : 0.65, vel: 0.62, part: 'melody' }; }) };
    return this.load().then(function () { return self.need([inst], p); }).then(function () {
      if (self._aud) { try { fadeOut([self._aud], self.ctx.currentTime, 0.3); } catch (e) {} }
      var g = self.ctx.createGain(); g.gain.value = 1.4; g.connect(self.dry); self._aud = g;
      var t = self.ctx.currentTime + 0.08, any = false;
      p.events.forEach(function (e) { if (self.sampleFor(inst, e.midi)) { any = true; self.note(e, t + e.time, { melody: g }); } });
      if (!any) throw new Error('the recordings for this instrument did not arrive');
      return { seconds: p.events[p.events.length - 1].time + 2.2 };
    });
  };
  // the curve a channel's tone dials make, in dB, at the frequencies asked for (for the picture on the soundboard)
  Player.prototype.curve = function (part, freqs) {
    var s = this.strip(part), out = new Float32Array(freqs.length), mag = new Float32Array(freqs.length), ph = new Float32Array(freqs.length);
    [s.hp, s.lo, s.mid, s.hi].forEach(function (f) {
      if (!f || !f.getFrequencyResponse) return;
      f.getFrequencyResponse(freqs, mag, ph);
      for (var i = 0; i < freqs.length; i++) { var m = mag[i]; if (isFinite(m) && m > 0) out[i] += 20 * Math.log10(m); }
    });
    return out;
  };
  // what a channel is playing right now, frequency by frequency (for the moving picture behind the curve)
  Player.prototype.spectrum = function (part) {
    var s = this.strips && this.strips[part];
    if (!s || !s.an || !s.an.getFloatFrequencyData) return null;
    s.fbuf = s.fbuf || new Float32Array(s.an.frequencyBinCount); s.an.getFloatFrequencyData(s.fbuf);
    return { data: s.fbuf, rate: this.ctx.sampleRate };
  };
  Player.prototype.stop = function (fade) {
    this.playing = false; this.single = null;
    var now = this.ctx.currentTime;
    if (this.pieceGain) { fadeOut(this.pieceGain, now, Math.max(2, fade || 2), true); }
    if (this.timer) { clearInterval(this.timer); this.timer = null; }
  };
  Player.prototype.resetSession = function () { this.session = { started: null, index: 0, bpm: null, key: null }; };
  // the studio and visitor controls
  Player.prototype.setRoleDb = function (part, db) {
    db = clamp(+db || 0, -40, 6); this.roleDb[part] = db;
    if (PARTS.indexOf(part) >= 0) glide(this.strip(part).fader.gain, Math.pow(10, db / 20), this.ctx, 0.05);
  };
  Player.prototype.setOptions = function (o) {
    var self = this;
    Object.keys(o || {}).forEach(function (k) { if (k in self.opts) self.opts[k] = o[k]; });
    this.opts.tempoBias = clamp(+this.opts.tempoBias || 0, -RULES.userBiasMax, RULES.userBiasMax);
    this.opts.density = clamp(+this.opts.density || 1, 0.5, 1.3);
    this.opts.brightness = clamp(+this.opts.brightness || 0, -1, 1);
    if (this.lp) { try { this.lp.frequency.setTargetAtTime(10000 + 1500 * this.opts.brightness, this.ctx.currentTime, 0.5); } catch (e) {} }
    if (this.opts.style) this.opts.style = styleKey(this.opts.style);
  };
  Player.prototype.setRoom = function (wet) { wet = clamp(+wet, 0, 0.7); if (!isFinite(wet)) return; try { this.wet.gain.setTargetAtTime(wet, this.ctx.currentTime, 0.4); } catch (e) { try { this.wet.gain.value = wet; } catch (e2) {} } };
  // the soundboard: one strip per part. Starting level, low cut, three tone dials, room send, left/right, silence, only-this, loudness
  Player.prototype.strip = function (part) {
    this.strips = this.strips || {};
    if (this.strips[part]) return this.strips[part];
    var ctx = this.ctx, s = { set: cleanStrip(null) };
    s.inp = ctx.createGain(); var tail = s.inp;
    if (ctx.createBiquadFilter) {
      s.hp = ctx.createBiquadFilter(); s.hp.type = 'highpass'; s.hp.frequency.value = 10; s.hp.Q.value = 0.7;
      s.lo = ctx.createBiquadFilter(); s.lo.type = 'lowshelf'; s.lo.frequency.value = 250;   // 250 Hz: low enough for warmth, high enough to hear on a laptop or phone s.lo.gain.value = 0;
      s.mid = ctx.createBiquadFilter(); s.mid.type = 'peaking'; s.mid.frequency.value = 1000; s.mid.Q.value = 0.9; s.mid.gain.value = 0;
      s.hi = ctx.createBiquadFilter(); s.hi.type = 'highshelf'; s.hi.frequency.value = 5000; s.hi.gain.value = 0;
      tail.connect(s.hp); s.hp.connect(s.lo); s.lo.connect(s.mid); s.mid.connect(s.hi); tail = s.hi;
    }
    if (ctx.createStereoPanner) { s.pan = ctx.createStereoPanner(); tail.connect(s.pan); tail = s.pan; }
    s.mute = ctx.createGain(); tail.connect(s.mute);
    s.fader = ctx.createGain(); s.fader.gain.value = Math.pow(10, (this.roleDb[part] || 0) / 20); s.mute.connect(s.fader);
    s.send = ctx.createGain(); s.send.gain.value = 1;
    s.fader.connect(this.dry); s.fader.connect(s.send); s.send.connect(this.wet);
    this.strips[part] = s;
    if (this.meters) this.meterOn(part);
    return s;
  };
  Player.prototype.setStrip = function (part, o) {
    if (PARTS.indexOf(part) < 0) return null;
    var s = this.strip(part), ctx = this.ctx, v = cleanStrip(Object.assign({}, s.set, o || {}));
    s.set = v;
    glide(s.inp.gain, Math.pow(10, v.trim / 20), ctx);
    if (s.hp) {
      glide(s.hp.frequency, v.hpOn ? v.hpHz : 10, ctx);
      glide(s.lo.gain, v.low, ctx); glide(s.mid.gain, v.mid, ctx); glide(s.mid.frequency, v.midHz, ctx); glide(s.hi.gain, v.high, ctx);
    }
    if (s.pan) glide(s.pan.pan, v.pan, ctx);
    glide(s.send.gain, v.send, ctx);
    this.applySolo();
    return v;
  };
  Player.prototype.setStrips = function (all) { var self = this; Object.keys(all || {}).forEach(function (p) { self.setStrip(p, all[p]); }); };
  Player.prototype.applySolo = function () {
    var self = this, any = PARTS.some(function (p) { return self.strips && self.strips[p] && self.strips[p].set.solo; });
    PARTS.forEach(function (p) {
      var s = self.strip(p), on = !s.set.mute && (!any || s.set.solo);
      glide(s.mute.gain, on ? 1 : 0, self.ctx, 0.02);
    });
  };
  // level meters (only the studio turns these on)
  Player.prototype.meterOn = function (part) {
    var s = this.strips[part];
    if (!s || s.an || !this.ctx.createAnalyser) return;
    s.an = this.ctx.createAnalyser(); s.an.fftSize = 1024; s.buf = new Float32Array(s.an.fftSize); s.fader.connect(s.an);
  };
  Player.prototype.enableMeters = function () {
    var self = this; this.meters = true;
    PARTS.forEach(function (p) { self.strip(p); self.meterOn(p); });
    return this;
  };
  function readLevel(an, buf) {
    if (!an) return { rms: -120, peak: -120 };
    an.getFloatTimeDomainData(buf);
    var pk = 0, sq = 0;
    for (var i = 0; i < buf.length; i++) { var x = buf[i]; if (!isFinite(x)) return { rms: -120, peak: -120, bad: true }; var a = x < 0 ? -x : x; if (a > pk) pk = a; sq += x * x; }
    var rms = Math.sqrt(sq / buf.length);
    return { rms: rms > 1e-6 ? 20 * Math.log10(rms) : -120, peak: pk > 1e-6 ? 20 * Math.log10(pk) : -120 };
  }
  ZG_readLevel = readLevel;
  Player.prototype.levels = function () {
    var self = this, out = {};
    PARTS.forEach(function (p) { var s = self.strips && self.strips[p]; out[p] = s && s.an ? readLevel(s.an, s.buf) : { rms: -120, peak: -120 }; });
    return out;
  };
  Player.prototype.health = function () {
    return { loaded: Object.keys(this.buffers).length, loading: Object.keys(this.loading).length, failed: this.failed || 0,
      state: this.ctx.state, time: this.ctx.currentTime, playing: this.playing };
  };

  // how bright each instrument sounds, 0 dark to 1 bright (ordered from published timbre studies), and its family
  var TONE = { cellos: 0.12, cello: 0.15, basses: 0.05, bassoon: 0.15, horn: 0.18, trombone: 0.22, violas: 0.28, clarinet: 0.30, nylon: 0.32,
    organ: 0.32, tenorsax: 0.36, harp: 0.38, piano: 0.40, epiano: 0.40, steelgtr: 0.45, egtr: 0.42, flute: 0.46, altosax: 0.48, violins: 0.50,
    violin: 0.55, vibes: 0.55, bowed: 0.55, oboe: 0.66, sopsax: 0.66, mutedtpt: 0.70, kalimba: 0.70, glass: 0.72, glock: 0.85, chimes: 0.85,
    pizzbass: 0.10, ebass: 0.10 };
  var FAMILY = { violin: 'strings', violins: 'strings', violas: 'strings', cellos: 'strings', cello: 'strings', basses: 'strings', bowed: 'strings',
    flute: 'winds', clarinet: 'winds', oboe: 'winds', bassoon: 'winds', horn: 'brass', trombone: 'brass', mutedtpt: 'brass',
    altosax: 'sax', tenorsax: 'sax', sopsax: 'sax', piano: 'keys', epiano: 'keys', organ: 'keys', nylon: 'guitar', steelgtr: 'guitar', egtr: 'guitar',
    harp: 'harp', vibes: 'bells', glock: 'bells', chimes: 'bells', kalimba: 'bells', glass: 'bells' };
  // a blend score 0-100 for a tune instrument and the second instrument that sings with it, with plain reasons
  function blendGuide(lead, second, opts) {
    opts = opts || {};
    var L = INST[lead], S2 = INST[second];
    if (!L || !S2 || lead === second) return { score: 100, reasons: [], fixes: [] };
    var score = 100, reasons = [], fixes = [];
    var tl = TONE[lead] != null ? TONE[lead] : 0.45, ts = TONE[second] != null ? TONE[second] : 0.45;
    var over = ts - tl + (opts.secondDb != null ? opts.secondDb * 0.01 : 0);
    if (over > 0.02) { score -= Math.round(Math.min(35, over * 80)); reasons.push('brighter'); fixes.push('soften'); }
    else reasons.push('darker');
    var fl = FAMILY[lead], fs = FAMILY[second];
    if (fl && fl === fs) reasons.push('family');
    else if ((fl === 'strings' && fs === 'brass') || (fl === 'brass' && fs === 'strings')) { score -= 18; reasons.push('apart'); fixes.push('family'); }
    else { score -= 8; reasons.push('mixed'); }
    if (!L.sus && !S2.sus) { score -= 8; reasons.push('plucked'); fixes.push('held'); }
    else if (S2.sus) reasons.push('held');
    var lowOverlap = Math.max(0, Math.min(L.range[1], S2.range[1]) - Math.max(L.range[0], S2.range[0]));
    if (lowOverlap < 6) { score -= 10; reasons.push('far'); }
    if (opts.secondDb != null && opts.secondDb <= -2) score += 4;
    return { score: clamp(Math.round(score), 20, 100), reasons: reasons, fixes: fixes };
  }
  // instruments of the same family that sound darker than the tune: the best partners for a blend
  function blendPartners(lead) {
    var tl = TONE[lead] != null ? TONE[lead] : 0.45, fam = FAMILY[lead];
    return Object.keys(TONE).filter(function (k) { return k !== lead && INST[k] && !INST[k].fx && FAMILY[k] && TONE[k] <= tl && k !== 'basses' && k !== 'pizzbass' && k !== 'ebass'; })
      .sort(function (a, b) { return (FAMILY[b] === fam) - (FAMILY[a] === fam) || TONE[b] - TONE[a]; });
  }
  var ZG = { compose: compose, blendGuide: blendGuide, blendPartners: blendPartners, TONE: TONE, FAMILY: FAMILY, reharm: reharm, audit: audit, Player: Player, PARTS: PARTS, STRIP: STRIP, cleanStrip: cleanStrip, readLevel: function (an, buf) { return ZG_readLevel(an, buf); }, STYLES: STYLES, LANES: STYLES, INST: INST, RULES: RULES, ENGINE: ENGINE, ROTATE: ROTATE,
    parseChord: parseChord, makeIR: makeIR, rng: rng, styleKey: styleKey,
    laneFor: function (k) { return styleKey(k); },
    styles: function () { return Object.keys(STYLES).map(function (k) { return { key: k, name: STYLES[k].name, bpm: STYLES[k].bpm.slice() }; }); } };
  if (typeof module !== 'undefined' && module.exports) module.exports = ZG; else root.ZG = ZG;
})(typeof window !== 'undefined' ? window : this);
