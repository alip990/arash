import os,subprocess,uno,time
from pathlib import Path
from com.sun.star.beans import PropertyValue
def prop(n,v):
 x=PropertyValue();x.Name=n;x.Value=v;return x
root=Path.cwd()
f=root/'work/fonts.conf'
f.write_text(f'<fontconfig><include>/etc/fonts/fonts.conf</include><dir>{root}/original/fonts</dir><alias binding="strong"><family>B Nazanin</family><prefer><family>Vazirmatn</family></prefer></alias></fontconfig>')
os.environ['FONTCONFIG_FILE']=str(f)
name='rev'+str(os.getpid())
proc=subprocess.Popen(['soffice','-env:UserInstallation='+(root/'work/office').as_uri(),'--headless','--accept=pipe,name='+name+';urp;StarOffice.ComponentContext','--norestore','--nodefault'])
local=uno.getComponentContext()
resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
for i in range(120):
 try:ctx=resolver.resolve('uno:pipe,name='+name+';urp;StarOffice.ComponentContext');break
 except Exception:time.sleep(.2)
desk=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
try:
 doc=desk.loadComponentFromURL((root/'Revised_Master_Thesis.docx').as_uri(),'_blank',0,(prop('Hidden',True),))
 for _ in range(3):
  doc.calculateAll() if hasattr(doc,'calculateAll') else doc.refresh()
  for i in range(doc.DocumentIndexes.Count):doc.DocumentIndexes.getByIndex(i).update()
  print(doc.CurrentController.PageCount,doc.DocumentIndexes.Count)
 doc.storeToURL((root/'Revised_Master_Thesis.pdf').as_uri(),(prop('FilterName','writer_pdf_Export'),))
 for i in range(doc.DocumentIndexes.Count):
  (root/f'work/toc{i}.txt').write_text(doc.DocumentIndexes.getByIndex(i).Anchor.String)
 doc.close(True)
finally:desk.terminate()
