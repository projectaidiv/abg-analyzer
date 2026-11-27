"""شجرة القرار (Decision Tree) لتصنيف الاضطراب الأساسي من pH و PaCO2 و HCO3.

الفكرة: بنولّد بيانات مخبرية متسقة فسيولوجيًا (باستخدام معادلة هندرسون-هاسلباخ)،
ونعمل لها تصنيف بنظام القواعد (abg_engine)، وبعدين ندرّب شجرة قرار على البيانات دي.
الشجرة بتتدرب في ثواني وقت تشغيل الموقع (من غير ملف موديل)، فمفيش مشاكل إصدارات.
"""
from __future__ import annotations

import numpy as np

from abg_engine import PRIMARY_CODES, analyze, calc_ph

FEATURES = ["pH", "PaCO2", "HCO3"]
SEED = 42


def build_dataset(n: int = 20000, seed: int = SEED):
    rng = np.random.default_rng(seed)
    n_wide = int(n * 0.8)
    n_near = n - n_wide
    paco2 = np.concatenate([rng.uniform(12, 110, n_wide), rng.uniform(30, 50, n_near)])
    hco3 = np.concatenate([rng.uniform(5, 50, n_wide), rng.uniform(18, 30, n_near)])
    ph = np.array([calc_ph(h, p) for h, p in zip(hco3, paco2)]) + rng.normal(0, 0.015, n)
    keep = (ph >= 6.8) & (ph <= 7.8)
    ph, paco2, hco3 = np.round(ph[keep], 2), np.round(paco2[keep], 1), np.round(hco3[keep], 1)
    X = np.column_stack([ph, paco2, hco3])
    y = np.array([analyze(a, b, c).primary for a, b, c in X])
    return X, y


def train(max_depth: int = 8):
    """يرجّع (الشجرة، تقرير المقاييس)."""
    from sklearn.metrics import accuracy_score, confusion_matrix
    from sklearn.model_selection import train_test_split
    from sklearn.tree import DecisionTreeClassifier, export_text

    X, y = build_dataset()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=SEED, stratify=y)
    clf = DecisionTreeClassifier(max_depth=max_depth, class_weight="balanced", random_state=SEED)
    clf.fit(Xtr, ytr)
    pred = clf.predict(Xte)
    labels = [c for c in PRIMARY_CODES if c in set(y)]
    report = {
        "test_accuracy": float(accuracy_score(yte, pred)),
        "n_train": int(len(ytr)),
        "n_test": int(len(yte)),
        "depth": int(clf.get_depth()),
        "leaves": int(clf.get_n_leaves()),
        "labels": labels,
        "confusion": confusion_matrix(yte, pred, labels=labels).tolist(),
        "rules": export_text(clf, feature_names=FEATURES, max_depth=4),
    }
    return clf, report


def predict(clf, ph: float, paco2: float, hco3: float) -> str:
    return str(clf.predict(np.array([[ph, paco2, hco3]]))[0])
