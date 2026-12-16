import hashlib,json,re,threading,subprocess,xml.etree.ElementTree as ET,html as html_module

from datetime import datetime,timezone,timedelta

from email.utils import parsedate_to_datetime

from html.parser import HTMLParser

from urllib.parse import urlparse,urljoin

SOURCES=[
 {'id':'ara-kharazian','removed_paths':['/blog/trends-in-data-enrichment-vendors-q1-2025','/data/advertising-index'],'name':'Ara Kharazian · Ramp','module':'authorities','page':'https://ramp.com/authors/ara-kharazian','parser':'linked-articles','path_pattern':r'^/(?:data|blog)/(?!ai-index$|ai-jobs-impact$)[^/?#]+$','days':3650,'logo':'/ramp-logo.png','format':'Article'},
 {'id':'ramp-economics','name':'Ramp Economics Lab · Research','module':'authorities','page':'https://ramp.com/data','parser':'linked-articles','path_pattern':r'^/data/(?!ai-index$|ai-jobs-impact$)[^/?#]+$','days':3650,'logo':'/ramp-logo.png','format':'Research'},
 {'id':'ramp-econlab-newsletter','name':'Ramp Economics Lab · Newsletter','module':'authorities','feed':'https://econlab.substack.com/feed','days':365,'logo':'/ramp-logo.png','format':'Article'},

 {'id':'dwarkesh','name':'Dwarkesh Podcast','module':'authorities','feed':'https://www.dwarkesh.com/feed','days':30},
 {'id':'a16z','name':'The a16z Show','module':'figures','feed':'https://feeds.simplecast.com/JGE3yC0V','days':30},
 {'id':'a16z-articles','name':'a16z Articles','module':'authorities','feed':'https://a16z.com/post-sitemap3.xml','parser':'sitemap','days':30,'logo':'/a16z-logo.jpg'},
 {'id':'semianalysis','name':'SemiAnalysis','module':'authorities','feed':'https://newsletter.semianalysis.com/feed','days':30},
 {'id':'all-in','name':'All-In Podcast','module':'authorities','feed':'https://rss.libsyn.com/shows/254861/destinations/1928300.xml','days':30,'logo':'/all-in-logo.jpg'},
 {'id':'this-week-in-startups','name':'This Week in Startups','module':'figures','feed':'https://rss.libsyn.com/shows/624860/destinations/5500155.xml','days':30,'logo':'/this-week-in-startups-logo.jpg'},
 {'id':'dialectic','name':'Dialectic','module':'figures','feed':'https://feeds.megaphone.fm/ICDEI1431648742','days':30,'logo':'/dialectic-logo.jpg'},
 {'id':'colossus-magazine','name':'Colossus Magazine','module':'authorities','feed':'https://feeds.megaphone.fm/colossus-magazine','days':30,'logo':'/colossus-logo.jpg'},
 {'id':'this-week-in-ai','name':'This Week in AI','module':'figures','feed':'https://anchor.fm/s/10803d078/podcast/rss','days':30,'logo':'/this-week-in-ai-logo.jpg'},
 {'id':'epoch-after-hours','name':'Epoch AI · After Hours','module':'authorities','feed':'https://feeds.transistor.fm/epoch-ai-after-hours','days':30,'logo':'/epoch-ai-logo.svg'},
 {'id':'epoch-ai','name':'Epoch AI','module':'authorities','page':'https://epoch.ai/latest','days':30,'logo':'/epoch-ai-logo.svg'},
 {'id':'altimeter','name':'Altimeter / BG2','module':'authorities','feed':'https://anchor.fm/s/f06c2370/podcast/rss','days':365,'logo':'https://is1-ssl.mzstatic.com/image/thumb/PodcastSource126/v4/4b/ab/e5/4babe58b-7cda-b2b3-40a5-bcac3f262764/33f9cff7-dc0b-4293-a5bf-d8cc62ab8c98.jpg/600x600bb.jpg'},
 {'id':'sequoia','name':'Sequoia Capital','module':'authorities','feed':'https://sequoiacap.com/sitemap.xml','parser':'sequoia','days':45,'logo':'https://framerusercontent.com/images/ItZ3Og0z4GahXe5uWHqwk69EPRw.png'},
 {'id':'kleiner-perkins','name':'Kleiner Perkins','module':'authorities','feed':'https://www.kleinerperkins.com/feed/','days':30},
 {'id':'khosla-ventures','name':'Khosla Ventures','module':'authorities','feed':'https://www.youtube.com/feeds/videos.xml?channel_id=UCF92qR15QflJFGO7c_PeT-g','days':30,'logo':'https://yt3.googleusercontent.com/1MIsy9RWNLd6WI-B7Fy-vblrkyuXXv1xevfLGd35pesZBWyucNrMMXzAgDOstc0K7_nl4J4pRg=s200-c-k-c0x00ffffff-no-rj'},
 {'id':'coatue','name':'Coatue Management','module':'authorities','page':'https://www.coatue.com/api/articles','extra_pages':['https://www.coatue.com/insights','https://www.coatue.com/keynotes'],'parser':'coatue','days':730,'logo':'https://yt3.googleusercontent.com/AnfLsLJsZ-SbIvyz9e7Dx0UxdmieuP6lEVEnDFU3C_vNZf_aGwA1x5K2UG_a9I6ns3YP6SP35Qg=s200-c-k-c0x00ffffff-no-rj'},
 {'id':'coatue-takes','name':'Coatue · C:\\Takes','module':'authorities','page':'https://www.coatue.com/api/quick-takes','parser':'coatue','days':730,'logo':''},
 {'id': 'coatue-video', 'name': 'Coatue · Videos', 'module': 'authorities', 'feed': 'https://www.youtube.com/feeds/videos.xml?channel_id=UCTmO4rZTiewgZVjq2YegoYw', 'days': 730, 'logo': ''},
 {'id':'20vc','name':'20VC','module':'figures','feed':'https://rss.libsyn.com/shows/61840/destinations/240976.xml','days':30,'logo':'/20vc-logo.jpg'},
 {'id':'uncapped','name':'Uncapped with Jack Altman','module':'figures','feed':'https://anchor.fm/s/1156f1c04/podcast/rss','days':30,'logo':'/uncapped-logo.jpg'},
 {'id':'david-senra','name':'David Senra','module':'figures','feed':'https://feeds.megaphone.fm/david-senra','days':30,'logo':'/david-senra-logo.jpg'},
 {'id':'relentless','name':'Relentless','module':'figures','feed':'https://anchor.fm/s/e402cdc8/podcast/rss','days':30,'logo':'/relentless-logo.jpg'},
 {'id':'invest-like-the-best','name':'Invest Like the Best','module':'figures','feed':'https://feeds.megaphone.fm/CLS2859450455','days':30,'logo':'/invest-like-the-best-logo.jpg'},
 {'id':'lex-fridman','name':'Lex Fridman Podcast','module':'figures','feed':'https://lexfridman.com/feed/podcast/','days':30},
 {'id':'sabrina-halper','name':'The Sabrina Halper Show','module':'figures','feed':'https://anchor.fm/s/9c3d9f04/podcast/rss','days':30},
 {'id':'y-combinator','name':'Y Combinator Startup Podcast','module':'figures','feed':'https://anchor.fm/s/8c1524bc/podcast/rss','days':30},
 {'id':'sourcery','name':'Sourcery with Molly O’Shea','module':'figures','feed':'https://anchor.fm/s/f192713c/podcast/rss','days':30},
 {'id':'tbpn','name':'TBPN','module':'tbpn','feed':'https://feeds.transistor.fm/technology-brother','days':8},
 {'id':'openai','name':'OpenAI','module':'products','feed':'https://openai.com/news/rss.xml','days':120,'categories':['Product'],'logo':'/openai-logo.png'},
 {'id':'anthropic','name':'Anthropic','module':'products','page':'https://www.anthropic.com/news','parser':'anthropic','days':120,'logo':'/anthropic-logo.png'},
 {'id':'anthropic-release-notes','name':'Anthropic','module':'products','page':'https://claude.com/changelog','parser':'anthropic-release-notes','days':120,'logo':'/anthropic-logo.png'},
 {'id':'cursor','name':'Cursor','module':'products','feed':'https://cursor.com/changelog/rss.xml','days':120,'logo':'/cursor-logo.png'},
 {'id':'nvidia','name':'NVIDIA','module':'products','feed':'https://blogs.nvidia.com/feed/','days':120,'title_keywords':['launch','introduc','unveil','release','available','debut','open models','open-source','new model'],'exclude_title_keywords':['geforce now','game ready','rtx remix'],'logo':'/nvidia-logo.png'},
 {'id':'amd','name':'AMD','module':'products','page':'https://newsroom.amd.com/category/ai/','parser':'amd','days':120,'title_keywords':['launch','introduc','unveil','release','available','debut','ROCm','preview','bring npu support','developer platform'],'logo':'/amd-logo.png'},
 {'id':'deepmind','name':'Google DeepMind','module':'products','feed':'https://deepmind.google/blog/rss.xml','days':120,'title_keywords':['introduc','launch','release','available','debut','gemini','alphafold','imagen','veo'],'logo':'/deepmind-logo.png'},
 {'id':'mistral','name':'Mistral AI','module':'products','feed':'https://mistral.ai/news/rss','days':120,'include_keywords':['introduc','launch','release','agent','model','vibe','search','studio','mcp','ocr','voice','workflow'],'logo':'/mistral-logo.png'},
 {'id':'stripe','name':'Stripe','module':'products','feed':'https://stripe.com/blog/feed.rss','days':120,'title_keywords':['launch','introduc','release','available','new product','agent toolkit','ai product'],'logo':'/stripe-logo.png'},
 {'id':'ramp','name':'Ramp','module':'products','page':'https://ramp.com/product-releases','parser':'ramp','days':120,'logo':'/ramp-logo.png'},
 {'id':'ramp-glass','name':'Ramp · Glass','module':'products','page':'https://support.ramp.com/glass-changelog/','parser':'dated-changelog','days':120,'logo':'/ramp-logo.png'},
 {'id':'ramp-glass-desktop','name':'Ramp · Glass Desktop','module':'products','page':'https://support.ramp.com/glass-desktop-release-notes/','parser':'dated-changelog','days':120,'logo':'/ramp-logo.png'},
 {'id':'ramp-glass-engineering','name':'Ramp · Glass Engineering','module':'products','page':'https://glass.ramp.com/news','parser':'glass-news','days':120,'logo':'/ramp-logo.png'},
 {'id':'ramp-engineering','name':'Ramp · Engineering','module':'products','feed':'https://builders.ramp.com/feed.xml','days':120,'logo':'/ramp-logo.png','format':'Engineering update'},
 {'id':'ramp-api','name':'Ramp · API','module':'products','feed':'https://docs.ramp.com/rss.xml','days':120,'logo':'/ramp-logo.png','format':'API update'},
 {'id':'ramp-announcements','name':'Ramp · Product announcements','module':'products','page':'https://ramp.com/blog','parser':'ramp-announcements','days':120,'logo':'/ramp-logo.png'},
 {'id':'ramp-inspect','name':'Ramp · Inspect','module':'products','page':'https://ramp.com/blog','parser':'ramp-inspect','days':120,'logo':'/ramp-logo.png'},
 {'id': 'fireworks', 'name': 'Fireworks · Engineering', 'module': 'products', 'page': 'https://fireworks.ai/blog', 'parser': 'dated-cards', 'days': 60, 'logo': '', 'path_pattern': '^/(?:blog|research)/[^/]+/?$', 'format': 'Engineering update', 'pagination': 'numbered', 'exclude': 'funding|series [a-z]|\\brais(?:e|es|ed|ing)\\b'},
 {'id': 'fireworks-changelog', 'name': 'Fireworks · Changelog', 'module': 'products', 'page': 'https://docs.fireworks.ai/updates/changelog', 'parser': 'fireworks-updates', 'days': 60, 'logo': ''},
 {'id': 'baseten', 'name': 'Baseten · Engineering', 'module': 'products', 'page': 'https://www.baseten.co/blog/', 'parser': 'linked-articles', 'days': 60, 'logo': '', 'path_pattern': '^/blog/[^/]+/?$', 'format': 'Engineering update', 'exclude': 'series [a-z]|funding|early screening'},
 {'id': 'baseten-changelog', 'name': 'Baseten · Changelog', 'module': 'products', 'page': 'https://www.baseten.co/resources/type/changelog/', 'parser': 'linked-articles', 'days': 60, 'logo': '', 'path_pattern': '^/resources/changelog/[^/]+/?$'},
 {'id': 'nebius', 'name': 'Nebius · Engineering', 'module': 'products', 'page': 'https://nebius.com/blog', 'parser': 'nebius-index', 'days': 60, 'logo': '', 'path_pattern': '^/blog/posts/[^/]+$', 'format': 'Engineering update'},
 {'id': 'nebius-changelog', 'name': 'Nebius · Release notes', 'module': 'products', 'page': 'https://nebius.com/release-notes', 'parser': 'dated-cards', 'days': 60, 'logo': '', 'path_pattern': '^/release-notes/posts/[^/]+$'},
 {'id': 'palantir', 'name': 'Palantir · Release notes', 'module': 'products', 'page': 'https://www.palantir.com/docs/foundry/announcements/release-notes', 'parser': 'palantir-releases', 'days': 60, 'logo': ''},
 {'id': 'palantir-engineering', 'name': 'Palantir · Engineering', 'module': 'products', 'feed': 'https://blog.palantir.com/feed', 'days': 60, 'logo': '', 'format': 'Engineering update', 'exclude_title_keywords': ['earnings', 'financial results']},
 {'id': 'xai', 'name': 'Grok / xAI · API updates', 'module': 'products', 'page': 'https://docs.x.ai/docs/release-notes', 'parser': 'xai-timeline', 'days': 60, 'logo': ''},
 {'id': 'anthropic-engineering', 'name': 'Anthropic · Engineering', 'module': 'products', 'page': 'https://www.anthropic.com/engineering', 'parser': 'linked-articles', 'days': 60, 'logo': '', 'path_pattern': '^/(?:engineering|research)/(?!team/)[^/]+$', 'format': 'Engineering update'},
 {'id': 'cursor-engineering', 'name': 'Cursor · Engineering', 'module': 'products', 'page': 'https://cursor.com/blog', 'parser': 'dated-cards', 'days': 60, 'logo': '', 'path_pattern': '^/(?:blog|research)/[^/]+/?$', 'format': 'Engineering update', 'card_include': '\\b(?:research|product|engineering)\\b'},
 {'id': 'openai-developers', 'name': 'OpenAI · Developers', 'module': 'products', 'page': 'https://developers.openai.com/blog', 'parser':'linked-articles', 'path_pattern':r'^/blog/[^/]+/?$', 'days': 60, 'logo': '', 'format': 'Developer update'},
 {'id': 'openai-api', 'name': 'OpenAI · API changelog', 'module': 'products', 'page': 'https://developers.openai.com/api/docs/changelog', 'parser': 'openai-timeline', 'days': 60, 'logo': ''},
 {'id': 'nvidia-engineering', 'name': 'NVIDIA · Developer', 'module': 'products', 'feed': 'https://developer.nvidia.com/blog/feed/', 'days': 60, 'logo': '', 'format': 'Engineering update'},
 {'id': 'amd-rocm', 'name': 'AMD · ROCm Engineering', 'module': 'products', 'page': 'https://rocm.blogs.amd.com/posts.html', 'parser':'dated-cards', 'path_pattern':r'^\./.+/[^/]+\.html$', 'pagination':'amd', 'days': 60, 'logo': '', 'format': 'Engineering update'},
 {'id': 'stripe-engineering', 'name': 'Stripe · Engineering', 'module': 'products', 'feed': 'https://stripe.dev/blog/feed', 'days': 60, 'logo': '', 'format': 'Engineering update'},
 {'id': 'stripe-changelog', 'name': 'Stripe · API changelog', 'module': 'products', 'page': 'https://docs.stripe.com/changelog', 'parser': 'stripe-changelog', 'days': 60, 'logo': ''},
 {'id': 'mistral-changelog', 'name': 'Mistral · Changelog', 'module': 'products', 'page': 'https://docs.mistral.ai/getting-started/changelog', 'parser': 'dated-cards', 'days': 60, 'logo': '', 'path_pattern': '^/resources/release-notes/[^/]+$'},
 {'id': 'gemini-api', 'name': 'Google · Gemini API', 'module': 'products', 'page': 'https://ai.google.dev/gemini-api/docs/changelog', 'parser': 'heading-changelog', 'days': 60, 'logo': ''},
 {'id':'fed-policy','name':'Federal Reserve · Monetary policy','module':'economics','feed':'https://www.federalreserve.gov/feeds/press_monetary.xml','days':30,'logo':''},
 {'id':'fed-speeches','name':'Federal Reserve · Speeches','module':'economics','feed':'https://www.federalreserve.gov/feeds/speeches_and_testimony.xml','days':30,'logo':''},
]

