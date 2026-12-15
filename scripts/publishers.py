"""Official product/engineering channels. No search-result dates or sitemap lastmod dates."""
import concurrent.futures
import hashlib
import html
import json
import re
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
import catalog

class Node:
 def __init__(self,tag='',attrs=(),parent=None):self.tag=tag;self.attrs=dict(attrs);self.parent=parent;self.children=[]
 def text(self):return ' '.join(' '.join(c.text() if isinstance(c,Node) else c for c in self.children).split())
 def walk(self):
  yield self
  for c in self.children:
   if isinstance(c,Node):yield from c.walk()
 def find(self,tag):return next((n for n in self.walk() if n.tag==tag),None)
class Tree(HTMLParser):
 def __init__(self,raw):
  super().__init__();self.root=Node();self.current=self.root;self.feed(raw)
 def handle_starttag(self,t,a):
  n=Node(t,a,self.current);self.current.children.append(n)
  if t not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'):self.current=n
 def handle_startendtag(self,t,a):self.handle_starttag(t,a);self.handle_endtag(t)
 def handle_endtag(self,t):
  n=self.current
  while n.parent and n.tag!=t:n=n.parent
  if n.parent:self.current=n.parent
 def handle_data(self,d):
  if self.current.tag not in ('script','style','svg','path'):self.current.children.append(d)

def date(value):
 value=' '.join(value.split()).strip()
 for fmt in ['%Y-%m-%d','%B %d, %Y','%b %d, %Y','%d %b, %Y','%d %B, %Y']:
  try:return datetime.strptime(value,fmt).replace(tzinfo=timezone.utc)
  except ValueError:pass
 try:return datetime.fromisoformat(value.replace('Z','+00:00')).replace(tzinfo=timezone.utc)
 except ValueError:return None
DATE_RE=r'\b(?:\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}|\d{1,2}\s+[A-Z]{3},\s+\d{4})\b'
def recent(s,d):return d and datetime.now(timezone.utc)-timedelta(days=s.get('days',60))<=d<=datetime.now(timezone.utc)+timedelta(days=1)
def item(app,s,url,title,d,description='',kind=None):
 i=(catalog.authority_item(app,s,url,title,d,description) if s.get('module')=='authorities' else catalog.product_item(app,s,url,title,d,description));i['format']=kind or s.get('format','Product update');return i

def streams(raw):
 yield raw
 for match in re.finditer(r'self\.__next_f\.push\((\[.*?\])\)</script>',raw,re.S):
  try:
   v=json.loads(match[1])
   for x in v:
    if isinstance(x,str):yield x
  except ValueError:pass

def objects(raw):
 decoder=json.JSONDecoder()
 for stream in streams(raw):
  for m in re.finditer(r'\{',stream):
   try:v,_=decoder.raw_decode(stream[m.start():])
   except ValueError:continue
   if isinstance(v,dict):yield v

def linked_articles(app,s,raw):
 """Discover all embedded listing links, then read each article's publication date."""
 urls={}
 for v in objects(raw):
  path=v.get('pathname','')
  if isinstance(path,str) and re.search(s['path_pattern'],path):urls.setdefault(urljoin(s['page'],path),None)
 for stream in streams(raw):
  for path in re.findall(r'(?:href=|"href"\s*:)"([^"]+)"',stream):
   if re.search(s['path_pattern'],path):urls.setdefault(urljoin(s['page'],html.unescape(path)),None)
 # Restrict to publisher origin, not arbitrary links in publisher content.
 urls=list(dict.fromkeys(u.rstrip('/') for u in urls if urlparse(u).netloc==urlparse(s['page']).netloc and urlparse(u).path not in s.get('removed_paths',[])))
 if not urls:raise ValueError('No article links found: publisher layout changed')

 def read(url):
  try:page=catalog.fetch(url)
  except FileNotFoundError:
   print('Publisher article removed (404): '+url);return None
  tree=Tree(page).root;h=tree.find('h1')
  title=h.text() if h else ''
  if not title:return None
  if s.get('exclude') and re.search(s['exclude'],title,re.I):return None
  values=[]
  for stream in streams(page):
   values+=re.findall(r'"(?:datePublished|publishedOn|publishedDate|publicationDate|publishDate)"\s*:\s*"([^"]+)"',stream)
  for n in tree.walk():
   if n.tag=='meta' and n.attrs.get('property')=='article:published_time':values.append(n.attrs.get('content',''))
   if n.tag=='time':values.append(n.attrs.get('datetime') or n.text())
  if not values:
   main=tree.find('main') or tree;values=re.findall(DATE_RE,main.text(),re.I)[:1]
  d=next((date(v) for v in values if date(v)),None)
  if not d:raise ValueError('Article has no publication date: '+url)
  if not recent(s,d):return {'_old':True}
  desc=next((n.attrs.get('content','') for n in tree.walk() if n.tag=='meta' and n.attrs.get('name')=='description'),'')
  return item(app,s,url,title,d,desc)
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
  for offset in range(0,len(urls),12):
   if offset>=180:raise ValueError('Article archive did not reach dated cutoff')
   batch=list(executor.map(read,urls[offset:offset+12]));results.extend(i for i in batch if i and not i.get('_old'))
   if len(batch)==12 and all(i and i.get('_old') for i in batch):break
 return results

