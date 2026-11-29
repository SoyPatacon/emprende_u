// UI contract checks in Chromium with an in-memory API; never opens the app database.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdtemp,writeFile,rm} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {spawn,execFileSync} from 'node:child_process';

const pause=ms=>new Promise(r=>setTimeout(r,ms));
const temp=await mkdtemp(join(process.env.LOCALAPPDATA,'Temp','opencode','redesign-'));
const universities=[{id:1,name:'Universidad de los Llanos',city:'Villavicencio'},{id:2,name:'Universidad Cooperativa',city:'Villavicencio'},{id:3,name:'Universidad Santo Tomás',city:'Villavicencio'}];
let user=null,deleted=false;
const listing={id:1,seller:1,title:'Publicación de título largo para comprobar la adaptación en pantallas pequeñas',description:'Una descripción de varias líneas que conserva la lectura y los controles accesibles.',price:20000,stock:true,paused:false,hidden:false,category:'Tutorías',subject:'Cálculo I',mode:'Virtual',unit:'hora',shop:'Emprendimiento universitario',campus:universities[0].name,favorite:false};
const server=createServer(async(req,res)=>{
 try{
  const url=new URL(req.url,'http://localhost'),path=url.pathname;
  if(path.startsWith('/api/')){
   let data={},body='';for await(const chunk of req)body+=chunk;
   const payload=body?JSON.parse(body):{};
   if(path==='/api/bootstrap')data={user,universities,categories:['Comida','Ropa','Tutorías','Trabajos universitarios']};
   else if(path==='/api/login'){user={id:payload.email==='buyer@example.org'?2:1,name:'Nombre del emprendimiento',email:payload.email,role:payload.email==='buyer@example.org'?'comprador':'vendedor',university:payload.email==='cooperativa@example.org'?2:payload.email==='tomas@example.org'?3:1,email_verified:false};}
   else if(path==='/api/logout')user=null;
   else if(path==='/api/listings')data={items:deleted?[]:Array.from({length:16},(_,i)=>({...listing,id:i+1})),more:false};
   else if(path==='/api/listings/1'&&req.method==='PATCH')listing[payload.field]=payload.value;
   else if(path==='/api/listings/1'&&req.method==='DELETE')deleted=true;
   else if(path==='/api/trash/1/restore')deleted=false;
   else if(path==='/api/listings/1/favorite')listing.favorite=payload.value;
   else if(path==='/api/listings/1')data=listing;
   else if(path==='/api/sessions')data=[{id:'current',current:true,agent:'Mozilla/5.0 (Linux; Android 14) Chrome/120',expires:1800000000},{id:'other',current:false,agent:'Mozilla/5.0 (Windows NT 10.0) Firefox/120',expires:1800000000}];
   else if(path==='/api/notices')data=[{id:1,listing:1,title:listing.title,created:'2026-11-29 10:00:00',seen:false}];
   else if(path.endsWith('/photo')||path.endsWith('/avatar')){res.setHeader('Content-Type','image/svg+xml');res.end('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400"><rect width="400" height="400" fill="#dededb"/></svg>');return;}
   res.setHeader('Content-Type','application/json');res.end(JSON.stringify(data));return;
  }
  const file=path==='/reference'?resolve('design-v2/reference/emprende-u-v2.html'):path.startsWith('/static/')?resolve('web',path.slice(8)):resolve('web/index.html');
  res.setHeader('Content-Type',file.endsWith('.css')?'text/css':file.endsWith('.js')?'text/javascript':file.endsWith('.webp')?'image/webp':'text/html');res.end(await readFile(file));
 }catch(e){res.statusCode=500;res.end(String(e));}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port;
const browser=spawn(process.env.EU_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+temp,'about:blank'],{stdio:'ignore'});
let ws;
try{
 let port;
 for(let i=0;i<100;i++){try{port=(await readFile(join(temp,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await pause(100);}}
 const targets=await(await fetch('http://127.0.0.1:'+port+'/json')).json();
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);
 await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
 let seq=0;const pending=new Map();
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result);}};
 const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});
 async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function wait(expression){for(let i=0;i<100;i++){if(await evaluate(expression))return;await pause(50);}throw Error('Timeout: '+expression);}
 const click=selector=>evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
 async function navigate(hash){await evaluate(`go(${JSON.stringify(hash)})`);await wait(`location.hash===${JSON.stringify(hash)}&&!main.hasAttribute('aria-busy')`);}
 async function login(email){await navigate('#login');await evaluate(`document.querySelector('[name=email]').value=${JSON.stringify(email)};document.querySelector('[name=password]').value='password';document.querySelector('form').requestSubmit()`);await wait(`location.hash==='#account'&&!main.hasAttribute('aria-busy')`);}
 async function layout(){await pause(250);assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,'no horizontal overflow');}
 async function screenshot(name){await pause(200);const shot=await send('Page.captureScreenshot',{format:'png'});await writeFile(join(process.env.LOCALAPPDATA,'Temp','opencode','redesign-'+name+'.png'),Buffer.from(shot.data,'base64'));}
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await send('Page.navigate',{url:origin+'/#catalog'});await wait(`typeof boot!=='undefined'&&boot&&!main.hasAttribute('aria-busy')`);
 assert.equal(await evaluate('document.documentElement.dataset.university'),'neutral');await layout();
 assert.equal(await evaluate(`getComputedStyle(document.querySelector('.chip.selected')).backgroundColor`),'rgb(25, 25, 25)');
 await evaluate(`filter.q='Cálculo';filter.category='Tutorías';render()`);await wait(`!main.hasAttribute('aria-busy')`);
 assert.equal(await evaluate(`document.querySelectorAll('.availability').length`),0);
 await evaluate('window.scrollTo(0,500)');await navigate('#detail/1');await click('.detail-back');await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);
 assert.ok(await evaluate('scrollY')>=490,'return restores scroll');
 assert.equal(await evaluate(`document.querySelector('[name=q]').value`),'Cálculo');
 assert.equal(await evaluate(`document.querySelector('.chip.selected').dataset.value`),'Tutorías');
 await navigate('#academic');assert.equal(await evaluate(`document.querySelector('[name=q]').value`),'');
 await navigate('#catalog');assert.equal(await evaluate(`document.querySelector('[name=q]').value`),'Cálculo');
 await click('[data-act=clear]');await wait(`!main.hasAttribute('aria-busy')`);
 for(const hash of ['#academic','#login']){await navigate(hash);await layout();}
 await evaluate(`document.querySelector('form').requestSubmit()`);
 assert.match(await evaluate('main.textContent'),/Escribe tu correo/);
 assert.equal(await evaluate(`document.querySelector('.form-error').textContent`),'');
 await login('seller@example.org');assert.equal(await evaluate('document.documentElement.dataset.university'),'llanos');
 assert.equal(await evaluate(`getComputedStyle(document.querySelector('.account-create .primary')).backgroundColor`),'rgb(198, 40, 40)');
 await screenshot('account');
 assert.equal(await evaluate(`main.querySelectorAll('a[href="#favorites"],a[href="#notices"]').length`),0);
 await click('[data-act=editAvatar]');assert.equal(await evaluate('dialog.classList.contains("sheet")'),true);await click('dialog .close');
 await navigate('#detail/1');assert.equal(await evaluate(`main.querySelectorAll('[data-act=contact],[data-act=favorite],[data-act=report]').length`),0);
 await screenshot('owner');
 await click('[data-act=ownerState]');await click('[data-value=sold]');await wait(`!main.hasAttribute('aria-busy')&&!dialog.open`);assert.equal(listing.stock,false);
 await click('[data-act=undo]');await wait(`!main.hasAttribute('aria-busy')&&detailItem.stock`);assert.equal(listing.stock,true);
 await click('[data-act=ownerMenu]');assert.doesNotMatch(await evaluate('dialog.textContent'),/Ver como comprador/);
 await click('[data-act=delete]');assert.equal(await evaluate(`[...dialog.querySelectorAll('button')].filter(b=>!b.hidden&&b.getClientRects().length).length`),2);
 await click('[data-act=confirmDelete]');await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);assert.equal(deleted,true);
 await click('[data-act=undo]');await wait(`location.hash==='#detail/1'&&!main.hasAttribute('aria-busy')`);assert.equal(deleted,false);
 for(const hash of ['#account','#security','#favorites','#notices']){await navigate(hash);await layout();}
 await screenshot('notices');
 await navigate('#security');await click('[data-act=revokeSession]');assert.equal(await evaluate('document.activeElement.dataset.act'),'cancel');await click('[data-act=cancel]');
 for(const [email,theme] of [['cooperativa@example.org','cooperativa'],['tomas@example.org','santo-tomas'],['buyer@example.org','llanos']]){await login(email);assert.equal(await evaluate('document.documentElement.dataset.university'),theme);}
 await navigate('#detail/1');assert.equal(await evaluate(`main.querySelectorAll('[data-act=contact]').length`),1);
 await click('[data-act=favorite]');await wait(`!main.hasAttribute('aria-busy')&&detailItem.favorite`);
 for(const width of [320,390,768,1280]){
  await send('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:width<680});
  for(const hash of ['#catalog','#academic','#detail/1','#account','#security','#favorites','#notices','#login']){await navigate(hash);await layout();}
 }
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await navigate('#catalog');await evaluate('scrollTo(0,0)');await pause(200);
 const shot=await send('Page.captureScreenshot',{format:'png'});const screenshotPath=join(process.env.LOCALAPPDATA,'Temp','opencode','redesign-catalog.png');await writeFile(screenshotPath,Buffer.from(shot.data,'base64'));
 await send('Page.navigate',{url:origin+'/reference'});await wait(`document.title.includes('Rediseño')`);await pause(300);
 const ref=await send('Page.captureScreenshot',{format:'png'});await writeFile(join(process.env.LOCALAPPDATA,'Temp','opencode','redesign-reference.png'),Buffer.from(ref.data,'base64'));
 console.log('PASS: themes, layout at 320/390/768/1280, navigation, validation, owner actions, state/delete undo, dialogs, favorites and notices. Screenshot: '+screenshotPath);
}finally{
 ws?.close();if(browser.pid)try{execFileSync('taskkill',['/pid',String(browser.pid),'/T','/F'],{stdio:'ignore'});}catch{}
 server.closeAllConnections();await new Promise(r=>server.close(r));await rm(temp,{recursive:true,force:true,maxRetries:10,retryDelay:200});
}
