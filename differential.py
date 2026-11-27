"""التوقع السريري: ترشيح الحالات المرضية الأرجح بناءً على نمط نتائج الـ ABG.

نظام قواعد تعليمي بيرتّب التشخيصات التفريقية (Differential) من الأرجح للأقل ترجيحًا.
مش تشخيص نهائي، بس بيساعد في التفكير السريري وتحديد الفحوصات التأكيدية.
"""
from __future__ import annotations

from typing import Optional

LEVEL_ORDER = {"high": 0, "moderate": 1, "possible": 2}


def differential(r, lactate: Optional[float] = None, fio2: Optional[float] = None, max_items: int = 6):
    """يرجّع قائمة (key, level) مرتبة، و flag لو محتاج Na و Cl."""
    cands: dict = {}

    def add(key: str, level: str):
        if key not in cands or LEVEL_ORDER[level] < LEVEL_ORDER[cands[key]]:
            cands[key] = level

    ag_used = r.ag_corrected if r.ag_corrected is not None else r.ag
    pao2 = r.pao2
    room_air = fio2 is None or fio2 <= 21
    hypoxemic = r.oxygenation in ("hypox_mild", "hypox_moderate", "hypox_severe", "pf_moderate", "pf_severe", "pf_verysevere")
    low_pf = r.pf_ratio is not None and r.pf_ratio < 300
    has_conc = lambda c: c in r.concomitant  # noqa: E731
    resp_alk = r.primary == "resp_alkalosis" or has_conc("resp_alkalosis")
    resp_acid = r.primary == "resp_acidosis" or has_conc("resp_acidosis")
    met_alk = r.primary == "met_alkalosis" or has_conc("met_alkalosis")
    met_acid = r.primary in ("met_acidosis", "mixed_acidosis") or has_conc("met_acidosis")

    # ---- اضطراب مخفي: قيم طبيعية مع AG مرتفع
    if r.primary == "normal" and r.concomitant:
        add("hidden_mixed", "high")

    # ---- حماض أيضي مرتفع الفجوة
    if r.ag_type == "hagma":
        if lactate is None:
            add("lactic", "possible")
        elif lactate >= 4:
            add("lactic", "high")
        elif lactate >= 2:
            add("lactic", "moderate")
        if lactate is None or lactate < 4:
            if ag_used is not None and ag_used >= 20 and lactate is not None and lactate < 2:
                add("ketoacidosis", "high")
            elif ag_used is not None and ag_used >= 16:
                add("ketoacidosis", "moderate")
            else:
                add("ketoacidosis", "possible")
            if ag_used is not None and ag_used <= 25 and r.hco3 >= 10:
                add("renal", "moderate")
            else:
                add("renal", "possible")
            if ag_used is not None and ag_used >= 25:
                add("toxic", "moderate")
        if resp_alk:
            add("salicylate", "high")

    # ---- حماض أيضي طبيعي الفجوة
    if r.ag_type == "nagma":
        add("diarrhea", "moderate")
        add("rta", "moderate")
        add("saline", "possible")

    # ---- حماض تنفسي
    if r.primary == "resp_acidosis":
        if r.onset in ("chronic", "subacute"):
            add("copd", "high")
            add("ohs", "moderate")
            add("neuromuscular", "possible")
        else:
            add("resp_depression", "possible" if low_pf else "high")
            add("airway_asthma", "moderate")
            add("neuromuscular", "possible")
    if met_acid and has_conc("resp_acidosis"):
        add("resp_fatigue", "high")

    # ---- قلاء تنفسي
    if resp_alk:
        if hypoxemic:
            add("hypoxemic_hyperventilation", "high")
        if lactate is not None and lactate >= 2:
            add("sepsis", "moderate")
        if r.primary == "resp_alkalosis":
            if r.onset == "acute" and not hypoxemic:
                add("anxiety_pain", "high")
            elif r.onset in ("chronic", "subacute"):
                add("chronic_resp_alk", "moderate")
            add("vent_over", "possible")

    # ---- قلاء أيضي
    if met_alk:
        lvl = "high" if r.primary == "met_alkalosis" else "moderate"
        add("vomiting", lvl)
        add("diuretics", "moderate")
        add("hypok_mineralo", "possible")
        add("bicarb", "possible")

    # ---- اضطرابات مختلطة
    if r.primary == "mixed_acidosis":
        severe = (lactate is not None and lactate >= 4) or r.ph < 7.10
        add("cardiopulm", "high" if severe else "moderate")
        add("pneumonia_sepsis", "moderate")
    if r.primary == "mixed_alkalosis":
        add("vent_vomit", "moderate")

    # ---- الأكسجة
    if pao2 is not None and room_air and pao2 < 60:
        if r.paco2 > 50:
            add("resp_failure_2", "high")
        elif r.paco2 <= 45:
            add("resp_failure_1", "high")
    if r.pf_ratio is not None and not room_air and low_pf:
        add("gas_exchange", "high" if r.pf_ratio < 200 else "moderate")

    ordered = sorted(cands.items(), key=lambda kv: LEVEL_ORDER[kv[1]])
    need_ag = r.ag is None and r.primary in ("met_acidosis", "mixed_acidosis")
    return ordered[:max_items], need_ag
