// Prueba real en Edge/Chromium, con API local, base temporal y correo simulado.
// Ejecutar: node tests/browser_security.mjs (EU_BROWSER y EU_PYTHON son opcionales).
import assert from 'node:assert/strict';
import {spawn,execFileSync} from 'node:child_process';
import {mkdtemp,rm} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {createServer} from 'node:net';
import {createHmac} from 'node:crypto';

const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function port(){const server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));const value=server.address().port;await new Promise(r=>server.close(r));return value;}
const temp=await mkdtemp(join(process.env.LOCALAPPDATA,'Temp','opencode','security-browser-'));
const apiPort=await port(), debugPort=await port(),origin='http://127.0.0.1:'+apiPort;
const children=[];
let ws;
function launch(command,args){const child=spawn(command,args,{cwd:resolve('.'),stdio:['ignore','ignore','pipe']});child.stderr.on('data',chunk=>{if(command.includes('python'))process.stderr.write(chunk);});children.push(child);return child;}
async function ready(url){for(let i=0;i<100;i++){try{const r=await fetch(url);if(r.ok)return await r.json();}catch{}await pause(100);}throw Error('Servidor no disponible: '+url);}
try{
 launch(process.env.EU_PYTHON||'.venv/Scripts/python.exe',['-m','tests.browser_server',join(temp,'test.sqlite3'),String(apiPort)]);
 await ready(origin+'/api/bootstrap');
 launch(process.env.EU_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
  '--remote-debugging-port='+debugPort,'--user-data-dir='+join(temp,'profile'),'about:blank']);
 const targets=await ready('http://127.0.0.1:'+debugPort+'/json');
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);
 await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 let next=0;const pending=new Map();
 ws.onmessage=event=>{const msg=JSON.parse(event.data);if(msg.id){const p=pending.get(msg.id);pending.delete(msg.id);msg.error?p.reject(msg.error):p.resolve(msg.result);}};
 const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});
 async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function wait(expression){for(let i=0;i<150;i++){if(await evaluate(expression))return;await pause(75);}throw Error('No se cumplió: '+expression+'\n'+await evaluate('main.textContent'));}
 async function navigate(hash){await evaluate(`location.hash=${JSON.stringify(hash)}`);await wait(`location.hash===${JSON.stringify(hash)}&&!main.hasAttribute('aria-busy')`);}
 const fill=(name,value)=>evaluate(`(()=>{const e=document.querySelector('[name="${name}"]');e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('input',{bubbles:true}));})()`);
 const click=selector=>evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
 async function submit(){await evaluate(`document.querySelector('form').requestSubmit()`);await wait(`!document.querySelector('form[data-sending]')`);}
 async function login(name){await navigate('#login');await fill('email',name+'@example.org');await fill('password','contraseña de prueba navegador');await submit();}
 await send('Page.navigate',{url:origin+'/#login'});
 await wait(`typeof boot!=='undefined'&&boot&&!main.hasAttribute('aria-busy')`);
 await fill('email','incorrecto');await fill('password','x');
 await evaluate(`document.querySelector('[name="password"]').focus();document.querySelector('[name="password"]').blur()`);
 assert.equal(await evaluate(`document.querySelectorAll('.invalid').length`),0,'typing and blur remain neutral');
 await submit();
 assert.equal(await evaluate(`document.querySelector('[name="email"]').getAttribute('aria-invalid')`),'true');
 await fill('email','seller@example.org');
 assert.equal(await evaluate(`document.querySelectorAll('.invalid').length`),0,'editing removes submitted errors');
 await click('[data-act="passwordToggle"]');
 assert.equal(await evaluate(`document.querySelector('[name="password"]').type`),'text');
 await submit();
 assert.equal(await evaluate(`document.querySelectorAll('input.invalid').length`),2,'server rejects incorrect credentials');
 assert.equal(await evaluate(`document.querySelector('[name="email"]').value`),'seller@example.org');
 await navigate('#signup');
 await fill('password','una contraseña suficientemente larga');await fill('confirm','una confirmación diferente');
 assert.equal(await evaluate(`document.querySelectorAll('.invalid').length`),0);
 await submit();
 assert.equal(await evaluate(`document.querySelector('[name="confirm"]').getAttribute('aria-invalid')`),'true');
 await login('seller');await wait(`location.hash==='#account'&&!main.hasAttribute('aria-busy')`);
 await navigate('#edit');await fill('title','Borrador de navegador');
 await click('[data-act="saveDraft"]');await wait(`!document.querySelector('form[data-sending]')`);
 await navigate('#drafts');assert.match(await evaluate('main.textContent'),/Borrador de navegador/);
 await navigate('#edit');assert.equal(await evaluate(`document.querySelector('[name="title"]').value`),'Borrador de navegador');
 await fill('title','Cambios sin guardar');
 await click('nav a[href="#account"]');
 assert.equal(await evaluate('dialog.open'),true);
 assert.equal(await evaluate('location.hash'),'#edit');
 await click('[data-act="cancel"]');
 await evaluate(`location.hash='#mine'`);await wait('dialog.open');
 assert.equal(await evaluate('location.hash'),'#edit','back/hash navigation is guarded');
 await click('[data-act="leavePage"]');await wait(`location.hash==='#mine'&&!main.hasAttribute('aria-busy')`);
 await navigate('#edit');assert.equal(await evaluate(`document.querySelector('[name="title"]').value`),'Borrador de navegador');
 await fill('description','Una descripción completa para probar la publicación.');await fill('price','15000');
  await evaluate(`(async()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=640;canvas.getContext('2d').fillRect(0,0,640,640);const raw=await new Promise(r=>canvas.toBlob(r,'image/png'));const transfer=new DataTransfer();transfer.items.add(new File([raw],'foto.png',{type:'image/png'}));const e=document.querySelector('[name="photo"]');e.files=transfer.files;e.dispatchEvent(new Event('change',{bubbles:true}));})()`);
 await send('Network.enable');await send('Network.setBlockedURLs',{urls:['*/api/listings']});
 await submit();
 assert.equal(await evaluate('location.hash'),'#edit');
 assert.equal(await evaluate(`document.querySelector('[name="title"]').value`),'Borrador de navegador','network failure preserves input');
 assert.match(await evaluate(`document.querySelector('.form-error').textContent`),/conexión/);
 await send('Network.setBlockedURLs',{urls:[]});
 await submit();await wait(`location.hash.startsWith('#detail/')&&!main.hasAttribute('aria-busy')`);
  await click('[data-act="ownerMenu"]');await click('[data-act="delete"]');assert.match(await evaluate('dialog.textContent'),/Borrador de navegador/);
 await click('[data-act="cancel"]');assert.equal(await evaluate('dialog.open'),false);
  await click('[data-act="ownerMenu"]');await click('[data-act="delete"]');await click('[data-act="confirmDelete"]');await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);
 await navigate('#trash');await click('[data-act="restore"]');await wait(`!main.hasAttribute('aria-busy')&&!document.querySelector('[data-act="restore"]')`);
 await navigate('#mine');assert.match(await evaluate('main.textContent'),/Borrador de navegador/);
 await navigate('#security');assert.match(await evaluate('main.textContent'),/Este dispositivo/);
 await click('[data-act="logoutAll"]');await click('[data-act="confirmLogoutAll"]');await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);
 await login('admin');await wait(`location.hash==='#account'&&!main.hasAttribute('aria-busy')`);
 await navigate('#security');await fill('password','contraseña de prueba navegador');await submit();
 const secret=await evaluate(`document.querySelector('.secret-key').textContent`);
 const alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';let bits='';for(const ch of secret.replace(/=+$/,''))bits+=alphabet.indexOf(ch).toString(2).padStart(5,'0');
 const bytes=Buffer.from(bits.match(/.{8}/g).map(x=>parseInt(x,2)));const counter=Buffer.alloc(8);counter.writeBigUInt64BE(BigInt(Math.floor(Date.now()/30000)));
 const hash=createHmac('sha1',bytes).update(counter).digest(),offset=hash[19]&15,code=String((hash.readUInt32BE(offset)&0x7fffffff)%1000000).padStart(6,'0');
 await fill('code',code);await evaluate(`dialog.querySelector('form').requestSubmit()`);await wait(`!!document.querySelector('.recovery-codes')`);
 const recovery=(await evaluate(`document.querySelector('.recovery-codes').textContent`)).split('\n');
 assert.equal(recovery.length,8);await click('dialog .close');
 await navigate('#admin');assert.match(await evaluate('main.textContent'),/Reportes pendientes/);
  await navigate('#account');await click('[data-act="logout"]');await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);
 await login('admin');await wait(`location.hash==='#mfa'&&!main.hasAttribute('aria-busy')`);
 await fill('code',recovery[0]);await submit();await wait(`location.hash==='#account'&&!main.hasAttribute('aria-busy')`);
 assert.match(await evaluate('main.textContent'),/admin/);
 console.log('PASS: validación al enviar, errores de acceso, confirmación de contraseña, borradores, cambios pendientes, recuperación de error de red, papelera, sesiones y 2FA en navegador real.');
}finally{
 ws?.close();
 for(const child of children.reverse())if(child.pid){try{execFileSync('taskkill',['/pid',String(child.pid),'/T','/F'],{stdio:'ignore'});}catch{}}
 await rm(temp,{recursive:true,force:true,maxRetries:10,retryDelay:200});
}
