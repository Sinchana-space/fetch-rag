"""Animated WebGL cloud sky behind the glass window (plain JS, no libraries).

Settings mirror the user's cloud-shader component: speed, count (1-6 cloud layers),
cloudColor, skyTopColor, skyBottomColor. The fragment shader lives in FRAGMENT_SHADER
so it can be swapped for another GLSL shader that uses the same uniforms.

Light on a low-memory laptop: drawn at 40% resolution and ~24 fps, paused while the
tab is hidden, the blob intro is still showing, or the app is busy. Without WebGL the CSS gradient stays.
"""
from __future__ import annotations

import json

import streamlit.components.v1 as components

SETTINGS = {                      # same props and defaults as the pasted CloudShader component
    "speed": 1.0,                     # animation speed multiplier
    "count": 6,                       # number of clouds, 1-6
    "cloudColor": "#fbf8f2",
    "skyTopColor": "#3876ba",
    "skyBottomColor": "#8cbfe8",
}

# GLSL copied unchanged from the pasted cloud-shader.tsx (VERT / FRAG).
VERTEX_SHADER = """
attribute vec2 a_pos;
varying vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """
precision highp float;

varying vec2 v_uv;

uniform vec2 u_res;
uniform float u_time;
uniform float u_count;
uniform vec3 u_cloud;
uniform vec3 u_skyTop;
uniform vec3 u_skyBottom;

const mat2 R = mat2(0.80, 0.60, -0.60, 0.80);

float hash(vec2 p) {
  return fract(sin(dot(p, vec2(41.31, 289.17))) * 26737.367);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i);
  float b = hash(i + vec2(1.0, 0.0));
  float c = hash(i + vec2(0.0, 1.0));
  float d = hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float sum = 0.0;
  float amp = 0.5;
  for (int i = 0; i < 4; i++) {
    sum += amp * vnoise(p);
    p = R * p * 2.03 + 19.19;
    amp *= 0.5;
  }
  return sum;
}

// billow noise: sharp puffy ridges, like cauliflower cloud tops
float billow(vec2 p) {
  float sum = 0.0;
  float amp = 0.5;
  for (int i = 0; i < 5; i++) {
    sum += amp * (1.0 - abs(2.0 * vnoise(p) - 1.0));
    p = R * p * 2.11 + 13.37;
    amp *= 0.5;
  }
  return sum;
}

// raw density for one cloud at point p
float cloudDensity(vec2 p, vec2 c, vec2 r, float seed, float t) {
  vec2 q = p - c;

  // envelope: dome above the center, flat base below
  float ry = q.y > 0.0 ? r.y : r.y * 0.42;
  float env = 1.0 - length(vec2(q.x / r.x, q.y / ry));
  if (env < -0.35) return 0.0;

  // domain-warped billow detail, moves with the cloud, evolves slowly
  vec2 dp = q * (2.4 / r.x) + seed;
  dp += 0.6 * vec2(
    fbm(dp * 1.4 + t * 0.04),
    fbm(dp * 1.4 + 7.7 - t * 0.03)
  );
  float detail = billow(dp * 1.6);

  return env + (detail - 0.62) * 0.62;
}

// shades one cloud and blends it over the current color
vec3 shadeCloud(vec3 color, vec3 sky, vec2 p, vec2 c, vec2 r, float seed, float t, float dist) {
  float d = cloudDensity(p, c, r, seed, t);
  if (d < 0.02) return color;

  // sample density toward the sun (straight up) for self-shadowing
  float dUp = cloudDensity(p + vec2(0.0, r.y * 0.55), c, r, seed, t);
  float occl = clamp((dUp - d) * 1.1 + d * 0.55, 0.0, 1.0);

  vec3 lit = u_cloud * 1.04;
  vec3 shadow = mix(u_cloud * 0.60, sky, 0.38);
  vec3 cloudCol = mix(lit, shadow, occl * 0.85);

  float alpha = smoothstep(0.02, 0.38, d);

  // silver lining on thin edges
  float rim = smoothstep(0.02, 0.14, d) * (1.0 - smoothstep(0.14, 0.40, d));
  cloudCol += rim * 0.10;

  // atmospheric perspective: far clouds fade into the sky
  cloudCol = mix(cloudCol, sky, dist * 0.35);
  alpha *= mix(1.0, 0.8, dist);

  return mix(color, cloudCol, alpha);
}

// one drifting cloud: horizontal wrap + gentle vertical bob
vec3 cloudPass(vec3 color, vec3 sky, vec2 p, float aspect, float t,
               float spd, float phase, float y, vec2 r, float seed, float dist) {
  float cx = mix(-r.x - 0.25, aspect + r.x + 0.25, fract(t * spd + phase));
  float cy = y + sin(t * 0.05 + phase * 6.2831) * 0.012;
  return shadeCloud(color, sky, p, vec2(cx, cy), r, seed, t, dist);
}

