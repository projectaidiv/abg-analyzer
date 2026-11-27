"""الموقع الرئيسي — شغّله بالأمر:  streamlit run app.py"""
import html
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

import tree_model
from abg_engine import (
    AG_NORMAL_HIGH,
    HCO3_HIGH,
    HCO3_LOW,
    LIMITS,
    PACO2_HIGH,
    PACO2_LOW,
    PAO2_HIGH,
    PAO2_LOW,
    PH_HIGH,
    PH_LOW,
    analyze,
)
from differential import differential
from explain import build_steps, headline
from translations import EXAMPLES, TEXTS

ASSETS = Path(__file__).parent / "assets"
try:
    _icon = Image.open(ASSETS / "logo.png")
except Exception:  # لو الملف مش موجود لأي سبب
    _icon = "🫁"
try:
    LOGO_SVG = (ASSETS / "logo.svg").read_text(encoding="utf-8").replace('width="128" height="128"', "")
except Exception:
    LOGO_SVG = "🫁"

st.set_page_config(page_title="ABG Analyzer", page_icon=_icon, layout="wide", initial_sidebar_state="collapsed")

# ------------------------------------------------------------------ اللغة
if "lang_choice" not in st.session_state:
    st.session_state["lang_choice"] = "العربية"
top_l, top_r = st.columns([5, 3])
with top_r:
    lang_col, theme_col = st.columns(2)
    with lang_col:
        lang_choice = st.radio("lang", ["العربية", "English"], horizontal=True, label_visibility="collapsed", key="lang_choice")
lang = "ar" if lang_choice == "العربية" else "en"
T = TEXTS[lang]
RTL = T["dir"] == "rtl"
with theme_col:
    DARK = st.toggle("🌙 " + T["dark_mode"], key="dark_mode", value=False)

