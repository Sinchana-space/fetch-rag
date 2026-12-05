"""Line icons for Fetch, from Lucide (https://lucide.dev, ISC licence, see static/icons/LICENSE).

The SVG files live in static/icons/. `svg()` returns one inline for HTML we write ourselves;
`CSS` paints icons onto Streamlit's own widgets (tabs, buttons, expanders) with CSS masks,
because those widgets only accept text labels.
"""
from __future__ import annotations

import base64
import re
from functools import lru_cache
from pathlib import Path

ICON_DIR = Path(__file__).resolve().parent.parent / "static" / "icons"


@lru_cache(maxsize=None)
def _raw(name: str) -> str:
    text = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
    text = re.sub(r'\sclass="[^"]*"', "", text)
    return re.sub(r">\s+<", "><", re.sub(r"\s+", " ", text))  # one line, so markdown leaves it alone


def svg(name: str, size: int = 18, stroke: float = 2.0, gradient: str = "fx-chrome") -> str:
    s = _raw(name)
    s = re.sub(r'width="\d+"', f'width="{size}"', s, count=1)
    s = re.sub(r'height="\d+"', f'height="{size}"', s, count=1)
    s = s.replace('stroke-width="2"', f'stroke-width="{stroke}"')
    s = s.replace('stroke="currentColor"', f'stroke="url(#{gradient})"')
    return s.replace("<svg", '<svg class="fx-ic" aria-hidden="true"', 1)


# Metallic gradients shared by every inline icon (defined once per page, see defs()).
# fx-chrome: dark-to-silver steel for light glass; fx-chrome-light: bright silver for the logo tile.
DEFS = (
    '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
    '<linearGradient id="fx-chrome" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="24" y2="24">'
    '<stop offset="0" stop-color="#9aa4b2"/><stop offset=".28" stop-color="#3d4654"/>'
    '<stop offset=".5" stop-color="#c9d0d9"/><stop offset=".72" stop-color="#4a5361"/>'
    '<stop offset="1" stop-color="#1f2630"/></linearGradient>'
    '<linearGradient id="fx-chrome-light" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="24" y2="24">'
    '<stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="#d7dde6"/>'
    '<stop offset=".55" stop-color="#ffffff"/><stop offset=".8" stop-color="#aab3c0"/>'
    '<stop offset="1" stop-color="#eef1f5"/></linearGradient>'
    '</defs></svg>'
)


def _uri(name: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(_raw(name).encode()).decode()


def _rule(selector: str, name: str, block: bool = False) -> str:
    disp = "display:block;margin:0 0 8px;width:20px;height:20px;" if block else \
           "display:inline-block;width:16px;height:16px;margin-right:8px;vertical-align:-3px;"
    return (f'{selector}::before{{content:"";{disp}background:linear-gradient(135deg,#9aa4b2 0%,#3d4654 28%,#d3d9e1 50%,#4a5361 72%,#1f2630 100%);flex:none;'
            f'-webkit-mask:url("{_uri(name)}") center/contain no-repeat;'
            f'mask:url("{_uri(name)}") center/contain no-repeat;}}')


def css() -> str:
    tab = '.stTabs [data-testid="stTab"]:nth-child({}) p'
    ex = '.st-key-dq_examples [data-testid="stColumn"]:nth-child({}) button p'
    rules = [
        _rule(tab.format(1), "message-circle"),
        _rule(tab.format(2), "folder-open"),
        _rule(tab.format(3), "chart-column"),
        _rule(".st-key-dq_btn_index_uploads button p", "upload"),
        _rule(".st-key-dq_btn_index_samples button p", "package"),
        _rule(".st-key-dq_btn_reset button p", "trash-2"),
        _rule(".st-key-dq_clear_btn button p", "eraser"),
        _rule('[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p', "search"),
        _rule(ex.format(1), "table", block=True),
        _rule(ex.format(2), "chart-column", block=True),
        _rule(ex.format(3), "file-code", block=True),
    ]
    return DEFS + "<style>\n" + "\n".join(rules) + """
.fx-ic { flex: none; }
.stTabs [data-testid="stTab"][aria-selected="true"] p::before { opacity: 1; }
</style>"""


FILE_ICONS = {"pdf": "file-text", "md": "file-type", "markdown": "file-type", "csv": "file-spreadsheet",
              "sql": "database", "txt": "file"}
