// Stateless relay. Never persist or log credentials, timelines, or provider responses.
const Core = require('../following-core.js');
const LIVE = 'https://thefrontiergazette.com';
const MAX_PAGES = 3;
function allowed(origin) { return origin === LIVE || /^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(origin || ''); }
function publicError(status) {
 return status===401?'Your X connection expired or was revoked. Reconnect X.':status===403?'X denied access. Check this app’s read permissions and API access.':status===402?'Your X Developer account needs API credits.':status===429?'X’s rate or spending limit was reached. Try again later.':'X is unavailable. Your last saved edition has been kept.';
}
async function xJSON(path, options={},fetcher=fetch) {
 const response=await fetcher('https://api.x.com'+path,{...options,signal:AbortSignal.timeout(15000),redirect:'error'});
 if(!response.ok){const e=Error(publicError(response.status));e.status=response.status;throw e;}
 return response.json();
}
async function perform(body,authorization,origin,fetcher=fetch) {
 if(!body || typeof body!=='object')throw Error('Invalid request.');
 if(['token','refresh','revoke'].includes(body.action)) {
  if(typeof body.client_id!=='string'||body.client_id.length<5||body.client_id.length>250)throw Error('Enter your X app’s OAuth 2.0 Client ID.');
  const params=new URLSearchParams({client_id:body.client_id});
  let path='/2/oauth2/token';
  if(body.action==='token'){
   if(body.redirect_uri!==origin+'/'||!/^[-._~A-Za-z0-9]{43,128}$/.test(body.verifier||'')||typeof body.code!=='string'||body.code.length>2000)throw Error('Invalid sign-in request. Start Connect X again.');
   params.set('grant_type','authorization_code');params.set('code',body.code);params.set('code_verifier',body.verifier);params.set('redirect_uri',body.redirect_uri);
  } else {
   if(typeof body.token!=='string'||!body.token||body.token.length>5000)throw Error('Reconnect X.');
   if(body.action==='refresh'){params.set('grant_type','refresh_token');params.set('refresh_token',body.token)}
   else {path='/2/oauth2/revoke';params.set('token',body.token)}
  }
  const result=await xJSON(path,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:params.toString()},fetcher);
  if(body.action==='revoke')return {revoked:true};
  if(!result.access_token)throw Error('X did not return an account connection.');
  return {access_token:result.access_token,refresh_token:result.refresh_token,expires_in:result.expires_in,scope:result.scope};
 }
 if(body.action!=='collect')throw Error('Unknown action.');
 if(!/^Bearer [^\s]{10,5000}$/.test(authorization||'')){const e=Error('Connect your X account first.');e.status=401;throw e;}
 const yesterday=Core.shift(Core.dateKey(),-1);
 if(body.date!==yesterday)throw Error('Only yesterday can be collected. Earlier editions are available from your saved days.');
 const {start,end}=Core.windowFor(body.date),headers={Authorization:authorization};
 const me=await xJSON('/2/users/me', {headers},fetcher);
 if(!/^\d+$/.test(me.data?.id||''))throw Error('X did not identify your account. Reconnect X.');
 if(body.expected_user && body.expected_user!==me.data.id)throw Error('Your X account changed. Reconnect before collecting.');
 const pages=[];let next;
 for(let i=0;i<MAX_PAGES;i++){
  const params=new URLSearchParams({max_results:'100',start_time:start,end_time:end,exclude:'retweets,replies',expansions:'author_id','tweet.fields':'created_at,author_id,public_metrics,conversation_id,referenced_tweets,note_tweet','user.fields':'username,name,public_metrics,protected'});
  if(next)params.set('pagination_token',next);
  const page=await xJSON(`/2/users/${me.data.id}/timelines/reverse_chronological?${params}`,{headers},fetcher);
  if(page.errors?.length)throw Error('X returned an incomplete timeline response. Your last saved edition has been kept.');
  pages.push(page);next=page.meta?.next_token;if(!next)break;
 }
 const posts=Core.normalize(pages,body.date,me.data.id);
 return {date:body.date,coverage_start:start,coverage_end:end,account:{id:me.data.id,username:me.data.username},posts,partial:!!next,scanned:pages.reduce((n,p)=>n+(p.data?.length||0),0),requests:pages.length+1,generated_at:new Date().toISOString()};
}
module.exports=async function handler(req,res){
 const origin=req.headers.origin;
 res.setHeader('Cache-Control','no-store');res.setHeader('Vary','Origin');res.setHeader('X-Content-Type-Options','nosniff');
 if(!allowed(origin))return res.status(403).json({error:'Origin not allowed.'});
 res.setHeader('Access-Control-Allow-Origin',origin);res.setHeader('Access-Control-Allow-Headers','Content-Type, Authorization');res.setHeader('Access-Control-Allow-Methods','POST, OPTIONS');
 if(req.method==='OPTIONS')return res.status(204).end();
 if(req.method!=='POST')return res.status(405).json({error:'Method not allowed.'});
 try {if(Number(req.headers['content-length']||0)>16000)return res.status(413).json({error:'Request too large.'});const body=typeof req.body==='string'?JSON.parse(req.body):req.body;if(JSON.stringify(body||{}).length>16000)return res.status(413).json({error:'Request too large.'});return res.status(200).json(await perform(body,req.headers.authorization,origin));}
 catch(error){const message=error.name==='TimeoutError'?'X took too long. Your saved edition has been kept.':error instanceof SyntaxError?'Invalid request.':error.message;return res.status([401,402,403,429].includes(error.status)?error.status:400).json({error:message||'The connection failed. Your saved edition has been kept.'});}
};
module.exports.perform=perform;module.exports.allowed=allowed;