def dated_cards(app,s,raw):
 tree=Tree(raw).root;items={};recognized=0
 for a in tree.walk():
  if a.tag!='a' or not re.search(s['path_pattern'],a.attrs.get('href','')):continue
  node=a
  for _ in range(5):
   text=node.text();m=re.search(DATE_RE,text,re.I)
   heading=next((n for n in node.walk() if n.tag in ('h2','h3','h4')),None)
   if m and (heading or s['id'] in ('mistral-changelog','cursor-engineering')):break
   if not node.parent:break
   node=node.parent
  else:continue
  if not m:continue
  title=heading.text() if heading else next((n.text() for n in node.walk() if n.tag=='p' and any(c in n.attrs.get('class','') for c in ('text-body-large','text-pretty'))),'')
  if not title:continue
  recognized+=1;d=date(m[0]);url=urljoin(s['page'],a.attrs['href'])
  if not recent(s,d) or (s.get('exclude') and re.search(s['exclude'],title,re.I)):continue
  if s.get('card_include') and not re.search(s['card_include'],text,re.I):continue
  kind='Engineering update' if 'Builder updates' in text or 'Research' in text else s.get('format')
  items[url]=item(app,s,url,title,d,text,kind)
 if not recognized:raise ValueError('No dated article cards found')
 return list(items.values())

def fireworks(app,s,raw):
 tree=Tree(raw).root;items=[];recognized=0
 for n in tree.walk():
  if 'update-container' not in n.attrs.get('class',''):continue
  anchor=n.attrs.get('id','');d=date(anchor[:10]);recognized+=bool(d)
  if not recent(s,d):continue
  title=next((x.text() for x in n.walk() if x.tag in ('h1','h2','h3')),'')
  if not title:
   content=next((x for x in n.walk() if x.attrs.get('data-component-part')=='update-content'),n)
   title=next((x.text() for x in content.walk() if x.tag=='p'), 'Fireworks update — '+anchor)
  items.append(item(app,s,s['page']+'#'+anchor,title,d,n.text()))
 if not recognized:raise ValueError('No dated Fireworks releases')
 return items

def xai(app,s,raw):
 tree=Tree(raw).root;items=[];year=None;recognized=0
 # Release timeline uses year headings and month/day labels rather than timestamps.
 for n in tree.walk():
  if n.tag in ('h1','h2') and re.search(r'\b20\d\d\b',n.text()):year=int(re.search(r'\b20\d\d\b',n.text())[0])
  if 'grid-cols-[minmax(0,1fr)]' not in n.attrs.get('class',''):continue
  h=n.find('h3')
  if not h:continue
  m=re.match(r'([A-Za-z]+ \d{1,2})',n.text())
  if not m:continue
  # The current timeline has no year heading; read explicit years in the same timeline.
  current_year=year or datetime.now(timezone.utc).year
  month=datetime.strptime(m[1].split()[0][:3],'%b').month
  if year is None and month>datetime.now(timezone.utc).month:current_year-=1
  if not current_year:raise ValueError('xAI timeline year missing')
  d=date(m[1]+', '+str(current_year));recognized+=bool(d)
  if recent(s,d):items.append(item(app,s,s['page']+'#'+h.attrs['id'],h.text(),d,n.text()))
 if not recognized:raise ValueError('xAI timeline structure changed')
 return items

def palantir(app,s,raw):
 m=re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw,re.S)
 if not m:raise ValueError('Palantir structured releases unavailable')
 data=json.loads(m[1]);items={};recognized=0
 def walk(v):
  nonlocal recognized
  if isinstance(v,dict):
   if all(k in v for k in ('title','date','description','categoryTitle','id')):
    d=date(v['date']);recognized+=bool(d)
    if recent(s,d):
     anchor=v['id'];url=s['page']+'#:~:text='+__import__('urllib.parse',fromlist=['quote']).quote(v['title'])
     items[anchor]=item(app,s,url,v['title'],d,v['description'])
   for child in v.values():walk(child)
  elif isinstance(v,list):
   for child in v:walk(child)
 walk(data)
 if not recognized:raise ValueError('No Palantir dated releases')
 return list(items.values())

