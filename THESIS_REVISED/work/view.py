from PIL import Image,ImageOps,ImageDraw
from subprocess import run,check_output
import sys
doc='Revised_Master_Thesis.pdf'
p=check_output(['pdftotext','-layout',doc,'-']).decode().split('\f')[:-1]
print([(i+1,len(t.strip()),' '.join(t.split())[:22]) for i,t in enumerate(p) if len(t.strip())<185 or i<21 or i>80])
ids=list(map(int,sys.argv[1:]))
out=Image.new('RGB',(3*475,675*((len(ids)+2)//3)),'#999999')
for j,i in enumerate(ids):
 run(['pdftoppm','-scale-to','667','-f',str(i),'-l',str(i),'-singlefile','-png',doc,'work/page'])
 out.paste(Image.open('work/page.png'),(j%3*475,j//3*675))
out.save('work/view.png')
