"""Bounded discovery only. No automated promotion to evaluated experiences."""
import datetime as dt, hashlib, json, re, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode,urljoin,urlsplit,urlunsplit
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1]/'public/data'
JP='https://www.povertyactionlab.org/es/evaluaciones'
CP='https://www.cippec.org/proyecto/imppacto-evaluaciones-independientes/'
WB='https://search.worldbank.org/api/v3/wds'
BID='https://api.crossref.org/works'
SOURCES=[('J-PAL',JP,'Índice público de evaluaciones; referencias para revisar.'),('Banco Mundial','https://documents.worldbank.org/en/publication/documents-reports/api','API documental: Argentina y América Latina.'),('BID','https://publications.iadb.org/','Metadatos Crossref del prefijo 10.18235, búsqueda temática.'),('CIPPEC',CP,'Índice público de evaluaciones independientes.')]
MANUAL=[{'name':'SIEMPRO','url':'https://www.argentina.gob.ar/politicassociales/siempro/monitoreo-y-evaluacion/evaluaciones-realizadas-y-en-curso','method':'Consulta manual pendiente de acceso estructurado verificable.'},{'name':'CEPAL','url':'https://repositorio.cepal.org/','method':'Consulta manual; cosecha de metadatos sujeta a coordinación con la biblioteca según sus condiciones de uso.'}]
def load(name): return json.loads((ROOT/(name+'.json')).read_text(encoding='utf-8'))
def save(name,obj):
 p=ROOT/(name+'.json'); t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if not unicodedata.combining(c))
def canonical(url):
 p=urlsplit(url); path=re.sub(r'^/es/(?=evaluation/|policy-insight/)','/',p.path).rstrip('/')
 if p.scheme!='https' or not p.hostname or p.username or p.password: raise ValueError('URL no válida')
 return urlunsplit(('https',p.netloc.lower(),path,'',''))
def item(source,title,url,date=None):
 key=canonical(url); return {'id':hashlib.sha256(key.encode()).hexdigest()[:24],'source':source,'title':' '.join(str(title).split())[:500],'url':url,'date':date,'evidence_status':'candidate'}
def fetch(url):
 for i in range(2):
  try:
   with urlopen(Request(url,headers={'User-Agent':'BEPP-Chaco/1.0 (public metadata research)','Accept':'application/json,text/html'}),timeout=20) as r:
    b=r.read(5_000_001)
    if len(b)>5_000_000: raise ValueError('Respuesta demasiado grande')
    return b.decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
  except (OSError,ValueError):
   if i: raise
   time.sleep(2)
class Links(HTMLParser):
 def __init__(self): super().__init__();self.current=None;self.items=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.current=[dict(attrs).get('href',''),[]]
 def handle_data(self,data):
  if self.current:self.current[1].append(data)
 def handle_endtag(self,tag):
  if tag=='a' and self.current:
   self.items.append((self.current[0],' '.join(' '.join(self.current[1]).split())));self.current=None
def links(page):
 p=Links();p.feed(fetch(page));return [(urljoin(page,u),t) for u,t in p.items if u and len(t)>12]
def jpal():
 found=[]
 for u,t in links(JP):
  p=urlsplit(u)
  if p.hostname in ('www.povertyactionlab.org','povertyactionlab.org') and re.search(r'/(?:es/)?evaluation/[^/]+',p.path) and len(t)>20: found.append(item('J-PAL',t,u))
 if not found: raise ValueError('Índice sin enlaces de evaluación reconocibles')
 return found[:80]
def cippec():
 found=[]
 for u,t in links(CP):
  p=urlsplit(u)
  if p.hostname in ('www.cippec.org','cippec.org') and '/publicacion/' in p.path and any(w in norm(t+' '+p.path) for w in ['evaluacion','impacto','resultados','implementacion','experiencias']): found.append(item('CIPPEC',t,u))
 if not found: raise ValueError('Índice sin publicaciones reconocibles')
 return found[:60]
def wb():
 params={'format':'json','qterm':'impact evaluation','count_exact':'Argentina^Brazil^Colombia^Mexico^Peru^Uruguay^Chile^Paraguay^Bolivia','fl':'display_title,url,docdt','rows':60}
 d=json.loads(fetch(WB+'?'+urlencode(params))); docs=d.get('documents')
 if not isinstance(docs,dict): raise ValueError('Formato de documentos inesperado')
 out=[]
 for k,x in docs.items():
  if not isinstance(x,dict):continue
  title=x.get('display_title');u=x.get('url')
  if title and isinstance(u,str) and u.startswith('https://'):out.append(item('Banco Mundial',title,u,str(x.get('docdt',''))[:10] or None))
 if docs and not out: raise ValueError('No se reconocieron fichas documentales')
 return out

def bid():
 params={'filter':'prefix:10.18235','query.bibliographic':'impact evaluation Latin America public policy','rows':60,'select':'DOI,title,published'}
 d=json.loads(fetch(BID+'?'+urlencode(params))); docs=d['message']['items'];out=[]
 for x in docs:
  doi=x.get('DOI','');titles=x.get('title',[])
  if doi.startswith('10.18235/') and titles:
   parts=x.get('published',{}).get('date-parts',[[]])[0];out.append(item('BID',titles[0],'https://doi.org/'+doi,str(parts[0]) if parts else None))
 if docs and not out:raise ValueError('No se reconocieron DOI')
 return out

def merge(previous,cases,batches):
 known={canonical(x['url']) for x in cases}; by={canonical(x['url']):x for x in previous if canonical(x['url']) not in known}; logs=[]
 for name,items,error in batches:
  log={'source':name,'status':'error' if error else ('ok' if items else 'no_candidates'),'detected':len(items),'new':0}
  if error:log['error']=error
  for x in items:
   k=canonical(x['url'])
   if k not in by and k not in known:by[k]=x;log['new']+=1
  logs.append(log)
 return list(by.values()),logs

def validate(cases):
 ids=set()
 for x in cases:
  if x['id'] in ids or x.get('evidence_status')!='documented' or not all(x.get(k) for k in ['title','problem','intervention','method','results','cost','limitations','adaptation','source','url','topics','country','period']):raise ValueError('Ficha inválida')
  ids.add(x['id']);canonical(x['url'])

def main():
 cases=load('experiences')['items'];validate(cases);old=load('candidates')['items']
 def run(entry):
  name,fn=entry
  try:return name,fn(),None
  except Exception as e:return name,[],str(e)[:300]
 with ThreadPoolExecutor(max_workers=4) as pool: batches=list(pool.map(run,[('J-PAL',jpal),('Banco Mundial',wb),('BID',bid),('CIPPEC',cippec)]))
 records,logs=merge(old,cases,batches);errors=sum(x['status']=='error' for x in logs);health='error' if errors==len(logs) else 'partial' if errors else 'ok'
 for x in logs:print(json.dumps(x,ensure_ascii=False))
 save('candidates',{'schema_version':1,'items':records})
 save('status',{'schema_version':1,'checked_at':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'health':health,'sources':logs,'documented_count':len(cases),'candidate_count':len(records),'summary':f'{len(logs)-errors}/{len(logs)} recolectores respondieron; {errors} errores; {sum(x["new"] for x in logs)} nuevas referencias; {len(cases)} experiencias documentadas. Validación de referencias pendiente.'})
if __name__=='__main__':main()
