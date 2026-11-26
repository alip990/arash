"""Assemble the final Persian MSc thesis (Word, RTL) from generated content + results.

Inputs:
  docs/fa_sections.json          Persian prose per section (generated separately)
  results/*.json|csv             experiment outputs
  figures/*.png                  Persian-labeled figures
  references/verified_sources.json  APA reference list
Output:
  docs/پایان‌نامه_نهایی.docx + docs/thesis_final.docx (same file, ASCII alias)
"""
import json, os
import pandas as pd

from docx_fa import (new_document, para, heading, ltr_para, fa_table, page_break,
                     add_figure)
from fa_utils import BASE, RESULTS, FIGS

DOCS = os.path.join(BASE, "docs")
REFS = os.path.join(BASE, "references")


def load():
    S = json.load(open(os.path.join(DOCS, "fa_sections.json")))
    eda = json.load(open(os.path.join(RESULTS, "eda_stats.json")))
    bench = pd.read_csv(os.path.join(RESULTS, "stage1_benchmark.csv"))
    s2 = json.load(open(os.path.join(RESULTS, "stage2_results.json")))
    sources = json.load(open(os.path.join(REFS, "verified_sources.json")))
    return S, eda, bench, s2, sources


def fmt_pct(x, d=1):
    return f"{x*100:.{d}f}٪"


def fmt_money(x):
    return f"{x:,.0f}"


