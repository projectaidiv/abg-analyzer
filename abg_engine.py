"""محرك تفسير غازات الدم الشرياني (نظام خبير مبني على قواعد).

ABG interpretation engine - a rule-based expert system.
لا يعتمد على أي واجهة أو مكتبة خارجية (بايثون فقط) عشان يتختبر بسهولة.

الخطوات:
 1) حالة الـ pH  2) الاضطراب الأساسي  3) التعويض (Compensation) بمعادلات التعويض
 4) Anion Gap و Delta ratio  5) الأكسجة  6) تنبيهات وقيم حرجة
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------- المدى الطبيعي
PH_LOW, PH_HIGH = 7.35, 7.45
PACO2_LOW, PACO2_HIGH = 35.0, 45.0
HCO3_LOW, HCO3_HIGH = 22.0, 26.0
PAO2_LOW, PAO2_HIGH = 80.0, 100.0
AG_NORMAL_LOW, AG_NORMAL_HIGH = 8.0, 12.0

# مدى القيم المقبولة عند الإدخال (قيم خارجه غالبًا خطأ إدخال)
LIMITS = {
    "ph": (6.8, 7.8),
    "paco2": (10.0, 150.0),
    "hco3": (3.0, 60.0),
    "pao2": (20.0, 700.0),
    "na": (100.0, 180.0),
    "cl": (60.0, 140.0),
    "albumin": (0.5, 6.0),
    "lactate": (0.0, 30.0),
    "fio2": (21.0, 100.0),
}

PRIMARY_CODES = (
    "normal",
    "resp_acidosis",
    "resp_alkalosis",
    "met_acidosis",
    "met_alkalosis",
    "mixed_acidosis",  # حماض تنفسي + أيضي في نفس الوقت
    "mixed_alkalosis",  # قلاء تنفسي + أيضي في نفس الوقت
    "borderline_acid",  # pH منخفض بسيط وباقي القيم في الحدود الطبيعية
    "borderline_alk",
)


@dataclass
class Step:
    """خطوة من خطوات التفسير (تتحول لنص في الواجهة حسب اللغة)."""

    key: str
    params: dict = field(default_factory=dict)
    level: str = "info"  # ok | info | warn | bad


@dataclass
class AbgResult:
    ph: float
    paco2: float
    hco3: float
    pao2: Optional[float]
    ph_status: str = "normal"  # acidemia | alkalemia | normal
    primary: str = "normal"
    state: str = "none"  # none | uncompensated | partial | full | mixed
    onset: Optional[str] = None  # acute | subacute | chronic (تنفسي فقط)
    expected_name: Optional[str] = None  # paco2 | hco3
    expected_value: Optional[float] = None
    expected_low: Optional[float] = None
    expected_high: Optional[float] = None
    adequacy: Optional[str] = None  # appropriate | high | low
    concomitant: list = field(default_factory=list)
    ag: Optional[float] = None
    ag_corrected: Optional[float] = None
    ag_status: Optional[str] = None  # normal | high | low
    ag_type: Optional[str] = None  # hagma | nagma
    delta_ratio: Optional[float] = None
    pf_ratio: Optional[float] = None
    oxygenation: Optional[str] = None
    severity: str = "normal"  # normal | mild | moderate | severe
    critical: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    steps: list = field(default_factory=list)


# ---------------------------------------------------------------- أدوات مساعدة
def calc_ph(hco3: float, paco2: float) -> float:
    """معادلة هندرسون-هاسلباخ: pH = 6.1 + log10(HCO3 / (0.03 x PaCO2))."""
    return 6.1 + math.log10(hco3 / (0.03 * paco2))


def validate_inputs(**values) -> list:
    """يرجّع قائمة بأسماء الحقول اللي خارج المدى المقبول (فاضية = كله تمام)."""
    bad = []
    for name, v in values.items():
        if v is None or name not in LIMITS:
            continue
        lo, hi = LIMITS[name]
        if not (lo <= v <= hi):
            bad.append(name)
    return bad


def _severity(ph: float) -> str:
    if ph < 7.20 or ph > 7.60:
        return "severe"
    if ph < 7.30 or ph > 7.50:
        return "moderate"
    if ph < PH_LOW or ph > PH_HIGH:
        return "mild"
    return "normal"


# ---------------------------------------------------------------- 1) الاضطراب الأساسي
def find_primary(ph: float, paco2: float, hco3: float) -> str:
    resp_acid = paco2 > PACO2_HIGH
    resp_alk = paco2 < PACO2_LOW
    met_acid = hco3 < HCO3_LOW
    met_alk = hco3 > HCO3_HIGH

    if ph < PH_LOW:  # acidemia
        if resp_acid and met_acid:
            return "mixed_acidosis"
        if resp_acid:
            return "resp_acidosis"
        if met_acid:
            return "met_acidosis"
        return "borderline_acid"

    if ph > PH_HIGH:  # alkalemia
        if resp_alk and met_alk:
            return "mixed_alkalosis"
        if resp_alk:
            return "resp_alkalosis"
        if met_alk:
            return "met_alkalosis"
        return "borderline_alk"

    # pH طبيعي: لو القيمتين طبيعيتين يبقى سليم، غير كده نحدد حسب الاتجاه
    if resp_acid and met_alk:  # تعويض كامل: نحسمها بجانب الـ pH من 7.40
        return "resp_acidosis" if ph < 7.40 else "met_alkalosis"
    if resp_alk and met_acid:
        return "met_acidosis" if ph < 7.40 else "resp_alkalosis"
    if resp_acid and met_acid:
        return "mixed_acidosis"
    if resp_alk and met_alk:
        return "mixed_alkalosis"
    if resp_acid:
        return "resp_acidosis"
    if resp_alk:
        return "resp_alkalosis"
    if met_acid:
        return "met_acidosis"
    if met_alk:
        return "met_alkalosis"
    return "normal"


# ---------------------------------------------------------------- 2) التعويض
def _metabolic_acidosis_comp(r: AbgResult):
    exp = 1.5 * r.hco3 + 8.0  # معادلة Winter
    r.expected_name, r.expected_value = "paco2", exp
    r.expected_low, r.expected_high = exp - 2, exp + 2
    if r.paco2 > r.expected_high:
        r.adequacy = "high"
        r.concomitant.append("resp_acidosis")
    elif r.paco2 < r.expected_low:
        r.adequacy = "low"
        r.concomitant.append("resp_alkalosis")
    else:
        r.adequacy = "appropriate"
    moved = r.paco2 < PACO2_LOW
    r.state = _state_from_shift(r, moved)


def _metabolic_alkalosis_comp(r: AbgResult):
    exp = 40.0 + 0.7 * (r.hco3 - 24.0)
    r.expected_name, r.expected_value = "paco2", exp
    r.expected_low, r.expected_high = exp - 5, exp + 5
    if r.paco2 > r.expected_high:
        r.adequacy = "high"
        r.concomitant.append("resp_acidosis")
    elif r.paco2 < r.expected_low:
        r.adequacy = "low"
        r.concomitant.append("resp_alkalosis")
    else:
        r.adequacy = "appropriate"
    moved = r.paco2 > PACO2_HIGH
    r.state = _state_from_shift(r, moved)


def _resp_acidosis_comp(r: AbgResult):
    d = r.paco2 - 40.0
    acute = 24.0 + 0.1 * d  # كل 10 زيادة في PaCO2 -> HCO3 يزيد ~1
    chronic = 24.0 + 0.4 * d  # كل 10 زيادة -> يزيد ~4 (3.5-4)
    tol = 2.0
    r.expected_name = "hco3"
    if r.hco3 < acute - tol:
        r.onset, r.adequacy = "acute", "low"
        r.concomitant.append("met_acidosis")
    elif r.hco3 <= acute + tol:
        r.onset, r.adequacy = "acute", "appropriate"
    elif r.hco3 < chronic - tol:
        r.onset, r.adequacy = "subacute", "appropriate"
    elif r.hco3 <= chronic + tol:
        r.onset, r.adequacy = "chronic", "appropriate"
    else:
        r.onset, r.adequacy = "chronic", "high"
        r.concomitant.append("met_alkalosis")
    _set_resp_expected(r, acute, chronic, tol)


def _resp_alkalosis_comp(r: AbgResult):
    d = 40.0 - r.paco2
    acute = 24.0 - 0.2 * d  # كل 10 نقص في PaCO2 -> HCO3 ينقص ~2
    chronic = 24.0 - 0.4 * d  # كل 10 نقص -> ينقص ~4
    tol = 2.0
    r.expected_name = "hco3"
    if r.hco3 > acute + tol:
        r.onset, r.adequacy = "acute", "high"
        r.concomitant.append("met_alkalosis")
    elif r.hco3 >= acute - tol:
        r.onset, r.adequacy = "acute", "appropriate"
    elif r.hco3 > chronic + tol:
        r.onset, r.adequacy = "subacute", "appropriate"
    elif r.hco3 >= chronic - tol:
        r.onset, r.adequacy = "chronic", "appropriate"
    else:
        r.onset, r.adequacy = "chronic", "low"
        r.concomitant.append("met_acidosis")
    _set_resp_expected(r, acute, chronic, tol)


def _set_resp_expected(r: AbgResult, acute: float, chronic: float, tol: float):
    """نخزن المدى المتوقع حسب الحالة (حاد/مزمن) عشان العرض."""
    lo, hi = sorted((acute, chronic))
    r.expected_value = (acute + chronic) / 2
    r.expected_low, r.expected_high = lo - tol, hi + tol
    # القيم الحادة والمزمنة بنحتاجها في الواجهة
    r.steps.append(Step("_resp_expected", {"acute": acute, "chronic": chronic}))
    if r.onset == "acute":
        r.state = "uncompensated"
    else:
        moved_ok = r.ph_status == "normal"
        r.state = "full" if (r.onset == "chronic" and moved_ok) else "partial"
        if r.onset == "subacute" and moved_ok:
            r.state = "full"


def _state_from_shift(r: AbgResult, moved: bool) -> str:
    if not moved:
        return "uncompensated"
    return "full" if r.ph_status == "normal" else "partial"


# ---------------------------------------------------------------- 3) Anion Gap
def _anion_gap(r: AbgResult, na, cl, albumin, lactate):
    if na is None or cl is None:
        return
    ag = na - cl - r.hco3
    r.ag = ag
    used = ag
    if albumin is not None:
        used = ag + 2.5 * (4.0 - albumin)  # تصحيح الـ AG حسب الألبومين
        r.ag_corrected = used
    if used > AG_NORMAL_HIGH:
        r.ag_status = "high"
    elif used < AG_NORMAL_LOW:
        r.ag_status = "low"
    else:
        r.ag_status = "normal"

    met_acid_present = r.primary in ("met_acidosis", "mixed_acidosis") or "met_acidosis" in r.concomitant
    if met_acid_present and r.hco3 < HCO3_LOW:
        r.ag_type = "hagma" if r.ag_status == "high" else "nagma"
    elif r.ag_status == "high" and "met_acidosis" not in r.concomitant and r.primary not in (
        "met_acidosis",
        "mixed_acidosis",
    ):
        # AG مرتفع بس الأساسي مش حماض أيضي -> حماض أيضي مخفي
        r.ag_type = "hagma"
        r.concomitant.append("met_acidosis")

    # Delta ratio (لما الـ AG مرتفع)
    if r.ag_status == "high":
        d_ag = used - 12.0
        d_hco3 = 24.0 - r.hco3
        if d_hco3 <= 0:
            r.delta_ratio = None
            if "met_alkalosis" not in r.concomitant and r.primary != "met_alkalosis":
                r.concomitant.append("met_alkalosis")
            r.steps.append(Step("delta_high_hco3", {}, "warn"))
        else:
            r.delta_ratio = d_ag / d_hco3
            if r.delta_ratio < 0.4:
                key = "delta_nagma"
            elif r.delta_ratio < 0.8:
                key = "delta_combined"
            elif r.delta_ratio <= 2.0:
                key = "delta_pure"
            else:
                key = "delta_alk"
                if "met_alkalosis" not in r.concomitant and r.primary != "met_alkalosis":
                    r.concomitant.append("met_alkalosis")
            r.steps.append(Step(key, {"dr": r.delta_ratio}, "info"))


# ---------------------------------------------------------------- 4) الأكسجة
def _oxygenation(r: AbgResult, fio2):
    if r.pao2 is None:
        return
    pao2 = r.pao2
    room_air = fio2 is None or fio2 <= 21.0
    if fio2 is not None:
        r.pf_ratio = pao2 / (fio2 / 100.0)
    if room_air:
        if pao2 < 40:
            r.oxygenation = "hypox_severe"
        elif pao2 < 60:
            r.oxygenation = "hypox_moderate"
        elif pao2 < PAO2_LOW:
            r.oxygenation = "hypox_mild"
        elif pao2 <= PAO2_HIGH:
            r.oxygenation = "ox_normal"
        else:
            r.oxygenation = "ox_high"
    else:
        pf = r.pf_ratio
        if pf >= 400:
            r.oxygenation = "pf_normal"
        elif pf >= 300:
            r.oxygenation = "pf_mild"
        elif pf >= 200:
            r.oxygenation = "pf_moderate"
        elif pf >= 100:
            r.oxygenation = "pf_severe"
        else:
            r.oxygenation = "pf_verysevere"


# ---------------------------------------------------------------- التحليل الكامل
def analyze(
    ph: float,
    paco2: float,
    hco3: float,
    pao2: Optional[float] = None,
    na: Optional[float] = None,
    cl: Optional[float] = None,
    albumin: Optional[float] = None,
    lactate: Optional[float] = None,
    fio2: Optional[float] = None,
) -> AbgResult:
    r = AbgResult(ph=ph, paco2=paco2, hco3=hco3, pao2=pao2)

    # 0) اتساق القيم (هندرسون-هاسلباخ)
    ph_calc = calc_ph(hco3, paco2)
    if abs(ph_calc - ph) > 0.05:
        r.warnings.append(Step("warn_hh", {"ph_calc": ph_calc, "ph": ph}, "warn"))

    # 1) حالة الـ pH
    if ph < PH_LOW:
        r.ph_status = "acidemia"
    elif ph > PH_HIGH:
        r.ph_status = "alkalemia"
    r.severity = _severity(ph)
    r.steps.append(Step("ph_" + r.ph_status, {"ph": ph}, "ok" if r.ph_status == "normal" else "bad"))

    # 2) الاضطراب الأساسي
    r.primary = find_primary(ph, paco2, hco3)
    r.steps.append(
        Step(
            "primary_" + r.primary,
            {"ph": ph, "paco2": paco2, "hco3": hco3},
            "ok" if r.primary == "normal" else "bad",
        )
    )

    # 3) التعويض
    if r.primary == "met_acidosis":
        _metabolic_acidosis_comp(r)
    elif r.primary == "met_alkalosis":
        _metabolic_alkalosis_comp(r)
    elif r.primary == "resp_acidosis":
        _resp_acidosis_comp(r)
    elif r.primary == "resp_alkalosis":
        _resp_alkalosis_comp(r)
    elif r.primary in ("mixed_acidosis", "mixed_alkalosis"):
        r.state = "mixed"
    elif r.primary == "normal":
        r.state = "none"
    else:
        r.state = "none"

    # 4) Anion Gap
    _anion_gap(r, na, cl, albumin, lactate)

    # 5) اللاكتات
    if lactate is not None:
        if lactate >= 4:
            r.steps.append(Step("lactate_severe", {"lactate": lactate}, "bad"))
        elif lactate >= 2:
            r.steps.append(Step("lactate_high", {"lactate": lactate}, "warn"))
        else:
            r.steps.append(Step("lactate_normal", {"lactate": lactate}, "ok"))

    # 6) الأكسجة
    _oxygenation(r, fio2)

    # 7) قيم حرجة
    if ph < 7.20:
        r.critical.append("crit_ph_low")
    if ph > 7.60:
        r.critical.append("crit_ph_high")
    if paco2 > 70:
        r.critical.append("crit_paco2_high")
    if paco2 < 20:
        r.critical.append("crit_paco2_low")
    if hco3 < 10:
        r.critical.append("crit_hco3_low")
    if hco3 > 40:
        r.critical.append("crit_hco3_high")
    if pao2 is not None and pao2 < 40:
        r.critical.append("crit_pao2_low")

    return r
