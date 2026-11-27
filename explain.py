"""يحوّل نتيجة المحرك (abg_engine) إلى نصوص جاهزة للعرض حسب اللغة."""
from __future__ import annotations

from abg_engine import HCO3_HIGH, HCO3_LOW, PACO2_HIGH, PACO2_LOW

FOUR = ("resp_acidosis", "resp_alkalosis", "met_acidosis", "met_alkalosis")


def conc_label(code: str, r, T: dict) -> str:
    name = T["short"][code]
    if code == "met_acidosis" and r.ag_type in T["ag_short"]:
        name += f" ({T['ag_short'][r.ag_type]})"
    return name


def headline(r, T: dict) -> str:
    if r.primary == "normal" and r.concomitant:
        return T["hidden_title"] + ": " + " + ".join(conc_label(c, r, T) for c in r.concomitant)
    text = T["names"][r.primary]
    if r.primary in ("met_acidosis", "mixed_acidosis") and r.ag_type in T["ag_short"]:
        text += f" ({T['ag_short'][r.ag_type]})"
    if r.concomitant:
        text += f" — {T['with']} " + " + ".join(conc_label(c, r, T) for c in r.concomitant)
    return text


def build_steps(r, T: dict) -> list:
    """قائمة من (عنوان، [(نص، مستوى)])."""
    S, out = T["s"], []
    titles = T["step_titles"]

    # 1) pH
    lvl = "ok" if r.ph_status == "normal" else "bad"
    out.append((titles["ph"], [(S["ph_" + r.ph_status].format(ph=r.ph), lvl)]))

    # 2) الاضطراب الأساسي
    items = [(S["primary_" + r.primary].format(ph=r.ph, paco2=r.paco2, hco3=r.hco3), "ok" if r.primary == "normal" else "bad")]
    both_abn = (r.paco2 < PACO2_LOW or r.paco2 > PACO2_HIGH) and (r.hco3 < HCO3_LOW or r.hco3 > HCO3_HIGH)
    if r.ph_status == "normal" and r.primary in FOUR and both_abn:
        items.append((S["normal_ph_note"], "info"))
    out.append((titles["primary"], items))

    # 3) التعويض
    if r.primary in FOUR:
        if r.primary.startswith("resp"):
            exp = next(s for s in r.steps if s.key == "_resp_expected").params
            text = S["comp_" + r.primary].format(acute=exp["acute"], chronic=exp["chronic"], hco3=r.hco3)
        else:
            text = S["comp_" + r.primary].format(exp=r.expected_value, lo=r.expected_low, hi=r.expected_high, paco2=r.paco2)
        items = [(text, "info")]
        if r.adequacy == "appropriate":
            items.append((S["adq_appropriate"], "ok"))
        else:
            key = "adq_higher" if r.adequacy == "high" else "adq_lower"
            items.append((S[key].format(name=T["short"][r.concomitant[0]]), "warn"))
        out.append((titles["comp"], items))

    # 4) فجوة الأنيون
    if r.ag is not None:
        if r.ag_corrected is not None:
            items = [(S["ag_calc_corr"].format(ag=r.ag, corr=r.ag_corrected), "info")]
        else:
            items = [(S["ag_calc"].format(ag=r.ag), "info")]
        items.append((S["ag_" + r.ag_status], "warn" if r.ag_status != "normal" else "ok"))
        if r.ag_type == "nagma":
            items.append((S["ag_nagma"], "info"))
        if r.ag_type == "hagma" and r.primary not in ("met_acidosis", "mixed_acidosis"):
            items.append((S["ag_hidden"], "warn"))
        out.append((titles["ag"], items))

    # 5) Delta ratio
    delta = [s for s in r.steps if s.key.startswith("delta_")]
    if delta:
        out.append((titles["delta"], [(S[s.key].format(**s.params), s.level) for s in delta]))

    # اللاكتات
    lac = [s for s in r.steps if s.key.startswith("lactate_")]
    if lac:
        out.append((titles["lactate"], [(S[s.key].format(**s.params), s.level) for s in lac]))

    # 6) الأكسجة
    if r.oxygenation:
        lvl = "ok" if r.oxygenation in ("ox_normal", "pf_normal") else ("info" if r.oxygenation == "ox_high" else "warn")
        items = [(T["ox"][r.oxygenation], lvl), (S["pao2"].format(pao2=r.pao2), "info")]
        if r.pf_ratio is not None:
            items.append((S["pf"].format(pf=r.pf_ratio), "info"))
        out.append((titles["ox"], items))
    return out