def fetch(url):
 if urlparse(url).scheme!='https':raise ValueError('Source must use HTTPS.')
 p=subprocess.run(['curl','-fLsS','--compressed','--max-time','40','--max-filesize','15000000','--proto','=https','--proto-redir','=https','-A','Mozilla/5.0',url],capture_output=True)
 if p.returncode:
  if p.returncode==22 and b'404' in p.stderr:raise FileNotFoundError('Publisher removed article: '+url)
  raise ValueError('Source unavailable. Try again later.')
 # A few publisher feeds occasionally contain one malformed byte. Keep the
 # rest of the valid feed instead of treating the entire source as offline.
 return p.stdout.decode('utf-8',errors='replace')

def plain(app,html):
 p=app.PageText();p.feed(html or '');return '\n'.join(x.strip() for x in ''.join(p.parts).splitlines() if x.strip())

def matches_source_filter(source,title,description=''):
 title=(title or '').lower();haystack=(title+' '+(description or '')).lower()
 if source.get('exclude_title_keywords') and any(word.lower() in title for word in source['exclude_title_keywords']):return False
 if source.get('title_keywords') and not any(word.lower() in title for word in source['title_keywords']):return False
 if source.get('include_keywords') and not any(word.lower() in haystack for word in source['include_keywords']):return False
 return True