# ------------------------------------------------------------------ الشكل (CSS)
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
:root{--bg:#F3F6FA;--panel:#FFFFFF;--panel2:#EEF3F8;--line:#D8E1EB;--text:#0F172A;--muted:#5A6B7D;
--teal:#0D9488;--cyan:#0891B2;--green:#059669;--amber:#D97706;--orange:#EA580C;--red:#DC2626;--shadow:rgba(15,23,42,.08);}
html,body,.stApp,[class*="css"],button,input,label,p,li,h1,h2,h3,h4,td,th{font-family:'IBM Plex Sans Arabic','Segoe UI',sans-serif;}
.stApp{background:radial-gradient(1200px 500px at 85% -10%,rgba(13,148,136,.07),transparent 60%),var(--bg);}
header[data-testid="stHeader"],[data-testid="stDecoration"]{display:none !important;}
[data-testid="stToolbar"],[data-testid="stDeployButton"],#MainMenu{display:none !important;}
.block-container{padding-top:1.6rem;max-width:1280px;}
.mono{font-family:'JetBrains Mono',monospace;direction:ltr;unicode-bidi:isolate;}
.topbar{display:flex;align-items:center;gap:.9rem;padding:.2rem 0 1rem;border-bottom:1px solid var(--line);margin-bottom:1rem;}
.logo{width:50px;height:50px;flex:none;}
.logo svg{width:100%;height:100%;display:block;border-radius:13px;box-shadow:0 4px 14px -6px rgba(13,148,136,.7);}
.brand{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:1.45rem;letter-spacing:.06em;color:var(--text);direction:ltr;}
.brand span{color:var(--teal);}
.tag{color:var(--muted);font-size:.9rem;margin-top:-.15rem;}
.sub{color:var(--muted);margin:.2rem 0 1rem;}
.panel{box-shadow:0 1px 2px var(--shadow);background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:1rem 1.1rem;margin-bottom:.9rem;}
.panel h4{margin:0 0 .7rem;font-size:.8rem;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);font-weight:600;}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:.7rem;margin-bottom:.9rem;}
.tile{box-shadow:0 1px 2px var(--shadow);background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:.8rem .9rem;position:relative;overflow:hidden;}
.tile:before{content:"";position:absolute;inset:0 auto 0 0;width:4px;background:var(--c,var(--green));}
.tile .l{color:var(--muted);font-size:.8rem;}
.tile .v{font-family:'JetBrains Mono',monospace;font-size:1.9rem;font-weight:700;color:var(--c,var(--green));direction:ltr;text-align:start;line-height:1.2;}
.tile .r{color:var(--muted);font-size:.75rem;}
.chip{display:inline-block;padding:.12rem .6rem;border-radius:999px;font-size:.78rem;font-weight:600;border:1px solid currentColor;margin-inline-end:.35rem;}
.diag{border-radius:16px;padding:1.1rem 1.2rem;margin-bottom:.9rem;background:linear-gradient(135deg,var(--panel2),var(--panel));border:1px solid var(--dc,var(--line));box-shadow:0 8px 30px -14px var(--dc,var(--shadow));}
.diag .k{color:var(--muted);font-size:.78rem;letter-spacing:.09em;text-transform:uppercase;}
.diag .t{font-size:1.45rem;font-weight:700;margin:.25rem 0 .7rem;line-height:1.45;}
.scale{position:relative;height:10px;border-radius:99px;margin:1.1rem 0 .3rem;direction:ltr;
background:linear-gradient(90deg,#F4516C 0%,#F5A524 25%,#34D399 45%,#34D399 58%,#F5A524 75%,#F4516C 100%);opacity:.9;}
.scale i{position:absolute;top:-6px;width:4px;height:22px;background:#fff;border-radius:3px;box-shadow:0 0 0 3px rgba(7,13,20,.9);}
.scale-l{display:flex;justify-content:space-between;color:var(--muted);font-size:.7rem;direction:ltr;font-family:'JetBrains Mono',monospace;}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.7rem;margin-bottom:.9rem;}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.7rem .9rem;}
.kpi .l{color:var(--muted);font-size:.78rem;}
.kpi .v{font-family:'JetBrains Mono',monospace;font-size:1.35rem;font-weight:700;direction:ltr;text-align:start;}
.kpi .n{color:var(--muted);font-size:.72rem;}
.step{padding:.55rem 0;border-bottom:1px dashed var(--line);}
.step:last-child{border-bottom:none;}
.step b{display:block;color:var(--teal);font-size:.88rem;margin-bottom:.2rem;}
.step div{font-size:.93rem;line-height:1.7;padding-inline-start:.9rem;border-inline-start:3px solid var(--sc,var(--line));margin:.15rem 0;}
.lead{margin:.2rem 0 .1rem;font-size:1rem;line-height:1.7;}
.lead b{color:var(--teal);}
.dx{padding:.7rem .9rem;border:1px solid var(--line);border-radius:12px;margin-bottom:.55rem;background:var(--panel2);}
.dx .h{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin-bottom:.2rem;}
.dx .h b{font-size:1rem;}
.dx .w{font-size:.9rem;line-height:1.65;color:var(--text);}
.dx .c{font-size:.84rem;color:var(--muted);margin-top:.25rem;}
.dx .c b{color:var(--teal);}
.alert{border-radius:12px;padding:.8rem 1rem;margin-bottom:.9rem;border:1px solid var(--red);background:rgba(244,81,108,.1);}
.alert b{color:var(--red);}
.empty{border:1px dashed var(--line);border-radius:16px;padding:3rem 1rem;text-align:center;color:var(--muted);}
.foot{color:var(--muted);font-size:.8rem;border-top:1px solid var(--line);margin-top:1.5rem;padding-top:.8rem;text-align:center;}
[data-testid="stForm"]{background:var(--panel);border:1px solid var(--line);border-radius:14px;}
div[data-testid="stTabs"] button{font-weight:600;}
@media(max-width:800px){.tiles{grid-template-columns:repeat(2,1fr);}}
</style>
""",
    unsafe_allow_html=True,
)
if RTL:
    st.markdown(
        "<style>.block-container,[data-testid='stForm'],[data-testid='stTabs'],[data-testid='stExpander'],"
        "[data-testid='stAlert'],[data-testid='stTable'],[data-testid='stMarkdownContainer']{direction:rtl;text-align:right;}"
        "[data-testid='stNumberInput'] input{direction:ltr;text-align:left;} pre,code{direction:ltr;text-align:left;}</style>",
        unsafe_allow_html=True,
    )

DARK_CSS = """
<style>
:root{--bg:#070D14;--panel:#0E1722;--panel2:#121F2D;--line:#1E2F42;--text:#E6EDF3;--muted:#8CA0B3;
--teal:#2DD4BF;--cyan:#22D3EE;--green:#34D399;--amber:#F5A524;--orange:#F58B24;--red:#F4516C;--shadow:rgba(0,0,0,.4);}
.stApp{background:radial-gradient(1200px 500px at 85% -10%,rgba(45,212,191,.08),transparent 60%),var(--bg);}
.stApp,.stApp p,.stApp li,.stApp label,.stApp span,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,
.stApp td,.stApp th,.stApp summary,[data-testid="stMarkdownContainer"],[data-testid="stWidgetLabel"] p{color:var(--text);}
.tag,.sub,.foot,[data-testid="stCaptionContainer"]{color:var(--muted) !important;}
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="input"] input,[data-baseweb="select"]>div{background:var(--panel2) !important;color:var(--text) !important;}
[data-testid="stNumberInput"] button{background:var(--panel2) !important;color:var(--text) !important;}
[data-testid="stForm"],[data-testid="stExpander"] details{background:var(--panel) !important;border-color:var(--line) !important;}
[data-testid="stExpander"] summary:hover{color:var(--teal);}
[data-baseweb="popover"] ul,[data-baseweb="menu"]{background:var(--panel2) !important;color:var(--text) !important;}
[data-testid="stTable"] table{background:var(--panel);} [data-testid="stTable"] th,[data-testid="stTable"] td{border-color:var(--line) !important;}
[data-testid="stAlert"]{background:rgba(245,165,36,.12) !important;} [data-testid="stAlert"] *{color:var(--text) !important;}
div[data-testid="stTabs"] button p{color:var(--muted);} div[data-testid="stTabs"] button[aria-selected="true"] p{color:var(--teal);}
.stButton>button:not([kind^="primary"]),[data-testid="stFormSubmitButton"]>button:not([kind^="primary"]){background:var(--panel2);color:var(--text);border-color:var(--line);}
pre,code{background:var(--panel2) !important;color:var(--text) !important;}
</style>
"""


E = html.escape
if DARK:
    st.markdown(DARK_CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ شجرة القرار (بتتدرب مرة واحدة)
@st.cache_resource(show_spinner=False)
def get_tree():
    return tree_model.train()


# ------------------------------------------------------------------ الإدخال والحالات التجريبية
FIELDS = ["ph", "paco2", "hco3", "pao2", "na", "cl", "albumin", "lactate", "fio2"]
REQUIRED = ["ph", "paco2", "hco3"]


def _store_result(values):
    st.session_state["result"] = values
    st.session_state["errors"] = []


def load_example():
    key = st.session_state.get("example_pick")
    if not key:
        return
    ex = EXAMPLES[key]
    for f in FIELDS:
        st.session_state["in_" + f] = ex[f]
    _store_result(dict(ex))


def clear_all():
    for f in FIELDS:
        st.session_state["in_" + f] = None
    st.session_state["example_pick"] = ""
    st.session_state["result"] = None
    st.session_state["errors"] = []


st.session_state.setdefault("result", None)
st.session_state.setdefault("errors", [])


def pick_color(status):
    return {"ok": "var(--green)", "warn": "var(--amber)", "bad": "var(--red)", "info": "var(--cyan)"}.get(status, "#8CA0B3")


def tile(label, value, fmt, lo, hi, unit_range):
    if value is None:
        return ""
    if value < lo:
        c, st_txt = "var(--amber)", "▼ " + T["tile_low"]
    elif value > hi:
        c, st_txt = "var(--amber)", "▲ " + T["tile_high"]
    else:
        c, st_txt = "var(--green)", "● " + T["tile_ok"]
    return (
        f'<div class="tile" style="--c:{c}"><div class="l">{E(label)}</div>'
        f'<div class="v">{value:{fmt}}</div>'
        f'<div class="r"><span style="color:{c}">{st_txt}</span></div>'
        f'<div class="r">{E(T["tile_normal"])}: <bdi class="mono">{unit_range}</bdi></div></div>'
    )


def kpi(label, value, note=""):
    return f'<div class="kpi"><div class="l">{E(label)}</div><div class="v">{value}</div><div class="n"><bdi>{E(note)}</bdi></div></div>'


# ------------------------------------------------------------------ صفحة التحليل
def analyzer_tab():
    left, right = st.columns([4, 7], gap="large")

    with left:
        st.selectbox(
            T["examples_title"],
            [""] + list(EXAMPLES.keys()),
            format_func=lambda k: T["ex_hint"] if k == "" else T["examples"][k],
            key="example_pick",
            on_change=load_example,
        )
        with st.form("abg_form", border=True):
            st.markdown(f"**{T['required']}**")
            c1, c2 = st.columns(2)
            ph = c1.number_input(T["lbl_ph"], value=None, step=0.01, format="%.2f", key="in_ph")
            paco2 = c2.number_input(T["lbl_paco2"], value=None, step=1.0, format="%.1f", key="in_paco2")
            hco3 = c1.number_input(T["lbl_hco3"], value=None, step=1.0, format="%.1f", key="in_hco3")
            pao2 = c2.number_input(T["lbl_pao2"], value=None, step=1.0, format="%.0f", key="in_pao2")
            st.markdown(f"**{T['optional']}**")
            st.caption(T["optional_hint"])
            d1, d2 = st.columns(2)
            na = d1.number_input(T["lbl_na"], value=None, step=1.0, format="%.0f", key="in_na")
            cl = d2.number_input(T["lbl_cl"], value=None, step=1.0, format="%.0f", key="in_cl")
            albumin = d1.number_input(T["lbl_albumin"], value=None, step=0.1, format="%.1f", key="in_albumin")
            lactate = d2.number_input(T["lbl_lactate"], value=None, step=0.1, format="%.1f", key="in_lactate")
            fio2 = d1.number_input(T["lbl_fio2"], value=None, step=1.0, format="%.0f", key="in_fio2", help=T["fio2_help"])
            submitted = st.form_submit_button(T["btn_analyze"], type="primary", use_container_width=True)
        st.button(T["btn_clear"], on_click=clear_all, use_container_width=True)

        if submitted:
            vals = dict(ph=ph, paco2=paco2, hco3=hco3, pao2=pao2, na=na, cl=cl, albumin=albumin, lactate=lactate, fio2=fio2)
            errors = []
            if any(vals[f] is None for f in REQUIRED):
                errors.append(T["err_required"])
            else:
                from abg_engine import validate_inputs

                bad = validate_inputs(**vals)
                if bad:
                    names = ", ".join(T["lbl_" + b].split(" (")[0] for b in bad)
                    errors.append(T["err_range"].format(fields=names))
                if na is not None and cl is not None and cl >= na:
                    errors.append(T["err_cl_na"])
            if errors:
                st.session_state["result"], st.session_state["errors"] = None, errors
            else:
                _store_result(vals)

    with right:
        for msg in st.session_state["errors"]:
            st.error(msg)
        res = st.session_state["result"]
        if res is None:
            if not st.session_state["errors"]:
                st.markdown(f'<div class="empty"><div class="logo" style="margin:0 auto .8rem;width:64px;height:64px">{LOGO_SVG}</div>{E(T["empty_state"])}</div>', unsafe_allow_html=True)
            return
        show_report(res)


def show_report(v):
    r = analyze(**v)
    dx, need_ag = differential(r, v.get("lactate"), v.get("fio2"))
    lead_items = [k for k, lv in dx if lv == "high"] or [k for k, lv in dx if lv == "moderate"]
    lead_html = ""
    if lead_items:
        names = " — ".join(T["dx"][k][0] for k in lead_items[:2])
        lead_html = f'<div class="lead">{E(T["dx_lead"])} <b>{E(names)}</b></div>'

    # قيم حرجة
    if r.critical:
        items = " · ".join(E(T[c]) for c in r.critical)
        st.markdown(f'<div class="alert"><b>⚠ {E(T["critical_title"])}</b><br>{items}</div>', unsafe_allow_html=True)
    for w in r.warnings:
        st.warning(T[w.key].format(**w.params))
    if r.ag is not None and r.ag < 0:
        st.warning(T["warn_ag_negative"])

    # بطاقات القيم
    tiles = (
        tile("pH", r.ph, ".2f", PH_LOW, PH_HIGH, "7.35–7.45")
        + tile("PaCO₂", r.paco2, ".1f", PACO2_LOW, PACO2_HIGH, "35–45")
        + tile("HCO₃⁻", r.hco3, ".1f", HCO3_LOW, HCO3_HIGH, "22–26")
        + tile("PaO₂", r.pao2, ".0f", PAO2_LOW, PAO2_HIGH, "80–100")
    )
    st.markdown(f'<div class="tiles">{tiles}</div>', unsafe_allow_html=True)

    # بطاقة التشخيص
    sev_color = {"normal": "var(--green)", "mild": "var(--amber)", "moderate": "var(--orange)", "severe": "var(--red)"}[r.severity]
    if r.primary == "normal" and r.concomitant:
        sev_color = "var(--amber)"
    chips = ""
    if r.state not in ("none",):
        chips += f'<span class="chip" style="color:{sev_color}">{E(T["comp_label"])}: {E(T["state_" + r.state])}</span>'
    if r.onset:
        chips += f'<span class="chip" style="color:var(--cyan)">{E(T["onset_label"])}: {E(T["onset_" + r.onset])}</span>'
    chips += f'<span class="chip" style="color:{sev_color}">{E(T["severity_label"])}: {E(T["sev_" + r.severity])}</span>'
    pos = min(max((r.ph - 6.9) / (7.7 - 6.9), 0.0), 1.0) * 100
    scale = (
        f'<div class="scale"><i style="left:calc({pos:.1f}% - 2px)"></i></div>'
        '<div class="scale-l"><span>6.90</span><span>7.35</span><span>7.45</span><span>7.70</span></div>'
    )
    st.markdown(
        f'<div class="diag" style="--dc:{sev_color}"><div class="k">{E(T["diag_title"])}</div>'
        f'<div class="t">{E(headline(r, T))}</div>{chips}{lead_html}{scale}</div>',
        unsafe_allow_html=True,
    )

    # مؤشرات (AG / Delta / P-F)
    k = ""
    if r.ag is not None:
        shown = r.ag_corrected if r.ag_corrected is not None else r.ag
        note = T["ag_ref"] + (f" · {T['ag_raw']} = {r.ag:.1f}" if r.ag_corrected is not None else "")
        label = T["ag_corr"] if r.ag_corrected is not None else T["ag_title"]
        k += kpi(label, f"{shown:.1f}", note)
    if r.delta_ratio is not None:
        k += kpi(T["delta_title"], f"{r.delta_ratio:.2f}", "0.4 / 0.8 / 2")
    if r.pf_ratio is not None:
        k += kpi(T["pf_title"], f"{r.pf_ratio:.0f}", "≥ 400")
    if v.get("lactate") is not None:
        k += kpi("Lactate", f"{v['lactate']:.1f}", "< 2 mmol/L")
    if k:
        st.markdown(f'<div class="kpis">{k}</div>', unsafe_allow_html=True)

    # التوقع السريري (التشخيص التفريقي)
    lvl_color = {"high": "var(--teal)", "moderate": "var(--cyan)", "possible": "var(--muted)"}
    if dx:
        rows = ""
        for key, lv in dx:
            nm, why, conf = T["dx"][key]
            rows += (
                f'<div class="dx"><div class="h"><b>{E(nm)}</b>'
                f'<span class="chip" style="color:{lvl_color[lv]}">{E(T["lvl_" + lv])}</span></div>'
                f'<div class="w">{E(why)}</div><div class="c"><b>{E(T["dx_confirm"])}:</b> {E(conf)}</div></div>'
            )
        extra = f'<div class="step"><div style="--sc:var(--amber)">{E(T["dx_need_ag"])}</div></div>' if need_ag else ""
        st.markdown(
            f'<div class="panel"><h4>{E(T["dx_title"])}</h4>{rows}{extra}<div class="tag">{E(T["dx_note"])}</div></div>',
            unsafe_allow_html=True,
        )
    elif need_ag:
        st.info(T["dx_need_ag"])

    # خطوات التفسير
    body = ""
    for title, items in build_steps(r, T):
        lines = "".join(f'<div style="--sc:{pick_color(lvl)}">{E(txt)}</div>' for txt, lvl in items)
        body += f'<div class="step"><b>{E(title)}</b>{lines}</div>'
    st.markdown(f'<div class="panel"><h4>{E(T["steps_title"])}</h4>{body}</div>', unsafe_allow_html=True)

    # رأي شجرة القرار
    with st.spinner(T["loading"]):
        clf, rep = get_tree()
    tree_pred = tree_model.predict(clf, r.ph, r.paco2, r.hco3)
    if tree_pred == r.primary:
        msg, lvl = T["tree_agree"], "var(--green)"
    else:
        msg, lvl = T["tree_disagree"].format(tree=T["names"][tree_pred], rules=T["names"][r.primary]), "var(--amber)"
    stats = T["tree_stats"].format(depth=rep["depth"], leaves=rep["leaves"], acc=rep["test_accuracy"] * 100, n=rep["n_test"])
    st.markdown(
        f'<div class="panel"><h4>{E(T["tree_title"])}</h4>'
        f'<div class="step"><div style="--sc:{lvl}"><b style="color:var(--text)">{E(T["names"][tree_pred])}</b> — {E(msg)}</div></div>'
        f'<div class="tag">{E(stats)}</div></div>',
        unsafe_allow_html=True,
    )

    # معلومات تعليمية
    codes = [r.primary] if r.primary != "normal" or not r.concomitant else []
    codes += [c for c in r.concomitant if c not in codes]
    if not codes:
        codes = [r.primary]
    st.markdown(f"##### {T['info_title']}")
    for i, code in enumerate(codes):
        info = T["info"][code]
        label = T["names"].get(code) or T["short"][code]
        with st.expander(label, expanded=(i == 0)):
            st.write(info["what"])
            if info["causes"]:
                st.markdown(f"**{T['causes']}**\n\n" + "\n".join(f"- {c}" for c in info["causes"]))
            if info["notes"]:
                st.markdown(f"**{T['notes']}**\n\n" + "\n".join(f"- {n}" for n in info["notes"]))
    st.warning(T["disclaimer"])


# ------------------------------------------------------------------ صفحة المنهجية
def about_tab():
    st.subheader(T["about_title"])
    st.write(T["about_intro"])
    st.markdown(f"##### {T['about_how_title']}")
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(T["about_how"], 1)))
    st.markdown(f"##### {T['about_formulas_title']}")
    st.table(pd.DataFrame(T["formulas"], columns=T["formulas_head"]).set_index(T["formulas_head"][0]))
    st.markdown(f"##### {T['about_ref_title']}")
    st.table(pd.DataFrame(T["ref_rows"], columns=T["ref_head"]).set_index(T["ref_head"][0]))
    st.markdown(f"##### {T['about_ml_title']}")
    st.write(T["about_ml"])
    with st.spinner(T["loading"]):
        _, rep = get_tree()
    st.caption(T["tree_stats"].format(depth=rep["depth"], leaves=rep["leaves"], acc=rep["test_accuracy"] * 100, n=rep["n_test"]))
    with st.expander(T["about_tree_rules"]):
        st.code(rep["rules"], language="text")
    st.markdown(f"##### {T['about_limits_title']}")
    st.markdown("\n".join(f"- {s}" for s in T["about_limits"]))


# ------------------------------------------------------------------ الصفحة
with top_l:
    st.markdown(
        f'<div class="topbar"><div class="logo">{LOGO_SVG}</div><div><div class="brand">ABG<span>·</span>ANALYZER</div>'
        f'<div class="tag">{E(T["tagline"])}</div></div></div>',
        unsafe_allow_html=True,
    )
st.markdown(f'<div class="sub">{E(T["subtitle"])}</div>', unsafe_allow_html=True)

tab1, tab2 = st.tabs([T["tab_analyzer"], T["tab_about"]])
with tab1:
    analyzer_tab()
with tab2:
    about_tab()

st.markdown(f'<div class="foot">{E(T["disclaimer"])}</div>', unsafe_allow_html=True)
