"""Box and flow-diagram components used by the tax screens (T4, T6, T8, invoice generator).

Plain HTML and CSS, no scripts, so they render the same on the web and on a phone: boxes sit in a row on a wide
screen and stack with a down arrow on a narrow one. Every text is escaped here, callers pass plain text.
"""
from __future__ import annotations

import html
from typing import Iterable, Optional, Sequence

import streamlit as st

_CSS = """
<style>
.fx{font-family:inherit;color:#0F172A;margin:6px 0 14px 0}
.fx *{box-sizing:border-box}
.fx-lane{border:1px solid #CBD5E1;border-radius:14px;background:#fff;overflow:hidden;margin:0 0 14px 0}
.fx-head{padding:9px 14px;color:#fff;font-weight:700;font-size:.92rem;letter-spacing:.02em;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.fx-head small{font-weight:500;opacity:.9}
.fx-row{display:flex;flex-wrap:wrap;gap:0;padding:12px;align-items:stretch}
.fx-box{flex:1 1 190px;min-width:170px;border:1px solid #CBD5E1;border-left:5px solid #0E7C86;border-radius:10px;padding:9px 11px;background:#F8FAFC;position:relative;margin:0 22px 10px 0}
.fx-box:last-child{margin-right:0}
.fx-box:not(:last-child)::after{content:"\\2192";position:absolute;right:-20px;top:50%;transform:translateY(-50%);color:#0E7C86;font-size:1.25rem;font-weight:700}
.fx-n{display:inline-block;background:#0B1F3A;color:#fff;border-radius:999px;min-width:22px;height:22px;line-height:22px;text-align:center;font-size:.75rem;font-weight:700;margin-right:6px}
.fx-t{font-weight:700;font-size:.9rem;color:#0B1F3A}
.fx-b{font-size:.86rem;color:#334155;margin-top:5px;line-height:1.35}
.fx-s{font-size:.74rem;margin-top:6px}
.fx-s a{color:#0E7C86;text-decoration:underline}
.fx-na .fx-box::after{display:none}
.fx-na .fx-box{margin-right:10px}
.fx-wide .fx-box{flex:1 1 300px}
.fx-ok{border-left-color:#15803D;background:#F0FDF4}
.fx-warn{border-left-color:#B45309;background:#FFFBEB}
.fx-stop{border-left-color:#B91C1C;background:#FEF2F2}
.fx-gold{border-left-color:#C9A227;background:#FEFCE8}
.fx-navy{border-left-color:#0B1F3A;background:#EFF4FA}
.fx-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin:6px 0 12px 0}
.fx-tile{border:1px solid #CBD5E1;border-radius:12px;background:#fff;padding:10px 12px}
.fx-tile .k{font-size:.72rem;color:#64748B;text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.fx-tile .v{font-size:1.35rem;font-weight:700;color:#0B1F3A;margin-top:2px}
.fx-tile .h{font-size:.76rem;color:#64748B;margin-top:3px}
.fx-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;margin:6px 0 12px 0}
.fx-fbox{border:2px solid #0B1F3A;border-radius:6px;background:#fff;padding:6px 9px}
.fx-fbox .id{display:inline-block;background:#0B1F3A;color:#fff;font-weight:700;font-size:.74rem;padding:1px 7px;border-radius:4px;margin-right:6px}
.fx-fbox .l{font-size:.78rem;color:#334155}
.fx-fbox .a{font-size:1.02rem;font-weight:700;color:#0F172A;text-align:right;margin-top:3px}
.fx-dec{display:flex;flex-wrap:wrap;gap:10px;padding:12px;align-items:stretch}
.fx-out{flex:1 1 230px;border-radius:10px;padding:10px 12px;font-size:.88rem}
.fx-yes{background:#F0FDF4;border:1px solid #15803D}
.fx-no{background:#FFFBEB;border:1px solid #B45309}
.fx-chk{display:flex;gap:8px;align-items:flex-start;border:1px solid #CBD5E1;border-radius:8px;padding:7px 10px;background:#fff;margin:0 0 6px 0;font-size:.86rem}
.fx-chk b{min-width:20px;text-align:center}
.fx-chk.ok{border-color:#15803D;background:#F0FDF4}.fx-chk.warn{border-color:#B45309;background:#FFFBEB}.fx-chk.err{border-color:#B91C1C;background:#FEF2F2}
@media (max-width:640px){
 .fx-box{margin:0 0 22px 0;flex-basis:100%}
 .fx-na .fx-box{margin:0 0 10px 0}
 .fx-box:not(:last-child)::after{content:"\\2193";right:auto;left:50%;top:auto;bottom:-22px;transform:translateX(-50%)}
}
</style>
"""

_TONES = {"": "", "ok": "fx-ok", "warn": "fx-warn", "stop": "fx-stop", "gold": "fx-gold", "navy": "fx-navy"}
HEAD_COL = {"india": "linear-gradient(90deg,#B45309,#0B1F3A)", "oman": "linear-gradient(90deg,#B91C1C,#0B1F3A)", "navy": "#0B1F3A", "teal": "#0E7C86"}