def parse_feed(app,source,xml):
 root=ET.fromstring(xml);channel=root.find('channel')
 if channel is None and root.tag.endswith('feed'):
  atom='{http://www.w3.org/2005/Atom}';media='{http://search.yahoo.com/mrss/}';items=[]
  for entry in root.findall(atom+'entry'):
   title=entry.findtext(atom+'title','').strip();published_text=entry.findtext(atom+'published','') or entry.findtext(atom+'updated','')
   link=next((x.get('href','') for x in entry.findall(atom+'link') if x.get('rel','alternate')=='alternate'), '')
   try:published=datetime.fromisoformat(published_text.replace('Z','+00:00')).astimezone(timezone.utc)
   except (ValueError,TypeError):continue
   if not title or urlparse(link).scheme!='https' or published < datetime.now(timezone.utc)-timedelta(days=source.get('days',30)):continue
   group=entry.find(media+'group');description=group.findtext(media+'description','') if group is not None else entry.findtext(atom+'content','')
   identifier=hashlib.sha256(link.rstrip('/').encode()).hexdigest()[:24]
   items.append(dict(id=identifier,url=link,title=title,published=published.isoformat(),source=source['name'],source_id=source['id'],module=source['module'],guests=[],format='Video',length='',logo=source.get('logo',''),video=link,description=plain(app,description)[:5000],transcript_url=None,categories=[],is_diet=False))
  return items
 if channel is None:raise ValueError('Publisher did not return a valid RSS feed.')
 items=[]
 for item in channel.findall('item'):
  url=item.findtext('link','').strip();title=item.findtext('title','').strip()
  if not url:
   enclosure=item.find('enclosure')
   url=enclosure.get('url','') if enclosure is not None else ''
  if not title or urlparse(url).scheme!='https':continue
  try:published=parsedate_to_datetime(item.findtext('pubDate')).astimezone(timezone.utc)
  except (ValueError,TypeError):continue
  # First capture seeds 30 days; later refreshes retain every previously captured item.
  if published < datetime.now(timezone.utc)-timedelta(days=source.get('days',30)):continue
  categories=[x.text.strip() for x in item.findall('category') if x.text]
  if source.get('categories') and not set(categories).intersection(source['categories']):continue
  description=item.findtext('description','')
  if not matches_source_filter(source,title,description):continue
  enclosure=item.find('enclosure');transcript=item.find('{https://podcastindex.org/namespace/1.0}transcript')
  duration=item.findtext('{http://www.itunes.com/dtds/podcast-1.0.dtd}duration','')
  identifier=hashlib.sha256(url.rstrip('/').encode()).hexdigest()[:24]
  logo=source.get('logo','')
  if not logo:
   image=channel.find('{http://www.itunes.com/dtds/podcast-1.0.dtd}image');logo=image.get('href','') if image is not None else channel.findtext('image/url','')
  items.append(dict(id=identifier,url=url,title=title,published=published.isoformat(),source=source['name'],source_id=source['id'],module=source['module'],guests=[],format='Podcast' if enclosure is not None and enclosure.get('type','').startswith(('audio/','video/')) else 'Publication',length=duration,logo=logo,video='',description=plain(app,description)[:5000],transcript_url=transcript.get('url') if transcript is not None else None,categories=categories,is_diet=source['id']=='tbpn' and 'diet tbpn' in title.lower()))
  if enclosure is not None and enclosure.get('type','').startswith('audio/'):
   items[-1]['audio_url']=enclosure.get('url','')
  video=re.search(r'https://(?:www\.)?(?:youtube\.com/watch\?v=[\w-]+|youtu\.be/[\w-]+)',item.findtext('description',''))
  if video:items[-1]['video']=video.group()
 return items

