import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import catalog
import text_parser

class RampTests(unittest.TestCase):
 def source(self,id):return next(s for s in catalog.SOURCES if s['id']==id)
 def test_next_payload_property_order_and_escaped_quotes(self):
  value={'name':'A "new" release','pathname':'/product-releases/new','_type':'productRelease','date':datetime.now(timezone.utc).date().isoformat(),'description':'Description','category':['AI']}
  raw='<script>self.__next_f.push('+json.dumps([1,'1:'+json.dumps([value])])+')</script>'
  items=catalog.parse_source(text_parser,self.source('ramp'),raw)
  self.assertEqual([x['title'] for x in items],['A "new" release'])
 def test_changelog_real_anchor_all_changes_and_stable_id(self):
  date=datetime.now(timezone.utc).strftime('%B %d, %Y')
  raw='<article><h2 id="release-one">'+date+'</h2><p><strong>First.</strong> Details</p><p><strong>Second.</strong> More</p><h2 id="old">January 1, 2020</h2><p>Old</p></article>'
  source=self.source('ramp-glass');items=catalog.parse_source(text_parser,source,raw)
  self.assertEqual(len(items),1);self.assertEqual(len(items[0]['changes']),2)
  self.assertEqual(items[0]['url'],source['page']+'#release-one')
  updated=catalog.parse_source(text_parser,source,raw.replace('Details','Changed details'))
  self.assertEqual(items[0]['id'],updated[0]['id'])
 def test_invalid_shell_does_not_report_zero_success(self):
  for id in ['ramp','ramp-glass','ramp-glass-engineering']:
   with self.subTest(id=id),self.assertRaises(ValueError):catalog.parse_source(text_parser,self.source(id),'<html>Loading</html>')
 def test_news_excludes_weekly_repeats_but_includes_engineering(self):
  date=datetime.now(timezone.utc).date().isoformat()
  raw=''.join('<li><span>'+kind+'</span><time datetime="'+date+'"></time><a href="/news/'+kind+'"><h3>'+kind+'</h3><p>Details</p></a></li>' for kind in ['Engineering','Releases'])
  items=catalog.parse_source(text_parser,self.source('ramp-glass-engineering'),raw)
  self.assertEqual([i['format'] for i in items],['Engineering update'])
 def test_announcement_uses_publication_date_not_sitemap_lastmod(self):
  raw='<a href="/blog/introducing-inspect"><h2>Introducing Inspect</h2><time>2026-12-15</time></a>' 
  with patch.object(catalog,'fetch',return_value='<h1>Inspect</h1><script>{"datePublished":"2020-01-01T00:00:00Z"}</script>'):
   self.assertEqual(catalog.parse_source(text_parser,self.source('ramp-inspect'),raw),[])

class ClaudePaginationTests(unittest.TestCase):
 def test_collect_follows_pages_and_stops_after_old_entries(self):
  import refresh
  source={'id':'anthropic-release-notes'}
  pages=['data-post= href="/changelog?page=2"','data-post= href="/changelog?page=1" href="/changelog?page=3"','data-post= href="/changelog?page=4"']
  with patch.object(catalog,'fetch',side_effect=pages) as fetch,patch.object(catalog,'parse_source',side_effect=[[{'id':'one'}],[{'id':'two'}],[]]):
   self.assertEqual(refresh.collect({**source,'page':'https://claude.com/changelog'}),[{'id':'one'},{'id':'two'}])
   self.assertEqual(fetch.call_count,3)
 def test_current_claude_layout(self):
  date=datetime.now(timezone.utc).strftime('%b %d, %Y')
  raw='<article data-post=""><span class="postDate">'+date+'</span><h2><a href="/changelog/example">Example release</a></h2><p>Details</p></article>'
  source=next(s for s in catalog.SOURCES if s['id']=='anthropic-release-notes')
  items=catalog.parse_source(text_parser,source,raw)
  self.assertEqual(items[0]['url'],'https://claude.com/changelog/example')

if __name__=='__main__':unittest.main()
