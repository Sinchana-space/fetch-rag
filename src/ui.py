"""21st.dev-style UI components for Streamlit.

21st.dev components are React + Tailwind. Streamlit renders Python, so these are
hand-built HTML/CSS equivalents of the same patterns (glow hero, bento metric
tiles, gradient-border cards, shimmer badges, animated progress) injected with
``st.markdown(unsafe_allow_html=True)``. All user/document text is HTML-escaped.
"""
from __future__ import annotations

import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

:root {
  --bg: #09090b; --panel: #111113; --panel-2: #18181b; --border: #27272a;
  --text: #fafafa; --muted: #a1a1aa; --accent: #8b5cf6; --accent-2: #06b6d4;
  --ok: #22c55e; --warn: #f59e0b; --bad: #ef4444;
}
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background:
  radial-gradient(1200px 600px at 10% -10%, rgba(139,92,246,.18), transparent 60%),
  radial-gradient(900px 500px at 110% 10%, rgba(6,182,212,.12), transparent 60%),
  var(--bg); color: var(--text); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 1150px; }
code, pre { font-family: 'JetBrains Mono', monospace !important; }

/* ---------- Hero (21st.dev "spotlight hero") ---------- */
.dq-hero { position: relative; overflow: hidden; border: 1px solid var(--border);
  border-radius: 20px; padding: 28px 32px; margin-bottom: 18px;
  background: linear-gradient(180deg, rgba(24,24,27,.85), rgba(9,9,11,.85)); }
.dq-hero::before { content: ""; position: absolute; inset: -40%;
  background: conic-gradient(from 180deg, transparent 0 70%, rgba(139,92,246,.35), rgba(6,182,212,.35), transparent);
  animation: dq-spin 9s linear infinite; filter: blur(40px); opacity: .55; }
.dq-hero > * { position: relative; }
@keyframes dq-spin { to { transform: rotate(360deg); } }
.dq-hero h1 { font-size: 2.1rem; font-weight: 800; letter-spacing: -.03em; margin: 8px 0 6px;
  background: linear-gradient(90deg, #fff, #c4b5fd 45%, #67e8f9); -webkit-background-clip: text;
  background-clip: text; color: transparent; }
.dq-hero p { color: var(--muted); margin: 0; font-size: .98rem; }

/* ---------- Shimmer badge ---------- */
.dq-badge { display: inline-flex; align-items: center; gap: 8px; padding: 4px 12px;
  border-radius: 999px; font-size: .75rem; font-weight: 600; color: #e9d5ff;
  border: 1px solid rgba(139,92,246,.45);
  background: linear-gradient(110deg, rgba(139,92,246,.15) 40%, rgba(255,255,255,.25) 50%, rgba(139,92,246,.15) 60%);
  background-size: 200% 100%; animation: dq-shimmer 3s linear infinite; }
@keyframes dq-shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
.dq-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ok);
  box-shadow: 0 0 0 0 rgba(34,197,94,.7); animation: dq-pulse 1.8s infinite; }
.dq-dot.off { background: var(--warn); animation: none; }
@keyframes dq-pulse { 70% { box-shadow: 0 0 0 8px rgba(34,197,94,0); } 100% { box-shadow: 0 0 0 0 rgba(34,197,94,0); } }

/* ---------- Bento metric tiles ---------- */
.dq-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 8px 0 18px; }
.dq-tile { position: relative; border-radius: 16px; padding: 16px 18px; background: var(--panel);
  border: 1px solid var(--border); transition: transform .2s, border-color .2s; }
.dq-tile:hover { transform: translateY(-2px); border-color: rgba(139,92,246,.6); }
.dq-tile .label { color: var(--muted); font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; }
.dq-tile .value { font-size: 1.7rem; font-weight: 700; margin-top: 4px; letter-spacing: -.02em; }
.dq-tile .sub { color: var(--muted); font-size: .78rem; margin-top: 2px; }
.dq-tile .bar { height: 3px; border-radius: 3px; margin-top: 12px;
  background: linear-gradient(90deg, var(--accent), var(--accent-2)); }