def authority_item(app,source,url,title,published,description='',format='Publication'):
 identifier=hashlib.sha256(url.rstrip('/').encode()).hexdigest()[:24]
 return dict(id=identifier,url=url,title=title,published=published.isoformat(),source=source['name'],source_id=source['id'],module='authorities',guests=[],format=format,length='',logo=source.get('logo',''),video=url if format=='Video' else '',description=plain(app,description)[:5000],transcript_url=None,categories=[],is_diet=False)

def parse_sitemap(app,source,xml):
 root=ET.fromstring(xml);namespace='{http://www.sitemaps.org/schemas/sitemap/0.9}';cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',30));items=[]
 for node in root.findall(namespace+'url'):
  url=node.findtext(namespace+'loc','').strip();stamp=node.findtext(namespace+'lastmod','')
  try:published=datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone(timezone.utc)
  except (ValueError,TypeError):continue
  if published<cutoff or urlparse(url).scheme!='https':continue
  slug=url.rstrip('/').split('/')[-1];title=' '.join(word.upper() if word.lower() in ('ai','agi','api','gpu') else word.capitalize() for word in slug.split('-'))
  items.append(authority_item(app,source,url,title,published))
 return items

def parse_coatue(app,source,html):
 # Public endpoints used by Coatue's own Read more buttons. Fetch every page;
 # a stalled/failed page must not masquerade as a complete collection.
 if html.lstrip().startswith('{'):
  data=json.loads(html);records=[];seen_records=set()
  for page in range(100):
   batch=data.get('items');total=data.get('total')
   if not isinstance(batch,list) or not isinstance(total,int):raise ValueError('Invalid Coatue catalog')
   if not batch and len(records)<total:raise ValueError('Incomplete Coatue pagination')
   for entry in batch:
    key=entry.get('slug')
    if not key or key in seen_records:raise ValueError('Coatue pagination stalled')
    seen_records.add(key);records.append(entry)
   if len(records)>=total:break
   data=json.loads(fetch(source['page']+'?skip='+str(len(records))))
  else:raise ValueError('Coatue pagination exceeded limit')
  data=records
 else:
  match=re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',html,re.S)
  if not match:raise ValueError('Publisher page did not contain its article catalog.')
  data=json.loads(html_module.unescape(match.group(1)))
 cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',730));items=[];seen=set()
 def richtext(value):
  if isinstance(value,dict):return ' '.join([value.get('value','')]+[richtext(v) for k,v in value.items() if k=='content'])
  if isinstance(value,list):return ' '.join(richtext(v) for v in value)
  return ''
 def walk(value):
  if isinstance(value,dict):
   if all(key in value for key in ('slug','heading','date')):
    category=(value.get('blogCategory') or {}).get('slug')
    take=source['id']=='coatue-takes'
    if category or take:
     url=('https://www.coatue.com/c/takes/'+value['slug']) if take else (value.get('url') or 'https://www.coatue.com/blog/'+category+'/'+value['slug'])
     try:published=datetime.fromisoformat(value['date'].replace('Z','+00:00')).astimezone(timezone.utc)
     except (ValueError,TypeError):published=None
     if published and published>=cutoff and url not in seen and urlparse(url).scheme=='https':
      seen.add(url);description=richtext((value.get('content') or {}).get('json',{})) if take else (value.get('subheading') or value.get('author') or '')
      title=value['heading']
      if take and description.strip():title=description.strip().split('\n')[0][:220]
      format='Research note' if take else ('Video' if category=='video' else 'Podcast' if category=='podcast' else 'Presentation' if 'deck' in title.lower() else 'Publication')
      items.append(authority_item(app,source,url,title,published,description,format))
   for child in value.values():walk(child)
  elif isinstance(value,list):
   for child in value:walk(child)
 walk(data)
 if html.lstrip().startswith('{'):
  for page_url in source.get('extra_pages',[]):
   for item in parse_coatue(app,source,fetch(page_url)):
    if item['url'] not in seen:seen.add(item['url']);items.append(item)
 return items

