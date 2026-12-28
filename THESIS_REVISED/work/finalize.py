# Execute with the document builder namespace before serialization.
for p in body.iter(w('p')):
 for rr in p.findall(w('r')):
  te=rr.find(w('t'))
  if te is None or not te.text:continue
  if re.search('[آ-ی]',te.text):
   font=rr.find('.//'+w('rFonts'))
   if font is not None:font.set(w('cs'),'B Nazanin')
   if p is b[46]:small(rr,28)
  if p in [b[295],b[298],b[306]]:te.text=te.text.replace('اجرای جدید','اجرای مدت‌دار')
  if p not in refs and p not in [b[472],b[473]]:te.text=re.sub(r'(?<=[۰-۹])/(?=[۰-۹])','٫',te.text)
cell(300,0,2,'اجرای مدت‌دار')
edit(295,'در اجرای مدت‌دار، برازندگی بهترین عضو از ۸۸٫۰۶ به ۸۸٫۵۸ میلیون دلار در نسل هفتم رسید و تا نسل چهلم ثابت ماند. در اجرای تک‌دوره‌ای، افزایش از ۱۷٫۱۳ به ۱۷٫۴۲ میلیون دلار بود (شکل ۶-۴). ثبات برازندگی به‌تنهایی بهینگی سراسری را نشان نمی‌دهد.')
edit(319,'برای H2، با ثابت گرفتن رفتار، اختلاف شبیه‌سازی‌شدهٔ S4 و S3 در اجرای مدت‌دار مثبت بود. در اجرای اول فاصلهٔ اختلاف شامل صفر بود. در آزمون حذف رتبه، هم‌زمان با تغییر مبنای نرخ، اختلاف انتظاری منفی و اختلاف نقدی نزدیک صفر شد. در شبکهٔ پاسخ مشتری نیز S4 در نه حالت از دوازده حالت از S3 عقب ماند.')
edit(211,'تعدیل بهره در نرخ خلاف‌واقع~ در دو گام محاسبه شد. ابتدا بهرهٔ برنامه‌ریزی‌شدهٔ جدید بر بهرهٔ قراردادیِ برنامه‌ریزی‌شده تقسیم و یک واحد از نسبت کم شد. حاصل در بهرهٔ مبنا ضرب و به مازاد ثبت‌شده افزوده شد. بهرهٔ مبنا در وام تسویه‌شده بخش نامنفی مازاد ثبت‌شده و در وام سوخت‌شده بهرهٔ وصول‌شده است. در نرخ قراردادی تعدیل صفر است. این کنترل محاسباتی رفتار مشتری را در نرخ دیگر تأیید نمی‌کند.')
for t in body.iter(w('t')):
 if t.text:t.text=t.text.replace('آخرین پرداخت مثبتِ زمانی','آخرین پرداخت ثبت‌شده').replace('بر‌ا‌یر','برایر').replace('زیان خالص','زیان خالص').replace('بزرگ‌تر نشان','بزرگ‌تر نشان')
for p in list(body):
 if txt(p).startswith('در مقایسهٔ دوم، فاصلهٔ مبتنی'):
  put2=lambda st:p.addprevious(put(cp(b[45]),st))
  put2('چرا قاعدهٔ پایه با وجود افزایش میانگین نرخ، عایدی کمتری داشت؟ در مقایسه با S3، تعداد ۴۲۲ وام به سبد S4 اضافه شد که در نرخ قرارداد ۰٫۲۰ میلیون دلار به مازاد افزود. تغییر فرضی نرخ در این سبد ۱٫۹۹ میلیون دلار از مازاد کاست. میانگین مبلغ در ۵۵٬۳۲۰ وامی که نرخشان افزایش یافت حدود ۹٬۹۱۳ دلار و در سایر وام‌های منتخب ۱۵٬۶۱۶ دلار بود. به این ترتیب، تغییر متوسط نرخ در همین سبد مثبت ۳۳٫۶۰ نقطهٔ پایه بود ولی با وزن‌دهی بر اساس اصل تأمین‌شده، تغییر به منفی ۱۱٫۲۲ نقطهٔ پایه رسید.')
 if txt(p).startswith('۳-۱۳-۴ نقش'):
  p.addprevious(put(cp(b[45]),'در بازآزمایی، با ضرایب ثابت و برآورد خالص دو حالت، اختلاف انتظاری S5 و S3 در شبکهٔ رفتاری از منفی ۲۹٫۱۵ تا مثبت ۲۱٫۵۴ میلیون دلار بود. تنها در پنج حالت برتری باقی ماند. برای نمونه، با حساسیت نکول صفر و تغییر حساسیت قیمت از ۱۰ به ۲۵، اختلاف از مثبت ۱۱٫۱۰ به منفی ۳٫۶۳ میلیون دلار رسید. این تغییر علامت به انتخاب ضرایب فرضی وابسته است.'))
 if txt(p).startswith('جدول ۱۲-۴:') or txt(p).startswith('جدول ۱۳-۴:') or txt(p).startswith('جدول ۱۴-۴:') or p is b[315]:
  t=p.getnext()
  for row in t.findall(w('tr'))[:-1]:
   for pp in row.iter(w('pPr')):
    if pp.find(w('keepNext')) is None:pp.insert(0,E.Element(w('keepNext')))
