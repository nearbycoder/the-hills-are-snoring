// The player for browsers. Music and effects are MP3 files next to the page, made by tools/web/audio.py: every file has a lead in front, loops go on for a moment after their end,
// so a window of exactly one loop can be cut out of the middle, and no decoder can put a gap into it. The first effect is a click: where it turns up tells how late this browser's decoder is.
mergeInto(LibraryManager.library, {
  $Deck: {
    ctx: null, behind: false, out: null, veil: null, index: null, late: 0, sheet: null, files: {}, loops: {}, base: 'audio/',
    fetch: function (name, again) { return fetch(Deck.base + name + '.mp3', again ? { cache: 'reload' } : {}).then(function (r) { if (!r.ok) throw new Error(name + ' ' + r.status); return r.arrayBuffer(); }).then(function (b) { return new Promise(function (ok, no) { var q = Deck.ctx.decodeAudioData(b, ok, no); if (q) q.catch(function () { }); }); }); },
    wake: function () { var c = Deck.ctx; if (c && c.state !== 'running' && (Deck.behind || !document.hidden)) c.resume().catch(function () { }); },
    piece: function (id, at, pitch, vol) {                     // one of the short pieces of music: fetched when it is first wanted
      var f = Deck.files[id]; if (!f) f = Deck.files[id] = Deck.fetch(id); f.then(function (b) { if (!b) return; var n = Deck.ctx.currentTime; if (at > 0 && n > at + .5) return; Deck.voice(b, Deck.index.lead + Deck.late, Deck.index.files[id], Math.max(at, n), pitch, vol); }, function (e) { delete Deck.files[id]; });
    },
    voice: function (b, from, len, at, pitch, vol) { var c = Deck.ctx, s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.playbackRate.value = pitch; g.gain.value = vol; s.connect(g); g.connect(Deck.out); s.start(at, from, len); s.onended = function () { g.disconnect(); }; }
  },

  DeckBoot__deps: ['$Deck'],
  DeckBoot: function () {
    if (Deck.ctx) { for (var k in Deck.loops) { var l = Deck.loops[k]; if (l.src) { try { l.src.stop(); } catch (e) { } l.gain.disconnect(); } } Deck.loops = {}; return; }      // the game has begun anew in the same page: stop the old band and forget it
    var A = window.AudioContext || window.webkitAudioContext; if (!A) return; try { if (navigator.audioSession) navigator.audioSession.type = 'ambient';      /* goes along with a podcast and keeps to the silent switch, as the app does */ } catch (e) { }
    var c = Deck.ctx = new A({ latencyHint: 'interactive' }), squash = c.createDynamicsCompressor(); Deck.out = c.createGain(); Deck.out.gain.value = .72; squash.threshold.value = -3; squash.knee.value = 3; squash.ratio.value = 18; squash.attack.value = .002; squash.release.value = .12; Deck.out.connect(squash); squash.connect(c.destination);
    Deck.veil = c.createBiquadFilter(); Deck.veil.type = 'lowpass'; Deck.veil.frequency.value = 20000; Deck.veil.Q.value = .5; Deck.veil.connect(Deck.out);
    ['pointerdown', 'pointerup', 'touchend', 'keydown', 'mousedown', 'gamepadconnected'].forEach(function (e) { window.addEventListener(e, Deck.wake, true); }); document.addEventListener('visibilitychange', function () { if (document.hidden) { if (!Deck.behind) c.suspend().catch(function () { }); } else Deck.wake(); }); Deck.wake();
    if (window.hillsAudio) Deck.base = window.hillsAudio;
    (function load(n) { fetch(Deck.base + 'index.json', n ? { cache: 'reload' } : {}).then(function (r) { if (!r.ok) throw new Error('index ' + r.status); return r.json(); }).then(function (x) { Deck.index = x; return Deck.fetch('sfx', n > 0); }).then(function (b) {
      var d = b.getChannelData(0), n = Math.min(d.length, Math.floor(b.sampleRate * .3)), at = 0, top = 0; for (var i = 0; i < n; i++) { var v = Math.abs(d[i]); if (v > top) { top = v; at = i; } } Deck.late = Math.max(0, at / b.sampleRate - Deck.index.mark); Deck.sheet = b;
      var ids = Object.keys(Deck.index.files).filter(function (id) { return /^(st_|quilt$|ring$)/.test(id); });      // the short pieces belong to moments that come only once: have them ready, one after the other
      (function next() { var id = ids.shift(); if (!id) return; if (Deck.files[id]) return next(); (Deck.files[id] = Deck.fetch(id)).then(next, function () { delete Deck.files[id]; next(); }); })();
    }).catch(function (e) { console.warn('no sound yet: ' + e); setTimeout(function () { load(n + 1); }, Math.min(30000, 2000 * (n + 1))); }); })(0);
  },
  DeckNow__deps: ['$Deck'],
  DeckNow: function () {      // a clock that has never run although somebody has pressed something: the press came from a controller, and browsers let those wake the sound only a moment later
    var c = Deck.ctx; if (!c) return 0; if (c.state === 'suspended' && c.currentTime === 0 && navigator.userActivation && navigator.userActivation.hasBeenActive && performance.now() > (Deck.again || 0)) { Deck.again = performance.now() + 500; Deck.wake(); } return c.currentTime;
  },

  DeckShot__deps: ['$Deck'],
  DeckShot: function (idPtr, pitch, vol, at) {
    var id = UTF8ToString(idPtr); if (!Deck.ctx || !Deck.index || Deck.ctx.state !== 'running') return; var s = Deck.index.sfx[id]; if (s) { if (Deck.sheet) Deck.voice(Deck.sheet, s[0] + Deck.late, s[1], Math.max(at, Deck.ctx.currentTime), pitch, vol); } else if (Deck.index.files[id]) Deck.piece(id, at, pitch, vol);
  },

  DeckReady__deps: ['$Deck'],
  DeckReady: function (idPtr) {
    var id = UTF8ToString(idPtr); if (!Deck.ctx || !Deck.sheet || !Deck.index.files[id]) return 0; var l = Deck.loops[id]; if (l) return l.buf ? 1 : 0; l = Deck.loops[id] = { buf: null, src: null, gain: null, vol: 0 };
    Deck.fetch(id).then(function (b) { l.buf = b; }, function () { setTimeout(function () { if (Deck.loops[id] === l) delete Deck.loops[id]; }, 4000); }); return 0;
  },
  DeckLoop__deps: ['$Deck'],
  DeckLoop: function (idPtr, at, from, filtered) {
    var l = Deck.loops[UTF8ToString(idPtr)]; if (!l || !l.buf) return; var c = Deck.ctx, a = Deck.index.lead + Deck.late, len = Deck.index.files[UTF8ToString(idPtr)]; if (l.src) { try { l.src.stop(); } catch (e) { } l.gain.disconnect(); }
    l.src = c.createBufferSource(); l.src.buffer = l.buf; l.src.loop = true; l.src.loopStart = a; l.src.loopEnd = a + len; l.gain = c.createGain(); l.gain.gain.value = 0; l.vol = 0; l.src.connect(l.gain); l.gain.connect(filtered ? Deck.veil : Deck.out);
    var n = c.currentTime, late = Math.max(0, n - at); l.src.start(Math.max(at, n), a + (from + late) % len);
  },
  DeckGain__deps: ['$Deck'],
  DeckGain: function (idPtr, vol) { var l = Deck.loops[UTF8ToString(idPtr)]; if (!l || !l.gain || Math.abs(l.vol - vol) < .0005 && (vol > 0 || l.vol === 0)) return; l.vol = vol; l.gain.gain.setTargetAtTime(vol, Deck.ctx.currentTime, .015); },
  DeckTone__deps: ['$Deck'],
  DeckTone: function (hz) { if (Deck.veil) Deck.veil.frequency.setTargetAtTime(Math.min(hz, Deck.ctx.sampleRate * .48), Deck.ctx.currentTime, .05); },
  DeckBehind__deps: ['$Deck'],
  DeckBehind: function (on) { Deck.behind = !!on; },
  DeckStop__deps: ['$Deck'],
  DeckStop: function (idPtr, forget) { var id = UTF8ToString(idPtr), l = Deck.loops[id]; if (!l) return; if (l.src) { try { l.src.stop(); } catch (e) { } l.gain.disconnect(); l.src = l.gain = null; l.vol = 0; } if (forget) delete Deck.loops[id]; }
});
