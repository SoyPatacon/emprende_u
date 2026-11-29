'use strict';
// Interfaz compartida por navegador, Android e iOS; la autorización real vive en Python.
// Referencias estables al documento: las vistas se reemplazan dentro de main.
const main = document.querySelector('#main');
const dialog = document.querySelector('#dialog');
const dialogBody = document.querySelector('#dialogBody');
// Trazos SVG pequeños para no descargar una biblioteca de iconos.
const paths = {
 eye:'M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
 home:'M3 10 12 3l9 7v10H15v-6H9v6H3z', book:'M3 5q5-2 9 1 4-3 9-1v14q-5-2-9 1-4-3-9-1z M12 6v14',
 heart:'M20.5 5.5c-2.4-2.5-6.5-1.8-8.5 1-2-2.8-6.1-3.5-8.5-1C.5 9 3 13 12 20c9-7 11.5-11 8.5-14.5z',
 user:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M4 21a8 8 0 0 1 16 0',
 bell:'M5 17h14l-2-3V9a5 5 0 0 0-10 0v5z M10 20q2 2 4 0',
 search:'M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0z M15 15l6 6',
 filter:'M3 7h8m4 0h6M3 17h3m4 0h11 M11 4v6 M7 14v6', arrow:'M5 12h14m-6-6 6 6-6 6',
 back:'M19 12H5m6-6-6 6 6 6', plus:'M12 4v16M4 12h16',bag:'M4 8h16l1 13H3z M8 8V6a4 4 0 0 1 8 0v2'
};
const icon = name => '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[name]+'"/></svg>';
 document.querySelector('.bell').innerHTML=icon('bell');
// Los textos del usuario se escapan antes de insertarlos en plantillas HTML.
const escape = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Intl aplica separadores y moneda colombianos sin construir el formato a mano.
const money = value => new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(value);
const rate = item => money(item.price)+(item.unit?' / '+escape(item.unit):'');
// Las tarjetas piden miniaturas; el detalle y la publicación destacada usan la foto grande.
const imageURL = (id,thumb=false) => '/api/listings/'+Number(id)+'/photo'+(thumb?'?thumb=true':'');
const shopAvatarURL = id => '/api/shops/'+Number(id)+'/avatar';
// Constructores reutilizables: mantienen los mismos controles y estados en todas las vistas.
const empty = (title,body='')=>'<div class="empty"><h3>'+escape(title)+'</h3><p>'+escape(body)+'</p></div>';
 const heading = title=>'<div class="page-heading"><h1>'+escape(title)+'</h1></div>';
const back = (target='#catalog',label='Volver al catálogo')=>'<a class="back" href="'+target+'">'+icon('back')+escape(label)+'</a>';
const link = (href,label,cls='secondary')=>'<a class="'+cls+'" href="'+href+'">'+escape(label)+'</a>';
const button = (act,label,data='',cls='secondary')=>'<button type="button" class="'+cls+'" data-act="'+act+'" '+data+'>'+escape(label)+'</button>';
const input = (key,label,type='text',extra='',value='')=>{
 const field='<label>'+label+'<input name="'+key+'" type="'+type+'" value="'+escape(value)+'" '+extra+'></label>';
  return type==='password'?'<div class="password-field">'+field+'<button type="button" class="plain password-toggle" data-act="passwordToggle" data-field="'+key+'" aria-label="Mostrar '+escape(label)+'" aria-pressed="false">'+icon('eye')+'</button></div>':field;
};
const area = (key,label,value='',min=5,max=500)=>'<label>'+label+'<textarea required name="'+key+'" minlength="'+min+'" maxlength="'+max+'">'+escape(value)+'</textarea></label>';
const options = (items,value)=>items.map(([v,l])=>'<option value="'+escape(v)+'" '+(String(v)===String(value)?'selected':'')+'>'+escape(l)+'</option>').join('');
const select = (key,label,items,value)=>'<label>'+label+'<select name="'+key+'">'+options(items,value)+'</select></label>';
const check = (key,label,checked=false)=>'<label class="check"><input type="checkbox" name="'+key+'" '+(checked?'checked':'')+'>'+label+'</label>';
const submit = label=>'<button type="submit" class="primary">'+escape(label)+'</button>';
const form = (kind,content,id=0)=>'<form class="form" data-form="'+kind+'" data-id="'+Number(id)+'" novalidate>'+content+'<p class="form-error" role="status" aria-live="polite"></p></form>';
function skeleton(page){
 // Reservar espacios durante la espera evita una pantalla vacía y orienta sobre la vista próxima.
 const line='<div class="skeleton sk-line"></div>', field='<div class="sk-field">'+line+'<div class="skeleton sk-input"></div></div>';
 const cards='<div class="grid">'+Array.from({length:4},()=>'<div><div class="skeleton thumb"></div><div class="card-copy">'+line+line+line+'</div></div>').join('')+'</div>';
 const title='<div class="page-heading">'+line+'<div class="skeleton title"></div></div>';
 let body;
 if(page==='detail')body='<div class="detail-layout"><div class="skeleton detail-photo"></div><div class="stack">'+title+line+line+field+field+'</div></div>';
 else if(['catalog','academic','favorites','mine','shop'].includes(page))body=title+(['catalog','academic'].includes(page)?'<div class="skeleton sk-input"></div><div class="sk-chips">'+line+line+line+'</div>':'')+(page==='catalog'?'<div class="skeleton hero"></div>':'')+'<div class="subhead">'+line+'</div>'+cards;
 else body='<div class="narrow">'+title+'<div class="stack">'+field.repeat(page==='signup'?6:page==='edit'?7:3)+'</div></div>';
 return '<div role="status" aria-label="Cargando sección"><span class="sr-only">Cargando sección…</span><div aria-hidden="true">'+body+'</div></div>';
}
// epoch identifica la navegación vigente para descartar respuestas de pantallas anteriores.
let boot, epoch=0, filter={q:'',category:'',university:'',stock:false}, timer, afterLogin='#account';
let mfaToken='', activeHash=location.hash||'#catalog';
// Los elementos y filtros actuales se conservan para solicitar la página siguiente.
let currentItems=[], currentParams;
// La caché es solo de memoria y caduca pronto: no guarda sesiones en localStorage.
let bootCache, bootExpires=0, bootPending;
function invalidateBoot(){bootCache=null;bootExpires=0;bootPending=null;}
async function loadBoot(){
 // Comparte una petición pendiente entre navegaciones simultáneas.
 if(bootCache&&Date.now()<bootExpires)return bootCache;
 if(!bootPending){
   const pending=api('bootstrap').then(async data=>{
    if(data.user){try{data.unread=(await api('notices')).some(n=>!n.seen);}catch{data.unread=false;}}
   // Si una escritura invalidó la caché mientras esperábamos, no se guarda la respuesta antigua.
   if(bootPending===pending){bootCache=data;bootExpires=Date.now()+30000;}
   return data;
  }).finally(()=>{if(bootPending===pending)bootPending=null;});
  bootPending=pending;
 }
 return bootPending;
}
// El fragmento #vista/id cambia sin descargar de nuevo todo index.html.
const route=()=>(location.hash.slice(1)||'catalog').split('/');
const go=hash=>{if(location.hash===hash) render(); else location.hash=hash;};
 let undoAction=null, detailItem=null, detailOrigin='#catalog';
