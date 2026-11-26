"""Merge chapter-section JSONs + document metadata into docs/fa_sections.json,
applying the terminology normalization requested by the content reviewers."""
import json, os

from fa_utils import BASE

DOCS = os.path.join(BASE, "docs")

# reviewer-driven terminology unification (applied to every Persian string)
NORMALIZE = [
    ("انتخاب نامساعد", "گزینش نامساعد"),
    ("درخت‌های گرادیان تقویتی", "مدل‌های درختی تقویت گرادیانی"),
    ("گرادیان بوستینگ", "تقویت گرادیانی"),
    ("اداره حمایت مالی از مصرف‌کننده ایالات متحده", "نهاد حمایت از مصرف‌کنندگان مالی آمریکا"),
    ("اداره حمایت مالی از مصرف‌کننده", "نهاد حمایت از مصرف‌کنندگان مالی آمریکا"),
    ("ناکامی پرداخت کارت‌های اعتباری", "نکول پرداخت کارت‌های اعتباری"),
    ("۳٫۲", "۳/۲"), ("٫", "/"),          # unify decimal separator to slash style
    ("واحد پایه", "نقطهٔ پایه"),
    ("Basten & Juelsrud, 2026", "Basten & Juelsrud, 2023"),
    ("Basten &amp; Juelsrud, 2026", "Basten &amp; Juelsrud, 2023"),
    ("استواری‌سنجی", "استوارسنجی"),
]


def norm(x):
    if isinstance(x, str):
        for a, b in NORMALIZE:
            x = x.replace(a, b)
        return x
    if isinstance(x, list):
        return [norm(i) for i in x]
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    return x


META = {
    "university": "دانشگاه ..............",           # to be filled by the student
    "faculty": "دانشکده ..............",
    "title_fa": "بهینه‌سازی سبد اعتباری و نرخ سود در مدل BNPL با استفاده از الگوریتم‌های یادگیری ماشین",
    "title_en": "Optimization of Credit Portfolio and Profit Rate in the BNPL Model Using Machine Learning Algorithms",
    "student": "آرش باهر",
    "supervisor": "..............",
    "date_fa": "تیر ۱۴۰۵",
    "keywords_fa": "ارزیابی ریسک اعتباری، یادگیری ماشین، نرخ سود پویا، ارزش مشتری، الگوریتم ژنتیک، اکنون بخر بعداً بپرداز (BNPL)",
    "keywords_en": "Credit Risk Assessment, Machine Learning, Dynamic Profit Rate, Customer Value, Genetic Algorithm, Buy Now Pay Later (BNPL)",
    "toc": [
        ["چکیده", 0],
        ["فصل اول: کلیات تحقیق", 0],
        ["۱-۱- مقدمه", 1], ["۱-۲- بیان مسئله", 1], ["۱-۳- اهمیت و ضرورت تحقیق", 1],
        ["۱-۴- اهداف تحقیق", 1], ["۱-۵- سوالات و فرضیه‌های تحقیق", 1],
        ["۱-۶- روش‌شناسی کلی و قلمرو تحقیق", 1], ["۱-۷- تعریف واژگان کلیدی", 1],
        ["۱-۸- ساختار پایان‌نامه", 1],
        ["فصل دوم: ادبیات و پیشینه تحقیق", 0],
        ["۲-۱- مقدمه", 1], ["۲-۲- اعتبار خرید اقساطی (BNPL) و اقتصاد آن", 1],
        ["۲-۳- قیمت‌گذاری مبتنی بر ریسک در اعتبار مصرفی", 1],
        ["۲-۴- یادگیری ماشین در امتیازدهی اعتباری", 1],
        ["۲-۵- امتیازدهی سودمحور و مدل‌های دومرحله‌ای", 1],
        ["۲-۶- ارزش مشتری در تصمیمات اعتباری", 1],
        ["۲-۷- بهینه‌سازی قیمت‌گذاری و پرتفوی اعتباری", 1],
        ["۲-۸- جمع‌بندی پیشینه و جدول مطالعات منتخب", 1], ["۲-۹- شکاف تحقیقاتی", 1],
        ["فصل سوم: روش تحقیق", 0],
        ["۳-۱- مقدمه و طرح کلی چارچوب دومرحله‌ای", 1],
        ["۳-۲- داده‌های تحقیق و انتخاب مجموعه‌داده", 1],
        ["۳-۳- پیش‌پردازش و آماده‌سازی داده‌ها", 1],
        ["۳-۴- مرحله اول: مدل ریسک اعتباری (برآورد احتمال نکول)", 1],
        ["۳-۵- کالیبراسیون احتمال نکول", 1], ["۳-۶- تبیین‌پذیری مدل (SHAP)", 1],
        ["۳-۷- مرحله دوم: تابع نرخ سود پویا", 1],
        ["۳-۸- قاعده پذیرش مبتنی بر سود انتظاری", 1],
        ["۳-۹- بهینه‌سازی پرتفوی با الگوریتم ژنتیک", 1],
        ["۳-۱۰- راهبردهای مقایسه و معیارهای ارزیابی", 1],
        ["۳-۱۱- اعتبارسنجی، تکرارپذیری و ملاحظات", 1],
        ["فصل چهارم: تجزیه‌وتحلیل داده‌ها و یافته‌ها", 0],
        ["۴-۱- آمار توصیفی و تحلیل اکتشافی", 1],
        ["۴-۲- نتایج مرحله اول: مقایسه مدل‌های ریسک اعتباری", 1],
        ["۴-۳- کالیبراسیون مدل منتخب", 1],
        ["۴-۴- تبیین‌پذیری: عوامل مؤثر بر ریسک نکول", 1],
        ["۴-۵- نرخ سود پویا: رفتار تابع نرخ", 1],
        ["۴-۶- مثال کاربردی: دو متقاضی هم‌ریسک با ارزش متفاوت", 1],
        ["۴-۷- بهینه‌سازی الگوریتم ژنتیک", 1],
        ["۴-۸- مقایسه راهبردها روی پیامدهای واقعی", 1],
        ["۴-۹- تحلیل حساسیت", 1],
        ["۴-۱۰- آزمون استواری روی مجموعه‌داده دوم", 1],
        ["فصل پنجم: نتیجه‌گیری و پیشنهادها", 0],
        ["۵-۱- مرور یافته‌ها و پاسخ به سوالات تحقیق", 1],
        ["۵-۲- بحث و مقایسه با پیشینه", 1],
        ["۵-۳- دلالت‌های مدیریتی برای صنعت BNPL", 1],
        ["۵-۴- محدودیت‌های تحقیق", 1],
        ["۵-۵- پیشنهادهایی برای تحقیقات آتی", 1],
        ["منابع", 0],
        ["Abstract", 0],
    ],
}


def main():
    merged = dict(META)
    for part in ("fa_sections_ch1ch2.json", "fa_sections_ch3.json",
                 "fa_sections_ch4ch5.json"):
        path = os.path.join(DOCS, part)
        if os.path.exists(path):
            merged.update(json.load(open(path)))
        else:
            print(f"[merge] WARNING missing {part}")
    merged = norm(merged)
    out = os.path.join(DOCS, "fa_sections.json")
    json.dump(merged, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"[merge] wrote {out} with {len(merged)} keys")


if __name__ == "__main__":
    main()