/* ---------- Gradient-border source cards ---------- */
.dq-card { position: relative; border-radius: 14px; padding: 1px; margin: 10px 0;
  background: linear-gradient(135deg, rgba(139,92,246,.6), rgba(39,39,42,1) 40%, rgba(6,182,212,.5)); }
.dq-card-inner { border-radius: 13px; background: var(--panel); padding: 14px 16px; }
.dq-card-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 8px; }
.dq-card-title { font-weight: 600; font-size: .92rem; }
.dq-idx { display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px;
  border-radius: 6px; margin-right: 8px; font-size: .75rem; font-weight: 700;
  background: rgba(139,92,246,.2); color: #c4b5fd; }
.dq-chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0 10px; }
.dq-chip { font-size: .7rem; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--border);
  color: var(--muted); font-family: 'JetBrains Mono', monospace; }
.dq-snippet { font-family: 'JetBrains Mono', monospace; font-size: .78rem; color: #d4d4d8;
  white-space: pre-wrap; max-height: 180px; overflow: auto; background: var(--panel-2);
  border-radius: 8px; padding: 10px 12px; border: 1px solid var(--border); }
.dq-conf { width: 120px; }
.dq-conf .track { height: 6px; border-radius: 6px; background: var(--panel-2); overflow: hidden; border: 1px solid var(--border); }
.dq-conf .fill { height: 100%; border-radius: 6px; }
.dq-conf .txt { font-size: .7rem; color: var(--muted); text-align: right; margin-top: 3px; }

/* ---------- Alerts ---------- */
.dq-alert { border-radius: 12px; padding: 10px 14px; font-size: .85rem; margin: 6px 0;
  border: 1px solid; }
