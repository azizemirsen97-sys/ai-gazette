// Shared publisher-backed edition. No reader credentials or API calls here.
(() => {
 let edition=null, failed=false;
 const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const validURL=value=>{try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:''}catch{return ''}};
 const displayDate=value=>new Date(value).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZone:'America/New_York',timeZoneName:'short'});
 function valid(value){
  return value?.version===1&&Number.isFinite(Date.parse(value.generated_at))&&Array.isArray(value.categories)&&value.categories.length>0&&value.categories.length<=7&&value.categories.every(c=>typeof c.name==='string'&&Array.isArray(c.stories)&&c.stories.length>0&&c.stories.length<=8&&c.stories.every(s=>typeof s.text==='string'&&s.text.length<=220&&validURL(s.url)));
 }
 function columns(categories){
  const count=Math.min(categories.length,innerWidth<=520?1:innerWidth<=850?2:3);
  const groups=Array.from({length:count},()=>[]),weights=Array(count).fill(0);
  // Allocate whole categories by estimated text height; no forced card heights.
  for(const category of categories){
   const index=weights.indexOf(Math.min(...weights));groups[index].push(category);
   weights[index]+=2+category.stories.reduce((sum,s)=>sum+Math.ceil((s.text.length+(s.source||'Source').length+3)/(count===1?60:43))+.6,0);
  }
  return groups;
 }
 window.dailyBriefHome=()=>{
  if(!edition)return '<section class="daily-brief"><header class="daily-heading"><h2>Today’s brief</h2></header><p class="daily-unavailable">'+(failed?'The daily edition is unavailable. Please check back shortly.':'Preparing the daily edition…')+'</p></section>';
  const delayed=edition.next_refresh_at&&Date.now()>Date.parse(edition.next_refresh_at)+90*60*1000;
  const label=delayed?'Last updated':'Updated';
  const groups=columns(edition.categories);
  return `<section class="daily-brief" aria-label="Daily news brief"><header class="daily-heading"><h2>Today’s brief</h2><span>${label} ${escape(displayDate(edition.generated_at))} · 9 AM & 6 PM ET${delayed?' · Refresh delayed':''}</span></header><div class="daily-columns" style="--daily-columns:${groups.length}">${groups.map(group=>`<div class="daily-column">${group.map(c=>`<section class="daily-category"><h3>${escape(c.name)}</h3><ul>${c.stories.map(s=>`<li><a href="${escape(validURL(s.url))}" target="_blank" rel="noopener noreferrer" title="${escape(s.source)} · ${escape(displayDate(s.published_at))}">${escape(s.text)}</a> <a class="daily-source" href="${escape(validURL(s.url))}" target="_blank" rel="noopener noreferrer">— ${escape(s.source||'Source')}</a></li>`).join('')}</ul></section>`).join('')}</div>`).join('')}</div></section>`;
 };
 async function load(){
  try{
   const response=await fetch('./daily-brief.json',{cache:'no-store'});if(!response.ok)throw Error('unavailable');
   const next=await response.json();if(!valid(next))throw Error('invalid');edition=next;failed=false;
  }catch{failed=true}
  const current=document.querySelector('.daily-brief');if(current)current.outerHTML=window.dailyBriefHome();
 }
 let resizeTimer;addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{const current=document.querySelector('.daily-brief');if(current)current.outerHTML=window.dailyBriefHome()},150)});
 load();setInterval(()=>{if(!document.hidden)load()},60000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)load()});
})();
