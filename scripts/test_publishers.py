import unittest
from unittest.mock import patch
from datetime import datetime,timezone
import publishers,refresh,text_parser

class PublisherTests(unittest.TestCase):
 def setUp(self):
  self.day=datetime.now(timezone.utc).date().isoformat()
  self.s={'id':'test','name':'Test','module':'products','logo':'','days':60,'page':'https://example.com/blog','parser':'dated-cards','path_pattern':r'^/blog/[^/]+$'}
 def test_missing_layout_is_error(self):
  with self.assertRaises(ValueError):publishers.dated_cards(text_parser,self.s,'<p>Loading</p>')
 def test_old_dated_archive_is_valid_empty(self):
  self.assertEqual(publishers.dated_cards(text_parser,self.s,'<article><a href="/blog/old"><h2>Old release</h2></a><time>2020-01-01</time></article>'),[])
 def test_card_keeps_publisher_date_and_url(self):
  result=publishers.dated_cards(text_parser,self.s,f'<article><a href="/blog/new"><h2>New release</h2></a><time>{self.day}</time></article>')
  self.assertEqual(len(result),1);self.assertEqual(result[0]['url'],'https://example.com/blog/new');self.assertTrue(result[0]['published'].startswith(self.day))
 def test_amd_pagination_reaches_older_pages(self):
  s={**self.s,'page':'https://example.com/posts.html','pagination':'amd'}
  pages=[f'<article><a href="/blog/one"><h2>One</h2></a><time>{self.day}</time></article><a href="posts-page2.html">Next</a>',f'<article><a href="/blog/two"><h2>Two</h2></a><time>{self.day}</time></article>']
  with patch('catalog.fetch',side_effect=pages) as fetch:
   self.assertEqual(len(refresh.collect(s)),2);self.assertEqual(fetch.call_args.args[0],'https://example.com/posts-page2.html')
 def test_nebius_partial_archive_is_error(self):
  with patch('catalog.fetch',return_value='{"items":[],"total":285}'):
   with self.assertRaises(ValueError):publishers.nebius(text_parser,self.s,'')
 def test_same_day_fireworks_updates_remain_distinct(self):
  raw=''.join(f'<div class="update-container" id="{self.day}{suffix}"><h2>Release {suffix}</h2></div>' for suffix in ('','-2'))
  items=publishers.fireworks(text_parser,self.s,raw)
  self.assertEqual(len({i['id'] for i in items}),2)

 def test_google_noscript_markdown(self):
  raw=f'<noscript><pre># Changelog\n## {self.day} {{#latest}}\n\n**New model** available.</pre></noscript>'
  rows=publishers.heading_changelog(text_parser,self.s,raw)
  self.assertEqual(len(rows),1);self.assertEqual(rows[0]['url'],'https://example.com/blog#latest')

if __name__=='__main__':unittest.main()