def stripe(app,s,raw):
 tree=Tree(raw).root;items={}
 for n in tree.walk():
  if n.tag!='a':continue
  path=n.attrs.get('href','');m=re.match(r'/changelog/(?:[a-z]+/)?(\d{4}-\d{2}-\d{2})/[^/?#]+',path)
  if not m:continue
  d=date(m[1]);title=n.text()
  if recent(s,d) and title:items[path]=item(app,s,urljoin(s['page'],path),title,d)
 if not any('/changelog/' in n.attrs.get('href','') for n in tree.walk()):raise ValueError('Stripe changelog unavailable')
 return list(items.values())

PARSERS={'linked-articles':linked_articles,'dated-cards':dated_cards,'fireworks-updates':fireworks,'xai-timeline':xai,'palantir-releases':palantir,'stripe-changelog':stripe}

def parse(app,s,raw):return PARSERS[s['parser']](app,s,raw)

def heading_changelog(app,s,raw):
 embedded=re.search(r'<noscript><pre>(.*?)</pre></noscript>',raw,re.S)
 if embedded:raw=html.unescape(embedded[1])
 if raw.lstrip().startswith(('>','#')):
  matches=list(re.finditer(r'^## ('+DATE_RE+r')(?: \{#([^}]+)\})?',raw,re.M|re.I));items=[]
  if not matches:raise ValueError('No Markdown release dates')
  for idx,m in enumerate(matches):
   d=date(m[1])
   if not recent(s,d):continue
   body=raw[m.end():matches[idx+1].start() if idx+1<len(matches) else len(raw)].strip()
   title=re.sub(r'[\*`#]','',re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',body.split('\n\n')[0])).replace('\n',' ')[:180]
   items.append(item(app,s,s['page']+'#'+(m[2] or d.date().isoformat()),title,d,body))
  return items
 tree=Tree(raw).root;nodes=list(tree.walk());items=[];recognized=0
 for index,n in enumerate(nodes):
  if n.tag not in ('h2','h3'):continue
  match=re.search(DATE_RE,n.text(),re.I)
  if not match:continue
  d=date(match[0]);recognized+=1
  if not recent(s,d):continue
  end=next((j for j in range(index+1,len(nodes)) if nodes[j].tag==n.tag),len(nodes))
  paragraphs=[x.text() for x in nodes[index+1:end] if x.tag in ('p','li')]
  title=next((x for x in paragraphs if len(x)>15),s['name']+' — '+match[0])[:180]
  anchor=n.attrs.get('id')
  url=s['page']+('#'+anchor if anchor else '#:~:text='+__import__('urllib.parse',fromlist=['quote']).quote(match[0]))
  items.append(item(app,s,url,title,d,'\n'.join(paragraphs)))
 if not recognized:raise ValueError('No dated changelog headings')
 return items

def openai_timeline(app,s,raw):
 tree=Tree(raw).root;year=None;items=[];recognized=0
 for n in tree.walk():
  if n.tag in ('h2','h3') and re.search(r'\b20\d\d\b',n.text()):year=int(re.search(r'\b20\d\d\b',n.text())[0])
  if n.tag!='div' or 'grid-cols-[3rem_1fr]' not in n.attrs.get('class',''):continue
  text=n.text();m=re.match(r'([A-Z][a-z]{2} \d{1,2})\b',text)
  if not m:continue
  if not year:raise ValueError('API changelog year heading missing')
  d=date(m[1]+', '+str(year));recognized+=1
  if not recent(s,d):continue
  p=n.find('p');title=p.text()[:180] if p else text[:180]
  from urllib.parse import quote
  url=s['page']+'#:~:text='+quote(title)
  items.append(item(app,s,url,title,d,text))
 if not recognized:raise ValueError('API changelog timeline changed')
 return items
PARSERS.update({'heading-changelog':heading_changelog,'openai-timeline':openai_timeline})

def nebius(app,s,raw):
 data=json.loads(catalog.fetch('https://nebius.com/api/listings/blog'))
 if not isinstance(data.get('items'),list) or len(data['items'])!=data.get('total'):raise ValueError('Incomplete Nebius archive')
 raw=json.dumps(data)
 items={};recognized=0
 for v in objects(raw):
  if not all(k in v for k in ('title','date','url','description')) or not re.search(s['path_pattern'],str(v['url'])):continue
  d=date(v['date']);recognized+=bool(d)
  if recent(s,d):
   url=urljoin(s['page'],v['url']);items[url]=item(app,s,url,catalog.clean_html_text(v['title']),d,v['description'])
 if not recognized:return dated_cards(app,s,raw)
 return list(items.values())
PARSERS['nebius-index']=nebius
