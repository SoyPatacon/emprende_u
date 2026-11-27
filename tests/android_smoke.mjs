// Recorrido sobre un WebView debug tras adb forward tcp:9222 localabstract:webview_devtools_remote_<PID>.
// EU_SMOKE_EMAIL permite registrar un vendedor con un buzón de prueba propio y Gmail configurado.
// Sin esa variable solo comprueba navegación y formularios. Requiere Node 22+, sin npm.
// assert y fs son módulos integrados de Node para comprobaciones y capturas opcionales.
import assert from 'node:assert/strict';
import { writeFile, mkdir } from 'node:fs/promises';
// El puerto reenviado expone los documentos que el WebView permite inspeccionar.
const targets=await (await fetch('http://127.0.0.1:9222/json')).json();
const target=targets.find(t=>t.url.includes('10.0.2.2:8000'));
assert.ok(target,'Open the local debug APK first');
// Chrome DevTools Protocol intercambia comandos y respuestas por WebSocket.
const ws=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
let next=0; // Identificador único para asociar cada respuesta a su comando.
const pending=new Map(); // Promesas que esperan respuesta del dispositivo.
ws.onmessage=event=>{const msg=JSON.parse(event.data);if(msg.id){const p=pending.get(msg.id);pending.delete(msg.id);msg.error?p.reject(msg.error):p.resolve(msg.result);}};
// Los resultados llegan de forma asíncrona y se resuelven mediante su id.
function send(method,params={}){return new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});}
// Ejecuta expresiones en la página inspeccionada y convierte sus errores en fallos de prueba.
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function page(hash){await evaluate(`(async()=>{history.replaceState(null,'',${JSON.stringify(hash)});await render();})()`);}
async function wait(expression){for(let i=0;i<100;i++){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}throw Error('Timed out: '+expression);}
const output=process.env.EU_SCREENSHOTS; // Sin esta variable no se escriben capturas.
async function screenshot(name){if(!output)return;await evaluate(`Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{})))`);await mkdir(output,{recursive:true});const image=await send('Page.captureScreenshot',{format:'png'});await writeFile(output+'/'+name+'.png',Buffer.from(image.data,'base64'));}
try{
 // El recorrido parte de una recarga sin caché para comprobar la interfaz del servidor actual.
 await send('Page.reload',{ignoreCache:true});
 await wait(`document.readyState==='complete'&&typeof boot!=='undefined'&&boot&&!main.hasAttribute('aria-busy')`);
 await page('#catalog');
 assert.equal(await evaluate(`document.querySelector('nav [aria-current]').textContent`),'Explorar');
 assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
 await screenshot('android-catalog');
 await page('#signup');
 assert.equal(await evaluate(`document.querySelector('[name="university"]').options.length`),3);
 await evaluate(`document.querySelector('form').requestSubmit()`);
 assert.match(await evaluate(`document.querySelector('.form-error').textContent`),/Revisa/);
 await evaluate(`(()=>{const e=document.querySelector('[name="email"]');e.value='prueba@example.org';e.dispatchEvent(new Event('input',{bubbles:true}));})()`);
 assert.equal(await evaluate(`document.querySelector('[name="email"]').classList.contains('invalid')`),false);
 assert.equal(await evaluate(`(()=>{const a=[...document.querySelectorAll('.legal-links button')].map(e=>e.getBoundingClientRect());return a[1].top>=a[0].bottom;})()`),true);
 await screenshot('android-signup');
 await page('#forgot');
 await evaluate(`(()=>{const f=document.querySelector('form');f.elements.email.value='prueba@example.org';f.requestSubmit();})()`);
 await wait(`!document.querySelector('button[type="submit"]').disabled`);
 assert.match(await evaluate(`document.querySelector('.form-error').textContent`),/no está configurada|Si el correo está registrado/);
 await screenshot('android-recovery');
 await page('#signup');
 const email=process.env.EU_SMOKE_EMAIL;
 if(email){
 await evaluate(`(()=>{const f=document.querySelector('form');f.elements.name.value='Prueba Android';f.elements.email.value=${JSON.stringify(email)};f.elements.password.value='contraseña Android de prueba';f.elements.confirm.value=f.elements.password.value;f.elements.role.value='vendedor';f.elements.role.dispatchEvent(new Event('change',{bubbles:true}));f.elements.phone.value='573001234567';f.elements.accepted.checked=true;f.requestSubmit();})()`);
 await wait(`location.hash==='#security'&&!main.hasAttribute('aria-busy')`);
 assert.match(await evaluate('main.textContent'),/Pendiente de verificación/);
 await page('#edit');
 await evaluate(`(()=>{const f=document.querySelector('form');f.elements.category.value='Tutorías';f.elements.category.dispatchEvent(new Event('change',{bubbles:true}));})()`);
 assert.equal(await evaluate(`document.querySelector('[name="subject"]').required`),true);
 await screenshot('android-offer');
 await page('#account');
 await evaluate(`document.querySelector('[data-act="logout"]').click()`);
 await evaluate(`document.querySelector('[data-act="confirmLogout"]').click()`);
 await wait(`location.hash==='#catalog'&&!main.hasAttribute('aria-busy')`);
 console.log('Test account to remove:',email);
 }
 console.log('PASS: Android WebView navigation, no overflow, universities, submit-only validation, legal layout and recovery feedback'+(email?', signup, academic fields and confirmed logout.':'.'));
}finally{ws.close();}
