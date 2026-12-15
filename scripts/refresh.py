"""Refresh public listings without credentials, transcripts, or model calls."""
import concurrent.futures
import json
import re
from urllib.parse import urljoin
from datetime import datetime, timezone
from pathlib import Path
import sys
import catalog
import text_parser

def collect(source):
    raw = catalog.fetch(source.get('feed') or source['page'])
    items = catalog.parse_source(text_parser,source,raw)
    if source['id']=='anthropic-release-notes' and 'data-post=' in raw:
        # The new Claude changelog exposes only 20 entries per page.
        visited=set();page=1
        while True:
            links=re.findall(r'href="(/changelog\?page=(\d+))"',raw)
            following=next((path for path,number in links if int(number)==page+1),None)
            if not following:break
            if following in visited or page>=50:raise ValueError('Claude pagination did not finish')
            visited.add(following);page+=1
            raw=catalog.fetch(urljoin('https://claude.com',following))
            batch=catalog.parse_source(text_parser,source,raw)
            if not batch:break
            items.extend(batch)
    if source.get('pagination'):
        page=1;visited=set()
        while True:
            pattern=r'href=[\"\']([^\"\']*(?:posts-page'+str(page+1)+r'\.html|/blog/page/'+str(page+1)+r'/?))'
            match=re.search(pattern,raw)
            if not match:break
            url=urljoin(source['page'],match[1])
            if url in visited or page>=50:raise ValueError('Publisher pagination did not finish')
            visited.add(url);page+=1
            raw=catalog.fetch(url);batch=catalog.parse_source(text_parser,source,raw)
            if not batch:break
            items.extend(batch)
    return list({item['id']:item for item in items}.values())

def canonical_url(url):
    return (url or '').rstrip('/').replace('https://www.','https://',1)

def refresh(snapshot, fetch_source=collect):
    stamp=datetime.now(timezone.utc).isoformat()
    source_by_id={source['id']:source for source in catalog.SOURCES}
    def keep(item):
        source=source_by_id.get(item.get('source_id'))
        return not (item.get('module')=='products' and source and not catalog.matches_source_filter(source,item.get('title',''),item.get('description','')))
    items={item['id']:item for item in snapshot['publications'] if keep(item)}
    statuses={s['id']:s for s in snapshot.get('sources',[])}
    failures=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        tasks={executor.submit(fetch_source,source):source for source in catalog.SOURCES}
        for future in concurrent.futures.as_completed(tasks):
            source=tasks[future]
            try:
                captured=future.result()
                for item in captured:
                    if item['url'].rstrip('/')==snapshot['episode']['url'].rstrip('/'):continue
                    for existing_id,existing in list(items.items()):
                        if existing_id!=item['id'] and canonical_url(existing.get('url'))==canonical_url(item['url']):del items[existing_id]
                    old=items.get(item['id'],{})
                    items[item['id']]={**old,**item,'status':'ready' if old.get('result') else 'idle','saved':0,'error':None,'result':old.get('result'),'transcript_words':0,'provenance':None}
                statuses[source['id']]={'id':source['id'],'checked':stamp,'error':None,'count':len(captured),'latest_published':max((i['published'] for i in captured),default=None)}
                print(source['id'],len(captured),'releases')
            except Exception as error:
                failures+=1
                statuses[source['id']]={**statuses.get(source['id'],{}),'id':source['id'],'error':'Feed unavailable; previous releases retained.','attempted':stamp}
                print(source['id'],'refresh failed:',type(error).__name__)
    if failures==len(catalog.SOURCES):raise RuntimeError('All sources failed; retaining previous edition')
    syndicated={}
    for item in sorted(items.values(),key=lambda i:i.get('source_id')!='ramp-engineering'):
        if item.get('source_id') not in ('ramp-engineering','ramp-glass-engineering'):continue
        title=item['title'].casefold().strip()
        if title in syndicated and not item.get('result'):items.pop(item['id'],None)
        else:syndicated[title]=item['id']
    snapshot.update(publications=sorted(items.values(),key=lambda x:x['published'],reverse=True),sources=list(statuses.values()),refreshed_at=stamp,refresh_failures=failures)
    return snapshot

if __name__=='__main__':
    path=Path(sys.argv[1] if len(sys.argv)>1 else 'shared-state.json')
    snapshot=refresh(json.loads(path.read_text()))
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(snapshot,separators=(',',':')))
    temp.replace(path)