const pagePositions=new Map();
 const pageFilters=new Map(),pageCounts=new Map();
 const publicationTabs=active=>'<div class="publication-tabs" aria-label="Mis publicaciones">'+[['mine','Activas'],['drafts','Borradores'],['trash','Papelera']].map(([key,title])=>'<a href="#'+key+'" '+(key===active?'aria-current="page"':'')+'>'+title+'</a>').join('')+'</div>';
 if(typeof history!=='undefined')history.scrollRestoration='manual';
 function toast(msg,undo=null){const node=document.querySelector('#message');undoAction=undo;node.innerHTML=escape(msg)+(undo?button('undo','Deshacer','','plain'):'');clearTimeout(timer);timer=setTimeout(()=>{node.textContent='';undoAction=null;},5000);}
 function show(html,sheet=false){dialog.classList.toggle('sheet',sheet);dialogBody.innerHTML=html;dialog.querySelector('.close').hidden=!!dialogBody.querySelector('[data-act="cancel"]');const title=dialogBody.querySelector('h2');if(title){title.id='dialogTitle';dialog.setAttribute('aria-labelledby',title.id);}else dialog.removeAttribute('aria-labelledby');if(!dialog.open)dialog.showModal();dialogBody.querySelector('[data-act="cancel"]')?.focus();}
 dialog.addEventListener?.('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
 let sheetTouch=0;
 dialog.addEventListener?.('touchstart',e=>{sheetTouch=e.touches[0].clientY;},{passive:true});
 dialog.addEventListener?.('touchend',e=>{if(dialog.classList.contains('sheet')&&e.changedTouches[0].clientY-sheetTouch>100&&dialog.scrollTop===0)dialog.close();},{passive:true});
function legalText(kind){
 // Responsable y correo proceden de la configuración del servidor, no de valores del APK.
 const operator=escape(boot.operator||'Operador pendiente de identificación'), contact=escape(boot.privacy_email||'Canal de consultas pendiente de configuración');
  const text=kind==='terms'?'<h2>Términos y condiciones</h2><p>Emprende U conecta emprendimientos y personas de la comunidad universitaria. El vendedor responde por la descripción, precio y disponibilidad de sus ofertas. La entrega y el pago se acuerdan directamente entre las partes.</p><p>Publica únicamente fotos que tengas derecho a compartir. Se prohíben suplantaciones, fraude, contenido ofensivo y servicios que vulneren la integridad académica. Puedes reportar una publicación desde su ficha. Administración puede ocultarla tras revisar el reporte.</p><p>Responsable: '+operator+'. Contacto: '+contact+'. Versión 1.1.</p>':
  '<h2>Política de privacidad</h2><p>Responsable: '+operator+'. Canal de consultas, correcciones y solicitudes de eliminación: '+contact+'.</p><p>Usamos nombre, correo, universidad, foto de perfil opcional y contraseña protegida para gestionar la cuenta. La foto se muestra en tu cuenta; si eres vendedor, también en el perfil público de tu emprendimiento. Las publicaciones, el nombre del emprendimiento, su universidad y las reseñas son públicos. Solo quienes inician sesión pueden consultar el WhatsApp de un vendedor.</p><p>Guardamos favoritos para generar avisos de disponibilidad. Registramos reportes para moderación e intentos de acceso temporalmente para limitar abusos. La cookie de sesión caduca a los siete días. Cerrar sesión la revoca.</p><p>Para recuperar la contraseña enviamos un enlace a tu correo mediante Gmail de Google. Guardamos únicamente el hash del token, válido por 30 minutos. Al cambiar la contraseña se eliminan los enlaces pendientes y se revocan las sesiones. En producción, los datos y las fotos se alojan en PostgreSQL del proveedor configurado por el responsable.</p><p>Al abrir WhatsApp sales del directorio y se aplican las condiciones de ese servicio. Conservamos el contenido mientras la cuenta está activa o sea necesario para resolver un reporte. Puedes solicitar acceso, corrección o supresión a través del canal indicado. Versión 1.1.</p>';
 return text+(kind==='privacy'?'<h3>Protección de cuenta y borradores</h3><p>Enviamos enlaces de verificación de correo de un solo uso, válidos durante 24 horas. Conservamos el identificador del navegador y las fechas de inicio y vencimiento de cada sesión para que puedas revisarla y cerrarla. El segundo factor de administración guarda su secreto cifrado y hashes de los códigos de recuperación.</p><p>Los borradores son privados y se conservan hasta publicarlos o eliminarlos. Las publicaciones enviadas a la papelera dejan de ser visibles y pueden restaurarse durante 7 días. Después vencen y se eliminan definitivamente al ejecutar la limpieza automática del catálogo o de la papelera.</p>':'');
}
async function api(path,method='GET',body){
 // Centraliza tiempo de espera, cookies, JSON, errores e invalidación de datos compartidos.
 if(method!=='GET')invalidateBoot(); // Una escritura puede cambiar el perfil o la configuración.
 let res;
 try{res=await fetch('/api/'+path,{method,signal:AbortSignal.timeout(60000),credentials:'same-origin',headers:method==='GET'?{}:{'Content-Type':'application/json','X-Emprende-Action':'1'},body:body===undefined?undefined:JSON.stringify(body)});}
 catch(e){throw Error(e.name==='TimeoutError'?'El servidor tarda en responder. Reintenta en unos segundos.':'Sin conexión con el servidor. Revisa tu internet y vuelve a intentarlo.');}
 const data=await res.json().catch(()=>({}));
  if(method!=='GET'||res.status===401)invalidateBoot();
  if(!res.ok){const error=new Error(data.detail||'No se pudo completar la solicitud.');error.status=res.status;error.fields=data.fields||[];error.retryAfter=Number(res.headers.get('Retry-After'))||0;throw error;}
 return data;
}
function navigation(page){
 // Las pantallas secundarias heredan el grupo principal para marcar la pestaña adecuada.
  const group={detail:detailOrigin.slice(1).split('/')[0],shop:'catalog',login:'account',signup:'account',forgot:'account',reset:'account',edit:'account',mine:'account',admin:'account',terms:'account',privacy:'account',notices:'',security:'account',trash:'account',drafts:'account',verify:'account',mfa:'account'}[page]??page;
 document.querySelector('.bell').toggleAttribute('aria-current',page==='notices');
 if(page==='notices')document.querySelector('.bell').setAttribute('aria-current','page');
 const nav=[['catalog','Explorar','home'],['academic','Académico','book'],['favorites','Favoritos','heart'],['account','Cuenta','user']];
 document.querySelector('nav').innerHTML=nav.map(([key,title,symbol])=>'<a class="navlink" href="#'+key+'" '+(group===key?'aria-current="page"':'')+'><span>'+icon(symbol)+'</span>'+title+'</a>').join('');
}
const uniOptions=()=>boot.universities.map(u=>[u.id,u.name+' · '+u.city]);
 function applyUniversityTheme(university=boot?.user?.university){
  if(!boot?.user)university=null;
 // Se normalizan tildes y mayúsculas para identificar el tema por el nombre de universidad.
 const name=boot?.universities.find(u=>String(u.id)===String(university))?.name||'';
 const normalized=name.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 document.documentElement.dataset.university=normalized.includes('llanos')?'llanos':normalized.includes('cooperativa')?'cooperativa':normalized.includes('santo tomas')?'santo-tomas':'neutral';
}
function card(item){
 // lazy aplaza imágenes fuera de pantalla y decoding async no bloquea el dibujo del documento.
   return '<a class="card" href="#detail/'+item.id+'"><div class="thumb"><img loading="lazy" decoding="async" src="'+imageURL(item.id,true)+'" alt="">'+(item.hidden||item.paused||!item.stock?'<span class="availability">'+(item.hidden?'Moderada':item.paused?'Pausada':'Agotado')+'</span>':'')+'</div><div class="card-copy"><small>'+escape(item.category)+'</small><h3>'+escape(item.title)+'</h3><div class="money">'+rate(item)+'</div></div></a>';
}
function authPage(register=false){
 // Registro e inicio de sesión comparten campos; solo registro solicita rol y aceptación legal.
 return '<div class="narrow">'+heading(register?'Crear cuenta':'Iniciar sesión','Emprende U')+form(register?'signup':'login',
 (register?input('name','Nombre o nombre del emprendimiento','text','required minlength="2" maxlength="80" autocomplete="name"')+select('role','Usaré la app como',[['comprador','Comprador'],['vendedor','Vendedor']])+select('university','Universidad',uniOptions())+'<div id="phoneField" hidden>'+input('phone','WhatsApp con indicativo, solo dígitos','tel','pattern="[1-9][0-9]{7,14}" placeholder="Ej. 573001234567"')+'</div>':'')+
  input('email','Correo electrónico','email','required maxlength="254" autocomplete="'+(register?'email':'username')+'"')+input('password','Contraseña','password',register?'required minlength="12" maxlength="128" autocomplete="new-password" placeholder="Mínimo 12 caracteres"':'required maxlength="128" autocomplete="current-password"')+(!register?link('#forgot','Olvidé mi contraseña','plain forgot-link'):'')+
 (register?'<small class="muted">Usa entre 12 y 128 caracteres. Puedes pegar una contraseña de tu gestor.</small>'+input('confirm','Confirmar contraseña','password','required minlength="12" maxlength="128" autocomplete="new-password"')+'<label class="check"><input required type="checkbox" name="accepted">Acepto los términos y la política de privacidad.</label>':'')+submit(register?'Crear cuenta':'Entrar'))+
   '<div class="auth-links">'+(register?link('#login','Ya tengo cuenta','secondary'):link('#signup','Crear una cuenta','secondary'))+'</div><div class="legal-note">Al continuar aceptas los '+button('terms','Términos y condiciones','','plain')+' y la '+button('privacy','Política de privacidad','','plain')+'.</div></div>';
}
const legalLinks=()=>'<section class="legal-links" aria-label="Información legal">'+button('terms','Términos y condiciones','','plain')+button('privacy','Política de privacidad','','plain')+'</section>';
function recoveryPage(reset){
 // El mismo contenedor representa la solicitud de correo o el cambio con token.
 return '<div class="narrow">'+back('#login','Volver a iniciar sesión')+heading(reset?'Nueva contraseña':'Recuperar contraseña')+'<p class="form-intro">'+(reset?'Elige una contraseña de al menos 12 caracteres. Al guardarla, se cerrarán tus sesiones anteriores.':'Escribe el correo de tu cuenta. Te enviaremos desde Gmail un enlace válido por 30 minutos.')+'</p>'+form(reset?'reset':'forgot',reset?input('password','Nueva contraseña','password','required minlength="12" maxlength="128" autocomplete="new-password"')+input('confirm','Confirmar contraseña','password','required minlength="12" maxlength="128" autocomplete="new-password"')+submit('Guardar nueva contraseña'):input('email','Correo de tu cuenta','email','required maxlength="254" autocomplete="email"')+submit('Enviar enlace de recuperación'))+legalLinks()+'</div>';
}
function gate(){afterLogin=location.hash||'#catalog';return heading('Accede a tu cuenta')+'<div class="stack narrow"><p>Inicia sesión para continuar.</p>'+link('#login','Iniciar sesión','primary')+link('#signup','Crear cuenta')+'</div>';}
function catalogParams(page,id){
 // URLSearchParams codifica los valores de filtros sin concatenar entradas sin escapar.
  const scoped=['catalog','academic','favorites'].includes(page);
 const params=new URLSearchParams();
 if(scoped){
  for(const [k,v] of Object.entries(filter))if(v)params.set(k,v);
  if(page==='academic')params.set('academic','true');
 }
 if(['mine','favorites'].includes(page))params.set('scope',page);
 if(page==='shop')params.set('seller',id);
 return params;
}
async function catalog(page,id,sequence,prefetched){
 // Puede reutilizar la respuesta precargada al iniciar la navegación pública.
  const scoped=['catalog','academic','favorites'].includes(page);
 const params=catalogParams(page,id);
  const [result,shop]=await Promise.all([prefetched||api('listings?'+params),page==='shop'?api('shops/'+id):null]);
  const previousCount=pagePositions.has(location.hash)?pageCounts.get(location.hash)||0:0;
  while(result.more&&result.items.length<previousCount){const next=new URLSearchParams(params);next.set('offset',result.items.length);const more=await api('listings?'+next);result.items.push(...more.items);result.more=more.more;if(!more.items.length||sequence!==epoch)break;}
 // Una consulta lenta no debe reemplazar la pantalla a la que el usuario acaba de cambiar.
 if(sequence!==epoch)return '';
 currentItems=result.items;currentParams=params;
 const items=result.items;
  const title={catalog:'Explorar',academic:'Académico',favorites:'Favoritos',mine:'Mis publicaciones',shop:shop?.name}[page];
 let html;
 if(page==='shop'){
  const initial=escape((shop.name||'E').trim().charAt(0).toUpperCase());
  html='<div class="shop-head">'+(shop.avatar?'<img class="shop-avatar" src="'+shopAvatarURL(id)+'" alt="Foto de '+escape(shop.name)+'">':'<span class="shop-avatar placeholder" aria-hidden="true">'+initial+'</span>')+'<div>'+heading(shop.name,shop.campus)+'</div></div>';
 }else html=heading(title,page==='catalog'?'Directorio universitario':'Emprende U');
  if(page==='mine')html+=publicationTabs('mine')+link('#edit','Crear publicación','primary');
 if(scoped){
    html+='<form class="filters search" data-form="search"><button type="submit" aria-label="Buscar">'+icon('search')+'</button><input name="q" type="search" maxlength="120" aria-label="Buscar publicaciones" placeholder="'+(page==='academic'?'Buscar por materia…':page==='favorites'?'Buscar en favoritos…':'Buscar en el campus…')+'" value="'+escape(filter.q)+'"><button type="button" data-act="filters" aria-label="Filtros">'+icon('filter')+'</button></form>';
  const cats=page==='academic'?boot.categories.slice(-2):boot.categories;
  html+='<div class="chips">'+['',...cats].map(c=>button('category',c||'Todo','data-value="'+escape(c)+'" aria-pressed="'+(filter.category===c)+'"','chip '+(filter.category===c?'selected':''))).join('')+'</div>';
  if(Object.values(filter).some(Boolean))html+='<div class="row"><small>'+escape([filter.q,filter.category,boot.universities.find(u=>u.id===Number(filter.university))?.name,filter.stock?'Disponibles':''].filter(Boolean).join(' · '))+'</small>'+button('clear','Limpiar filtros','','plain')+'</div>';
 }
 if(page==='catalog'&&items.length&&!Object.values(filter).some(Boolean)){
   // La oferta destacada solo aparece en la portada sin filtros.
   const top=items[0];html+='<a class="featured" href="#detail/'+top.id+'"><img src="'+imageURL(top.id,true)+'" alt=""><div><small>Lo nuevo</small><strong>'+escape(top.title)+'</strong><span>'+escape(top.shop)+'</span></div></a>';
 }
  if(page==='catalog')html+='<h2 class="subhead">Catálogo del campus</h2>';
  html+=items.length?'<div class="'+(page==='academic'?'service-list':'grid')+'" id="items">'+items.map(card).join('')+'</div>':empty(page==='favorites'?'Aún no tienes favoritos':page==='academic'?'Aún no hay tutorías o trabajos':Object.values(filter).some(Boolean)?'No encontramos resultados':'Sin publicaciones',page==='favorites'?'Guarda una publicación desde su ficha.':scoped?'Prueba con otra categoría o universidad.':'Las publicaciones aparecerán aquí.');
 if(result.more)html+=button('more','Ver más publicaciones');
 if(shop){
  html+='<h2 class="subhead">Reseñas del emprendimiento</h2>'+shop.reviews.map(r=>'<article class="listrow"><strong>'+escape(r.name)+' · '+r.stars+'/5</strong><p>'+escape(r.body)+'</p></article>').join('');
  if(!shop.reviews.length)html+=empty('Aún no hay reseñas');
  if(boot.user?.id!==Number(id))html+=button('review','Escribir reseña','data-id="'+id+'"');
 }
 return html;
}
async function detail(id){
 // Se carga el registro completo y se muestran herramientas solo al propietario.
  const i=await api('listings/'+id);detailItem=i;
 const mine=boot.user?.id===i.seller;
  const state=i.paused?'Pausada':i.stock?'Disponible':'Agotada';
  const controls=mine?button('ownerMenu','Más opciones','aria-label="Más opciones"','icon-button more-options'): '<button class="icon-button '+(i.favorite?'saved':'')+'" data-act="favorite" data-id="'+id+'" data-value="'+!i.favorite+'" aria-label="'+(i.favorite?'Quitar de favoritos':'Guardar en favoritos')+'" aria-pressed="'+!!i.favorite+'">'+icon('heart')+'</button>';
  return '<div class="detail-layout"><div class="detail-hero"><img class="detail-photo" src="'+imageURL(id)+'" alt="'+escape(i.title)+'"><a class="icon-button detail-back" href="'+escape(detailOrigin)+'" aria-label="Volver a la lista">'+icon('back')+'</a>'+controls+'</div><div class="detail-info stack"><small class="eyebrow">'+escape(i.category)+'</small><h1>'+escape(i.title)+'</h1><p class="price">'+rate(i)+'</p>'+
   (mine?button('ownerState',state+' ⌄','','status-chip '+(i.paused?'warning':i.stock?'success':''))+'<p class="muted">'+(i.paused?'Oculta para los compradores.':i.stock?'Visible para todos los estudiantes.':'Visible con la etiqueta Agotado.')+'</p>':'<div class="tags">'+[i.stock?'Disponible':'Agotado',i.mode,i.unit?'Tarifa por '+i.unit:'',i.subject].filter(Boolean).map(t=>'<span class="tag">'+escape(t)+'</span>').join('')+'</div>')+
   (i.hidden?'<p class="banner">Oculta por moderación.</p>':'')+'<p class="description">'+escape(i.description)+'</p>'+
   (mine?link('#edit/'+id,'Editar publicación','primary'):'<a class="seller-row" href="#shop/'+i.seller+'">'+icon('user')+'<span><strong>'+escape(i.shop)+'</strong><small>'+escape(i.campus)+'</small></span>'+icon('arrow')+'</a>'+button('contact',i.stock?'Escribir por WhatsApp':'Preguntar por disponibilidad','data-id="'+id+'"'+(i.paused||i.hidden?' disabled':''),i.stock?'primary':'secondary')+button('report','Reportar publicación','data-id="'+id+'"','plain report-link'))+'</div></div>';
}
function offerForm(i={}){
 // Un objeto vacío crea una oferta; un registro existente rellena el formulario de edición.
 const academic=boot.categories.slice(-2).includes(i.category);
 return back('#mine','Mis publicaciones')+heading(i.id?'Editar publicación':'Crear publicación')+form('offer',
 input('title','Nombre de la publicación','text','required minlength="2" maxlength="100"',i.title)+area('description','Descripción',i.description,5,1200)+
 select('category','Categoría',boot.categories.map(c=>[c,c]),i.category)+input('price','Precio o tarifa en COP','number','required min="0" max="999999999" step="1"',i.price)+
 '<div id="academicFields" class="stack" '+(academic?'':'hidden')+'>'+input('subject','Materia','text','maxlength="100"',i.subject)+select('mode','Modalidad',['Virtual','Presencial','Mixta'].map(x=>[x,x]),i.mode)+select('unit','Tarifa por',['hora','sesión','servicio'].map(x=>[x,x]),i.unit)+'</div>'+
 input('photo',i.id?'Cambiar foto (opcional)':'Foto','file','accept="image/jpeg,image/png,image/webp" '+(i.id||i.photo?'':'required'))+(i.photo?'<small class="muted">La foto del borrador está guardada. Puedes sustituirla.</small>':'')+check('stock','Disponible',i.stock??true)+'<div class="row">'+submit('Guardar publicación')+button('saveDraft','Guardar borrador')+'</div><small class="muted">Los borradores son privados y se guardan en tu cuenta.</small>',i.id);
}
async function account(){
 // Visitantes ven el acceso; usuarios autenticados ven perfil y acciones según su rol.
 if(!boot.user)return authPage();
 const u=boot.user;
 const campus=boot.universities.find(v=>v.id===u.university)?.name||'Universidad';
 const role=({comprador:'Comprador',vendedor:'Vendedor',admin:'Administrador'})[u.role]||u.role;
 const initial=escape((u.name||'U').trim().charAt(0).toUpperCase());
 const avatar=u.avatar?'<img src="/api/profile/avatar" alt="Foto de perfil de '+escape(u.name)+'">':'<span class="profile-initial" aria-hidden="true">'+initial+'</span>';
  const menuRow=(href,title,copy,symbol='user')=>'<a class="menu-row" href="'+href+'">'+icon(symbol)+'<span><strong>'+escape(title)+'</strong><small>'+escape(copy)+'</small></span>'+icon('arrow')+'</a>';
  return '<section class="profile-hero"><button class="profile-avatar" data-act="editAvatar" aria-label="Editar foto de perfil">'+avatar+'<span class="edit-badge">'+icon('plus')+'</span></button><div class="profile-copy"><h1>'+escape(u.name)+'</h1><p>'+escape(u.email)+'</p><p class="profile-campus">'+escape(campus)+'</p><small>'+escape(role)+'</small></div></section>'+
   (!u.email_verified?'<div class="banner"><span>Verifica tu correo para publicar y escribir reseñas.</span>'+link('#security','Verificar','plain')+'</div>':'')+
   (u.role==='vendedor'?'<div class="account-create">'+link('#edit','Crear publicación','primary')+'</div><div class="list-group">'+menuRow('#mine','Mis publicaciones','Activas · Borradores · Papelera','bag')+'</div>':'')+
   '<h2 class="section-label">Ajustes</h2><div class="list-group">'+menuRow('#security','Seguridad','Correo y sesiones activas')+(u.role==='admin'?menuRow('#admin','Administración','Revisa reportes'):'')+legalLinks()+'</div>'+button('logout','Cerrar sesión','','plain danger-text logout-link');
}
const dateLabel=seconds=>new Date(seconds*1000).toLocaleString('es-CO');
 function deviceLabel(agent=''){
  const os=agent.match(/Android\s+[\d.]+/)?.[0]||(/iPhone|iPad/.test(agent)?'iOS':/Windows/.test(agent)?'Windows':/Macintosh/.test(agent)?'macOS':/Linux/.test(agent)?'Linux':'Dispositivo');
  const browser=/Edg/.test(agent)?'Edge':/Firefox/.test(agent)?'Firefox':/Chrome/.test(agent)?'Chrome':/Safari/.test(agent)?'Safari':'Navegador';
  return os+' · '+browser;
 }
async function securityPage(){
 const sessions=await api('sessions'),u=boot.user;
  let html=back('#account','Mi cuenta')+heading('Seguridad')+'<section class="list-group"><div class="menu-row"><span><strong>Correo electrónico</strong><small>'+escape(u.email)+'</small></span><span class="tag '+(u.email_verified?'success':'warning')+'">'+(u.email_verified?'Verificado':'Pendiente')+'</span></div>'+(!u.email_verified?button('resendVerification','Enviar enlace de verificación','','plain'):'')+'</section>';
 if(u.role==='admin')html+='<section class="panel"><h2>Segundo factor de administrador</h2>'+(u.mfa_enabled?'<p>Activo. Usa tu app autenticadora o un código de recuperación al iniciar sesión.</p>':'<p>Actívalo para acceder a administración. Necesitas una app autenticadora como Aegis, Google Authenticator o Microsoft Authenticator.</p>'+form('mfaSetup',input('password','Contraseña actual','password','required autocomplete="current-password" maxlength="128"')+submit('Configurar segundo factor')))+'</section>';
  html+='<h2 class="subhead">Sesiones activas</h2><div class="list-group">'+sessions.map(s=>'<article class="menu-row"><span><strong>'+(s.current?'Este dispositivo':'Otro dispositivo')+'</strong><small>'+escape(deviceLabel(s.agent))+'</small><small>Vence '+escape(dateLabel(s.expires))+'</small></span>'+(s.current?'<span class="tag success">Activa</span>':button('revokeSession','Cerrar','data-id="'+escape(s.id)+'" data-current="false"','plain danger-text'))+'</article>').join('')+'</div><details class="technical"><summary>Ver detalles técnicos</summary>'+sessions.map(s=>'<p class="device-agent">'+escape(s.agent)+'</p>').join('')+'</details>'+button('logoutAll','Cerrar sesión en todos los dispositivos','','danger-outline');
 return html;
}
async function trashPage(){
 const rows=await api('trash');
  return back('#account','Mi cuenta')+heading('Mis publicaciones')+publicationTabs('trash')+'<h2 class="subhead">Papelera</h2><p>Las publicaciones se pueden restaurar durante 7 días. Conservan sus favoritos y su estado de moderación.</p>'+(rows.length?rows.map(r=>'<article class="listrow"><strong>'+escape(r.title)+'</strong><p>Disponible hasta '+escape(dateLabel(r.expires))+'</p>'+button('restore','Restaurar publicación','data-id="'+r.id+'"')+'</article>').join(''):empty('La papelera está vacía'));
}
async function draftsPage(){
 const rows=await api('drafts');
  return back('#account','Mi cuenta')+heading('Mis publicaciones')+publicationTabs('drafts')+'<h2 class="subhead">Borradores privados</h2>'+(rows.length?rows.map(r=>'<article class="listrow"><strong>'+escape(r.title||'Sin título')+'</strong><p>Guardado: '+escape(dateLabel(r.updated))+'</p><div class="row">'+link('#edit'+(r.slot==='new'?'':'/'+r.slot),'Continuar')+button('deleteDraft','Eliminar borrador','data-slot="'+escape(r.slot)+'"','danger-outline')+'</div></article>').join(''):empty('No hay borradores','Puedes guardar uno desde el formulario de publicación.'));
}
async function admin(){
 // El servidor vuelve a exigir rol administrador aunque se conozca esta ruta de interfaz.
 const reports=await api('admin');
 return heading('Administración')+'<h2 class="subhead">Reportes pendientes</h2>'+(reports.length?reports.map(r=>'<article class="listrow">'+link('#detail/'+r.listing,r.title,'textlink')+'<p>'+escape(r.reason)+'</p><div class="row">'+['ocultar','descartar'].map(d=>button('decision',d==='ocultar'?'Ocultar publicación':'Descartar reporte','data-id="'+r.id+'" data-value="'+d+'"')).join('')+'</div></article>').join(''):empty('No hay reportes pendientes'))+'<h2 class="subhead">Agregar universidad</h2>'+form('university',input('name','Nombre','text','required minlength="3" maxlength="100"')+input('city','Ciudad','text','required minlength="2" maxlength="80"')+submit('Agregar universidad'));
}
async function render(){
 // Cada render toma un número de secuencia y anuncia aria-busy a las ayudas de accesibilidad.
 const sequence=++epoch;
 const [page,rawId]=route(), id=Number(rawId)||0;
 if(dialog.open)dialog.close();
  main.innerHTML=skeleton(page);main.setAttribute('aria-busy','true');
 window.scrollTo(0,0);navigation(page);
  try{
    // Catálogo público y bootstrap son independientes y pueden viajar en paralelo.
    const preload=['catalog','academic'].includes(page)?api('listings?'+catalogParams(page,id)):null;
    const [bootstrap,catalogData]=await Promise.all([loadBoot(),preload]);
    if(epoch!==sequence)return;
    // Solo la navegación vigente puede sustituir el estado global de sesión.
    boot=bootstrap;
    document.querySelector('.bell').innerHTML=icon('bell')+(boot.unread?'<span class="notice-dot" aria-hidden="true"></span>':'');
    document.querySelector('.bell').setAttribute('aria-label',boot.unread?'Avisos, tienes avisos sin leer':'Avisos');
   applyUniversityTheme();
   let html,draft;
   if(!boot.user&&['favorites','mine','edit','admin','notices','security','trash','drafts'].includes(page))html=gate();
   else if(['mine','edit','trash','drafts'].includes(page)&&boot.user?.role!=='vendedor')html=empty('Esta sección es para vendedores.');
  else if(page==='admin'&&boot.user?.role!=='admin')html=empty('Acceso restringido.');
   else if(['catalog','academic','favorites','shop','mine'].includes(page))html=await catalog(page,id,sequence,catalogData);
  else if(page==='detail')html=await detail(id);
  else if(page==='account')html=await account();
   else if(['login','signup'].includes(page))html=authPage(page==='signup');
   else if(['forgot','reset'].includes(page))html=recoveryPage(page==='reset');
   else if(page==='edit'){
    const [original,saved]=await Promise.all([id?api('listings/'+id):{},api('drafts/'+(id||'new'))]);
    draft=saved;html=(draft?'<p class="panel">Recuperamos tu borrador privado. Revisa los datos antes de publicar.</p>':'')+offerForm({...original,...draft,id});
   }
   else if(page==='security')html=await securityPage();
   else if(page==='trash')html=await trashPage();
   else if(page==='drafts')html=await draftsPage();
   else if(page==='verify')html='<div class="narrow">'+heading('Verificar correo')+'<p>Confirma el correo asociado al enlace recibido.</p>'+form('verify',submit('Confirmar mi correo'))+'</div>';
   else if(page==='mfa')html=mfaToken?'<div class="narrow">'+heading('Verificación en dos pasos')+'<p>Escribe el código de tu app autenticadora o uno de tus códigos de recuperación.</p>'+form('mfaLogin',input('code','Código','text','required minlength="6" maxlength="40" autocomplete="one-time-code" autocapitalize="off" spellcheck="false"')+submit('Verificar e iniciar sesión'))+link('#login','Volver al inicio de sesión')+'</div>':gate();
  else if(page==='admin')html=await admin();
  else if(page==='notices'){
   const notices=await api('notices');
    html=heading('Avisos')+(notices.length?'<div class="list-group">'+notices.map(n=>'<a class="menu-row" href="#detail/'+n.listing+'">'+icon('bell')+'<span><strong>'+escape(n.title)+'</strong><small>Volvió a estar disponible.</small><small>'+escape(new Date(n.created.replace(' ','T')+'Z').toLocaleDateString('es-CO',{day:'numeric',month:'short'}))+'</small></span><span class="tag '+(n.seen?'':'success')+'">'+(n.seen?'Leído':'Nuevo')+'</span></a>').join('')+'</div>'+button('read','Marcar como leídos','','plain'):empty('Aún no hay avisos','Guarda una publicación en favoritos para recibir aquí sus avisos de reposición.'));
  }else html=empty('Página no disponible');
   if(sequence!==epoch)return;
    // Insertamos la vista terminada de una vez y llevamos el foco al contenido principal.
   main.innerHTML='<div class="enter">'+html+'</div>';
   if(page==='signup')applyUniversityTheme(main.querySelector('[name="university"]').value);
   main.querySelectorAll('#phoneField input').forEach(el=>el.disabled=true);
    if(page==='edit'&&main.querySelector('[data-form="offer"]')){
     main.querySelector('[name="subject"]').required=!main.querySelector('#academicFields').hidden;
     main.querySelector('[data-form="offer"]').draftPhoto=draft?.photo||'';
    }
   main.focus({preventScroll:true});
   if(['catalog','academic','favorites','mine','shop'].includes(page))window.scrollTo(0,pagePositions.get(location.hash||'#catalog')||0);
  }catch(e){if(sequence===epoch)main.innerHTML=empty('No pudimos abrir esta sección',e.message)+button('retry','Reintentar')+back();}
  finally{if(sequence===epoch)main.removeAttribute('aria-busy');}
}
function needsLogin(){
 // Guarda el destino para retomar la acción de navegación tras iniciar sesión.
 if(boot.user)return false;
 afterLogin=location.hash||'#catalog';go('#login');return true;
}
async function busy(node,work){
 // Evita dobles envíos y garantiza retirar el indicador incluso cuando falla la petición.
 const owner=node.closest('form');
 if(node.disabled||owner?.dataset.sending)return;
 if(owner)owner.dataset.sending='true';
 const locked=owner?[...owner.querySelectorAll('input,select,textarea,button')].filter(el=>el!==node&&!el.disabled):[];
 locked.forEach(el=>el.disabled=true);
  node.disabled=true;node.setAttribute('aria-busy','true');
  const feedback=node.closest('form')?.querySelector('.form-error');
  const login=node.closest('form')?.dataset.form==='login';
  if(feedback){feedback.classList.remove('success');feedback.classList.toggle('pending',!login);feedback.textContent=login?'':'Procesando… Espera un momento.';}
 const status=document.createElement('span');status.className='spinner';status.setAttribute('aria-label','En curso');node.prepend(status);
 try{await work();}
 catch(e){
  const error=owner?.querySelector('.form-error');
  if(error){
   error.textContent=e.message;
   const fields=owner.dataset.form==='login'&&e.status===401?['email','password']:e.fields||[];
   fields.forEach(name=>{const el=owner.elements.namedItem(name);if(el)fieldError(el,e.status===401?'Revisa el correo y la contraseña.':'Revisa este dato.');});
   if(e.retryAfter){owner.dataset.retryAt=Date.now()+e.retryAfter*1000;error.textContent+=' Puedes reintentar a las '+new Date(Number(owner.dataset.retryAt)).toLocaleTimeString('es-CO')+'.';}
  }else toast(e.message);
 }
  finally{if(owner)delete owner.dataset.sending;locked.forEach(el=>el.disabled=false);node.disabled=false;node.removeAttribute('aria-busy');status.remove();feedback?.classList.remove('pending');if(feedback?.textContent==='Procesando… Espera un momento.'){feedback.textContent='Listo.';feedback.classList.add('success');}}
}
let fieldNumber=0;
function fieldNote(el){
 const label=el.closest('label');if(!label)return null;
 let note=label.querySelector('.field-note');
  if(!note){note=document.createElement('small');note.className='field-note';note.setAttribute('role','alert');note.id='field-note-'+(++fieldNumber);label.append(note);el.setAttribute('aria-describedby',note.id);}
 return note;
}
function fieldError(el,message){
 el.classList.remove('valid');el.classList.add('invalid');el.setAttribute('aria-invalid','true');
 const note=fieldNote(el);if(note){note.classList.remove('success');note.textContent=message;}
}
function clearField(el){
 if(!el.matches('input,select,textarea'))return;
 el.setCustomValidity('');el.classList.remove('valid','invalid');el.removeAttribute('aria-invalid');
 const note=el.closest('label')?.querySelector('.field-note');if(note)note.textContent='';
}
function validateField(el){
 // La validación visual complementa la de Pydantic; no la reemplaza como control del servidor.
 if(!el.matches('input,select,textarea')||el.disabled||el.closest('[hidden]'))return true;
 el.setCustomValidity('');
  if(el.name==='confirm')el.setCustomValidity(el.value===el.form.elements.password.value?'':'Las contraseñas no coinciden.');
  else if(el.name==='email')el.setCustomValidity(!el.value||/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value.trim())?'':'Escribe un correo válido, por ejemplo nombre@gmail.com.');
 // Cada nota obtiene un id para asociarla al campo con aria-describedby.
 const note=fieldNote(el);if(!note)return true;
 if(el.value&&el.minLength>0&&el.value.length<el.minLength&&!el.validity.customError)el.setCustomValidity('Escribe al menos '+el.minLength+' caracteres.');
 const valid=el.checkValidity(), filled=el.type==='checkbox'?el.checked:!!el.value;
 el.classList.remove('valid');el.classList.toggle('invalid',!valid);
 el.setAttribute('aria-invalid',String(!valid));
 const v=el.validity;
 let message='Revisa este dato.';
  if(v.valueMissing)message=el.form?.dataset.form==='login'?(el.name==='email'?'Escribe tu correo.':'Escribe tu contraseña.'):el.type==='checkbox'?'Acepta esta opción para continuar.':'Completa este campo.';
 else if(v.typeMismatch)message='Escribe un correo válido, por ejemplo nombre@gmail.com.';
 else if(v.tooShort)message='Escribe al menos '+el.minLength+' caracteres.';
 else if(v.tooLong)message='Usa como máximo '+el.maxLength+' caracteres.';
 else if(v.patternMismatch)message=el.name==='phone'?'Incluye el indicativo y entre 8 y 15 dígitos, sin espacios.':'Revisa el formato de este dato.';
 else if(v.rangeUnderflow||v.rangeOverflow)message='El valor debe estar entre '+el.min+' y '+el.max+'.';
 else if(v.stepMismatch)message='Escribe un número entero.';
 else if(v.customError)message=el.validationMessage;
 note.textContent=valid?'':message;
 note.classList.remove('success');
 return valid;
}
// Delegación de eventos: estos escuchadores sirven también para formularios creados al navegar.
 document.addEventListener('keydown',event=>{
  if(!event.target.matches('[role="radio"]')||!['ArrowDown','ArrowUp','ArrowRight','ArrowLeft','Home','End'].includes(event.key))return;
  event.preventDefault();
  const radios=[...event.target.closest('[role="radiogroup"]').querySelectorAll('[role="radio"]')],index=radios.indexOf(event.target);
  const next=event.key==='Home'?0:event.key==='End'?radios.length-1:(index+(['ArrowDown','ArrowRight'].includes(event.key)?1:-1)+radios.length)%radios.length;
  radios[next].focus();
 });
