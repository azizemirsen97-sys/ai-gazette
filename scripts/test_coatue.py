import json,unittest
from datetime import datetime,timezone
from unittest.mock import patch
import catalog,text_parser

class CoatueTests(unittest.TestCase):
 def setUp(self):
  self.source={'id':'coatue','name':'Coatue','page':'https://www.coatue.com/api/articles','days':730}
  self.item={'slug':'deck','heading':'Research deck','date':datetime.now(timezone.utc).isoformat(),'blogCategory':{'slug':'perspective'}}
 def test_reads_all_pages_and_external_destination(self):
  other={**self.item,'slug':'interview','url':'https://example.com/interview'}
  with patch.object(catalog,'fetch',return_value=json.dumps({'total':2,'items':[other]})) as fetch:
   rows=catalog.parse_coatue(text_parser,self.source,json.dumps({'total':2,'items':[self.item]}))
  self.assertEqual(len(rows),2);self.assertEqual(rows[1]['url'],other['url'])
  fetch.assert_called_once_with(self.source['page']+'?skip=1')
 def test_stalled_pagination_fails(self):
  raw=json.dumps({'total':2,'items':[self.item]})
  with patch.object(catalog,'fetch',return_value=raw),self.assertRaises(ValueError):catalog.parse_coatue(text_parser,self.source,raw)
 def test_takes_use_real_permalink_and_text(self):
  item={k:v for k,v in self.item.items() if k!='blogCategory'}
  item['content']={'json':{'content':[{'value':'AI infrastructure investment is growing.'}]}}
  rows=catalog.parse_coatue(text_parser,{**self.source,'id':'coatue-takes'},json.dumps({'total':1,'items':[item]}))
  self.assertEqual(rows[0]['url'],'https://www.coatue.com/c/takes/deck')
  self.assertEqual(rows[0]['title'],'AI infrastructure investment is growing.')