def _e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def _src(src: Optional[Sequence[str]]) -> str:
    if not src:
        return ""
    label, url = src[0], (src[1] if len(src) > 1 else "")
    if url and str(url).startswith("http"):
        return f'<div class="fx-s">Source: <a href="{_e(url)}" target="_blank" rel="noopener">{_e(label)}</a></div>'
    return f'<div class="fx-s">Source: {_e(label)}</div>'


def box_html(step: dict, number: Optional[int] = None) -> str:
    n = f'<span class="fx-n">{number}</span>' if number is not None else ""
    body = f'<div class="fx-b">{_e(step.get("body", ""))}</div>' if step.get("body") else ""
    return f'<div class="fx-box {_TONES.get(step.get("tone", ""), "")}"><div class="fx-t">{n}{_e(step.get("title", ""))}</div>{body}{_src(step.get("src"))}</div>'


def lane_html(title: str, sub: str, steps: Iterable[dict], head: str = "navy", numbered: bool = True, arrows: bool = True, wide: bool = False) -> str:
    boxes = "".join(box_html(s, i if numbered else None) for i, s in enumerate(steps, 1))
    return (f'<div class="fx-lane"><div class="fx-head" style="background:{HEAD_COL.get(head, head)}"><span>{_e(title)}</span><small>{_e(sub)}</small></div>'
            f'<div class="fx-row{"" if arrows else " fx-na"}{" fx-wide" if wide else ""}">{boxes}</div></div>')


def lane(title: str, sub: str, steps: Iterable[dict], head: str = "navy", numbered: bool = True, arrows: bool = True, wide: bool = False) -> None:
    st.html(_CSS + f'<div class="fx">{lane_html(title, sub, steps, head, numbered, arrows, wide)}</div>')


def tiles_html(items: Iterable[tuple]) -> str:
    out = ""
    for it in items:
        k, v = it[0], it[1]
        h = it[2] if len(it) > 2 else ""
        out += f'<div class="fx-tile"><div class="k">{_e(k)}</div><div class="v">{_e(v)}</div>' + (f'<div class="h">{_e(h)}</div>' if h else "") + "</div>"
    return f'<div class="fx-grid">{out}</div>'


def tiles(items: Iterable[tuple]) -> None:
    st.html(_CSS + f'<div class="fx">{tiles_html(items)}</div>')


def form_boxes_html(items: Iterable[tuple]) -> str:
    """Return-form style boxes: (box id, description, amount text)."""
    out = "".join(f'<div class="fx-fbox"><span class="id">{_e(i)}</span><span class="l">{_e(l)}</span><div class="a">{_e(a)}</div></div>' for i, l, a in items)
    return f'<div class="fx-form">{out}</div>'


def form_boxes(items: Iterable[tuple]) -> None:
    st.html(_CSS + f'<div class="fx">{form_boxes_html(items)}</div>')


def decision_html(title: str, sub: str, conditions: Sequence[str], yes: str, no: str, src: Optional[Sequence[str]] = None, head: str = "india") -> str:
    boxes = "".join(box_html(dict(title=c, tone="navy"), i) for i, c in enumerate(conditions, 1))
    foot = f'<div style="padding:0 12px 10px 12px">{_src(src)}</div>' if src else ""
    return (f'<div class="fx-lane"><div class="fx-head" style="background:{HEAD_COL.get(head, head)}"><span>{_e(title)}</span><small>{_e(sub)}</small></div>'
            f'<div class="fx-row">{boxes}</div>'
            f'<div class="fx-dec"><div class="fx-out fx-yes"><b>All conditions met</b><br>{_e(yes)}</div><div class="fx-out fx-no"><b>Any condition not met</b><br>{_e(no)}</div></div>'
            f'{foot}</div>')


def decision(title: str, sub: str, conditions: Sequence[str], yes: str, no: str, src: Optional[Sequence[str]] = None, head: str = "india") -> None:
    st.html(_CSS + f'<div class="fx">{decision_html(title, sub, conditions, yes, no, src, head)}</div>')


def checks_html(items: Iterable[tuple]) -> str:
    """Compliance check list: (level ok|warn|err, text)."""
    mark = {"ok": "&#10003;", "warn": "!", "err": "&#10007;"}
    return "".join(f'<div class="fx-chk {lv}"><b>{mark.get(lv, "")}</b><span>{_e(tx)}</span></div>' for lv, tx in items)


def checks(items: Iterable[tuple]) -> None:
    st.html(_CSS + f'<div class="fx">{checks_html(items)}</div>')


def raw(inner_html: str) -> None:
    """Wrap already-built flow html (from the *_html helpers) with the shared style."""
    st.html(_CSS + f'<div class="fx">{inner_html}</div>')