// Escribir nunca muestra errores nuevos: se evalúan únicamente al enviar.
document.addEventListener('input',e=>{
 const f=e.target.closest('.form');if(!f)return;
 clearField(e.target);
 if(['email','password','confirm'].includes(e.target.name))['email','password','confirm'].forEach(name=>{const field=f.elements.namedItem(name);if(field)clearField(field);});
 if(['offer','avatar'].includes(f.dataset.form)){f.dataset.dirty='true';delete f.requestId;}
 const message=f.querySelector('.form-error');if(message&&!f.dataset.sending){message.textContent='';message.classList.remove('success');}
});
document.addEventListener('change',event=>{
  // Los cambios de rol, categoría y foto actualizan solo los controles que dependen de ellos.
  const f=event.target.form;if(!f)return;
  clearField(event.target);
  if(['offer','avatar'].includes(f.dataset.form)){f.dataset.dirty='true';delete f.requestId;}
  if(event.target.name==='university'&&f.dataset.form==='signup')applyUniversityTheme(event.target.value);
 if(event.target.name==='role'){
  const seller=f.elements.namedItem('role').value==='vendedor';
  f.querySelector('#phoneField').hidden=!seller;const phone=f.elements.namedItem('phone');phone.required=seller;phone.disabled=!seller;
 }
 if(event.target.name==='category'&&f.dataset.form==='offer'){
  const academic=boot.categories.slice(-2).includes(f.category.value);
  f.querySelector('#academicFields').hidden=!academic;f.subject.required=academic;
 }
 if(event.target.name==='photo'&&f.dataset.form==='avatar'){
  const file=event.target.files?.[0];
  const text=f.querySelector('.avatar-picker-text');
  if(text)text.textContent=file?'Listo: '+file.name:'Elegir una foto';
  if(file){
    const box=dialogBody.querySelector('.avatar-preview');
   if(box){
     const url=URL.createObjectURL(file),img=new Image();
     // La URL temporal de vista previa se libera en cuanto se termina de decodificar.
    img.alt='Vista previa de la foto de perfil';
    img.onload=()=>URL.revokeObjectURL(url);
    img.src=url;box.replaceChildren(img);
   }
  }
 }
});
async function encodePhoto(file,max=1280){
 // Reduce la foto en el dispositivo para no enviar el archivo original de varios megapíxeles.
 if(!file?.size)return '';
 if(file.size>16*1024*1024)throw Error('Selecciona una foto de hasta 16 MB.');
 const url=URL.createObjectURL(file);
 try{
  const img=new Image();img.src=url;await img.decode();
  const scale=Math.min(1,max/Math.max(img.width,img.height));
  // Math.min(1, ...) reduce imágenes grandes, sin ampliar las pequeñas.
  const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(img.width*scale));canvas.height=Math.max(1,Math.round(img.height*scale));
  const ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);
  return canvas.toDataURL('image/jpeg',.83).split(',')[1];
 }catch{throw Error('No se pudo leer la foto. Elige una imagen JPG, PNG o WebP.');}
  finally{URL.revokeObjectURL(url);} // Libera la referencia temporal incluso ante errores.
}
document.addEventListener('submit',event=>{
 // data-form identifica qué operación representa cada formulario sin registrar listeners nuevos.
 const f=event.target;if(!f.dataset.form)return;
  event.preventDefault();
  if(f.dataset.sending)return;
  if(Number(f.dataset.retryAt)>Date.now()){f.querySelector('.form-error').textContent='Espera '+Math.ceil((Number(f.dataset.retryAt)-Date.now())/1000)+' segundos antes de reintentar.';return;}
  if(f.classList.contains('form')){
   const fields=[...f.querySelectorAll('input,select,textarea')];
   const valid=fields.map(validateField).every(Boolean);
    if(!valid){f.querySelector('.form-error').textContent=f.dataset.form==='login'?'':'Revisa los campos señalados antes de continuar.';fields.find(el=>el.getAttribute('aria-invalid')==='true')?.focus();return;}
  }
  const d=Object.fromEntries(new FormData(f)),kind=f.dataset.form,id=Number(f.dataset.id);
  // FormData produce texto: números y casillas se convierten antes de enviar el JSON.
 busy(event.submitter||f.querySelector('button'),async()=>{
    if(kind==='search'){pagePositions.delete(activeHash);filter.q=d.q;return render();}
    if(kind==='filters'){pagePositions.delete(activeHash);filter.university=d.university;filter.stock=!!d.stock;return render();}
   if(kind==='forgot'){
    const result=await api('password/forgot','POST',d);
    f.querySelector('.form-error').textContent=result.message;f.querySelector('.form-error').classList.add('success');return;
   }
    if(kind==='reset'){
    await api('password/reset','POST',{password:d.password,token:route()[1]||''});
    history.replaceState(null,'','#login');activeHash='#login';toast('Contraseña actualizada. Ya puedes iniciar sesión.');return render();
    }
    if(kind==='verify'){
     await api('email/verify','POST',{token:route()[1]||''});
     history.replaceState(null,'','#account');activeHash='#account';toast('Correo verificado.');return render();
    }
    if(kind==='mfaLogin'){
     await api('mfa/login','POST',{token:mfaToken,code:d.code});mfaToken='';toast('Sesión iniciada.');const dest=afterLogin;afterLogin='#account';return go(dest);
    }
    if(kind==='mfaSetup'){
     const setup=await api('mfa/setup','POST',d);f.reset();
     return show('<h2>Configurar app autenticadora</h2><p>Añade una cuenta con esta clave, tipo TOTP, 6 dígitos y periodo de 30 segundos. No compartas la clave.</p><code class="secret-key">'+escape(setup.secret)+'</code>'+form('mfaEnable',input('code','Código de la app','text','required pattern="[0-9]{6}" inputmode="numeric" autocomplete="one-time-code" maxlength="6"')+submit('Activar segundo factor')));
    }
    if(kind==='mfaEnable'){
     const result=await api('mfa/enable','POST',d);
     await render();
     return show('<h2>Guarda tus códigos de recuperación</h2><p>Se muestran una sola vez. Guarda estos códigos en tu gestor de contraseñas. Cada uno reemplaza un código de la app una sola vez.</p><pre class="recovery-codes">'+result.recovery_codes.map(escape).join('\n')+'</pre><p>Segundo factor activado.</p>');
    }
   if(kind==='login'||kind==='signup'){
    // El servidor crea la cookie; JavaScript solo decide la pantalla de destino.
   if(kind==='signup'){d.university=Number(d.university);d.accepted=!!d.accepted;d.phone=d.phone||'';}
    const result=await api(kind,'POST',d);
    if(result.mfa_required){mfaToken=result.token;f.reset();return go('#mfa');}
    toast(kind==='signup'?'Cuenta creada. Revisa tu correo para verificarla.':'Sesión iniciada.');const dest=kind==='signup'?'#security':afterLogin;afterLogin='#account';return go(dest);
  }
  if(kind==='avatar'){
   if(!(d.photo instanceof File)||!d.photo.size)throw Error('Selecciona una foto de perfil antes de guardar.');
   const photo=await encodePhoto(d.photo,512);
   await api('profile/avatar','PUT',{photo});delete f.dataset.dirty;toast('Foto de perfil actualizada.');return render();
  }
   if(kind==='offer'){
    // En edición, la ausencia de una foto nueva se envía como cadena vacía para conservarla.
   d.price=Number(d.price);d.stock=!!d.stock;d.photo=await encodePhoto(d.photo)||f.draftPhoto||'';
   if(!id){f.requestId=f.requestId||Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('');d.request_id=f.requestId;}
   if(!boot.categories.slice(-2).includes(d.category)){d.mode=d.unit=d.subject='';}
   const saved=await api('listings'+(id?'/'+id:''),id?'PUT':'POST',d);
   delete f.dataset.dirty;toast('Publicación guardada.');return go('#detail/'+saved.id);
  }
  if(kind==='report'){await api('listings/'+id+'/report','POST',d);dialog.close();return toast('Reporte enviado a moderación.');}
  if(kind==='review'){d.stars=Number(d.stars);await api('shops/'+id+'/review','PUT',d);toast('Reseña guardada.');return render();}
  if(kind==='university'){await api('admin/universities','POST',d);toast('Universidad agregada.');return render();}
 });
});
document.addEventListener('click',event=>{
 // data-act centraliza las acciones de botones y los identificadores del recurso afectado.
  const b=event.target.closest('button');if(!b||b.disabled)return;
 if(b.classList.contains('close'))return dialog.close();
 const {act,id,value}=b.dataset;if(!act)return;
  if(act==='cancel')return dialog.close();
  if(act==='editAvatar')return show('<h2>Editar foto</h2><div class="avatar-preview"></div>'+form('avatar','<label class="avatar-picker"><span class="avatar-picker-text">Elegir una foto</span><input name="photo" type="file" accept="image/jpeg,image/png,image/webp" required></label><small class="muted">JPG, PNG o WebP. Se recorta en cuadrado.</small>'+submit('Guardar foto')+(boot.user.avatar?button('removeAvatar','Quitar foto','','plain danger-text'):'')),true);
  if(act==='ownerMenu'&&detailItem?.seller===boot.user?.id)return show('<h2>Más opciones</h2>'+button('ownerState','Cambiar estado','','sheet-option')+button('delete','Eliminar publicación','data-id="'+detailItem.id+'" data-title="'+escape(detailItem.title)+'"','sheet-option danger-text'),true);
  if(act==='ownerState'&&detailItem?.seller===boot.user?.id){
   const current=detailItem.paused?'paused':detailItem.stock?'available':'sold';
   return show('<h2>Estado de la publicación</h2><div role="radiogroup" aria-label="Estado">'+[['available','Disponible','Visible para todos'],['paused','Pausada','Oculta para los compradores; puedes reactivarla'],['sold','Agotada','Visible con la etiqueta Agotado']].map(([key,title,copy])=>'<button class="sheet-option" role="radio" aria-checked="'+(key===current)+'" data-act="setState" data-value="'+key+'"><span><strong>'+title+'</strong><small>'+copy+'</small></span><span class="radio-mark" aria-hidden="true"></span></button>').join('')+'</div>',true);
  }
 if(act==='passwordToggle'){
  const field=b.parentElement.querySelector('input');const visible=field.type==='password';
   field.type=visible?'text':'password';b.setAttribute('aria-pressed',String(visible));b.setAttribute('aria-label',(visible?'Ocultar':'Mostrar')+' contraseña');return;
 }
 if(act==='leavePage'){
  main.querySelectorAll('[data-dirty]').forEach(f=>delete f.dataset.dirty);
  dialog.close();return go(b.dataset.hash);
 }
 if(['contact','favorite','report','review'].includes(act)&&needsLogin())return;
 const base='listings/'+Number(id);
 if(act==='terms'||act==='privacy')return show('<div class="reading">'+legalText(act)+'</div>');
 if(act==='filters')return show('<h2 class="subhead">Filtrar publicaciones</h2>'+form('filters',select('university','Universidad',[['','Todas las universidades'],...uniOptions()],filter.university)+check('stock','Solo disponibles',filter.stock)+submit('Aplicar filtros')));
  if(act==='report')return show('<h2 class="subhead">Reportar publicación</h2>'+form('report',area('reason','Motivo del reporte')+'<div class="row">'+button('cancel','Cancelar')+submit('Enviar reporte')+'</div>',id));
 if(act==='review')return show('<h2 class="subhead">Tu reseña</h2>'+form('review',select('stars','Calificación',[5,4,3,2,1].map(n=>[n,n+' / 5']))+area('body','Cuéntanos tu experiencia','',3)+submit('Guardar reseña'),id));
  if(act==='delete')return show('<h2>¿Eliminar «'+escape(b.dataset.title)+'»?</h2><p>Pasará a la papelera. Podrás restaurarla durante 7 días; después se eliminará definitivamente junto con sus favoritos, avisos y reportes.</p><div class="row">'+button('cancel','Cancelar')+button('confirmDelete','Eliminar publicación','data-id="'+id+'"','danger')+'</div>');
 if(act==='decision'&&value==='ocultar')return show('<h2>¿Ocultar la publicación?</h2><p>Dejará de aparecer en el directorio.</p><div class="row">'+button('cancel','Cancelar')+button('moderate','Ocultar publicación','data-id="'+id+'" data-value="ocultar"','primary')+'</div>');
  if(act==='logout'&&!main.querySelector('form[data-dirty]'))return busy(b,async()=>{await api('logout','POST');afterLogin='#account';mfaToken='';toast('Sesión cerrada.');go('#catalog');});
  if(act==='logout'||act==='logoutAll')return show('<h2>¿Cerrar sesión'+(act==='logoutAll'?' en todos los dispositivos':'')+'?</h2><p>'+(act==='logoutAll'?'Se cerrará tu sesión en todos los dispositivos, incluido este.':'Se perderán los cambios que todavía no hayas guardado.')+'</p><div class="row">'+button('cancel','Cancelar')+button(act==='logoutAll'?'confirmLogoutAll':'confirmLogout','Cerrar sesión','','danger')+'</div>');
 if(act==='removeAvatar')return show('<h2>¿Quitar tu foto de perfil?</h2><div class="row">'+button('cancel','Cancelar')+button('confirmRemoveAvatar','Quitar foto','','danger')+'</div>');
 if(act==='revokeSession')return show('<h2>¿Cerrar esta sesión?</h2><p>Ese dispositivo tendrá que iniciar sesión de nuevo.</p><div class="row">'+button('cancel','Cancelar')+button('confirmRevoke','Cerrar sesión','data-id="'+escape(id)+'" data-current="'+b.dataset.current+'"','danger')+'</div>');
 if(act==='deleteDraft')return show('<h2>¿Eliminar este borrador?</h2><p>El borrador se eliminará definitivamente. La publicación existente, si la hay, seguirá disponible.</p><div class="row">'+button('cancel','Cancelar')+button('confirmDeleteDraft','Eliminar borrador','data-slot="'+escape(b.dataset.slot)+'"','danger')+'</div>');
 if(act==='saveDraft'){
  const f=b.closest('form');const data=Object.fromEntries(new FormData(f));
  return busy(b,async()=>{
   data.stock=!!data.stock;data.photo=await encodePhoto(data.photo)||f.draftPhoto||'';
   await api('drafts/'+(Number(f.dataset.id)||'new'),'PUT',data);
   f.draftPhoto=data.photo;delete f.dataset.dirty;toast('Borrador guardado en tu cuenta.');
  });
 }
  busy(b,async()=>{
   if(act==='undo'&&undoAction){const undo=undoAction;undoAction=null;await undo();return;}
   if(act==='setState'&&detailItem?.seller===boot.user?.id){
    const item={...detailItem}, old={stock:!!item.stock,paused:!!item.paused};
    const next=value==='paused'?{...old,paused:true}:{stock:value==='available',paused:false};
    await updateState(item.id,old,next);await render();
    toast('Estado actualizado',async()=>{const latest=await api('listings/'+item.id);await updateState(item.id,latest,old);await render();toast('Estado anterior restaurado.');});return;
   }
  if(act==='retry')return render();
   if(act==='more'){
    // El offset es el total ya cargado; los nuevos elementos se agregan sin rehacer el catálogo.
   const params=new URLSearchParams(currentParams);params.set('offset',currentItems.length);
   const result=await api('listings?'+params);
    if(!b.isConnected)return;
    // Si el usuario ya navegó, el botón desconectado impide insertar resultados en otra vista.
   currentItems.push(...result.items);document.querySelector('#items').insertAdjacentHTML('beforeend',result.items.map(card).join(''));if(!result.more)b.remove();return;
  }
   if(act==='clear'){pagePositions.delete(activeHash);filter={q:'',category:'',university:'',stock:false};return render();}
   if(act==='category'){pagePositions.delete(activeHash);filter.category=value;return render();}
  if(act==='contact'){const d=await api(base+'/contact');location.assign(d.url);return;}
  if(act==='favorite'){await api(base+'/favorite','PUT',{value:value==='true'});toast(value==='true'?'Guardado en favoritos.':'Favorito eliminado.');return render();}
   if(act==='stock'||act==='paused'){await api(base,'PATCH',{field:act,value:value==='true'});toast('Estado de la publicación actualizado.');return render();}
   if(act==='confirmDelete'){await api(base,'DELETE');dialog.close();toast('Publicación movida a la papelera',async()=>{await api('trash/'+Number(id)+'/restore','POST');go('#detail/'+Number(id));toast('Publicación restaurada.');});return go('#catalog');}
  if(act==='decision'||act==='moderate'){await api('admin/reports/'+id,'PUT',{decision:value});return render();}
  if(act==='read'){await api('notices/read','POST');return render();}
  if(act==='confirmRemoveAvatar'){await api('profile/avatar','DELETE');toast('Foto de perfil eliminada.');return render();}
  if(act==='confirmLogout'||act==='confirmLogoutAll'){await api(act==='confirmLogoutAll'?'sessions/revoke-all':'logout','POST');main.querySelectorAll('[data-dirty]').forEach(f=>delete f.dataset.dirty);afterLogin='#account';mfaToken='';toast('Sesión cerrada.');return go('#catalog');}
  if(act==='confirmRevoke'){await api('sessions/'+encodeURIComponent(id),'DELETE');toast('Sesión cerrada.');return b.dataset.current==='true'?go('#login'):render();}
  if(act==='resendVerification'){const result=await api('email/resend','POST');return toast(result.message);}
  if(act==='restore'){await api('trash/'+Number(id)+'/restore','POST');toast('Publicación restaurada.');return render();}
  if(act==='confirmDeleteDraft'){await api('drafts/'+encodeURIComponent(b.dataset.slot),'DELETE');toast('Borrador eliminado.');return render();}
 });
});
let previousPage=route()[0];
 async function updateState(id,old,next){
  // Cambiar stock antes de reactivar evita anunciar disponibilidad de una oferta agotada.
  for(const field of ['stock','paused'])if(!!old[field]!==next[field])await api('listings/'+id,'PATCH',{field,value:next[field]});
 }