void main() {
  float aspect = u_res.x / u_res.y;
  vec2 p = vec2(v_uv.x * aspect, v_uv.y);
  float t = u_time;

  vec3 sky = mix(u_skyBottom, u_skyTop, v_uv.y);
  vec3 color = sky;

  // faint haze band near the horizon
  color = mix(color, u_skyBottom * 1.06, smoothstep(0.35, 0.0, v_uv.y) * 0.5);

  // soft sun glow, upper area
  vec2 sunPos = vec2(aspect * 0.78, 0.92);
  float sunDist = length(p - sunPos);
  color += vec3(1.0, 0.95, 0.82) * exp(-sunDist * sunDist * 5.0) * 0.28;

  // thin cirrus streaks, stretched horizontally, high in the sky
  float cirrusBand = smoothstep(0.55, 0.8, v_uv.y) * (1.0 - smoothstep(0.9, 1.0, v_uv.y));
  if (cirrusBand > 0.01) {
    float streak = fbm(vec2(p.x * 1.6 - t * 0.006, p.y * 12.0));
    float wisp = smoothstep(0.52, 0.78, streak) * cirrusBand;
    color = mix(color, u_cloud * 0.98, wisp * 0.35);
  }

  // far layer: small, high, slow
  if (u_count > 5.5) {
    color = cloudPass(color, sky, p, aspect, t, 0.006, 0.10, 0.84, vec2(0.20, 0.10), 43.7, 1.0);
  }
  if (u_count > 4.5) {
    color = cloudPass(color, sky, p, aspect, t, 0.008, 0.62, 0.73, vec2(0.24, 0.12), 71.3, 0.85);
  }

  // middle layer
  if (u_count > 3.5) {
    color = cloudPass(color, sky, p, aspect, t, 0.011, 0.33, 0.60, vec2(0.34, 0.16), 17.3, 0.55);
  }
  if (u_count > 2.5) {
    color = cloudPass(color, sky, p, aspect, t, 0.013, 0.80, 0.47, vec2(0.30, 0.15), 29.9, 0.45);
  }

  // near layer: big, low, fast
  if (u_count > 1.5) {
    color = cloudPass(color, sky, p, aspect, t, 0.016, 0.05, 0.35, vec2(0.46, 0.20), 91.1, 0.15);
  }
  color = cloudPass(color, sky, p, aspect, t, 0.020, 0.48, 0.20, vec2(0.56, 0.24), 57.2, 0.0);

  gl_FragColor = vec4(color, 1.0);
}
"""


_JS = r"""
<script>
(function () {
  let P, D;
  try { P = window.parent; D = P.document; } catch (e) { return; }
  if (P.__dqSky) return; P.__dqSky = true;
  // Always light: a saved Streamlit theme choice ("System"/"Dark") can switch the app dark on a
  // computer in dark mode. Drop it once and reload so the app's own light theme applies.
  try {
    const keys = Object.keys(P.localStorage).filter(k => k.startsWith('stActiveTheme'));
    const dark = keys.some(k => !/Custom|Light/i.test(P.localStorage.getItem(k) || ''));
    if (dark && !P.sessionStorage.getItem('fxThemeFixed')) {
      keys.forEach(k => P.localStorage.removeItem(k));
      P.sessionStorage.setItem('fxThemeFixed', '1');
      P.location.reload(); return;
    }
  } catch (e) {}
  const CFG = __CFG__;
  const canvas = D.createElement('canvas');
  canvas.id = 'dq-sky';
  canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:-1;pointer-events:none;';
  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power' });
  if (!gl) { P.__dqSky = false; return; }                 // keep the CSS gradient
  D.body.prepend(canvas);
  D.body.classList.add('dq-sky');
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
    if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  let pr;
  try {
    pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, CFG.vs)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, CFG.fs));
    gl.bindAttribLocation(pr, 0, 'a_pos'); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr)); gl.useProgram(pr);
  } catch (e) { console.error('dq sky shader', e); canvas.remove(); D.body.classList.remove('dq-sky'); return; }
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const U = n => gl.getUniformLocation(pr, n);
  const hex = h => { const v = parseInt(h.replace('#', ''), 16); return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; };
  gl.uniform1f(U('u_count'), Math.max(1, Math.min(6, CFG.count)));
  gl.uniform3fv(U('u_cloud'), hex(CFG.cloudColor));
  gl.uniform3fv(U('u_skyTop'), hex(CFG.skyTopColor));
  gl.uniform3fv(U('u_skyBottom'), hex(CFG.skyBottomColor));
  const uRes = U('u_res'), uTime = U('u_time');
  const reduceMotion = P.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const t0 = performance.now(); let last = 0, drawn = false;
  function frame(now) {
    P.requestAnimationFrame(frame);
    // Paused behind the intro, except one first frame so the sky is ready the moment the blob melts away.
    const live = D.body.classList.contains('dq-entered') || D.body.classList.contains('dq-entering');
    if (D.hidden || (drawn && !live)) return;
    // While the app is busy (indexing, answering) the sky holds still, so all of the laptop's
    // power goes to the work and the frosted glass doesn't have to re-blur a moving picture.
    if (drawn && D.querySelector('[data-testid="stStatusWidget"]')) return;
    drawn = true;
    if (now - last < 42) return; last = now;                            // ~24 fps: clouds drift slowly
    const w = Math.max(1, Math.round(P.innerWidth * 0.4)), h = Math.max(1, Math.round(P.innerHeight * 0.4));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
    gl.uniform2f(uRes, w, h); gl.uniform1f(uTime, reduceMotion ? 0 : ((now - t0) / 1000) * CFG.speed);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  P.requestAnimationFrame(frame);
})();
</script>
"""

CSS = """
<style>
body.dq-sky .stApp { background: transparent !important; }
body.dq-sky, html:has(body.dq-sky) { background: transparent !important; }
</style>
"""


def render() -> None:
    import streamlit as st
    cfg = dict(SETTINGS, vs=VERTEX_SHADER, fs=FRAGMENT_SHADER)
    st.markdown(CSS, unsafe_allow_html=True)
    components.html(_JS.replace("__CFG__", json.dumps(cfg)), height=0)
