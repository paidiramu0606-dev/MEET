import html
import streamlit as st

STATUS_COLORS = {"Pending": "#D97706", "In progress": "#2563EB", "Done": "#16A34A",
                 "Delayed": "#DC2626", "Overdue": "#BE123C"}

CSS = """<style>
.hero{background:linear-gradient(120deg,#4338CA,#7C3AED 50%,#DB2777);color:#fff;padding:2rem;border-radius:20px;margin-bottom:1.2rem;box-shadow:0 8px 24px rgba(109,40,217,.25)}
.hero h1{color:#fff;margin:0;padding:0}
.card{background:linear-gradient(135deg,#fff,color-mix(in srgb,var(--c) 12%,#fff));color:#1F2937;border:1px solid color-mix(in srgb,var(--c) 30%,#fff);border-radius:14px;padding:1rem;margin-bottom:.6rem}
.badge{display:inline-block;background:var(--c);color:#fff;border-radius:999px;padding:.05rem .6rem;font-size:.75rem;margin-left:.4rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:.7rem;margin-bottom:1rem}
.tile{background:var(--c);color:#fff;border-radius:16px;padding:.9rem 1rem;box-shadow:0 6px 16px color-mix(in srgb,var(--c) 30%,transparent)}
.tile b{display:block;font-size:2rem;line-height:1.2}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#EDE9FE,#FCE7F3)}
[data-testid="stMetric"]{background:#fff;border:1px solid #DDD6FE;border-radius:14px;padding:.7rem 1rem}
.cal{width:100%;table-layout:fixed;border-collapse:separate;border-spacing:3px}
.cal th{color:#6D28D9;font-size:.8rem}
.cal td{background:#fff;border-radius:8px;vertical-align:top;height:4.6rem;padding:.25rem;font-size:.75rem;overflow:hidden}
.cal td.today{background:#EDE9FE;outline:2px solid #7C3AED}
.cal span{display:block;color:#fff;border-radius:5px;padding:0 .25rem;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
</style>"""

def apply():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(title, text):
    st.markdown(f'<div class="hero"><h1>{html.escape(title)}</h1><p>{html.escape(text)}</p></div>', unsafe_allow_html=True)

def card(title, text, color="#7C3AED", badge=""):
    tag = f'<span class="badge">{html.escape(badge)}</span>' if badge else ""
    st.markdown(f'<div class="card" style="--c:{color}"><b>{html.escape(title)}</b>{tag}<br>{html.escape(text)}</div>', unsafe_allow_html=True)

def tiles(items):
    """items: (label, value, colour)"""
    st.markdown('<div class="tiles">' + "".join(
        f'<div class="tile" style="--c:{c}">{html.escape(label)}<b>{value}</b></div>'
        for label, value, c in items) + "</div>", unsafe_allow_html=True)
