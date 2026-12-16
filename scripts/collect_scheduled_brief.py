"""Collect one editorial window without model calls or personal API keys."""
import argparse
from datetime import datetime,timedelta,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import daily_brief as brief

NY=ZoneInfo('America/New_York')
def window(now,edition):
 local=now.astimezone(NY);midnight=local.replace(hour=0,minute=0,second=0,microsecond=0)
 if edition=='morning':return midnight-timedelta(days=1),midnight
 return midnight,min(local,midnight.replace(hour=18))

def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--edition',choices=['morning','evening'],required=True)
 parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();now=datetime.now(timezone.utc);start,end=window(now,args.edition)
 candidates,health=brief.collect(end)
 candidates=[row for row in candidates if start<=brief.timestamp(row['published_at'])<end]
 brief.atomic_write(args.output,{'collected_at':now.isoformat(),'window_start':start.isoformat(),'window_end':end.isoformat(),'candidates':candidates,'sources':health,'required_research':brief.RESEARCH_SOURCES})
 print('Collected',len(candidates),'candidates; window',start.isoformat(),end.isoformat())
if __name__=='__main__':main()
