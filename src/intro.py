"""Click-to-enter intro: a shiny, iridescent 3D blob on a white screen.

* A CSS "gate" (rendered with st.markdown) covers the app from the very first paint.
* A tiny components.html iframe injects a full-screen WebGL canvas into the parent page.
  The blob is ray-marched in a fragment shader (noise-displaced sphere + thin-film
  iridescence), slowly rotates and wobbles, and ripples toward the cursor.
* Clicking the blob melts it into the cloud sky: the blob swells and turns sky-coloured while
  the white screen fades to the (already drawn) sky and the glass window fades and rises in.
  ``dq-entering`` then ``dq-entered`` go on <body>; reruns keep it entered, a refresh shows the intro again.
* No external libraries or images. Canvas is capped in size/DPR to stay light on low-end laptops.
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

GATE_CSS = """
<style>
.dq-gate { position: fixed; inset: 0; z-index: 1000000; background: #f7f7f8; }
body.dq-entering .dq-gate, body.dq-entered .dq-gate { display: none; }
body:not(.dq-entered) { overflow: hidden; }
/* the glass window waits, invisible, under the intro and glides in as the blob melts away */
.block-container { transition: opacity 1s ease, transform 1.2s cubic-bezier(.2,.8,.2,1); }
body:not(.dq-entered) .block-container { opacity: 0; transform: translateY(22px) scale(.965); }
</style>
<div class="dq-gate" aria-hidden="true"></div>
"""

INTRO_JS = r"""
<script>
(function () {
  let P, D;
  try { P = window.parent; D = P.document; } catch (e) { return; }
  try { main(); } catch (e) { console.error('dq intro failed', e); D.body.classList.add('dq-entered'); }
  function main() {
  if (D.body.classList.contains('dq-entered') || D.getElementById('dq-intro')) return;

  const css = D.createElement('style');
  css.textContent = `
    #dq-intro { position: fixed; inset: 0; z-index: 1000001; background: rgba(247,247,248,1);
      display: grid; place-items: center; transition: background-color 1.25s cubic-bezier(.4,0,.2,1); }
    #dq-intro::before { content: ""; position: absolute; inset: 0; pointer-events: none;
      background-image: radial-gradient(rgba(120,120,130,.35) 1px, transparent 1px);
      background-size: 18px 18px; transition: opacity .6s ease;
      -webkit-mask-image: radial-gradient(460px circle at center, #000, transparent);
              mask-image: radial-gradient(460px circle at center, #000, transparent); }
    #dq-intro canvas { position: relative; width: min(78vmin, 600px); height: min(78vmin, 600px);
      transition: transform 1.4s cubic-bezier(.22,.7,.2,1), opacity 1.1s ease .25s; will-change: transform; }
    #dq-intro .dq-shadow { position: absolute; top: calc(50% + min(78vmin,600px) * .27);
      width: min(30vmin, 230px); height: 26px; border-radius: 50%;
      background: radial-gradient(closest-side, rgba(70,90,140,.20), transparent);
      filter: blur(6px); transition: opacity .4s; }
    #dq-intro.dq-hover canvas { cursor: pointer; }
    #dq-intro.dq-out { background-color: rgba(247,247,248,0); pointer-events: none; }
    #dq-intro.dq-out::before, #dq-intro.dq-out .dq-shadow { opacity: 0; }
    #dq-intro.dq-out canvas { transform: scale(2.4); opacity: 0; }`;
  D.head.appendChild(css);

  const wrap = D.createElement('div'); wrap.id = 'dq-intro';
  const shadow = D.createElement('div'); shadow.className = 'dq-shadow';
  const canvas = D.createElement('canvas');
  canvas.setAttribute('aria-label', 'Click the blob to enter');
  wrap.appendChild(shadow); wrap.appendChild(canvas); D.body.appendChild(wrap);

  function enter() {
    D.body.classList.add('dq-entering');            // sky starts moving under the white screen
    wrap.classList.add('dq-out');                   // white fades to sky, blob swells and dissolves
    setTimeout(() => D.body.classList.add('dq-entered'), 280);   // glass window glides in
    setTimeout(() => { running = false; wrap.remove(); css.remove(); D.body.classList.remove('dq-entering'); }, 1700);
  }

  const gl = canvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true });
  let running = true;
  if (!gl) { // no WebGL: plain CSS orb, still click-to-enter
    canvas.style.borderRadius = '50%'; canvas.style.width = canvas.style.height = '220px';
    canvas.style.background = 'radial-gradient(circle at 35% 30%, #fff, #ffc8ef 30%, #b9a8ff 55%, #38e1ff 80%)';
    canvas.style.cursor = 'pointer'; canvas.onclick = enter; return;
  }

  const VS = 'attribute vec2 p; void main(){ gl_Position = vec4(p,0.,1.); }';
  const FS = `
precision highp float;
uniform vec2 uRes; uniform float uTime; uniform vec3 uMouse; uniform float uEnergy; uniform float uBurst;

vec3 mod289(vec3 x){return x-floor(x*(1./289.))*289.;}
vec4 mod289(vec4 x){return x-floor(x*(1./289.))*289.;}
vec4 permute(vec4 x){return mod289(((x*34.)+1.)*x);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-.85373472095314*r;}
float snoise(vec3 v){
  const vec2 C=vec2(1./6.,1./3.); const vec4 D=vec4(0.,.5,1.,2.);
  vec3 i=floor(v+dot(v,C.yyy)); vec3 x0=v-i+dot(i,C.xxx);
  vec3 g=step(x0.yzx,x0.xyz); vec3 l=1.-g; vec3 i1=min(g.xyz,l.zxy); vec3 i2=max(g.xyz,l.zxy);
  vec3 x1=x0-i1+C.xxx; vec3 x2=x0-i2+C.yyy; vec3 x3=x0-D.yyy; i=mod289(i);
  vec4 p=permute(permute(permute(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
  float n_=.142857142857; vec3 ns=n_*D.wyz-D.xzx; vec4 j=p-49.*floor(p*ns.z*ns.z);
  vec4 x_=floor(j*ns.z); vec4 y_=floor(j-7.*x_); vec4 x=x_*ns.x+ns.yyyy; vec4 y=y_*ns.x+ns.yyyy;
  vec4 h=1.-abs(x)-abs(y); vec4 b0=vec4(x.xy,y.xy); vec4 b1=vec4(x.zw,y.zw);
  vec4 s0=floor(b0)*2.+1.; vec4 s1=floor(b1)*2.+1.; vec4 sh=-step(h,vec4(0.));
  vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy; vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
  vec3 p0=vec3(a0.xy,h.x); vec3 p1=vec3(a0.zw,h.y); vec3 p2=vec3(a1.xy,h.z); vec3 p3=vec3(a1.zw,h.w);
  vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
  p0*=norm.x; p1*=norm.y; p2*=norm.z; p3*=norm.w;
  vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.); m=m*m;
  return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
}
mat3 rotY(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}
mat3 rotX(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}

float R(){ return .8*(1.+uBurst*.35); }
// Liquid surface: slow, smooth, layered waves bent by one noise field (domain warping),
// so the shape flows like a drop of water instead of jittering.
float map(vec3 p){
  float t=uTime*.55;
  vec3 q=rotY(t*.32)*rotX(sin(t*.21)*.35)*p;
  float w=snoise(q*.85+vec3(0.,t*.28,t*.17));                       // big, slow warp
  vec3 r=q+.42*w;
  float d=.055*sin(r.x*2.3+t*1.1)*sin(r.y*1.9-t*.8)
         +.045*sin(r.z*2.1+r.y*1.3+t*.9)
         +.05*w;
  vec3 dm=p-uMouse; float near=exp(-dot(dm,dm)*4.);                   // soft ripple toward cursor
  d+=uEnergy*near*(.13+.045*sin(uTime*7.-length(dm)*13.));
  d+=uBurst*.12*sin(r.x*3.+r.y*2.+uTime*5.);                          // wobble as it melts
  return length(p)-R()-d;
}
vec3 nrm(vec3 p){ const vec2 k=vec2(1.,-1.); float e=.006;             // smooth tetrahedral normal
  return normalize(k.xyy*map(p+k.xyy*e)+k.yyx*map(p+k.yyx*e)+k.yxy*map(p+k.yxy*e)+k.xxx*map(p+k.xxx*e)); }
vec3 env(vec3 d){                                                     // soft studio sky the drop reflects
  vec3 c=mix(vec3(.80,.86,.96),vec3(.99,.995,1.),smoothstep(-.6,.8,d.y));
  c+=vec3(1.)*smoothstep(.55,.95,dot(d,normalize(vec3(-.45,.75,.5))))*.55;  // window light
  c+=vec3(.75,.85,1.)*smoothstep(.6,1.,dot(d,normalize(vec3(.7,-.15,.6))))*.25;
  return c;
}

void main(){
  vec2 uv=(gl_FragCoord.xy*2.-uRes)/uRes.y;
  float pix=2./uRes.y;
  vec3 ro=vec3(0.,0.,3.2), rd=normalize(vec3(uv,-1.9));
  float t=0., hit=0., md=1e3, mt=0.;
  float bound=R()+.5;
  float b=dot(ro,rd), c=dot(ro,ro)-bound*bound, h=b*b-c;
  if(h<0.){ gl_FragColor=vec4(0.); return; }
  t=-b-sqrt(h);
  for(int i=0;i<64;i++){
    float d=map(ro+rd*t);
    if(d<md){md=d;mt=t;}
    if(d<.0008){hit=1.;break;}
    t+=d*.85; if(t>6.) break;
  }
  float cov=hit>.5?1.:1.-smoothstep(0.,pix*1.6*mt/1.9,md);          // anti-aliased silhouette
  if(cov<=0.){ gl_FragColor=vec4(0.); return; }
  vec3 p=ro+rd*(hit>.5?t:mt), n=nrm(p), v=-rd;
  float ndv=max(dot(n,v),0.);
  float fres=.04+.96*pow(1.-ndv,4.);
  vec3 refl=env(reflect(rd,n));
  vec3 refr=env(refract(rd,n,.75));
  vec3 body=refr*vec3(.86,.93,1.)+vec3(.05,.08,.14)*(1.-ndv);         // clear water, faint blue depth
  vec3 col=mix(body,refl,fres);
  vec3 q=rotY(uTime*.18)*p;
  float film=.35*snoise(q*.8+uTime*.08)+(1.-ndv)*1.4;
  vec3 irid=.5+.5*cos(6.2831*(film+vec3(0.,.33,.67)));               // soft thin-film sheen on the rim
  col=mix(col,col*.55+irid*.6,smoothstep(.25,1.,1.-ndv)*.45);
  vec3 L1=normalize(vec3(-.5,.7,.6)), L2=normalize(vec3(.7,-.2,.5));
  vec3 hv=normalize(L1+v);
  col+=vec3(1.)*(pow(max(dot(n,hv),0.),120.)*1.1+pow(max(dot(n,hv),0.),14.)*.12);
  col+=vec3(.85,.95,1.)*pow(max(dot(n,normalize(L2+v)),0.),50.)*.35;
  col+=vec3(.9,.95,1.)*pow(max(dot(-refract(rd,n,.75),L1),0.),6.)*.12;  // caustic glow inside
  vec3 sky=mix(vec3(.55,.75,.91),vec3(.98,.97,.95),.35);               // melt toward the cloud sky
  col=mix(col,sky,smoothstep(0.,.9,uBurst)*.7);
  float a=cov*(1.-smoothstep(.3,1.,uBurst));
  gl_FragColor=vec4(col*a,a);
}`;

  function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s)); return s; }
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog); gl.useProgram(prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const U = n => gl.getUniformLocation(prog, n);
  const uRes = U('uRes'), uTime = U('uTime'), uMouse = U('uMouse'), uEnergy = U('uEnergy'), uBurst = U('uBurst');

  function resize() {
    const dpr = Math.min(P.devicePixelRatio || 1, 2);               // crisp on high-DPI screens
    const css = canvas.getBoundingClientRect().width || 500;
    const px = Math.round(Math.min(css * dpr, 1000));                // capped so laptops stay smooth
    if (canvas.width !== px) { canvas.width = canvas.height = px; gl.viewport(0, 0, px, px); }
  }
  P.addEventListener('resize', resize);

  // cursor -> 3D point on the blob's front; energy rises with movement and decays
  let mx = 0, my = 0, tx = 0, ty = 0, energy = 0, overBlob = false, burst = 0, bursting = false;
  function toLocal(e) {
    const r = canvas.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * 2 - 1, y = -(((e.clientY - r.top) / r.height) * 2 - 1);
    return [x * 1.68, y * 1.68];                                      // canvas uv -> world (cam fov)
  }
  wrap.addEventListener('pointermove', e => {
    const [x, y] = toLocal(e);
    const moved = Math.hypot(x - tx, y - ty);
    tx = x; ty = y;
    const dist = Math.hypot(x, y);
    overBlob = dist < 0.9;
    wrap.classList.toggle('dq-hover', overBlob);
    if (dist < 1.6) energy = Math.min(1, energy + moved * 1.8);
  });
  canvas.addEventListener('click', e => {
    const [x, y] = toLocal(e);
    if (Math.hypot(x, y) < 0.95 && !bursting) { bursting = true; energy = 1; setTimeout(enter, 120); }
  });

  const t0 = performance.now();
  function frame(now) {
    if (!running) return;
    if (D.hidden) { P.requestAnimationFrame(frame); return; }
    resize();
    const t = (now - t0) / 1000;
    mx += (tx - mx) * 0.08; my += (ty - my) * 0.08;
    energy *= 0.975;
    if (bursting) burst = Math.min(1, burst + 0.022);
    const z = Math.sqrt(Math.max(0, 0.9 - mx * mx - my * my)) * 0.9;
    gl.uniform2f(uRes, canvas.width, canvas.height);
    gl.uniform1f(uTime, t);
    gl.uniform3f(uMouse, mx, my, z);
    gl.uniform1f(uEnergy, energy);
    gl.uniform1f(uBurst, burst);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    P.requestAnimationFrame(frame);
  }
  P.requestAnimationFrame(frame);
  }
})();
</script>
"""


def render() -> None:
    st.markdown(GATE_CSS, unsafe_allow_html=True)
    components.html(INTRO_JS, height=0)