def parse_sequoia(app,source,xml):
 root=ET.fromstring(xml);namespace='{http://www.sitemaps.org/schemas/sitemap/0.9}';cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',45));items=[];older=0
 urls=[node.findtext(namespace+'loc','').strip() for node in root.findall(namespace+'url')]
 for url in [url for url in urls if '/article/' in url][:24]:
  url=url.replace('https://sequoiacap.com/','https://www.sequoiacap.com/')
  page=fetch(url);date_match=re.search(r'"datePublished"\s*:\s*"([^"]+)',page);title_match=re.search(r'<title>(.*?)\s*\|\s*Sequoia Capital',page,re.S)
  if not date_match or not title_match:continue
  try:published=datetime.fromisoformat(date_match.group(1).replace('Z','+00:00')).astimezone(timezone.utc)
  except ValueError:continue
  if published<cutoff:
   older+=1
   if older>=5:break
   continue
  title=html_module.unescape(re.sub(r'<[^>]+>','',title_match.group(1))).strip();description_match=re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)',page,re.I)
  items.append(authority_item(app,source,url,title,published,html_module.unescape(description_match.group(1)) if description_match else ''))
 return items

class LinkCards(HTMLParser):
 def __init__(self):super().__init__();self.current=None;self.cards=[];self.heading=0
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.current={'href':dict(attrs).get('href',''),'text':'','heading':''}
  if self.current and tag in ('h1','h2','h3','h4'):self.heading+=1
 def handle_endtag(self,tag):
  if self.current and tag in ('h1','h2','h3','h4') and self.heading:self.heading-=1
  if tag=='a' and self.current:self.cards.append(self.current);self.current=None;self.heading=0
 def handle_data(self,data):
  if self.current:
   self.current['text']+=' '+data
   if self.heading:self.current['heading']+=' '+data

