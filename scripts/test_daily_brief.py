import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import daily_brief as d

NOW=datetime(2026,11,17,20,tzinfo=timezone.utc)
SOURCE=('test','Publisher','https://example.com/feed','publisher')

def rss(date='Tue, 17 Nov 2026 18:00:00 GMT',url='https://example.com/news'):
 return f'<rss><channel><item><title>A new model launches today</title><link>{url}</link><pubDate>{date}</pubDate><description>Company releases a new model for developers.</description></item></channel></rss>'

class FeedTests(unittest.TestCase):
 def test_recency_and_future_rejected(self):
  self.assertEqual(len(d.parse_feed(SOURCE,rss(),NOW)),1)
  self.assertEqual(d.parse_feed(SOURCE,rss('Sun, 15 Nov 2026 18:00:00 GMT'),NOW),[])
  self.assertEqual(d.parse_feed(SOURCE,rss('Wed, 18 Nov 2026 18:00:00 GMT'),NOW),[])
 def test_missing_date_and_unsafe_url(self):
  self.assertEqual(d.parse_feed(SOURCE,rss(''),NOW),[])
  self.assertEqual(d.parse_feed(SOURCE,rss(url='javascript:alert(1)'),NOW),[])
 def test_atom_and_html(self):
  xml='<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Release</title><link href="https://example.com/one"/><updated>2026-11-17T19:00:00Z</updated><summary>&lt;b&gt;A product&lt;/b&gt;</summary></entry></feed>'
  item=d.parse_feed(SOURCE,xml,NOW)[0]
  self.assertEqual(item['excerpt'],'A product')
 def test_canonical_dedup(self):
  self.assertEqual(d.canonical('https://example.com/a/?utm_source=x#top'),'https://example.com/a')
 def test_failed_publisher_isolated(self):
  sources=[('one','One','https://one.com/feed','publisher'),('two','Two','https://two.com/feed','publisher'),('bad','Bad','https://bad.com/feed','publisher')]
  def fetch(url):
   if 'bad' in url:raise RuntimeError('offline')
   return rss(url=url.replace('/feed','/news'))
  with patch.object(d,'SOURCES',sources):items,health=d.collect(NOW,fetch)
  self.assertEqual(len(items),2);self.assertEqual(health[-1]['status'],'unavailable')
 def test_insufficient_coverage_fails_closed(self):
  with patch.object(d,'SOURCES',[SOURCE]),self.assertRaises(RuntimeError):d.collect(NOW,lambda _:rss())

class EditorialTests(unittest.TestCase):
 def setUp(self):
  self.items=d.parse_feed(SOURCE,rss(),NOW)
  self.story={'text':'The company released a new model for developers.','source_id':self.items[0]['id'],'evidence':'Company releases a new model for developers.'}
  self.draft={'categories':[{'name':'AI','stories':[self.story]}]}
 def test_grounded_result_preserves_real_url(self):
  result=d.validate(self.draft,self.items)
  self.assertEqual(result[0]['stories'][0]['url'],'https://example.com/news')
  self.assertNotIn('evidence',result[0]['stories'][0])
 def test_invented_source_rejected(self):
  self.story['source_id']='invented'
  with self.assertRaises(ValueError):d.validate(self.draft,self.items)
 def test_fabricated_evidence_rejected(self):
  self.story['evidence']='Company raised $1 billion.'
  with self.assertRaises(ValueError):d.validate(self.draft,self.items)
 def test_duplicate_event_rejected(self):
  self.draft['categories'][0]['stories'].append(dict(self.story))
  with self.assertRaises(ValueError):d.validate(self.draft,self.items)
 def test_incomplete_model_response(self):
  with self.assertRaises(ValueError):d.output_text({'status':'incomplete','output_text':'{}'})
 def test_atomic_file_and_last_good_edition(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'edition.json';d.atomic_write(path,{'old':True})
   with self.assertRaises(ValueError):d.validate({'categories':[]},self.items)
   self.assertEqual(json.loads(path.read_text()),{'old':True})

if __name__=='__main__':unittest.main()
