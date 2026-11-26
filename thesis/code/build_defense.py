"""Assemble the Persian defense-preparation document (Word, RTL) from the raw JSON."""
import json, os

from docx_fa import new_document, para, heading, page_break
from fa_utils import BASE

DOCS = os.path.join(BASE, "docs")


def main():
    res = json.load(open(os.path.join(DOCS, "defense_prep_raw.json")))
    ans_by_q = {a["question_fa"][:60]: a["answer_fa"] for a in res["answers"]}
    persona_fa = {"methodologist": "استاد روش تحقیق", "economist": "استاد مالی و اقتصاد",
                  "novelty-skeptic": "داور خارجی (نوآوری)"}

    doc = new_document()
    para(doc, "آمادگی جلسه دفاع", size=18, bold=True, align="center", space_after=4)
    para(doc, "بهینه‌سازی سبد اعتباری و نرخ سود در مدل BNPL با استفاده از الگوریتم‌های یادگیری ماشین",
         size=13, bold=True, align="center", space_after=14)
    para(doc, "این سند شامل ۱۵ پرسش دشوار احتمالی کمیته دفاع به‌همراه پاسخ‌های پیشنهادی مبتنی بر "
              "نتایج واقعی پژوهش، و طرح کلی اسلایدهای ارائه است. پرسش‌ها توسط سه «شخصیت» منتقد "
              "(روش تحقیق، مالی/اقتصاد، داور خارجی) و بر پایه دقیق‌ترین نقاط ضعف واقعی کار تولید شده‌اند.",
         align="justify", space_after=14)

    heading(doc, "بخش اول: پرسش‌های دشوار و پاسخ‌های پیشنهادی", 1)
    for i, q in enumerate(res["questions"], 1):
        heading(doc, f"پرسش {i} — {persona_fa.get(q.get('persona', ''), '')}", 2)
        para(doc, q["question_fa"], align="justify", size=11.5)
        ans = ans_by_q.get(q["question_fa"][:60], "")
        para(doc, "پاسخ پیشنهادی:", bold=True, size=11.5, space_after=3)
        para(doc, ans, align="justify", size=11.5, space_after=14)

    page_break(doc)
    heading(doc, "بخش دوم: طرح کلی اسلایدهای دفاع", 1)
    for i, s in enumerate(res["slides"], 1):
        heading(doc, f"اسلاید {i}: {s['title_fa']}", 3)
        for b in s["bullets_fa"]:
            para(doc, "• " + b, size=11, space_after=2)

    out = os.path.join(DOCS, "آمادگی_دفاع.docx")
    doc.save(out)
    import shutil
    shutil.copy(out, os.path.join(DOCS, "defense_prep.docx"))
    print(f"[defense] saved {out}")


if __name__ == "__main__":
    main()