def main():
    S, eda, bench, s2, sources = load()
    doc = new_document()

    # ------------------------------------------------------------- title page
    para(doc, S["university"], size=14, bold=True, align="center", space_after=2)
    para(doc, S["faculty"], size=13, bold=True, align="center", space_after=18)
    para(doc, "پایان‌نامه کارشناسی ارشد رشته مدیریت فناوری اطلاعات", size=13,
         align="center", space_after=14)
    para(doc, "عنوان:", size=12, align="center", space_after=4)
    para(doc, S["title_fa"], size=16, bold=True, align="center", space_after=18)
    para(doc, f"نگارش: {S['student']}", size=13, align="center", space_after=6)
    para(doc, f"استاد راهنما: {S['supervisor']}", size=13, align="center", space_after=6)
    para(doc, S["date_fa"], size=12, align="center", space_after=6)
    page_break(doc)

    # --------------------------------------------------------------- abstract
    heading(doc, "چکیده", 1)
    for p in S["abstract_fa"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    para(doc, "کلیدواژه‌ها: " + S["keywords_fa"], bold=True, space_after=12)
    page_break(doc)

    # -------------------------------------------------------- table of contents
    heading(doc, "فهرست مطالب", 1)
    for item, level in S["toc"]:
        para(doc, item, size=11.5, bold=(level == 0),
             first_line_indent=0.7 * level, space_after=2)
    page_break(doc)

    # ------------------------------------------------------------- chapter 1
    heading(doc, "فصل اول: کلیات تحقیق", 0)
    for sec_title, key in [
            ("۱-۱- مقدمه", "ch1_intro"),
            ("۱-۲- بیان مسئله", "ch1_problem"),
            ("۱-۳- اهمیت و ضرورت تحقیق", "ch1_importance"),
            ("۱-۴- اهداف تحقیق", "ch1_objectives"),
            ("۱-۵- سوالات و فرضیه‌های تحقیق", "ch1_questions"),
            ("۱-۶- روش‌شناسی کلی و قلمرو تحقیق", "ch1_scope"),
            ("۱-۷- تعریف واژگان کلیدی", "ch1_terms"),
            ("۱-۸- ساختار پایان‌نامه", "ch1_structure")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)
    page_break(doc)

    # ------------------------------------------------------------- chapter 2
    heading(doc, "فصل دوم: ادبیات و پیشینه تحقیق", 0)
    for sec_title, key in [
            ("۲-۱- مقدمه", "ch2_intro"),
            ("۲-۲- اعتبار خرید اقساطی (BNPL) و اقتصاد آن", "ch2_bnpl"),
            ("۲-۳- قیمت‌گذاری مبتنی بر ریسک در اعتبار مصرفی", "ch2_rbp"),
            ("۲-۴- یادگیری ماشین در امتیازدهی اعتباری", "ch2_ml"),
            ("۲-۵- امتیازدهی سودمحور و مدل‌های دومرحله‌ای", "ch2_profit"),
            ("۲-۶- ارزش مشتری در تصمیمات اعتباری", "ch2_clv"),
            ("۲-۷- بهینه‌سازی قیمت‌گذاری و پرتفوی اعتباری", "ch2_opt")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)

    heading(doc, "۲-۸- جمع‌بندی پیشینه و جدول مطالعات منتخب", 2)
    for p in S["ch2_summary"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    rows = [[r["cite_fa"], r["mechanism_fa"], r["data_fa"], r["result_fa"]]
            for r in S["ch2_table"]]
    fa_table(doc, ["مطالعه", "سازوکار/روش", "داده", "یافته کلیدی"], rows,
             col_widths=[3.4, 4.6, 3.2, 4.8], size=9.5)
    heading(doc, "۲-۹- شکاف تحقیقاتی", 2)
    for p in S["ch2_gap"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    page_break(doc)

    # ------------------------------------------------------------- chapter 3
    heading(doc, "فصل سوم: روش تحقیق", 0)
    for sec_title, key in [
            ("۳-۱- مقدمه و طرح کلی چارچوب دومرحله‌ای", "ch3_overview"),
            ("۳-۲- داده‌های تحقیق و انتخاب مجموعه‌داده", "ch3_data"),
            ("۳-۳- پیش‌پردازش و آماده‌سازی داده‌ها", "ch3_prep")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)

    # dataset description table
    fa_table(doc, ["متغیر", "شرح", "نقش در مدل"],
             [[r["var"], r["desc"], r["role"]] for r in S["ch3_vars_table"]],
             col_widths=[4.2, 6.8, 5.0], size=9.5)

    for sec_title, key in [
            ("۳-۴- مرحله اول: مدل ریسک اعتباری (برآورد احتمال نکول)", "ch3_stage1"),
            ("۳-۵- کالیبراسیون احتمال نکول", "ch3_calib"),
            ("۳-۶- تبیین‌پذیری مدل (SHAP)", "ch3_shap"),
            ("۳-۷- مرحله دوم: تابع نرخ سود پویا", "ch3_stage2")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)

    # core formulas (LTR block)
    for f in ["v_i = 0.70 · pctl(A_i) + 0.30 · pctl(I_i)",
              "r_i = clip( b(g_i) + min(K_RISK · PD_i , RISK_CAP) − K_VALUE · v_i ,  6% , 30% )",
              "E[π_i] = (1 − PD_i) · r_i · A_i − PD_i · LGD · A_i   ;   approve ⇔ E[π_i] > 0"]:
        ltr_para(doc, f, size=11, align="center", mono=True)

    for sec_title, key in [
            ("۳-۸- قاعده پذیرش مبتنی بر سود انتظاری", "ch3_approval"),
            ("۳-۹- بهینه‌سازی پرتفوی با الگوریتم ژنتیک", "ch3_ga"),
            ("۳-۱۰- راهبردهای مقایسه و معیارهای ارزیابی", "ch3_strategies"),
            ("۳-۱۱- اعتبارسنجی، تکرارپذیری و ملاحظات", "ch3_validity")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)
    page_break(doc)

    # ------------------------------------------------------------- chapter 4
    heading(doc, "فصل چهارم: تجزیه‌وتحلیل داده‌ها و یافته‌ها", 0)

    heading(doc, "۴-۱- آمار توصیفی و تحلیل اکتشافی", 2)
    for p in S["ch4_eda"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    add_figure(doc, os.path.join(FIGS, "fig_eda.png"),
               caption="شکل ۴-۱: توزیع مبلغ خرید و نرخ نکول به تفکیک رتبه اعتباری")
    add_figure(doc, os.path.join(FIGS, "fig_eda_rate.png"),
               caption="شکل ۴-۲: توزیع نرخ سود قراردادی بر حسب وضعیت بازپرداخت")

    heading(doc, "۴-۲- نتایج مرحله اول: مقایسه مدل‌های ریسک اعتباری", 2)
    for p in S["ch4_bench"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    b = bench.sort_values("PR_AUC", ascending=False)
    rows = [[r.model, r.imbalance, f"{r.AUC:.3f}", f"{r.PR_AUC:.3f}", f"{r.F1:.3f}",
             f"{r.Precision:.3f}", f"{r.Recall:.3f}", f"{r.Brier:.4f}"]
            for _, r in b.iterrows()]
    fa_table(doc, ["مدل", "روش توازن", "AUC", "PR-AUC", "F1", "دقت", "بازیابی", "Brier"],
             rows, size=9)

    heading(doc, "۴-۳- کالیبراسیون مدل منتخب", 2)
    for p in S["ch4_calib"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    add_figure(doc, os.path.join(FIGS, "fig_calibration.png"),
               caption="شکل ۴-۳: نمودار اتکاپذیری مدل منتخب، قبل و بعد از کالیبراسیون")

    heading(doc, "۴-۴- تبیین‌پذیری: عوامل مؤثر بر ریسک نکول", 2)
    for p in S["ch4_shap"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    if os.path.exists(os.path.join(FIGS, "fig_shap.png")):
        add_figure(doc, os.path.join(FIGS, "fig_shap.png"),
                   caption="شکل ۴-۴: اهمیت متغیرها بر اساس مقادیر SHAP")

    heading(doc, "۴-۵- نرخ سود پویا: رفتار تابع نرخ", 2)
    for p in S["ch4_rate"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    add_figure(doc, os.path.join(FIGS, "fig_rate_scatter.png"),
               caption="شکل ۴-۵: نرخ پویا در برابر ریسک و ارزش مشتری")

    heading(doc, "۴-۶- مثال کاربردی: دو متقاضی هم‌ریسک با ارزش متفاوت", 2)
    for p in S["ch4_example"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    ex = s2.get("example", {})
    if ex:
        hv, lv = ex["high_value"], ex["low_value"]
        fa_table(doc, ["متقاضی", "مبلغ خرید", "درآمد", "PD", "امتیاز ارزش", "نرخ پویا"],
                 [["پرارزش", fmt_money(hv["amt"]), fmt_money(hv["inc"]),
                   f"{hv['pd']:.3f}", f"{hv['v']:.2f}", fmt_pct(hv["rate_dyn"])],
                  ["کم‌ارزش", fmt_money(lv["amt"]), fmt_money(lv["inc"]),
                   f"{lv['pd']:.3f}", f"{lv['v']:.2f}", fmt_pct(lv["rate_dyn"])]])

    heading(doc, "۴-۷- بهینه‌سازی الگوریتم ژنتیک", 2)
    for p in S["ch4_ga"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    add_figure(doc, os.path.join(FIGS, "fig_ga_convergence.png"),
               caption="شکل ۴-۶: همگرایی الگوریتم ژنتیک روی مجموعه اعتبارسنجی")

    heading(doc, "۴-۸- مقایسه راهبردها روی پیامدهای واقعی", 2)
    for p in S["ch4_strategies"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    rows = [[r["strategy"], fmt_pct(r["approval_rate"]), fmt_pct(r["book_default_rate"]),
             fmt_money(r["total_profit"]), fmt_pct(r["ROI"], 2)]
            for r in s2["strategies"]]
    fa_table(doc, ["راهبرد", "نرخ پذیرش", "نرخ نکول پرتفوی", "سود کل (دلار)", "ROI"],
             rows, col_widths=[6.0, 2.6, 3.0, 3.4, 2.4], size=9.5)
    add_figure(doc, os.path.join(FIGS, "fig_strategy.png"),
               caption="شکل ۴-۷: سود کل، نرخ پذیرش و نکول به تفکیک راهبرد")

    heading(doc, "۴-۹- تحلیل حساسیت", 2)
    for p in S["ch4_sensitivity"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    add_figure(doc, os.path.join(FIGS, "fig_sensitivity.png"),
               caption="شکل ۴-۸: حساسیت سود کل به LGD و ضریب تخفیف ارزش")

    heading(doc, "۴-۱۰- آزمون استواری روی مجموعه‌داده دوم", 2)
    for p in S["ch4_robustness"]:
        para(doc, p, align="justify", first_line_indent=0.8)
    s2r = json.load(open(os.path.join(RESULTS, "stage2_results_rob.json")))
    rows = [[r["strategy"], fmt_pct(r["approval_rate"]), fmt_pct(r["book_default_rate"]),
             fmt_money(r["total_profit"]), fmt_pct(r["ROI"], 2)]
            for r in s2r["strategies"]]
    fa_table(doc, ["راهبرد", "نرخ پذیرش", "نرخ نکول پرتفوی", "سود کل (دلار)", "ROI"],
             rows, col_widths=[6.0, 2.6, 3.0, 3.4, 2.4], size=9.5)
    add_figure(doc, os.path.join(FIGS, "fig_strategy_rob.png"),
               caption="شکل ۴-۹: مقایسه راهبردها روی مجموعه‌داده استواری")
    page_break(doc)

    # ------------------------------------------------------------- chapter 5
    heading(doc, "فصل پنجم: نتیجه‌گیری و پیشنهادها", 0)
    for sec_title, key in [
            ("۵-۱- مرور یافته‌ها و پاسخ به سوالات تحقیق", "ch5_findings"),
            ("۵-۲- بحث و مقایسه با پیشینه", "ch5_discussion"),
            ("۵-۳- دلالت‌های مدیریتی برای صنعت BNPL", "ch5_managerial"),
            ("۵-۴- محدودیت‌های تحقیق", "ch5_limitations"),
            ("۵-۵- پیشنهادهایی برای تحقیقات آتی", "ch5_future")]:
        heading(doc, sec_title, 2)
        for p in S[key]:
            para(doc, p, align="justify", first_line_indent=0.8)
    page_break(doc)

    # ------------------------------------------------------------- references
    heading(doc, "منابع", 0)
    apa = sorted({s["apa"] for s in sources if s.get("apa")})
    for a in apa:
        ltr_para(doc, a, size=10.5, align="left", space_after=5)
    page_break(doc)

    # ------------------------------------------------------- English abstract
    heading(doc, "Abstract", 1)
    for p in S["abstract_en"]:
        ltr_para(doc, p, size=11.5, align="justify")
    ltr_para(doc, "Keywords: " + S["keywords_en"], size=11.5)
    ltr_para(doc, S["title_en"], size=13, align="center")

    out_fa = os.path.join(DOCS, "پایان‌نامه_نهایی.docx")
    doc.save(out_fa)
    import shutil
    shutil.copy(out_fa, os.path.join(DOCS, "thesis_final.docx"))
    print(f"[thesis] saved {out_fa}")


if __name__ == "__main__":
    main()