def product_item(app,source,url,title,published,description=''):
 identifier=hashlib.sha256(url.rstrip('/').encode()).hexdigest()[:24]
 return dict(id=identifier,url=url,title=title,published=published.isoformat(),source=source['name'],source_id=source['id'],module='products',guests=[],format='Product release',length='',logo=source['logo'],video='',description=plain(app,description)[:5000],transcript_url=None,categories=['Product'],is_diet=False)

def clean_html_text(value):
 return ' '.join(html_module.unescape(re.sub(r'<[^>]+>',' ',value or '')).split())

def parse_anthropic(app,source,html):
 cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',30));items=[];seen=set()
 months='January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec'
 date_re=r'((?:'+months+r')\s+\d{1,2},\s+\d{4})'
 blocks=re.findall(r'<article\b[^>]*>(.*?)</article>',html,re.S|re.I)+re.findall(r'<li\b[^>]*data-listing-row[^>]*>(.*?)</li>',html,re.S|re.I)
 for block in blocks:
  title_match=re.search(r'<h3\b[^>]*>(.*?)</h3>',block,re.S|re.I);date_match=re.search(r'<time\b[^>]*>\s*'+date_re+r'\s*</time>',block,re.S|re.I)
  if not title_match or not date_match:continue
  title=clean_html_text(title_match.group(1));published=datetime.strptime(date_match.group(1),'%B %d, %Y' if len(date_match.group(1).split()[0])>3 else '%b %d, %Y').replace(tzinfo=timezone.utc)
  if published<cutoff:continue
  link_match=re.search(r'<a\b[^>]*href="([^"]+)"[^>]*>\s*(?:<span\b[^>]*>.*?</span>\s*)*<h3\b',block,re.S|re.I)
  if not link_match:
   link_match=re.search(r'<a\b[^>]*class="[^"]*(?:tileLink|title-link)[^"]*"[^>]*href="([^"]+)"',block,re.S|re.I)
  if not link_match:continue
  categories={clean_html_text(label).lower() for _,label in re.findall(r'<a\b[^>]*href="/news/([^"/]+)"[^>]*>(.*?)</a>',block,re.S|re.I)}
  description_match=re.search(r'<p\b[^>]*>(.*?)</p>',block,re.S|re.I);description=clean_html_text(description_match.group(1)) if description_match else ''
  is_release='product' in categories or bool(re.search(r'^(?:Introducing\s+)?Claude\b|\bClaude Code\b|\bCyber Verification Program\b|\bClaude Frontier Academy\b',title+' '+description,re.I))
  if not is_release:continue
  url=urljoin(source['page'],link_match.group(1))
  if url in seen:continue
  seen.add(url);items.append(product_item(app,source,url,title,published,description))
 return items

def parse_anthropic_release_notes(app,source,html):
 cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',30));items=[];seen=set()
 if 'data-post=' in html:
  for block in re.findall(r'<article\b[^>]*data-post[^>]*>(.*?)</article>',html,re.S|re.I):
   date=re.search(r'<span[^>]*postDate[^>]*>(.*?)</span>',block,re.S)
   link=re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',block,re.S)
   if not date or not link:raise ValueError('Claude changelog entry missing date/title')
   published=datetime.strptime(clean_html_text(date[1]),'%b %d, %Y').replace(tzinfo=timezone.utc)
   if published<cutoff:continue
   description=re.search(r'<p[^>]*>(.*?)</p>',block,re.S)
   url=urljoin('https://claude.com',link[1])
   if url in seen:continue
   seen.add(url);items.append(product_item(app,source,url,clean_html_text(link[2]),published,description[1] if description else ''))
  return items
 body_match=re.search(r'<article\b[^>]*class="[^"]*DocsArticleBody[^"]*"[^>]*>(.*?)</article>',html,re.S|re.I)
 body=body_match.group(1) if body_match else html
 date_matches=list(re.finditer(r'<h3\b[^>]*>(?P<date>(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4})</h3>',body,re.I))
 for index,date_match in enumerate(date_matches):
  published=datetime.strptime(date_match['date'],'%B %d, %Y').replace(tzinfo=timezone.utc)
  if published<cutoff:continue
  end=date_matches[index+1].start() if index+1<len(date_matches) else len(body);section=body[date_match.end():end]
  entries=list(re.finditer(r'<p>\s*<b>(?P<title>.*?)</b>\s*</p>',section,re.S|re.I))
  for entry_index,entry in enumerate(entries):
   title=clean_html_text(entry['title'])
   if not title or re.search(r'\b(?:access suspended|retired|deprecat(?:ed|ion))\b',title,re.I):continue
   entry_end=entries[entry_index+1].start() if entry_index+1<len(entries) else len(section);tail=section[entry.end():entry_end]
   description_match=re.search(r'<p>(.*?)</p>',tail,re.S|re.I);description=clean_html_text(description_match.group(1)) if description_match else ''
   link_match=re.search(r'<a\b[^>]*href="(https://(?:www\.)?(?:anthropic\.com|claude\.com|support\.claude\.com)/[^"]+)"',tail,re.S|re.I)
   slug=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')[:80];url=html_module.unescape(link_match.group(1)) if link_match else source['page'].split('?')[0]+'#'+published.date().isoformat()+'-'+slug
   if url in seen:continue
   seen.add(url);items.append(product_item(app,source,url,title,published,description))
 return items

