"""Hero-style panel for the floating ✨ assistant.

Layout and look (our own wording): a large rounded window, dark at the top and glowing
blue toward the bottom, faint wave lines, a big headline, a frosted question box with
sample-question chips and a dark "Ask" button, and the conversation underneath.

An animated cloud layer is drawn with a small WebGL shader (plain JS, no libraries) that
is injected into the panel only while it is open. It renders at half resolution, stops
when the panel closes or the tab is hidden, and is skipped if WebGL is unavailable.
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

# short chip label -> full question sent to the assistant
CHIPS = {
    "Loan status column": "Which column stores the loan status, and what values can it take?",
    "Q3 net interest income": "What was net interest income in Q3 2024 and how did it change?",
    "SQL: spend by segment": "Write a SQL query for total transaction amount per customer segment.",
}

CSS = """
<style>
/* the bubble's popover becomes a large hero window */
div[data-testid="stPopoverBody"]:has(.dq-hp-hero) {
  width: min(900px, 94vw) !important; max-width: 94vw !important; max-height: 86vh; overflow: auto;
  padding: 0 !important; border-radius: 28px !important; border: 1px solid rgba(120,170,255,.35) !important;
  background:
    radial-gradient(120% 70% at 50% 108%, #f4f9ff 0%, #bcdcff 14%, #5b9dff 30%, #2b5fe0 44%, rgba(22,40,120,.55) 60%, transparent 76%),
    radial-gradient(60% 40% at 20% 75%, rgba(80,90,255,.55), transparent 70%),
    #04060c !important;
  box-shadow: 0 40px 90px -30px rgba(10,30,90,.7) !important; position: relative; }
div[data-testid="stPopoverBody"]:has(.dq-hp-hero) > div { position: relative; z-index: 1; padding: 0 34px; }
.dq-hp-canvas { position: absolute !important; left: 0; top: 0; width: 100%; height: 560px; z-index: 0 !important;
  pointer-events: none; opacity: .9; border-radius: 28px 28px 0 0; }
.dq-hp-waves { position: absolute; left: 0; right: 0; top: 420px; height: 140px; z-index: 0; pointer-events: none; }

.dq-hp-hero { text-align: center; padding: 44px 0 20px; }
.dq-hp-hero a, .dq-hp-hero [data-testid="stHeaderActionElements"] { display: none !important; }
.dq-hp-hero .dq-hp-mark { width: 22px; height: 22px; border-radius: 50%; border: 2px solid rgba(255,255,255,.85);
  margin: 0 auto 26px; box-shadow: 0 0 18px rgba(120,170,255,.6); }
.dq-hp-hero h2, .dq-hp-hero h2 * { color: #fff !important; -webkit-text-fill-color: #fff !important; background: none !important; font-size: clamp(1.9rem, 4.2vw, 2.9rem) !important; font-weight: 500 !important;
  letter-spacing: -.03em; margin: 0 0 10px !important; padding: 0 !important; }
.dq-hp-hero p { color: rgba(255,255,255,.66) !important; font-size: .9rem; max-width: 460px; margin: 0 auto !important; line-height: 1.5; }

/* frosted question box */
.st-key-dq_hp_box { max-width: 600px; margin: 6px auto 0; padding: 14px 16px 12px; border-radius: 22px;
  background: rgba(236,243,255,.78); border: 1px solid rgba(255,255,255,.85);
  -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px);
  box-shadow: 0 24px 50px -18px rgba(20,50,140,.55), inset 0 1px 0 #fff; }
.st-key-dq_hp_box [data-testid="stForm"] { border: none; padding: 0; }
.st-key-dq_hp_box textarea { background: transparent !important; border: none !important; box-shadow: none !important;
  color: #14202e !important; font-size: .95rem; min-height: 78px !important; padding: 4px 2px !important; }
.st-key-dq_hp_box textarea::placeholder { color: #6b7a90 !important; }
.st-key-dq_hp_box [data-baseweb="textarea"], .st-key-dq_hp_box [data-baseweb="textarea"] *,
.st-key-dq_hp_box [data-baseweb="base-input"], .st-key-dq_hp_box [data-testid="stTextArea"] > div {
  background: transparent !important; border-color: transparent !important; box-shadow: none !important; }
.st-key-dq_hp_box textarea { resize: none !important; }
.st-key-dq_hp_box [data-testid="InputInstructions"] { display: none; }
.st-key-dq_hp_row { align-items: center; gap: 8px !important; }
.st-key-dq_hp_row button { border-radius: 999px !important; border: 1px solid rgba(20,32,46,.12) !important;
  background: rgba(255,255,255,.7) !important; color: #334155 !important; padding: 4px 12px !important; min-height: 30px !important; }
.st-key-dq_hp_row button p { font-size: .74rem !important; color: #334155 !important; }
.st-key-dq_hp_row button:hover { background: #fff !important; }
.st-key-dq_hp_row > :last-child, .st-key-dq_hp_row .st-key-dq_hp_ask { margin-left: auto !important; }
.st-key-dq_hp_row .st-key-dq_hp_ask button { background: linear-gradient(135deg, #0b0f1a, #2a2f45) !important;
  border-color: transparent !important; padding: 6px 22px !important; }
.st-key-dq_hp_row .st-key-dq_hp_ask button p { color: #fff !important; font-size: .82rem !important; }

/* conversation under the hero */
.dq-hp-note { text-align: center; color: #1e3a8a !important; font-size: .78rem; margin: 26px 0 10px; }
.dq-hp-note::before { content: "•"; margin-right: 8px; }
.st-key-dq_hp_thread { max-width: 640px; margin: 8px auto 28px; }
.st-key-dq_hp_thread [data-testid="stChatMessage"] { background: rgba(255,255,255,.82) !important;
  border: 1px solid rgba(255,255,255,.95) !important; border-radius: 18px !important; }
.st-key-dq_hp_thread [data-testid="stChatMessage"] * { color: #14202e; }
</style>
"""

WAVES_SVG = """<svg class="dq-hp-waves" viewBox="0 0 900 140" preserveAspectRatio="none" aria-hidden="true">
  <path d="M0 90 C 150 40, 300 130, 450 80 S 750 30, 900 85" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/>
  <path d="M0 105 C 180 70, 320 140, 480 95 S 760 60, 900 100" fill="none" stroke="rgba(255,255,255,.25)" stroke-width="1"/>
  <path d="M0 70 C 200 120, 380 30, 560 75 S 800 120, 900 65" fill="none" stroke="rgba(160,200,255,.3)" stroke-width="1"/>
</svg>"""

SHADER_JS = r"""
<script>
(function () {
  let P, D;
  try { P = window.parent; D = P.document; } catch (e) { return; }
  if (P.__dqHeroPanel) return; P.__dqHeroPanel = true;

  const FS = `
precision mediump float;
uniform vec2 uRes; uniform float uTime;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float v=0., a=.5; mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<5;i++){ v+=a*noise(p); p=m*p; a*=.5; } return v; }
void main(){
  vec2 uv = gl_FragCoord.xy / uRes;                 // y=0 at the bottom
  vec2 p = uv * vec2(uRes.x / uRes.y, 1.) * 2.6;
  float t = uTime * .045;
  vec2 q = vec2(fbm(p + vec2(t, 0.)), fbm(p + vec2(-t*.7, 1.7)));
  float n = fbm(p + 1.8*q + vec2(t*1.4, -t*.3));
  float band = smoothstep(.95, .25, uv.y) * smoothstep(-.05, .25, uv.y);   // clouds live in the glow
  float c = smoothstep(.42, .9, n) * band;
  vec3 col = mix(vec3(.45,.66,1.), vec3(1.), smoothstep(.5, 1., n));
  float a = c * .55;
  gl_FragColor = vec4(col * a, a);
}`;
  const VS = 'attribute vec2 p; void main(){ gl_Position = vec4(p,0.,1.); }';

  function attach(body) {
    const canvas = D.createElement('canvas');
    canvas.className = 'dq-hp-canvas';
    const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
    if (!gl) return;                                  // no WebGL: CSS glow only
    body.prepend(canvas);
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(pr); gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const uRes = gl.getUniformLocation(pr, 'uRes'), uTime = gl.getUniformLocation(pr, 'uTime');
    const t0 = performance.now();
    function frame(now) {
      if (!canvas.isConnected) return;               // panel closed -> stop for good
      if (!D.hidden) {
        const w = Math.max(1, Math.round(canvas.clientWidth * .5)), h = Math.max(1, Math.round(canvas.clientHeight * .5));
        if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
        gl.uniform2f(uRes, w, h); gl.uniform1f(uTime, (now - t0) / 1000);
        gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      P.requestAnimationFrame(frame);
    }
    P.requestAnimationFrame(frame);
  }

  function scan() {
    D.querySelectorAll('[data-testid="stPopoverBody"]').forEach(b => {
      if (b.querySelector('.dq-hp-hero') && !b.querySelector(':scope > .dq-hp-canvas')) attach(b);
    });
  }
  new P.MutationObserver(scan).observe(D.body, { childList: true, subtree: true });
  scan();
})();
</script>
"""


def inject() -> None:
    """Call once per run, outside the popover: styles + the shader loader."""
    st.markdown(CSS, unsafe_allow_html=True)
    components.html(SHADER_JS, height=0)


def hero(online: bool) -> None:
    sub = ("Search your reports, data dictionaries and SQL schemas. Every answer cites its sources."
           if online else "Retrieval-only mode: add an API key to get written answers.")
    st.markdown(f"""{WAVES_SVG}<div class="dq-hp-hero"><div class="dq-hp-mark"></div>
      <h2>Ask your documents anything</h2><p>{sub}</p></div>""", unsafe_allow_html=True)
