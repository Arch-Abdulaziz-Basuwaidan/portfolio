"""Build the static portfolio from portfolio.pdf; requires PyMuPDF and Pillow."""
from pathlib import Path
import hashlib, json, shutil, sys
import fitz
from PIL import Image
root=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'_site'
out.mkdir(parents=True,exist_ok=True)
pdf=root/'portfolio.pdf'
version=hashlib.sha256(pdf.read_bytes()).hexdigest()[:12]
for name in ('index.html','style.css','viewer.js','portfolio.pdf'):
    if (root/name).resolve()!=(out/name).resolve(): shutil.copy2(root/name,out/name)
images=out/'pages'
if images.exists(): shutil.rmtree(images)
images.mkdir()
manifest={'version':version,'pages':[]}
with fitz.open(pdf) as doc:
    for i,p in enumerate(doc):
        rect=p.rect; scale=1900/max(rect.width,rect.height)
        pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False,colorspace=fitz.csRGB)
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        filename=f'page-{i+1:03d}.webp'; im.save(images/filename,'WEBP',quality=92,method=4)
        links=[]
        for l in p.get_links():
            r=l['from']; uri=l.get('uri','')
            a={'x':100*(r.x0-rect.x0)/rect.width,'y':100*(r.y0-rect.y0)/rect.height,'w':100*r.width/rect.width,'h':100*r.height/rect.height}
            if uri.startswith(('https://','http://','mailto:','tel:')):a['uri']=uri
            elif l.get('kind')==fitz.LINK_GOTO and l.get('page',-1)>=0:a['page']=l['page']+1
            else:continue
            links.append(a)
        manifest['pages'].append({'src':'pages/'+filename,'width':pix.width,'height':pix.height,'links':links})
(out/'manifest.js').write_text('window.PORTFOLIO_DATA = '+json.dumps(manifest,ensure_ascii=True,separators=(',',':'))+';\n',encoding='utf-8')
(out/'.nojekyll').touch()
print(f'Built {len(manifest["pages"])} pages, version {version}')
