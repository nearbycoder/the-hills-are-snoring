/*
   The long blanket. The page is one landscape, drawn the way the game draws it: rows of hills, somebody asleep, and a
   quilt that wakes where somebody has run. Everything below is about that landscape. Without this file the page is
   still complete: see index.html.
*/
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s),
    $$ = (s, r = document) => [...r.querySelectorAll(s)],
    root = document.documentElement,
    ask = new URLSearchParams(location.search);
  const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v),
    mix = (a, b, t) => a + (b - a) * t,
    ease = t => ((t = clamp(t)), t * t * (3 - 2 * t)),
    span = (a, b, v) => (a === b ? +(v >= b) : clamp((v - a) / (b - a))),
    TAU = Math.PI * 2;
  const BREATH = 3.2; // seconds; everything on this page breathes by the same clock

  /* -------------------------------------------------------------------------------------------------------- pictures
 */
  // (the same rules as in style.css, so that nothing is fetched in two sizes)
  const phone = matchMedia('(max-width: 719px), (max-height: 520px)').matches,
    coarse = matchMedia('(max-width: 1599px) and (max-height: 1599px) and (max-resolution: 1.01dppx)').matches,
    from_ = phone || coarse ? 'img/s/' : 'img/';
  // (a server stumbles now and then: what did not arrive is asked for again, a little later)
  const delay = ms => new Promise(ok => setTimeout(ok, ms));
  async function picture(url) {
    // (Safari does not share what fetch() has brought with the style sheet: there the land would travel twice)
    if (location.protocol !== 'file:' && self.createImageBitmap && !/^Apple/.test(navigator.vendor))
      for (const ms of [500, 2000]) {
        const r = await fetch(url).catch(() => null);
        if (r?.ok)
          try {
            return await createImageBitmap(await r.blob(), {
              premultiplyAlpha: 'premultiply',
              colorSpaceConversion: 'none'
            });
          } catch (e) {
            break;
          }
        await delay(ms);
      }
    for (const ms of [500, 2000, 0]) {
      const i = new Image();
      i.src = url;
      try {
        await i.decode();
        return i;
      } catch (e) {
        if (!ms) throw e;
        await delay(ms);
      }
    }
  }
  const retry = async i => {
    if (i.retried || i.tagName !== 'IMG') return;
    i.retried = true;
    await delay(1500);
    i.src = i.src;
  };
  addEventListener('error', e => retry(e.target), true);
  $$('img').forEach(i => i.complete && !i.naturalWidth && retry(i));

  /* --------------------------------------------------------------------------------------------------------- shaders
 */
  const HEAD = `#version 300 es
  precision highp float;
  precision highp int;
  precision highp sampler2D;
  float hash1(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }
  vec2 hash2(vec2 p) {
    return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453);
  }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash1(i), hash1(i + vec2(1, 0)), f.x), mix(hash1(i + vec2(0, 1)), hash1(i + vec2(1, 1)), f.x), f.y);
  }
  float fbm(vec2 p) {
    return noise(p) * .5 + noise(p * 2.03 + 7.1) * .25 + noise(p * 4.1 + 3.7) * .125 + .0625;
  }
  vec3 toLin(vec3 c) {
    return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c));
  }
  vec3 toS(vec3 c) {
    c = clamp(c, 0., 1.);
    return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c));
  }
  `;
  // every picture is a small net, so that a belly can rise
  const VS =
    HEAD +
    `
  in vec2 a;
  uniform vec4 R;
  uniform vec2 V;
  uniform vec4 B;
  out vec2 v;
  out vec2 p;
  void main() {
    v = a;
    vec2 q = a;
    float t = 1. - a.y;
    if (B.w > 0.) q.y -= B.x * smoothstep(.12, .95, t)
        * (.004 + .030 * exp(-pow((a.x - .455) / .115, 2.)) + .010 * exp(-pow((a.x - .27) / .07, 2.)) + .005
        * smoothstep(.62, .72, a.x));
    else q.y -= B.x * B.y * t * (.65 + .35 * sin(a.x * 7. + B.z));
    p = R.xy + q * R.zw;
    gl_Position = vec4(p / V * vec2(2, -2) + vec2(-1, 1), 0, 1);
  }
  `;
  const SKY =
    HEAD +
    `
  // rings: middle, width in pixels (below zero: the other way round), how strong; part: where the middle is in the
  // picture, its shape; quiet: the name of the game, and behind it the sky holds still
  in vec2 v;
  in vec2 p;
  out vec4 o;
  uniform vec2 V;
  uniform vec3 top, mid, low, moonCol;
  uniform vec4 moon, rings, quiet, part;
  uniform float stars, clock, horizon, dim;
  uniform sampler2D Q;
  void main() {
    vec2 uv = vec2(v.x, 1. - v.y);
    float y = uv.y, h = horizon, wide = V.x / V.y;
    vec2 u2 = vec2(uv.x * wide / 1.78, uv.y);
    float wob = (fbm(u2 * vec2(3, 6) + clock * .004) - .5) * .1, t = clamp((y + wob - h) / (1. - h), 0., 1.);
    vec3 c = mix(low, mid, smoothstep(0., .48, t));
    c = mix(c, top, smoothstep(.3, 1., t));
    c = mix(c, low * 1.12, smoothstep(h + .1, h - .25, y) * .6);
    float st = fbm(vec2(u2.x * 2.2 + clock * .003, y * 17.));
    c = mix(c, mix(low, vec3(1, .86, .74), .35), smoothstep(.52, .78, st) * (1. - t) * .4 * smoothstep(0., .2, t));
    vec2 sp = u2 * vec2(64, 36), id = floor(sp), k = hash2(id) * .7 + .15;
    float s = hash1(id + 3.1), tw = .6 + .4 * sin(clock * (1. + s * 2.) + s * 40.);
    c += vec3(1, .95, .85) * smoothstep(.085, 0., length(fract(sp) - k)) * step(.86, s) * tw * stars * dim
        * smoothstep(.25, .9, t);
    float r = length(p - moon.xy) / moon.z;
    c += moonCol * (.32 * exp(-r * 1.1) + .16 * exp(-r * .35)) * moon.w;
    c = toS(c);
    // it is sewn, too
    if (rings.w > 0.) {
      vec2 q = (p - rings.xy) / vec2(rings.z, abs(rings.z) * part.z) + part.xy;
      vec4 s = texture(Q, q);
      vec2 k = max(max(quiet.xy - p, p - quiet.zw), 0.);
      s *= rings.w * mix(1., .3, smoothstep(part.w, 0., length(k))) * step(0., q.x) * step(q.x, 1.) * step(0., q.y)
          * step(q.y, 1.);
      c = s.rgb + c * (1. - s.a);
    }
    o = vec4(c, 1);
  }
  `;
  // hills and sleeper: the same picture twice, numb and awake. Waking sweeps across from the toes
  const LAND =
    HEAD +
    `
  // night: times, and whether lit windows stay lit
  in vec2 v;
  in vec2 p;
  out vec4 o;
  uniform sampler2D N, A;
  uniform vec4 st, wake, night;
  uniform vec3 mul, add;
  uniform vec2 V;
  uniform float deep;
  void main() {
    // like the light of a morning: broad, and the tops of the hills first
    vec2 uv = vec2(v.x * st.x + st.z, min(v.y * st.y, .995));
    float n = (noise(uv * vec2(15, 5)) - .5) * wake.z + (uv.y - .45) * wake.w,
        k = smoothstep(wake.x + wake.y, wake.x - wake.y, p.x / V.x + n);
    vec4 a = texture(N, uv), b = texture(A, uv), c = mix(a, b, k);
    float lit = smoothstep(.2, .4, c.r - c.b) * night.w;
    c.rgb = c.rgb * mul + add * c.a;
    c.rgb *= mix(mix(night.rgb, vec3(1.12), lit), vec3(1), k * .7);
    c.rgb *= 1. + k * wake.w;
    c.rgb *= 1. - deep * smoothstep(.8, 1.25, v.y * st.y);
    o = c;
  }
  `;
  // the ground: stuffed patchwork with piping along every edge, as in the game's Terrain.shader
  const CLOTH =
    HEAD +
    `
  // at: where the corner of the window is in tiles, and tiles per pixel; wake: from, to, softness
  in vec2 v;
  in vec2 p;
  out vec4 o;
  uniform sampler2D N, A, I, D, K;
  uniform vec4 at, field;
  uniform vec4 oi;
  uniform vec3 wake;
  uniform float breath, clock, px, night;
  const vec3 SUN = vec3(.6215, .5012, .6014), SU = vec3(1.35, .92, .66), FI = vec3(.50, .56, .92),
      GR = vec3(.30, .22, .42);
  vec3 light(vec3 n) {
    float s = clamp(dot(n, SUN), 0., 1.);
    return mix(GR, FI, n.y * .5 + .5) + SU * (s * s * .55 + s * .6);
  }
  float dist(vec2 w) {
    return texture(D, (w - field.xy) * field.zw).r + breath * .022;
  }
  // I says which patch this is, K how far that patch is awake and where its middle is
  float which(vec2 q) {
    return textureLod(I, q / vec2(textureSize(I, 0)), 0.).r;
  }
  float up(float n, float x) {
    vec2 r = texelFetch(K, ivec2(int(n * 255. + .5), 0), 0).rg;
    return smoothstep(0., .16, r.x + (x - r.y) * .02);
  }
  void main() {
    vec2 w = vec2(at.x + p.x * at.z, at.y - p.y * at.z);
    float d = dist(w);
    if (d < -1.55) discard;
    float shade = clamp(1. + d / .55, 0., 1.);
    shade = shade * shade * .42;
    const float e = .2;
    vec2 g = vec2(dist(w + vec2(e, 0)) - dist(w - vec2(e, 0)), dist(w + vec2(0, e)) - dist(w - vec2(0, e))) / (2. * e),
        outward = -g / max(length(g), .35);
    vec2 uv = vec2(w.x, -w.y) / 32.;
    vec3 numb = texture(N, uv).rgb, gold = texture(A, uv).rgb;
    float k = step(w.x, wake.y - 4.);
    if (abs(w.x - wake.y + 1.) < 7.5) {
      vec2 q = uv * vec2(textureSize(I, 0)), b = floor(q) + .5;
      float n = which(b);
      k = up(n, w.x);
      // two patches meet here: a soft edge
      if (n != which(b + 2.) || n != which(b - 2.) || n != which(b + vec2(2, -2)) || n != which(b + vec2(-2, 2))) {
        float all_ = 0.;
        k = 0.;
        for (int j = -2; j < 3; j++) for (int i = -2; i < 3; i++) {
          vec2 at_ = b + vec2(i, j), e = max(1. - (at_ - q) * (at_ - q) / 6.25, 0.);
          e *= e;
          k += up(which(at_), w.x) * e.x * e.y;
          all_ += e.x * e.y;
        }
        k /= all_;
      }
    }
    vec3 c = mix(numb, gold * (.97 + .05 * sin(clock * 2.6 - w.x * .35)), k);
    float puff = exp(-max(0., d - .17) * 1.9), deep = clamp((d - 1.1) / 4.5, 0., 1.);
    vec3 n = normalize(vec3(outward * puff * 1.05, 1));
    vec3 l = light(n) / light(vec3(0, 0, 1));
    vec2 to = oi.xy - w;
    float glow = clamp(1. - length(to) / oi.z, 0., 1.);
    glow *= glow;
    l += vec3(1., .72, .40) * glow * oi.w * (.35 + clamp(dot(n, normalize(vec3(to, .9))), 0., 1.));
    c *= pow(l, vec3(.4545));
    c = mix(c, mix(vec3(.12, .115, .30), vec3(.80, .47, .25), k), deep * .42);
    c *= mix(1., .86, deep);
    float tw = sin((d - .09) * 22. - (w.x + texture(D, (w - field.xy) * field.zw).g) * 15.);
    vec3 cn = normalize(vec3(outward * ((.09 - d) / .09), .75));
    vec3 cc = mix(vec3(.584, .485, .807), vec3(1, .759, .352), k) * (.82 + .18 * tw)
        * (mix(GR, FI, cn.y * .5 + .5) + SU * clamp(dot(cn, SUN), 0., 1.) * 1.15 + vec3(1, .78, .46) * glow * oi.w
        * .6);
    float cord = smoothstep(.185 + px, .185 - px, d);
    c *= mix(1., .8, smoothstep(.34, .18, d) * (1. - cord));
    c = mix(c, toS(cc), cord);
    // at night the waking land shines on what stands around it
    float a = smoothstep(-px * .75, px * .75, d);
    float shine = smoothstep(-1.5, .1, d);
    shine *= shine * .30 * night * smoothstep(wake.y + .5, wake.y - 4., w.x);
    o = vec4(c * a + vec3(1., .56, .24) * shine * (1. - a), mix(shade * (1. - night * .6), 1., a));
  }
  `;
  // things on the sheet: position, size, piece of the sheet, turn, lean, opacity, light
  const VS2 =
    HEAD +
    `
  in vec2 a;
  in vec4 i0;
  in vec4 i1;
  in vec4 i2;
  uniform vec2 V;
  out vec2 v;
  out vec2 k;
  void main() {
    vec2 q = (a - .5) * i0.zw;
    q.x -= q.y * i2.y;
    float s = sin(i2.x), c = cos(i2.x);
    q = vec2(c * q.x - s * q.y, s * q.x + c * q.y) + i0.xy;
    v = i1.xy + a * i1.zw;
    k = i2.zw;
    gl_Position = vec4(q / V * vec2(2, -2) + vec2(-1, 1), 0, 1);
  }
  `;
  const BITS =
    HEAD +
    `
  in vec2 v;
  in vec2 k;
  out vec4 o;
  uniform sampler2D N;
  uniform vec3 tint;
  void main() {
    vec4 c = texture(N, v);
    o = vec4(c.rgb * tint * max(1., k.y), c.a * min(1., k.y + 1.)) * k.x;
    if (k.y < 0.) o.a = 0.;
  }
  `;

  // under the covers: lamplight on the quilt overhead, and somebody's pyjamas, as in the game's Covers.shader
  const COVERS =
    HEAD +
    `
  // at: tile, scroll on the quilt; lamp, torch: where, how far, how strong
  in vec2 v;
  in vec2 p;
  out vec4 o;
  uniform sampler2D N, A;
  uniform vec4 at, lamp, torch;
  uniform float clock, breath, street;
  vec4 mound(vec2 w, float depth, float seed, float base, float high, vec3 a, vec3 b, vec2 l, vec2 t) {
    float x = w.x + at.y * (1. - depth) * .4, s = seed * 17.3,
        h = (sin(x * .113 + s) * .5 + sin(x * .071 + s * 2.1) * .6 + sin(x * .29 + s * 1.3) * .16 + .9) * high + breath
        * .16 * (1. - depth * .6),
        dh = (cos(x * .113 + s) * .0565 + cos(x * .071 + s * 2.1) * .0426 + cos(x * .29 + s * 1.3) * .0464)
        * high, d = (base + h - w.y) / sqrt(1. + dh * dh), px = 1. / at.x,
        in01 = clamp(d / px + .5, 0., 1.), gloom = pow(clamp(1. + d / 1.1, 0., 1.), 2.) * .5;
    if (gloom <= 0.) return vec4(0);
    vec3 st = texture(A, vec2(x, -(w.y - h * .6)) / mix(30., 20., depth) + seed).rgb;
    float round_ = exp(-max(d, 0.) * .42);
    vec3 n = normalize(vec3(-dh * 1.4, .35 + round_ * 1.3, .9));
    vec2 e = l - vec2(w.x, base + h);
    float k = clamp(dot(n, normalize(vec3(e, 5))), 0., 1.), fall = 1. / (1. + dot(e, e) * .0035);
    vec2 f = t - w;
    float tk = torch.w / (1. + dot(f, f) * .16);
    vec3 c = mix(a, b, clamp(round_ * .9 + k * .3, 0., 1.)) * (st * 1.9)
        * (vec3(.36, .34, .40) + k * .95 * fall * vec3(1.12, .95, .84) * lamp.w + round_ * .28 + tk
        * vec3(.8, .62, .42));
    float hem = smoothstep(.085, .05, abs(d - .42)) * smoothstep(.0, .05, .31 - abs(fract(x * .85) - .5));
    c = mix(c * mix(.62, 1., smoothstep(.0, .16, d)) * mix(1., .8, smoothstep(.1, .0, abs(d - .72))),
        vec3(.62, .52, .70) * (.3 + k * .9 * fall * lamp.w), hem * .85);
    return vec4(mix(vec3(.035, .008, .03), mix(c, vec3(.107, .030, .098), depth * .30), in01), max(in01, gloom));
  }
  void main() {
    // tiles, upwards from the floor
    vec2 w = p / at.x, q = vec2(w.x, street - w.y);
    vec2 l = vec2(lamp.x / at.x, street - lamp.y / at.x), t = vec2(torch.x / at.x, street - torch.y / at.x);
    float span = 15., u0 = (q.x + 5.) / span, cell = floor(u0), u = u0 - cell, m = smoothstep(.15, .85, u);
    vec2 bend = vec2(0);
    float fold = 0., bright = 0., hy = q.y - at.z;
    for (int k = 0; k < 2; k++) {
      float id = cell + float(k), h = hash1(vec2(id, 3.1));
      vec2 to = vec2((u - float(k)) * span, hy - 13. - h * 2.4);
      float ang = atan(to.x, -to.y), far = length(to), part = k == 0 ? 1. - m : m,
          f = sin(ang * 17. + sin(far * .33 + id * 2.) * .8) * .55 + sin(ang * 29. + id * 4.) * .28;
      f *= smoothstep(1.2, 7., far) * exp(-far * .03);
      fold += f * part;
      bend += vec2(f * .34, f * .12 - exp(-dot(to, to) * .02) * 1.1) * part;
      bright += cos(ang * 17.) * .5 * part;
    }
    vec2 uv = (vec2(q.x, hy) + bend + vec2(0, sin(clock * .42 + q.x * .13) * .12 + breath * .07)) / 46.;
    vec3 col = toLin(texture(N, vec2(uv.x, -uv.y)).rgb);
    vec2 dl = l - q, dt = t - q;
    float near = 1. / (1. + dot(dl, dl) * .0095), glow = 1. / (1. + dot(dl, dl) * .09),
        tl = torch.w / (1. + dot(dt, dt) * .12),
        graze = clamp(dot(normalize(vec3(bright * 1.1, 0., 1.)), normalize(vec3(dl, 7.))), 0., 1.);
    vec3 light = vec3(1., .70, .42) * near * (1.15 + .5 * fold) * (.55 + graze * .75) * lamp.w + vec3(.26, .16, .34)
        * (.5 + .3 * fold) + vec3(1., .78, .5) * tl * .9;
    vec3 c = col * light * 1.75 + vec3(1., .66, .32) * (glow * .42 + near * .035) * lamp.w + vec3(1., .7, .4) * tl * tl
        * .10;
    vec4 a = mound(q, .80, 1.7, 1.2, 3.0, vec3(.0185, .0155, .0666), vec3(.190, .130, .315), l, t);
    c = mix(c, a.rgb, a.a);
    a = mound(q, .55, 4.2, -2.0, 2.9, vec3(.0257, .0216, .0925), vec3(.238, .162, .392), l, t);
    c = mix(c, a.rgb, a.a);
    vec2 dp = w * .8 + vec2(clock * .11, -clock * .07), di = floor(dp);
    vec2 r = hash2(di) * .8 + .1;
    float dust = smoothstep(.06, 0., length(fract(dp) - r)) * step(.8, hash1(di + 5.5));
    c += vec3(1., .8, .5) * dust * (near + tl) * .8;
    c = mix(c, 1. - exp(-c * 1.12), .8);
    c = mix(c, vec3(.0060, .0056, .0252), smoothstep(8.2, 13.4, q.y));
    o = vec4(toS(c), 1);
  }
  `;

  // prettier-ignore

  const PATCHES = 'ACYJAE8ZANcYAHImADFOAAdxAJRsAC6eALqiABipAImyACvGANzbAGraAGcAAMEEAP0PASUlAes2AYB1AdrGAYDPAaHlAQbZAerbAYPkAnoRAioeAq4kAqIsApI4AjM3AmxnAjWEAu6SAq+WAgiwAivnAtHvAunqApoBA14mA9YpA5coA58oA+lYA0txA8adA5ChA8HqBKEkBKktBLQpBLEtBGtIBH1YBKhiBLuZBBihBJDZBHXQBOzVBFjfBHbjBEb2BQ0PBUg/BRVqBc5uBWmxBbO0BbMBBpkkBgFKBlhaBuZ1BnF8BoCaBheQBlycBq2nBqSsBkmzBrfOBzwjB7lhB/O4B2vPBxbyB+kFCB0jCOsoCFY5CMM6CGFpCO1sCFxwCF17CMiCCFZ9CBeYCPLZCILaCIHvCaY8CR0+CWmICQeQCSG2CVbyCTb4CjMkCposCtBdCuhkCnNrCiNwCuFsCnV3CmR+Cp+iCteoCl+9CvTHCgLqC3E3C9BLC/dtC9uBC0adC3bbDLoHDKsVDGcVDOsWDCsnDLdGDNQ6DJNKDEdYDGZkDHd1DLhzDOdsDFl2DPKDDGp/DFuADNaVDB2TDG+bDLaVDKuaDPWjDB6jDBKsDNK3DDq0DEbEDNHYDOzQDCHYDEHlDOzjDLPwDJPxDPf3DH39DNIFDZETDcMYDWl0DbeIDWnjDr8pDgoqDocnDlUgDkoqDu1EDjZCDnxFDlhJDhVRDnJjDu1kDuFlDlloDjZxDt90Dux1DpuGDh6DDkmHDhKbDh2bDrGlDlGlDlqtDh6rDnW6Dp6/DgrIDlrODvjcDuLbDmnuDij4DksIDyoVD68pDzEvD2tYD5RZDy9eD+enD4nBD0HVD9/0';
  // prettier-ignore
  // the golden figures: x, y, width, height, left lower corner, way to the next one
  const FIGURES = {'0': [0, 0, 205, 242, 27, 175, 151], '1': [205, 0, 153, 242, 27, 175, 99], '2': [358, 0, 184, 242, 27, 175, 131], '3': [542, 0, 183, 242, 27, 175, 130], '4': [725, 0, 204, 242, 27, 175, 150], '5': [929, 0, 184, 242, 27, 175, 131], '6': [1113, 0, 193, 242, 27, 175, 139], '7': [1306, 0, 174, 242, 27, 175, 121], '8': [1480, 0, 194, 242, 27, 175, 140], '9': [1674, 0, 193, 242, 27, 175, 139], '.': [1867, 0, 115, 242, 27, 175, 61], 'K': [0, 256, 207, 242, 27, 175, 153], 'M': [207, 256, 251, 242, 27, 175, 198], 'B': [458, 256, 208, 242, 27, 175, 154], 'T': [666, 256, 192, 242, 27, 175, 139], 'Q': [858, 256, 229, 242, 27, 175, 175], 'a': [1087, 256, 190, 242, 27, 175, 136], 'i': [1277, 256, 126, 242, 27, 175, 72], 'S': [1403, 256, 192, 242, 27, 175, 138], 'x': [1595, 256, 185, 242, 27, 175, 131]};
  // prettier-ignore
  const SHEET = {moon: [4, 4, 420, 420], cloud_a: [432, 4, 500, 248], cloud_b: [940, 4, 500, 153], cloud_d: [1448, 4, 500, 201], zed: [4, 432, 160, 160], glow: [172, 432, 128, 128], reflex: [308, 432, 124, 216], loud: [440, 432, 118, 210], line: [566, 432, 378, 51], gold: [952, 432, 378, 51], tingle: [1338, 432, 150, 148], puff: [1496, 432, 150, 89], dot: [1654, 432, 72, 72], sheep: [1734, 432, 260, 181], pins_a: [4, 656, 126, 116], pins_b: [138, 656, 118, 115], pins_c: [264, 656, 126, 116], star_a: [398, 656, 102, 102], star_b: [508, 656, 102, 102], star_c: [618, 656, 102, 102], hour: [728, 656, 64, 204], minute: [800, 656, 50, 304]};

  /* ------------------------------------------------------------------------------------------------------- the world
 */
  function World(canvas) {
    const gl = canvas.getContext('webgl2', {
      alpha: false,
      antialias: false,
      depth: false,
      stencil: false,
      powerPreference: 'high-performance'
    });
    if (!gl) return null;
    const program = (vs, fs) => {
      const p = gl.createProgram();
      for (const [t, s] of [
        [gl.VERTEX_SHADER, vs],
        [gl.FRAGMENT_SHADER, fs]
      ]) {
        const x = gl.createShader(t);
        gl.shaderSource(x, s);
        gl.compileShader(x);
        gl.attachShader(p, x);
        if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(x));
      }
      gl.bindAttribLocation(p, 0, 'a');
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      const u = {};
      for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) {
        const a = gl.getActiveUniform(p, i);
        u[a.name] = gl.getUniformLocation(p, a.name);
      }
      return { p, u };
    };
    const sky = program(VS, SKY),
      land = program(VS, LAND),
      cloth = program(VS, CLOTH),
      bits = program(VS2, BITS);
    let under = null;
    // one net for all pictures
    const NX = 64,
      NY = 10,
      net = [];
    for (let y = 0; y < NY; y++)
      for (let x = 0; x < NX; x++) {
        const a = x / NX,
          b = (x + 1) / NX,
          c = y / NY,
          d = (y + 1) / NY;
        net.push(a, c, b, c, a, d, a, d, b, c, b, d);
      }
    const netV = gl.createVertexArray();
    gl.bindVertexArray(netV);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(net), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const MAX = 700,
      heap = new Float32Array(MAX * 12),
      bitV = gl.createVertexArray(),
      bitB = gl.createBuffer();
    gl.bindVertexArray(bitV);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, bitB);
    gl.bufferData(gl.ARRAY_BUFFER, heap.byteLength, gl.DYNAMIC_DRAW);
    ['i0', 'i1', 'i2'].forEach((n, i) => {
      const l = gl.getAttribLocation(bits.p, n);
      gl.enableVertexAttribArray(l);
      gl.vertexAttribPointer(l, 4, gl.FLOAT, false, 48, i * 16);
      gl.vertexAttribDivisor(l, 1);
    });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    const aniso = gl.getExtension('EXT_texture_filter_anisotropic'),
      tex = {};
    function put(name, src, o = {}) {
      const t = tex[name] || gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !(self.ImageBitmap && src instanceof ImageBitmap));
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      if (o.data) {
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, o.w, o.h, 0, gl.RG, gl.FLOAT, o.data);
      } else gl.texImage2D(gl.TEXTURE_2D, 0, o.one ? gl.R8 : gl.RGBA8, o.one ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, src);
      const wrap = (k, r) => gl.texParameteri(gl.TEXTURE_2D, k, r ? gl.REPEAT : gl.CLAMP_TO_EDGE);
      wrap(gl.TEXTURE_WRAP_S, o.rx);
      wrap(gl.TEXTURE_WRAP_T, o.ry);
      const raw = o.nearest || o.data;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, o.nearest ? gl.NEAREST : gl.LINEAR);
      gl.texParameteri(
        gl.TEXTURE_2D,
        gl.TEXTURE_MIN_FILTER,
        o.nearest ? gl.NEAREST : o.data ? gl.LINEAR : gl.LINEAR_MIPMAP_LINEAR
      );
      if (!raw) {
        gl.generateMipmap(gl.TEXTURE_2D);
        if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4);
      }
      tex[name] = t;
      return t;
    }
    // for every patch of the quilt: how far it is awake, and where its middle is
    const patch = Uint8Array.from(atob(PATCHES), c => c.charCodeAt(0)),
      up = new Float32Array((patch.length / 3) * 2),
      upT = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, upT);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, up.length / 2, 1, 0, gl.RG, gl.FLOAT, up);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
    const wakeUp = (from, to, soft) => {
      for (let i = 0, n = up.length / 2; i < n; i++) {
        const x = to + (((((patch[i * 3 + 1] + 0.5) / 8 - to + 16) % 32) + 32) % 32) - 16,
          r = patch[i * 3] * 13.7 + 0.57 + (patch[i * 3 + 2] / 255) * 37;
        up[i * 2] = clamp(Math.min(x - from, to - x) / soft - (r - Math.floor(r)) * 0.84, -9, 9);
        up[i * 2 + 1] = x;
      }
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, up.length / 2, 1, gl.RG, gl.FLOAT, up);
    };
    let W = 0,
      H = 0,
      dpr = 1,
      now = null;
    const list = [];
    const use = s => {
        if (now !== s) {
          gl.useProgram(s.p);
          now = s;
        }
        gl.uniform2f(s.u.V, W, H);
        return s.u;
      },
      bind = (u, name, unit, t) => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.uniform1i(u[name], unit);
      };
    const draw = (u, x, y, w, h, b = 0, ba = 0, bp = 0, giant = 0) => {
      gl.bindVertexArray(netV);
      gl.uniform4f(u.R, x, y, w, h);
      gl.uniform4f(u.B, b, ba, bp, giant);
      gl.drawArrays(gl.TRIANGLES, 0, NX * NY * 6);
    };
    return {
      gl,
      tex,
      put,
      get W() {
        return W;
      },
      get H() {
        return H;
      },
      size(w, h, r) {
        W = w;
        H = h;
        dpr = r;
        const cw = Math.round(w * r),
          ch = Math.round(h * r);
        if (canvas.width !== cw || canvas.height !== ch) {
          canvas.width = cw;
          canvas.height = ch;
        }
        gl.viewport(0, 0, cw, ch);
      },
      sky(o) {
        const u = use(sky);
        gl.uniform3fv(u.top, o.top);
        gl.uniform3fv(u.mid, o.mid);
        gl.uniform3fv(u.low, o.low);
        gl.uniform3fv(u.moonCol, o.moonCol || [1, 0.86, 0.66]);
        gl.uniform4fv(u.moon, o.moon);
        gl.uniform1f(u.stars, o.stars);
        gl.uniform1f(u.clock, o.clock);
        gl.uniform1f(u.horizon, o.horizon);
        const q = tex.rings && o.rings;
        bind(u, 'Q', 0, q ? tex.rings : tex.cloth_n || null);
        gl.uniform4fv(u.rings, q ? o.rings : [0, 0, 1, 0]);
        if (q) {
          gl.uniform4fv(u.part, o.part);
          gl.uniform4fv(u.quiet, o.quiet);
        }
        gl.uniform1f(u.dim, o.dim ?? 1);
        draw(u, 0, 0, W, H);
      },
      /* one picture of the land: where it stands, which part of it, how far it is awake */
      land(name, o) {
        const n = tex[name + '_n'];
        if (!n) return;
        const u = use(land);
        bind(u, 'N', 0, n);
        bind(u, 'A', 1, tex[name + '_a'] || n);
        gl.uniform4f(u.wake, ...(tex[name + '_a'] ? o.wake : [-9, 0.1, 0.2, 0]));
        gl.uniform3fv(u.mul, o.mul);
        gl.uniform3fv(u.add, o.add);
        gl.uniform1f(u.deep, o.deep || 0);
        gl.uniform4f(u.night, ...dark, o.tile ? 1 : 0);
        if (o.tile) {
          const down = Math.max(1, (H - o.y) / o.h);
          gl.uniform4f(u.st, W / o.w, down, -o.x / o.w, 0);
          draw(u, 0, o.y, W, o.h * down, o.breath, o.swell / down, o.phase);
        } else {
          gl.uniform4f(u.st, 1, 1, 0, 0);
          draw(u, o.x, o.y, o.w, o.h, o.breath, o.swell || 0, 0, o.swell ? 0 : 1);
        }
      },
      cloth(o) {
        if (!tex.cloth_n || !tex.field) return;
        const u = use(cloth);
        bind(u, 'N', 0, tex.cloth_n);
        bind(u, 'A', 1, tex.cloth_a || tex.cloth_n);
        bind(u, 'I', 2, tex.cloth_id);
        bind(u, 'D', 3, tex.field);
        gl.uniform4f(u.at, o.x, o.y, 1 / o.t, 0);
        gl.uniform4fv(u.field, o.field);
        gl.uniform4fv(u.oi, o.oi);
        const wake = tex.cloth_a ? o.wake : [1e5, 1e5, 1];
        gl.uniform3f(u.wake, ...wake);
        bind(u, 'K', 4, upT);
        wakeUp(...wake);
        gl.uniform1f(u.breath, o.breath);
        gl.uniform1f(u.clock, o.clock);
        gl.uniform1f(u.px, 1 / (o.t * dpr));
        gl.uniform1f(u.night, o.night);
        draw(u, 0, o.top, W, H - o.top);
      },
      covers(o) {
        if (!tex.tent || !tex.pyjama) return;
        under = under || program(VS, COVERS);
        const u = use(under);
        bind(u, 'N', 0, tex.tent);
        bind(u, 'A', 1, tex.pyjama);
        gl.uniform4fv(u.at, o.at);
        gl.uniform4fv(u.lamp, o.lamp);
        gl.uniform4fv(u.torch, o.torch);
        gl.uniform1f(u.clock, o.clock);
        gl.uniform1f(u.breath, o.breath);
        gl.uniform1f(u.street, o.street);
        draw(u, 0, 0, W, H);
      },
      /* from here on only between these two heights */
      clip(a, b) {
        a = clamp(Math.round(a * dpr), 0, canvas.height);
        b = clamp(Math.round(b * dpr), 0, canvas.height);
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(0, canvas.height - b, canvas.width, Math.max(0, b - a));
      },
      /* a golden figure: which, left end of its line, how much larger than in the picture */
      figure(c, x, y, k, alpha) {
        const g = FIGURES[c];
        list.push(
          x + (g[2] / 2 - g[4]) * k,
          y + (g[3] / 2 - g[5]) * k,
          g[2] * k,
          g[3] * k,
          g[0] / 2048,
          g[1] / 512,
          g[2] / 2048,
          g[3] / 512,
          0,
          0,
          alpha,
          1
        );
      },
      /* small things: name on the sheet, middle, size, turn, opacity, lean, light (below zero: only light) */
      bit(name, x, y, w, h, turn = 0, alpha = 1, lean = 0, light = 1) {
        if (alpha <= 0.003 || x + w < 0 || x - w > W || y + h < 0 || y - h > H || list.length >= MAX * 12) return;
        const c = SHEET[name];
        list.push(
          x,
          y,
          w,
          h,
          (c[0] - 1) / 2048,
          (c[1] - 1) / 1024,
          (c[2] + 2) / 2048,
          (c[3] + 2) / 1024,
          turn,
          lean,
          alpha,
          light
        );
      },
      flush(tint = [1, 1, 1], from = tex.sheet) {
        if (!list.length || !from) {
          list.length = 0;
          return;
        }
        heap.set(list);
        const u = use(bits);
        gl.bindVertexArray(bitV);
        gl.bindBuffer(gl.ARRAY_BUFFER, bitB);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, heap, 0, list.length);
        bind(u, 'N', 0, from);
        gl.uniform3fv(u.tint, tint);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, list.length / 12);
        list.length = 0;
      }
    };
  }

  /* ---------------------------------------------------------------------------------- the ground as a distance field
 */
  const PER = 8; // samples per tile, corners rounded as in the game
  // walls: where it goes up or down, so that the twist of the piping can follow every corner: left to right, [x, from,
  // to]
  function ground(x0, y0, w, h, solid, walls) {
    const W = w * PER,
      H = h * PER,
      INF = 1e9,
      a = new Uint8Array(W * H),
      f = new Float32Array(Math.max(W, H)),
      v = new Int32Array(Math.max(W, H)),
      z = new Float32Array(Math.max(W, H) + 1),
      d = new Float32Array(Math.max(W, H));
    for (let j = 0; j < H; j++)
      for (let i = 0; i < W; i++) a[j * W + i] = solid(x0 + (i + 0.5) / PER, y0 + (j + 0.5) / PER) ? 1 : 0;
    const line = n => {
      let k = 0;
      v[0] = 0;
      z[0] = -INF;
      z[1] = INF;
      for (let q = 1; q < n; q++) {
        let s;
        do {
          const r = v[k];
          s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r);
        } while (s <= z[k] && --k > -1);
        k++;
        v[k] = q;
        z[k] = s;
        z[k + 1] = INF;
      }
      k = 0;
      for (let q = 0; q < n; q++) {
        while (z[k + 1] < q) k++;
        const r = v[k];
        d[q] = (q - r) * (q - r) + f[r];
      }
    };
    const edt = (m, on) => {
      const g = new Float32Array(W * H);
      for (let i = 0; i < W * H; i++) g[i] = m[i] === on ? 0 : 1e7;
      for (let i = 0; i < W; i++) {
        for (let j = 0; j < H; j++) f[j] = g[j * W + i];
        line(H);
        for (let j = 0; j < H; j++) g[j * W + i] = d[j];
      }
      for (let j = 0; j < H; j++) {
        for (let i = 0; i < W; i++) f[i] = g[j * W + i];
        line(W);
        for (let i = 0; i < W; i++) g[j * W + i] = Math.sqrt(d[i]);
      }
      return g;
    };
    const signed = m => {
        const i = edt(m, 0),
          o = edt(m, 1),
          s = new Float32Array(W * H);
        for (let k = 0; k < W * H; k++) s[k] = m[k] ? i[k] - 0.5 : 0.5 - o[k];
        return s;
      },
      cut = (s, t) => {
        const m = new Uint8Array(W * H);
        for (let k = 0; k < W * H; k++) m[k] = s[k] > t ? 1 : 0;
        return m;
      };
    let m = cut(signed(a), 3);
    m = cut(signed(m), -5);
    const s = signed(m),
      q = new Float32Array(W * H);
    for (let k = 0; k < W * H; k++) q[k] = clamp((s[k] - 2) / PER, -1.6, 8);
    for (let j = 1; j < H - 1; j++)
      for (let i = 1; i < W - 1; i++) {
        const k = j * W + i;
        s[k] =
          (q[k] * 4 +
            (q[k - 1] + q[k + 1] + q[k - W] + q[k + W]) * 2 +
            q[k - W - 1] +
            q[k - W + 1] +
            q[k + W - 1] +
            q[k + W + 1]) /
          16;
      }
    for (let j = 0; j < H; j++) {
      s[j * W] = s[j * W + 1];
      s[j * W + W - 1] = s[j * W + W - 2];
    }
    for (let i = 0; i < W; i++) {
      s[i] = s[W + i];
      s[(H - 1) * W + i] = s[(H - 2) * W + i];
    }
    const two = new Float32Array(W * H * 2);
    let n = 0,
      way = 0;
    for (let i = 0; i < W; i++) {
      const x = x0 + (i + 0.5) / PER;
      while (n < walls.length - 1 && x > (walls[n][0] + walls[n + 1][0]) / 2) {
        way += Math.abs(walls[n][2] - walls[n][1]);
        n++;
      }
      const [, a, b] = walls[n] || [0, 0, 0];
      for (let j = 0; j < H; j++) {
        two[(j * W + i) * 2] = s[j * W + i];
        two[(j * W + i) * 2 + 1] =
          way +
          clamp(Math.abs(y0 + (j + 0.5) / PER - a), 0, Math.abs(b - a)) *
            ((y0 + (j + 0.5) / PER - a) * (b - a) > 0 ? 1 : 0);
      }
    }
    return { data: two, w: W, h: H, rect: [x0, y0, 1 / w, 1 / h] };
  }

  /* --------------------------------------------------------------------------------------------------------- the run
     A path is what the game calls a run: where Oi is at every sixtieth of a second. Scrolling moves Oi along it; the
     crowd repeats it by the clock. */
  const DT = 1 / 60,
    RUN = 7.6,
    GRAV = 46;
  function Path(x, y) {
    const P = { X: [x], Y: [y], R: [0], Q: [1], A: [0], marks: {}, x, y },
      put = (x, y, r, q, a) => {
        P.X.push(x);
        P.Y.push(y);
        P.R.push(r);
        P.Q.push(q);
        P.A.push(a);
        P.x = x;
      };
    P.now = () => (P.X.length - 1) * DT;
    P.mark = n => ((P.marks[n] = P.now()), P);
    P.run = (to, v = RUN) => {
      const a = P.x,
        n = Math.max(1, Math.round(Math.abs(to - a) / v / DT));
      for (let i = 1; i <= n; i++) {
        const x = mix(a, to, i / n),
          u = Math.abs(Math.sin(x * 2.5));
        put(x, P.y + u * 0.13, 0.15, 0.95 + u * 0.09, 0);
      }
      return P;
    };
    // out of a high place: up a little, and then down, over and over
    P.dive = (to, y1, up, g = 36) => {
      const a = P.x,
        b = P.y,
        v = Math.sqrt(2 * g * up),
        t = v / g + Math.sqrt((2 * (b + up - y1)) / g),
        n = Math.round(t / DT);
      for (let i = 1; i <= n; i++) {
        const u = i / n,
          s = u * t,
          k = u * u * (2 - u);
        put(
          mix(a, to, k),
          b + v * s - (g * s * s) / 2,
          -TAU * ease((u - 0.12) / 0.8),
          1 + Math.abs(v - g * s) * 0.007,
          i === n ? 0 : 1
        );
      }
      P.y = y1;
      return P;
    };
    P.slide = (to, v = RUN * 1.15) => {
      const a = P.x,
        n = Math.round((to - a) / v / DT);
      for (let i = 1; i <= n; i++) {
        const u = i / n,
          k = ease(u * 5) * ease((1 - u) * 6);
        put(mix(a, to, u), P.y + k * 0.04, mix(0.15, 1.36, k), 1 + k * 0.06, 0);
      }
      return P;
    };
    P.leap = (to, y1, up, spin = 0, g = GRAV) => {
      const a = P.x,
        b = P.y,
        v = Math.sqrt(2 * g * up),
        t = v / g + Math.sqrt((2 * Math.max(0.01, up - (y1 - b))) / g),
        n = Math.max(2, Math.round(t / DT));
      for (let i = 1; i <= n; i++) {
        const u = i / n,
          s = u * t,
          vy = v - g * s;
        put(
          mix(a, to, u),
          b + v * s - (g * s * s) / 2,
          mix(0.12, -0.04, u) - clamp(vy / 60, -0.25, 0.25) * 0.5 + spin * u * TAU,
          1 + Math.abs(vy) * 0.011,
          i === n ? 0 : 1
        );
      }
      P.y = y1;
      return P;
    };
    P.drop = (y1, v = 34) => {
      const b = P.Y.at(-1),
        n = Math.max(2, Math.round((b - y1) / v / DT));
      for (let i = 1; i <= n; i++) put(P.x, mix(b, y1, i / n), 0, 1.22, i === n ? 0 : 1);
      P.y = y1;
      return P;
    };
    P.stay = (t, q = 1) => {
      for (let i = 0; i < t / DT; i++) put(P.x, P.Y.at(-1), 0, q, 0);
      return P;
    };
    P.back = (from, t = 0.26) => {
      const a = Math.round(from / DT),
        b = P.X.length - 1,
        n = Math.round(t / DT),
        q = [];
      for (let i = 1; i <= n; i++) {
        const k = Math.round(mix(b, a, i / n));
        q.push([P.X[k], P.Y[k], P.R[k]]);
      }
      q.forEach((v, i) => put(v[0], v[1], v[2] - 0.3, 0.92, i === n - 1 ? 0 : 2));
      P.y = Math.round(P.Y.at(-1) * 10) / 10;
      return P;
    };
    P.at = t => {
      const f = clamp(t / DT, 0, P.X.length - 1.001),
        i = Math.floor(f),
        k = f - i;
      return [
        mix(P.X[i], P.X[i + 1], k),
        mix(P.Y[i], P.Y[i + 1], k),
        mix(P.R[i], P.R[i + 1], k),
        mix(P.Q[i], P.Q[i + 1], k),
        P.A[i]
      ];
    };
    return P;
  }

  /* ------------------------------------------------------------------- what the page does with and without the world
 */
  let live = root.classList.contains('live');
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  still.addEventListener?.('change', () => location.reload());
  // the visitor's own system comes first; on an iPhone that is the browser
  const told = navigator.userAgentData?.platform || navigator.platform || '',
    ua = navigator.userAgent,
    fingers = navigator.maxTouchPoints > 1;
  const system =
    ask.get('system') ||
    (/android/i.test(ua)
      ? 'android'
      : /iphone|ipad|ipod/i.test(ua) || (/mac/i.test(told) && fingers)
        ? 'ios'
        : /cros/i.test(ua)
          ? 'web'
          : /win/i.test(told)
            ? 'windows'
            : /mac/i.test(told)
              ? 'mac'
              : /linux|x11/i.test(told)
                ? 'linux'
                : 'web');
  for (const [list, n] of [
    ['.table', system === 'ios' ? 'web' : system],
    ['.care dl', system]
  ]) {
    const l = $(list),
      e = $(`:scope > [data-system=${n}]`, l);
    l.prepend(e);
    e.classList.add('yours');
  }
  if (system === 'ios') $('.table [data-system=ios]').remove();
  // and what one has to know about it lies right below its stool (where the window is wide, it is the first thing on
  // the label instead, and marked)
  {
    const note = document.createElement('p');
    note.className = 'tell mine';
    note.innerHTML = $(`.care [data-system=${system}] dd`).innerHTML;
    $('.system.yours').append(note);
    $$('.price').forEach(e => {
      e.textContent = e.closest('.yours') ? 'free' : 'also free';
    });
  }
  // a label is as wide as its words
  function hem() {
    for (const e of $$('.tell:not(.tally, .hint)')) {
      e.style.width = '';
      const r = document.createRange();
      r.selectNodeContents(e);
      const c = getComputedStyle(e),
        w = r.getBoundingClientRect().width;
      if (w) e.style.width = Math.ceil(w + parseFloat(c.paddingLeft) + parseFloat(c.paddingRight) + 1) + 'px';
    }
  }
  // large pictures further down are fetched when one comes near them, or when somebody reaches for the downloads
  const later = {},
    seen = e => {
      if (e.classList.contains('seen')) return;
      e.classList.add('seen');
      soon.unobserve(e);
      for (const n in later) if (e.classList.contains(n)) later[n]();
    },
    soon = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && seen(e.target)), {
      rootMargin: '200% 0px'
    });
  $$('.covers, .floor, .shop, .film, .fort, .leaflet, .goodbye').forEach(e => soon.observe(e));
  $('.doors .down').addEventListener('pointerenter', () => $$('.floor.cloth, .shop').forEach(seen), { once: true });

  // the lamp can be switched off
  const lamp = { on: true, k: 1, el: document.createElement('button') };
  {
    const e = $('.lamp'),
      b = lamp.el;
    b.type = 'button';
    b.className = 'lamp';
    b.setAttribute('aria-label', 'Lamp');
    b.setAttribute('aria-pressed', 'true');
    e.replaceWith(b);
    e.className = '';
    b.append(e);
    b.onclick = () => {
      lamp.on = !lamp.on;
      b.setAttribute('aria-pressed', lamp.on);
      $('.covers').classList.toggle('out', !lamp.on);
    };
  }

  // the washing line runs along with the page, as the land has done, until somebody takes it into their own hands: it can
  // be pulled, and what hangs on it swings
  const line = $('.line'),
    hung = $$('figure', line);
  let pull = null,
    pulled = false,
    held = false,
    sway = 0,
    swayV = 0,
    was = 0;
  line.addEventListener('pointerdown', e => {
    pulled = false;
    if (e.pointerType === 'mouse' && e.button === 0)
      pull = { x: e.clientX, from: line.scrollLeft, v: 0, at: e.clientX };
  });
  for (const n of ['pointerdown', 'touchstart', 'focusin'])
    line.addEventListener(n, () => (held = true), { passive: true });
  line.addEventListener('wheel', e => (held ||= Math.abs(e.deltaX) > Math.abs(e.deltaY)), { passive: true });
  line.addEventListener('dragstart', e => e.preventDefault());
  addEventListener('pointermove', e => {
    if (!pull) return;
    pull.v = pull.at - e.clientX;
    pull.at = e.clientX;
    line.scrollLeft = pull.from + pull.x - e.clientX;
    pulled ||= Math.abs(e.clientX - pull.x) > 5;
  });
  addEventListener('pointerup', () => {
    if (!pull) return;
    let v = pull.v;
    pull = null;
    const roll = () => {
      if (Math.abs(v) < 0.5 || pull) return;
      line.scrollLeft += v;
      v *= 0.94;
      requestAnimationFrame(roll);
    };
    roll();
  });

  /* ------------------------------------------------------------------------------------------------------- the stage
 */
  // films run while somebody can see them; where nothing is to move by itself, a hand starts them
  const films = $$('video[src]'),
    eye = new IntersectionObserver(
      es =>
        es.forEach(({ target: v, isIntersecting: here }) => {
          if (!here) v.pause();
          else if (live && !v.hand)
            v.play().catch(e => {
              if (e.name === 'NotAllowedError') byHand(v);
            });
        }),
      { threshold: 0.2 }
    );
  function byHand(v) {
    // (on the bedsheet there is the button of the trailer already, and the film on the washing line is opened like
    // every picture there)
    if (v.hand || v.closest('.cinema, a')) return;
    const b = (v.hand = document.createElement('button')),
      say = () => {
        b.classList.toggle('on', !v.paused);
        b.setAttribute('aria-label', (v.paused ? 'Let it move. ' : 'Hold it still. ') + v.getAttribute('aria-label'));
      };
    b.type = 'button';
    b.className = 'go';
    b.onclick = () => {
      if (!pulled) v.paused ? v.play().catch(console.warn) : v.pause();
    };
    v.onplay = v.onpause = say;
    v.pause();
    say();
    v.closest('figure').append(b);
    eye.observe(v);
  }
  /* Something comes closer: the trailer, or a picture from the washing line. The lights go out in the land, the sheet
     grows until it fills the window, and everything else waits. from(): what it grows out of, and shrinks back into;
     link: where the keyboard goes on afterwards; inside: what is on the sheet; beside: what else is there. */
  let showing = false,
    start = () => {};
  // (the dashed ring shows where the keyboard is; whoever has just used a finger or a mouse does not need it)
  let pointed = false;
  addEventListener('pointerdown', () => (pointed = true), true);
  addEventListener('keydown', () => (pointed = false), true);
  const attend = e => e.focus(pointed ? { preventScroll: true, focusVisible: false } : { preventScroll: true });
  function closer(name, from, link, inside, beside) {
    const d = document.createElement('dialog'),
      y = scrollY,
      peg = '<img class="peg" src="img/peg.webp" alt="">',
      was = from().getBoundingClientRect();
    d.className = 'night';
    d.setAttribute('aria-label', name);
    d.innerHTML = `<i class="lights"></i><div class="film seen">${peg}${peg}<div class="print">${inside}</div></div>${beside}<button type="button" class="shut"><span>Back to<br>the hills</span></button><p class="lay">Lay the phone on its side. The hills are doing it, too.</p>`;
    document.body.append(d);
    showing = true;
    films.forEach(v => {
      eye.unobserve(v);
      v.pause();
    });
    d.showModal();
    root.classList.add('showing');
    const big = $('.film', d),
      lights = $('.lights', d),
      wide = innerWidth,
      quiet = !live;
    const small = r => {
        const to = big.getBoundingClientRect();
        return {
          transform: `translate(${r.left - to.left}px,${r.top - to.top}px) scale(${r.width / to.width})`,
          transformOrigin: '0 0'
        };
      },
      here = { transform: 'none', transformOrigin: '0 0' },
      others = [...d.children].filter(e => e !== big && e !== lights),
      fade = (a, b, ms, all = [lights, ...others]) =>
        all.forEach(e =>
          e.animate([{ opacity: a }, { opacity: b }], { duration: ms, fill: 'both', easing: 'ease-out' })
        );
    if (!quiet) {
      big.animate([small(was), here], { duration: 620, easing: 'cubic-bezier(.3, 1.2, .4, 1)' });
      fade(0, 1, 500);
    }
    const off = () => {
      if (d.gone) return;
      d.gone = true;
      $('video', d)?.pause();
      if (quiet) return d.close();
      fade(1, 0, 320);
      if (innerWidth !== wide) {
        fade(1, 0, 320, [big]);
        return setTimeout(() => d.close(), 330);
      }
      big
        .animate([here, small(from().getBoundingClientRect())], {
          duration: 340,
          easing: 'cubic-bezier(.5, 0, .7, .4)',
          fill: 'forwards'
        })
        .finished.then(
          () => d.close(),
          () => d.close()
        );
    };
    d.addEventListener('cancel', e => {
      if (e.target !== d) return;
      e.preventDefault();
      off();
    });
    $('.shut', d).onclick = off;
    d.addEventListener('click', e => {
      if (e.target === d || e.target === lights) off();
    });
    d.addEventListener(
      'wheel',
      e => {
        if (!e.ctrlKey) e.preventDefault();
      },
      { passive: false }
    );
    d.addEventListener(
      'close',
      () => {
        const v = $('video', d),
          a = link();
        if (v) {
          v.pause();
          v.removeAttribute('src');
          v.load();
        }
        d.remove();
        showing = false;
        root.classList.remove('showing');
        if (live || innerWidth === wide) scrollTo({ top: live ? S.raw : y, behavior: 'instant' });
        else a.scrollIntoView({ block: 'center', behavior: 'instant' });
        attend(a);
        start();
        films.forEach(v => eye.observe(v));
      },
      { once: true }
    );
    return d;
  }
  // the trailer. Nothing of it is fetched before somebody asks. (The link leads to the film itself; that is what
  // happens without this script, and with the keys that open a new window.)
  const ticket = $('.reel'),
    plain = e => !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button),
    able = !!self.HTMLDialogElement;
  function trailer() {
    const d = closer(
        'The trailer',
        () => ticket.closest('.film'),
        () => ticket,
        `<video controls playsinline preload="auto" width="1280" height="720" poster="img/p_trailer.webp" src="${ticket.getAttribute('href')}" aria-label="The trailer, with sound"></video>`,
        `<div class="row" aria-hidden="true">${['sheep_sleep', 'reflex', 'reflex', 'oi', 'reflex', 'reflex', 'sheep_stand'].map(n => `<img src="img/${n}.webp" alt="">`).join('')}</div><a class="swing" href="play/">Play</a>`
      ),
      v = $('video', d);
    // (its picture again, with the name of the game on it)
    attend(v);
    v.play().catch(() => {});
    v.addEventListener('ended', () => {
      v.preload = 'none';
      v.load();
    });
  }
  if (able) {
    ticket.setAttribute('role', 'button');
    ticket.setAttribute('aria-haspopup', 'dialog');
    ticket.addEventListener('keydown', e => {
      if (e.key === ' ') {
        e.preventDefault();
        ticket.click();
      }
    });
    ticket.addEventListener('click', e => {
      if (!plain(e)) return;
      e.preventDefault();
      if (!showing) trailer();
    });
  }
  // and the pictures on the line: with the arrow keys, the buttons or a finger one goes on to the next
  const sheets = $$('a', line);
  function large(k) {
    const d = closer(
      'Pictures from the game',
      () => sheets[k].closest('figure'),
      () => sheets[k],
      '',
      '<div class="plate"><button type="button" class="turn" aria-label="The one before"></button><p aria-live="polite"></p><button type="button" class="turn next" aria-label="The next one"></button></div>'
    );
    d.classList.add('gallery');
    const show = n => {
        k = (n + sheets.length) % sheets.length;
        const a = sheets[k],
          film = $('video', a),
          i = film ? document.createElement('video') : new Image(1920, 1080);
        if (film) {
          i.muted = i.loop = i.playsInline = true;
          i.controls = !live;
          if (live)
            requestAnimationFrame(() =>
              i.play().catch(e => {
                i.controls = e.name === 'NotAllowedError';
              })
            );
          i.poster = 'img/p_wake.webp';
          i.setAttribute('aria-label', film.getAttribute('aria-label'));
        } else i.alt = $('.shot', a).alt;
        i.src = a.getAttribute('href');
        $('.print', d).replaceChildren(i);
        $('p', d).innerHTML = $('figcaption', a.closest('figure')).innerHTML;
        sheets.forEach(s => s.closest('figure').classList.toggle('away', s === a));
        line.scrollLeft += a.getBoundingClientRect().left + a.offsetWidth / 2 - innerWidth / 2;
        new Image().src = sheets[(k + 1) % sheets.length].href.replace(/media.wake.mp4$/, 'img/p_wake.webp');
      },
      [back, next] = $$('.turn', d);
    let x = null;
    show(k);
    back.onclick = () => show(k - 1);
    next.onclick = () => show(k + 1);
    attend(next);
    d.addEventListener('keydown', e => {
      const way = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (way && plain(e) && e.target.tagName !== 'VIDEO') {
        e.preventDefault();
        show(k + way);
      }
    });
    d.addEventListener(
      'touchstart',
      e => {
        x = e.touches.length === 1 ? e.touches[0].clientX : null;
      },
      { passive: true }
    );
    d.addEventListener(
      'touchend',
      e => {
        const by = x === null ? 0 : e.changedTouches[0].clientX - x;
        if (Math.abs(by) > 45) show(k - Math.sign(by));
      },
      { passive: true }
    );
  }
  // (pulled: the line was dragged, nobody has asked for a picture)
  line.addEventListener('click', e => {
    const a = e.target.closest('a');
    if (pulled && e.detail) return e.preventDefault();
    if (!a || !able || !plain(e)) return;
    e.preventDefault();
    if (!showing) large(sheets.indexOf(a));
  });
  if (able) sheets.forEach(a => a.setAttribute('aria-haspopup', 'dialog'));
  /* --------------------------------------------------------------------------------------------------------- the zip
     The page that plays the game begins with a quilt and a closed zip in front of it (play/cover.js). So the way there
     closes the same zip here, with the same pictures at the same place, and the two pages are one movement. The quilt
     also hides the long way when somebody jumps to the downloads or back to the top. */
  const zip = (() => {
    const TEETH = 0.3,
      TAPE = 0.7,
      WIDE = 0.96,
      PER = 256,
      STEP = 8,
      art = {},
      el = document.createElement('canvas'),
      g = el.getContext('2d');
    let W = 0,
      H = 0,
      tile = 0,
      seam = 0,
      upper,
      lower,
      far = 0,
      asked = null,
      turn = 0,
      shut = false;
    el.className = 'zip';
    el.setAttribute('aria-hidden', 'true');
    document.body.append(el);
    const sheet = (w, h) =>
      Object.assign(document.createElement('canvas'), {
        width: Math.max(1, Math.ceil(w)),
        height: Math.max(1, Math.ceil(h))
      });
    const ready = () =>
      (asked ||= Promise.all(
        ['quilt', 'logo', 'up', 'low', 'slider', 'pull', 'oi'].map(
          n =>
            new Promise((ok, no) => {
              const i = (art[n] = new Image());
              i.onload = ok;
              i.onerror = no;
              i.src = `play/art/${n}.webp`;
            })
        )
      ).then(
        () => true,
        () => false
      ));
    function cut() {
      // both halves for this window
      const dpr = Math.min(2, devicePixelRatio || 1),
        high = innerHeight > innerWidth;
      W = el.width = Math.round(innerWidth * dpr);
      H = el.height = Math.round(innerHeight * dpr);
      tile = Math.max(56 * dpr * 0.75, Math.min(W / 17, H / 8.6));
      seam = Math.round(H * (high ? 0.56 : 0.61));
      far = Math.max(seam, H - seam) / tile + 1;
      const over = tile * TEETH,
        q = art.quilt,
        k = Math.max(W / q.width, H / q.height),
        qw = q.width * k,
        qh = q.height * k,
        band = (art.up.width / PER) * tile;
      upper = sheet(W, seam + over);
      lower = sheet(W, H - seam + over);
      for (const [c, y, from, h, tape, ty] of [
        [upper, 0, 0, seam, art.up, seam - TAPE * tile],
        [lower, over, seam, H - seam, art.low, over - (1 - TAPE) * tile]
      ]) {
        const g = c.getContext('2d');
        g.save();
        g.beginPath();
        g.rect(0, y, W, h);
        g.clip();
        g.drawImage(q, (W - qw) / 2, y - from + (H - qh) / 2, qw, qh);
        g.restore();
        if (c === upper) {
          const l = art.logo,
            w = Math.min(W * (high ? 0.86 : 0.52), ((seam - TAPE * tile) * 0.7 * l.width) / l.height),
            h = (w * l.height) / l.width;
          g.drawImage(l, (W - w) / 2, (seam - TAPE * tile - h) * 0.52, w, h);
        }
        const up = c === upper ? -1 : 1,
          e = c === upper ? seam - (TAPE - 0.17) * tile : over + (TAPE - 0.17) * tile,
          shade = g.createLinearGradient(0, e, 0, e + up * tile * 0.34);
        shade.addColorStop(0, 'rgba(14,8,36,.55)');
        shade.addColorStop(1, 'rgba(14,8,36,0)');
        g.fillStyle = shade;
        g.fillRect(0, Math.min(e, e + up * tile * 0.34), W, tile * 0.34);
        for (let x = (W % band) / 2 - band; x < W; x += band) g.drawImage(tape, x, ty, band + 0.5, tile);
      }
    }
    // gape: how far the halves are apart, in tiles; at: where the slider is, 0 ... 1. To the left of it the zip is open
    function draw(gape, at) {
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, W, H);
      const s = -0.8 * tile + at * (W + 1.6 * tile),
        over = tile * TEETH,
        mouth = x => {
          const d = (s - x) / tile;
          return d <= 0
            ? gape
            : gape + WIDE * (1 - Math.exp(-d / 2.4)) * Math.min(1, d / 0.9) * Math.min(1, s / (tile * 3));
        };
      let m = mouth(0) * tile;
      for (let x = 0; x < W; x += STEP) {
        const w = Math.min(STEP, W - x),
          n = mouth(x + w) * tile,
          lean = (n - m) / w,
          least = Math.min(m, n);
        if (least < seam + over) {
          g.setTransform(1, -lean, 0, 1, x, -m);
          g.drawImage(upper, x, 0, w, upper.height, 0, 0, w, upper.height);
        }
        if (least < H - seam + over) {
          g.setTransform(1, lean, 0, 1, x, seam - over + m);
          g.drawImage(lower, x, 0, w, lower.height, 0, 0, w, lower.height);
        }
        m = n;
      }
      g.setTransform(1, 0, 0, 1, 0, 0);
      if (at <= 0 || gape > far * 0.6) return;
      const k = (tile * 0.96) / 384,
        sl = art.slider,
        pu = art.pull;
      g.drawImage(sl, s - sl.width * k * 0.5, seam - sl.height * k * 0.5, sl.width * k, sl.height * k);
      g.save();
      g.translate(s + 0.02 * tile, seam + 0.03 * tile);
      g.rotate(-1.1 * clamp(at * 3));
      g.drawImage(pu, -pu.width * k * 0.5, -pu.height * k * 0.2, pu.width * k, pu.height * k);
      g.restore();
    }
    // runs f(0 ... 1); a window that gets no pictures is ready at once
    const play = (ms, f) =>
      new Promise(ok => {
        const t0 = performance.now(),
          my = ++turn,
          go = now => {
            if (my !== turn) return ok(false);
            const u = clamp((now - t0) / ms);
            f(u);
            u < 1 ? requestAnimationFrame(go) : ok(true);
          };
        f(0);
        requestAnimationFrame(go);
        setTimeout(() => {
          if (my === turn) ok(true);
        }, ms + 400);
      });
    const out = u => 1 - Math.pow(1 - clamp(u), 3),
      inOut = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(2 - 2 * u, 3) / 2);
    return {
      ready,
      get shut() {
        return shut;
      },
      /* the halves come together, and the slider runs along between them. Says whether there was a zip at all */
      async close() {
        if (shut || !(await Promise.race([ready(), new Promise(ok => setTimeout(ok, 260, false))]))) return false;
        shut = true;
        cut();
        el.classList.add('on');
        await play(580, u => draw(far * (1 - out(u / 0.6)), 1 - inOut(clamp((u - 0.22) / 0.78))));
        return true;
      },
      async open() {
        if (!shut) return;
        shut = false;
        await play(560, u => draw(far * inOut(u), 0));
        if (!shut) el.classList.remove('on');
      },
      gone() {
        shut = false;
        turn++;
        el.classList.remove('on');
      }
    };
  })();
  for (const n of ['pointermove', 'touchstart', 'keydown'])
    addEventListener(
      n,
      () => {
        if (live && !navigator.connection?.saveData) zip.ready();
      },
      { once: true, passive: true }
    );
  addEventListener('pageshow', e => {
    if (e.persisted) zip.open();
  }); // (somebody comes back from the game)
  /* a place on this page: the window stands there at once, and whoever walks by keyboard goes on from there */
  function arrive(to, there) {
    if (!there)
      scrollTo({
        top:
          to.id === 'top'
            ? 0
            : to.getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(to).scrollMarginTop || 0),
        behavior: 'instant'
      });
    to.tabIndex = -1;
    to.focus({ preventScroll: true });
  }
  document.addEventListener('click', async e => {
    const a = e.target.closest('a[href="play/"], a[data-jump]');
    if (!a || !live || e.defaultPrevented || !plain(e)) return;
    // (there: one can see it already)
    e.preventDefault();
    if (zip.shut) return;
    const to = a.hash && $(a.hash),
      b = to && a.hash !== '#top' && to.getBoundingClientRect(),
      there = b && b.top >= 0 && b.bottom <= innerHeight,
      closed = !there && (await zip.close());
    if (!to) {
      location.href = a.href;
      setTimeout(() => zip.open(), 8000);
      return;
    }
    history.pushState(null, '', a.hash === '#top' ? location.pathname + location.search : a.hash);
    arrive(to, there);
    if (closed) {
      await new Promise(ok => setTimeout(ok, 120));
      zip.open();
    }
  });

  const canvas = $('#world'),
    track = $('.track'),
    stage = $('.stage'),
    doors = $('.doors'),
    yard = $('.yard'),
    more = $('.more'),
    title = $('.title'),
    tag = $('.swing');
  let world = null;
  if (live)
    try {
      world = World(canvas);
    } catch (e) {
      console.warn(e);
    }
  const ruler = h => {
      const d = document.createElement('div');
      d.style.cssText = `position:absolute;visibility:hidden;pointer-events:none;left:0;top:0;width:var(--t);height:var(${h})`;
      document.body.append(d);
      return d;
    },
    rule0 = ruler('--g0'),
    rule1 = ruler('--g1');
  function calm() {
    // (if the land has to stop while somebody is on their way, they stay in the chapter in which they are)
    const under = root.classList.contains('world') && scrollY > innerHeight / 4,
      run = under && scrollY < sets.top + last.s1 + fall / 2,
      at = run
        ? stops.find(s => scrollY - sets.top <= s.s1 || s === last).el
        : under && document.elementFromPoint(innerWidth / 2, innerHeight / 2),
      high = at && at.getBoundingClientRect().top;
    live = false;
    self.awake = true;
    root.className = 'calm';
    // (big: the letters are large beside the pictures)
    const large = () =>
      root.classList.toggle(
        'big',
        parseFloat(getComputedStyle(root).fontSize) > rule0.getBoundingClientRect().width * 0.6
      );
    large();
    addEventListener('resize', large);
    $$('.stop, .room').forEach(e => soon.observe(e));
    films.forEach(byHand);
    const hold = $('.hold');
    hold.hidden = still.matches || !ask.has('still');
    hold.href = location.pathname;
    hold.textContent = 'This page can move, too.';
    $$('.stage > .mumble').forEach(e => e.replaceWith());
    const body = $('[data-stop=body]');
    $('.unseen', body).after($('.names'));
    body.append($('.inches'));
    $('[data-stop=hills]').prepend($('.here'));
    $('.pennant em').textContent = '40 Reflexes';
    $('.hint').hidden = true;
    for (const e of [track, stage, $('.here')]) e.removeAttribute('style');
    for (const e of $$(
      '.oi, .copy, .doors, .yard, .more, .title, .stop, .word, .line figure, .mumble, .cord, .names li, .names span, .inches, .inches i'
    ))
      e.style.transform = e.style.visibility = e.style.clipPath = '';
    hem();
    document.fonts?.ready.then(hem);
    addEventListener('resize', hem);
    // (Play stays within reach here, too: it is there when somebody stops, unless it would lie on words or pictures. On
    // pictures and on the small print it is there only if they have turned back)
    const tag = $('.swing'),
      words = $$('.word, .tell, .names, .care, figcaption').filter(e => !e.closest('.leaflet')),
      pictures = $$('figure, .ledge, .leaflet').filter(e => !e.parentNode.closest('.leaflet'));
    let y = 0,
      back = false,
      rest;
    const free = () => {
        const beneath = e => {
            const r = e.getBoundingClientRect();
            return r.bottom > 0 && r.top < tag.offsetHeight * 1.6 && r.right > tag.offsetLeft - 6;
          },
          near = $('.doors').getBoundingClientRect().bottom > 0 || $('.shop').getBoundingClientRect().top < innerHeight / 2;
        return !(near || words.some(beneath) || (!back && pictures.some(beneath)));
      },
      stopped = () => tag.classList.toggle('on', free());
    tag.classList.remove('on', 'up');
    addEventListener(
      'scroll',
      () => {
        if (Math.abs(scrollY - y) > 6) {
          back = scrollY < y;
          y = scrollY;
        }
        if (!free()) tag.classList.remove('on');
        clearTimeout(rest);
        rest = setTimeout(stopped, 250);
      },
      { passive: true }
    );
    if (run) at.scrollIntoView({ block: 'center', behavior: 'instant' });
    else if (at) scrollBy({ top: at.getBoundingClientRect().top - high, behavior: 'instant' });
  }
  if (!world) return calm();
  const lin = h =>
      [0, 2, 4].map(i => {
        const c = parseInt(h.substr(i, 2), 16) / 255;
        return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
      }),
    blend = (a, b, t) => a.map((v, i) => mix(v, b[i], t)),
    skies = (t, m, l) => ({ top: lin(t), mid: lin(m), low: lin(l) }),
    between = (a, b, t) => ({ top: blend(a.top, b.top, t), mid: blend(a.mid, b.mid, t), low: blend(a.low, b.low, t) });
  const DUSK = skies('26305F', 'C86F8C', 'FFB27A'),
    GOLD = skies('5E7FC4', 'F2A98E', 'FFDF9E'),
    DAY = skies('6FA8E6', 'FFD2AC', 'FFF0C8'),
    DREAM = skies('AFCFF4', 'FBDDE2', 'FFF3D6');
  // the evening is in the pictures; this is what makes a golden morning of it (times, plus)
  const EVENING = {
      far: [
        [0.655, 0.758, 0.811],
        [0.231, 0.106, 0.087]
      ],
      mid: [
        [0.665, 0.759, 0.811],
        [0.148, 0.066, 0.073]
      ],
      near: [
        [0.844, 0.916, 1.049],
        [0.007, -0.014, -0.053]
      ],
      giant: [
        [0.6, 0.68, 0.8],
        [0.262, 0.135, 0.096]
      ]
    },
    MORNING = {
      far: [
        [0.8, 0.79, 0.75],
        [0.2, 0.145, 0.15]
      ],
      mid: [
        [0.93, 0.85, 0.74],
        [0.075, 0.07, 0.105]
      ],
      near: [
        [0.98, 0.85, 0.71],
        [-0.01, 0.035, 0.085]
      ],
      giant: [
        [0.96, 0.93, 0.86],
        [0.09, 0.075, 0.06]
      ]
    };
  const TURN = Object.fromEntries(
      Object.entries(EVENING).map(([n, [m, p]]) => {
        const [M, A] = MORNING[n];
        return [n, [M.map((v, i) => v / m[i]), A.map((v, i) => v - (p[i] * M[i]) / m[i])]];
      })
    ),
    grade = (n, k) => ({ mul: TURN[n][0].map(v => mix(1, v, k)), add: TURN[n][1].map(v => v * k) });
  const NIGHT = skies('10153B', '3B3A7C', '8C5C93'),
    AWAKE = [2, 0.12, 0.3, 0.18];
  let dark = [1, 1, 1];

  const stops = $$('.stop').map(el => ({
      el,
      kind: el.dataset.stop,
      word: $('.word', el),
      fig: $('figure', el),
      hoop: $('.hoop', el),
      turn: 0,
      turnV: 0,
      tell: $('.tell', el),
      cord: $('.cord', el),
      cost: $('.cost', el),
      price: +($('.cost', el)?.dataset.price || 0),
      shown: true,
      k: 0,
      kv: 0,
      lean: 0
    })),
    stop = Object.fromEntries(stops.map(s => [s.kind, s])),
    first = stops[0],
    last = stops.at(-1),
    here = track.appendChild($('.here'));
  // the measuring tape, the names of the places and the pennant are there at more than one stop
  const inches = stage.appendChild($('.inches')),
    names = $$('.names li').map(el => {
      const num = n => +el.style.getPropertyValue(n);
      return {
        el,
        sign: el.firstElementChild,
        x: num('--x'),
        y: num('--y'),
        up: num('--up') || 0.024,
        side: num('--side'),
        k: 0,
        v: 0,
        on: false,
        dx: 0
      };
    }),
    pennant = $('.pennant em');
  stage.append($('.names'));
  pennant.textContent = '1 Reflex';
  const seats = $$('.seat', doors).map(el => ({ el, pose: '', t: 9, on: false })),
    mumble = { el: $('.mumble'), k: 0, v: 0 };
  let W = 0,
    H = 0,
    VH = 0,
    T = 60,
    G0 = 0,
    G1 = 0,
    L = 20,
    fine = 1,
    tall = false,
    path = null,
    keys = [],
    total = 0,
    fall = 0,
    sets = {},
    holes = [],
    rooms = [],
    pets = [];
  const sharp = () => {
    world.size(W, H, Math.min(2, devicePixelRatio || 1, Math.sqrt(5.4e6 / (W * H))) * fine);
    S.rest = -1;
  };

  /* Everything that is measured is measured here, and only when the window has changed: the course is built to fit the
     window. */
  function lay() {
    if (!live) return;
    const r = canvas.getBoundingClientRect(),
      css = getComputedStyle(root),
      num = n => parseFloat(css.getPropertyValue(n)),
      q = rule0.getBoundingClientRect();
    W = r.width;
    H = r.height;
    T = q.width;
    G0 = q.height;
    G1 = rule1.getBoundingClientRect().height;
    VH = stage.clientHeight;
    L = W / T;
    tall = innerWidth <= innerHeight;
    sharp();
    sets = {
      tag: tag.offsetTop + tag.offsetHeight,
      top: track.getBoundingClientRect().top + scrollY,
      giant: { w: num('--giant-w'), x: L / 2 + num('--giant-x'), y: num('--giant-y') },
      moon: { x: L / 2 + num('--moon-x'), y: num('--moon-y'), r: num('--moon-r') }
    };
    for (const n of ['far', 'mid', 'near'])
      sets[n] = { w: num(`--${n}-w`), x: L / 2 - num(`--${n}-x`), y: num(`--${n}-y`) };
    // the two stools: how high Oi stands on them in their three poses
    const of = [
        [336, 1, 72, 138],
        [281, 1, 63, 116]
      ],
      nest = $('.home');
    seats.forEach((s, i) => {
      const w = s.el.offsetWidth / T,
        h = s.el.offsetHeight / T,
        [f, ...p] = of[i];
      s.x = (s.el.offsetLeft + s.el.offsetWidth / 2) / T;
      s.w = w;
      s.top = p.map(v => h * (1 - v / f) - 0.09 - h * 0.07);
    });
    // with large letters the ground rises until everything can be read; with very large ones the page is a picture book
    // instead, because that can be scrolled
    hem();
    const free = VH - Math.max(...stops.map(s => s.tell.offsetTop + s.tell.offsetHeight)) - T * 0.45;
    if (free < VH * 0.36) return calm();
    G1 = Math.min(G1, free);
    stage.style.setProperty('--g1', G1 + 'px');

    // (the sheep is jumped over, from the stool if it is near enough)
    const solid = [],
      pit = [];
    holes = [];
    path = Path(
      (title.offsetLeft + nest.offsetLeft + nest.offsetWidth / 2) / T,
      (G0 - title.offsetTop - nest.offsetTop - nest.offsetHeight * 0.9325) / T
    );
    path
      .dive(seats[0].x, seats[0].top[1], 0.7)
      .mark('play')
      .stay(0.06)
      .leap(seats[1].x, seats[1].top[1], 1.5)
      .mark('down');
    const sheep = $('.sheep', yard),
      off = seats[1].x + seats[1].w / 2 + 1.5,
      flock = sheep.offsetWidth ? L - 8.1 : 99;
    if (flock < off + 2.6) path.leap(flock + 2.3, 0, 2);
    else {
      path.leap(off, 0, 1.3);
      if (flock < 99) path.run(flock - 2.6).leap(flock + 2.4, 0, 2.6);
    }
    // keys: how far somebody has scrolled, where the window is then, how far Oi has run, and where the ground is (0: as
    // in the first view, 1: higher)
    keys = [[0, 0, path.marks.play, 0]];
    const go = (ds, cam, tau, sink = 1) => keys.push([keys.at(-1)[0] + ds, cam, tau, sink]),
      travel = tiles => clamp((tiles * T) / 3.8, VH * 0.34, VH * 0.5),
      lower = y => (Math.max(G1, y) - G0) / (G1 - G0 || 1),
      ends = s => s.x + (s.tell.offsetLeft + s.tell.offsetWidth) / T;
    let cam = 0,
      next = L + (tall ? 0.6 : 2.2),
      // (the sign and the label on the right of the first view have left the picture when the second one stands still)
      clear = tall ? -99 : L - 1.1;
    for (const s of stops) {
      if (s.kind === 'body') {
        // the window stands still, and Oi runs across everybody who is asleep in it
        const x = (s.cam = s.from = next - 1.4),
          free = VH - s.tell.offsetTop - s.tell.offsetHeight - inches.offsetHeight - T * 0.3,
          sink = (s.sink = tall ? 1 : lower(Math.min(VH * 0.77, free))),
          hop = 2.8;
        s.x = x + (tall ? 0.42 : 1.1);
        s.w = 0;
        s.end = x + L + 1;
        s.el.style.setProperty('--in', s.x - x);
        path.run(x + 0.7).mark('dawn');
        go(travel(x - cam), x, path.now(), sink);
        s.s0 = keys.at(-1)[0];
        for (const u of tall ? [0.36] : [0.3, 0.64]) path.run(x + L * u - hop / 2).leap(x + L * u + hop / 2, 0, 1);
        path.run(x + L - 0.8).mark(s.kind);
        go(VH * 0.91, x, path.now(), sink);
        s.s1 = keys.at(-1)[0];
        s.cam2 = cam = x;
        next = x + L + 0.8;
        clear = ends(s) + 0.3;
        continue;
      }
      const hw = s.word.offsetWidth / T,
        film = s.kind === 'run',
        side =
          !tall && s.fig
            ? (parseFloat(getComputedStyle(s.fig).marginLeft) + s.fig.offsetWidth) / T + (film ? 0.75 : 0.2)
            : 0,
        m = Math.max(tall ? 0.5 : film ? 0.7 : s.kind === 'again' ? 4.9 : 1.1, (L - hw - 1.24 - side) / 2),
        lead = { line: 1.6, lean: 0.6, bold: tall ? 1.4 : 3.4 }[s.kind] || 0;
      s.el.style.setProperty('--in', m);
      // (in a tall window the label and the film begin further to the left than the word. They must not look in before
      // it is their turn)
      const hang = tall ? Math.max(0, -s.tell.offsetLeft, -(s.fig?.offsetLeft || 0)) / T : 0;
      s.x = Math.max(next + lead + hang, clear + m);
      s.w = hw + 0.66;
      s.a = s.x + s.w;
      s.cam = s.x - m;
      s.end = s.a + side + 4;
      clear = side ? Math.max(s.a + side, ends(s)) + 0.9 : -99;
      s.el.style.setProperty('--w', s.w);
      // (the film is hung from the upper edge of the window)
      const a = s.a,
        far = s.cam - cam,
        sink = (s.sink =
          film && !tall
            ? lower(Math.min(s.fig.offsetHeight + T * 0.8, VH - s.tell.offsetTop - s.tell.offsetHeight - 6))
            : 1);
      if (s.kind === 'line') {
        const x0 = s.x - 0.9,
          x1 = a + 0.95;
        pit.push([x0, x1, -1.55]);
        holes.push([x0, x1, -1.55]);
        s.from = s.x - 0.35;
        s.to = a + 0.7;
        path
          .run(x0 - 0.35)
          .leap(s.x + 0.5, 0.12, 1.5)
          .run(a)
          .mark(s.kind);
        go(travel(far), s.cam, path.now());
        s.after = () => path.leap(x1 + 1.3, 0, 1.3);
      } else if (s.kind === 'lean') {
        path
          .run(s.x - 0.9)
          .slide(a - 0.9)
          .run(a)
          .mark(s.kind);
        go(travel(far), s.cam, path.now());
      } else if (s.kind === 'bold') {
        // (in a low window not as high: the crowd would bounce through the number)
        const x = s.x - 1.15,
          up = tall ? 5.6 : Math.min(6.2, G1 / T - 2.97),
          down = Math.min(3.4, up * 0.62);
        path
          .run(x - 1.9)
          .leap(x, down, down + 0.1)
          .stay(0.07, 0.9)
          .drop(0)
          .mark('slam')
          .stay(0.07, 0.62)
          .leap(a, 0, up, 1)
          .mark(s.kind);
        go(travel(far), s.cam, path.now());
      } else if (s.kind === 'back') {
        pit.push([a + 1.4, a + 4.5, -1.7]);
        holes.push([a + 1.4, a + 4.5, -1.7]);
        path.run(a);
        const t0 = path.now();
        path
          .mark('there')
          .run(a + 1.1)
          .leap(a + 3.1, -0.75, 0.75)
          .mark('over');
        path.A[path.A.length - 1] = 1;
        path.stay(0.1, 1.1).back(t0).mark(s.kind);
        go(travel(far), s.cam, path.marks.there);
        go(VH * 0.24, s.cam + (tall ? 4.1 : 0.3), path.marks.over);
        go(VH * 0.2, s.cam, path.now());
        s.after = () => path.run(a + 1).leap(a + 5.7, 0, 2.6);
        s.end += 5;
      }
      // (from letter to letter, so that one can see how many there are)
      else if (s.kind === 'again') {
        const top = (s.word.offsetHeight / T / 1.423) * 1.19;
        path.run(Math.max(path.x, s.x - 1.5)).leap(s.x + hw * 0.114, top, top + 0.7);
        for (const u of [0.345, 0.555, 0.718, 0.888]) path.leap(s.x + hw * u, top, 0.36);
        path.leap(a, 0, 0.6).mark(s.kind);
        go(travel(far), s.cam, path.now());
      } else {
        path.run(a).mark(s.kind);
        go(travel(far), s.cam, path.now(), sink);
      }
      // (in a narrow window the picture beside the word is shown by going on a little)
      s.s0 = keys.at(-1)[0];
      const pan = Math.max(
        tall ? 0.25 : film ? Math.min(0.5, Math.max(0, m - 0.7)) : 0.5,
        side ? s.a + side + (film ? 0.1 : 0.6) - s.cam - L : 0
      );
      s.cam2 = cam = s.cam + pan;
      go(
        VH * (s === last ? 0.4 : s.kind === 'again' ? 0.38 : film ? 0.32 : 0.24) + (pan > 0.6 ? (pan * T) / 1.9 : 0),
        cam,
        path.now(),
        sink
      );
      s.s1 = keys.at(-1)[0];
      s.after?.();
      next = Math.max(cam + L + (tall ? 0.6 : 1.2), s.end - 2.6 + (s.kind === 'back' ? 1 : 0));
      if (next - a - side > 7 && s !== last && s.kind !== 'back') {
        const x = a + side + 2.2,
          w = Math.min(3.4, next - x - 2.6);
        solid.push([x, x + w, 0.85]);
        path
          .run(x - 1.1)
          .leap(x + 0.9, 0.85, 1.5)
          .run(x + w - 0.4)
          .leap(x + w + 1.5, 0, 0.9);
      }
    }
    /* Where the sleeper is at every stop: the width in tiles, the left edge, the lower edge. part, at: this part of
       them stands at this part of the window. First all of them, then along the body from the toes to the belly, as the
       game sells its moves; then all of them again while they wake, and at last the face */
    const g = sets.giant,
      pose = (w, part, at, y) => ({ w, x: L * at - w * part, y }),
      high = most => clamp((G1 / T + 0.5) / 0.3125, 21.6, most),
      wake = high(31),
      hills = high(28.5);
    const poses = tall
      ? {
          hills: pose(11.4, 0.5, 0.5, 3.6),
          run: pose(22, 0.12, 0.4, 2.5),
          again: pose(11.4, 0.5, 0.5, 3.6),
          line: pose(22, 0.08, 0.45, 2.5),
          lean: pose(22, 0.17, 0.5, 2.4),
          bold: pose(22, 0.29, 0.5, 1.95),
          back: pose(22, 0.45, 0.5, 1.25),
          body: pose(11.4, 0.5, 0.5, 3.6),
          wake: pose(27, 0.7, 0.55, clamp((G1 - sets.tag) / T - 10.7, 0.2, 1.5))
        }
      : {
          hills: { w: hills, x: Math.max(L + 0.7 - hills, L * 0.42 - hills * 0.5), y: -0.95 },
          run: pose(Math.max(34, L * 1.56), 0.12, 0.2, -1.6 * Math.max(1, L / 21.8)),
          again: pose(21.6, 0.4954, 0.5, 0.9),
          line: pose(30, 0.08, 0.4, -0.9),
          lean: pose(30, 0.17, 0.42, -0.9),
          bold: pose(30, 0.29, 0.45, -0.9),
          back: pose(30, 0.45, 0.53, -0.9),
          wake: pose(wake, 0.7, 0.64, -0.9)
        };
    // (lift: how much higher the moon is there)
    const at_ = s => mix(G0, G1, s.sink),
      { run, body } = stop,
      moon = (s, up = 0) => {
        const m = sets.moon;
        return { x: (m.x - s.cam * 0.012) * T, y: G0 - m.y * T - (G0 - at_(s)) * 0.15 - up * T, r: m.r * T };
      };
    // (not half behind the film)
    {
      const m = moon(run),
        top = at_(run) + run.fig.offsetTop,
        down = Math.max(0, top + 10 - m.y + m.r),
        up = Math.max(0, m.y + m.r + 8 - top + T * 0.55);
      poses.run.lift = (tall && m.y - up - m.r > sets.tag ? Math.min(up, down && up) : -down) / T;
    }
    // (nor behind the forehead)
    if (tall && sets.moon.x > L / 2) {
      const m = moon(last);
      poses.wake.lift = Math.max(0.9, (m.y + m.r - G1) / T + poses.wake.y + 7.2);
      for (const s of [stop.hills, stop.again]) {
        const m = moon(s);
        poses[s.kind].lift = Math.max(0, (m.y + m.r - G1) / T + 6.9);
      }
    }

    /* The number stands at the upper left, small; and in the great scene it is large, in the sky above the whole
       sleeper, on this side of the moon or (in a tall window) above it. cap: how tall its letters are; x: its middle;
       y: the line it stands on. Where there is no such sky it stays in its corner */
    const high_1 = names[0].sign.offsetHeight,
      B = at_(body),
      small = tall ? Math.min(40, (tag.offsetLeft - 42) / 6.9) : T * 1.15;
    if (!tall) {
      const w = clamp((B / T - 2.9) / 0.3125, 14, Math.min(21.8, L * 0.97));
      poses.body = { w, x: w < 17 ? L - w - 0.5 : (L - w) / 2, y: 0.9 };
    }
    {
      const m = moon(body),
        b = poses.body,
        crown = B - (b.y + b.w * 0.3125) * T,
        roof = tall ? m.y - m.r : crown + b.w * 0.042 * T - high_1,
        top = tall ? sets.tag : 0,
        right = tall ? W : m.x - m.r - T * 0.4,
        cap = Math.min(
          T * (tall ? 1.75 : 1.9),
          tall ? (W - T * 0.8) / 6.6 : (right - T * 0.8) / 7.6,
          (roof - top - T * 0.3) / (tall ? 1.6 : 1.72)
        ),
        corner = !tall && cap < T * 1.25;
      sets.sum = {
        small,
        left: tall ? 14 : T * 1.1 + small * 1.22,
        line: (tall ? 10 + small * 0.35 : T * 0.62) + small,
        corner,
        big: corner ? small * 1.1 : cap,
        x: tall ? W / 2 : (T * 0.6 + right) / 2 + cap * 0.3,
        y: (top + roof) / 2 + cap * (tall ? 0.59 : 0.5)
      };
      // (a tablet, a short phone: there is no room for both above one another, so the moon stands beside it)
      if (tall && crown - top < cap * 1.7 + m.r * 2 + T * 0.7) {
        const on = m.x > W / 2,
          from = on ? T * 0.3 : m.x + m.r + T * 0.3,
          to = on ? m.x - m.r - T * 0.35 : W - T * 0.3,
          c = (top + crown) / 2,
          big = (to - from) / 6.6;
        b.lift = (m.y - c) / T;
        Object.assign(sets.sum, { big, x: (from + to) / 2, y: c + big * 0.5 });
      }
    }
    for (const [i, n] of names.entries()) {
      n.half = n.sign.offsetWidth / 2 + 4;
      n.high = high_1;
      n.threads = [poses[stops[i + 3]?.kind], poses.body].map(p => (p ? Math.max(16, p.w * T * n.up) : 0));
    }
    // (in a small window some of them would lie on one another: then the upper one gets a longer thread)
    if (!tall && !sets.sum.corner) {
      const b = poses.body,
        signs = names.map(n => {
          const x = clamp((b.x + n.x * b.w) * T + n.side * n.half, n.half, W - n.half);
          return { n, a: x - n.half, z: x + n.half, low: n.y * b.w * T - n.threads[1] };
        });
      signs.sort((p, q) => q.low - p.low);
      for (const [i, s] of signs.entries())
        for (const o of signs.slice(0, i))
          if (s.a < o.z && s.z > o.a && s.low > o.low - high_1 - 3 && s.low - high_1 < o.low + 3) {
            s.n.threads[1] += s.low - (o.low - high_1 - 3);
            s.low = o.low - high_1 - 3;
          }
    }
    for (const s of stops) s.low = tall && s.hoop ? G1 + s.hoop.offsetTop + s.hoop.offsetHeight - 14 : 0;
    // the word that hangs does so from the sky: on two pins, below the number, or below the hoop and the name of the place
    {
      const { lean } = stop,
        room = G1 - T * 1.02 - lean.word.offsetHeight - (tall ? lean.low + high_1 + T * 0.55 : sets.sum.line);
      lean.word.style.setProperty('--cord', Math.max(T * 0.8, room - T * 0.55).toFixed(0) + 'px');
    }
    sets.poses = [[0, 0, g], ...stops.map(s => [s.cam, s.cam2, poses[s.kind]])];
    path.run(path.x + L);
    total = keys.at(-1)[0];
    const high_ = x => {
        let h = 0;
        for (const [a, b, v] of solid) if (x > a && x < b) h = v;
        for (const [a, b, v] of pit) if (x > a && x < b) h = v;
        return h;
      },
      walls = [...solid, ...pit]
        .flatMap(([a, b, v]) => [
          [a, 0, v],
          [b, v, 0]
        ])
        .sort((a, b) => a[0] - b[0]),
      field = ground(-8, -7, Math.ceil(path.x + 12), 12, (x, y) => y < high_(x), walls);
    world.put('field', null, field);
    sets.field = field.rect;
    // the number: what it is at which place, in powers of ten. It is as large as the price of a move in the moment in
    // which Oi gets there
    sets.worth = [
      [stop.again.s0, 0],
      ...stops.filter(s => s.price).map(s => [s.s0, Math.log10(s.price)]),
      [stop.body.s1, 21]
    ];
    sets.inch = inches.offsetHeight * parseFloat(getComputedStyle(inches).getPropertyValue('--dec'));
    // (the tape comes where there is room for it below the label. The blossom on it, in the middle of the window, may
    // touch the seam of the label, but no letter)
    for (const s of stops) {
      const inch = inches.offsetHeight,
        ground = s === stop.run ? VH : mix(G0, G1, s.sink),
        end = (s.x - s.cam) * T + s.tell.offsetLeft + s.tell.offsetWidth;
      s.room =
        VH - ground - inch - s.tell.offsetTop - s.tell.offsetHeight >
        (end > W / 2 - inch * 0.42 ? Math.max(4, inch * 0.4 - 12) : 4);
    }
    // the quilt is pulled over the stage, and the stage waits until it is covered
    const sag = x => (x < 2 ? 5.9 : x < 8 ? mix(5.9, 9.6, (x - 2) / 6) : mix(9.6, 12.9, clamp((x - 8) / 8))),
      wide = Math.max(1, L / 43.9);
    sets.sag = sag(L / 2 / wide) * wide + 0.6;
    fall = VH + sets.sag * T;
    sets.end = sets.top + total + fall;
    here.style.top = mix(first.s0, first.s1, 0.5) + 'px';
    {
      const t = title,
        w = nest.offsetLeft + nest.offsetWidth;
      sets.name = [t.offsetLeft, t.offsetTop, t.offsetLeft + Math.max(w, t.offsetWidth), t.offsetTop + t.offsetHeight];
      const m = sets.moon,
        away = (x, y) =>
          Math.hypot(Math.max(sets.name[0] - x, x - sets.name[2], 0), Math.max(sets.name[1] - y, y - sets.name[3], 0));
      sets.stars = STARS.map(([x, y], i) => [x * W, y * G0, 'abc'[i % 3], [0.46, 0.58, 0.52][(i * 7) % 3]])
        .filter(([x, y]) => away(x, y) > T * 0.55 && Math.hypot(x - m.x * T, y - G0 + m.y * T) > T * 1.3)
        .filter(([x, y], i, all) => !all.slice(0, i).some(b => Math.hypot(x - b[0], y - b[1]) < T * 1.3));
    }
    // (the arrow only where it lies on nothing but cloth, and the keys only where there is a keyboard, and room)
    {
      more.hidden = false;
      const a = $('.free'),
        top = a.offsetTop + a.offsetHeight,
        left = a.offsetLeft - (tall ? a.offsetWidth / 2 : 0);
      more.hidden =
        more.offsetTop < top + 3 &&
        more.offsetLeft < left + a.offsetWidth + 6 &&
        more.offsetLeft + more.offsetWidth > left - 6;
      hint.hidden = !matchMedia('(hover: hover) and (pointer: fine)').matches;
      hint.hidden ||= W - T * 1.1 - hint.offsetWidth < left + a.offsetWidth + 6;
    }
    {
      let i = Math.round(path.marks.down / DT);
      while (i < path.X.length - 1 && path.X[i] < L + 1) i++;
      path.marks.off = i * DT;
    }
    track.style.setProperty('--len', Math.round(total + fall));
    root.style.setProperty('--fall', Math.round(fall));
    // where the rooms are in the document
    const at = e => {
      const r = e.getBoundingClientRect();
      return { x: r.left, y: r.top + scrollY, w: r.width, h: r.height };
    };
    rooms = $$('.room').map(e => {
      const b = at(e),
        f = e.nextElementSibling,
        s = $('.word', e);
      return {
        el: e,
        kind: e.classList[1] || 'under',
        top: b.y,
        floor: b.y + b.h,
        thick: f?.matches('.floor') ? at(f).h : 0,
        word: s ? at(s) : null
      };
    });
    rooms.forEach((r, i) => {
      r.from = i ? rooms[i - 1].floor + rooms[i - 1].thick * 0.5 : at($('.blanket')).y + (sets.sag + 3.5) * T;
      r.to = r.floor + r.thick * 0.5;
      if (r.kind === 'still-asleep') {
        const a = (r.word.x + r.word.w) / T + 0.6;
        r.hops = tall ? [] : Array.from({ length: 9 }, (_, i) => [a + i * 4.4, a + i * 4.4 + 4.4, 2.1]);
      }
    });
    // (the first stool and the pillow are jumped over)
    {
      const r = rooms.at(-1),
        f = at($('.feet')),
        [a, b] = $$('a', r.el).map(at);
      r.feet = [f.x, f.y, f.w, f.h];
      r.hops = [
        [a.x / T - 0.9, (a.x + a.w) / T + 0.05, 3.5],
        [b.x / T - 0.05, (b.x + b.w) / T + 0.9, 2.5]
      ];
    }
    sets.words = $$('.room .word, .floor .tell, .ledge, .care, .fort, .line')
      .map(at)
      .filter(r => r.x + r.w > tag.offsetLeft - 6)
      .map(r => [r.y, r.y + r.h]);
    {
      const e = $('.leaflet'),
        r = at(e);
      sets.paper = [r.y, r.y + r.h];
      sets.small =
        r.x + r.w - parseFloat(getComputedStyle(e).paddingRight) > tag.offsetLeft - 6 ? [r.y + T, r.y + r.h] : [0, 0];
    }
    // (in the very lowest windows even a headline gets as high as that)
    sets.over = stops.flatMap(s =>
      [s.word, !(tall && s.hoop) && s.fig]
        .filter(e => e && mix(G0, G1, s.sink) + e.offsetTop - (e === stop.run.fig ? T * 0.5 : 0) < sets.tag - 4)
        .map(e => [s.x * T + e.offsetLeft - T * 0.8, s.x * T + e.offsetLeft + e.offsetWidth + T * 0.8])
    );
    // (Oi runs along in front of the words, but behind the bedsheet, the flag and the hoops: there is something to
    // read on them)
    const cover = (s, el, edge) => {
      const a = s.x + el.offsetLeft / T;
      return [a - edge, a + el.offsetWidth / T + edge];
    };
    sets.figures = tall
      ? []
      : [
          cover(stop.again, $('.pennant'), 0.3),
          ...stops
            .filter(s => s.fig)
            .map(s => cover(s, s.fig, 0.4 + (s === stop.run ? 0.75 : (s.fig.offsetWidth * 0.07) / T)))
        ];
    sets.pillow = mumble.el.offsetWidth / 2;
    const l = at(lamp.el);
    sets.lamp = [l.x + l.w * (tall ? 0.24 : 0.76), l.y + l.h * 0.16];
    // (where the sheep run, at breakfast)
    {
      const a = at($('.ledge')),
        c = $$('.system').map(at),
        b = c[0],
        end = rooms.find(r => r.kind === 'shop').floor;
      sets.lanes = c[1].y > b.y + b.h ? [b.y - T * 0.9, c[2].y, c[4].y] : [mix(a.y + a.h, end, 0.3)];
    }
    for (const p of pets) {
      p.el.style.transform = '';
      const b = at(p.el);
      p.x = b.x + b.w / 2;
      p.y = b.y + b.h;
      if (p.seat) p.high = p.seat.el.offsetHeight / T;
    }
    goal();
    for (const f of hung) f.style.transform = '';
    // (as far as the line runs by itself: two sheets)
    sets.reach = hung[2].parentNode.offsetLeft - hung[0].parentNode.offsetLeft;
  }

  /* where the camera is, how far Oi should have run, how far the ground has risen */
  const glide = u => {
    const a = 0.2,
      v = 1 / (1 - a);
    u = clamp(u);
    return u < a ? (v * u * u) / (2 * a) : u > 1 - a ? 1 - (v * (1 - u) * (1 - u)) / (2 * a) : v * (u - a / 2);
  };
  function reel(s) {
    let i = 1;
    while (i < keys.length - 1 && s > keys[i][0]) i++;
    const a = keys[i - 1],
      b = keys[i],
      u = span(a[0], b[0], s),
      k = glide(u),
      even = a[2] === b[2];
    return { cam: mix(a[1], b[1], even ? u : k), tau: mix(a[2], b[2], k), sink: mix(a[3], b[3], ease(u * 1.15)) };
  }

  /* -------------------------------------------------------------------------------------------------------------- Oi
 */
  function Puppet(el) {
    const eyes = $('b', el);
    let q = 0,
      v = 0,
      r = 0,
      wink = 2 + Math.random() * 2,
      ex = 0,
      ey = 0;
    if (eyes) eyes.style.transformOrigin = '50% 34%';
    return {
      el,
      hit(p) {
        v -= p;
      },
      draw(x, y, turn, stretch, dt, lx = 0, ly = 0, size = 1) {
        v += (-q * 520 - v * 22) * dt;
        q = clamp(q + v * dt, -0.45, 0.4);
        turn -= r;
        r += (turn - TAU * Math.round(turn / TAU)) * (1 - Math.exp(-dt * 26));
        const s = clamp(stretch + q, 0.5, 1.5);
        el.style.transform = `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0) rotate(${r.toFixed(3)}rad) scale(${((2 - s) * size).toFixed(3)},${(s * size).toFixed(3)})`;
        if (!eyes) return;
        wink -= dt;
        if (wink < 0) wink = 1.8 + Math.random() * 3.4;
        const k = wink > 0.16 ? 1 : 0.1 + (0.9 * Math.abs(wink - 0.08)) / 0.08;
        ex += (lx - ex) * (1 - Math.exp(-dt * 10));
        ey += (ly - ey) * (1 - Math.exp(-dt * 10));
        eyes.style.transform = `translate(${(ex * 8).toFixed(2)}%,${(ey * 3.2).toFixed(2)}%) scaleY(${k.toFixed(2)})`;
      }
    };
  }
  const oi = Object.assign(Puppet($('.strip > .oi')), {
      tau: 0,
      x: 0,
      y: 0,
      air: 0,
      hop: -1,
      up: 0,
      wait: 0.5,
      count: 0,
      home: 0,
      n: 0,
      sit: 0,
      woke: 0
    }),
    mouse = { x: 0, y: 0, on: false },
    S = { raw: 0, y: 0, last: 0, still: 0, calm: 0, rest: 0, far: 0, front: 0, cam: 0, G: 0, best: 0 };
  addEventListener(
    'pointermove',
    e => {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      mouse.on = e.pointerType !== 'touch';
    },
    { passive: true }
  );
  const look = (x, y) => [clamp((mouse.x - x) / (W * 0.3), -1, 1), clamp((mouse.y - y) / (VH * 0.4), -1, 1)];

  // small things that fly: tingles, fluff
  const bits = [],
    fly = (name, x, y, vx, vy, size, life, o = {}) =>
      bits.length < 160 &&
      bits.push({
        name,
        x,
        y,
        vx,
        vy,
        size,
        life,
        t: 0,
        g: 18,
        r: Math.random() * 6,
        w: (Math.random() - 0.5) * 8,
        ...o
      });
  /* The ! is theirs: with the arrow keys one runs through the page, as fast as Oi would in the game. The browser keeps
     everything else, and these keys only count while the land is there. Space and the arrow up jump for as long as
     somebody is playing: a few seconds after the last step they scroll again, as on any page. */
  const keysDown = new Set(),
    STEP = { ArrowRight: 1, KeyD: 1, ArrowLeft: -1, KeyA: -1 },
    pad = { at: 0, last: -99 };
  const ours = e =>
    live &&
    !showing &&
    !e.defaultPrevented &&
    !(e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) &&
    !e.target.closest?.('.line, dialog, video, input, textarea, select') &&
    scrollY < sets.top + total;
  addEventListener('keydown', e => {
    if (!ours(e)) return;
    const way = STEP[e.code],
      now = performance.now() / 1000;
    if (way) {
      if (way > 0 || scrollY > 0) e.preventDefault();
      if (!keysDown.size) pad.at = scrollY;
      keysDown.add(e.code);
      pad.last = now;
      hint.classList.add('gone');
    } else if (
      e.code === 'KeyW' ||
      ((e.code === 'Space' || e.code === 'ArrowUp') && (keysDown.size || now - pad.last < 3.5))
    ) {
      e.preventDefault();
      pad.last = now;
      if (e.repeat) return;
      if (rest) {
        oi.want = 2;
        oi.wait = 0;
      } else oi.leap = true;
    }
  });
  addEventListener('keyup', e => {
    if (keysDown.delete(e.code)) pad.last = performance.now() / 1000;
  });
  addEventListener('blur', () => keysDown.clear());
  function walk(dt) {
    let way = 0;
    for (const k of keysDown) way += STEP[k];
    if (!way || showing) return;
    if (Math.abs(pad.at - scrollY) > 4) pad.at = scrollY;
    const s = pad.at - sets.top;
    if (s >= total && way > 0) return keysDown.clear();
    const e = VH * 0.004,
      pace = Math.abs(reel(s + way * e).tau - reel(s).tau) / e,
      v = pace > 1e-6 ? Math.min(1 / pace, VH * 0.8) : VH * 0.8;
    pad.at = clamp(pad.at + way * v * dt, 0, sets.top + total);
    scrollTo({ top: pad.at, behavior: 'instant' });
  }
  function flights(dt) {
    for (let i = bits.length - 1; i >= 0; i--) {
      const b = bits[i];
      b.t += dt;
      if (b.t > b.life) {
        bits.splice(i, 1);
        continue;
      }
      if (b.to) {
        const u = ease(b.t / b.life);
        b.x = mix(b.x0, b.to[0], u);
        b.y = mix(b.y0, b.to[1], u) - Math.sin(u * Math.PI) * b.arc;
      } else {
        b.vy += b.g * T * dt;
        b.x += b.vx * dt;
        b.y += b.vy * dt;
      }
      b.r += b.w * dt;
    }
  }

  // the stitches in the sky; the tag on the first stool; the keys
  let rest = true,
    hovering = null;
  const rings = { k: 0, tall: null },
    ticket_ = { el: $('.tag', doors), a: 0, v: 0 },
    hint = $('.hint');
  // "Do not wake." Whoever pokes the sleeper gets an answer, and it gets later every time. Anywhere else it is Oi who
  // jumps
  const poke = { el: $('.mumble').cloneNode(), k: 0, v: 0, left: 0, shake: 0, n: 0 },
    LATER = ['five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'],
    asleep = e => {
      const [x, y, w] = sets.face || [0, 0, 1],
        u = (e.clientX - x) / w,
        v = (e.clientY - y) / w;
      return live && u > 0.665 && u < 0.985 && v > 0.03 && v < 0.3 && e.clientY < S.G - T && scrollY < sets.end - fall;
    };
  poke.el.setAttribute('aria-hidden', 'true');
  poke.el.style.transform = 'translate3d(9999px,0,0)';
  stage.append(poke.el);
  stage.addEventListener('click', e => {
    if (!live || e.target.closest('a, video, .tell')) return;
    if (!asleep(e)) {
      oi.want = 2.3;
      oi.wait = 0;
      return;
    }
    poke.shake = 1;
    if (S.y > last.s0 - VH * 0.06) mumble.v += 3;
    else {
      poke.el.textContent = poke.n < LATER.length ? LATER[poke.n] + ' more minutes' : 'all day';
      poke.n++;
      poke.at = S.y;
      poke.left = 2.2;
      poke.v += 2;
    }
  });
  stage.addEventListener(
    'pointermove',
    e => {
      const on = e.pointerType === 'mouse' && asleep(e);
      if (on !== poke.over) {
        poke.over = on;
        stage.style.cursor = on ? 'pointer' : '';
      }
    },
    { passive: true }
  );
  function land(seat, x, y, force) {
    oi.hit(force * 5.2);
    if (seat === seats[0]) ticket_.v += (ticket_.a < 0 ? -1 : 1) * force * 3.4;
    const X = (x - S.cam) * T,
      Y = S.G - y * T;
    if (seat) {
      seat.t = 0;
      if (force > 1)
        for (let i = 0; i < 3; i++)
          fly(
            'tingle',
            X + (Math.random() - 0.5) * T,
            Y,
            (Math.random() - 0.5) * T * 5,
            -T * (7 + Math.random() * 3),
            0.42,
            0.9
          );
    } else
      for (const d of [-1, 1])
        fly('puff', X + d * T * 0.2, Y - T * 0.08, d * T * (1 + Math.random()), -T * 0.5, 0.42, 0.35, {
          g: 0,
          w: 0,
          r: 0,
          a: 0.5
        });
  }
  function step(dt, t) {
    const y = clamp(S.raw - sets.top, 0, total + fall);
    S.still = Math.abs(y - S.last) > 0.5 ? 0 : S.still + dt;
    S.last = y;
    S.y += (y - S.y) * (1 - Math.exp(-dt * 15));
    if (Math.abs(y - S.y) < 0.3 || S.raw >= sets.end) S.y = y;
    S.far = Math.max(S.far, S.y);
    const k = reel(S.y),
      home = S.y < VH * 0.06;
    S.cam = k.cam;
    S.G = mix(G0, G1, k.sink);
    let aim = k.tau;
    // in the first view Oi hops from stool to stool; after that the scroll leads, and Oi finishes every jump by itself
    // Oi sits in the name of the game, looks down, and is gone
    const first_ = oi.tau < path.marks.play;
    if (first_ && (S.y > 2 || hovering || oi.want || (oi.sit += dt) > 1.3)) {
      oi.off = true;
      oi.want = 0;
    }
    if (hovering) oi.home = seats.indexOf(hovering);
    else if (home && oi.count > 6) {
      oi.count = 0;
      oi.home = 1 - oi.home;
    }
    if (S.y < VH * 0.3) aim = Math.max(aim, path.marks[['play', 'down'][oi.home]]);
    if (first_) aim = oi.off ? path.marks.play : 0;
    if (S.still > 0.14 && path.A[Math.round(aim / DT)]) {
      let i = Math.round(aim / DT);
      while (path.A[i] && i < path.A.length - 1) i++;
      aim = i * DT;
    }
    const d = aim - oi.tau,
      go = Math.min(Math.abs(d), Math.max(dt, Math.abs(d) * (1 - Math.exp(-dt * 10)))),
      was = oi.tau;
    if (first_) oi.tau = Math.min(aim, oi.tau + dt * (S.y > VH * 0.1 ? 2.5 : 1));
    else if (oi.hop < 0 || !home) oi.tau += Math.sign(d) * go;
    if (was < path.marks.slam && oi.tau >= path.marks.slam) {
      thump(3.4);
      oi.hit(3);
    }
    rest = Math.abs(aim - oi.tau) < 1e-4;
    const [px, py, pr, pq, pa] = path.at(oi.tau),
      on =
        py > 0.3 && py < 4 && px < seats[1].x + 2.5
          ? seats.find(s => Math.abs(s.x - px) < s.w * 0.42 && pa === 0)
          : null;
    if (oi.air && !pa) land(on, px, py, oi.n ? 0.9 : 1.5);
    oi.air = pa;
    // standing still is not something Oi can do for long
    let hop = 0;
    if (rest && !first_) {
      if (oi.hop < 0) {
        oi.wait -= dt;
        if (oi.wait < 0) {
          oi.hop = 0;
          oi.up = oi.want || (home ? (oi.count % 3 === 2 || hovering ? 1.5 : 0.7) : 0.5);
          oi.want = 0;
          oi.long = 2 * Math.sqrt((2 * oi.up) / GRAV) * (home ? 1.15 : 1);
          oi.n++;
        }
      } else {
        oi.hop += dt;
        const u = oi.hop / oi.long;
        if (u >= 1) {
          oi.hop = -1;
          oi.count++;
          land(on, px, py, home ? 0.55 + oi.up * 0.6 : 0.5);
          oi.wait = oi.want
            ? 0
            : home
              ? hovering
                ? 0.04
                : oi.count % 3 === 0
                  ? 1.1
                  : 0.12
              : oi.n % 2
                ? 0.05
                : 2.6 + Math.random() * 2;
        } else hop = oi.up * 4 * u * (1 - u);
      }
    } else oi.hop = -1;
    // (a jump of their own, on the way)
    if (oi.leap) {
      oi.leap = false;
      if (!rest && !pa && !(oi.free >= 0)) oi.free = 0;
    }
    if (oi.free >= 0) {
      oi.free += dt;
      const u = oi.free / 0.52;
      if (u >= 1 || pa || rest) {
        oi.free = -1;
        if (!pa) land(on, px, py, 0.9);
      } else hop = 1.4 * 4 * u * (1 - u);
    }
    ticket_.v += (-ticket_.a * 60 - ticket_.v * 3.1) * dt;
    ticket_.a = clamp(ticket_.a + ticket_.v * dt, -0.7, 0.7);
    if (S.cam < L) ticket_.el.style.transform = `rotate(${(ticket_.a + Math.sin(t * 1.6) * 0.035).toFixed(4)}rad)`;
    for (const s of seats) {
      s.t += dt;
      s.on = s === on && !hop;
      pose(s, s.on ? (s.t < 0.1 ? 'flat' : 'slack') : s.t < 0.07 ? 'flat' : s.t < 0.13 ? 'slack' : '');
    }
    const sink = on ? (on.pose === 'flat' ? on.top[2] : on.pose === 'slack' ? on.top[1] : on.top[0]) - on.top[1] : 0;
    oi.x = px;
    oi.y = py + hop + (hop ? 0 : sink);
    oi.el.classList.toggle('behind', sets.figures.some(([a, z]) => px > a && px < z));
    const ox = (px - S.cam) * T,
      oy = S.G - oi.y * T,
      [lx, ly] = first_
        ? oi.off || oi.sit > 0.75
          ? [-0.75, 1.2]
          : [Math.sin(oi.sit * 9) * 0.9, -0.3]
        : mouse.on
          ? look(ox, oy - T * 0.9)
          : rest
            ? [Math.sin(t * 0.7) * 0.7, -0.2]
            : [clamp(Math.sign(d), -1, 1), 0];
    if (first_ && !oi.off && oi.sit > 1.02 && !oi.ready) {
      oi.ready = true;
      oi.hit(2.2);
    }
    if (oi.off !== oi.was) {
      oi.was = oi.off;
      $('.home').classList.toggle('full', !oi.off);
    }
    oi.draw(
      ox,
      oy - G0 - (first_ && !oi.off ? S.y * 1.05 : 0),
      rest ? (hop ? 0.05 : 0) : pr,
      rest ? 1 + (hop ? Math.abs(oi.hop / oi.long - 0.5) * 0.12 : 0) : pq,
      dt,
      lx,
      ly
    );
    if (!first_) oi.woke = Math.min(1, oi.woke + dt / 0.85);
    S.best = Math.max(S.best, oi.tau);
    S.front += (Math.max(sunrise(px), S.front) - S.front) * (1 - Math.exp(-dt * 9));
  }
  // the land is awake as far as Oi has come, and at least to the end of the first stool
  const sunrise = x => Math.max(seats[0].x + seats[0].w / 2 + 0.5, S.best > path.marks.play + 0.05 ? x + 0.4 : 0);
  const pose = (s, p) => {
    if (p === s.pose) return;
    s.el.classList.remove('slack', 'flat');
    if (p) s.el.classList.add(p);
    s.pose = p;
  };
  seats.forEach(s => {
    const on = () => {
        hovering = s;
        oi.wait = Math.min(oi.wait, 0.05);
      },
      off = () => {
        if (hovering === s) hovering = null;
      };
    for (const e of ['pointerenter', 'focus']) s.el.addEventListener(e, on);
    for (const e of ['pointerleave', 'blur']) s.el.addEventListener(e, off);
  });
  more.addEventListener('click', e => {
    if (live && plain(e)) {
      e.preventDefault();
      here.scrollIntoView({ behavior: 'smooth' });
    }
  });
  // (only for somebody who walks through the page with the keyboard: a finger puts the focus there, too, and wants to
  // go where the link leads)
  for (const e of [doors, more])
    e.addEventListener('focusin', ({ target }) => {
      if (target.matches(':focus-visible'))
        requestAnimationFrame(() => {
          if (scrollY > VH * 0.3) scrollTo({ top: 0, behavior: 'instant' });
        });
    });
  ticket.addEventListener('focusin', () =>
    requestAnimationFrame(() => {
      const r = ticket.getBoundingClientRect();
      if (live && !showing && (r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight))
        scrollTo({ top: sets.top + mix(stop.run.s0, stop.run.s1, 0.5), behavior: 'instant' });
    })
  );

  /* ------------------------------------------------------------------------------------------------------- the words
     What is not in the window waits far to the right of it (and not hidden: somebody may be listening to this page). */
  const thump = f => {
      const s = stop.bold;
      s.kv += f * (1 - clamp(s.k * 4));
    },
    away = 'translate3d(9999px,0,0)',
    move = (el, x, y) => {
      el.style.transform = `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0)`;
    },
    show = (el, on) => {
      if (el.on_ !== on) {
        el.on_ = on;
        if (!on) el.style.transform = away;
      }
      return on;
    };
  let cut = '',
    camWas = 0,
    moved = false,
    golden = null;
  function place(dt, t, b, open) {
    // what comes next is fetched two stops ahead
    const speed = clamp((S.cam - camWas) / Math.max(dt, 0.008), -40, 40);
    camWas = S.cam;
    if (moved)
      for (const s of stops)
        if (!s.near && s.x < S.cam + L * 3.4) {
          s.near = true;
          $$('img', s.el).forEach(i => {
            i.loading = 'eager';
          });
          if (s.fig) seen(s.fig);
          if (s === stop.again) golden();
        }
    // under the blanket the land ends at a line nobody sees; the words on it end there, too
    const under = rooms[0].from - S.raw,
      c = open && under < VH ? `inset(0 0 ${Math.ceil(VH - Math.max(0, under))}px 0)` : '';
    if (c !== cut) stage.style.clipPath = cut = c;
    const dy = S.G - G0 - b * 0.02 * T,
      near = open && S.cam < L + 1;
    if (show(title, open && S.y < VH * 0.7)) title.style.transform = `translate3d(0,${(-S.y * 1.05).toFixed(1)}px,0)`;
    if (show(doors, near)) move(doors, -S.cam * T, dy);
    if (show(yard, near)) move(yard, -S.cam * T, dy);
    if (show(more, open && S.y < VH * 0.3)) {
      move(more, 0, S.y * 0.25);
      more.style.opacity = 1 - ease(S.y / (VH * 0.25));
    }
    if (!open) show($('.strip > .oi'), false);
    else $('.strip > .oi').on_ = true;
    if (!hint.hidden) {
      const on = oi.woke > 0.25;
      if (on !== hint.on_) {
        hint.on_ = on;
        hint.classList.toggle('in', on);
      }
    }
    if (Math.abs(S.y - poke.at) > VH * 0.15) poke.left = 0;
    poke.left -= dt;
    poke.shake *= Math.exp(-dt * 5);
    poke.v += (((poke.left > 0 && open ? 1 : 0) - poke.k) * 130 - poke.v * 13) * dt;
    poke.k = Math.max(0, poke.k + poke.v * dt);
    if (show(poke.el, poke.k > 0.004 && sets.mouth))
      poke.el.style.transform = `translate3d(${sets.mouth[0].toFixed(1)}px,${sets.mouth[1].toFixed(1)}px,0) rotate(${(-4 + Math.sin(t * 1.3) * 1.2).toFixed(2)}deg) scale(${poke.k.toFixed(3)})`;
    for (const s of stops) {
      if (!show(s.el, open && s.x - 4 < S.cam + L && s.end > S.cam - 1)) continue;
      move(s.el, (s.x - S.cam) * T, dy);
      const there = oi.tau >= path.marks[s.kind] - 1e-3;
      if (there && !s.there && s !== stop.bold && s.word) s.kv -= 1.6;
      s.there = there;
      s.kv += (-s.k * 260 - s.kv * 13) * dt;
      s.k = clamp(s.k + s.kv * dt, -0.3, 0.3);
      let m = '';
      if (s === stop.lean) {
        s.lean += ((oi.tau > path.marks.lean - 0.75 ? -12.5 : 0) - s.lean) * (1 - Math.exp(-dt * 9));
        m = `skewX(${(s.lean + Math.sin(t * 1.9) * 0.7).toFixed(2)}deg) `;
      }
      if (s === stop.line) {
        const p = clamp((Math.max(S.front, S.cam - 1) - 0.4 - s.from) / (s.to - s.from));
        if (p !== s.p) {
          s.p = p;
          s.cord.style.transform = `scaleX(${Math.max(0.0001, p).toFixed(4)})`;
          s.word.style.clipPath =
            p < 1
              ? `inset(-20% ${(100 - clamp((p * (s.to - s.from) - 0.7) / (s.w - 0.62)) * 100).toFixed(1)}% -20% -5%)`
              : '';
        }
      }
      if (s === last && sets.mouth) {
        const [mx, my] = sets.mouth,
          want = there && S.y > last.s0 - VH * 0.06 ? 1 : 0;
        mumble.v += ((want - mumble.k) * 120 - mumble.v * 13) * dt;
        mumble.k = Math.max(0, mumble.k + mumble.v * dt);
        mumble.el.style.transform = `translate3d(${(mx - (s.x - S.cam) * T).toFixed(1)}px,${(my - G0 - dy).toFixed(1)}px,0) rotate(${(-4 + Math.sin(t * 1.3) * 1.2).toFixed(2)}deg) scale(${mumble.k.toFixed(3)})`;
      }
      // (it hangs on a string there)
      if (tall && s.hoop) {
        s.turnV += (-s.turn * 34 - s.turnV * 3.4 - speed * 1.6) * dt;
        s.turn = clamp(s.turn + s.turnV * dt, -8, 8);
        s.hoop.style.transform = `rotate(${(s.turn + Math.sin(t * 1.1 + s.x) * 0.7).toFixed(3)}deg)`;
      }
      const on = Math.abs(s.k) > 0.0004 || Math.abs(s.kv) > 0.004;
      if (on || m || s.moving) {
        s.moving = on;
        const [a, c] = s === stop.bold ? [0.9, 1.5] : [-0.5, 1];
        s.word.style.transform = `${m}scale(${(1 + s.k * a).toFixed(4)},${(1 + s.k * c).toFixed(4)})`;
      }
    }
  }

  /* ---------------------------------------------------------------------------------------- the crowd and the number
     The crowd is the run so far, again and again, by the clock. Nothing is stored; where each of them is follows from
     the time. There is room for one every sixteenth of a second; how many of 32 places are taken grows with the way
     somebody has come, and they are always spread evenly. */
  const GAP = 0.06,
    GROW = [1, 2, 3, 5, 8, 13, 20, 28],
    rank = k => {
      const v = Math.sin(k * 12.9898) * 43758.5453;
      return v - Math.floor(v);
    },
    order = k => {
      let i = ((k % 32) + 32) % 32,
        v = 0;
      for (let b = 16; b; b >>= 1, i >>= 1) if (i & 1) v += b;
      return v;
    };
  let stayed = 0,
    busy = 0;
  const many = () => {
    const f = S.far,
      { s0, s1 } = stop.again;
    if (f < s0 - 2) return 0;
    const u = Math.max(span(s0, s1, f), stayed / 8) * 7,
      i = Math.min(6, Math.floor(u)),
      n = mix(GROW[i], GROW[i + 1], ease((Math.min(u, 7) - i) * 3 - 2));
    return f < s1
      ? n
      : f < stop.line.s0
        ? mix(n, 9, span(s1, stop.line.s0, f))
        : f < stop.body.s0
          ? mix(9, 17, span(stop.line.s0, stop.body.s0, f))
          : 24;
  };
  const copy = (x, y, turn, q, alpha, k) => {
    const w = 0.8 * T,
      h = (w * 216) / 124,
      m = q * (0.93 + 0.12 * rank(k + 7));
    world.bit('reflex', x, y - Math.cos(turn) * h * m * 0.47, w * (2 - m), h * m, turn, alpha);
  };
  function crowd(t, dt) {
    if (S.y > stop.again.s0 - 2 && S.y < stop.again.s1) stayed += dt;
    const D = many();
    if (!D) return;
    const X = path.X,
      end = oi.tau,
      find = x => {
        let a = 0,
          b = X.length - 1;
        while (a < b) {
          const m = (a + b) >> 1;
          if (X[m] < x) a = m + 1;
          else b = m;
        }
        return a * DT;
      },
      from = Math.max(0, find(S.cam - 1.5) - 0.6),
      to = Math.min(end, find(S.cam + L + 1) + 0.6),
      slam = path.marks.slam;
    let come = 0;
    for (let k = Math.ceil((t - to) / GAP), z = Math.floor((t - from) / GAP); k <= z; k++) {
      const r = order(k);
      if (r >= D) continue;
      const a = t - k * GAP,
        [x, y, turn, q] = path.at(a);
      if (a > end - dt && a <= end + dt) come++;
      if (a >= slam && a < slam + dt) thump(0.35);
      copy((x - S.cam) * T, S.G - y * T, turn, q, 0.94 * clamp(D - r) * clamp(a * 4) * clamp((end - a) * 14), k);
    }
    busy -= dt;
    if (come && rest && busy < 0) {
      busy = 0.09;
      const x0 = (oi.x - S.cam) * T,
        y0 = S.G - (oi.y + 0.8) * T;
      fly('tingle', x0, y0, 0, 0, 0.5, 0.9, {
        x0,
        y0,
        to: [number.x + number.wide / 2, number.y - number.cap / 2],
        arc: T * (1 + Math.random() * 2)
      });
    }
    const n = Math.min(40, Math.round((D * 40) / 28));
    if (S.y < stop.line.s0 && n !== pennant.n) {
      pennant.n = n;
      pennant.textContent = n === 1 ? '1 Reflex' : n + ' Reflexes';
    }
  }
  /* The number. How large it is follows from how far somebody has come, in powers of ten: at every move it is exactly
     the price of that move. It goes up by itself as well, as in the game, but not as far as the next price; and it
     never goes down. */
  const SIZES = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx'],
    number = { e: -1, x: 0, y: 0, cap: 0, wide: 0, on: 0, puff: 0, v: 0, size: 0, text: '' },
    tally = $('.tally');
  const amount = e => {
    if (e < 3) return '' + Math.floor(Math.pow(10, e) + 1e-6);
    const k = Math.min(7, Math.floor(e / 3 + 1e-9)),
      m = Math.round(Math.pow(10, e - 3 * k) * 1e6) / 1e6;
    return (m < 9.995 ? m.toFixed(2) : m < 99.95 ? m.toFixed(1) : '' + Math.floor(m)) + ' ' + SIZES[k];
  };
  function count(dt) {
    const w = sets.worth;
    let i = 0;
    while (i < w.length && S.far >= w[i][0] - 2) i++;
    if (!i) return;
    const a = w[i - 1],
      b = w[i],
      to = b ? mix(a[1], b[1], span(a[0], b[0], S.far)) : a[1],
      most = b ? b[1] - 0.05 : a[1] + 0.009;
    if (number.e < 0) {
      number.e = 0;
      tally.hidden = false;
      goal();
    }
    if (number.e < to) number.e = Math.min(to, number.e + Math.max(dt * 2, (to - number.e) * (1 - Math.exp(-dt * 10))));
    else if (number.e < most) number.e = Math.min(most, number.e + dt * (b ? 0.02 : 0.0007));
    const text = amount(number.e);
    if (text !== number.text) {
      number.text = text;
      $('b', tally).textContent = text;
      const size = Math.floor(number.e / 3 + 1e-9);
      if (size > number.size) number.v += 3.2;
      number.size = size;
    }
  }
  // it stands at the upper left, and in the great scene in the middle of the sky. Every figure is a picture
  function figures(t) {
    const way = c => (c === ' ' ? 39 : FIGURES[c][6]),
      { body } = stop,
      want = number.e >= 0 && S.y > stop.again.s0 - VH * 0.12 && S.y < body.s1 + VH * 0.16 ? 1 : 0;
    number.on += (want - number.on) * 0.14;
    number.v += (-number.puff * 180 - number.v * 13) / 60;
    number.puff += number.v / 60;
    if (!world.tex.figures || number.on < 0.01) return;
    const N = sets.sum,
      u = ease(span(body.s0 - VH * 0.3, body.s0 + VH * 0.04, S.y)),
      cap = mix(N.small, N.big, u) * (1 + number.puff),
      k = cap / 122;
    let wide = 0;
    for (const c of number.text) wide += way(c);
    number.wide += (wide * k - number.wide) * (Math.abs(wide * k - number.wide) > T ? 1 : 0.12);
    const x = N.corner ? N.left : mix(N.left, N.x - number.wide / 2, u),
      y = (N.corner ? N.line : mix(N.line, N.y, u)) + cap * number.puff * 0.4 - (1 - number.on) * (cap * 1.6 + N.y * u);
    Object.assign(number, { x, y, cap });
    if (!tall) {
      world.bit('tingle', x - cap * 0.62, y - cap * 0.5, cap * 1.12, cap * 1.1, Math.sin(t * 1.1) * 0.12, number.on);
      world.flush();
    }
    let at = x;
    for (const c of number.text) {
      if (c !== ' ') world.figure(c, at, y, k, number.on);
      at += way(c) * k;
    }
    world.flush(undefined, world.tex.figures);
  }
  /* What else belongs to the number: the measuring tape at the lower edge, the names of the places, and what the moves
     cost */
  const lies = { k: 0, v: 0 },
    marks = $$('b', inches).map(el => ({ el, at: +el.style.getPropertyValue('--at'), past: false }));
  function around(dt, open) {
    const y = S.y,
      now = stops.findLast(s => y > s.s0 - VH * 0.3),
      want = open && number.e >= 0 && now?.room && y < stop.body.s1 + VH * 0.16 ? 1 : 0;
    lies.v += ((want - lies.k) * 120 - lies.v * 19) * dt;
    lies.k = clamp(lies.k + lies.v * dt, 0, 1.06);
    if (show(inches, lies.k > 0.004)) {
      inches.style.transform = `translate3d(0,${((1 - lies.k) * 100).toFixed(2)}%,0)`;
      inches.firstElementChild.style.transform = `translate3d(${(W / 2 - number.e * sets.inch).toFixed(1)}px,0,0)`;
      for (const m of marks)
        if (m.past !== number.e >= m.at - 0.004) {
          m.past = !m.past;
          m.el.classList.toggle('past', m.past);
        }
    }
    // the names pop up where Oi is: one at every move, all of them in the great scene
    const { body } = stop,
      scene = open && y > body.s0 - VH * 0.04 && y < body.s1 + VH * 0.12,
      single = tall || sets.sum.corner,
      [fx, fy, fw] = sets.face || [0, 0, 1],
      front = (oi.x - S.cam) * T + T * 0.5;
    names.forEach((n, i) => {
      const m = stops[i + 3],
        x = fx + n.x * fw,
        y_ = fy + n.y * fw,
        thread = n.threads[+scene],
        free =
          y_ - thread - n.high > (scene ? 4 : m.low) &&
          (y_ - thread - n.high > number.y + number.cap * 0.2 ||
            x - n.half > number.x + number.wide + 10 ||
            !number.cap);
      n.on =
        free &&
        (scene
          ? x < front && x > 0 && (!single || !names[i + 1] || fx + names[i + 1].x * fw >= front)
          : open && i < 4 && m.there && y > m.s0 - VH * 0.05 && y < m.s1 + VH * 0.16);
      n.v += (((n.on ? 1 : 0) - n.k) * 210 - n.v * 17) * dt;
      n.k = Math.max(0, n.k + n.v * dt);
      n.under = false;
      if (!show(n.el, n.k > 0.01)) return;
      if (n.thread !== thread && n.on) n.el.style.setProperty('--thread', (n.thread = thread).toFixed(1) + 'px');
      // (the label stays in the window, the thread shows the place)
      n.el.style.transform = `translate3d(${x.toFixed(1)}px,${y_.toFixed(1)}px,0) translate(-50%,-100%) scale(${n.k.toFixed(3)})`;
      const dx = clamp(x + n.side * n.half, n.half, W - n.half) - x;
      n.under = n.on && y_ - thread - n.high < sets.tag && x + dx + n.half > tag.offsetLeft;
      if (Math.abs(dx - n.dx) > 0.4) n.sign.style.transform = `translateX(${(n.dx = dx).toFixed(1)}px)`;
    });
    for (const s of stops)
      if (s.cost) {
        const can = !!s.there && number.e >= Math.log10(s.price) - 0.003;
        if (can !== s.can) {
          s.can = can;
          s.cost.classList.toggle('can', can);
          if (can)
            s.cost.animate([{ transform: 'scale(1.5) rotate(-9deg)' }, { transform: 'none' }], {
              duration: 520,
              easing: 'cubic-bezier(.3, 1.9, .5, 1)'
            });
        }
      }
  }
  /* In the first view it is told in small what this game is about: once per breath somebody golden comes out of the
     place where Oi was, does what Oi has done, and goes on */
  const followers = [];
  let breaths = 0;
  function guests(t) {
    const n = Math.floor(t / BREATH + 0.5);
    if (n !== breaths) {
      breaths = n;
      oi.seen = oi.woke < 1 ? 0 : (oi.seen || 0) + 1;
      if (oi.seen > 1 && S.y < 4 && followers.length < 3) followers.push(t);
    }
    for (let i = followers.length - 1; i >= 0; i--) {
      const a = t - followers[i] - 0.4,
        [x, y, turn, q] = path.at(Math.max(0, a));
      if (a > path.marks.off || S.cam > L) {
        followers.splice(i, 1);
        continue;
      }
      copy(
        (x - S.cam) * T,
        S.G - (y + (y > 0.3 && y < 4 ? 0.1 : 0)) * T - (a < 0 ? S.y * 1.05 : 0),
        turn,
        a < 0 ? 1 + 0.14 * Math.sin(clamp((a + 0.4) / 0.4) * Math.PI * 3) * -a : q,
        clamp((a + 0.4) * 6),
        3
      );
    }
  }
  // in the rooms further down they simply run through, from left to right. hops: from where to where they jump, and how
  // high
  function mob(y, t, D, hops) {
    const n = Math.ceil((L + 6) / RUN / GAP);
    for (let k = Math.ceil(t / GAP) - n, z = t / GAP; k < z; k++) {
      if (rank(k) > D) continue;
      const x = (t - k * GAP) * RUN - 2,
        h = hops.find(h => x >= h[0] && x < h[1]),
        v = h ? (x - h[0]) / (h[1] - h[0]) : 0,
        up = h ? 4 * h[2] * v * (1 - v) : 0.13 * Math.abs(Math.sin(x * 2.5));
      copy(x * T, y - up * T + T * 0.04, h ? mix(0.3, -0.16, v) : 0.15, h ? 1 + Math.abs(v - 0.5) * 0.2 : 1, 0.96, k);
    }
  }

  /* ----------------------------------------------------------------------------------------------------- the picture
 */
  const CLOUDS = [
    ['cloud_a', -2.2, 10.9, 5.2, 0.05],
    ['cloud_b', 4.7, 9.3, 4.2, 0.035],
    ['cloud_d', 9.4, 9.35, 4.6, 0.06]
  ];
  // (off: none of them in front of this)
  const clouds = (list, t, y, shift, tint, alpha = 0.62, off = []) => {
    for (const [n, x, h, w, v] of list) {
      const c = SHEET[n],
        full = W + 12 * T,
        X = (((((L / 2 + x - shift) * T + t * v * T) % full) + full) % full) - 6 * T,
        Y = y - h * T,
        a = (w * T) / 2,
        z = (a * c[3]) / c[2],
        k = off.reduce(
          (k, b) =>
            Math.min(
              k,
              clamp(
                Math.hypot(Math.max(b[0] - X - a, X - a - b[2], 0), Math.max(b[1] - Y - z, Y - z - b[3], 0)) / T / 1.4
              )
            ),
          1
        );
      world.bit(n, X, Y, a * 2, z * 2, 0, alpha * k);
    }
    world.flush(tint);
  };
  // a hand of the moon: which share of a round, middle and radius of the moon
  const HANDS = { hour: [0.227, 0.723, 0.209], minute: [0.177, 1.078, 0.316] },
    hand = (n, part, x, y, r) => {
      const [w, h, up] = HANDS[n],
        a = part * TAU;
      world.bit(n, x + Math.sin(a) * up * r, y - Math.cos(a) * up * r, w * r, h * r, a);
    };
  const STARS = [
    [0.455, 0.12],
    [0.525, 0.3],
    [0.585, 0.06],
    [0.635, 0.22],
    [0.695, 0.09],
    [0.74, 0.36],
    [0.775, 0.05],
    [0.925, 0.09],
    [0.965, 0.33],
    [0.555, 0.47],
    [0.42, 0.4],
    [0.07, 0.045],
    [0.95, 0.03],
    [0.06, 0.46],
    [0.31, 0.5],
    [0.44, 0.41],
    [0.62, 0.37],
    [0.16, 0.37]
  ];
  // the sleeper and what comes out of their mouth: left edge, lower edge, width, all in pixels. Says where the mouth is
  function sleeper(x, y, w, t, b, wake, day) {
    const h = w * 0.3125;
    y -= h;
    world.land('giant', { x, y, w, h, breath: b, wake, ...grade('giant', day) });
    for (let i = 0; i < 6; i++) {
      const u = t / BREATH - 0.25 + i * 0.5,
        a = (((u % 3) + 3) % 3) / 3,
        z = w * mix(0.012, 0.036, a);
      world.bit(
        'zed',
        x + w * (0.672 - (a * 0.9 + Math.sin(a * 8 + i) * 0.07) * 0.1),
        y + h * 0.2 - a * w * 0.17,
        z,
        z,
        -0.16 * Math.sin(a * 9 + i * 2),
        clamp(a * 9) * clamp((1 - a) * 2.2) * 0.92 * (1 - 0.9 * clamp(poke.k) * clamp(1.6 - a * 3))
      );
    }
    world.flush(day > 0.9 ? [0.6, 0.52, 0.86] : undefined);
    return [x + w * 0.672, y + h * 0.2];
  }
  const ROWS = [
      ['far', 0.006, 0],
      ['mid', 0.009, 2],
      ['near', 0.011, 4]
    ],
    row = (n, x, y, w, t, wake, day, o = ROWS.find(r => r[0] === n)) =>
      world.land(n, {
        tile: true,
        x,
        y: y - w / 4,
        w,
        h: w / 4,
        breath: Math.sin((t * TAU) / BREATH - o[2] * 0.12),
        swell: o[1],
        phase: o[2],
        wake,
        deep: 0.35,
        ...grade(n, day)
      });

  function outside(t, b, dt) {
    // evening, then night; and in the great scene the morning comes with Oi: everything to the left of them is awake
    const G = S.G,
      cam = S.cam,
      rise = G0 - G,
      { body } = stop,
      crossed = span(body.s0, body.s1, S.y),
      day = ease(span(0.12, 1, crossed)),
      night = ease(span(stop.again.s1, stop.line.s0, S.y)) * (1 - ease(span(0, 0.62, crossed)));
    dark = blend([1, 1, 1], [0.52, 0.6, 0.88], night);
    const front = (S.dawn =
        S.best < path.marks.dawn ? -1 : S.best >= path.marks.body ? 2 : (path.at(S.best)[0] - body.cam + 0.2) / L),
      woken = (soft, rough) => [front, soft, rough, 0],
      awake = { near: woken(0.05, 0.05), mid: woken(0.06, 0.05), far: woken(0.07, 0.05), giant: woken(0.045, 0.07) };
    // (the sleeper, and how high the moon is)
    const at = sets.poses.findIndex(p => cam <= p[1]),
      i = at < 0 ? sets.poses.length - 1 : at,
      to = sets.poses[i],
      was = sets.poses[Math.max(0, i - 1)],
      turn = ease(span(was[1], to[0], cam));
    const m = sets.moon,
      mx = (m.x - cam * 0.012) * T,
      my = G0 - (m.y + mix(was[2].lift || 0, to[2].lift || 0, turn)) * T - rise * 0.15,
      up = S.y * 1.05,
      name = [sets.name[0], sets.name[1] - up, sets.name[2], sets.name[3] - up],
      wide = rings.tall ? 13.1 * (m.x > L / 2 ? -1 : 1) : 30.7;
    world.sky({
      rings: [mx, my, wide * T, rings.k * mix(1, 0.34, day)],
      part: rings.tall ? [0.3667, 0.5556, 1.2, T * 2.2] : [0.5286, 0.3478, 0.5476, T * 2.2],
      quiet: name,
      dim: 1 - 0.5 * rings.k,
      ...between(between(DUSK, GOLD, day), NIGHT, night),
      moon: [mx, my, T * 1.5, 0.8],
      moonCol: blend([1, 0.86, 0.66], [0.6, 0.68, 1], night),
      stars: (1 - day) * (1 + night * 0.6),
      clock: t,
      horizon: 1 - G0 / H + 0.16 + (rise * 0.6) / H
    });
    world.bit('moon', mx, my, m.r * T * 2.64, m.r * T * 2.64);
    hand('hour', mix(4.2, 6.95, S.far / total) / 12, mx, my, m.r * T);
    hand('minute', mix(4.2, 6.95, S.far / total) % 1, mx, my, m.r * T);
    if (S.y < VH)
      for (const [x, y, n, size] of sets.stars)
        world.bit(
          'star_' + n,
          x,
          y - S.y * 0.12,
          size * T,
          size * T,
          0,
          rings.k * (1 - S.y / VH) * (0.82 + 0.18 * Math.sin(t * 1.3 + x))
        );
    world.flush();
    clouds(
      CLOUDS,
      t,
      G0 - rise * 0.3,
      cam * 0.03,
      blend(blend([0.86, 0.62, 0.74], [1, 0.84, 0.76], day), [0.4, 0.4, 0.68], night),
      0.62,
      [name, [mx, my, mx, my]]
    );
    // the sleeper: see sets.poses
    // (beside the words, if it would lie on them)
    const gw = was[2].w * Math.pow(to[2].w / was[2].w, turn),
      gx = mix(was[2].x, to[2].x, turn),
      gy = mix(was[2].y, to[2].y, turn),
      [ox, oy] = sleeper(
        gx * T + Math.sin(t * 44) * poke.shake * T * 0.04,
        G - gy * T,
        gw * T,
        t,
        b,
        awake.giant,
        day * 0.55
      );
    sets.face = [gx * T, G - gy * T - gw * T * 0.3125, gw * T];
    // (where the pillow hangs: to the left of the mouth)
    const half = sets.pillow,
      my_ = oy - gw * T * 0.05,
      low = Math.max(my_, tall ? Math.min(T * 4.6, sets.tag + T * 2) : T * 2.6);
    sets.mouth = [
      clamp(
        Math.min(
          ox - (low - my_) * 0.8,
          cam > last.cam - 1 && low + T * 0.9 > G - last.word.offsetHeight ? (last.x - cam - 0.2) * T : W
        ) - half,
        half + 8,
        W - half - 8
      ),
      low
    ];
    for (const [n, , , pace = { far: 0.1, mid: 0.2, near: 0.42 }[n]] of ROWS)
      row(n, (sets[n].x - cam * pace) * T, G - sets[n].y * T, sets[n].w * T, t, awake[n], day * 0.5);
    dark = [1, 1, 1];
    world.cloth({
      x: cam,
      y: G / T,
      t: T,
      top: Math.max(0, G - T * 2.2),
      field: sets.field,
      oi: [oi.x, oi.y + 0.7, 4.4, 0.9],
      wake:
        oi.woke < 1
          ? [
              mix(seats[0].x, -14, ease(oi.woke)),
              mix(seats[0].x - 0.5, S.front + 1.4, ease(oi.woke)),
              mix(1.2, 4.2, oi.woke)
            ]
          : [-1e5, S.front + 1.4, 4.2],
      breath: b,
      clock: t,
      night
    });
    // (the brightest place in the first view)
    if (cam < L) {
      const s = seats[0];
      world.flush();
      world.bit('glow', (s.x - cam) * T, G - T * 1, T * s.w * 2, T * 6.4, 0, 0.62 + 0.07 * b, 0, -1);
      world.flush([1, 0.62, 0.26]);
    }
    if (night) {
      world.bit('glow', (oi.x - cam) * T, G - (oi.y + 0.8) * T, T * 6.4, T * 6.4, 0, night * 0.34, 0, -1);
      world.flush([1, 0.78, 0.46]);
    }
    for (const [a, c, d] of holes)
      if (c > cam - 1 && a < cam + L + 1) {
        const n = Math.floor((c - a - 0.7) / 0.98),
          x0 = (a + c) / 2 - (n - 1) * 0.49;
        for (let i = 0; i < n; i++) {
          const p = SHEET['pins_' + 'abc'[i % 3]];
          world.bit(
            'pins_' + 'abc'[i % 3],
            (x0 + i * 0.98 - cam) * T,
            G - (d + 0.42 + b * 0.02) * T,
            T * 0.98,
            (T * 0.98 * p[3]) / p[2]
          );
        }
      }
    const t0 = path.marks.there,
      t1 = path.marks.over;
    if (S.best > t0 + 0.2 && (oi.tau >= path.marks.back - 0.02 || oi.tau > t1))
      for (let a = t0 + 0.34; a < t1 + 0.02; a += 0.075) {
        const [x, y] = path.at(a);
        world.bit('dot', (x - cam) * T, G - (y + 0.62) * T, T * 0.2, T * 0.2, 0, clamp((S.best - a) * 8) * 0.95);
      }
    world.flush();
    guests(t);
    crowd(t, dt);
    world.flush();
    figures(t);
  }
  /* The rooms. Every one has its own view. y is its floor in the window; low(h, slow) is a height above that floor (in
     tiles) for something which follows the floor only so much less when one scrolls (0: it belongs to the floor, 1: it
     stays where it is). At rest the floor is at four fifths of the window. */
  const VIEWS = {
      under(r, t, b) {
        const y = r.floor - S.raw,
          x = sets.lamp[0],
          ly = sets.lamp[1] - S.raw;
        world.covers({
          at: [T, L, ((H * 0.8 - y) / T) * 0.2, 0],
          lamp: [
            x,
            ly,
            0,
            (lamp.k += (lamp.on - lamp.k) * 0.3) * (0.98 + 0.03 * Math.sin(t * 7.3) * Math.sin(t * 1.7))
          ],
          torch: mouse.on ? [mouse.x, mouse.y, 0, mix(0.28, 0.6, lamp.k)] : [W * 0.7, y - T * 2, 0, 0.25 * lamp.k],
          clock: t,
          breath: b,
          street: y / T
        });
      },
      'still-asleep'(r, t, b) {
        const { y, low } = from(r, 0.82);
        world.sky({
          ...DAY,
          moon: [W * 0.04, low(5, 0.5), T * 3, 1.1],
          stars: 0,
          clock: t,
          horizon: 1 - low(3.6, 0.4) / H
        });
        clouds(
          [
            ['cloud_a', -6, 9.2, 5.6, 0.05],
            ['cloud_d', 2, 8.5, 4.4, 0.04],
            ['cloud_b', 9, 9.4, 5, 0.06]
          ],
          t,
          low(0, 0.45),
          0,
          [1, 0.97, 0.95],
          0.9
        );
        if (tall) {
          // (the two of them move as one, or else the sleeper would float above the hills)
          sleeper((L / 2 - 5.6) * T, low(2.8, 0.25), 11.2 * T, t, b, AWAKE, 1);
          row('far', (L / 2 - 4) * T, low(-0.4, 0.25), 24 * T, t, AWAKE, 1);
          row('mid', (L / 2 - 15) * T, low(-2.9, 0.18), 28 * T, t, AWAKE, 1);
          row('near', (L / 2 - 6) * T, low(-5.9, 0.1), 34 * T, t, AWAKE, 1);
        } else {
          const w = Math.min(24.5, L * 1.06);
          sleeper((L / 2 - w * 0.455) * T, low(0.8, 0.36), w * T, t, b, AWAKE, 1);
          row('far', (L / 2 - 4) * T, low(-2.5, 0.3), 30 * T, t, AWAKE, 1);
          row('mid', (L / 2 - 15) * T, low(-4.9, 0.2), 34 * T, t, AWAKE, 1);
          row('near', (L / 2 - 6) * T, low(-7.6, 0.1), 40 * T, t, AWAKE, 1);
        }
        mob(y, t, 0.5, r.hops);
      },
      yardline(r, t) {
        const { low } = from(r, 0.82);
        world.sky({
          ...DAY,
          moon: [W * 0.9, low(11, 0.5), T * 3, 0.7],
          stars: 0,
          clock: t,
          horizon: 1 - low(5, 0.4) / H
        });
        clouds(
          [
            ['cloud_d', -8, 12.2, 6, 0.05],
            ['cloud_a', 5, 11.4, 5, 0.04]
          ],
          t,
          low(0, 0.45),
          0,
          [1, 0.97, 0.95],
          0.9
        );
        row('far', (L / 2 - 19) * T, low(-0.6, 0.3), 34 * T, t, AWAKE, 1);
        row('mid', (L / 2 - 3) * T, low(-3.4, 0.2), 36 * T, t, AWAKE, 1);
        row('near', (L / 2 - 22) * T, low(-6.9, 0.1), 42 * T, t, AWAKE, 1);
      },
      about(r, t) {
        VIEWS.shop(rooms[rooms.indexOf(r) + 1], t);
      }, // (the same sky as at breakfast)
      shop(r, t) {
        const { y, low } = from(r, 0.88);
        world.sky({
          ...DREAM,
          moon: [W * 0.5, y - 4 * T, T * 5, 0.5],
          stars: 0,
          clock: t,
          horizon: 1 - (y - 1.5 * T) / H
        });
        clouds(
          [
            ['cloud_b', -5, 4.4, 5, 0.07],
            ['cloud_d', 7, 3.6, 6, 0.05],
            ['cloud_a', 0, 11.6, 5.4, 0.06],
            ['cloud_d', 10, 12.2, 4.6, 0.04],
            ...(tall
              ? [
                  ['cloud_a', 2, 19, 5, 0.06],
                  ['cloud_b', 8, 26, 5, 0.05],
                  ['cloud_d', -3, 33, 5, 0.04]
                ]
              : [])
          ],
          t,
          low(0, 0.3),
          0,
          [1, 1, 1],
          0.9
        );
        // (who jumps over the stools, if not sheep)
        for (let i = 0, n = sets.lanes.length, each = n > 1 ? 2 : 3; i < n * each; i++) {
          const full = L + 8,
            k = i % n,
            x = (((((((i / n) * full) / each) * 0.93 + k * 4 + t * (0.9 + k * 0.14)) % full) + full) % full) - 4,
            u = t * 1.9 + i * 2;
          world.bit(
            'sheep',
            x * T,
            sets.lanes[k] - S.raw - Math.abs(Math.sin(u)) * T * 0.7,
            2.1 * T,
            (2.1 * T * SHEET.sheep[3]) / SHEET.sheep[2],
            Math.cos(u) * -0.16 * Math.sign(Math.sin(u)),
            1
          );
        }
        world.flush();
      },
      goodbye(r, t, b) {
        const { y, low } = from(r, 0.62),
          [x, top, w, h] = r.feet;
        world.sky({
          ...GOLD,
          moon: [x + w * 0.13, low(tall ? 9.4 : 5, 0.3), T * 3.5, 1.4],
          stars: 0,
          clock: t,
          horizon: 1 - low(tall ? 5 : 2, 0.4) / H
        });
        clouds(
          [
            ['cloud_b', -7, tall ? 11.2 : 7.4, 5, 0.05],
            ['cloud_a', 5, tall ? 12.4 : 8, 6, 0.04]
          ],
          t,
          low(0, 0.45),
          0,
          [1, 0.88, 0.8],
          0.8
        );
        row('far', (L / 2 - 23) * T, low(tall ? 2.4 : -1.4, 0.3), 30 * T, t, AWAKE, 0.9);
        row('mid', (L / 2 - 21) * T, low(tall ? -0.4 : -4.1, 0.2), 34 * T, t, AWAKE, 0.9);
        world.land('feet', {
          x,
          y: top - S.raw,
          w,
          h,
          breath: b,
          swell: 0.012,
          wake: AWAKE,
          mul: [1, 1, 1],
          add: [0, 0, 0]
        });
        if (tall) row('near', (L / 2 - 9) * T, low(-2.8, 0.04), 34 * T, t, AWAKE, 0.9);
        mob(y, t, 0.62, r.hops);
      }
    },
    from = (r, where) => {
      const y = r.floor - S.raw,
        d = y - H * where;
      return { y, low: (h, slow) => y - h * T - d * slow };
    };

  function paint(t, b, dt, open) {
    const edge = rooms[0].from - S.raw;
    if (open && edge > 0) {
      world.clip(0, Math.min(H, edge));
      outside(t, b, dt);
    }
    for (const r of rooms) {
      const a = r.from - S.raw,
        z = Math.min(H, r.to - S.raw, r.floor - S.raw + T);
      if (z <= 0 || a >= H) continue;
      world.clip(Math.max(0, a), z);
      VIEWS[r.kind](r, t, b);
      world.flush();
    }
    if (!open) return;
    world.clip(0, H);
    for (const b of bits)
      world.bit(
        b.name,
        b.x,
        b.y,
        b.size * T,
        (b.size * T * SHEET[b.name][3]) / SHEET[b.name][2],
        b.r,
        (b.a || 1) * clamp((1 - b.t / b.life) * 3)
      );
    world.flush();
  }

  /* ------------------------------------------------------------------ everybody who hops about further down the page
 */
  pets = $$('.word .oi').map(el => Object.assign(Puppet(el), { el, t: -1, hop: -1, wait: 1 }));
  const yours = $('.system.yours .seat'),
    again = document.createElement('i');
  again.className = 'copy';
  yours.append(again);
  pets.push(Object.assign(Puppet(again), { el: again, t: 9, hop: -1, wait: 0, seat: { el: yours, pose: '', t: 9 } }));
  const stools = $$('.system .seat, .goodbye .seat')
    .filter(el => el !== yours)
    .map(el => {
      const s = { el, pose: '', t: 9, over: false };
      el.addEventListener('pointerenter', () => {
        s.t = 0;
        s.over = true;
      });
      el.addEventListener('pointerleave', () => {
        s.over = false;
      });
      el.addEventListener('focus', () => {
        s.t = 0;
      });
      return s;
    });
  /* The game that began all this is named in the hem of the page. There Oi comes down from the headline, bows twice,
     and goes back */
  const bower = Object.assign(
      pets.find(p => p.el.closest('.goodbye')),
      { to: null, at: 0, calm: 0 }
    ),
    goal = () => {
      const b = $('.bow').getBoundingClientRect();
      bower.to = [b.left + b.width / 2 - bower.x, b.bottom + scrollY, b.width / bower.el.offsetWidth];
    };
  function bow(p, dt) {
    const [x, y, k] = p.to,
      here = y - S.raw,
      seen = here < H - 4 && here > T * 2.4;
    p.calm = seen && S.calm > 0.25 ? p.calm + dt : 0;
    if (!p.at) {
      if (seen && p.t < 0 && p.y < S.raw) {
        p.t = 1;
        p.el.style.opacity = '';
      }
      if (!seen) p.done = p.done && here < H + T;
      else if (p.calm > 0.7 && !p.done && p.t >= 0.42) {
        p.at = 1e-3;
        p.done = true;
        p.hop = -1;
      }
      return false;
    }
    p.at += dt;
    const a = p.at,
      A = 0.66,
      bows = [1.15, 2.35],
      home = 3.7,
      u = a < A ? a / A : a < home ? 1 : 1 - (a - home) / A;
    if (u < 0) {
      p.at = 0;
      p.hit(5);
      p.wait = 1.2;
      return false;
    }
    if (a - dt < A && a >= A) p.hit(5);
    let turn = 0;
    for (const b of bows) turn = Math.max(turn, ease((a - b) / 0.22) * ease((b + 0.95 - a) / 0.25));
    p.draw(
      x * u,
      y_(u, y - p.y),
      u < 1 ? (a < A ? -1 : 1) * Math.sin(u * Math.PI) * 0.3 : turn * -0.92,
      u < 1 ? 1.06 : 1,
      dt,
      -0.6,
      turn ? 1.2 : 0.2,
      mix(1, k, u)
    );
    return true;
  }
  const y_ = (u, d) => d * u - 6.4 * T * u * (1 - u);
  function hopping(dt, t) {
    for (const p of pets) {
      if (p.to && bow(p, dt)) continue;
      const y = p.y - S.raw,
        me = p.seat;
      if (y < -T || y > H + T * 2) {
        if (!me && y > H + T * 2) p.t = -1;
        continue;
      }
      if (p.t < 0) {
        if (y > H * 0.86) {
          p.el.style.transform = `translate3d(0,${(-12 * T).toFixed()}px,0)`;
          p.el.style.opacity = 0;
          continue;
        }
        p.t = 0;
        p.el.style.opacity = '';
      }
      // they drop in, and then they cannot stand still
      let h = 0;
      if (p.t < 0.42) {
        p.t += dt;
        h = 7 * (1 - Math.pow(Math.min(1, p.t / 0.42), 2));
        if (p.t >= 0.42) {
          p.hit(6);
          p.wait = 0.5;
          h = 0;
        }
      } else if (p.hop < 0) {
        p.wait -= dt;
        if (p.wait < 0) {
          p.hop = 0;
          p.up = me ? 0.8 + 0.5 * rank(Math.floor(t)) : 0.5;
          p.long = 2 * Math.sqrt((2 * p.up) / GRAV) * 1.12;
        }
      } else {
        p.hop += dt;
        const u = p.hop / p.long;
        if (u >= 1) {
          p.hop = -1;
          p.hit(me ? 4 : 3);
          if (me) me.t = 0;
          p.wait = me ? 0.1 : 2 + Math.random() * 3;
        } else h = p.up * 4 * u * (1 - u);
      }
      let sink = 0;
      if (me) {
        me.t += dt;
        const a = p.hop >= 0,
          k = a ? (p.hop < 0.06 ? 'flat' : p.hop < 0.11 ? 'slack' : '') : me.t < 0.1 ? 'flat' : 'slack';
        pose(me, k);
        sink = a ? 0 : p.high * (k === 'flat' ? 0.4 : 0.19);
      }
      const [lx, ly] = mouse.on ? look(p.x, y - T * 0.9) : [Math.sin(t * 0.7 + p.x) * 0.7, -0.1];
      p.draw(0, (sink - h) * T, 0, 1, dt, lx, ly);
    }
    for (const s of stools) {
      s.t += dt;
      pose(s, s.t < 0.09 ? 'flat' : s.t < 0.16 || s.over ? 'slack' : '');
    }
    const r = rooms.find(r => r.kind === 'yardline'),
      near = r.from < S.raw + H && r.floor > S.raw;
    if (near && !held) line.scrollLeft = ease(clamp((S.raw + H * 0.55 - r.top) / (r.floor - r.top))) * sets.reach;
    const x = line.scrollLeft;
    if (near) {
      const push = clamp((x - was) / Math.max(dt, 0.008) / T, -30, 30);
      swayV += (-sway * 46 - swayV * 4.2 - push * 1.5) * dt;
      sway = clamp(sway + swayV * dt, -7, 7);
      hung.forEach((f, i) => {
        f.style.transform = `rotate(${(sway * (0.8 + rank(i) * 0.4) + Math.sin(t * 1.1 - i * 0.9) * 0.55).toFixed(3)}deg)`;
      });
    }
    was = x;
  }

  /* ---------------------------------------------------------------------------------------------------------- and go
 */
  const reading = { at: 0, back: false };
  let before = 0,
    on = false,
    slow = 0,
    wait = 0,
    w = innerWidth;
  S.far = 0;
  // whoever turns the phone, or pulls at the window, stays where they are: between the same two knots of the run, or in
  // the same room
  const knot = s => {
      let i = 1;
      while (i < keys.length - 1 && s > keys[i][0]) i++;
      return [i, (s - keys[i - 1][0]) / Math.max(1, keys[i][0] - keys[i - 1][0])];
    },
    untie = ([i, u]) => mix(keys[i - 1][0], keys[i][0], u);
  // (where that is has to be asked at once: the next picture already knows the new window)
  let place_ = null;
  const refit = turned => {
    const s = S.raw - sets.top,
      up = s < VH * 0.3,
      run = s < total && knot(s),
      far = knot(S.far),
      m = S.raw + H / 2,
      k = rooms.findIndex(r => m < r.to),
      n = k < 0 ? rooms.length - 1 : k,
      u = (m - rooms[n].top) / (rooms[n].floor - rooms[n].top),
      sits = oi.tau < path.marks.play;
    if (turned)
      place_ ||= () => {
        S.far = untie(far);
        if (!up) {
          scrollTo({
            top: run ? sets.top + untie(run) : mix(rooms[n].top, rooms[n].floor, u) - H / 2,
            behavior: 'instant'
          });
          S.raw = scrollY;
          S.y = S.last = clamp(S.raw - sets.top, 0, total + fall);
        }
        // (the course is another one now: where Oi is on it, and how far the land is awake, has to be asked again)
        if (!sits) oi.tau = up ? path.marks[['play', 'down'][oi.home]] : reel(S.y).tau;
        S.best = sits ? 0 : Math.max(reel(S.far).tau, oi.tau);
        S.front = sits ? 0 : sunrise(path.at(S.best)[0]);
      };
    cancelAnimationFrame(wait);
    wait = requestAnimationFrame(() => {
      lay();
      const put = place_;
      place_ = null;
      if (live) put?.();
    });
  };
  const frame = now => {
    if (document.hidden || !live || showing) {
      on = false;
      return;
    }
    const t = now / 1000,
      gone = now / 1000 - before,
      dt = clamp(gone, 0, 0.05),
      b = Math.sin((t * TAU) / BREATH),
      open = scrollY < sets.end;
    before = now / 1000;
    S.calm = Math.abs(scrollY - S.raw) < 0.5 ? S.calm + dt : 0;
    S.raw = scrollY;
    if (keysDown.size) {
      walk(dt);
      S.raw = scrollY;
    }
    if (world.tex.rings) rings.k = Math.min(1, rings.k + dt / 0.6);
    if (open) {
      step(dt, t);
      count(dt);
    }
    place(dt, t, b, open);
    around(dt, open);
    flights(dt);
    // (while somebody sits still over the small print, all there is to see of the land is a strip of sky: ten pictures
    // a second will do)
    S.rest = S.calm > 0.4 && S.raw > sets.paper[0] && S.raw + VH < sets.paper[1] ? S.rest + 1 : 0;
    if (S.rest % 6 === 0) paint(t, b, dt, open);
    hopping(dt, t);
    tag.classList.toggle('on', S.raw > VH * 0.6 && S.raw + H * 0.5 < rooms.find(r => r.kind === 'shop').top);
    // it is pulled up where it would lie on words. The small print has them everywhere: there it comes down as soon as
    // somebody turns back
    if (Math.abs(S.raw - reading.at) > 6) {
      reading.back = S.raw < reading.at;
      reading.at = S.raw;
    }
    const beneath = ([a, z]) => z > S.raw && a < S.raw + sets.tag;
    tag.classList.toggle(
      'up',
      open && S.raw < sets.top + total
        ? sets.over.some(
            ([a, z]) => a - S.cam * T < tag.offsetLeft + tag.offsetWidth && z - S.cam * T > tag.offsetLeft
          ) || names.some(n => n.under)
        : sets.words.some(beneath) || (!reading.back && beneath(sets.small))
    );
    // a machine that cannot keep up gets a softer picture, not a slower one
    if (gone < 0.2) {
      slow += ((gone > 1 / 42) - slow) * 0.02;
      if (slow > 0.75 && fine > 0.45) {
        fine *= 0.8;
        slow = 0;
        sharp();
      }
    }
    requestAnimationFrame(frame);
  };
  start = () => {
    if (!on && !showing && !document.hidden && root.classList.contains('world')) {
      on = true;
      before = performance.now() / 1000;
      requestAnimationFrame(frame);
    }
  };
  const get = async (n, o, u = from_ + n + '.webp') => world.put(n, await picture(u), o);
  later.covers = () =>
    Promise.all([
      get('tent', { rx: 1, ry: 1 }, 'img/tent.webp'),
      get('pyjama', { rx: 1, ry: 1 }, 'img/pyjama.webp')
    ]).catch(console.warn);
  later.goodbye = () => get('feet_n', {}, phone ? 'img/s/feet.webp' : 'img/feet.webp').catch(console.warn);
  for (const n in later) if ($('.' + n).classList.contains('seen')) later[n]();
  lay();
  if (live && !location.hash && scrollY < VH * 0.1) {
    oi.draw(path.X[0] * T, -path.Y[0] * T, 0, 1, 0, 0.6, -0.3);
    $('.home').classList.add('full');
  }
  if (location.hash) $(CSS.escape ? '#' + CSS.escape(location.hash.slice(1)) : location.hash)?.scrollIntoView();
  addEventListener('resize', () => {
    // (the bars of a phone come and go, and the stage keeps its height)
    if (!live || (innerWidth === w && stage.clientHeight === VH)) return;
    w = innerWidth;
    refit(true);
  });
  // (on paper there is only the picture book)
  addEventListener('beforeprint', () => live && calm());
  // (a phone that is being turned may at first take its window for wider than it is, and change its mind without a word)
  new ResizeObserver(() => {
    if (live && Math.abs(canvas.clientWidth - W) > 1) refit(true);
  }).observe(canvas);
  document.addEventListener('visibilitychange', start);
  canvas.addEventListener('webglcontextlost', calm);
  (async () => {
    try {
      await Promise.all([
        document.fonts.ready,
        ...['far_n', 'mid_n', 'near_n'].map(n => get(n, { rx: 1 })),
        get('giant_n'),
        get('cloth_n', { rx: 1, ry: 1 }),
        get('cloth_id', { rx: 1, ry: 1, nearest: 1, one: 1 }),
        get('sheet', {}, phone ? 'img/s/sheet.webp' : 'img/sheet.webp')
      ]);
    } catch (e) {
      console.warn(e);
      return calm();
    }
    lay();
    if (!live) return;
    S.raw = scrollY;
    S.y = S.last = S.far = clamp(scrollY - sets.top, 0, total + fall);
    if (S.y > VH * 0.1) {
      oi.tau = oi.n = path.marks.play;
      oi.off = true;
      oi.woke = 1;
    }
    root.classList.add('world');
    start();
    // (the stitches in the sky may come a little later)
    const sew = async () => {
      const tall = innerWidth <= innerHeight;
      if (rings.tall !== tall)
        try {
          await get('rings', {}, tall ? 'img/sky_tall.avif' : from_ + 'sky.avif');
          rings.tall = tall;
        } catch (e) {
          console.warn(e);
        }
    };
    sew();
    addEventListener('resize', sew);
    // the gold under Oi's feet still belongs to the first view; everything else is fetched as soon as somebody moves
    const gold = get('cloth_a', { rx: 1, ry: 1 }).catch(console.warn);
    golden = () =>
      gold
        .then(() =>
          Promise.all([get('figures'), ...['near_a', 'mid_a', 'far_a'].map(n => get(n, { rx: 1 })), get('giant_a')])
        )
        .catch(console.warn);
    moved = scrollY > 0;
    for (const e of ['scroll', 'wheel', 'touchstart', 'pointermove', 'keydown'])
      addEventListener(
        e,
        () => {
          moved = true;
        },
        { once: true, passive: true }
      );
  })();
  if (live) films.forEach(v => (navigator.connection?.saveData ? byHand(v) : eye.observe(v)));
  self.awake = true; // (the head of the page asks for this: if it is missing, the page becomes a picture book)
})();