def parse_product_page(app,source,html):
 cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',30));items=[];seen=set()
 if source['parser']=='anthropic-release-notes':return parse_anthropic_release_notes(app,source,html)
 if source['parser']=='anthropic':return parse_anthropic(app,source,html)
 if source['parser']=='ramp':return parse_ramp_releases(app,source,html)
 parser=LinkCards();parser.feed(html)
 months='January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec'
 date_re=re.compile(r'(?P<date>(?:'+months+r')\s+\d{1,2},\s+\d{4})')
 for card in parser.cards:
  href=card['href'];text=' '.join(card['text'].split());match=date_re.search(text)
  if not match or not ('/news/' in href or (source['id']=='amd' and href.startswith('https://www.amd.com/en/blogs/'))):continue
  published=datetime.strptime(match['date'],'%B %d, %Y' if len(match['date'].split()[0])>3 else '%b %d, %Y').replace(tzinfo=timezone.utc)
  url=urljoin(source['page'],href)
  if published<cutoff or url in seen:continue
  title=' '.join(card['heading'].split()).lstrip('↗ ').strip()
  after=text[match.end():].strip();after=re.sub(r'^(Product|Artificial Intelligence|Software|Embedded|Data Center)\s+','',after)
  if not title:
   slug=href.rstrip('/').split('/')[-1];title=' '.join(x.capitalize() if x.lower() not in ('ai','amd') else x.upper() for x in slug.split('-'))
  if not matches_source_filter(source,title,after):continue
  seen.add(url);items.append(product_item(app,source,url,title,published,after))
 return items

def parse_epoch(app,source,html):
 text=html_module.unescape(html)
 pattern=re.compile(r'"url":\[0,"(?P<url>/[^"]+)"\],"title":\[0,"(?P<title>[^"]+)"\],"date":\[3,"(?P<date>\d{4}-\d{2}-\d{2})T[^\"]+"\].*?"description":\[0,"(?P<description>[^"]*)"\]',re.S)
 items=[];seen=set();cutoff=datetime.now(timezone.utc)-timedelta(days=source.get('days',30))
 for match in pattern.finditer(text):
  url='https://epoch.ai'+match['url'];published=datetime.fromisoformat(match['date']).replace(tzinfo=timezone.utc)
  if url in seen or published<cutoff:continue
  seen.add(url);identifier=hashlib.sha256(url.rstrip('/').encode()).hexdigest()[:24]
  items.append(dict(id=identifier,url=url,title=match['title'],published=published.isoformat(),source=source['name'],source_id=source['id'],module=source['module'],guests=[],format='Publication',length='',logo='',video='',description=plain(app,match['description'])[:5000],transcript_url=None,categories=[],is_diet=False))
 return items

def parse_source(app,source,raw):
 import publishers
 if source.get('parser') in publishers.PARSERS:return publishers.parse(app,source,raw)
 if source['id']=='epoch-ai':return parse_epoch(app,source,raw)
 if source.get('parser')=='sitemap':return parse_sitemap(app,source,raw)
 if source.get('parser')=='coatue':return parse_coatue(app,source,raw)
 if source.get('parser')=='sequoia':return parse_sequoia(app,source,raw)
 if source.get('parser')=='dated-changelog':return parse_dated_changelog(app,source,raw)
 if source.get('parser')=='glass-news':return parse_glass_news(app,source,raw)
 if source.get('parser') in ('ramp-announcements','ramp-inspect'):return parse_ramp_announcements(app,source,raw)
 if source.get('parser'):return parse_product_page(app,source,raw)
 items=parse_feed(app,source,raw)
 if source.get('format'):
  for item in items:item['format']=source['format'];item['video']=''
 return items

# Separate publisher channels: finance releases do not include Glass or Inspect.
DATE_HEADING=r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}'

