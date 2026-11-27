"""اختبارات لحالات سريرية معروفة. شغّلها بالأمر:  python test_engine.py"""
from abg_engine import analyze

CASES = [
    # name, kwargs, expected primary, expected extra checks (dict)
    ("normal", dict(ph=7.40, paco2=40, hco3=24), "normal", {}),
    ("DKA", dict(ph=7.24, paco2=24, hco3=10, na=140, cl=100), "met_acidosis",
     {"ag_type": "hagma", "adequacy": "appropriate", "state": "partial"}),
    ("NAGMA (diarrhea)", dict(ph=7.29, paco2=30, hco3=14, na=138, cl=115), "met_acidosis",
     {"ag_type": "nagma", "adequacy": "appropriate"}),
    ("acute resp acidosis", dict(ph=7.17, paco2=80, hco3=28), "resp_acidosis",
     {"onset": "acute", "state": "uncompensated"}),
    ("chronic resp acidosis (COPD)", dict(ph=7.31, paco2=70, hco3=34), "resp_acidosis",
     {"onset": "chronic", "state": "partial"}),
    ("fully compensated chronic resp acidosis", dict(ph=7.38, paco2=60, hco3=34), "resp_acidosis",
     {"onset": "chronic", "state": "full"}),
    ("acute resp alkalosis (anxiety)", dict(ph=7.57, paco2=25, hco3=22), "resp_alkalosis",
     {"onset": "acute", "state": "uncompensated"}),
    ("vomiting", dict(ph=7.52, paco2=48, hco3=38), "met_alkalosis",
     {"adequacy": "appropriate", "state": "partial"}),
    ("compensated met alkalosis", dict(ph=7.44, paco2=50, hco3=33), "met_alkalosis",
     {"state": "full"}),
    ("mixed acidosis", dict(ph=7.10, paco2=60, hco3=18), "mixed_acidosis", {"state": "mixed"}),
    ("mixed alkalosis", dict(ph=7.62, paco2=25, hco3=30), "mixed_alkalosis", {}),
    ("DKA + resp acidosis (inadequate comp)", dict(ph=7.10, paco2=40, hco3=12, na=140, cl=100), "met_acidosis",
     {"adequacy": "high"}),
    ("hidden HAGMA + met alkalosis", dict(ph=7.40, paco2=40, hco3=24, na=140, cl=92), "normal", {}),
    ("salicylate (resp alk + HAGMA)", dict(ph=7.45, paco2=15, hco3=10, na=140, cl=104), "resp_alkalosis",
     {"ag_type": "hagma"}),
    ("pao2 + fio2 ARDS", dict(ph=7.40, paco2=40, hco3=24, pao2=100, fio2=40), "normal",
     {"oxygenation": "pf_moderate"}),
    ("room-air hypoxemia", dict(ph=7.40, paco2=40, hco3=24, pao2=55), "normal",
     {"oxygenation": "hypox_moderate"}),
]

failed = 0
for name, kw, primary, extra in CASES:
    r = analyze(**kw)
    errs = []
    if r.primary != primary:
        errs.append(f"primary={r.primary} (expected {primary})")
    for k, v in extra.items():
        if getattr(r, k) != v:
            errs.append(f"{k}={getattr(r, k)} (expected {v})")
    status = "PASS" if not errs else "FAIL"
    failed += bool(errs)
    print(f"{status}  {name:42s} {r.primary:15s} {r.state:14s} conc={r.concomitant} AG={r.ag}", *errs)

# حالات خاصة
r = analyze(ph=7.40, paco2=40, hco3=24, na=140, cl=92)
assert r.ag == 24 and "met_acidosis" in r.concomitant and "met_alkalosis" in r.concomitant, r
r = analyze(ph=7.24, paco2=24, hco3=10, na=140, cl=100, albumin=2.0)
assert abs(r.ag_corrected - 35.0) < 1e-9, r.ag_corrected
r = analyze(ph=7.0, paco2=80, hco3=20)
assert r.warnings == [] and "crit_ph_low" in r.critical
r = analyze(ph=7.40, paco2=60, hco3=24)  # قيم غير متسقة
assert r.warnings, "should warn about Henderson-Hasselbalch mismatch"
# ---- التوقع السريري (Differential)
from differential import differential
from translations import EXAMPLES

def top(example):
    v = EXAMPLES[example]
    r = analyze(**v)
    d, _ = differential(r, v.get("lactate"), v.get("fio2"))
    return [k for k, lv in d if lv == "high"]

EXPECT_TOP = {"dka": "ketoacidosis", "copd": "copd", "opioid": "resp_depression", "anxiety": "anxiety_pain",
              "vomit": "vomiting", "mixed": "lactic", "hidden": "hidden_mixed", "ards": "gas_exchange"}
for ex, key in EXPECT_TOP.items():
    got = top(ex)
    ok = key in got
    failed += (not ok)
    print("PASS" if ok else "FAIL", f"differential[{ex}] -> {got}")
r = analyze(ph=7.28, paco2=30, hco3=14)  # حماض أيضي بدون Na/Cl
assert differential(r)[1] is True

print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
raise SystemExit(1 if failed else 0)
