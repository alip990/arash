"""Generate a dated supplementary report without mutating the earlier report."""
from docx import Document
from docx.shared import Pt,Cm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from pathlib import Path
import re
d=Document()
s=d.sections[0]
s.page_width=Cm(21);s.page_height=Cm(29.7)
s.left_margin=s.right_margin=Cm(2.4)
s.top_margin=s.bottom_margin=Cm(2.25)
def attr(parent,name,**atts):
 el=OxmlElement('w:'+name)
 for k,v in atts.items():el.set(qn('w:'+k),str(v))
 parent.append(el)
def p(t,size=12,bold=False,center=False,para=None):
 a=para if para is not None else d.add_paragraph()
 pr=a._p.get_or_add_pPr()
 attr(pr,'bidi')
 a.alignment=Align.CENTER if center else Align.LEFT
 a.paragraph_format.line_spacing=1.16
 a.paragraph_format.space_after=Pt(7)
 for st in re.split(r'([A-Za-z][A-Za-z0-9-]*)',t):
  if not st:continue
  rr=a.add_run(st);rr.bold=bold;rr.font.name='Liberation Serif';rr.font.size=Pt(size)
  props=rr._r.get_or_add_rPr()
  props.rFonts.set(qn('w:cs'),'Vazirmatn')
  if not re.match('[A-Za-z]',st):attr(props,'rtl')
  attr(props,'szCs',val=2*size)
  if bold:attr(props,'bCs')
def h(t):p(t,14,True)
title='بهینه سازی سبد اعتباری و نرخ سود در مدل BNPL با استفاده از الگوریتم یادگیری ماشین'
d.core_properties.title=title
p('پیوست اصلاحی گزارش پیشرفت پایان‌نامهٔ کارشناسی ارشد',16,True,True)
p(title,14,True,True)
p('آرش باهر  |  استاد راهنما دکتر محمدهادی زاهدی  |  ۲۹ دسامبر ۲۰۲۶',11,False,True)
p('این پیوست جایگزین جمع‌بندی نتایج و وضعیت انطباق در بخش‌های ۶ تا ۱۰ گزارش آذر ۱۴۰۵ است. جدول‌های قبلی، نتایج اجرای اولیه را نشان می‌دهند. اعداد زیر به بازآزمایی یا تحلیل تکمیلی مشخص‌شده در متن مربوط‌اند.')
h('۱. اصلاح تفسیر فرضیه‌ها')
p('ستون نقدی آزمون اولیه از فرضیهٔ اول پشتیبانی نکرد. در بازآزمایی روی ۱۰۰ هزار وام ۳۶ ماهه، مازاد اسمی قاعدهٔ مدل نسبت به رتبه‌های A تا C معادل ۱۵٫۳۲ میلیون دلار بیشتر بود. بازده هر دلار از ۸٫۴۴ به ۸٫۴۱ درصد رسید. برتری در مجموع با تأمین مالی بیشتر همراه بود.')
p('در فرضیهٔ دوم، اختلاف مازاد نقدی شبیه‌سازی‌شدهٔ S4 و S3 از مثبت ۱۲٫۶۹ به منفی ۱٫۷۹ میلیون دلار تغییر کرد. در فرضیهٔ سوم، S5 از S4 به اندازهٔ ۵۰٫۷۷ میلیون دلار پیش افتاد. نرخ سقف روی همان وام‌ها ۲٫۵۱ میلیون دلار از S5 جلوتر بود. بنابراین ادعای برتری در همهٔ آزمون‌ها کنار گذاشته می‌شود.')
p('در شبکهٔ واکنش مشتری، برتری S5 در هر دوازده حالت به تنظیم جداگانه برای هر محیط وابسته بود. با ضرایب ثابت تنها در پنج حالت از دوازده حالت، مازاد انتظاری S5 از S3 بیشتر بود. این شمارش احتمال موفقیت در بازار را نشان نمی‌دهد.')
h('۲. نتیجهٔ تحلیل دوهدفه')
p('برای مازاد انتظاری و احتمال نکول موزون به مبلغ، با قید پذیرش و اختلاف نرخ درآمدی، ۳۲ نقطه در اعتبارسنجی به دست آمد. در آزمون اکتشافی، S6 با پذیرش ۷۳٫۸۲ درصد و نکول تاریخی ۱۰ درصد، مازاد شبیه‌سازی‌شدهٔ ۱۱۹٫۵۵ میلیون دلار داشت. کنترل سقف روی همین سبد به ۱۲۲٫۰۶ میلیون دلار رسید. دادهٔ ۲۰۱۵ با اعتبارسنجی هم‌پوشانی دارد و قید شکاف نرخ در آن نقض شد.')
d.add_page_break()
h('۳. وضعیت نه مورد جدول انطباق گزارش پیشین')
rows=[('مورد','تغییر در نسخهٔ فعلی'),('عنوان انگلیسی','عبارت Interest Rate در هر دو صفحهٔ انگلیسی درج شد. ثبت ایرانداک باید تطبیق داده شود.'),('عنوان فارسی','عنوان عیناً از پیشنهادیه منتقل شد.'),('رشته و گرایش','عبارت پیشنهادیه ملاک موقت است. تأیید آموزش لازم است.'),('شبکهٔ عصبی','در هر دو اعتبارسنجی، میانگین دقت آن از مدل منفرد منتخب کمتر بود.'),('مرز پارتو','دو هدف و دو قید اجرا شد. جدول ۱۵-۴ و شکل ۱۰-۴ مرز اعتبارسنجی را نشان می‌دهند.'),('شارپ و سهم بازار','شارپ گروه‌های ماه صدور، سهم تعداد و مبلغ محاسبه شد. سهم بازار قابل مشاهده نیست.'),('متغیرهای خرید','فقدان سابقهٔ خرید و جنسیت تصریح شد. بررسی سن به دادهٔ دوم محدود است.'),('خروجی نرم‌افزاری','تابع تک‌درخواست و مدل ذخیره شدند. زمان پاسخ محلی با هزار درخواست اندازه‌گیری شد.'),('دادهٔ خرید اقساطی','چهار پرداخت در شش هفته با کارمزد فروشنده شبیه‌سازی شد. نتیجهٔ واقعی BNPL در دسترس نیست.')]
table=d.add_table(rows=0,cols=2);table.style='Table Grid';attr(table._tbl.tblPr,'bidiVisual')
table.autofit=False
for c,w in zip(table.columns,[4.1,12.1]):c.width=Cm(w)
for j,row in enumerate(rows):
 cells=table.add_row().cells
 for k,(cell,t) in enumerate(zip(cells,row)):
  cell.width=Cm([4.1,12.1][k]);p(t,11,j==0,False,cell.paragraphs[0])
h('۴. اقدام‌های باقیمانده')
p('تأیید نسخهٔ امضاشده، مشخصات آموزشی، تعریف قیود، نرخ مرجع، مفروضات شش‌هفته‌ای و منابع مورد اختلاف بر عهدهٔ دانشجو و استاد راهنماست. برای ادعای سود تجاری یا اعتبار بیرونی، دادهٔ مستقل خرید، پذیرش پیشنهاد، هزینه و بازپرداخت لازم است. این پیوست به منزلهٔ تأیید رسمی یا ارسال گزارش نیست.',12)
d.save('Progress_Report_Update.docx')
