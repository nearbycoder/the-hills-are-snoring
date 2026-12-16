/*
  Starts the game. GitHub Pages sends files as they are, without saying that they are packed, so this page does what a server would otherwise do: it picks the build whose pictures
  this graphics chip can read, fetches it with a progress bar, unpacks it and keeps the packed files for next time. builds.json (written by tools/web/play.py) knows names and sizes.
*/
(() => {
  const body = document.body, say = document.getElementById('say'), canvas = document.getElementById('game'), ask = new URLSearchParams(location.search), keep = 'the-hills-are-snoring';
  /* a pen counts as a fine pointer even when it is put away, and for some browsers as the only one, but unlike a mouse it cannot hover */
  const touch = /Android|iPhone/.test(navigator.userAgent) || matchMedia('(pointer: coarse)').matches && !matchMedia('(any-hover: hover)').matches; body.classList.add(touch ? 'thumbs' : 'keyboard');
  const lines = ['tucking in the hills', 'counting the sheep', 'threading the needles', 'plumping up the pillows', 'winding the moon', 'ironing the ribbons', 'asking everybody to be quiet']; let line = 0, part = 0, over = false;
  const tell = () => { if (over) return; say.innerHTML = '<b>' + Math.floor(part * 100) + '%</b> ' + lines[line]; say.parentNode.setAttribute('aria-valuenow', Math.floor(part * 100)); };
  const go = v => { if (v > part) { part = Math.min(1, v); cover.to(part * .97); tell(); } }; const turn = setInterval(() => { line = (line + 1) % lines.length; tell(); }, 3600); tell();

  function oops(title, text, again) {
    if (over && !again) return; over = true; clearInterval(turn); document.getElementById('oopsTitle').textContent = title; document.getElementById('oopsText').textContent = text; document.getElementById('again').hidden = !again; body.classList.add('oops');
  }
  document.getElementById('again').onclick = () => location.reload();
  /* a page that comes back out of the browser's drawer may have lost its place to another one in the meantime: begin again from what has been saved */
  addEventListener('pageshow', e => { if (e.persisted) location.reload(); });

  /* Unity 7 lets newer browsers stop the program in the middle of a frame (JSPI), and then trips over it when somebody touches the screen. It has a way without, for browsers that cannot do this; nothing in the game needs it, so every browser gets that way. */
  for (const n of ['promising', 'Suspending']) try { delete WebAssembly[n]; } catch { /* then it stays */ }

  /* which build: computers read one kind of packed picture, phones another */
  function chip() {
    const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return null; const has = n => !!gl.getExtension(n), pc = has('WEBGL_compressed_texture_s3tc') && has('WEBGL_compressed_texture_s3tc_srgb'), phone = has('WEBGL_compressed_texture_etc');
    gl.getExtension('WEBGL_lose_context')?.loseContext(); return phone && (touch || !pc) ? 'phone' : 'desktop';
  }

  async function fetched(url, size, count) {
    let box = null; try { box = await caches.open(keep); const had = await box.match(url); if (had) { const b = await had.arrayBuffer(); if (b.byteLength === size) { count(size); return b; } await box.delete(url); } } catch { /* private windows may have no cache */ }
    for (let n = 0; ; n++) {
      let got = 0; try {
        const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); const parts = []; if (r.body) { const read = r.body.getReader(); for (; ;) { const { done, value } = await read.read(); if (done) break; parts.push(value); got += value.length; count(value.length); } } else { const b = await r.arrayBuffer(); parts.push(b); got = b.byteLength; count(got); }
        const b = await new Blob(parts).arrayBuffer(); if (box && b.byteLength === size) box.put(url, new Response(b)).catch(() => { }); return b;
      } catch (e) { count(-got); if (n >= 2) throw e; await new Promise(ok => setTimeout(ok, 900 * (n + 1))); }
    }
  }
  /* some servers unpack on the way, so look at the first two bytes instead of believing the name */
  async function unpacked(b, type) { const h = new Uint8Array(b, 0, 2); if (h[0] === 0x1f && h[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); return URL.createObjectURL(new Blob([b], { type })); }

  /* a server stumbles now and then: ask three times before giving up */
  async function patient(f) { for (let n = 0; ; n++) try { return await f(); } catch (e) { if (n >= 2) throw e; await new Promise(ok => setTimeout(ok, 900 * (n + 1))); } }

  async function start() {
    /* every page keeps the whole night in its head and writes it down again and again: two of them would undo each other's work */
    if (navigator.locks && !await new Promise(ok => navigator.locks.request(keep, { ifAvailable: true }, l => { ok(!!l); return l && new Promise(() => { }); }).catch(() => ok(true)))) { navigator.locks.request(keep, () => location.reload()).catch(() => { }) /* as soon as the other one has been closed */; return oops('The hills are already snoring.', 'They are open in another tab, and two at once would forget what the other one has done. Close that one, and this one wakes up by itself.', true); }
    const which = ask.get('build') || chip(); if (!which) return oops('This browser cannot draw hills.', 'The game needs WebGL 2. An up-to-date Chrome, Edge, Firefox or Safari has it. Or download the game, which needs no browser at all.', false);
    if (typeof DecompressionStream === 'undefined' || typeof WebAssembly === 'undefined') return oops('This browser is a little too old.', 'An up-to-date Chrome, Edge, Firefox or Safari can play this. Or download the game, which needs no browser at all.', false);
    const all = await patient(async () => { const r = await fetch('builds.json', { cache: 'no-cache' }); if (!r.ok) throw new Error('builds.json ' + r.status); return r.json(); }), b = all.builds[which] || all.builds.desktop, files = ['data', 'framework', 'code'], sum = files.reduce((s, f) => s + b[f][1], 0); let have = 0; const count = n => { have += n; go(.86 * have / sum); };
    const types = { data: 'application/octet-stream', framework: 'text/javascript', code: 'application/wasm' }, loader = patient(() => new Promise((ok, no) => { const s = document.createElement('script'); s.src = b.loader[0]; s.onload = ok; s.onerror = () => { s.remove(); no(new Error('no loader')); }; document.head.append(s); }));
    const urls = await Promise.all(files.map(async f => unpacked(await fetched(b[f][0], b[f][1], count), types[f]))); await loader;
    caches.open?.(keep).then(async box => { const now = new Set(files.map(f => new URL(b[f][0], location.href).href)); for (const r of await box.keys()) if (!now.has(r.url)) box.delete(r); }).catch(() => { });      // older versions

    window.hillsAudio = new URL(all.audio, location.href).href; const shown = new Promise(ok => { window.hillsReady = ok; });
    /* Safari may drop the connection to its store while the page sleeps, and Unity would never open another one: start again, the night has been saved when the page was left */
    const open = IDBFactory.prototype.open; IDBFactory.prototype.open = function (name, ...v) { const r = open.call(this, name, ...v); if (name === '/idbfs') r.addEventListener('success', () => { try { localStorage.setItem(keep, 1); } catch { } r.result.addEventListener('close', () => location.reload()); }); return r; };
    /* Unity reads the store once, when it starts. If that fails it begins from nothing, and writes the nothing over the night as soon as the store is back: so look first */
    const there = () => new Promise(ok => { try { const r = indexedDB.open('/idbfs'); r.onsuccess = () => { r.result.close(); ok(true); }; r.onerror = () => ok(false); } catch { ok(false); } }); let was = null; try { was = localStorage.getItem(keep); } catch { /* nothing may be kept here, so nothing can be lost */ }
    for (let n = 0; was && !await there(); n++) { if (n > 3) return oops('The hills cannot find their night.', 'The browser does not hand out what has been saved here. Nothing is lost: wait a little and try again, or close the whole browser and open it again.', true); await new Promise(ok => setTimeout(ok, 800)); }
    const game = await createUnityInstance(canvas, {
      dataUrl: urls[0], frameworkUrl: urls[1], codeUrl: urls[2], streamingAssetsUrl: 'StreamingAssets', companyName: 'Nearbycoder', productName: 'The Hills Are Snoring', productVersion: all.version, devicePixelRatio: Math.min(2, window.devicePixelRatio || 1), autoSyncPersistentDataPath: true,
      showBanner: (text, type) => { console[type === 'error' ? 'error' : 'warn'](text); if (type === 'error') oops('The hills rolled over.', text, true); },
      errorHandler: m => { console.error(m); if (/RuntimeError|memory/i.test(m)) oops('The hills rolled over.', 'Something in the game has broken. Your night is saved: start again and it carries on.', true); return true; }
    }, p => go(.86 + .13 * p)); window.hills = game; addEventListener('gamepadconnected', light) /* not earlier: browsers say it only once, to whoever listens, and the game has to hear it */;
    urls.forEach(u => setTimeout(() => URL.revokeObjectURL(u), 30000)); await Promise.race([shown, new Promise(ok => setTimeout(ok, 12000))]); go(1); over = true; clearInterval(turn); body.classList.add('open'); canvas.focus(); await cover.open(); body.classList.add('gone');
  }

  /* on a phone the first touch takes the whole screen and keeps it lying down, where the browser allows that */
  if (touch) addEventListener('pointerup', function first() { if (!body.classList.contains('gone')) return; removeEventListener('pointerup', first); const d = document.documentElement; d.requestFullscreen?.({ navigationUI: 'hide' }).then(() => screen.orientation?.lock?.('landscape')).catch(() => { }); });
  /* nobody presses a key for a while when they play with a controller: keep the screen on */
  let lamp = null; const light = () => { if (!document.hidden && !lamp) navigator.wakeLock?.request('screen').then(l => { lamp = l; l.addEventListener('release', () => lamp = null); }).catch(() => { }); }; document.addEventListener('visibilitychange', light); addEventListener('pointerdown', light);
  /* phones take the picture away from a page when memory runs short. The night has been saved, so a new start carries on where it was */
  canvas.addEventListener('webglcontextlost', () => { const again = () => oops('The picture has gone out.', 'The browser has taken the graphics away. Your night is saved: start again and it carries on.', true); if (document.hidden) document.addEventListener('visibilitychange', () => location.reload(), { once: true }); else again(); });
  canvas.addEventListener('contextmenu', e => e.preventDefault()); addEventListener('keydown', e => { if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ' ', 'Tab', 'Backspace', "'", '/'].includes(e.key) && !body.classList.contains('oops')) e.preventDefault(); }); document.addEventListener('gesturestart', e => e.preventDefault());
  start().catch(e => { console.error(e); oops('The hills could not be fetched.', navigator.onLine === false ? 'There seems to be no connection at the moment.' : 'Something got lost on the way. Trying again usually helps.', true); });
})();