def parse_dated_changelog(app,source,raw):
 body=re.search(r'<article\b[^>]*>(.*?)</article>',raw,re.S|re.I)
 body=body.group(1) if body else raw
 headings=list(re.finditer(r'<h2\b[^>]*id="([^"]+)"[^>]*>(.*?)</h2>',body,re.S|re.I))
 items=[];recognized=0;cutoff=datetime.now(timezone.utc)-timedelta(days=source['days'])
 for index,heading in enumerate(headings):
  label=clean_html_text(heading[2]);date=re.search(DATE_HEADING,label)
  if not date:continue
  recognized+=1;published=datetime.strptime(date[0],'%B %d, %Y').replace(tzinfo=timezone.utc)
  if published<cutoff:continue
  section=body[heading.end():headings[index+1].start() if index+1<len(headings) else len(body)]
  paragraphs=re.findall(r'<(?:p|li)\b[^>]*>(.*?)</(?:p|li)>',section,re.S|re.I)
  if not paragraphs:raise ValueError('Dated changelog entry has no release details')
  # One release per dated batch, linked to the publisher's actual anchor.
  titles=[clean_html_text(x) for x in re.findall(r'<p>\s*<strong>(.*?)</strong>',section,re.S|re.I)]
  title=(source['name'].split(' · ')[-1]+': '+ '; '.join(title.rstrip('.') for title in titles[:2])) if titles else label
  item=product_item(app,source,source['page']+'#'+heading[1],title,published,'\n'.join(clean_html_text(x) for x in paragraphs))
  item['changes']=[clean_html_text(x) for x in paragraphs];items.append(item)
 if not recognized:raise ValueError('Publisher changelog structure changed; no dated headings found')
 return items

def parse_glass_news(app,source,raw):
 items=[];recognized=0;cutoff=datetime.now(timezone.utc)-timedelta(days=source['days'])
 for block in re.findall(r'<li\b[^>]*>(.*?)</li>',raw,re.S|re.I):
  date=re.search(r'<time\b[^>]*datetime="([^"]+)"',block,re.I)
  title=re.search(r'<h3\b[^>]*>(.*?)</h3>',block,re.S|re.I)
  link=re.search(r'href="(/news/[^"]+)"',block)
  if not (date and title and link):continue
  recognized+=1
  if not re.search(r'<span[^>]*>Engineering</span>',block):continue
  published=datetime.fromisoformat(date[1]).replace(tzinfo=timezone.utc)
  if published<cutoff:continue
  description=re.search(r'<p\b[^>]*>(.*?)</p>',block,re.S|re.I)
  item=product_item(app,source,urljoin(source['page'],link[1]),clean_html_text(title[1]),published,description[1] if description else '')
  item['format']='Engineering update';items.append(item)
 if not recognized:raise ValueError('Glass news listing structure changed')
 return items

def parse_ramp_releases(app,source,raw):
 # Decode Next's string payloads, then decode individual objects. Property order,
 # escaped quotes, and nested fields must not change the resulting records.
 streams=[raw]
 for match in re.finditer(r'self\.__next_f\.push\((\[.*?\])\)</script>',raw,re.S):
  try:
   value=json.loads(match[1])
   streams.extend(x for x in value if isinstance(x,str))
  except (ValueError,TypeError):continue
 items={};recognized=0;cutoff=datetime.now(timezone.utc)-timedelta(days=source['days']);decoder=json.JSONDecoder()
 for stream in streams:
  for match in re.finditer(r'\{(?=[^{}]{0,200}"_type"\s*:\s*"productRelease")',stream):
   try:value,_=decoder.raw_decode(stream[match.start():])
   except ValueError:continue
   if not all(value.get(k) for k in ('date','name','pathname')):continue
   recognized+=1;published=datetime.fromisoformat(value['date']).replace(tzinfo=timezone.utc)
   if published<cutoff:continue
   url=urljoin(source['page'],value['pathname'])
   items[url]=product_item(app,source,url,value['name'],published,value.get('description',''))
 if not recognized:raise ValueError('Ramp release catalog structure changed')
 return list(items.values())

def parse_ramp_announcements(app,source,raw):
 parser=LinkCards();parser.feed(raw)
 if source['id']=='ramp-inspect':
  urls=[urljoin(source['page'],c['href']) for c in parser.cards if c['href'].startswith('/blog/') and c['heading'] and 'inspect' in c['href']]
 else:
  urls=[urljoin(source['page'],c['href']) for c in parser.cards if c['href'].startswith('/blog/') and c['heading'] and re.search(r'\bintroducing\b|\bnow live\b|\bnew on ramp\b',c['heading'],re.I) and 'inspect' not in c['href']]
 if not urls:raise ValueError('Ramp announcement listing has no matching article links')
 items=[];cutoff=datetime.now(timezone.utc)-timedelta(days=source['days'])
 for url in dict.fromkeys(urls):
  page=fetch(url)
  # Structured publication time, never sitemap lastmod or fetch time.
  decoded=page.replace('\\"','"')
  date=re.search(r'"datePublished"\s*:\s*"([^"]+)"',decoded)
  title=re.search(r'<h1\b[^>]*>(.*?)</h1>',page,re.S|re.I)
  if not date or not title:raise ValueError('Ramp article missing publication date or title')
  published=datetime.fromisoformat(date[1].replace('Z','+00:00')).astimezone(timezone.utc)
  if published<cutoff:continue
  description=re.search(r'<meta\b[^>]*name="description"[^>]*content="([^"]*)"',page,re.I)
  item=product_item(app,source,url,clean_html_text(title[1]),published,html_module.unescape(description[1]) if description else '')
  item['format']='Product guide' if 'vs-inspect' in url else 'Product announcement'
  items.append(item)
 return items