function canLeave(target){
 if(main.querySelector('form[data-sending]')){toast('Espera a que termine el envío.');return false;}
 if(!main.querySelector('form[data-dirty]'))return true;
 show('<h2>Tienes cambios sin guardar</h2><p>Guarda los cambios o un borrador antes de salir para conservarlos.</p><div class="row">'+button('cancel','Seguir editando')+button('leavePage','Salir sin guardar','data-hash="'+escape(target)+'"','danger')+'</div>');
 return false;
}
document.addEventListener('click',event=>{
 const anchor=event.target.closest('a[href^="#"]');
 if(anchor&&anchor.getAttribute('href')!==activeHash&&!canLeave(anchor.getAttribute('href')))event.preventDefault();
});
window.addEventListener('beforeunload',event=>{
 if(main.querySelector('form[data-dirty],form[data-sending]')){event.preventDefault();event.returnValue='';}
});
// Atrás/adelante y los enlaces con # usan el mismo recorrido de renderizado.
window.addEventListener('hashchange',()=>{
 const target=location.hash||'#catalog';
  if(!canLeave(target)){history.replaceState(null,'',activeHash);return;}
  pagePositions.set(activeHash,window.scrollY||0);
  if(['catalog','academic','favorites'].includes(previousPage)){pageFilters.set(previousPage,{...filter});pageCounts.set(activeHash,currentItems.length);}
  if(route()[0]==='detail'&&['catalog','academic','favorites','mine','shop','notices'].includes(previousPage))detailOrigin=activeHash;
  activeHash=target;
 if(route()[0]!=='mfa')mfaToken='';
 const next=route()[0];
  if(['catalog','academic','favorites'].includes(next)&&next!==previousPage)filter={...(pageFilters.get(next)||{q:'',category:'',university:'',stock:false})};
 previousPage=next;render();
});
// Primera carga de la vista al terminar de evaluar el script diferido.
render();
