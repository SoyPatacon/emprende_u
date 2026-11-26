// Ejecuta la navegación real con red y documento simulados, sin servidor ni cuentas.
// vm evalúa app.js dentro de un contexto aislado que controla estas dependencias.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const calls=[]; // Historial de solicitudes para comprobar cuántas veces se consulta cada ruta.
// Sustituto mínimo del DOM: solo implementa las operaciones utilizadas por estas vistas.
const node={innerHTML:'',setAttribute(){},removeAttribute(){},toggleAttribute(){},
 querySelectorAll(){return [];},focus(){}};
const context=vm.createContext({
 console,URLSearchParams,AbortSignal,setTimeout,clearTimeout,
 location:{hash:'#catalog'},
 document:{querySelector(){return node;},addEventListener(){},documentElement:{dataset:{}}},
 window:{scrollTo(){},addEventListener(){}},
 fetch:async(url,options)=>{
  calls.push([url,options.method]);
  const data=url==='/api/bootstrap'?{user:null,universities:[],categories:[]}:
   url.startsWith('/api/listings?')?{items:[],more:false}:{ok:true};
  return {ok:true,status:200,json:async()=>data};
 }
});
// Se retira únicamente el arranque final para controlar cuándo se ejecuta cada navegación.
const source=readFileSync(new URL('../web/app.js',import.meta.url),'utf8');
vm.runInContext(source.replace(/render\(\);\s*$/,''),context);
const run=code=>vm.runInContext(code,context);
const count=path=>calls.filter(([url])=>url.startsWith(path)).length;

// Primera visita: una consulta de configuración y otra de catálogo.
await run('render()');
assert.equal(count('/api/bootstrap'),1);
assert.equal(count('/api/listings?'),1);
await run('render()');
assert.equal(count('/api/bootstrap'),1,'navigation reuses bootstrap');
assert.equal(count('/api/listings?'),2,'catalog still refreshes');
await run("api('logout','POST')");
await run('render()');
assert.equal(count('/api/bootstrap'),2,'writes invalidate bootstrap');
await run('bootExpires=0; render()');
assert.equal(count('/api/bootstrap'),3,'expired bootstrap refreshes');

run('invalidateBoot()');
await run('Promise.all([loadBoot(),loadBoot()])');
assert.equal(count('/api/bootstrap'),4,'concurrent bootstrap requests deduplicate');

// La consulta de catálogo debe empezar aunque bootstrap continúe esperando la red.
let release; // Permite resolver manualmente la respuesta pendiente de bootstrap.
context.fetch=async(url,options)=>{
 calls.push([url,options.method]);
 if(url==='/api/bootstrap')await new Promise(resolve=>{release=resolve;});
 return {ok:true,status:200,json:async()=>url==='/api/bootstrap'?
  {user:null,universities:[],categories:[]}:{items:[],more:false}};
};
run('invalidateBoot()');
const previous=count('/api/listings?');
const rendering=run('render()');
assert.equal(count('/api/listings?'),previous+1,'catalog starts before bootstrap completes');
release();
await rendering;
assert.match(node.innerHTML,/Sin publicaciones/);
console.log('Frontend performance checks passed.');
