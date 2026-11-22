'use strict';
const main = document.querySelector('#main');
const dialog = document.querySelector('#dialog');
const dialogBody = document.querySelector('#dialogBody');
const paths = {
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
const escape = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money = value => new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(value);
const rate = item => money(item.price)+(item.unit?' / '+escape(item.unit):'');
const imageURL = id => '/api/listings/'+Number(id)+'/photo';
const empty = (title,body='')=>'<div class="empty"><h3>'+escape(title)+'</h3><p>'+escape(body)+'</p></div>';
const heading = (title,kicker='')=>'<div class="page-heading">'+(kicker?'<small class="eyebrow">'+escape(kicker)+'</small>':'')+'<h1>'+escape(title)+'</h1></div>';
const back = (target='#catalog',label='Volver al catálogo')=>'<a class="back" href="'+target+'">'+icon('back')+escape(label)+'</a>';
const link = (href,label,cls='secondary')=>'<a class="'+cls+'" href="'+href+'">'+escape(label)+'</a>';
const button = (act,label,data='',cls='secondary')=>'<button type="button" class="'+cls+'" data-act="'+act+'" '+data+'>'+escape(label)+'</button>';
const input = (key,label,type='text',extra='',value='')=>'<label>'+label+'<input name="'+key+'" type="'+type+'" value="'+escape(value)+'" '+extra+'></label>';
const area = (key,label,value='',min=5,max=500)=>'<label>'+label+'<textarea required name="'+key+'" minlength="'+min+'" maxlength="'+max+'">'+escape(value)+'</textarea></label>';
const options = (items,value)=>items.map(([v,l])=>'<option value="'+escape(v)+'" '+(String(v)===String(value)?'selected':'')+'>'+escape(l)+'</option>').join('');
const select = (key,label,items,value)=>'<label>'+label+'<select name="'+key+'">'+options(items,value)+'</select></label>';
const check = (key,label,checked=false)=>'<label class="check"><input type="checkbox" name="'+key+'" '+(checked?'checked':'')+'>'+label+'</label>';
const submit = label=>'<button type="submit" class="primary">'+escape(label)+'</button>';
const form = (kind,content,id=0)=>'<form class="form" data-form="'+kind+'" data-id="'+Number(id)+'">'+content+'<p class="form-error" aria-live="polite"></p></form>';
const skeleton = '<div aria-label="Cargando contenido" role="status"><div class="skeleton title"></div><div class="grid"><div class="skeleton"></div><div class="skeleton"></div></div></div>';
let boot, epoch=0, filter={q:'',category:'',university:'',stock:false}, timer, afterLogin='#account';
let currentItems=[], currentParams;
const route=()=>(location.hash.slice(1)||'catalog').split('/');
const go=hash=>{if(location.hash===hash) render(); else location.hash=hash;};
function toast(msg){const node=document.querySelector('#message');node.textContent=msg;clearTimeout(timer);timer=setTimeout(()=>node.textContent='',4500);}
function show(html){dialogBody.innerHTML=html;if(!dialog.open)dialog.showModal();}
function legalText(kind){
 const operator=escape(boot.operator||'Operador pendiente de identificación'), contact=escape(boot.privacy_email||'Canal de consultas pendiente de configuración');
 return kind==='terms'?'<h2>Términos y condiciones</h2><p>Emprende U conecta emprendimientos y personas de la comunidad universitaria. El vendedor responde por la descripción, precio y disponibilidad de sus ofertas. La entrega y el pago se acuerdan directamente entre las partes.</p><p>Publica únicamente fotos que tengas derecho a compartir. Se prohíben suplantaciones, fraude, contenido ofensivo y servicios que vulneren la integridad académica. Puedes reportar una publicación desde su ficha. Administración puede ocultarla tras revisar el reporte.</p><p>Responsable: '+operator+'. Contacto: '+contact+'. Versión 1.0.</p>':
 '<h2>Política de privacidad</h2><p>Responsable: '+operator+'. Canal de consultas, correcciones y solicitudes de eliminación: '+contact+'.</p><p>Usamos nombre, correo, universidad y contraseña protegida para gestionar la cuenta. Las publicaciones, el nombre del emprendimiento, su universidad y las reseñas son públicos. Solo quienes inician sesión pueden consultar el WhatsApp de un vendedor.</p><p>Guardamos favoritos para generar avisos de disponibilidad. Registramos reportes para moderación e intentos de acceso temporalmente para limitar abusos. La cookie de sesión caduca a los siete días. Cerrar sesión la revoca.</p><p>Al abrir WhatsApp sales del directorio y se aplican las condiciones de ese servicio. Conservamos el contenido mientras la cuenta está activa o sea necesario para resolver un reporte. Puedes solicitar acceso, corrección o supresión a través del canal indicado. Versión 1.0.</p>';
}
async function api(path,method='GET',body){
 const res=await fetch('/api/'+path,{method,credentials:'same-origin',headers:method==='GET'?{}:{'Content-Type':'application/json','X-Emprende-Action':'1'},body:body===undefined?undefined:JSON.stringify(body)});
 const data=await res.json().catch(()=>({}));
 if(!res.ok)throw new Error(data.detail||'No se pudo completar la solicitud.');
 return data;
}
function navigation(page){
 const group={detail:'catalog',shop:'catalog',login:'account',signup:'account',edit:'account',mine:'account',admin:'account',terms:'account',privacy:'account',notices:'account'}[page]||page;
 const nav=[['catalog','Explorar','home'],['academic','Académico','book'],['favorites','Favoritos','heart'],['account','Cuenta','user']];
 document.querySelector('nav').innerHTML=nav.map(([key,title,symbol])=>'<a class="navlink" href="#'+key+'" '+(group===key?'aria-current="page"':'')+'><span>'+icon(symbol)+'</span>'+title+'</a>').join('');
}
const uniOptions=()=>boot.universities.map(u=>[u.id,u.name+' · '+u.city]);
function card(item){
 return '<a class="card" href="#detail/'+item.id+'"><div class="thumb"><img loading="lazy" src="'+imageURL(item.id)+'" alt=""><span class="availability">'+(item.hidden?'Moderada':item.paused?'En pausa':item.stock?'Disponible':'Agotado')+'</span></div><div class="card-copy"><small>'+escape(item.category)+'</small><h3>'+escape(item.title)+'</h3><div class="money">'+rate(item)+'</div></div></a>';
}
function authPage(register=false){
 return '<div class="narrow">'+heading(register?'Crear cuenta':'Iniciar sesión','Emprende U')+form(register?'signup':'login',
 (register?input('name','Nombre o nombre del emprendimiento','text','required minlength="2" maxlength="80" autocomplete="name"')+select('role','Usaré la app como',[['comprador','Comprador'],['vendedor','Vendedor']])+select('university','Universidad',uniOptions())+'<div id="phoneField" hidden>'+input('phone','WhatsApp con indicativo, solo dígitos','tel','pattern="[1-9][0-9]{7,14}" placeholder="Ej. 573001234567"')+'</div>':'')+
 input('email','Correo electrónico','email','required maxlength="254" autocomplete="email"')+input('password','Contraseña','password',register?'required minlength="12" maxlength="128" autocomplete="new-password" placeholder="Mínimo 12 caracteres"':'required maxlength="128" autocomplete="current-password"')+
 (register?'<label class="check"><input required type="checkbox" name="accepted">Acepto los términos y la política de privacidad.</label>':'')+submit(register?'Crear cuenta':'Entrar'))+
 '<div class="row">'+(register?link('#login','Ya tengo cuenta','plain'):link('#signup','Crear una cuenta','plain'))+'</div>'+legalLinks()+'</div>';
}
const legalLinks=()=>'<div class="row">'+button('terms','Términos y condiciones','','plain')+button('privacy','Política de privacidad','','plain')+'</div>';
function gate(){afterLogin=location.hash||'#catalog';return heading('Accede a tu cuenta')+'<div class="stack narrow"><p>Inicia sesión para continuar.</p>'+link('#login','Iniciar sesión','primary')+link('#signup','Crear cuenta')+'</div>';}
async function catalog(page,id,sequence){
 const scoped=['catalog','academic'].includes(page);
 const params=new URLSearchParams();
 if(scoped){
  for(const [k,v] of Object.entries(filter))if(v)params.set(k,v);
  if(page==='academic')params.set('academic','true');
 }
 if(['mine','favorites'].includes(page))params.set('scope',page);
 if(page==='shop')params.set('seller',id);
 const [result,shop]=await Promise.all([api('listings?'+params),page==='shop'?api('shops/'+id):null]);
 if(sequence!==epoch)return '';
 currentItems=result.items;currentParams=params;
 const items=result.items;
 const title={catalog:'Explorar',academic:'Espacio académico',favorites:'Mis favoritos',mine:'Mis publicaciones',shop:shop?.name}[page];
 let html=heading(title,page==='shop'?shop.campus:page==='catalog'?'Directorio universitario':'Emprende U');
 if(page==='mine')html+=link('#edit','Crear publicación','primary');
 if(scoped){
  html+='<form class="filters" data-form="search"><label class="search">'+icon('search')+'<input name="q" type="search" maxlength="120" aria-label="Buscar publicaciones" placeholder="'+(page==='academic'?'Buscar por materia…':'Buscar en el campus…')+'" value="'+escape(filter.q)+'"><button aria-label="Buscar">'+icon('arrow')+'</button></label><button type="button" class="circle" data-act="filters" aria-label="Filtrar por universidad o disponibilidad">'+icon('filter')+'</button></form>';
  const cats=page==='academic'?boot.categories.slice(-2):boot.categories;
  html+='<div class="chips">'+['',...cats].map(c=>button('category',c||'Todo','data-value="'+escape(c)+'" aria-pressed="'+(filter.category===c)+'"','chip '+(filter.category===c?'selected':''))).join('')+'</div>';
  if(Object.values(filter).some(Boolean))html+='<div class="row"><small>'+escape([filter.q,filter.category,boot.universities.find(u=>u.id===Number(filter.university))?.name,filter.stock?'Disponibles':''].filter(Boolean).join(' · '))+'</small>'+button('clear','Limpiar filtros','','plain')+'</div>';
 }
 if(page==='catalog'&&items.length&&!Object.values(filter).some(Boolean)){
  const top=items[0];html+='<a class="hero" href="#detail/'+top.id+'"><div class="hero-copy"><span class="eyebrow">Lo nuevo en el campus</span><h2>'+escape(top.title)+'</h2><small>'+escape(top.shop)+'</small><span class="roundlink">Ver publicación '+icon('arrow')+'</span></div><img src="'+imageURL(top.id)+'" alt=""></a>';
 }
 html+='<h2 class="subhead">'+(page==='academic'?'Tutorías y trabajos':page==='favorites'?'Guardados':page==='catalog'?'Catálogo del campus':'Publicaciones')+'</h2>';
 html+=items.length?'<div class="grid" id="items">'+items.map(card).join('')+'</div>':empty(page==='favorites'?'Aún no tienes favoritos':'Sin publicaciones',''+(page==='favorites'?'Guarda una publicación desde su ficha.':scoped?'Prueba con otra categoría o universidad.':'Las publicaciones aparecerán aquí.'));
 if(result.more)html+=button('more','Ver más publicaciones');
 if(shop){
  html+='<h2 class="subhead">Reseñas del emprendimiento</h2>'+shop.reviews.map(r=>'<article class="listrow"><strong>'+escape(r.name)+' · '+r.stars+'/5</strong><p>'+escape(r.body)+'</p></article>').join('');
  if(!shop.reviews.length)html+=empty('Aún no hay reseñas');
  if(boot.user?.id!==Number(id))html+=button('review','Escribir reseña','data-id="'+id+'"');
 }
 return html;
}
async function detail(id){
 const i=await api('listings/'+id);
 const mine=boot.user?.id===i.seller;
 let actions=mine?'<div class="tools">'+link('#edit/'+id,'Editar')+button('stock',i.stock?'Marcar agotado':'Marcar disponible','data-id="'+id+'" data-value="'+(!i.stock)+'"')+button('paused',i.paused?'Reactivar':'Pausar','data-id="'+id+'" data-value="'+(!i.paused)+'"')+button('delete','Eliminar','data-id="'+id+'"','danger')+'</div>':'';
 return back()+'<div class="detail-layout"><img class="detail-photo" src="'+imageURL(id)+'" alt="'+escape(i.title)+'"><div class="detail-info stack"><small class="eyebrow">'+escape(i.category)+'</small><h1>'+escape(i.title)+'</h1><p class="price">'+rate(i)+'</p><p>'+[i.stock?'Disponible':'Agotado',i.paused?'En pausa':'',i.hidden?'Oculta por moderación':''].filter(Boolean).join(' · ')+'</p><p>'+escape(i.description)+'</p>'+
 (i.subject?'<div class="panel"><strong>'+escape(i.subject)+'</strong><p>'+escape(i.mode)+' · Tarifa por '+escape(i.unit)+'</p></div>':'')+
 '<div class="space compact"><small>Emprendimiento'+(i.demo?' de muestra':'')+'</small>'+link('#shop/'+i.seller,i.shop,'textlink')+'<small>'+escape(i.campus)+'</small></div>'+
 button('contact',boot.user?'Escribir por WhatsApp':'Ingresa para contactar','data-id="'+id+'"','primary')+
 '<div class="row">'+button('favorite',i.favorite?'Quitar de favoritos':'Guardar en favoritos','data-id="'+id+'" data-value="'+(!i.favorite)+'"')+button('report','Reportar','data-id="'+id+'"','plain')+'</div>'+actions+'</div></div>';
}
function offerForm(i={}){
 const academic=boot.categories.slice(-2).includes(i.category);
 return back('#mine','Mis publicaciones')+heading(i.id?'Editar publicación':'Crear publicación')+form('offer',
 input('title','Nombre de la publicación','text','required minlength="2" maxlength="100"',i.title)+area('description','Descripción',i.description,5,1200)+
 select('category','Categoría',boot.categories.map(c=>[c,c]),i.category)+input('price','Precio o tarifa en COP','number','required min="0" max="999999999" step="1"',i.price)+
 '<div id="academicFields" class="stack" '+(academic?'':'hidden')+'>'+input('subject','Materia','text','maxlength="100"',i.subject)+select('mode','Modalidad',['Virtual','Presencial','Mixta'].map(x=>[x,x]),i.mode)+select('unit','Tarifa por',['hora','sesión','servicio'].map(x=>[x,x]),i.unit)+'</div>'+
 input('photo',i.id?'Cambiar foto (opcional)':'Foto','file','accept="image/jpeg,image/png,image/webp" '+(i.id?'':'required'))+check('stock','Disponible',i.id?i.stock:true)+submit('Guardar publicación'),i.id);
}
async function account(){
 if(!boot.user)return authPage();
 const u=boot.user;
 return heading(u.name,'Mi cuenta')+'<p>'+escape(u.email)+'</p><p class="muted">'+escape(boot.universities.find(v=>v.id===u.university)?.name)+' · '+escape(u.role)+'</p><div class="section-links">'+
 (u.role==='vendedor'?link('#mine','Mis publicaciones','')+link('#edit','Crear publicación',''):'')+(u.role==='admin'?link('#admin','Administración',''):'')+
 link('#favorites','Favoritos','')+link('#notices','Avisos de disponibilidad','')+'</div>'+legalLinks()+button('logout','Cerrar sesión');
}
async function admin(){
 const reports=await api('admin');
 return heading('Administración')+'<h2 class="subhead">Reportes pendientes</h2>'+(reports.length?reports.map(r=>'<article class="listrow">'+link('#detail/'+r.listing,r.title,'textlink')+'<p>'+escape(r.reason)+'</p><div class="row">'+['ocultar','descartar'].map(d=>button('decision',d==='ocultar'?'Ocultar publicación':'Descartar reporte','data-id="'+r.id+'" data-value="'+d+'"')).join('')+'</div></article>').join(''):empty('No hay reportes pendientes'))+'<h2 class="subhead">Agregar universidad</h2>'+form('university',input('name','Nombre','text','required minlength="3" maxlength="100"')+input('city','Ciudad','text','required minlength="2" maxlength="80"')+submit('Agregar universidad'));
}
async function render(){
 const sequence=++epoch;
 const [page,rawId]=route(), id=Number(rawId)||0;
 if(dialog.open)dialog.close();
 main.innerHTML=skeleton;
 window.scrollTo(0,0);navigation(page);
 try{
  boot=await api('bootstrap');
  if(epoch!==sequence)return;
  let html;
  if(!boot.user&&['favorites','mine','edit','admin','notices'].includes(page))html=gate();
  else if(['mine','edit'].includes(page)&&boot.user?.role!=='vendedor')html=empty('Esta sección es para vendedores.');
  else if(page==='admin'&&boot.user?.role!=='admin')html=empty('Acceso restringido.');
  else if(['catalog','academic','favorites','shop','mine'].includes(page))html=await catalog(page,id,sequence);
  else if(page==='detail')html=await detail(id);
  else if(page==='account')html=await account();
  else if(['login','signup'].includes(page))html=authPage(page==='signup');
  else if(page==='edit')html=offerForm(id?await api('listings/'+id):{});
  else if(page==='admin')html=await admin();
  else if(page==='notices'){
   const notices=await api('notices');
   html=heading('Avisos de disponibilidad')+(notices.length?notices.map(n=>'<a class="listrow" href="#detail/'+n.listing+'"><small>'+(n.seen?'Leído':'Nuevo')+' · '+escape(n.created)+' UTC</small><strong>'+escape(n.title)+'</strong><p>Volvió a estar disponible.</p></a>').join('')+button('read','Marcar como leídos'):empty('Aún no hay avisos','Guarda una publicación en favoritos para recibir aquí sus avisos de reposición.'));
  }else html=empty('Página no disponible');
  if(sequence!==epoch)return;
  main.innerHTML='<div class="enter">'+html+'</div>';
  main.focus({preventScroll:true});
 }catch(e){if(sequence===epoch)main.innerHTML=empty('No pudimos abrir esta sección',e.message)+button('retry','Reintentar')+back();}
}
function needsLogin(){
 if(boot.user)return false;
 afterLogin=location.hash||'#catalog';go('#login');return true;
}
async function busy(node,work){
 if(node.disabled)return;
 node.disabled=true;node.setAttribute('aria-busy','true');
 const status=document.createElement('span');status.className='spinner';status.setAttribute('aria-label','En curso');node.prepend(status);
 try{await work();}
 catch(e){const error=node.closest('form')?.querySelector('.form-error');if(error)error.textContent=e.message;else toast(e.message);}
 finally{node.disabled=false;node.removeAttribute('aria-busy');status.remove();}
}
document.addEventListener('change',event=>{
 const f=event.target.form;if(!f)return;
 if(event.target.name==='role'){
  const seller=f.elements.namedItem('role').value==='vendedor';
  f.querySelector('#phoneField').hidden=!seller;const phone=f.elements.namedItem('phone');phone.required=seller;phone.disabled=!seller;
 }
 if(event.target.name==='category'&&f.dataset.form==='offer'){
  const academic=boot.categories.slice(-2).includes(f.category.value);
  f.querySelector('#academicFields').hidden=!academic;f.subject.required=academic;
 }
});
async function encodePhoto(file){
 if(!file?.size)return '';
 if(file.size>16*1024*1024)throw Error('Selecciona una foto de hasta 16 MB.');
 const url=URL.createObjectURL(file);
 try{
  const img=new Image();img.src=url;await img.decode();
  const scale=Math.min(1,1280/Math.max(img.width,img.height));
  const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(img.width*scale));canvas.height=Math.max(1,Math.round(img.height*scale));
  const ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);
  return canvas.toDataURL('image/jpeg',.83).split(',')[1];
 }catch{throw Error('No se pudo leer la foto. Elige una imagen JPG, PNG o WebP.');}
 finally{URL.revokeObjectURL(url);}
}
document.addEventListener('submit',event=>{
 const f=event.target;if(!f.dataset.form)return;
 event.preventDefault();
 const d=Object.fromEntries(new FormData(f)),kind=f.dataset.form,id=Number(f.dataset.id);
 busy(event.submitter||f.querySelector('button'),async()=>{
  if(kind==='search'){filter.q=d.q;return render();}
  if(kind==='filters'){filter.university=d.university;filter.stock=!!d.stock;return render();}
  if(kind==='login'||kind==='signup'){
   if(kind==='signup'){d.university=Number(d.university);d.accepted=!!d.accepted;d.phone=d.phone||'';}
   await api(kind,'POST',d);const dest=afterLogin;afterLogin='#account';return go(dest);
  }
  if(kind==='offer'){
   d.price=Number(d.price);d.stock=!!d.stock;d.photo=await encodePhoto(d.photo);
   if(!boot.categories.slice(-2).includes(d.category)){d.mode=d.unit=d.subject='';}
   const saved=await api('listings'+(id?'/'+id:''),id?'PUT':'POST',d);
   toast('Publicación guardada.');return go('#detail/'+saved.id);
  }
  if(kind==='report'){await api('listings/'+id+'/report','POST',d);dialog.close();return toast('Reporte enviado a moderación.');}
  if(kind==='review'){d.stars=Number(d.stars);await api('shops/'+id+'/review','PUT',d);toast('Reseña guardada.');return render();}
  if(kind==='university'){await api('admin/universities','POST',d);toast('Universidad agregada.');return render();}
 });
});
document.addEventListener('click',event=>{
 const b=event.target.closest('button');if(!b)return;
 if(b.classList.contains('close'))return dialog.close();
 const {act,id,value}=b.dataset;if(!act)return;
 if(['contact','favorite','report','review'].includes(act)&&needsLogin())return;
 const base='listings/'+Number(id);
 if(act==='terms'||act==='privacy')return show('<div class="reading">'+legalText(act)+'</div>');
 if(act==='filters')return show('<h2 class="subhead">Filtrar publicaciones</h2>'+form('filters',select('university','Universidad',[['','Todas las universidades'],...uniOptions()],filter.university)+check('stock','Solo disponibles',filter.stock)+submit('Aplicar filtros')));
 if(act==='report')return show('<h2 class="subhead">Reportar publicación</h2>'+form('report',area('reason','Motivo del reporte')+submit('Enviar reporte'),id));
 if(act==='review')return show('<h2 class="subhead">Tu reseña</h2>'+form('review',select('stars','Calificación',[5,4,3,2,1].map(n=>[n,n+' / 5']))+area('body','Cuéntanos tu experiencia','',3)+submit('Guardar reseña'),id));
 if(act==='delete')return show('<h2>¿Eliminar esta publicación?</h2><p>También se eliminarán sus favoritos, avisos y reportes.</p>'+button('confirmDelete','Sí, eliminar','data-id="'+id+'"','danger'));
 if(act==='decision'&&value==='ocultar')return show('<h2>¿Ocultar la publicación?</h2><p>Dejará de aparecer en el directorio.</p>'+button('moderate','Confirmar','data-id="'+id+'" data-value="ocultar"','primary'));
 busy(b,async()=>{
  if(act==='retry')return render();
  if(act==='more'){
   const params=new URLSearchParams(currentParams);params.set('offset',currentItems.length);
   const result=await api('listings?'+params);
   if(!b.isConnected)return;
   currentItems.push(...result.items);document.querySelector('#items').insertAdjacentHTML('beforeend',result.items.map(card).join(''));if(!result.more)b.remove();return;
  }
  if(act==='clear'){filter={q:'',category:'',university:'',stock:false};return render();}
  if(act==='category'){filter.category=value;return render();}
  if(act==='contact'){const d=await api(base+'/contact');location.assign(d.url);return;}
  if(act==='favorite'){await api(base+'/favorite','PUT',{value:value==='true'});toast(value==='true'?'Guardado en favoritos.':'Favorito eliminado.');return render();}
  if(act==='stock'||act==='paused'){await api(base,'PATCH',{field:act,value:value==='true'});return render();}
  if(act==='confirmDelete'){await api(base,'DELETE');toast('Publicación eliminada.');return go('#mine');}
  if(act==='decision'||act==='moderate'){await api('admin/reports/'+id,'PUT',{decision:value});return render();}
  if(act==='read'){await api('notices/read','POST');return render();}
  if(act==='logout'){await api('logout','POST');afterLogin='#account';toast('Sesión cerrada.');return go('#catalog');}
 });
});
let previousPage=route()[0];
window.addEventListener('hashchange',()=>{
 const next=route()[0];
 if(['catalog','academic'].includes(next)&&next!==previousPage&&['catalog','academic'].includes(previousPage))filter.category='';
 previousPage=next;render();
});
render();
