---
title: ABG Analyzer
emoji: 🫁
colorFrom: green
colorTo: blue
sdk: streamlit
sdk_version: 1.44.1
python_version: "3.11"
app_file: app.py
pinned: false
---

# 🫁 ABG Analyzer — مفسّر غازات الدم الشرياني

موقع يدخل فيه الطبيب أو أخصائي الرعاية التنفسية نتائج غازات الدم (pH, PaCO₂, HCO₃, PaO₂) ويعرض فورًا:
الاضطراب الأساسي، التوقع السريري (الحالات الأرجح للمريض)، التعويض (Compensation)، الحاد/المزمن، الاضطرابات المصاحبة، Anion Gap، Delta ratio، الأكسجة، مع رأي شجرة قرار (Decision Tree). عربي + English، ووضع فاتح (افتراضي) أو داكن من المفتاح فوق.

> ⚠️ أداة تعليمية فقط، وليست بديلًا عن التقييم السريري.

## 📁 محتويات المشروع

| الملف | وظيفته |
|---|---|
| `app.py` | الواجهة (Streamlit) |
| `abg_engine.py` | **قلب المشروع**: نظام القواعد (بايثون فقط، من غير واجهة) |
| `tree_model.py` | توليد البيانات وتدريب شجرة القرار (بيتدرب وقت التشغيل، مفيش ملف موديل) |
| `differential.py` | التوقع السريري: ترتيب الحالات المرضية الأرجح (Differential) |
| `explain.py` | يحوّل نتيجة المحرك لنصوص الشرح |
| `assets/` | اللوجو (`logo.svg`) وأيقونة الموقع (`logo.png`) |
| `translations.py` | نصوص الواجهة عربي/إنجليزي + الحالات التجريبية |
| `test_engine.py` | اختبارات لحالات سريرية معروفة |
| `training/train_report.py` | يطلّع أرقام ورسومات الشجرة للتقرير |
| `requirements.txt` | المكتبات |

## 🚀 التشغيل على جهازك (اختياري)

```bash
pip install -r requirements.txt
python test_engine.py        # لازم تشوف ALL PASSED
streamlit run app.py
```
(Python 3.10 أو 3.11 أو 3.12)

## ☁️ الرفع على Hugging Face Spaces (مجاني)

1. اعمل حساب على https://huggingface.co
2. **New ← Space**، اختار **SDK: Streamlit** و **Hardware: CPU basic (Free)** و **Public**.
3. **Files ← Add file ← Upload files**، واسحب **كل محتويات** الفولدر (بما فيها `.streamlit` و `README.md`) ← **Commit changes**.
4. استنى لحد ما الحالة تبقى **Running**.

> مفيش تدريب على Colab ولا ملف موديل كبير في المشروع ده، فمفيش LFS ولا مشاكل إصدارات TensorFlow.

## 🧪 أرقام التقرير

```bash
python training/train_report.py
```
بيحفظ في فولدر `training/`: `results.json` (الدقة) و `confusion_matrix.png` و `decision_tree.png` و `tree_rules.txt`.

## 🛠️ مشاكل شائعة

| المشكلة | الحل |
|---|---|
| الموقع بيطلع "القيم خارج المدى" | الوحدات: mmHg و mmol/L و g/dL، وراجع خانة pH (مثلًا 7.40 مش 740) |
| تحذير "القيم غير متسقة" | الـ pH مش متوافق مع PaCO₂ و HCO₃ (معادلة هندرسون-هاسلباخ) — راجع الإدخال |
| الـ AG مش ظاهر | لازم تدخل Na و Cl |
| أول فتح للموقع بطيء شوية | شجرة القرار بتتدرب مرة واحدة (ثواني) وبعدها بتتخزن |

## ⚠️ حدود المشروع
المعادلات تقريبية وتفترض عينة شريانية سليمة. الشجرة بتتعلم من بيانات مولّدة مش من مرضى حقيقيين. الأداة مش بديل عن الطبيب.