.dq-alert.ok { border-color: rgba(34,197,94,.4); background: rgba(34,197,94,.08); color: #bbf7d0; }
.dq-alert.warn { border-color: rgba(245,158,11,.4); background: rgba(245,158,11,.08); color: #fde68a; }

/* ---------- Streamlit widget polish ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 6px; background: var(--panel); padding: 6px;
  border-radius: 14px; border: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] { border-radius: 10px; padding: 8px 16px; color: var(--muted); }
.stTabs [aria-selected="true"] { background: var(--panel-2); color: var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
[data-testid="stChatMessage"] { background: var(--panel); border: 1px solid var(--border); border-radius: 14px; }
.stProgress > div > div > div > div { background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
div.stButton > button, div.stDownloadButton > button { border-radius: 10px; border: 1px solid var(--border);
  background: var(--panel-2); color: var(--text); transition: all .2s; }
div.stButton > button:hover { border-color: var(--accent); box-shadow: 0 0 20px rgba(139,92,246,.35); color: #fff; }
[data-testid="stFileUploaderDropzone"] { border-radius: 14px; border: 1px dashed rgba(139,92,246,.5);
  background: rgba(139,92,246,.05); }
section[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--border); }

/* ---------- Floating assistant bubble ---------- */
.st-key-dq_fab { position: fixed; right: 28px; bottom: 28px; z-index: 999990; width: auto !important; }
.st-key-dq_fab [data-testid="stPopover"] > div > button,
.st-key-dq_fab button[data-testid="stPopoverButton"] {
  width: 60px; height: 60px; min-height: 60px; padding: 0; border-radius: 50%;
  border: 1px solid rgba(255,255,255,.18); color: #fff; font-size: 1.5rem;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 10px 30px rgba(139,92,246,.45), 0 0 0 0 rgba(139,92,246,.5);
  animation: dq-fab-pulse 2.6s infinite; transition: transform .2s; }
.st-key-dq_fab button:hover { transform: translateY(-2px) scale(1.05); color: #fff; }
.st-key-dq_fab button [data-testid="stIconMaterial"] { display: none; }  /* hide popover chevron */
@keyframes dq-fab-pulse { 70% { box-shadow: 0 10px 30px rgba(139,92,246,.45), 0 0 0 14px rgba(139,92,246,0); }
  100% { box-shadow: 0 10px 30px rgba(139,92,246,.45), 0 0 0 0 rgba(139,92,246,0); } }
div[data-testid="stPopoverBody"]:has(.dq-fab-head) { width: 380px; max-width: 92vw; max-height: 70vh;
  overflow: auto; border-radius: 18px; border: 1px solid var(--border); background: var(--panel); }
.dq-fab-head { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.dq-fab-avatar { width: 32px; height: 32px; border-radius: 10px; display: grid; place-items: center;
  background: linear-gradient(135deg, var(--accent), var(--accent-2)); font-size: 1rem; }
.dq-fab-title { font-weight: 700; font-size: .95rem; line-height: 1.1; }
.dq-fab-sub { color: var(--muted); font-size: .72rem; display: flex; align-items: center; gap: 6px; }
</style>
"""


def esc(x) -> str:
    return html.escape(str(x))


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def _html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def hero(title: str, subtitle: str, badge: str, online: bool) -> None:
    dot = "dq-dot" if online else "dq-dot off"
    _html(f"""<div class="dq-hero">
      <div class="dq-hero-top"><span class="dq-label">Document intelligence</span>
        <span class="dq-badge"><span class="{dot}"></span>{esc(badge)}</span></div>
      <h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>""")


def metric_tiles(items: list[tuple[str, str, str]]) -> None:
    """items: (label, value, sub-caption)."""
    tiles = "".join(
        f'<div class="dq-tile"><div class="label">{esc(l)}</div><div class="value">{esc(v)}</div>'
        f'<div class="sub">{esc(s)}</div><div class="bar"></div></div>' for l, v, s in items)
    _html(f'<div class="dq-grid">{tiles}</div>')


def _conf_color(c: float) -> str:
    return "var(--ok)" if c >= 0.6 else "var(--warn)" if c >= 0.3 else "var(--bad)"


def source_card(index: int, chunk) -> None:
    """chunk: RetrievedChunk."""
    m = chunk.metadata
    chips = [f"{m.get('file_type', '').upper()}", f"section: {m.get('section', '-')}"]
    if m.get("page"):
        chips.append(f"page {m['page']}")
    if chunk.vector_rank:
        chips.append(f"vector #{chunk.vector_rank} · sim {chunk.vector_similarity:.2f}")
    if chunk.bm25_rank:
        chips.append(f"bm25 #{chunk.bm25_rank} · {chunk.bm25_score:.2f}")
    chips.append(f"rrf {chunk.rrf_score:.4f}")
    chip_html = "".join(f'<span class="dq-chip">{esc(c)}</span>' for c in chips)
    pct = max(0.0, min(1.0, chunk.confidence)) * 100
    _html(f"""<div class="dq-card"><div class="dq-card-inner">
      <div class="dq-card-head">
        <div class="dq-card-title"><span class="dq-idx">{index}</span>{esc(m.get('filename', '?'))}</div>
        <div class="dq-conf"><div class="track"><div class="fill" style="width:{pct:.0f}%;background:{_conf_color(chunk.confidence)}"></div></div>
        <div class="txt">confidence {pct:.0f}%</div></div>
      </div>
      <div class="dq-chips">{chip_html}</div>
      <div class="dq-snippet">{esc(chunk.text)}</div>
    </div></div>""")


def fab_header(online: bool) -> None:
    dot = "dq-dot" if online else "dq-dot off"
    status = "Online · answers from your documents" if online else "Retrieval-only mode"
    _html(f"""<div class="dq-fab-head"><div class="dq-fab-avatar">✨</div>
      <div><div class="dq-fab-title">Fetch Assistant</div>
      <div class="dq-fab-sub"><span class="{dot}"></span>{esc(status)}</div></div></div>""")


APP_DOTS_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
/* =====================================================================
   Simple light glass chat: one rounded frosted sheet, title on top, chat in the middle
   ===================================================================== */
:root {
  --text: #172033; --muted: #5b6478; --line: rgba(23,32,51,.12);
  --glass: rgba(255,255,255,.46); --glass-strong: rgba(255,255,255,.72); --glass-line: rgba(255,255,255,.85);
  --accent: #3b5bdb; --panel: var(--glass); --panel-2: var(--glass-strong); --border: var(--glass-line);
  --ok: #15803d; --warn: #b45309; --bad: #b91c1c;
}
html, body, .stApp, .stApp *:not([data-testid="stIconMaterial"]):not(code):not(pre):not(.material-symbols-rounded):not(.fx-grass-t) {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif !important; }
.stApp { color: var(--text); background:
  radial-gradient(rgba(23,32,51,.05) 1px, transparent 1px) 0 0 / 20px 20px,
  radial-gradient(800px 600px at 0% 0%, #c9dcf5 0%, transparent 65%),
  radial-gradient(700px 600px at 100% 0%, #e3dcf8 0%, transparent 65%),
  radial-gradient(900px 700px at 100% 100%, #f8d9cc 0%, transparent 60%),
  radial-gradient(700px 600px at 0% 100%, #d6e9f3 0%, transparent 65%),
  #eef1f6; background-attachment: fixed; }

/* no sidebar, quiet top bar */
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"], .stAppDeployButton, [data-testid="stAppDeployButton"],
[data-testid="stDecoration"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; }

/* the glass sheet */
.block-container { max-width: min(820px, calc(100% - 32px)) !important; margin: 32px auto 48px;
  padding: 34px 40px 40px !important; border-radius: 32px;
  background: var(--glass); border: 1px solid var(--glass-line);
  -webkit-backdrop-filter: blur(24px) saturate(150%); backdrop-filter: blur(24px) saturate(150%);
  box-shadow: 0 30px 80px -36px rgba(23,32,51,.35), inset 0 1px 0 rgba(255,255,255,.9); }
p, li, label, span { color: var(--text); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: var(--muted) !important; }
h1 a, h2 a, h3 a, h4 a, [data-testid="stHeaderActionElements"] { display: none !important; }

/* header */
.dq-head { text-align: center; padding: 6px 0 22px; }
.dq-head h1 { font-size: clamp(2.3rem, 6vw, 3.2rem) !important; font-weight: 800 !important; letter-spacing: -.045em;
  margin: 14px 0 6px !important; padding: 0 !important; line-height: 1.05;
  background: linear-gradient(120deg, #172033 30%, #3b5bdb 75%, #8b5cf6); -webkit-background-clip: text;
  background-clip: text; color: transparent !important; -webkit-text-fill-color: transparent; }
.dq-head p { color: var(--muted) !important; font-size: .95rem; margin: 0 auto !important; max-width: 470px; line-height: 1.55; }
.dq-pill { display: inline-flex; align-items: center; gap: 8px; padding: 5px 13px; border-radius: 999px;
  font-size: .72rem; font-weight: 600; color: var(--text); background: var(--glass-strong); border: 1px solid var(--glass-line);
  box-shadow: 0 4px 14px -6px rgba(23,32,51,.25); }
.dq-dot { background: var(--ok); }

/* tabs -> centred segmented control */
.stTabs [role="tablist"] { justify-content: center; gap: 4px; padding: 5px !important; margin: 0 auto 14px;
  width: fit-content; border-radius: 999px; background: rgba(255,255,255,.5) !important;
  border: 1px solid var(--glass-line) !important; box-shadow: inset 0 1px 2px rgba(23,32,51,.06); }
.stTabs [role="tablist"] > :not([data-testid="stTab"]) { display: none !important; }
.stTabs [data-testid="stTab"] { border: none !important; border-radius: 999px !important; padding: 6px 18px !important;
  background: transparent !important; height: auto !important; }
.stTabs [data-testid="stTab"] p { font-size: .82rem !important; font-weight: 600; color: var(--muted) !important; }
.stTabs [data-testid="stTab"][aria-selected="true"] { background: #fff !important;
  box-shadow: 0 2px 8px -3px rgba(23,32,51,.25); }
.stTabs [data-testid="stTab"][aria-selected="true"] p { color: var(--text) !important; }

/* rounded glass surfaces */
[data-testid="stChatMessage"], .dq-tile, .dq-card-inner, [data-testid="stExpander"] details,
[data-testid="stFileUploaderDropzone"], .stDataFrame, .dq-alert {
  background: var(--glass) !important; border: 1px solid var(--glass-line) !important; border-radius: 22px !important;
  box-shadow: 0 10px 30px -22px rgba(23,32,51,.4); }
[data-testid="stChatMessage"] { padding: 14px 16px !important; }
[data-testid="stChatMessageAvatarUser"] { background: #172033 !important; border-radius: 10px !important; }
[data-testid="stChatMessageAvatarAssistant"] { background: linear-gradient(135deg, #3b5bdb, #8b5cf6) !important; border-radius: 10px !important; }
[data-testid="stChatMessageAvatarUser"] *, [data-testid="stChatMessageAvatarAssistant"] * { color: #fff !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: rgba(59,91,219,.08) !important; }
[data-testid="stChatInput"] > div { border-radius: 26px !important; background: var(--glass-strong) !important;
  border: 1px solid var(--glass-line) !important; box-shadow: 0 16px 40px -22px rgba(23,32,51,.45) !important; }
[data-testid="stChatInput"] textarea { color: var(--text) !important; font-size: .95rem !important; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted) !important; }
[data-testid="stChatInputSubmitButton"] { border-radius: 999px !important; background: var(--text) !important; }
[data-testid="stChatInputSubmitButton"] svg { color: #fff !important; }
[data-testid="stChatInputSubmitButton"]:disabled { background: rgba(23,32,51,.35) !important; }

/* tiles, cards, chips */
.dq-tile .label { color: var(--muted); text-transform: none; letter-spacing: 0; font-weight: 600; }
.dq-tile .value { color: var(--text); font-weight: 700; }
.dq-tile .sub { color: var(--muted); }
.dq-tile .bar { background: linear-gradient(90deg, #3b5bdb, #8b5cf6); opacity: .5; height: 2px; }
.dq-card { background: none; padding: 0; }
.dq-card-title { color: var(--text); }
.dq-idx { background: var(--text); color: #fff; border-radius: 8px; }
.dq-chip { border-color: var(--line); color: var(--text); background: rgba(255,255,255,.55); }
.dq-snippet { background: rgba(255,255,255,.6); color: #1f2933; border-color: var(--glass-line); border-radius: 14px; }
.dq-conf .track { background: rgba(255,255,255,.6); border-color: var(--glass-line); }
.dq-conf .txt { color: var(--muted); }
.dq-alert.ok { color: #14532d; } .dq-alert.warn { color: #78350f; }

/* buttons -> rounded glass */
div.stButton > button, div.stDownloadButton > button {
  border-radius: 999px; border: 1px solid var(--glass-line); background: var(--glass-strong); color: var(--text);
  box-shadow: 0 6px 18px -12px rgba(23,32,51,.4); transition: all .2s; }
div.stButton > button p { font-size: .82rem; font-weight: 500; }
div.stButton > button:hover { background: #fff; border-color: #fff; color: var(--text); transform: translateY(-1px);
  box-shadow: 0 10px 24px -12px rgba(23,32,51,.45); }
.st-key-dq_clear button { padding: 2px 14px; min-height: 30px; }
.stProgress > div > div > div > div { background: linear-gradient(90deg, #3b5bdb, #8b5cf6); }
h4 { font-weight: 700 !important; letter-spacing: -.02em; }

/* ---------- glass cards for content ---------- */
.dq-section-label { font-size: .74rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  color: var(--muted); margin: 4px 0 8px; }
.st-key-dq_examples button { min-height: 96px; height: 100%; border-radius: 22px !important; padding: 14px 16px !important;
  justify-content: flex-start; align-items: flex-start; text-align: left;
  background: rgba(255,255,255,.55) !important; border: 1px solid rgba(255,255,255,.9) !important;
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
  box-shadow: 0 14px 34px -22px rgba(23,32,51,.5) !important; }
.st-key-dq_examples button p { white-space: normal !important; text-align: left; font-size: .85rem !important;
  line-height: 1.45; font-weight: 500 !important; overflow: visible !important; text-overflow: clip !important; }
.st-key-dq_examples button > div, .st-key-dq_examples button span { width: 100%; justify-content: flex-start; }
.st-key-dq_examples button:hover { background: rgba(255,255,255,.8) !important; transform: translateY(-2px); }
.dq-doc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 12px; margin: 6px 0 4px; }
.dq-doc { border-radius: 22px; padding: 16px; background: rgba(255,255,255,.55); border: 1px solid rgba(255,255,255,.9);
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); box-shadow: 0 14px 34px -22px rgba(23,32,51,.5); }
.dq-doc-icon { width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; font-size: 1.1rem;
  background: rgba(255,255,255,.8); margin-bottom: 10px; }
.dq-doc-name { font-weight: 700; font-size: .88rem; color: var(--text); word-break: break-word; }
.dq-doc-meta { font-size: .75rem; color: var(--muted); margin-top: 2px; }
.dq-tile, .dq-card-inner { background: rgba(255,255,255,.55) !important;
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); }
.dq-tile { border-radius: 22px !important; }
[data-testid="stExpander"] details summary p { font-weight: 600; }
.fx-brand { display: flex; align-items: center; justify-content: center; gap: 14px; margin: 14px 0 6px; }
.fx-brand h1 { margin: 0 !important; }
.fx-grass-t { font-family: 'Bagel Fat One', 'Fredoka', 'Arial Rounded MT Bold', sans-serif !important; }
.fx-typing { display: flex; align-items: center; gap: 4px; color: var(--muted); font-size: .9rem; }
.fx-typing span { width: 6px; height: 6px; border-radius: 50%; background: #8aa0bd; animation: fx-dot 1s infinite ease-in-out; }
.fx-typing span:nth-child(2) { animation-delay: .15s; } .fx-typing span:nth-child(3) { animation-delay: .3s; margin-right: 8px; }
@keyframes fx-dot { 0%, 80%, 100% { opacity: .25; transform: translateY(0); } 40% { opacity: 1; transform: translateY(-3px); } }
.fx-grass { display: block; width: min(300px, 64vw); height: auto; margin: 2px auto 4px; }
/* no grey-out flicker while Streamlit reruns: keep content steady */
[data-stale="true"], .stale-element, [data-testid="stElementContainer"][data-stale] { opacity: 1 !important; transition: none !important; }
.fx-logo { width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center; color: #fff;
  background: linear-gradient(135deg, #f4f6f9 0%, #c3cad4 35%, #ffffff 52%, #a9b2bf 78%, #e6eaef 100%);
  border: 1px solid rgba(255,255,255,.9); box-shadow: 0 12px 26px -12px rgba(23,32,51,.55),
  inset 0 1px 0 #fff, inset 0 -2px 4px rgba(60,70,85,.18); }
.dq-doc-icon { box-shadow: inset 0 1px 0 #fff, 0 4px 10px -6px rgba(23,32,51,.45); }
:root, html, body { color-scheme: light !important; }
</style>
"""


def doc_cards(sources: dict[str, int]) -> None:
    """Indexed files as a grid of glass cards (name, type, chunk count)."""
    from src import icons
    cards = []
    for name, n in sources.items():
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        ic = icons.svg(icons.FILE_ICONS.get(ext, "file"), 20)
        cards.append(f'<div class="dq-doc"><div class="dq-doc-icon">{ic}</div>'
                     f'<div class="dq-doc-name">{esc(name)}</div>'
                     f'<div class="dq-doc-meta">{esc(ext.upper() or "FILE")} · {n} chunk{"" if n == 1 else "s"}</div></div>')
    _html(f'<div class="dq-doc-grid">{"".join(cards)}</div>')


# "Fetch" in chunky bubble letters covered in grass: the Bagel Fat One font plus an SVG filter
# (noise-displaced fuzzy edges, a bumpy grass texture lit from the top left, and a soft drop shadow).
# The live filter is costly to repaint, so the header shows a pre-rendered copy, static/fetch-title.webp.
# grass_title() is kept to regenerate that image (render it in a browser and save it with transparency).
GRASS_DEFS = (
    '<linearGradient id="fx-grass-g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#76a63e"/>'
    '<stop offset=".5" stop-color="#4a7a26"/><stop offset="1" stop-color="#2c5016"/></linearGradient>'
    '<filter id="fx-grass" x="-8%" y="-15%" width="116%" height="135%" color-interpolation-filters="sRGB">'
    '<feTurbulence type="fractalNoise" baseFrequency="1.5 0.55" numOctaves="2" seed="4" result="n"/>'
    '<feTurbulence type="fractalNoise" baseFrequency="3" numOctaves="2" seed="9" result="m"/>'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="8" xChannelSelector="R" yChannelSelector="G" result="fuzz"/>'
    '<feGaussianBlur in="fuzz" stdDeviation="6" result="soft"/>'
    '<feComposite in="soft" in2="m" operator="arithmetic" k2=".65" k3=".38" result="h"/>'
    '<feDiffuseLighting in="h" surfaceScale="7" diffuseConstant="1.2" lighting-color="#ffffff" result="dif">'
    '<feDistantLight azimuth="235" elevation="42"/></feDiffuseLighting>'
    '<feComposite in="fuzz" in2="dif" operator="arithmetic" k1="1.15" result="shade"/>'
    '<feSpecularLighting in="h" surfaceScale="7" specularConstant=".4" specularExponent="10" lighting-color="#dff2a0" result="spec">'
    '<feDistantLight azimuth="235" elevation="50"/></feSpecularLighting>'
    '<feComposite in="spec" in2="fuzz" operator="in" result="spec2"/>'
    '<feComposite in="shade" in2="spec2" operator="arithmetic" k2="1" k3=".45" result="lit"/>'
    '<feComposite in="lit" in2="fuzz" operator="in" result="body"/>'
    '<feGaussianBlur in="fuzz" stdDeviation="4" result="sb"/><feOffset in="sb" dx="0" dy="7" result="so"/>'
    '<feFlood flood-color="#1d3510" flood-opacity=".3"/><feComposite in2="so" operator="in" result="shadow"/>'
    '<feMerge><feMergeNode in="shadow"/><feMergeNode in="body"/></feMerge></filter>'
)


def grass_title(text: str) -> str:
    return (f'<svg class="fx-grass" viewBox="0 0 400 150" role="img" aria-label="{esc(text)}"><defs>{GRASS_DEFS}</defs>'
            f'<text class="fx-grass-t" x="200" y="112" text-anchor="middle" font-family="Bagel Fat One, Fredoka, Arial Rounded MT Bold, sans-serif" '
            f'font-size="112" letter-spacing="2" fill="url(#fx-grass-g)" filter="url(#fx-grass)">{esc(text)}</text></svg>')


def header(title: str, subtitle: str, status: str, online: bool) -> None:
    dot = "dq-dot" if online else "dq-dot off"
    _html(f"""<div class="dq-head"><span class="dq-pill"><span class="{dot}"></span>{esc(status)}</span>
      <div class="fx-brand" role="heading" aria-level="1"><img class="fx-grass" src="app/static/fetch-title.webp" alt="{esc(title)}" width="700" height="237" decoding="async"></div>
      <p>{esc(subtitle)}</p></div>""")


def splash() -> None:
    """Dot background + the click-to-enter 3D blob intro (see src/intro.py)."""
    from src import intro
    _html(APP_DOTS_CSS)
    intro.render()


def alert(text: str, kind: str = "ok") -> None:
    _html(f'<div class="dq-alert {esc(kind)}">{esc(text)}</div>')
