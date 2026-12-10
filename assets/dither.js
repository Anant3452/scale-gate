/*
 * Dither background for the hero, ported from Magic UI's <Dither pattern="horizon">.
 * Same shaders (horizon field, mip-map bloom, 8x8 Bayer threshold, three colour stops),
 * same defaults (intensity 0.75, 30 fps, field at 0.6 of CSS size, clock starts at 10 s).
 * Colours come from the --dither-low/mid/high CSS variables, so the theme switch recolours it.
 * Runs in the main page (Streamlit reruns replace the hero, so it re-attaches the same canvas).
 * Without WebGL2 nothing is drawn and the hero's CSS glow stays.
 */
(() => {
  if (window.__sgDither) return;

  const VERT = `#version 300 es
void main() {
  vec2 corner = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  gl_Position = vec4(corner, 0.0, 1.0);
}`;

  const FIELD = `#version 300 es
precision highp float;
uniform vec2 uView;
uniform vec2 uSize;
uniform float uTime;
out vec4 outColor;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p); vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i), b = hash(i + vec2(1.0, 0.0)), c = hash(i + vec2(0.0, 1.0)), d = hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm(vec2 p) {
  float sum = 0.0, amp = 0.5;
  mat2 turn = mat2(0.8, 0.6, -0.6, 0.8);
  for (int i = 0; i < 5; i++) { sum += amp * noise(p); p = turn * p * 2.0 + 11.7; amp *= 0.5; }
  return sum;
}
// Magic UI "horizon": a low sun on the bottom edge, with haze bands that drift up through it.
float field(vec2 uv, float t) {
  vec2 p = uv * uSize;
  vec2 size = uSize;
  float r = max(min(size.x * 0.42, size.y * 0.8), 90.0);
  vec2 d = (p - vec2(0.5 * size.x, -0.15 * r)) / vec2(1.25 * r, r);
  float wobble = fbm(vec2(atan(d.y, d.x) * 1.8, t * 0.04)) - 0.5;
  float rim = length(d) * (1.0 + 0.14 * wobble);
  float sun = exp(-3.4 * max(rim - 0.42, 0.0)) * 0.78;
  float h = p.y / r;
  float drift = (fbm(vec2(p.x / 320.0, t * 0.03)) - 0.5) * 2.4;
  float band = 0.5 + 0.5 * sin(log(1.0 + 7.0 * h) * 8.0 - t * 0.45 + drift);
  float haze = smoothstep(0.25, 0.95, band) * exp(-1.9 * h) * 0.5;
  float ground = exp(-p.y / 22.0) * 0.32;
  float sides = smoothstep(0.0, 0.2, uv.x) * smoothstep(1.0, 0.8, uv.x);
  return (sun * (1.0 + haze) + haze * 0.35 + ground) * sides * (1.0 + 0.04 * sin(t * 0.4));
}
void main() {
  float v = field(gl_FragCoord.xy / uView, uTime);
  outColor = vec4(clamp(v, 0.0, 1.0), 0.0, 0.0, 1.0);
}`;

  const DITHER = `#version 300 es
precision highp float;
uniform sampler2D uField;
uniform vec2 uView;
uniform vec4 uStops[3];
uniform float uIntensity;
out vec4 outColor;
const int uMatrix = 8;
float bayer(vec2 cell) {
  vec2 c = floor(cell);
  float sum = 0.0;
  float cells = float(uMatrix * uMatrix);
  float weight = cells * 0.25;
  for (int i = 0; i < 3; i++) {
    vec2 b = mod(c, 2.0);
    sum += weight * mod(2.0 * b.x + 3.0 * b.y, 4.0);
    c = floor(c * 0.5);
    weight *= 0.25;
  }
  return (sum + 0.5) / cells;
}
void main() {
  vec2 uv = gl_FragCoord.xy / uView;
  float base = texture(uField, uv).r;
  float halo = textureLod(uField, uv, 1.0).r * 0.45
    + textureLod(uField, uv, 2.2).r * 0.35
    + textureLod(uField, uv, 3.4).r * 0.2;
  float v = base + 0.55 * halo;
  float over = max(v - 0.85, 0.0);
  v = min(v, 0.85) + over / (1.0 + 4.0 * over);
  v = clamp(v * uIntensity, 0.0, 1.0);
  v = max(v - 0.02, 0.0) / 0.98;
  float on = step(bayer(gl_FragCoord.xy), v);
  float at = v * 2.0;
  int i = int(min(floor(at), 1.0));
  outColor = mix(uStops[i], uStops[i + 1], at - float(i)) * on;
}`;

  const FIELD_SCALE = 0.6, INTENSITY = 0.75, FPS = 30, START = 10;
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  const canvas = document.createElement("canvas");
  canvas.className = "sg-dither";
  canvas.setAttribute("aria-hidden", "true");
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false,
                                          depth: false, stencil: false, powerPreference: "low-power" });
  if (!gl) { window.__sgDither = { ok: false }; return; }

  function program(fs) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }
  let fieldProg, ditherProg;
  try { fieldProg = program(FIELD); ditherProg = program(DITHER); }
  catch (e) { console.warn("Dither shader failed:", e); window.__sgDither = { ok: false }; return; }
  const loc = (p, n) => gl.getUniformLocation(p, n);
  const F = { view: loc(fieldProg, "uView"), size: loc(fieldProg, "uSize"), time: loc(fieldProg, "uTime") };
  const Dl = { field: loc(ditherProg, "uField"), view: loc(ditherProg, "uView"),
               stops: loc(ditherProg, "uStops"), intensity: loc(ditherProg, "uIntensity") };
  gl.bindVertexArray(gl.createVertexArray());

  const tex = gl.createTexture();
  const fbo = gl.createFramebuffer();
  let fw = 0, fh = 0, dw = 0, dh = 0, cssW = 0, cssH = 0;

  function resize(host) {
    const w = canvas.clientWidth, h = canvas.clientHeight;    // the strip, not the whole hero
    if (!w || !h || (w === cssW && h === cssH && canvas.width === dw)) return;
    cssW = w; cssH = h;
    const dpr = window.devicePixelRatio || 1;
    const dot = Math.max(1, Math.round(dpr));          // one dot = 1 CSS px, snapped to device px
    dw = Math.max(1, Math.floor(w * dpr / dot)); dh = Math.max(1, Math.floor(h * dpr / dot));
    canvas.width = dw; canvas.height = dh;
    fw = Math.max(1, Math.round(w * FIELD_SCALE)); fh = Math.max(1, Math.round(h * FIELD_SCALE));
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, fw, fh, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  }

  // Any CSS colour -> premultiplied RGBA, via a 1x1 2D canvas (cached per string).
  const probe = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const parsed = new Map();
  function rgba(css) {
    if (parsed.has(css)) return parsed.get(css);
    probe.clearRect(0, 0, 1, 1); probe.fillStyle = "#000"; probe.fillStyle = css; probe.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = probe.getImageData(0, 0, 1, 1).data;
    const out = [r / 255, g / 255, b / 255, a / 255];       // fillRect output is already premultiplied
    parsed.set(css, out);
    return out;
  }
  function stops() {
    const s = getComputedStyle(document.documentElement);
    return ["--dither-low", "--dither-mid", "--dither-high"]
      .flatMap(n => rgba(s.getPropertyValue(n).trim() || "transparent"));
  }

  let host = null, last = 0;
  const t0 = performance.now();

  function attach() {
    const hero = document.querySelector(".sg-hero");
    if (!hero || hero === host && canvas.isConnected) return;
    host = hero;
    hero.prepend(canvas);
    hero.classList.add("sg-has-dither");
    cssW = cssH = 0;
  }

  function draw(now) {
    requestAnimationFrame(draw);
    if (!host || !canvas.isConnected || document.hidden) return;
    const box = canvas.getBoundingClientRect();               // skip frames while scrolled away
    if (box.bottom < 0 || box.top > innerHeight) return;
    if (now - last < 1000 / FPS - 2) return;
    last = now;
    resize(host);
    if (!dw) return;
    const t = still.matches ? START : START + (now - t0) / 1000;

    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.viewport(0, 0, fw, fh);
    gl.useProgram(fieldProg);
    gl.uniform2f(F.view, fw, fh); gl.uniform2f(F.size, cssW, cssH); gl.uniform1f(F.time, t);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.generateMipmap(gl.TEXTURE_2D);

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, dw, dh);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(ditherProg);
    gl.activeTexture(gl.TEXTURE0); gl.uniform1i(Dl.field, 0);
    gl.uniform2f(Dl.view, dw, dh);
    gl.uniform4fv(Dl.stops, stops());
    gl.uniform1f(Dl.intensity, INTENSITY);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  canvas.addEventListener("webglcontextlost", e => {         // fall back to the CSS glow
    e.preventDefault(); host && host.classList.remove("sg-has-dither"); canvas.remove();
    window.__sgDither.ok = false;
  });

  attach();
  setInterval(attach, 600);                                   // reruns replace the hero element
  requestAnimationFrame(draw);
  window.__sgDither = { ok: true };
})();
