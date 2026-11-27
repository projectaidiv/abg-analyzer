"""بيطلّع أرقام ورسومات شجرة القرار للتقرير. شغّله من فولدر المشروع:
    python training/train_report.py
"""
import json
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay
from sklearn.tree import plot_tree

import tree_model

clf, rep = tree_model.train()
depth_table = {}
for d in (4, 6, 8, 10):
    _, r = tree_model.train(max_depth=d)
    depth_table[d] = round(r["test_accuracy"] * 100, 2)
rep["accuracy_by_depth"] = depth_table
print(json.dumps({k: v for k, v in rep.items() if k not in ("confusion", "rules")}, indent=1))

(OUT / "tree_rules.txt").write_text(rep["rules"], encoding="utf-8")
(OUT / "results.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")

fig, ax = plt.subplots(figsize=(7, 6))
ConfusionMatrixDisplay(np.array(rep["confusion"]), display_labels=rep["labels"]).plot(
    ax=ax, cmap="Blues", colorbar=False, xticks_rotation=45)
plt.tight_layout()
plt.savefig(OUT / "confusion_matrix.png", dpi=150)

fig, ax = plt.subplots(figsize=(22, 9))
plot_tree(clf, feature_names=tree_model.FEATURES, class_names=list(clf.classes_),
          filled=True, max_depth=3, fontsize=7, ax=ax)
plt.tight_layout()
plt.savefig(OUT / "decision_tree.png", dpi=130)