# Keep signed confidence limits readable in RTL text.
for tb in [b[316],b[347],b[308]]:
 for line in tb.iter(w('p')):
  st=txt(line)
  if '[' in st:
   value,interval=st.split('[')
   lo,hi=interval.strip(']').split('،')
   put(line,value.strip()+'  ['+lo.strip()+' , '+hi.strip()+']',True)
   pp=line.find(w('pPr'))
   if pp.find(w('bidi')) is not None:pp.find(w('bidi')).set(w('val'),'0')
   for rr in line.findall(w('r')):
    rr.find(w('rPr')).append(E.Element(w('rtl'),{w('val'):'0'}))
    small(rr,20)
# A separate cash-flow equation in LTR to avoid direction ambiguity.
for p in body:
 if txt(p).startswith('اگر احتمال نکول را با'):
  put(p,'اگر احتمال نکول را با p، ارزش فعلی بهرهٔ کامل را با F، ارزش فعلی بهره تا ماه چهاردهم را با J و ارزش فعلی زیان را با L نشان دهیم، مازاد انتظاری طبق عبارت زیر محاسبه می‌شود. در حالت پایه نرخ تنزیل صفر است. در تحلیل حساسیت نرخ سالانه بر دوازده تقسیم شده و زیان در ماه چهاردهم تنزیل می‌شود.')
  q=put(cp(b[472]),'E[π] = (1 − p) × F + p × (J − L)',True)
  q.find('.//'+w('jc')).set(w('val'),'center');p.addnext(q)
  q.addnext(put(cp(b[45]),'چون زیان از مجموع دریافتی‌ها به دست آمده، افزودن بهرهٔ پیش از نکول می‌تواند آن را دوباره منظور کند. در بازآزمایی، خالص دریافتی حالت نکول فقط یک بار وارد شده است. در نرخ صفر، قسط برابر اصل تقسیم بر تعداد اقساط است.'))
  break
# Give Word a cached result and retain its original updateable fields.
if Path('work/cache_indexes').exists():
 for num,id in enumerate([49,51,53]):
  p=b[id];items=list(p)
  opening=items[1:4];closing=items[-1]
  assert closing.find(w('fldChar')).get(w('fldCharType'))=='end'
  lines=Path('work/toc'+str(num)+'.txt').read_text().splitlines()
  for j,st in enumerate(lines):
   q=cp(p);pr=q.find(w('pPr'))
   for el in list(q)[1:]:q.remove(el)
   tabs=E.Element(w('tabs'));E.SubElement(tabs,w('tab'),{w('val'):'right',w('leader'):'dot',w('pos'):'8360'});pr.append(tabs)
   if j==0:
    for x in opening:q.append(cp(x))
   for k,part in enumerate(st.split('\t')):
    el=cp(items[4]);el.find(w('t')).text=part
    if k==1:E.SubElement(E.SubElement(q,w('r')),w('tab'))
    q.append(el)
   if j==len(lines)-1:q.append(cp(closing))
   p.addprevious(q)
  body.remove(p)
