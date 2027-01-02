'use strict'
const $ = s=>document.querySelector(s)
const modal=$('dialog'), page=$('#page'), content=$('#content')
const offline=typeof DEMO !== 'undefined'
const genres=['Техно','Фестивали','Хаус','На крыше','Знакомства','Концерты','Вечеринки','Квартирники','Настолки','Квизы','Кино']
const statusText={scheduled:'Публикация запланирована',pending:'На проверке',approved:'Опубликовано',rejected:'Отклонено',canceled:'Отменено'}
const payments={refunded:'Возвращено',pending:'Ожидает оплаты',paid:'Оплачено',canceled:'Отменено'}
const icons={
 sound:'<path d="M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4"/>',
 mic:'<circle cx="15" cy="8" r="6"/><path d="M9 9 2 20l2 2 11-8m-4-10 8 8"/>',
 tent:'<path d="M2 20h20L12 5 2 20zM10 2l2 3 2-3m-6 18 4-7 4 7"/>',
 dice:'<rect x="3" y="3" width="18" height="18" rx="4"/><path stroke-width="3" d="M8 8h.1m7.9 0h.1M12 12h.1M8 16h.1m7.9 0h.1"/>',
 sofa:'<path d="M5 10V7q0-3 3-3h8q3 0 3 3v3M5 18v2m14-2v2M5 18q-3 0-3-3v-3a2 2 0 0 1 4 0v2h12v-2a2 2 0 0 1 4 0v3q0 3-3 3H5z"/>',
 camera:'<path d="M3 7h3l2-3h8l2 3h3a1 1 0 0 1 1 1v11H2V8a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="4"/>',
 image:'<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="8" r="1.5"/><path d="m3 17 5-5 4 4 4-5 5 5"/>',
 light:'<path d="M7 3h10v5l-2 3v10H9V11L7 8Z M7 7h10 M12 13v2"/>',
 stop:'<rect x="5" y="5" width="14" height="14" rx="3"/>',
 code:'<path d="M3 3h6v6H3z M15 3h6v6h-6z M3 15h6v6H3z M14 13v3h3v5h-3 M21 14v2 M21 20v1"/>',
 scan:'<path d="M3 9V4a1 1 0 0 1 1-1h5m6 0h5a1 1 0 0 1 1 1v5M3 15v5a1 1 0 0 0 1 1h5m6 0h5a1 1 0 0 0 1-1v-5M2 12h20M8 7v2m4-2v2m4-2v2m-8 6v2m4-2v2m4-2v2"/>',
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 list:'<path d="M8 5h13M8 12h13M8 19h13M3 5h.3M3 12h.3M3 19h.3"/>',
 venue:'<path d="M3 21h18M5 21V5l10-2v18M15 9h5v12M9 8h2m-2 4h2m-2 4h2"/>',
 talk:'<path d="M21 11.5A9 9 0 0 1 8 20l-5 1 1-5a9 9 0 1 1 17-4.5ZM8 12h.1m3.9 0h.1m3.9 0h.1"/>',
 crown:'<path d="M5 17 2 6l6 4 4-7 4 7 6-4-3 11H5ZM6 21h12"/>',
 fire:'<path d="M9 4c1-1 1-2 1-2 9 5 1 9 7 9 1-1 1-3 1-3 9 13-9 19-13 9C3 12 7 10 9 4Z"/>',
 users:'<circle cx="9" cy="8" r="4"/><path d="M2 21c0-9 14-9 14 0m0-17a4 4 0 0 1 0 8m2 3c3 0 4 3 4 6"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
 left:'<path d="M15 5l-7 7 7 7"/>',right:'<path d="M9 5l7 7-7 7"/>',
 up:'<path d="M5 19 19 5M6 5h13v13"/>',

 calendar:'<rect x="3" y="5" width="18" height="16" rx="4"/><path d="M7 3v4m10-4v4M3 11h18M8 15h1m3 0h1m3 0h1"/>',
 sliders:'<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
 search:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
 pin:'<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
 heart:'<path d="M12 21 3.6 12.6C-2 6.5 6.2-1 12 5.7 17.8-1 26 6.5 20.4 12.6Z"/>',
 ticket:'<path d="M2 5h20v5a2 2 0 1 0 0 4v5H2v-5a2 2 0 1 0 0-4Z M15 5v3m0 3v2m0 3v3"/>',
 spark:'<path d="m10 3 2.4 6.6L19 12l-6.6 2.4L10 21l-2.4-6.6L1 12l6.6-2.4ZM19 2v6m-3-3h6"/>',
 arrow:'<path d="M3 12h17m-7-7 7 7-7 7"/>',back:'<path d="M21 12H4m7-7-7 7 7 7"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>'
}
const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+icons[k]+'</svg>'
$('#pin').innerHTML=icon('pin')
$('#magnifier').innerHTML=icon('search')
$('#offline').hidden=!offline
if(offline)$('footer').prepend($('#offline'))
let state, me, section=location.pathname==='/venues'?'venues':'home', category='', period=0, slide=0, timer, busy=false
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(action,text,classes='',id='')=>`<button class="${classes}" data-do="${action}" data-id="${id}">${text}</button>`
const photo=i=>`<span class="photo${i===0?' pulse':''}" style="--x:${i%2*100}%;--y:${Math.floor(i/2)*50}%"></span>`
const date=(t,full=false)=>new Date(t).toLocaleString('ru-RU',{day:'numeric',month:full?'long':'short',year:full?'numeric':undefined,hour:'2-digit',minute:'2-digit'})
const active=()=>me?.until>Date.now()&&!me.planCanceled
const avatar=u=>u.photo?`<img class="avatar" alt="Аватар" style="--ring:${u.color}" src="${offline?u.photo:'/avatar/'+u.id}">`:`<span class="avatar" style="--ring:${u.color}">${esc(Array.from(u.name)[0])}</span>`
const price=()=>state.price+' ₽'
const published=e=>e.status==='approved'&&e.date>Date.now()
const gateEnd=e=>Math.min(e.date+86400000,e.endsAt||Infinity)
const canScan=e=>e.status==='approved'&&Date.now()<gateEnd(e)&&Date.now()>=e.date-86400000
const hosted=e=>!!me&&!!e&&e.owner===me.id
const eventBy=id=>state.events.find(e=>e.id===id)
let byDay=false
try{byDay=localStorage.getItem('tusa-by-day')==='1'}catch{}
let chosen='',cost=0,offset=0
const dayKey=t=>new Date(t).toLocaleDateString('sv-SE')
const shortDate=t=>new Date(t).toLocaleDateString('ru',{day:'numeric',month:'long',weekday:'short'})
const startPrice=e=>e.early&&e.early<e.price&&e.date>Date.now()+86400000?e.early:e.price
const money=e=>e.price?(startPrice(e)<e.price?'от ':'')+startPrice(e)+' ₽':'Бесплатно'
function calendar(events){
 const dates=new Set(events.map(e=>dayKey(e.date)))
 const month=d=>d.toLocaleDateString('ru-RU',{month:'short'}).replace('.','')
 let buttons=''
 for(let i=offset;i<offset+21;i++){
  const d=new Date();d.setDate(d.getDate()+i)
  const key=dayKey(d),active=chosen===key
  const label=i===0?'Сегодня':d.toLocaleDateString('ru',{weekday:'short'})
  const tip=d.toLocaleDateString('ru',{weekday:'long',day:'numeric',month:'long'})
  buttons+=`<button data-do="day" data-key="${key}" aria-label="${tip}" aria-pressed="${active}" class="${active?'on ':''}${dates.has(key)?'has ':''}${d.getDay()%6===0?'weekend':''}"><b>${d.getDate()}${d.getDate()===1||i===offset?'<em> '+month(d)+'</em>':''}</b><small>${label}</small></button>`
 }
 return '<div class="calendar'+(section==='plans'?' tripCalendar':'')+'">'+btn('resetDay',icon('calendar')+'Все даты','allDates'+(!chosen&&!period?' on':''))+'<button class="circle" aria-label="Неделей раньше" data-do="earlier" '+(offset===0?'disabled':'')+'>'+icon('left')+'</button><div class="days">'+buttons+'</div><button class="circle" aria-label="Неделей позже" data-do="later">'+icon('right')+'</button></div>'
}
function timeline(events){
 if(!events.length)return grid([])
 const groups=new Map()
 for(const e of [...events].sort((a,b)=>a.date-b.date)){
  const key=shortDate(e.date)+(new Date(e.date).getFullYear()!==new Date().getFullYear()?' · '+new Date(e.date).getFullYear():'')
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(e)
 }
 if(section==='home'&&orderBy!=='date')for(const list of groups.values())list.sort(compareShows)
 return [...groups].map(([label,list])=>'<h3 class="stamp">'+label+'</h3>'+grid(list)).join('')
}
function quickNav(){
 const items=[['home','spark','Афиша'],['venues','venue','Площадки'],['map','pin','Карта'],['likes','heart','Избранное'],['plans','ticket','Мои билеты'],['chats','talk','Чаты'],['account','user','Профиль'],['plan','crown','Подписка']]
 if(me)items.push(['alerts','clock','Уведомления'],['circle','users','Компания'])
 if(staffEvents().length)items.push(['doorList','scan','Контроль входа'])
 if(me?.admin)items.push(['admin','sliders','Управление'])
 show('<h2>Все разделы</h2><div class="quickMenu">'+items.map(([a,i,t])=>btn(a,icon(i)+t)).join('')+'</div>')
}
const visible=()=>state.events.filter(published).sort((a,b)=>a.date-b.date||a.id-b.id)
function notify(text){
 clearTimeout(timer)
 $('#toast').textContent=text
 $('#toast').hidden=false
 timer=setTimeout(()=>$('#toast').hidden=true,3600)
}
function clearDialogMap(){if(dialogMap){dialogMap.remove();dialogMap=null}}
modal.addEventListener('close',()=>{if(!modal.open)clearDialogMap()})
function show(html){
 stopCamera()
 clearDialogMap()
 content.innerHTML=html
 $('.error').textContent=''
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
let nearbyIds=new Set()
function nearby(){
 if(!navigator.geolocation)return notify('Геолокация недоступна на этом устройстве')
 notify('Ищем события в радиусе 10 км…')
 navigator.geolocation.getCurrentPosition(({coords})=>{
  if(section!=='home')return
  const rad=Math.PI/180
  nearbyIds=new Set(visible().filter(e=>{
   if(e.lat==null||e.lng==null)return false
   const a=Math.sin((e.lat-coords.latitude)*rad/2)**2+
    Math.cos(e.lat*rad)*Math.cos(coords.latitude*rad)*Math.sin((e.lng-coords.longitude)*rad/2)**2
   return a<=Math.sin(5/6371)**2
  }).map(e=>e.id))
  filterMode='near'
  render()
  notify('В радиусе 10 км · только события с доступными координатами')
 },()=>notify('Не удалось определить место. Проверьте разрешение на геолокацию.'),{timeout:10000})
}
let resume=null
modal.addEventListener('cancel',ev=>{if(busy)ev.preventDefault();else resume=null})
function requireLogin(next){resume=next;auth()}
function paymentReturn(){
 const q=new URLSearchParams(location.search)
 if(offline||!q.has('payment'))return false
 const event=Number(q.get('payment')),order=q.get('order')||''
 if(!Number.isSafeInteger(event)||event<0)return false
 if(!me){auth();$('.error').textContent='Войдите в аккаунт, с которого оплачивали заказ.'}
 else save('verify',{...(event?{event}:{}),order})
 return true
}
function error(e){
 if(modal.open){$('.error').textContent=e.message;$('.error').scrollIntoView({block:'nearest'})}
 else notify(e.message)
}
async function request(action='',data={}){
 if(offline)return simulate(action,data)
 const r=await fetch('/api'+(action?'/'+action:''),action?{
  method:'POST',headers:{'Content-Type':'application/json','X-Tusa':'2'},body:JSON.stringify(data),
  signal:['scan','checkTicket'].includes(action)&&globalThis.AbortSignal?.timeout?AbortSignal.timeout(12000):undefined
 }:{cache:'no-store'}).catch(()=>{throw Error('Нет связи с сервером. Проверьте интернет и повторите попытку.')})
 if(!r.headers.get('Content-Type')?.includes('application/json'))throw Error('Сервер недоступен. Повторите позже.')
 const result=await r.json()
 if(!r.ok){
  if(r.status===401&&state?.room)location.replace('/')
  const err=Error(result.error||'Не удалось выполнить действие')
  err.status=r.status;err.result=result
  throw err
 }
 return result
}
let legalPack=offline?DEMO.legal:null
async function load(){
 state=await request()
 if(!offline&&legalPack?.revision!==state.legalRevision){
  const res=await fetch('/legal/text.json',{cache:'no-store'})
  if(!res.ok)throw Error('Не удалось загрузить документы. Обновите страницу.')
  legalPack=await res.json()
  if(legalPack.revision!==state.legalRevision)throw Error('Документы обновились. Обновите страницу.')
 }
 if(state.me?.id!==me?.id)skippedShows.clear()
 if(me&&state.me?.id!==me.id){
  resume=null;demoCode=null
  chatDrafts.clear()
  stopCamera()
  forgetPosition()
  streetTiles=false
  modal.close()
  content.replaceChildren()
  section='home'
 }
 me=state.me
 if(state.room){
  $('#offline').hidden=false
  $('#offline').innerHTML='<div class="roomLine"><span>Тестовая комната · без списаний</span>'+(state.roomAccess?btn('roomPanel','Гости и QR'):'')+btn('refreshRoom','Обновить')+'</div>'
 }
 refreshCities()
 if(!me&&!['home','map','venues'].includes(section)||section==='admin'&&!me?.admin)section='home'
 await render()
}
function refreshCities(){
 const city=$('#city'),old=city.value
 city.replaceChildren(new Option('Все города',''),...Array.from(new Set(mapEvents().map(e=>e.city)),c=>new Option(c,c)))
 city.value=old
 if(city.selectedIndex<0)city.selectedIndex=0
}
function go(where){
 if(!['home','map','venues'].includes(where)&&!me)return requireLogin(()=>go(where))
 if(where==='plans')passTab='all'
 if(!offline&&!location.search&&(section==='venues')!==(where==='venues')){
  history.pushState(null,'',where==='venues'?'/venues':'/')
 }
 const changed=section!==where
 if(where!=='map'&&section==='map'){forgetPosition();streetTiles=false}
 mapMode='all';filterMode='all';orderBy='date';seatsOnly=false;section=where
 category='';period=0;slide=0;chosen='';cost=offset=0
 $('#query').value='';if(!['map','venues','home'].includes(where))$('#city').value=''
 modal.close();render();window.scrollTo(0,0)
 if(changed&&!matchMedia('(prefers-reduced-motion: reduce)').matches)page.animate([{opacity:.55,transform:'translateY(6px)'},{opacity:1,transform:'none'}],{duration:190,easing:'ease-out'})
}
function eventPhoto(e){
 const index=['Настолки','Квартирники','Кино','Квизы'].indexOf(e.genre)
 if(index<0||!e.demo)return photo(e.art)
 return '<span class="photo meetup" style="--x:'+index%2*100+'%;--y:'+Math.floor(index/2)*100+'%"></span>'
}
function artwork(e){
 return `<div class="art">${e.poster?'<img class="posterFile" alt="" src="'+(offline?esc(e.poster):'/poster/'+e.id)+'">':eventPhoto(e)}<span class="pill genre">${esc(e.genre)} · ${esc(e.age||"18+")}</span></div>`
}
const collections={all:'Все события',mine:'Для меня',hot:'Популярное',tonight:'Сегодня вечером',free:'Бесплатно',company:'Ищут компанию',near:'Рядом · 10 км',games:'Игры и квартирники',last:'Мало мест'}
const sortNames={date:'По времени',low:'Сначала дешевле',high:'Сначала дороже',places:'Больше свободных мест'}
let orderBy='date',seatsOnly=false
const ordering={
 low:(a,b)=>startPrice(a)-startPrice(b),
 high:(a,b)=>startPrice(b)-startPrice(a),
 places:(a,b)=>b.remaining-a.remaining
}
const compareShows=(a,b)=>ordering[orderBy](a,b)||a.date-b.date
const searchText=s=>s.toLowerCase().replaceAll('ё','е').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
function browseBar(){
 const chip=(action,key,label,symbol,selected)=>`<button data-do="${action}" data-id="${key}" class="${selected?'active':''}" aria-pressed="${selected}">${symbol?icon(symbol):''}${esc(label)}</button>`
 const formatChips=[['Вечеринки','sound'],['Концерты','mic'],['Настолки','dice'],['Фестивали','tent'],['Квартирники','sofa'],['Знакомства','users']]
 return '<div class="modes formats" role="group" aria-label="Быстрый выбор">'+
 chip('mode','all','Все','',!category&&filterMode==='all')+
 formatChips.map(([label,i])=>chip('pickFormat',genres.indexOf(label),label,i,category===label)).join('')+
 [['free','ticket'],['near','pin'],['mine','spark']].map(([key,i])=>chip('mode',key,collections[key],i,filterMode===key)).join('')+'</div>'
}
function filtersPanel(){
 const home=section==='home'
 const selector=(label,name,options,selected)=>'<label>'+label+'<select name="'+name+'">'+
 Object.entries(options).map(([v,t])=>`<option value="${v}" ${v===selected?'selected':''}>${t}</option>`).join('')+'</select></label>'
 const chips=(title,key)=>'<fieldset><legend>'+title+'</legend><div class="filterChips">'+
  [...$('#'+key).options,...(key==='period'&&chosen?[{text:shortDate(chosen+'T12:00'),selected:true}]:[])].map((o,i)=>'<label><input type="radio" name="'+key+'" value="'+i+'" '+(o.selected&&!(i===0&&key==='period'&&chosen)?'checked':'')+'><span>'+esc(o.text)+'</span></label>').join('')+'</div></fieldset>'
 show('<h2>Фильтры</h2><form data-form="mobileFilters">'+
  chips('Когда','period')+chips('Стоимость','cost')+
  '<div class="filterFields"><label>Формат<select name="type">'+$('#type').innerHTML+'</select></label>'+
  (home?selector('Подборка','collection',collections,filterMode)+selector('Порядок','sort',sortNames,orderBy)+selector('Вид афиши','layout',{grid:'Карточки',days:'Лента по дням'},byDay?'days':'grid'):'')+
  '</div>'+(home?'<label class="onlySeats"><input name="available" type="checkbox" '+(seatsOnly?'checked':'')+'> Только со свободными местами</label>':'')+
  submit('Показать события')+'</form>'+btn('clearFilters','Сбросить фильтры','wide'))

}
function featurePair(events){
 const n=events.length
 const pos=((slide%n)+n)%n
 const main=feature(events[pos],pos,n)
 if(n===1)return main
 const e=events[(pos+1)%n]
 const solar=e.demo&&!e.poster&&e.art===1&&e.genre==='Фестивали'
 const cover=e.poster?'<img class="posterFile" alt="" src="'+(offline?esc(e.poster):'/poster/'+e.id)+'">':solar?'<span class="sunArt"></span>':eventPhoto(e)
 return main+`<button class="sidePoster" data-do="detail" data-id="${e.id}">
 ${cover}<span class="sideTop"><span>${esc(e.genre)}</span><span>${esc(e.age||'18+')}</span></span>
 <span class="sideCopy"><strong class="${e.title.length>12?'smaller':''}">${esc(e.title)}</strong>
 <span>${date(e.date)} · ${esc(e.city)}</span></span><i>${icon('up')}</i></button>`
}
function bindShowcase(events){
 const hero=$('.hero')
 if(!hero)return
 function change(step,focus){
  slide=step
  hero.innerHTML=featurePair(events)
  if(focus)hero.querySelector(focus)?.focus({preventScroll:true})
 }
 hero.onclick=ev=>{
  const b=ev.target.closest('button')
  if(!b)return
  const key=b.dataset.do
  if(!['prev','next','slideTo'].includes(key))return
  ev.stopPropagation()
  if(busy)return
  change(key==='slideTo'?Number(b.dataset.id):slide+(key==='next'?1:-1),ev.detail?null:key==='slideTo'?'[aria-current=true]':'[data-do='+key+']')
 }
 hero.onkeydown=ev=>{
  if(!['ArrowLeft','ArrowRight'].includes(ev.key)||busy)return
  ev.preventDefault()
  const key=ev.key==='ArrowRight'?'next':'prev'
  if(events.length>1)change(slide+(key==='next'?1:-1),'[data-do='+key+']')
 }
 let start
 hero.ontouchstart=ev=>{start=ev.touches.length===1?ev.touches[0]:null}
 hero.ontouchend=ev=>{
  const point=ev.changedTouches[0]
  if(!busy&&events.length>1&&start&&Math.abs(start.clientX-point.clientX)>65&&Math.abs(start.clientY-point.clientY)<40)
   change(slide+(start.clientX>point.clientX?1:-1))
  start=null
 }
}
function feature(e,pos,total){
 const cover=e.poster?'<img class="posterFile" alt="" src="'+(offline?esc(e.poster):'/poster/'+e.id)+'">':eventPhoto(e)
 const wide=e.demo&&!e.poster&&e.art===0&&e.genre==='Вечеринки'
 const tag=e.ticket?'Мой билет':hosted(e)||e.approval||e.waiting?'Подробнее':!e.remaining?'Лист ожидания':e.price?'Билет '+(startPrice(e)===e.price?'за ':'')+money(e):'Бесплатно'
 const index=n=>String(n).padStart(2,'0')
 return `<article class="frame" data-art="${Number(e.art)}" aria-label="Событие ${pos+1} из ${total}">
 ${wide?'<span class="campaignArt"></span>':cover}
 <div class="heroBadges"><span>${icon("sound")}${esc(e.genre)}</span><span>${esc(e.age||'18+')}</span></div>
 <h1 class="${e.title.length>16?'longName':''}">${esc(e.title)}<svg aria-hidden="true" viewBox="0 0 300 24" preserveAspectRatio="none"><path fill="currentColor" d="M1 17Q90 -2 280 3L299 7 281 9 291 12Q150 10 13 23L19 20 3 22Z"/></svg></h1>
 <p class="posterMeta"><span>${icon('calendar')}${date(e.date)}</span><span>${icon('pin')}${esc(e.city)} · ${esc(e.place)}</span></p>
 <div class="heroActions">${btn('detail',tag+icon('up'),'cta',e.id)}
 <button class="circle heroLike" aria-label="В избранное" aria-pressed="${!!e.liked}" data-do="${e.liked?'unlike':'like'}" data-id="${e.id}">${icon('heart')}</button></div>
 ${total<2?'':`<div class="slideControl"><div class="progressSlides">${Array.from({length:total},(_,i)=>'<button data-do="slideTo" data-id="'+i+'" aria-label="Афиша '+(i+1)+'" aria-current="'+(i===pos)+'"></button>').join('')}</div><span>${index(pos+1)} <small>/ ${index(total)}</small></span><button class="circle" aria-label="Предыдущее событие" data-do="prev">${icon('left')}</button><button class="circle" aria-label="Следующее событие" data-do="next">${icon('right')}</button></div>`}
 </article>`
}
function card(e){
 const badge=!published(e)?(e.date<=Date.now()&&e.status==='approved'?'Завершено':statusText[e.status]):hosted(e)?'Вы организатор':e.queued&&!e.remaining?'Лист ожидания':e.waiting?'Ожидает оплаты':e.ticket?'Мой билет':e.joined?'Вы идёте':e.remaining?money(e):'Мест нет'
 return `<article class="card">
 <button class="open" data-do="detail" data-id="${e.id}"><span class="tileCover">${artwork(e)}<span class="priceMark">${esc(badge)}</span></span>
 ${e.reason?'<small class="why">'+esc(e.reason)+'</small>':''}<span class="date">${icon("calendar")}${date(e.date)}${e.demo?'<small class="demoTile">Демо</small>':''}</span><strong>${esc(e.title)}</strong>
 <small class="tilePlace">${icon("pin")}${esc(e.city)} · ${esc(e.place)}</small>${e.companions&&published(e)?'<small class="why">Ищут компанию · '+e.companions+'</small>':''}<span class="badge">${esc(badge)}</span></button>
 ${filterMode==='mine'&&personalized()?btn('explain',icon('spark')+' Почему здесь','explain clear',e.id):''}
 ${published(e)?`<button class="save circle" aria-label="В избранное" aria-pressed="${!!e.liked}" data-do="${e.liked?'unlike':'like'}" data-id="${e.id}">${icon('heart')}</button>`:''}</article>`
}
const grid=events=>events.length?'<div class="grid">'+events.map(card).join('')+'</div>':'<div class="empty"><h3>Здесь пока пусто</h3>'+btn('home','Смотреть всю афишу','primary')+'</div>'
const profileTrigger=$('#account')
const profileWrap=document.createElement('div')
profileWrap.className='profileWrap'
profileTrigger.before(profileWrap)
profileWrap.append(profileTrigger)
const pop=document.createElement('div')
pop.id='userMenu'
pop.hidden=true
profileWrap.append(pop)
profileTrigger.setAttribute('aria-controls',pop.id)
function hideProfile(){
 pop.hidden=true
 profileTrigger.setAttribute('aria-expanded','false')
}
function showProfile(){
 if(!me||modal.open)return
 pop.hidden=false
 profileTrigger.setAttribute('aria-expanded','true')
}
// Replacing the header after navigation can cause a synthetic pointerenter over
// a stationary mouse. Only real movement should reopen the hover menu.
let suppressHover=false
profileTrigger.addEventListener('pointermove',ev=>{
 if(ev.pointerType==='mouse'&&!suppressHover&&pop.hidden)showProfile()
})
profileTrigger.addEventListener('pointerleave',()=>{suppressHover=false})
profileWrap.addEventListener('pointerleave',ev=>{if(ev.pointerType==='mouse'&&!pop.contains(document.activeElement))hideProfile()})
profileTrigger.addEventListener('click',ev=>{
 if(!me)return
 ev.stopPropagation()
 if(ev.detail&&ev.pointerType==='mouse'){
  suppressHover=true
  hideProfile()
  return go('account')
 }
 if(pop.hidden)showProfile()
 else hideProfile()
})
profileTrigger.addEventListener('keydown',ev=>{
 if(ev.key==='ArrowDown'&&me){ev.preventDefault();showProfile();pop.querySelector('button').focus()}
})
profileWrap.addEventListener('focusout',ev=>{if(!profileWrap.contains(ev.relatedTarget))hideProfile()})
document.addEventListener('pointerdown',ev=>{if(!profileWrap.contains(ev.target))hideProfile()})
document.addEventListener('keydown',ev=>{
 if(ev.key==='Escape'&&!pop.hidden){hideProfile();profileTrigger.focus()}
})
pop.addEventListener('click',ev=>{if(ev.target.closest('button'))hideProfile()})
function profileMenu(){
 hideProfile()
 pop.innerHTML=me?'<div class="menuName">'+avatar(me)+'<div><b>'+esc(me.name)+'</b><small>'+mailLabel()+'</small></div></div>'+
 btn('account',icon('user')+'Мой профиль')+btn('finance',icon('crown')+'Подписка и доход')+btn('plans',icon('ticket')+'Мои билеты')+
 (staffEvents().length?btn('doorList',icon('scan')+'Контроль входа','mailLink'):'')+
 btn('likes',icon('heart')+'Избранное')+btn('circle',icon('user')+'Друзья')+((offline?!me.demoVerified&&!me.admin:!state.room&&!me.verified)?btn('verifyMail','Подтвердить почту','mailLink'):'')+
 btn('logout','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 4H4v16h6M10 12h11m-5-5 5 5-5 5"/></svg>Выйти из профиля'):''
}
function mailLabel(){
 if(state.room)return me.admin?'Ведущий теста':'Временный профиль'
 if(offline)return me.demoVerified?'Демо · код проверен':'Локальный аккаунт'
 return me.verified?'✓ Почта подтверждена':'Почта не подтверждена'
}

let passTab='all'
const inSchedule=e=>e.ticket||e.helper||e.incoming?.length||e.queued||e.waiting||e.joined||e.application||hosted(e)
function planGroup(e){
 if(e.status==='canceled'||e.status==='rejected'||e.used)return 'past'
 if(e.refund===1||e.waiting)return 'pending'
 if(gateEnd(e)<=Date.now())return 'past'
 if(hosted(e)||e.helper)return 'host'
 if(e.ticket&&!passStatus(e))return 'pass'
 return e.date<=Date.now()||e.application==='rejected'?'past':'pending'
}
function planLabel(e,type){
 if(e.status==='canceled')return 'Событие отменено'
 if(e.used)return 'Вход отмечен'
 if(e.status!=='approved')return statusText[e.status]||'Уточните статус'
 if(e.refund===1)return 'Возврат на проверке'
 if(type==='past')return e.application==='rejected'?'Заявка отклонена':'Событие прошло'
 if(type==='host')return hosted(e)?'Организатор':'Соорганизатор'
 if(type==='pass')return e.sent?'Ожидает принятия подарка':e.date<=Date.now()?'Уже началось':'Билет оформлен'
 if(e.waiting)return 'Ожидает оплаты'
 if(e.incoming?.length)return 'Вам подарили билет'
 if(e.queued)return e.remaining?'Появились места':'Лист ожидания'
 if(e.application==='accepted')return 'Заявка одобрена'
 return 'Заявка на рассмотрении'
}
function sameEvening(e){
 // Only compare actual start times. Event lengths and travel times are unknown.
 return state.events.filter(other=>other.id!==e.id&&other.ticket&&!passStatus(other)&&
  Math.abs(other.date-e.date)<7200000).sort((a,b)=>Math.abs(a.date-e.date)-Math.abs(b.date-e.date))[0]
}
function timingNote(e){
 const other=sameEvening(e)
 if(!other)return ''
 return '<p class="timingNote">'+icon('clock')+'<span>Между началами меньше двух часов. У вас есть билет на «'+esc(other.title)+'» · '+date(other.date)+'.</span></p>'
}
function localDay(t){
 const tomorrow=new Date();tomorrow.setDate(tomorrow.getDate()+1)
 return dayKey(t)===dayKey(Date.now())?'Сегодня':dayKey(t)===dayKey(tomorrow)?'Завтра':new Date(t).toLocaleDateString('ru',{weekday:'long'})
}
function itinerary(e,type){
 const live=type==='pass',owner=hosted(e)
 const stamp=new Date(e.date)
 const clock=stamp.toLocaleTimeString('ru',{hour:'2-digit',minute:'2-digit'})
 const day=stamp.toLocaleDateString('ru',{day:'numeric',month:'long',year:stamp.getFullYear()===new Date().getFullYear()?undefined:'numeric'})
 const pin=e.lat!=null&&e.lng!=null
 const place=esc(e.city)+' · '+esc(e.place)
 const tools=[
  live&&btn('expandPass',icon('code')+'Открыть QR','primary',e.id),
  type==='host'&&owner&&e.status==='approved'&&btn('guests',icon('scan')+'Контроль входа','primary',e.id),
  canMeet(e)&&btn('attendees',icon('users')+'Кто на месте','',e.id),
  (e.joined||owner)&&e.status==='approved'&&btn('chat',icon('talk')+'Чат'+(e.unread?' · '+e.unread:''),'',e.id),
  (live||type==='host')&&published(e)&&btn('ics',icon('calendar')+'В календарь','',e.id),
  btn('detail',type==='pending'?'К событию':'Подробнее',type==='pending'?'primary':'',e.id)
 ].filter(Boolean).join('')
 return `<article class="tripCard" data-group="${type}">
 <div class="tripArt">${artwork(e)}<span>${esc(planLabel(e,type))}</span></div>
 <div class="tripInfo">
 <div class="tripTime"><strong>${clock}</strong><span>${localDay(e.date)}, ${day}</span></div>
 <h3>${esc(e.title)}</h3>
 ${pin?btn('location',icon('pin')+'<span>'+place+'</span>','tripPlace clear',e.id):'<div class="tripPlace">'+icon('pin')+'<span>'+place+'</span></div>'}
 <div class="tripFare">${esc(e.genre)}${e.ticket?' · '+esc(passFare(e)):''}</div>
 </div><div class="tripTools">${tools}</div></article>`
}
function wallet(events){
 const groups={pass:[],pending:[],host:[],past:[]}
 for(const e of events)groups[planGroup(e)].push(e)
 const tabs=[['all','Все'],['pass','Билеты'],['pending','Заявки'],['host','Организация'],['past','Архив']]
  .filter(([k])=>['all','pass','past',passTab].includes(k)||groups[k].length)
 const labels={pass:'Для входа',pending:'Заявки и ожидание',host:'Мои события',past:'Архив'}
 const filtered=category||period||cost||chosen||$('#query').value.trim()||$('#city').value||passTab!=='all'
 let html=surveyList(events)+'<div class="tripTabs" role="group" aria-label="Статус события">'+tabs.map(([k,t])=>`<button data-do="passTab" data-id="${k}" aria-pressed="${passTab===k}">${t}<span>${k==='all'?events.length:groups[k].length}</span></button>`).join('')+'</div>'
 const keys=Object.keys(groups).filter(k=>groups[k].length&&(passTab==='all'||passTab===k))
 if(!keys.length)return html+'<div class="tripBlank">'+icon('ticket')+'<h3>'+(filtered?'Ничего не найдено':'Здесь появятся ваши билеты')+'</h3>'+(filtered?btn('allPlans','Показать все планы','primary'):btn('home','Выбрать событие','primary'))+'</div>'
 for(const k of keys){
  const list=groups[k].sort((a,b)=>k==='past'?b.date-a.date:a.date-b.date)
  html+='<section class="tripList" aria-label="'+labels[k]+'">'+(keys.length>1?'<h3>'+labels[k]+'</h3>':'')+list.map(e=>itinerary(e,k)).join('')+'</section>'
 }
 return html
}

function ticketShortcut(events){
 const stamp=Date.now()
 const next=events.filter(e=>e.ticket&&!passStatus(e)).sort((a,b)=>Math.abs(a.date-stamp)-Math.abs(b.date-stamp))[0]
 if(!next)return ''
 return '<div class="nextPass"><div><small>Ближайший билет · '+date(next.date,true)+'</small><b>'+esc(next.title)+'</b></div>'+btn('expandPass',icon('ticket')+' Открыть QR-код','primary',next.id)+'</div>'
}
function render(){
 if(mapInstance){mapInstance.off('moveend');mapInstance.remove();mapInstance=null}
 profileMenu()
 page.setAttribute('aria-busy','false')
 $('#account').setAttribute('aria-label',me?'Профиль · '+me.name:'Войти')
 $('#account').innerHTML=me?avatar(me)+'<span>'+esc(me.name)+'</span>':icon('user')+' Войти'
 $('#dock').innerHTML=[['home','spark','Афиша'],['map','pin','Карта'],['likes','heart','Избранное'],['plans','ticket','Билеты'],['account','user','Профиль']].map(([key,i,t])=>btn(key,icon(i)+t,section===key?'selected':'')).join('')
 $('#dock .selected')?.setAttribute('aria-current','page')
 const count=state.events.filter(e=>e.ticket&&!passStatus(e)).length
 if(count)$('#dock [data-do=plans]').insertAdjacentHTML('beforeend','<small class="dockCount">'+count+'</small>')
 const links=[['home',icon('grid')+'Афиша'],['venues',icon('venue')+'Площадки'],['map',icon('pin')+'Карта'],['likes',icon('heart')+'Избранное'],['plans',icon('ticket')+'Мои билеты']]
 links.push(['chats',icon('talk')+'Чаты'])
 if(me?.admin)links.push(['admin','Админка'])
 $('nav').innerHTML=links.map(([k,label])=>btn(k,label,k===section?'selected':'')).join('')+
  btn('plan',icon('crown')+'Подписка','plus')+btn('create','＋ Создать событие','mobileNew')
 updateCount()
 $('#query').placeholder=section==='plans'?'Поиск в моих билетах':section==='venues'?'Площадка, город, событие':section==='map'?'Поиск на карте':'Событие, клуб или город'
 if(section==='venues')return venues()
 if(section==='finance')return financePage()
 if(section==='account')return profile()
 if(section==='admin')return admin()
 let events=section==='plans'?state.events.filter(inSchedule):section==='map'?mapEvents():visible().filter(e=>section!=='likes'||e.liked)
 const city=$('#city').value,q=$('#query').value.trim().toLowerCase()
 const terms=searchText(q).split(' ')
 const matches=e=>{
  if(!q)return true
  const hay=searchText([e.city,e.place,e.genre,e.title,e.host].join(' '))
  return terms.every(t=>hay.includes(t))
 }
 if(city)events=events.filter(e=>e.city===city)

 const day=n=>{const t=new Date();t.setDate(t.getDate()+n);return t.setHours(0,0,0,0)}
 const weekend=(6-new Date().getDay())%7
 events=events.filter(e=>(!category||category===e.genre)&&matches(e)
  &&(!period||(period===3?e.date>=day(weekend===6?-1:weekend)&&e.date<day(weekend===6?1:weekend+2):e.date>=day(period-1)&&e.date<day(period))))
 events=events.filter(e=>!cost||(cost===1?!e.price:cost===2?startPrice(e)<=500:startPrice(e)>500))
 if(section==='map')return displayMap(chosen?events.filter(e=>dayKey(e.date)===chosen):events)
 if(section==='home'&&seatsOnly)events=events.filter(e=>e.remaining>0)
 if(filterMode==='tonight')events=events.filter(e=>e.date<day(1)&&new Date(e.date).getHours()>=18)
 let advice=''
 if(filterMode==='mine'){
  events=personalized()?suggestions(events.filter(e=>!skippedShows.has(e.id))):events.filter(e=>!e.joined&&!hosted(e)&&e.remaining>0)
  advice=!personalized()?'Подбор по интересам выключен. Показаны доступные встречи. '+btn('privacyCenter','Настроить подбор','clear link'):events[0]?.reason?'Сначала самые близкие совпадения. Учитываем интересы, избранное и подписки.':'Пока нет совпадений. Добавляйте события в избранное, чтобы настроить подборку. А пока — ближайшие встречи со свободными местами.'
 }
 if(filterMode==='mine'){
  if(personalized()&&skippedShows.size)advice+=' '+btn('restoreShows','Вернуть скрытые · '+skippedShows.size,'clear link')
  if(me&&personalized())advice+=' '+btn('edit','Изменить интересы','clear link')
 }
 if(filterMode==='near')events=events.filter(e=>nearbyIds.has(e.id))
 if(filterMode==='free')events=events.filter(e=>!e.price&&e.remaining>0)
 if(filterMode==='last')events=events.filter(e=>e.remaining>0&&e.remaining<=Math.max(3,Math.ceil(e.cap/10)))
 if(filterMode==='games')events=events.filter(e=>['Настолки','Квизы','Квартирники'].includes(e.genre))
 if(filterMode==='company')events=events.filter(e=>e.companions>0)
 if(filterMode==='hot')events=events.filter(e=>e.cap>e.remaining||e.companions>0)
 const base=events
 if(chosen)events=events.filter(e=>dayKey(e.date)===chosen)
 if(section==='home'&&orderBy!=='date'){
  events=[...events].sort(compareShows)
 }
 const coverPriority=e=>e.demo&&e.art===0?2:e.demo&&e.art===1?1:0
 const featured=events.filter(e=>e.title.length<=32).sort((a,b)=>
  Number(!!b.promoted)-Number(!!a.promoted)||coverPriority(b)-coverPriority(a)||
  (b.cap-b.remaining)-(a.cap-a.remaining)).slice(0,8)
 let hero=''
 if(filterMode==='all'&&section==='home'&&!q&&!category&&!period&&!chosen&&!cost&&orderBy==='date'&&!seatsOnly&&featured.length){
  hero='<div class="hero showcase" role="region" aria-label="В центре внимания">'+featurePair(featured)+'</div>'
 }
 const heading={home:q?'Результаты':'Афиша событий',plans:'Мои билеты',likes:'Избранное'}[section]
 const home=section==='home',focus=home||section==='plans'
 const activeFilters=[category,cost,period,home&&seatsOnly,home&&orderBy!=='date',filterMode!=='all'].filter(Boolean).length
 const view=home?'<div class="layoutSwitch">'+['grid','list'].map((sym,i)=>'<button data-do="layout" data-id="'+i+'" aria-pressed="'+(Boolean(i)===byDay)+'" aria-label="'+(i?'Лента по дням':'Карточки')+'">'+icon(sym)+'</button>').join('')+'</div>':''
 const picker=focus?'<label class="datePick">'+icon('calendar')+'<span>'+(chosen?shortDate(chosen+'T12:00'):'Календарь')+'</span><input type="date" id="exact" aria-label="Выбрать дату" value="'+chosen+'"></label>':''
 page.innerHTML='<div class="bar title agendaTitle"><h2>'+heading+'</h2><div class="agendaActions">'+
 (home?btn('random',icon('spark')+'<span>Удиви меня</span>','surprise'):'')+picker+
 btn('mobileFilters',icon('sliders')+'<span>Фильтры</span>'+(activeFilters?' · '+activeFilters:''),'filterToggle')+view+'</div></div>'+
 (home?'<div class="mobileRail">'+btn('quickNav',icon('grid')+' Все разделы')+btn('layout',icon(byDay?'grid':'list')+(byDay?' Карточки':' По дням'),'',Number(!byDay))+'</div>':'')+
 (q?'<div class="searchSummary" role="status"><b>Найдено · '+events.length+'</b>'+btn('resetSearch','Сбросить поиск ×','clear')+'</div>':'')+
 (focus?calendar(base):'')+
 (home?browseBar():'')+
 '<div hidden><select id="type">'+['Все форматы',...genres.slice(6),...genres.slice(0,6)].map((g,i)=>'<option '+(category===g?'selected':'')+'>'+g+'</option>').join('')+'</select>'+
 '<select id="cost">'+['Любая цена','Бесплатно','До 500 ₽','Дороже 500 ₽'].map((v,i)=>'<option '+(cost===i?'selected':'')+'>'+v+'</option>').join('')+'</select>'+
 '<select id="period">'+['Все даты','Сегодня','Завтра','Выходные'].map((v,i)=>'<option '+(period===i?'selected':'')+'>'+v+'</option>').join('')+'</select></div>'+
 (activeFilters||chosen||filterMode!=='all'?'<div class="applied">'+[category,home&&seatsOnly&&'Есть места',home&&orderBy!=='date'&&sortNames[orderBy],filterMode!=='all'&&collections[filterMode],cost&&['','Бесплатно','До 500 ₽','Дороже 500 ₽'][cost],period&&['','Сегодня','Завтра','Выходные'][period],chosen&&shortDate(chosen+'T12:00')].filter(Boolean).map(s=>'<span>'+esc(s)+'</span>').join('')+btn('clearFilters','Сбросить ×','clear')+'</div>':'')+
 (section==='plans'?wallet(events):section==='home'&&filterMode==='all'&&!q&&!chosen&&!period&&!category&&!cost?ticketShortcut(state.events):'')+
 
 (advice?'<p class="localHint">'+advice+'</p>':'')+hero+(section==='plans'?'':home&&!byDay?'<div class="posters">'+grid(events)+'</div>':focus?'<div class="feed">'+timeline(events)+'</div>':grid(events))
 if(section==='home'&&!chosen&&!q&&!category&&!period&&!cost&&!city&&filterMode==='all'&&state.recaps?.length)page.insertAdjacentHTML('beforeend','<h3 class="stamp">Фото и отзывы</h3><div class="grid">'+state.recaps.map(p=>postCard({...p,name:p.title+' · '+p.name})).join('')+'</div>')
 if(section==='home'&&!city&&!q&&!category&&!chosen&&!period&&!cost&&filterMode==='all'&&state.stories?.some(s=>s.approved))page.insertAdjacentHTML('beforeend','<h3 class="stamp">Как это было</h3><div class="grid">'+state.stories.filter(s=>s.approved).map(s=>btn('stories',artwork({...s,genre:'История'})+'<strong>'+esc(s.title)+'</strong>','open',s.id)).join('')+'</div>')
 if(section==='home')page.querySelector('[data-do=random]').onclick=ev=>{
  ev.stopPropagation()
  const pool=events.filter(e=>e.remaining>0&&!e.joined&&!hosted(e))
  if(!pool.length)return notify('Нет доступных событий. Измените фильтры.')
  details(pool[Math.floor(Math.random()*pool.length)])
 }
 $('#period').onchange=e=>{period=e.target.selectedIndex;chosen='';render()}
 $('#type').onchange=e=>{category=e.target.selectedIndex?e.target.value:'';render()}
 $('#cost').onchange=e=>{cost=e.target.selectedIndex;render()}
 if(focus){
  $('#exact').onclick=ev=>{try{ev.target.showPicker()}catch{}}
  $('#exact').onchange=e=>{chosen=e.target.value;period=0;render()}
  const tab=$('.tripTabs [aria-pressed=true]')
  if(tab)tab.parentElement.scrollLeft=Math.max(0,tab.offsetLeft-tab.parentElement.clientWidth/2+tab.offsetWidth/2)
  const current=$('.days .on')
  if(current)current.parentElement.scrollLeft=current.offsetLeft-current.parentElement.clientWidth/2+current.offsetWidth/2
  if(home){
   bindShowcase(featured)
   const activeChip=$('.formats .active')
   if(activeChip)activeChip.parentElement.scrollLeft=Math.max(0,activeChip.offsetLeft-activeChip.parentElement.clientWidth/2+activeChip.offsetWidth/2)
  }

 }
}
function passStatus(e){
 if(e.used)return 'Вход отмечен'
 if(e.refund===1)return 'Возврат на проверке'
 if(!e.ticket||e.status!=='approved'||gateEnd(e)<=Date.now())return 'Билет недействителен'
 return ''
}
function passFare(e){
 const price=e.demoAmount??e.amount
 return (offline||e.demo?'Демо · ':'')+(price?(e.tier||'Standard')+' · '+price+' ₽':'Бесплатно')
}
function admission(e,expanded=false,skin=passSkin()){
 const label=passStatus(e)
 const cover=e.poster?'<img class="posterFile" alt="" src="'+(offline?esc(e.poster):'/poster/'+e.id)+'">':eventPhoto(e)
 return '<section class="ticket" data-pass-id="'+e.id+'" data-skin="'+skin+'"><div class="passCover">'+cover+'<div><b>TUSA <i>VIP</i></b><small>'+esc(passFare(e))+'</small><h3>'+esc(e.title)+'</h3></div></div>'+
 '<div class="stub"><b>'+date(e.date,true)+'</b><br>'+esc(e.city)+' · '+esc(e.place)+'</div>'+
 (label?'<h3>'+label+'</h3>':qr(e.ticket)+'<code>'+esc(e.ticket)+'</code><p>Покажите на входе · 1 гость</p>'+
 (expanded?'':btn('expandPass','Развернуть QR-код','wide',e.id)))+'</section>'
}
function saveTicket(e,sampleIndex=null){
 const sample=sampleIndex!==null
 if(sample){
  const guest=offline&&hosted(e)&&e.status==='approved'&&e.demoGuests?.[sampleIndex]
  if(!guest||!/^DEMO-[A-F0-9]{24}$/.test(guest.code))return notify('Демобилет недоступен')
  e={...e,ticket:guest.code,sampleName:guest.name,tier:guest.tier}
 }else if(!e||passStatus(e))return notify('Обновите билет')
 const c=document.createElement('canvas')
 c.width=960;c.height=1500
 const ctx=c.getContext('2d')
 function block(color,x,y,w,h){ctx.fillStyle=color;ctx.fillRect(x,y,w,h)}
 function line(text,y,size,color='#161520'){
  ctx.fillStyle=color;ctx.font='bold '+size+'px Arial';ctx.textAlign='center'
  ctx.fillText(text,480,y,856)
 }
 block('#101018',0,0,960,1500)
 const tint=skinColors()[content.querySelector('.ticket')?.dataset.skin||passSkin()]
 block(tint,32,32,896,363)
 for(let x=45;x<920;x+=24)block('#161520',x,391,13,4)
 line(sample?'TUSA  /  ДЕМО     ·     '+e.sampleName+'     /     '+e.tier:'TUSA VIP     /     '+passFare(e),110,32)
 line(e.title,204,62)
 line(date(e.date,true),282,42)
 line(sample?'Репетиция входа   /   Вымышленный гость':e.city+' · '+e.place,347,32)
 block('#fafaf7',32,395,896,1073)
 block(tint,32,1448,896,20)
 const q=qrcode(0,'M')
 q.addData(e.ticket);q.make()
 const n=q.getModuleCount(),size=Math.floor(830/(n+8)),left=Math.floor((960-n*size)/2)
 block('#fff',65,434,830,830)
 for(let row=0;row<n;row++)for(let col=0;col<n;col++)
  if(q.isDark(row,col))block('#000',left+col*size,369+left+row*size,size,size)
 line(e.ticket,1335,34)
 line(sample?'Тестовый QR   ·   Не даёт права прохода на мероприятие':'1 гость  ·  Покажите на входе  ·  Не пересылайте билет',1412,27)
 const link=document.createElement('a')
 link.href=c.toDataURL('image/png');link.download=sample?'TUSA-demo-'+e.id+'-'+(sampleIndex+1)+'.png':'TUSA-ticket-'+e.id+'.png';link.click()
}
function meeting(e){
 const current=Number(e.company||0)
 let text='<div class="box meetupBox"><h3>Идём вместе</h3>'
 if(!e.joined)return text+'<p>Ищут компанию у входа · '+(e.companions||0)+'. Получите билет и выберите время встречи.</p></div>'
 const when=i=>new Date(e.date-i*900000).toLocaleTimeString('ru',{hour:'2-digit',minute:'2-digit'})
 text+='<p>Встречаемся у входа. Выберите, за сколько минут до начала прийти. Ваше имя увидит только ваша группа.</p><div class="meetOptions">'
 for(const slot of [3,2,1]){
  const n=e.meetCounts?.[slot-1]??Number(current===slot)
  text+=btn('meetSlot','<b>'+when(slot)+'</b><small>−'+15*slot+' мин</small><small>Идут · '+n+'</small>',slot===current?'chosenSlot':'',slot).replace('data-do=', 'data-event="'+e.id+'" aria-pressed="'+(current===slot)+'" data-do=')
 }
 text+='</div>'
 if(current)text+='<p><b>Ваша встреча · '+date(e.date-current*900000,true)+'</b><br>'+esc(e.group?.join(' · '))+'</p>'+btn('meetLeave','Покинуть группу','wide',e.id)
 return text+'</div>'
}
const skippedShows=new Set()
function explainMatch(id){
 const e=eventBy(id)
 if(!e||!personalized())return privacyCenter()
 const match=suggestions([e])[0]
 show('<h2>Почему это событие</h2><p>'+esc(e.title)+'</p><div class="matchReasons">'+
  (match?.reasons?.map(([reason,n])=>'<p><span>'+esc(reason)+'</span><b>+'+n+'</b></p>').join('')||'<p>Подходящих совпадений пока нет. Встреча доступна для записи.</p>')+
  '</div><p class="localHint">Сначала идут события с большим числом баллов, при равенстве — ближайшие по времени. Сортировку можно изменить в фильтрах.</p>'+
  btn('detail','К событию','primary wide',id)+btn('skipShow','Скрыть из подборки до выхода','wide',id)+
  (me?btn('edit','Изменить интересы','wide'):'')+btn('privacyCenter','Настройки подбора','wide'))
}
function suggestions(events){
 const words=str=>String(str||'').toLowerCase().replaceAll('ё','е').split(/[^а-яa-z0-9]+/).filter(t=>t.length>=3)
 const interests=[...new Set(words([me?.interests,state.prefs?.styles].join(' ')))]
 const liked=new Set(state.events.filter(e=>e.liked||e.joined).map(e=>e.genre))
 const themes=[
  ['Вечеринки','Фестивали','Хаус','Техно','На крыше'],
  ['Квартирники','Концерты','Фестивали'],
  ['Настолки','Квизы','Знакомства']
 ]
 const pool=events.filter(e=>!e.joined&&!hosted(e)&&e.remaining>0)
 const ranked=pool.map(e=>{
  const tokens=words([e.genre,e.title,e.description].join(' '))
  const hits=interests.filter(w=>tokens.includes(w))
  const following=state.following?.includes(e.owner)
  const similar=liked.has(e.genre)
  const related=themes.some(group=>group.includes(e.genre)&&group.some(g=>liked.has(g)))
  const reasons=[]
  if(following)reasons.push(['Подписка на организатора',5])
  if(similar)reasons.push(['Знакомый формат · '+e.genre,2])
  else if(related)reasons.push(['Похожий формат · '+e.genre,1])
  if(hits.length)reasons.push(['Ваши интересы · '+hits.slice(0,2).join(', '),Math.min(4,hits.length*2)])
  return {...e,reasons,reason:reasons[0]?.[0],score:reasons.reduce((s,r)=>s+r[1],0)}
 }).filter(e=>e.score).sort((a,b)=>b.score-a.score||a.date-b.date)
 return ranked.length?ranked:pool.sort((a,b)=>a.date-b.date)
}
function details(e){
 if(!e)return notify('Событие больше недоступно')
 if(me&&!offline&&!hosted(e)&&published(e))request('view',{id:e.id}).catch(()=>{})
 const host={id:e.owner,name:e.host,photo:e.photo,color:e.color}
 let controls=''
 if(hosted(e)&&['rejected','pending'].includes(e.status))controls+=btn('revise','Изменить заявку','primary wide',e.id)
 if(hosted(e)&&e.status==='approved')controls+=btn('guests','Контроль входа и гости','primary wide',e.id)
 if(published(e)&&!hosted(e)){
  controls=e.joined?btn('leave','Отменить запись','wide',e.id):e.remaining?btn('join','Я иду · Бесплатно','primary wide',e.id)+'<small>Создатель события увидит имя в списке гостей. Чат события откроется после оформления.</small>':'<p>Свободных мест нет</p>'
 }
 if(published(e)&&!hosted(e)&&!e.joined&&!e.waiting&&!e.remaining)e={...e,sold:true}
 if(e.ticket)controls=admission(e)
 else if(e.price&&published(e)&&!hosted(e)){
  if(!me)controls=btn('resumeEvent','Войти для покупки · '+money(e),'primary wide',e.id)
  else if(offline||e.demo)controls=e.joined?btn("leave","Отменить демозапись","wide",e.id):btn('purchase','Демо · Получить билет '+(startPrice(e)===e.price?'за ':'')+money(e),'primary wide',e.id)+'<small>Без списания денег</small>'
  else if(state.live&&!e.seller)controls='<p>Продажи приостановлены до проверки реквизитов продавца.</p>'
  else if(!state.payments)controls='<p>Билет · '+money(e)+' · Приём платежей пока не подключён</p>'
  else controls=e.waiting?'<p>Ожидает оплаты · '+esc(e.tier)+' · '+e.amount+' ₽</p>'+btn('check','Проверить оплату','primary wide',e.id)+btn('buy','Продолжить оплату','wide',e.id):e.remaining?btn('purchase','Купить билет · '+money(e),'primary wide',e.id):'Распродано'
 }
 if(e.sold)controls='<p>Все места заняты. Уведомим о свободном месте без автоматической брони.</p>'+btn(e.queued?'unqueue':'queue',e.queued?'Покинуть лист ожидания':'Встать в лист ожидания','primary wide',e.id)
 else if(e.queued)controls+=btn('unqueue','Отключить ожидание','wide',e.id)
 if(me?.admin&&e.status==='pending'&&e.date>Date.now())controls+='<div class="box">Мест '+e.cap+' из '+(e.capacity||'не указано')+'<p>'+esc(e.flags||(!e.capacity?'Требуется новая заявка':'Проверьте адрес и условия допуска'))+'</p></div>'+btn('approve','Опубликовать','primary wide',e.id)+btn('reject','Отклонить','wide danger',e.id)
 if(published(e)&&e.approval&&!e.joined&&!hosted(e)&&!e.waiting&&e.application!=='accepted')
  controls=e.application?'<p>'+(e.application==='pending'?'На рассмотрении':'Заявка отклонена')+'</p>':btn('apply','Подать заявку','primary wide',e.id)
 if(offline&&me?.admin&&published(e)&&!hosted(e))controls='<p>Для оформления билета вернитесь к участнику.</p>'+btn('demo','Вернуться к участнику','wide')
 if(published(e)&&hosted(e)){
  controls+=btn('editLive',e.revision?'Правки на проверке · изменить':'Изменить событие','wide',e.id)
  for(const a of e.requests||[])controls+='<div class="box">'+esc(a.name)+'<br>'+btn('accept','Одобрить','primary',e.id+'-'+a.user)+btn('decline','Отказать','',e.id+'-'+a.user)+'</div>'
 }
 if(me?.admin&&e.revision){
  const r=e.revision
  controls+='<div class="box"><h3>Новая редакция</h3>'+esc(r.title)+' · '+date(r.date,true)+' · '+esc(r.place)+' · вместимость '+(r.capacity||'не указана')+'<p>'+esc(r.description)+'</p>'+btn('publishEdit','Принять','primary',e.id)+btn('denyEdit','Отклонить','',e.id)+'</div>'
 }
 if((me?.admin||hosted(e))&&['pending','approved','scheduled'].includes(e.status)&&e.date>Date.now())controls+=btn('cancel','Отменить событие','wide danger',e.id)
 if(canMeet(e))controls=btn('attendees',icon('users')+' Кто на месте','wide',e.id)+controls
 if(e.status==='approved'&&(e.joined||hosted(e)||me?.admin))controls=btn('chat','Чат события','primary wide',e.id)+controls
 const live=published(e)
 const heroArt=e.demo&&!e.poster&&e.genre==='Вечеринки'&&e.art===0?' pulseHead':e.demo&&!e.poster&&e.art===1&&e.genre==='Фестивали'?' solarHead':''
 const day=new Date(e.date).toLocaleDateString('ru-RU',{weekday:'long',day:'numeric',month:'long',year:'numeric'})
 const time=new Date(e.date).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})
 show(`<div class="eventHead${heroArt}">${artwork(e)}<h2>${esc(e.title)}</h2></div>
 <div class="eventFacts"><b>${icon('calendar')}<span>${day} · ${time}</span></b><span>${icon('pin')}${esc(e.city)} · ${esc(e.place)}</span></div>
 <div class="spotsLine"><span>${icon('ticket')}${live?(e.remaining?'Свободно '+e.remaining+' из '+e.cap:'Мест нет'):esc(statusText[e.status])}</span>
 ${e.demo?'<small>Демо · без списаний</small>':''}</div>
 ${sellerBox(e.seller)}
 ${me&&live&&!hosted(e)&&!e.joined?timingNote(e):''}
 ${controls}
 <div class="eventLinks">${live?btn('shareEvent',icon('up')+'Поделиться','shareEvent',e.id):''}
 ${e.lat!=null&&e.lng!=null?btn('location',icon('pin')+'На карте','',e.id):''}
 ${!e.private&&live?btn('venue',icon('venue')+'Площадка','',e.id):''}
 </div>
 <div class="showIntro"><h3>О событии</h3><p>${esc(e.description)}</p>${e.demo?'<small>Демособытие. Реальная встреча не проводится.</small>':''}</div>${program(e)}
 ${Array.from({length:offline?e.slides?.length||0:e.slideCount||0},(_,i)=>'<img alt="Фото события" class="slideImage" src="'+(offline?esc(e.slides[i]):'/slide/'+e.id+'/'+i)+'">').join('')}
 <div class="row hostLine">${avatar(host)}<div class="break"><small>Организатор</small><br>${esc(e.host)}${e.handle?' · @'+esc(e.handle):''}</div></div>
 ${e.bio?'<p class="muted">'+esc(e.bio)+'</p>':''}
 ${e.owner?btn('hostPage','Страница организатора','wide',e.id):''}
 <p class="danger">${esc(e.reason)}</p>`+management(e)+extraDetails(e))
}
const input=(title,name,value='',limit=60,type='text',extra='required')=>`<label>${title}<input type="${type}" name="${name}" maxlength="${limit}" value="${esc(value)}" ${extra}></label>`
const submit=label=>'<button class="primary" type="submit">'+label+'</button>'
const acceptanceNames={discover:'Показ в поиске компании',discoverOff:'Выход из поиска компании',adult:'Возраст 18+',terms:'Условия использования',privacy:'Ознакомление с политикой',publish:'Публикация данных профиля',hide:'Скрытие данных профиля',sale:'Условия покупки',attendance:'Добровольный показ имени на встрече'}
function legalLink(key,label){
 return offline?'':'<a class="docLink" href="/legal/'+esc(key)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+' ↗</a>'
}
function policies(keys=null){
 const pack=legalPack
 if(!pack)return '<p>Документы временно недоступны</p>'
 return '<div class="policy"><p class="revision">'+(offline?'Локальная демонстрация':pack.approved?'Документы':'Проекты документов')+' · редакция '+esc(pack.revision)+'</p>'+
 '<p>'+esc(pack.operator||(offline?'Без реальных покупок. Не вводите личные данные.':'Реквизиты оператора для запуска пока не указаны.'))+(pack.contact?'<br>Для обращений · '+esc(pack.contact):'')+'</p>'+
 pack.items.filter(item=>!keys||keys.includes(item.id)).map(item=>'<details><summary>'+esc(item.title)+'</summary><p class="docText">'+esc(item.body)+'</p>'+legalLink(item.id,'Открыть отдельно')+'</details>').join('')+
 (offline?'':legalLink('','Все документы').replace('/legal/','/legal'))+'</div>'
}
function sellerBox(s){
 return s?'<details class="rules seller"><summary>Продавец · '+esc(s.company)+'</summary><p>ИНН '+esc(s.inn)+(s.registry==='НПД'?' · Самозанятый':' · ОГРН / ОГРНИП '+esc(s.registry))+'</p><p>'+esc(s.address)+'<br>'+esc(s.hours)+'<br>'+esc(s.contact)+'</p></details>':''
}
function preferenceKey(){return 'tusa-personal-'+(offline?'local':'server')+'-'+(me?.id||'guest')}
function personalized(){
 try{return localStorage.getItem(preferenceKey())==='on'}catch{return false}
}
let streetTiles=false
function profileVisibility(){
 if(!me)return auth()
 const fieldNames={name:'Имя или псевдоним',handle:'Ник',bio:'Описание',photo:'Проверенное фото'}
 const selected=state.publicFields||[]
 const fields=Object.entries(fieldNames).map(([field,label])=>'<label class="choiceRow"><input type="checkbox" name="'+field+'" '+(selected.includes(field)?'checked':'')+'> '+label+'</label>').join('')
 show('<small class="eyebrow">Профиль · доступ для всех</small><h2>Что видно в афише</h2>'+
 '<p>По умолчанию всё скрыто. Публикация не нужна для покупки билетов или поиска компании.</p>'+
 '<form data-form="visibility"><div class="visibilityFields">'+fields+'</div>'+
 '<details class="rules"><summary>Условия публикации</summary>'+policies(['profile'])+'</details>'+
 '<label class="consentLine"><input type="checkbox" name="consent"> Разрешаю показывать выбранные сведения профиля всем посетителям афиши для представления автора или организатора до отзыва. Могу снять отметки здесь в любой момент.</label>'+
 submit('Сохранить выбор')+'</form>'+btn('hidePublic','Скрыть всё','wide')+btn('privacyCenter','Данные и правила','wide clear'))
 const form=$('form[data-form=visibility]')
 form.onchange=()=>{
  const active=Object.keys(fieldNames).some(k=>form.elements[k].checked)
  form.elements.consent.required=active
  form.elements.consent.closest('label').hidden=!active
 }
 form.onchange()
}
function privacyCenter(){
 const history=state.accepted||[]
 show('<h2>Данные и правила</h2><p class="localHint">Настройки этого браузера</p>'+
 '<p class="localHint">Для личной подборки браузер сопоставит интересы и музыкальные жанры с избранным, билетами и подписками. '+legalLink('recommendations','Как это работает')+'</p>'+
 btn('personalize','Подбор по интересам · '+(personalized()?'включён':'выключен'),'wide')+
 (me?btn('profileVisibility','Видимость в афише · '+(state.publicFields?.length?'полей '+state.publicFields.length:'всё скрыто'),'wide'):'')+
 (state.discover?btn('circle','Настроить поиск компании','wide'):'')+
 myShares()+
 (state.streetMaps?'<p class="localHint">Уличная карта передаёт IP и область просмотра в OpenStreetMap. При выходе с карты или запросе геолокации улицы отключаются.</p>'+btn('streetToggle','Уличная карта · '+(streetTiles?'включена':'выключена'),'wide'):'')+
 (me?btn('clearDrafts','Удалить мои черновики на устройстве','wide'):'')+
 (history.length?'<h3>Мои подтверждения</h3>'+history.map(row=>'<p class="localHint">'+esc(acceptanceNames[row.kind]||row.kind)+' · '+esc(row.revision)+' · '+date(row.stamp,true)+'</p>').join(''):'')+policies())
}
function safetyBox(){
 const s=state.safety
 if(!s)return ''
 const labels={approve:'Публикация',reject:'Отклонение',cancel:'Отмена',block:'Блокировка',unblock:'Разблокировка',trust:'Статус организатора',photoOk:'Одобрение фото',photoRemove:'Снятие фото',resolve:'Закрытие жалобы',publishPost:'Публикация отзыва',removePost:'Снятие отзыва',publishStory:'Публикация истории',removeStory:'Снятие истории',adminFactor:'Настройка 2FA',setupFactor:'Начало настройки 2FA',enableFactor:'Подключение 2FA',disableFactor:'Отключение 2FA',erase:'Удаление аккаунта',password:'Смена пароля',processing:'Проверка выплаты',sent:'Выплата отмечена',rejected:'Отказ в выплате',refundSend:'Запрос возврата',refundDeny:'Отказ в возврате',refundCheck:'Проверка возврата'}
 const latest=s.lastBackup?date(s.lastBackup,true):'Копий пока нет'
 const entries=[['База данных','SQLCipher '+s.cipher,true],['HTTPS',s.https?'Настроен адрес':'Локальный режим',s.https],['Вход администраторов',s.mandatory?'Обязательный 2FA':'2FA по выбору',s.mandatory],['Автокопия',s.backupError?'Ошибка проверки':latest,!s.backupError&&s.lastBackup>Date.now()-26*3600000],['Ошибки входа за сутки',s.failures,true],['Заблокировано',s.blocked,true]]
 return '<section class="box safety"><h3>Центр безопасности</h3><div class="safetyRows">'+entries.map(([label,value,ok])=>'<div><small>'+label+'</small><b class="'+(ok?'good':'attention')+'">'+esc(value)+'</b></div>').join('')+'</div><details><summary>Журнал действий</summary>'+s.audit.map(r=>'<p>'+esc(labels[r.action]||r.action)+' · №'+r.actor+(r.subject?' → №'+r.subject:'')+'<br><small>'+date(r.stamp,true)+'</small></p>').join('')+'</details></section>'
}

function auth(signup=false){
 show(`<h2>${signup?'Регистрация':'Вход в TUSA'}</h2>
 ${offline?'<p class="localHint">Аккаунт сохранится только в этом браузере. Для проверки придумайте отдельный пароль.</p>':''}
 <form data-form="${signup?'register':'login'}">
 ${signup?input('Имя или псевдоним','name','',36):''}
 ${input('Электронная почта','email','',254,'email','required autocomplete="email"')}
 ${input('Пароль · от 10 символов','password','',128,'password','required minlength="10" autocomplete="'+(signup?'new':'current')+'-password"')}
 <button type="button" class="clear link" data-do="reveal">Показать пароль</button>
 ${signup?input('Повторите пароль','confirmation','',128,'password','required autocomplete="new-password"'):''}
 ${signup?'<details class="rules"><summary>Условия и обработка данных</summary>'+policies()+'</details><label><input type="checkbox" name="terms" required> Принимаю условия использования</label><label><input type="checkbox" name="privacy" required> Ознакомился с политикой обработки данных</label><label><input type="checkbox" name="adult" required> Мне исполнилось 18 лет</label>':''}
 ${submit(signup?'Зарегистрироваться':'Войти')}</form>`+btn(signup?'login':'register',signup?'Уже есть аккаунт':'Создать аккаунт','wide')+(!signup&&!offline&&state.mail?btn('forgot','Забыли пароль?','wide'):'')+(state.telegram?btn('telegram','Войти через Telegram','wide'):''))
}
function plan(){return me?.until?go('finance'):plans()}
function calendarFile(e,minutes){
 if(!e||!published(e))return error(Error('Событие уже недоступно'))
 if(minutes&&e.date-minutes*60000<=Date.now())return error(Error('Время напоминания уже прошло. Выберите другой вариант.'))
 const alarm=minutes?['BEGIN:VALARM','ACTION:DISPLAY','TRIGGER:-PT'+minutes+'M','DESCRIPTION:TUSA VIP','END:VALARM']:[]
 const stamp=t=>new Date(t).toISOString().replaceAll('-','').replaceAll(':','').split('.')[0]+'Z'
 const clean=v=>v.replaceAll('\\','\\\\').replace(/[;,]/g,c=>'\\'+c).replace(/[\r\n]/g,' ')
 const text=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//TUSA VIP//Pulse//RU','BEGIN:VEVENT','UID:pulse-'+e.id+'@'+(location.hostname||'demo.local'),'DTSTAMP:'+stamp(Date.now()),'DTSTART:'+stamp(e.date),'SUMMARY:'+clean(e.title),'LOCATION:'+clean(e.city+' · '+e.place),...alarm,'END:VEVENT','END:VCALENDAR',''].join('\r\n')
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([text],{type:'text/calendar;charset=utf-8'}))
 link.download='TUSA-'+e.id+'.ics'
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
function management(e){
 let out=''
 if(hosted(e))out+=btn('copyEvent','Создать похожее','wide',e.id)
 if(published(e)){
  if(e.joined||hosted(e))out+=btn('safe','Адрес для близких','wide',e.id)
  if(e.joined||e.helper||hosted(e))out+=btn('ics','Добавить в календарь · .ics','wide',e.id)
  if(e.ticket&&!e.used&&!e.refund&&!offline)out+=e.sent?btn('revoke','Отозвать подарок','wide',e.id):btn('gift','Подарить билет','wide',e.id)
  for(const id of e.incoming||[])out+='<div class="box">Подарок от профиля №'+id+'<p>При принятии получите новый QR. Возврат денег возможен только на счёт плательщика.</p>'+btn('take','Принять','primary',e.id+'-'+id)+btn('refuse','Отклонить','',e.id+'-'+id)+'</div>'
 }
 if(hosted(e)&&!offline){
  if(e.status==='approved'&&e.date+86400000>=Date.now())out+=btn('helper','Добавить соорганизатора','wide',e.id)
  for(const u of e.helpers||[])out+=btn('unhelper','Снять роль · '+esc(u.name),'danger wide',e.id+'-'+u.id)
 }
 if(e.posts?.length)out+='<h3>Фото и отзывы</h3>'+e.posts.map(postCard).join('')
 if(e.status==='approved'&&(hosted(e)||(e.used&&e.date<=Date.now())))out+=btn('post',hosted(e)?'Добавить фото или заметку':'Оставить отзыв','wide',e.id)
 return out
}
function postCard(p){
 return '<article class="box">'+(p.photo?'<img class="galleryShot" loading="lazy" src="'+(offline?esc(p.photo):'/gallery/'+p.id)+'" alt="Фотография события">':'')+'<b>'+esc(p.name||p.title)+'</b><p>'+esc(p.body)+'</p></article>'
}
function dashboard(){
 const totals=state.totals||{}
 const stats=[['Продажи билетов',(totals.tickets||0)+' ₽'],['Подписки',(totals.subscriptions||0)+' ₽'],['Платежи',totals.sales||0],['Уникальные просмотры',state.events.reduce((s,e)=>s+(e.views||0),0)]]
 return operationsPanel()+'<div class="metrics">'+stats.map(([label,n])=>'<div><small>'+label+'</small><h3>'+n+'</h3></div>').join('')+'</div><details class="box"><summary>Фотографии и отзывы · на проверке '+(state.community||[]).filter(p=>!p.approved).length+'</summary>'+(state.community||[]).map(p=>postCard(p)+(p.approved?'':btn('publishPost','Опубликовать','primary',p.id))+btn('removePost','Удалить','danger',p.id)).join('')+'</details>'
}
async function readPicture(file){
 if(!file?.size)return ''
 if(file.size>3000000||!['image/png','image/jpeg','image/webp'].includes(file.type))throw Error('Нужно фото до 3 МБ')
 const url=await new Promise((ok,fail)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=fail;reader.readAsDataURL(file)})
 return offline?url:url.split(',')[1]
}

const transferLabels={requested:'На рассмотрении',processing:'В обработке',sent:'Переведено',rejected:'Отклонено'}
const currency=new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB',minimumFractionDigits:0,maximumFractionDigits:2})
const rub=kopecks=>currency.format(kopecks/100)
const feeLabel=()=>String(state.feeBps/100).replace('.',',')+'%'
const ticketFee=price=>Math.floor((price*state.feeBps+50)/100)

function orderHistory(){
 if(!state.orders?.length)return ''
 const entries=state.orders.map(o=>{
  const label=o.refund===1?'Возврат на проверке':o.refund===2?'Возврат отклонён':payments[o.status]
  const title=o.title||eventBy(o.event)?.title||(o.event?'Событие №'+o.event:'Подписка')
  const verify=o.status==='pending'?btn('checkOrder','Проверить','',o.event||0):o.receipt&&o.status!=='canceled'?btn('receiptCheck','Сверить чек','',o.id):''
  return '<div class="ledgerLine"><div><b>'+esc(title)+' · '+esc(o.tier)+'</b><small>'+date(o.created,true)+' · '+esc(label)+(o.partial?' · частичный возврат '+o.partial+' ₽':'')+'</small>'+(o.receipt&&['paid','refunded'].includes(o.status)?'<small>Чек · '+receiptLabel(o.receipt)+(o.refundReceipt?' · возврат '+receiptLabel(o.refundReceipt):'')+'</small>':'')+'</div><b>'+rub(o.amount*100)+'</b>'+verify+'</div>'
 }).join('')
 return '<details class="box"><summary>История платежей</summary>'+entries+'</details>'
}

function transferRow(t,admin=false){
 let actions=''
 if(admin&&t.owner!==me.id){
  if(t.status==='requested')actions=btn('payoutClaim','Взять в работу','primary',t.id)
  if(t.status==='processing'&&t.operator===me.id)actions=btn('payoutSent','Записать выполненный перевод','primary',t.id)
  if(t.suspended)actions=''
  if(actions||t.suspended&&(!t.operator||t.operator===me.id))actions+=btn('payoutReject','Отклонить','danger',t.id)
 }
 return '<div class="ledgerLine" data-transfer="'+t.id+'"><div><b>№'+t.id+' · '+esc(transferLabels[t.status])+'</b>'+
  (t.suspended?'<p class="paymentWarning">Выплата приостановлена. '+(admin?'Не переводите деньги. Сверьте события и заявку.':'Требуется повторная проверка.')+'</p>':'')+
  (admin?'<small>'+esc(t.name)+' · Профиль №'+t.owner+'</small>':'')+
  '<small>'+date(t.updated,true)+'</small>'+
  (t.reason?'<p>'+esc(t.reason)+'</p>':'')+(t.reference?'<small>Операция '+esc(t.reference)+'</small>':'')+
  '</div><b>'+rub(t.amount)+'</b>'+(actions?'<div class="actions">'+actions+'</div>':'')+'</div>'
}

const releaseStages={
 running:'До окончания встречи',survey:'Собираем отзывы',review:'Ожидает проверки',
 frozen:'Приостановлено администратором',dispute:'Проверяем жалобы или возвраты',
 blocked:'Выплата заблокирована',empty:'Нет суммы к выплате',released:'Допущено к выплате'
}
function surveyList(events){
 return events.filter(e=>e.surveyDue).map(e=>
  '<section class="surveyInvite"><div>'+icon('talk')+'<b>Как прошла встреча?</b><span>'+esc(e.title)+'</span></div>'+
  btn('survey','Ответить','primary',e.id)+'</section>').join('')
}
function survey(e,preview=false){
 if(!preview&&!e?.surveyDue)return notify('Опрос завершён или ответ уже принят')
 show('<section class="guestSurvey"><small>'+icon('talk')+(preview?'Пример опроса · без отправки':'После события')+'</small>'+
  '<h2>Как всё прошло?</h2><p>'+esc(e.title)+'</p>'+
  '<form data-form="afterParty" data-id="'+e.id+'" data-preview="'+Number(preview)+'">'+
  (e.used?'<label><input type="radio" name="answer" value="ok" required> Всё прошло хорошо</label>':
   '<p>Вход по QR не отмечен. Если вас не пустили, сообщите об этом.</p>')+
  '<label><input type="radio" name="answer" value="issue" required> Возникла проблема</label>'+
  '<label><input type="radio" name="answer" value="missed" required> Не удалось пойти</label>'+
  '<div id="issueText" hidden><label>Что случилось?<textarea name="reason" maxlength="270" placeholder="Например, площадка была закрыта"></textarea></label>'+
  '<p>Сообщение увидит администрация. Для возврата денег нужна отдельная заявка.</p></div>'+
  '<small>Ответ можно отправить один раз. Он поможет проверить проведение встречи перед выплатой организатору.</small>'+
  submit(preview?'Посмотреть результат':'Отправить ответ')+'</form></section>')
 const f=$('.guestSurvey form')
 f.onchange=()=>{
  const issue=f.elements.answer.value==='issue'
  $('#issueText').hidden=!issue
  f.elements.reason.required=issue
 }
}
function surveyReceipt(answer,preview){
 show('<h2>'+(preview?'Пример ответа':'Спасибо за ответ')+'</h2><p>'+
  (answer==='issue'?'Жалоба направляется на проверку. Незавершённая выплата по событию приостанавливается.':
   answer==='ok'?'Подтверждение учитывается при проверке события.':'Этот ответ не подтверждает проведение встречи.')+
  '</p>'+(preview?'<p>Это демонстрация. Данные не отправлены.</p>':'')+btn('close','Закрыть','primary wide'))
}
function reviewStatus(r){
 return '<div class="releaseState" data-stage="'+r.stage+'"><b>'+releaseStages[r.stage]+'</b>'+
  '<small>Окончание · '+date(r.finish,true)+'</small>'+
  (['running','survey'].includes(r.stage)?'<small>Проверка с '+date(r.finish+86400000,true)+' при подтверждении гостя. Без ответа — с '+date(r.finish+259200000,true)+'</small>':'')+
  '<small>Подтвердили · '+r.positive+' &nbsp; Сообщили о проблеме · '+r.issues+'</small></div>'
}
function releaseDesk(){
 const rows=state.settlements||[]
 if(!rows.length)return ''
 return '<details class="releaseDesk"><summary>Проверка событий перед выплатой · '+rows.filter(r=>r.canRelease).length+' к проверке</summary>'+
 rows.map(r=>'<article><small>№'+r.event+' · '+esc(r.name)+' · Профиль №'+r.owner+'</small><h3>'+esc(r.title)+' · '+rub(r.amount)+'</h3>'+
 reviewStatus(r)+'<p>Входов по QR · '+r.admitted+' &nbsp; Открытых жалоб · '+r.disputes+' &nbsp; Возвратов на проверке · '+r.refunds+'</p>'+
 (r.note?'<p>Последнее решение · '+esc(r.note)+'</p>':'')+
 '<div class="actions">'+btn('detail','К событию','',r.event)+(r.disputes?btn('casesDesk','Жалобы'):'')+
 (r.owner===me.id?'':(r.canRelease?btn('releaseFunds','Разрешить выплату','primary',r.event):'')+
 (!['frozen','empty','blocked'].includes(r.stage)?btn('freezeFunds','Приостановить','danger',r.event):''))+'</div></article>').join('')+'</details>'
}
function paymentDecision(id,release){
 const r=state.settlements.find(s=>s.event===id)
 show('<h2>'+(release?'Разрешить выплату?':'Приостановить выплату?')+'</h2><p>'+esc(r.title)+' · '+rub(r.amount)+'</p>'+
  reviewStatus(r)+'<form data-form="reviewPayment" data-id="'+id+'"><input type="hidden" name="action" value="'+(release?'release':'freeze')+'">'+
  (release?'<label><input name="checked" type="checkbox" required> Проверены факт проведения, организатор, обращения и возвраты</label>':'')+
  '<label>Основание решения<textarea required name="note" minlength="10" maxlength="240" placeholder="'+
  (release&&!r.positive?'Чем подтверждено проведение без отзывов гостей?':'Укажите основание без персональных данных')+'"></textarea></label>'+
  submit(release?'Разрешить запрос выплаты':'Приостановить')+'</form>')
 $('#content form').decision=r.decision
}
function claimTransfer(id){
 const t=state.transfers.find(t=>t.id===id)
 const c=state.checks.find(c=>c.user===t.owner&&c.status==='approved')
 show('<h2>Проверка получателя</h2><p>Заявка №'+id+' · '+rub(t.amount)+'</p><p>'+esc(t.name)+' · Профиль №'+t.owner+'</p>'+
  (t.last4?'<p>У партнёра · •••• '+esc(t.last4)+'</p>':'')+
  (c?'<p>'+esc(c.company)+' · ИНН '+esc(c.inn)+'</p>':'<p>Нет подтверждённых реквизитов продавца.</p>')+
  '<form data-form="payoutClaim" data-id="'+id+'"><label><input type="checkbox" name="recipientChecked" required> Получатель в банке совпадает с проверенным организатором. Сумма и реквизиты сверены.</label>'+
  '<p>Перевод выполняется отдельно в банке. Перед отправкой обновите расчёты и проверьте доступность выплаты.</p>'+submit('Взять в работу')+'</form>')
}

function financeAdmin(){
 if(offline)return ''
 const pending=state.transfers.filter(t=>['requested','processing'].includes(t.status)).length
 const refunds=state.refunds.map(r=>{
  const label=r.job?'Обновить статус':r.started?'Повторить запрос':'Вернуть '+rub(r.amount*100)
  return '<div class="ledgerLine"><div><b>'+esc(r.title)+' · '+rub(r.amount*100)+'</b>'+
   (r.amount<r.original?'<small>Частичный возврат из '+r.original+' ₽</small>':'')+'<small>Плательщик №'+r.payer+' · '+esc(r.remote)+'</small>'+
   (r.eventStatus==='canceled'?'<small>Событие отменено</small>':'')+'</div><div class="actions">'+
   btn('refundSend',label,'primary',r.id)+btn('refundCheck','Сверить с ЮKassa','',r.id)+
   (!r.started&&r.eventStatus!=='canceled'?btn('refundDeny','Отклонить','danger',r.id):'')+'</div></div>'
 }).join('')
 return '<section class="box"><div class="bar"><h3>Расчёты</h3><span>Комиссия сервиса · '+rub(state.fees)+'</span></div>'+
  releaseDesk()+'<details><summary>Возвраты · '+state.refunds.length+'</summary>'+refunds+'</details>'+
  '<details><summary>Выплаты · в работе '+pending+'</summary><p>Перевод выполняется через банк. Сверьте профиль получателя и сумму, затем внесите номер операции.</p>'+
  state.transfers.map(t=>transferRow(t,true)).join('')+'</details></section>'
}

function moneyLine(title,amount){
 return '<div class="moneyLine"><span>'+esc(title)+'</span><b>'+rub(amount)+'</b></div>'
}

function eventReport(e){
 const net=e.gross-e.returned-e.reviewing-e.fees
 return '<details class="eventSales"><summary>'+esc(e.title)+' · '+rub(net)+'</summary>'+
  (e.stage?reviewStatus(e):'')+'<small>'+date(e.date,true)+' · Продано билетов: '+e.sold+'</small>'+
  moneyLine('Продажи',e.gross)+moneyLine('Возвращено',e.returned)+moneyLine('Возврат на проверке',e.reviewing)+
  moneyLine('Комиссия',e.fees)+(e.retained?moneyLine('До ручной сверки',e.retained):'')+moneyLine('Начислено',net)+'</details>'
}

function calculator(){
 return '<section class="moneyBox estimator"><h3>План продаж</h3>'+
  '<div class="moneyFields"><label>Цена билета, ₽<input type="number" id="unitPrice" min="0" max="100000" value="800"></label>'+
  '<label>Билеты<input type="number" id="quantity" min="1" max="5000" value="40"></label></div>'+
  '<div class="moneyFields"><label>Расходы, ₽<input id="partyCost" type="number" value="0" min="0" max="1000000000" required></label><label>Оценка НПД<select id="partyRate"><option value="4">4% · физлица</option><option value="6">6% · бизнес</option><option value="0">Без НПД</option></select></label></div>'+
  '<output id="projection" aria-live="polite"></output><small>Без скидок, возвратов и налогового вычета</small></section>'
}

function calculate(){
 const price=$('#unitPrice'),count=$('#quantity')
 if(!$('#partyCost').checkValidity()||!price.value||!count.value||!price.checkValidity()||!count.checkValidity()){
  $('#projection').textContent='Укажите цену от 0 до 100 000 ₽ и от 1 до 5000 билетов.'
  return
 }
 const gross=price.valueAsNumber*count.valueAsNumber*100
 const fees=ticketFee(price.valueAsNumber)*count.valueAsNumber
 $('#projection').innerHTML=moneyLine('Выручка',gross)+moneyLine('Комиссия · '+feeLabel(),fees)+moneyLine('НПД ≈',gross*+$('#partyRate').value/100)+moneyLine('Прибыль ≈',gross-fees-gross*+$('#partyRate').value/100-100*+$('#partyCost').value)
}

const paidTerm=()=>me?.until>Date.now()
const canceledTerm=()=>paidTerm()&&me.planCanceled
const tierName=()=>me?.pro>Date.now()?'PRO':'VIP'
function planStatus(){
 if(canceledTerm())return 'Отменена'
 if(active())return 'Активна'
 return me.until?'Срок истёк':'Нет подписки'
}
function subscriptionCard(){
 const paid=paidTerm(),paused=canceledTerm()
 const details=paid?
   (paused?'Восстановление бесплатно до ':'Действует до ')+date(me.until,true):
   (me.until?'Закончилась '+date(me.until,true):'От '+price()+' за 30 дней')
 const actions=paused?btn('restorePlan','Восстановить бесплатно','primary'):
  btn('tariffs',paid?'Продлить':'Выбрать тариф','primary')+(paid?btn('cancelPlan','Отменить подписку','endPlan'):'')
 const waiting=state.orders?.some(o=>!o.event&&o.status==='pending')
 return '<section class="planPass moneyBox">'+
   '<div class="passLine">'+icon('crown')+'Моя подписка<span class="passState '+(active()?'on':'')+'">'+planStatus()+'</span></div>'+
   '<h3>'+(paid?tierName():'Организатор')+'</h3>'+
   '<b>'+details+'</b>'+
   (paid&&me.pro>Date.now()&&me.pro<me.until?'<small>PRO до '+date(me.pro,true)+', далее VIP</small>':'')+
   '<p>'+(paused?'Создание событий отключено. Управление билетами и выплаты доступны.':
    paid?'Продление '+tierName()+' на 30 дней — '+(pro()?state.proPrice:state.price)+' ₽. Автосписаний нет.':'Создавайте свои события и продавайте билеты. Продление вручную.')+'</p>'+
   '<div class="planButtons">'+actions+'</div>'+
   (waiting?btn('tariffs','Проверить незавершённую оплату','wide'):'')+'</section>'
}
function confirmPlan(cancel){
 if(!paidTerm()||cancel===!!me.planCanceled)return go('finance')
 const command=cancel?'cancelPlan':'restorePlan'
 const deadline=date(me.until,true)
 const copy=cancel?
  '<p>Создание и повторная отправка событий на модерацию'+(pro()?' и продвижение PRO':'')+' отключатся сразу. Опубликованные события, билеты, проверка QR и выплаты сохранятся.</p>'+
  '<p>Восстановить доступ бесплатно можно до '+deadline+'. Отмена не оформляет возврат денег. Автосписаний нет.</p>'+
  (state.orders?.some(o=>!o.event&&o.status==='pending')?'<p>У вас есть незавершённый платёж. Если он пройдёт, подписка снова станет активной.</p>':''):
  '<p>Доступ снова будет действовать до '+deadline+'. Срок останется прежним. Доплачивать не нужно.</p>'
 show('<section id="planConfirm"><h2>'+(cancel?'Отменить подписку?':'Восстановить подписку?')+'</h2>'+copy+
   btn('close',cancel?'Оставить подписку':'Назад',cancel?'wide primary':'wide')+
   btn('applyPlan',cancel?'Да, отменить подписку':'Восстановить бесплатно',cancel?'wide danger':'wide primary')+'</section>')
 const expected={account:me.id,until:me.until,revision:me.planRevision||0}
 $('#planConfirm [data-do=applyPlan]').onclick=()=>save(command,expected)
}
function rehearsalReport(){
 // Only synthetic guests added by the signed-in organizer in the standalone file.
 const events=state.events.filter(e=>hosted(e)&&e.demoGuests?.length&&e.status==='approved').map(e=>{
  const prices=e.demoGuests.map(g=>g.tier==='VIP'?e.vip:e.price)
  return {title:e.title,date:e.date,sold:prices.length,gross:prices.reduce((s,p)=>s+p*100,0),
   fees:prices.reduce((s,p)=>s+ticketFee(p),0),returned:0,reviewing:0,retained:0}
 })
 const sum=k=>events.reduce((s,e)=>s+e[k],0)
 return {events,sold:sum('sold'),gross:sum('gross'),fees:sum('fees'),net:sum('gross')-sum('fees'),returned:0,reviewing:0}
}
function earningsCard(r){
 const share=x=>100*x/Math.max(1,r.gross)
 const mode=offline?'Учебные билеты':state.room?'Тестовая комната':state.test?'Тестовый магазин':'За всё время'
 return '<section class="moneyBox earnings"><div class="passLine">'+icon('ticket')+'Доход с билетов<small>'+mode+'</small></div>'+
  '<strong id="earned">'+rub(r.net)+'</strong><small>После комиссии и возвратов · до налогов</small>'+
  '<div class="splitRevenue" aria-hidden="true"><i style="width:'+share(r.net)+'%"></i><i style="width:'+share(r.fees)+'%"></i><i style="width:'+share(r.returned+r.reviewing)+'%"></i></div>'+
  moneyLine('Продажи · '+r.sold+' бил.',r.gross)+moneyLine('Комиссия сервиса',-r.fees||0)+
  moneyLine('Возвращено',-r.returned||0)+(r.reviewing?moneyLine('Возвраты на проверке',-r.reviewing):'')+
  '<p>'+(offline?'Демобилеты · комиссия '+feeLabel()+'. Выплаты недоступны.':
    'Комиссия для новых продаж — '+feeLabel()+'. Для проданных билетов действует ставка на момент заказа.')+'</p></section>'
}

async function financePage(){
 const user=me.id
 page.innerHTML='<div class="bar title financeTitle"><h2>Подписка и доход</h2><div>'+btn('refreshMoney','Обновить','clear')+btn('account','В профиль')+'</div></div>'+
  '<div class="subscriptionGrid">'+subscriptionCard()+'<div id="earnings"><div class="moneyBox" role="status" id="loadingMoney">Получаем данные о продажах…</div></div></div><div id="settlements"></div>'
 const marker=$('#loadingMoney')
 try{
  let report
  if(!offline){
   const response=await fetch('/api/finance',{cache:'no-store'})
   if(!response.ok)throw Error()
   report=await response.json()
   if(report.owner!==user)throw Error()
  }
  if(!marker.isConnected||me?.id!==user)return
  const income=report||rehearsalReport()
  const sales=income.events
  const canRequest=report&&report.balance>0&&!report.reserved
  const main=offline?'<section class="moneyBox wallet"><small>Деморежим</small><h3>Как проверить расчёт</h3><p>Добавьте тестовую вечеринку в профиле. Доход считается по тарифам вымышленных гостей. Реальных списаний и выплат здесь нет.</p>'+
   (active()&&state.events.some(hosted)?btn('account','Мои события','wide'):active()?btn('sampleEvent','Добавить тестовую вечеринку','wide primary'):canceledTerm()?btn('restorePlan','Восстановить доступ','wide'):btn('tariffs','Попробовать подписку','wide'))+'</section>':
   '<section class="moneyBox wallet"><small>'+(state.test?'Тестовый магазин · ':'')+'Доступно к выплате</small><h2>'+rub(Math.max(0,report.balance))+'</h2>'+
   (report.balance<0?moneyLine('К зачёту из будущих продаж',-report.balance):'')+
   moneyLine('Ожидает начисления',report.held-report.retained)+(report.retained?moneyLine('Удержано до ручной сверки',report.retained):'')+moneyLine('В заявках',report.reserved)+moneyLine('Переведено',report.sent)+
   (canRequest?btn('payoutRequest','Запросить выплату','primary wide',report.balance):'')+
   '<p>После окончания события собираем отзывы. Администратор проверяет проведение через 24 часа, без подтверждения гостей — через 72 часа. Споры приостанавливают выплату.</p></section>'
  const download=report&&sales.length?'<a class="reportLink" href="/api/finance.csv" download>Скачать отчёт CSV ↓</a>':''
  $('#earnings').innerHTML=earningsCard(income)
  $('#settlements').innerHTML='<div class="walletGrid">'+main+calculator()+'</div><section id="taxDesk" class="moneyBox"></section>'+download+
   (offline?'<div class="surveyInvite"><b>Как выглядит опрос гостей?</b>'+btn('previewSurvey','Открыть пример')+'</div>':'')+
   paymentDetails(report)+hostPanel()+(sales.length?incomeGraph(income):'')+
   (sales.length?'<h3 class="stamp">По событиям</h3>'+sales.map(eventReport).join(''):'')+
   (report?.history.length?'<h3 class="stamp">История выплат</h3><section class="moneyBox">'+report.history.map(t=>transferRow(t)).join('')+'</section>':'')
  taxDesk(income)
  $('.estimator').oninput=calculate
  calculate()
 }catch{
  if(marker.isConnected)marker.innerHTML='Не удалось загрузить расчёты. '+btn('refreshMoney','Повторить','primary')
 }
}

function ownerShortcuts(){
 const events=staffEvents()
 if(events.length){
  const summary=events.length===1?esc(events[0].title):'Выберите событие · всего '+events.length
  return '<section class="ownerCheck">'+icon('scan')+'<div><b>Вход на мои события</b><small>'+summary+'</small></div>'+btn('doorList','Контроль входа','primary')+'</section>'
 }
 return offline&&active()?'<section class="ownerCheck sampleEntry">'+icon('scan')+'<div><b>Репетиция входа</b><small>Два вымышленных гостя для проверки QR в роли организатора</small></div>'+btn('sampleEvent','Создать тестовое событие','primary')+'</section>':''
}
function profile(){
 page.innerHTML=`<div class="profileTop"><h2>Мой профиль</h2>${state.events.some(hosted)?btn('studio',icon('grid')+' Организатор','studioLink'):''}${btn('logout','Выйти из аккаунта')}</div>${ownerShortcuts()}<section class="profile shade" data-frame="${esc(state.prefs?.frame)}">${state.background?'<img class="posterFile" src="'+(offline?esc(state.background):'/background')+'" alt="">':photo(me.cover)}${avatar(me)}
 <h2>${esc(me.name)}</h2>${state.myHandle?'<b>@'+esc(state.myHandle)+'</b>':''}<div class="break">${state.room?'':esc(me.city)+' · '+esc(me.email)+' · '}Профиль №${me.id}</div><p class="${me.verified?'verified':''}">${mailLabel()}</p><p>${esc(me.bio)}</p>
 <div class="taste">${[state.prefs?.styles,me.interests].filter(Boolean).join(',').split(',').map(s=>s.trim()).filter(Boolean).map(s=>'<span>'+esc(s)+'</span>').join('')}</div><p> ${me.music?'<a target="_blank" rel="noopener" href="'+esc(me.music)+'">♫ Моя музыка</a>':''}</p>
 <div class="actions">${(offline?!me.demoVerified&&!me.admin:!state.room&&!me.verified)?btn('verifyMail','Подтвердить почту'):''}${state.telegram&&!state.linked?btn('telegram','Привязать Telegram'):''}${btn('edit',icon('spark')+' Оформить профиль','primary')}${btn('privacyCenter','Данные и правила')}${btn('finance',icon('ticket')+' Подписка и доход')}${offline||state.room?'':btn('security','Безопасность')}${offline?(me.admin?btn('demo','Вернуться к участнику'):btn('demoAdmin','Демо админки')):''}</div></section>

 ${moderatorPanel()}${surveyList(state.events)}${ticketShortcut(state.events)}${profileLinks()}
 <div class="myActions">${btn('followedCreators',icon('users')+' Мои подписки')}${btn('jumpHistory',icon('clock')+' История')}${btn('chats',icon('talk')+' Чаты')}${btn('privacyCenter',icon('sliders')+' Настройки')}</div>
 ${milestones()}<div class="achieve"><span>Уровень ${1+Math.floor(state.events.filter(e=>e.used).length/3)}</span><span>Посещено · ${state.events.filter(e=>e.used).length}</span><span>${state.events.some(hosted)?'★ Организатор':'Участник'}</span><span>Подписчики · ${state.followers||0}</span><span>Подписки · ${state.following?.length||0}</span></div>
 <div class="box bar membership"><div><h3>${icon('crown')} Подписка организатора</h3>${paidTerm()?tierName()+' · '+(active()?'до '+date(me.until,true):'Отменена'):planStatus()}</div>
 ${btn('finance','Управление и доход','primary')}</div>
 <section class="bar box"><div><h3>${icon('users')} Друзья и компания</h3>${state.discover?'Друзей · '+state.people.filter(p=>p.accepted).length:'Найдите тех, кто разделяет ваши интересы'}</div>${btn('circle','Открыть')}</section>
 ${supportPanel()}${hostPanel()}${orderHistory()}
 <details class="box" id="myVisits"><summary>Витрина и история посещений</summary>
 <p>${state.events.some(e=>e.used)?'Первый выход':'Первый выход · после проверки билета на входе'}${state.events.some(hosted)?' · Организатор':''}</p>
 ${state.events.filter(e=>e.used).sort((a,b)=>b.date-a.date).map(e=>btn('detail',esc(e.title)+' · '+date(e.date,true),'wide',e.id)).join('')||'Пока нет посещений'}</details>
 ${organizerPanel()}<div class="title bar"><h2>Мои события</h2>${btn('create','＋ Создать','primary')}</div>`+grid(state.events.filter(hosted))
}
function covers(name,selected){
 return '<div class="swatches">'+genres.slice(0,6).map((g,i)=>`<label>${photo(i)}<input type="radio" name="${name}" value="${i}" aria-label="${g}" ${i===selected?'checked':''}></label>`).join('')+'</div>'
}
function edit(){
 show(`<h2>Оформление профиля</h2><form data-form="profile">
 <div id="lookPreview" class="profile shade"></div><label>Новая аватарка · JPG, PNG или WebP до 3 МБ<input type="file" name="upload" accept="image/png,image/jpeg,image/webp"></label>
 ${me.photo?'<label><input type="checkbox" name="remove"> Удалить фото</label>':''}
 ${input('Ник без @ · латиница, цифры и _','handle',state.myHandle||'',24,'text','pattern="[A-Za-z][A-Za-z0-9_]{2,23}"')}
 ${input('Имя','name',me.name,36)}${input('Город','city',me.city,60,'text','')}
 <label>Рамка аватара<select name="frame">${Object.entries({classic:'Классика',pulse:'Неон',gold:'Золото',ice:'Лёд'}).map(([v,t])=>'<option value="'+v+'" '+(state.prefs?.frame===v?'selected':'')+'>'+t+'</option>').join('')}</select></label>
 ${input('Любимые музыкальные жанры','styles',state.prefs?.styles||'',120,'text','')}
 <label>О себе<textarea name="bio" maxlength="300">${esc(me.bio)}</textarea></label>
 ${input('Любимые форматы через запятую','interests',me.interests||'',160,'text','')}
 <div class="tastePicker">${genres.map(g=>'<button type="button" aria-pressed="false">'+esc(g)+'</button>').join('')}</div>
 ${input('Ссылка на музыку','music',me.music||'',250,'url','pattern="https://.*"')}
 <small>Показ имени, ника, описания и фото в афише настраивается отдельно в «Данные и правила».</small>
 ${input('Цвет рамки аватара','color',me.color,7,'color')}
 <label>Свой фон · JPG, PNG или WebP до 3 МБ<input type="file" name="wall" accept="image/jpeg,image/png,image/webp"></label>
 ${state.background?'<label><input type="checkbox" name="clearBg"> Удалить свой фон</label>':''}
 <p>Стандартная обложка</p>${covers('cover',me.cover)}${submit('Сохранить')}</form>`)
 initLook()
}
const guestLabels={admitted:'Вход отмечен',waiting:'Ожидает входа',restricted:'Проход закрыт'}
function guests(id){
 const e=eventBy(id)
 if(!hosted(e)||e.status!=='approved')return notify('Контроль входа доступен только создателю события')
 show('<section id="guestPanel" data-id="'+id+'"><h2>Контроль входа</h2><p>'+esc(e.title)+' · '+date(e.date,true)+'</p><div id="guestStatus" role="status">Загружаем гостей…</div><div id="guestMetrics" class="doorMetrics"></div><div class="doorActions">'+btn('refreshGuests','Обновить','wide',id)+btn('scanner','Сканировать билет','primary wide',id)+'</div>'+(offline?demoGuestTools(e):btn('gateDevices',icon('scan')+' Внешние сканеры','wide gateDevices',id))+'<label>Поиск по имени<input id="guestSearch" type="search" placeholder="Введите имя гостя" autocomplete="off"></label><div id="guestFilters" class="doorFilters" role="group" aria-label="Статус гостя">'+[['all','Все'],['waiting','Ожидают'],['admitted','Прошли'],['restricted','Закрыт вход']].map(([key,label])=>'<button data-do="guestFilter" data-id="'+key+'" aria-pressed="'+(key==='all')+'">'+label+'</button>').join('')+'</div><div id="guestList"></div><div id="guestRegulars"></div>'+btn('detail','К событию','wide',id)+'</section>')
 const panel=$('#guestPanel')
 panel.filter='all'
 panel.querySelector('#guestSearch').oninput=()=>renderGuests(panel)
 panel.querySelector('[data-do=scanner]').disabled=true
 refreshGuests(panel)
}
function renderGuests(panel){
 if(!panel?.isConnected||!panel.data)return
 const {guests,regulars,counts,capacity,stamp,scanOpen}=panel.data
 const q=panel.querySelector('#guestSearch').value.trim().toLocaleLowerCase('ru').replaceAll('ё','е')
 const rows=guests.filter(g=>(panel.filter==='all'||g.status===panel.filter)&&g.name.toLocaleLowerCase('ru').replaceAll('ё','е').includes(q))
 if(panel.filter==='admitted')rows.sort((a,b)=>b.used-a.used)
 const metrics=[['Билетов',guests.length+' / '+capacity],['Прошли',counts.admitted],['Ожидают',counts.waiting],['Закрыт вход',counts.restricted]]
 panel.querySelector('#guestMetrics').innerHTML=metrics.map(([label,value])=>'<div><b>'+value+'</b><small>'+label+'</small></div>').join('')
 panel.querySelector('#guestList').innerHTML='<p class="muted">Показано '+rows.length+' из '+guests.length+'</p>'+ (rows.length?rows.map(g=>'<article class="doorGuest"><div><b>'+esc(g.name)+'</b><small>'+esc(g.tier==='Free'?'Бесплатный':g.tier)+(g.used?' · '+date(g.used):'')+'</small></div><span class="doorBadge '+g.status+'">'+guestLabels[g.status]+'</span></article>').join(''):'<p class="box">Нет гостей по выбранному фильтру.</p>')
 panel.querySelector('#guestRegulars').innerHTML=regulars.length?'<details class="box"><summary>Постоянные гости организатора</summary>'+regulars.map(u=>'<p>'+esc(u.name)+' · посещений '+u.visits+'</p>').join('')+'</details>':''
 const event=eventBy(+panel.dataset.id)
 const windowStart=event?.date-86400000,windowEnd=event?gateEnd(event):0
 const availability=offline?'Вход открыт · демо':scanOpen?'Вход открыт до '+date(windowEnd):stamp<windowStart?'Начало входа · '+date(windowStart):'Вход завершён'
 panel.querySelector('#guestStatus').textContent=panel.stale?'Нет связи. Список может быть устаревшим.':'Обновлено в '+new Date(stamp).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit',second:'2-digit'})+' · '+availability
 panel.querySelector('[data-do=scanner]').disabled=panel.stale||!scanOpen
 for(const b of panel.querySelectorAll('[data-do=guestFilter]'))b.setAttribute('aria-pressed',String(b.dataset.id===panel.filter))
}
async function refreshGuests(panel=$('#guestPanel')){
 if(!panel?.isConnected||!modal.open||panel.loading)return
 panel.loading=true
 const refresh=panel.querySelector('[data-do=refreshGuests]')
 refresh.disabled=true
 try{
  if(offline){
   const event=eventBy(+panel.dataset.id)
   if(!hosted(event))return modal.close()
   const guests=(event.demoGuests||[]).map(({name,tier,used})=>({name,tier,used,status:used?'admitted':'waiting'}))
   const admitted=guests.filter(g=>g.used).length
   panel.data={guests,regulars:[],capacity:event.cap,stamp:Date.now(),scanOpen:event.status==='approved',counts:{admitted,waiting:guests.length-admitted,restricted:0}}
   return renderGuests(panel)
  }
  const r=await fetch('/api/guests/'+panel.dataset.id,{cache:'no-store',signal:AbortSignal.timeout(10000)})
  if(!panel.isConnected||!modal.open)return
  if(r.status===401||r.status===403){
   // Clear private data on loss of access, including revocation mid-event.
   panel.data=null
   show('<h2>Доступ к списку закрыт</h2><p>Роль организатора больше недоступна.</p>'+btn('close','Закрыть','wide'))
   try{await load()}catch{}
   return
  }
  if(!r.ok)throw Error('Не удалось обновить список')
  const result=await r.json()
  if(!panel.isConnected||!modal.open)return
  panel.data=result;panel.stale=false
  renderGuests(panel)
 }catch{
  if(panel.isConnected&&modal.open){
   panel.stale=true
   panel.querySelector('#guestStatus').textContent='Нет связи. Список может быть устаревшим.'
   panel.querySelector('[data-do=scanner]').disabled=true
  }
 }finally{panel.loading=false;refresh.disabled=false}
}
function create(e,template){
 if(!me)return requireLogin(()=>create(e))
 if(!active())return plan()
 show(`<h2>Новое событие</h2><form data-form="create">
 <div id="stepTitle"></div><progress id="steps" max="5"></progress>
 <section> ${input('Название','title','',70)}${input('Город','city',me.city)}${input('Место и адрес','place','',100)}
 ${input('Дата и время на устройстве','date','',30,'datetime-local')}
 ${input('Продолжительность в часах','duration',e?.duration||4,2,'number','min="1" max="72" step="1" required')}
 <small>После окончания платного события владельцам билетов станет доступен опрос.</small>
 ${e?'':'<label>Повторять еженедельно<select name="weeks"><option value="1">Один раз</option>'+[2,3,4,5,6].map(n=>'<option value="'+n+'">Всего встреч · '+n+'</option>').join('')+'</select></label>'}
 ${input('Опубликовать после проверки с указанной даты (необязательно)','releaseAt','',30,'datetime-local','')}
 <label>Формат<select name="genre">${genres.map(g=>'<option>'+g+'</option>').join('')}</select></label>
 <label><input type="checkbox" name="approval" ${e?.approval?'checked':''}> Перед оформлением билета я проверю заявку</label>
 <label><input name="private"  type="checkbox"> Скрыть адрес до получения билета</label>
 <details><summary>Отметить место на карте</summary><p>Выберите точку или введите координаты.</p><div id="pick"></div>
 ${input('Широта','lat',e?.lat??'',14,'number','step="any" min="-85" max="85"')}
 ${input('Долгота','lng',e?.lng??'',14,'number','step="any" min="-180" max="180"')}</details></section>
 <section> <label>Описание<textarea name="description" maxlength="1500" required></textarea></label>
 <label>Возраст<select name="age"><option>18+</option><option>21+</option><option>25+</option></select></label>
 ${input('Дресс-код','dress','',160,'text','')}
 <label>Программа по времени<textarea name="schedule" placeholder="19:00 — сбор гостей" maxlength="800"></textarea></label>
 <label>Правила посещения<textarea name="rules" maxlength="600"></textarea></label>
 <label>Вопросы и ответы<textarea name="faq" maxlength="800"></textarea></label></section>
 <section> ${input('Количество мест','cap',30,4,'number','min="1" max="5000" required')}
 ${input('Допустимая вместимость площадки','capacity',e?.capacity||'',4,'number','min="1" max="5000" required')}
 <label><input name="responsible" type="checkbox" required> Я получил разрешение площадки, отвечаю за безопасность, свободные выходы и число гостей</label>
 <label id="quietRule"><input name="quiet" type="checkbox"> Для квартирника согласую встречу с собственником, соблюдаю местные часы тишины и не публикую номер квартиры</label>
 ${input('Цена билета в ₽ · 0 для бесплатного входа','price',0,6,'number','min="0" max="100000" required')}
 <details><summary>Категории билетов и скидки</summary>
 ${input('VIP · 0 отключает тариф','vip',0,6,'number','min="0" max="100000" required')}
 ${input('Early Bird · до суток перед стартом','early',0,6,'number','min="0" max="100000" required')}
 ${input('Промокод на 10%','promo','',32,'text','')}</details>
 ${state.promotion&&pro()?'<label><input type="checkbox" name="promoted"> Продвигать в подборке PRO</label>':''}</section>
 <section> <label>Своя афиша · JPG, PNG или WebP до 3 МБ<input name="picture" type="file" accept="image/png,image/jpeg,image/webp"></label>
 <label>Ещё до двух фото · все файлы вместе до 3 МБ<input type="file" multiple name="extraPhotos" accept="image/png,image/jpeg,image/webp"></label>
 Обложка${covers('art',0)}</section>
 <section id="review"></section>
 <p id="draftState" class="muted"></p>
 <div class="bar"><button type="button" id="backStep">Назад</button>
 <button type="button" id="nextStep" class="primary">Далее</button>
 ${submit('Отправить на проверку')}</div></form>`)
 $('#pick').parentElement.ontoggle=ev=>{if(ev.target.open)makeMap($('#pick'),e?[e]:[],true)}
 if(e){
  const form=content.querySelector('form')
  for(const key of ['vip','early','promo'])form.elements[key].value=e[key]??''
  form.elements.private.checked=!!e.private
  if(form.elements.promoted)form.elements.promoted.checked=e.promoted
  form.dataset.form='resubmit'
  form.dataset.id=e.id
  content.querySelector('h2').textContent='Изменить заявку'
  for(const key of ['title','city','place','description','genre','cap','art','price'])form.elements[key].value=e[key]
  if(e.releaseAt){
   const release=new Date(e.releaseAt)
   form.elements.releaseAt.value=new Date(e.releaseAt-release.getTimezoneOffset()*60000).toISOString().slice(0,16)
  }
  const local=new Date(e.date)
  form.elements.date.value=new Date(e.date-local.getTimezoneOffset()*60000).toISOString().slice(0,16)
 }
 setupWizard(content.querySelector('form'),e,template)
}
function admin(){
 const queue=state.events.filter(e=>(e.status==='pending'||e.revision)&&e.date>Date.now())
 page.innerHTML=`<h2>Управление сайтом</h2><div class="adminLaunch">${btn('casesDesk',icon('sliders')+' Жалобы · '+state.reports.length,'primary')}${btn('jumpQueue',icon('grid')+' На проверке · '+queue.length)}</div>${supportPanel()}${hostQueue()}${safetyBox()}${dashboard()}${financeAdmin()}${moderation()}<div id="approvalQueue" class="box">На проверке: ${queue.length} · Аккаунтов: ${state.users.length} · Активных подписок: ${state.users.filter(u=>u.until>Date.now()).length}</div>
 ${queue.length?grid(queue):'<p>Все заявки рассмотрены.</p>'}
 <details class="box"><summary>Участники и подписки</summary>${state.users.map(u=>`<div class="bar"><p>#${u.id} · ${esc(u.name)}<br>${u.until>Date.now()?'VIP до '+date(u.until,true):'Нет подписки'}</p>${u.trusted?btn('revokeHost','Отозвать проверку','',u.id):''}${u.admin?'Администратор':btn(u.blocked?'unblock':'block',u.blocked?'Разблокировать':'Заблокировать','',u.id)}</div>`).join('')}</details>
 <details class="box"><summary>Последние платежи</summary>${state.sales.map(o=>'<p>#'+o.user+' · '+o.amount+' ₽ · '+payments[o.status]+' · '+date(o.created,true)+'</p>').join('')||'<p>Платежей пока нет</p>'}</details>
 <h3>Опубликованные вечеринки</h3>`+grid(visible())
}
async function save(action,data={}){
 if(!offline&&!state.test&&!data.password&&['payoutRequest','payoutClaim','payoutReject','payoutSent','refundSend','refundDeny'].includes(action)){
  const uid=me.id
  show('<h2>Подтвердите операцию</h2><form data-form="confirmMoney">'+passwordInput()+submit('Подтвердить')+'</form>')
  content.querySelector('form').sendMoney=password=>uid===me?.id&&save(action,{...data,password})
  return
 }
 if(action==='pay'&&!offline&&!state.test){
  if(!confirm('Подтверждаю условия покупки и возврата, редакция '+state.legalRevision+'. Перейти к оплате?'))return
  data.saleRevision=state.legalRevision
 }
 if(!offline&&state.mail&&me&&!me.verified&&['create','resubmit','pay','payoutRequest'].includes(action))return mailbox('verify')
 if(busy)return
 busy=true
 const submitter=content.querySelector('[type=submit]')
 const label=submitter?.textContent
 if(submitter){submitter.disabled=true;submitter.textContent='Подождите…'}
 const buttons=[...content.querySelectorAll('button:not(:disabled)')]
 buttons.forEach(b=>b.disabled=true)
 $('.error').textContent=''
 try{
  const draftKey=content.querySelector('form')?.dataset.draft
  const result=await request(action,data)
  if(!state.room&&draftKey&&['create','resubmit'].includes(action)){
   try{localStorage.removeItem(draftKey)}catch{}
  }
  if(result.challenge)return secondStep()
  if(result.secret)return show('<h2>Подключить приложение</h2><p>Отсканируйте QR-код в приложении-аутентификаторе или введите ключ вручную.</p>'+qr(result.uri)+'<p class="break">'+esc(result.secret)+'</p><form data-form="enableFactor">'+codeInput()+passwordInput()+submit('Включить защиту')+'</form>')
  if(result.url){location.assign(result.url);return}
  if(action==='logout')chatDrafts.clear()
  if(action==='logout'&&state.room){sessionStorage.removeItem('roomHello');location.reload();return}
  modal.close()
  await load()
  if(['second','login','register','demo','profile','create','demoPay','roomPlan','verify'].includes(action))go('account')
  if(action==='afterParty')return surveyReceipt(data.answer,false)
  if(action==='reviewPayment')return notify('Решение сохранено')
  if(['toggleMod','setTariffs'].includes(action))notify('Настройки сохранены')
  if(action==='budget'){const year=$('#taxYear');if(year){year.value=data.year;year.onchange()}$('#taxDesk')?.scrollIntoView();notify('Расчёт сохранён');return}
  if(action==='cancelPlan'||action==='restorePlan'){
   if(me?.id===data.account)notify(action==='cancelPlan'?'Подписка отменена':'Доступ восстановлен')
   return
  }
  if(action==='applyHost'&&data.kind==='npd'||action==='checkNpd'||action==='manualNpd'){
   const item=state.checks?.find(c=>c.user===(data.id||me?.id))
   if(item)return show('<h2>Самозанятость</h2>'+npdCard(item,!!me.admin)+btn('close','Закрыть','wide'))
  }
  if(action.startsWith('support'))return helpThread(result.thread||data.id||state.cases[0].id)
  if(['circleJoin','circleQuit','befriend','dropFriend','acceptFriend'].includes(action))return circle()
  if(action==='sampleEvent'||action==='demoGuest'){
   go('account')
   return guests(result.id)
  }
  if(action==='visibility'){notify(data.fields.length?'Видимость обновлена':'Сведения скрыты из афиши');return privacyCenter()}
  if(action==='setPromo'){notify(data.promo?'Промокод сохранён':'Промокод отключён');return performance(eventBy(data.id))}
  if(action==='inviteFriend')return notify(offline?'Демо · приглашение сохранено':'Приглашение отправлено')
  if(action==='sendLetter')return friendChat(data.id)
  if(action==='receiptCheck'){const ledger=$('.ledgerLine')?.closest('details');if(ledger)ledger.open=true}
  if(result.backup)return show('<h2>Защита включена</h2><p>Сохраните одноразовый резервный код в безопасном месте. Вход по нему отключит второй шаг и завершит другие сеансы.</p><code class="break">'+esc(result.backup)+'</code>'+btn('close','Код сохранён','primary wide'))
  if(result.recovered)notify('Вход по резервному коду. Подключите аутентификатор заново.')
  if(['disableFactor','endSessions','revokeDevice','ignore'].includes(action))return securityPanel()
  if(action==='erase'){
   go('home')
   return notify('Профиль удалён')
  }
  if(action.startsWith('payout'))notify(action==='payoutRequest'?'Заявка на выплату создана':'Статус выплаты обновлён')
  if(result.message)notify(result.message)
  if(action==='demoAdmin')go('admin')
  if(['second','login','register','demo','demoAdmin'].includes(action)){
   const next=resume;resume=null
   if(!offline&&new URLSearchParams(location.search).has('payment'))return setTimeout(paymentReturn,0)
   if(action==='register'&&(offline||state.mail)){
    resume=next
    if(offline)return mailbox('verify')
    show('<h2>Аккаунт создан</h2><p>Отправляем код подтверждения…</p>')
    try{await sendmail({purpose:'verify'})}catch(e){if(modal.open){mailbox('verify');error(e)}}
    return
   }
   if(next)return next()
  }
  if(action==='verify'){
   history.replaceState(null,'','/')
   const e=eventBy(data.event)
   const status=result.refund===1?'Ожидает возврата':payments[result.status]||'Уточните статус в личном кабинете'
   return show('<h2>'+status+'</h2><p>'+esc(result.tier)+' · '+result.amount+' ₽</p>'+
    (result.status==='pending'?'<p>Подтверждение ещё не поступило. Не оплачивайте повторно.</p>':'')+
    (e?btn('detail',e.ticket?'Открыть билет':'К событию','primary wide',e.id):btn('plan','К подписке','primary wide')))
  }
  if(action==='logout'){
   streetTiles=false
   demoCode=null
   resume=null
   go('home')
   auth()
   notify('Вы вышли из аккаунта')
  }
  if(action==='register')notify('Аккаунт создан. Вы вошли в профиль.')
  if(action==='login')notify('С возвращением!')
  if(action==='company'){
   details(eventBy(data.id))
   content.querySelector('.meetupBox')?.scrollIntoView({block:'center'})
   return
  }
  if(action==='follow'&&data.fromPage)return creatorPage(data.id)
  if(['follow','refund','rate'].includes(action))return details(eventBy(data.id))
  if(action==='reset'){
   notify(data.purpose==='verify'?(offline?'Демокод принят':'Почта подтверждена'):'Пароль изменён')
   const next=resume;resume=null
   if(next)return next()
  }
  if(action==='story')notify('История отправлена на проверку')
  if(action==='queue'||action==='unqueue')notify(action==='queue'?'Вы в листе ожидания':'Ожидание отключено')
  if(['reopen','resolve'].includes(action))return casesDesk(action==='resolve'?'history':'open')
  if(action==='report')notify('Жалоба отправлена')
  if(data.event||action==='demoBuy'||action==='join'){
   go('plans')
   const e=eventBy(data.event||data.id)
   if(e)details(e)
  }
  const texts={endSessions:'Остальные сеансы завершены',post:'Материал на проверке',gift:'Подарок отправлен',take:'Билет принят',revoke:'Подарок отозван',helper:'Доступ выдан',unhelper:'Доступ снят',apply:'Заявка отправлена',accept:'Заявка одобрена',decline:'Заявка отклонена',editLive:'Изменения на проверке',join:'Вы в списке гостей',leave:'Запись отменена',profile:'Профиль обновлён',resubmit:'Заявка обновлена',create:'Заявка на проверке',approve:'Опубликовано',reject:'Заявка отклонена',cancel:'Событие отменено',password:'Пароль изменён',demoPay:'Демоподписка активна'}
  if(texts[action])notify(texts[action])
 }catch(e){
  if(e.status===401&&me){
   // Remove private data before showing a new login. Never let a stale click
   // re-render another person's wallet after the server expires the session.
   chatDrafts.clear();skippedShows.clear();resume=null;demoCode=null
   stopCamera();forgetPosition();streetTiles=false
   me=null;section='home'
   state={me:null,events:[],alerts:[],mail:state.mail,telegram:state.telegram,legalRevision:state.legalRevision}
   refreshCities();render()
   auth();error(Error('Сессия истекла. Войдите снова.'))
  }else if(['cancelPlan','restorePlan'].includes(action)&&e.status===409){
   modal.close()
   await load().catch(error)
   notify('Статус подписки изменился. Проверьте кабинет.')
  }else if(action==='verify'&&!modal.open){
   show('<h2>Проверка не завершена</h2><p>'+esc(e.message)+'</p>'+
    (e.status===404?'':btn('retryVerify','Проверить ещё раз','primary wide'))+
    btn('close','Закрыть','wide'))
   const retry=content.querySelector('[data-do=retryVerify]')
   if(retry)retry.onclick=()=>save('verify',data)
  }else error(e)
 }finally{
  busy=false
  buttons.forEach(b=>b.disabled=false)
  if(submitter){submitter.disabled=false;submitter.textContent=label}
 }
}
document.addEventListener('click',async ev=>{
 const b=ev.target.closest('[data-do]')
 if(!b||busy||!state)return
 const action=b.dataset.do,id=Number(b.dataset.id)
 if(['home','venues','map','likes','plans','account','admin','finance'].includes(action))return go(action)
 if(!me&&['like','join','apply','queue','resumeEvent'].includes(action))return requireLogin(()=>details(eventBy(id)))
 switch(action){
  case 'startBinding':return show('<h2>Привязка реквизитов</h2><p>После подтверждения пароля откроется страница партнёра. Новая привязка заменит старую. После возврата откройте кабинет и нажмите «Проверить привязку».</p><form data-form="startBinding">'+passwordInput()+submit('Перейти к партнёру')+'</form>')
  case 'checkBinding':return save(action)
  case 'toggleMod':if(confirm('Изменить доступ к модерации публикаций?'))return save(action,{id,enable:!state.users.find(u=>u.id===id).moderator});return
  case 'logout':if(state.room&&!confirm('После выхода вернуться в этот временный профиль нельзя. Выйти?'))return;break
  case 'roomPanel':return roomPanel()
  case 'refreshRoom':return load().then(()=>notify('Афиша обновлена')).catch(error)
  case 'shareEvent':return shareEvent(id)
  case 'copyEvent':return copyEvent()
  case 'sendEvent':return sendEvent(id)
  case 'savePoster':return savePoster(id)
  case 'npdForm':return npdForm()
  case 'checkNpd':case 'manualNpd':{
   const c=state.checks.find(c=>c.user===id)
   if(!c||offline)return
   if(action==='manualNpd'&&!confirm('На сайте ФНС лично проверен ИНН '+c.inn+' за '+state.npdDay+' по Москве и получен положительный ответ? Действие записывается в журнал.'))return
   return save(action,{id,consentStamp:c.consentStamp,checked:true})
  }
  case 'hostForm':return hostForm()
  case 'trust':if(confirm('Данные сверены в реестре ФНС, полномочия заявителя подтверждены?'))return save(action,{id,checked:true});return
  case 'refuseHost':case 'revokeHost':return show('<h2>Решение по заявке</h2><form data-form="'+action+'" data-id="'+id+'">'+input('Причина','reason','',240)+submit('Подтвердить')+'</form>')
  case 'approve':if(confirm('Проверены адрес, разрешение площадки, вместимость и условия безопасности?'))return save(action,{id,checked:true});return
  case 'support':return helpDesk()
  case 'supportEvent':return helpForm(id)
  case 'supportView':return helpThread(id)
  case 'supportReload':return load().then(()=>helpThread(id)).catch(error)
  case 'circle':return circle()
  case 'person':return person(id)
  case 'friendChat':return friendChat(id)
  case 'circleQuit':if(!confirm('Скрыться из поиска и удалить все связи, приглашения и личную переписку?'))return;break
  case 'dropFriend':if(!confirm('Удалить связь и переписку?'))return;break
  case 'invitePicker':{
   const friends=state.people?.filter(u=>u.accepted)||[]
   return show('<h2>Позвать друга</h2><p>Приглашение не бронирует место. Друг сам оформит билет.</p>'+(friends.length?friends.map(u=>`<button class="wide" data-do="inviteFriend" data-id="${u.id}" data-event="${id}">${esc(u.name)}</button>`).join(''):btn('circle','Найти компанию','primary wide')))
  }
  case 'inviteFriend':return save(action,{id,event:+b.dataset.event})
  case 'compare':return compareEvents()
  case 'studio':return $('#studio')?.scrollIntoView({block:'start'})
  case 'performance':return performance(eventBy(id))
  case 'layout':{
   byDay=!!id
   try{localStorage.setItem('tusa-by-day',String(+byDay))}catch{}
   const top=$('.agendaTitle').getBoundingClientRect().top
   render()
   window.scrollBy(0,$('.agendaTitle').getBoundingClientRect().top-top)
   return
  }
  case 'passTab':passTab=b.dataset.id;render();$('.tripTabs [aria-pressed=true]')?.focus({preventScroll:true});return
  case 'allPlans':return go('plans')
  case 'trends':return trends(id)
  case 'zoomChat':{
   const full=b.classList.toggle('zoomed')
   b.setAttribute('aria-expanded',String(full))
   b.setAttribute('aria-label',full?'Свернуть фото':'Увеличить фото')
   b.scrollIntoView({block:'nearest'});return
  }
  case 'photosOnly':{
   const log=$('#messages')
   log.photos=!log.photos
   b.setAttribute('aria-pressed',String(log.photos))
   searchMessages();return
  }
  case 'removePicture':$('#chatForm').elements.picture.value='';$('#chatPreview').hidden=true;return
  case 'chatBottom':
   resetChatSearch()
   $('#messages').scrollTop=$('#messages').scrollHeight;return
  case 'explain':return explainMatch(id)
  case 'skipShow':skippedShows.add(id);modal.close();render();return
  case 'restoreShows':skippedShows.clear();return render()
  case 'casesDesk':return casesDesk()
  case 'jumpQueue':return $('#approvalQueue')?.scrollIntoView({block:'start'})
  case 'caseDecision':return save('resolve',{id,decision:b.closest('article').querySelector('select').value})
  case 'reopen':return save('reopen',{id})
  case 'jumpHistory':{
   const visit=$('#myVisits')
   if(visit){visit.open=true;visit.scrollIntoView({block:'start'})}
   return
  }
  case 'followedCreators':{
   const list=new Map()
   for(const e of state.events)if(e.status==='approved'&&state.following?.includes(e.owner)&&(!list.has(e.owner)||published(e)&&!published(list.get(e.owner))))list.set(e.owner,e)
   show('<h2>Мои подписки</h2><p class="localHint">Организаторы, чьи события доступны вам сейчас.</p>'+
    ([...list.values()].map(e=>btn('hostPage',artwork(e)+'<span>'+esc(e.host)+'<small>В афише · '+visible().filter(x=>x.owner===e.owner).length+'</small></span>'+icon('right'),'wide chatLine',e.id)).join('')||
    '<p>Здесь появятся организаторы, на которых вы подпишетесь со страницы события.</p>'+btn('home','Смотреть афишу','primary wide')))
   return
  }
  case 'quickNav':return quickNav()
  case 'top':return window.scrollTo(0,0)
  case 'resetSearch':seatsOnly=false;orderBy='date';$('#query').value='';filterMode='all';category=chosen='';period=cost=offset=slide=0;render();$('#query').focus();return
  case 'mobileFilters':return filtersPanel()
  case 'pickFormat':
   category=category===genres[id]?'':genres[id]
   return render()
  case 'clearFilters':seatsOnly=false;orderBy='date';filterMode='all';category='';period=cost=offset=0;chosen='';modal.close();return render()
  case 'skin':{
   try{localStorage.setItem(skinKey(),b.dataset.skin)}catch{}
   return expandPass(id,b.dataset.skin)
  }
  case 'publishEdit':if(confirm('Проверены условия и вместимость площадки на новую дату?'))return save(action,{id,checked:true});return
  case 'receiptCheck':return save(action,{order:b.dataset.id})
  case 'profileVisibility':return profileVisibility()
  case 'hidePublic':return save('visibility',{fields:[]})
  case 'circleJoin':return save('circleJoin',{consent:true,legalRevision:state.legalRevision})
  case 'privacyCenter':return privacyCenter()
  case 'personalize':
   try{localStorage.setItem(preferenceKey(),personalized()?'off':'on')}catch{return notify('Настройки браузера недоступны')}
   skippedShows.clear();render();return privacyCenter()
  case 'streetToggle':changeStreets();return privacyCenter()
  case 'streetMap':return changeStreets()
  case 'clearDrafts':{
   if(state.room)return notify('В тестовой комнате черновики не сохраняются')
   if(!me)return notify('Войдите в аккаунт')
   const prefix='tusa18-draft-'+(offline?'demo'+local.account.id:'site')+'-'+me.id+'-'
   try{for(const key of Object.keys(localStorage))if(key.startsWith(prefix))localStorage.removeItem(key)}
   catch{return notify('Нет доступа к хранилищу')}
   return notify('Черновики удалены')
  }
  case 'saveTicket':return saveTicket(eventBy(id))
  case 'meetSlot':return save('company',{id:Number(b.dataset.event),slot:id})
  case 'meetLeave':return save('company',{id,slot:0})
  case 'attendees':return attendeeList(id)
  case 'stopShare':return attendeeList(id,'hide')
  case 'focusMe':return mapInstance?.focusMe?.()
  case 'pickCity':return showCity(page.atlasCities[id-1])
  case 'hidePosition':$('#city').value='';return manualAtlas()
  case 'manualAtlas':return manualAtlas()
  case 'myPosition':return requestAtlas()
  case 'allRadii':atlas.radius=0;atlas.target=0;return render()
  case 'mapMode':atlas.target=0;mapMode=b.dataset.id;return render()
  case 'fit':return mapInstance?.fitAll()
  case 'locate':{
   const point=eventBy(id)
   mapInstance.setView([point.lat,point.lng],16,{animate:false})
   $('#geo').scrollIntoView({block:'nearest'})
   return
  }
  case 'expandPass':return expandPass(id)
  case 'venue':return venueDetails(eventBy(id))
  case 'leave':if(confirm('Отменить запись и освободить место?'))return save('leave',{id});return
  case 'clearVenue':$('#city').value='';return go('venues')
  case 'venueType':category=b.dataset.id;return render()
  case 'security':return securityPanel()
  case 'setupFactor':case 'disableFactor':case 'erase':{
   const title={erase:'Удалить профиль',setupFactor:'Включить второй шаг',disableFactor:'Отключить второй шаг'}[action]
   const note=action==='erase'?'<p>Будут удалены доступ, профиль, фотографии профиля и ваши сообщения. История заказов и событий сохранится. Отменить удаление нельзя.</p>':''
   return show('<h2>'+title+'</h2>'+note+'<form data-form="'+action+'">'+passwordInput()+(state.factor?codeInput():'')+submit(title)+'</form>')
  }
  case 'revokeDevice':return save(action,{id})
  case 'unignore':return save('ignore',{id,undo:true})
  case 'ignore':if(confirm('Скрыть сообщения этого автора, удалить дружескую связь и вашу личную переписку?'))return save(action,{id});return
  case 'endSessions':
   if(confirm('Завершить остальные сеансы входа?'))return save('endSessions')
   return
  case 'retryVerify':return
  case 'copyEvent':return create(null,eventBy(id))
  case 'safe':{
   const e=eventBy(id)
   show('<h2>Адрес для близких</h2><p>Передавайте адрес только человеку, которому доверяете. Билет и QR-код в текст не входят.</p><textarea id="routeText" readonly rows="5">'+esc([e.title,date(e.date,true),e.city,e.place].join(' · '))+'</textarea>'+btn('copyRoute','Скопировать текст','primary wide'))
   return
  }
  case 'copyRoute':{
   const t=$('#routeText')
   t.select()
   try{await navigator.clipboard.writeText(t.value);b.textContent='Скопировано'}catch{b.textContent='Скопируйте выделенный текст вручную'}
   return
  }
  case 'hostPage':return creatorPage(id)
  case 'watchHost':return save('follow',{id,fromPage:true})
  case 'announce':{
   const body=prompt('Объявление до 500 символов. Оно заменит закреплённое сообщение и уведомит владельцев билетов.')?.trim()
   if(body&&body.length<=500)return chatUpdate({op:'announce',body})
   if(body)error(Error('Сократите текст до 500 символов'))
   return
  }
  case 'quiet':return chatUpdate({op:'quiet',value:!eventBy(room).quiet})
  case 'silence':{
   const value=b.dataset.locked!=='true'
   if(confirm(value?'Запретить автору писать в этом чате на 24 часа?':'Вернуть право писать?'))return chatUpdate({op:action,id,value})
   return
  }
  case 'flag':{
   const reason=prompt('Причина жалобы · до 180 символов')?.trim()
   if(reason&&reason.length<=180)return chatUpdate({op:action,id,reason})
   if(reason)error(Error('Сократите текст до 180 символов'))
   return
  }
  case 'reply':{
   const form=$('#chatForm')
   form.dataset.reply=id
   $('#replyPreview').textContent='↳ '+b.closest('.msg').querySelector('.original').textContent.slice(0,90)+' ×'
   $('#replyPreview').hidden=false
   form.elements.body.focus()
   return
  }
  case 'clearReply':delete $('#chatForm').dataset.reply;$('#replyPreview').hidden=true;return
  case 'ics':{
   const e=eventBy(id)
   if(!e||!published(e))return notify('Событие уже недоступно')
   const alarms=[[0,'Без напоминания'],[15,'За 15 минут'],[30,'За 30 минут'],[60,'За час'],[120,'За 2 часа'],[1440,'За сутки']].filter(([n])=>e.date-n*60000>Date.now())
   const best=alarms.filter(([n])=>n<=60).at(-1)?.[0]||0
   return show('<h2>Добавить в календарь</h2><p>'+esc(e.title)+' · '+date(e.date,true)+'</p><label>Когда напомнить<select id="alarmTime">'+alarms.map(([n,t])=>'<option value="'+n+'" '+(n===best?'selected':'')+'>'+t+'</option>').join('')+'</select></label><p class="localHint">Откройте скачанный файл в календаре телефона. Уведомления зависят от его настроек. При переносе события обновите запись вручную.</p>'+btn('downloadCalendar','Скачать .ics','primary wide',id)+btn('detail','Назад к событию','wide',id))
  }
  case 'downloadCalendar':return calendarFile(eventBy(id),Number($('#alarmTime').value))
  case 'take':case 'refuse':case 'unhelper':{
   const [event,target]=b.dataset.id.split('-').map(Number)
   return save(action,{id:event,target})
  }
  case 'gift':case 'helper':return show('<h2>'+(action==='gift'?'Подарить билет':'Соорганизатор')+'</h2><p>'+(action==='gift'?'После принятия ваш QR и доступ к чату отключатся. До этого подарок можно отозвать.':'Роль даёт доступ к адресу и календарю события. Список гостей и проверка QR остаются только у создателя.')+'</p><form data-form="'+action+'" data-id="'+id+'">'+input('Номер профиля получателя','target','',12,'number','min="1" required')+submit('Подтвердить')+'</form>')
  case 'post':return show('<h2>Фото и отзывы</h2><form data-form="post" data-id="'+id+'"><label>Текст<textarea name="body" required maxlength="500"></textarea></label><label>Фото до 3 МБ<input type="file" name="image" accept="image/jpeg,image/png,image/webp"></label><small>После проверки материал будет виден посетителям. Не публикуйте частный адрес.</small>'+submit('На проверку')+'</form>')
  case 'writeStory':return show('<h2>История встречи</h2><form data-form="story"><input name="id" type="hidden" value="'+id+'"><label>Рассказ для афиши<textarea name="body" maxlength="600" required></textarea></label>'+submit('На модерацию')+'</form>')
  case 'stories':{
   const story=state.stories.find(s=>s.id===id)
   return show(artwork({...story,genre:'Как это было'})+'<h2>'+esc(story.title)+'</h2><p>'+esc(story.body)+'</p>')
  }
  case 'inboxTab':return renderInbox(b.dataset.id)
  case 'readOne':case 'readAll':case 'reminderMode':return inboxAction(action,id)
  case 'alerts':return inbox()
  case 'queue':if(!me)return auth();return save('queue',{id})
  case 'chats':return me?chatList():auth()
  case 'chat':return openChat(id)
  case 'apply':return me?save(action,{id}):auth()
  case 'accept':case 'decline':{const [event,user]=b.dataset.id.split('-').map(Number);return save(action,{id:event,user})}
  case 'editLive':{
   const e=eventBy(id).revision||eventBy(id),t=new Date(e.date)
   return show('<h2>Правки на проверку</h2><form data-form="editLive" data-id="'+id+'">'+input('Вместимость площадки','capacity',e.capacity||eventBy(id).capacity||'',4,'number','min="'+eventBy(id).cap+'" max="5000" required')+'<label><input required name="responsible" type="checkbox"> Подтверждаю разрешение площадки, безопасность и соблюдение правил для новой даты и места</label>'+input('Название','title',e.title,70)+input('Место','place',e.place,100)+input('Начало','date',new Date(t.getTime()-t.getTimezoneOffset()*60000).toISOString().slice(0,16),30,'datetime-local')+'<label>Описание<textarea required maxlength="1500" name="description">'+esc(e.description)+'</textarea></label><small>Смена места уберёт прежнюю метку с карты.</small>'+submit('Отправить')+'</form>')
  }
  case 'reaction':case 'vote':{const [mid,value]=b.dataset.id.split('-').map(Number);return chatUpdate({op:action,id:mid,value})}
  case 'telegram':location.assign('/telegram');return
  case 'jumpPin':{
   resetChatSearch()
   const row=$('#message-'+id)
   if(row){
    row.scrollIntoView({block:'center'})
    row.classList.add('flashQuote')
    setTimeout(()=>row.classList.remove('flashQuote'),1800)
   }else notify('Сообщение уже вне ленты. Используйте поиск по истории.')
   return
  }
  case 'unpin':case 'pin':case 'delete':return chatUpdate({op:action,id})
  case 'mode':{
   const next=b.dataset.id===filterMode?'all':b.dataset.id
   if(next==='near')return nearby()
   if(b.dataset.id==='all')category=''
   filterMode=next
   return render()
  }
  case 'forgot':return mailbox('reset')
  case 'verifyMail':return mailbox('verify')
  case 'location':return mapFocus(id)
  case 'subscribe':return save(offline?'demoPay':state.room?'roomPlan':'pay',{tier:b.dataset.id,expectedPrice:b.dataset.id==='PRO'?state.proPrice:state.price})
  case 'purchase':return purchase(eventBy(id))
  case 'checkOrder':return save('verify',id?{event:id}:{})
  case 'survey':return survey(eventBy(id))
  case 'previewSurvey':return survey({id:0,title:'Вечеринка на крыше',used:true},true)
  case 'releaseFunds':case 'freezeFunds':return paymentDecision(id,action==='releaseFunds')
  case 'payoutRequest':
   if(confirm('Запросить выплату '+rub(id)+'? Администратор проверит заявку и выполнит перевод через банк.'))return save(action,{amount:id})
   return
  case 'payoutClaim':return claimTransfer(id)
  case 'payoutSent':case 'payoutReject':{
   const sent=action==='payoutSent'
   const t=state.transfers.find(t=>t.id===id)
   return show('<h2>Заявка №'+id+' · '+rub(t.amount)+'</h2><p>'+esc(t.name)+' · Профиль №'+t.owner+'</p>'+
    '<form data-form="'+action+'" data-id="'+id+'">'+(sent?input('Номер выполненной банковской операции','reference','',80):input('Причина отказа','reason','',200))+
    submit(sent?'Подтвердить выполненный перевод':'Отклонить заявку')+'</form>')
  }
  case 'refundCheck':case 'refundDeny':case 'refundSend':{
   const request=state.refunds.find(r=>r.id===b.dataset.id)
   if(!request)return
   if(action==='refundDeny'&&!confirm('Отклонить возврат и восстановить билет?'))return
   if(action==='refundSend'&&!request.job&&!confirm((state.test?'Тестовый режим. ':'')+'Вернуть '+rub(request.amount*100)+' на исходный счёт за «'+request.title+'»?'))return
   return save(action,{order:request.id})
  }
  case 'refund':{
   const total=eventBy(id).amount
   return show('<h2>Возврат билета</h2><p>Полный возврат · '+total+' ₽. На время проверки проход закрывается. При любом подтверждённом возврате билет аннулируется. Деньги поступят на исходный счёт.</p><form data-form="refund" data-id="'+id+'" data-total="'+total+'">'+input('Сумма в ₽','amount',total,6,'number','min="1" max="'+total+'" required')+submit('Запросить возврат')+'</form>')
  }
  case 'stars':{const [event,stars]=b.dataset.id.split('-').map(Number);return save('rate',{id:event,stars})}
  case 'report':return show('<h2>Сообщить о проблеме</h2><form data-form="report"><input type="hidden" name="id" value="'+id+'">'+input('Причина','reason','',300)+submit('Отправить')+'</form>')
  case 'sampleEvent':if(offline&&active())return save('sampleEvent');return
  case 'demoGuest':if(offline&&hosted(eventBy(id)))return save('demoGuest',{id});return
  case 'demoPass':return demoPass(id,+b.dataset.guest)
  case 'saveSample':if(offline&&hosted(eventBy(id)))return saveTicket(eventBy(id),+b.dataset.guest);return
  case 'demoScan':{
   const e=eventBy(id)
   if(!offline||!hosted(e))return
   const guest=e.demoGuests?.[+b.dataset.guest]
   if(!guest)return
   scanner(id)
   $('form[data-form=scan] [name=code]').value=guest.code
   return
  }
  case 'doorList':return doorList()
  case 'gateDevices':return gateDevices(id)
  case 'revokeScanner':return gateDevices(id,+b.dataset.device)
  case 'copyScanner':return copyScanner(b)
  case 'scanner':return scanner(id)
  case 'camera':return startCamera(id)
  case 'stopCamera':return stopCamera()
  case 'torch':return toggleTorch(b)
  case 'day':chosen=chosen===b.dataset.key?'':b.dataset.key;period=0;return render()
  case 'resetDay':period=offset=0;chosen='';return render()
  case 'later':offset+=7;return render()
  case 'earlier':offset=Math.max(0,offset-7);return render()
  case 'buy':if(!me)return auth();return save('pay',{event:id})
  case 'check':return save('verify',{event:id})
  case 'demoBuy':if(!me)return auth();return save('demoBuy',{id})
  case 'close':resume=null;return modal.close()
  case 'reveal':{
   const pass=content.querySelector('[name=password]')
   pass.type=pass.type==='password'?'text':'password'
   const confirmation=content.querySelector('[name=confirmation]')
   if(confirmation)confirmation.type=pass.type
   b.textContent=pass.type==='password'?'Показать пароль':'Скрыть пароль'
   return
  }
  case 'resumePlan':return requireLogin(plans)
  case 'login':return auth()
  case 'register':return auth(true)
  case 'create':return !offline&&state.mail&&me&&!me.verified?mailbox('verify'):create()
  case 'revise':return create(eventBy(id))
  case 'guests':return guests(id)
  case 'refreshGuests':return refreshGuests()
  case 'historyMore':return searchHistory($('#historyBox'),true)
  case 'guestFilter':{const panel=$('#guestPanel');if(panel){panel.filter=b.dataset.id;renderGuests(panel)}return}
  case 'plan':return plan()
  case 'tariffs':return plans()
  case 'cancelPlan':case 'restorePlan':return confirmPlan(action==='cancelPlan')
  case 'applyPlan':return
  case 'refreshMoney':return load().catch(error)
  case 'edit':return edit()
  case 'password':return show('<h2>Смена пароля</h2><form data-form="password">'+input('Текущий пароль','old','',128,'password')+input('Новый пароль','password','',128,'password','minlength="10" required')+submit('Изменить пароль')+'</form>')
  case 'detail':return details(eventBy(id))
  case 'genre':category=genres[id-1]||'';render();$('.filters .dark')?.scrollIntoView({block:'nearest',inline:'nearest'});return

  case 'reject':return show('<h2>Причина отказа</h2><form data-form="reject">'+input('Сообщение организатору','reason','',200)+'<input type="hidden" name="id" value="'+id+'">'+submit('Отклонить заявку')+'</form>')
  case 'cancel':if(!confirm('Отменить событие для всех участников?'))return;break
  case 'block':if(!confirm('Заблокировать аккаунт, отменить его события и снять записи?'))return;break
 }
 save(action,{id})
})
document.addEventListener('submit',async ev=>{
 ev.preventDefault()
 const form=ev.target
 if(form.dataset.draft&&!form.querySelector('#nextStep').hidden){
  form.querySelector('#nextStep').click()
  return
 }
 const data=Object.fromEntries(new FormData(form)), action=form.dataset.form
 try{
  if(['refuseHost','revokeHost'].includes(action))data.id=Number(form.dataset.id)
  if(action==='supportNew'&&form.dataset.id)data.event=+form.dataset.id
  if(action==='budget')return save(action,Object.fromEntries(Object.entries(data).map(([k,v])=>[k,+v])))
  if(action==='setTariffs'){
   if(confirm('Применить цены и комиссию к новым заказам?'))return save(action,{price:+data.price,pro:+data.pro,bps:Math.round(+data.fee*100)})
   return
  }
  if(action==='afterParty'){
   if(form.dataset.preview==='1')return surveyReceipt(data.answer,true)
   return save(action,{...data,id:+form.dataset.id})
  }
  if(action==='reviewPayment')return save(action,{...data,checked:!!data.checked,id:+form.dataset.id,decision:form.decision})
  if(action==='payoutClaim')return save(action,{id:+form.dataset.id,recipientChecked:!!data.recipientChecked})
  if(action==='supportReply')data.id=+form.dataset.id
  if(action==='refund'){
   data.amount=+data.amount;data.id=+form.dataset.id;data.partial=data.amount<+form.dataset.total
   if(data.partial&&!confirm('Подтверждаю частичный возврат '+data.amount+' ₽ из '+form.dataset.total+' ₽ с аннулированием билета.'))return
  }
  if(action==='confirmMoney')return form.sendMoney(data.password)
  if(action==='sendLetter')data.id=+form.dataset.id
  if(action==='mobileFilters'){
   const fields=form.elements
   if(fields.layout){
    byDay=data.layout==='days'
    try{localStorage.setItem('tusa-by-day',String(+byDay))}catch{}
    seatsOnly=!!data.available
    orderBy=data.sort
   }
   category=fields.type.selectedIndex?data.type:''
   cost=Number(data.cost)
   if(data.period!=='4'){period=Number(data.period);chosen=''}
   modal.close()
   if(fields.collection){
    if(data.collection==='near'&&filterMode!=='near'){render();return nearby()}
    filterMode=data.collection
   }
   return render()
  }
  if(['payoutSent','payoutReject'].includes(action))return save(action,{...data,id:Number(form.dataset.id)})
  if(action==='post')return save(action,{id:Number(form.dataset.id),image:await readPicture(data.image),body:data.body})
  if(['gift','helper'].includes(action))return save(action,{id:Number(form.dataset.id),target:Number(data.target)})
  if(action==='editLive')return save(action,{...data,capacity:+data.capacity,responsible:!!data.responsible,date:Date.parse(data.date),id:Number(form.dataset.id)})
  if(action==='historySearch')return searchHistory(form.closest('#historyBox'))
  if(action==='chat'){
   if(form.dataset.reply)data.reply=Number(form.dataset.reply)
   const file=data.picture
   delete data.picture
   if(file.size){
    if(file.size>3000000||!['image/png','image/jpeg','image/webp'].includes(file.type))throw Error('Нужно фото до 3 МБ')
    const url=await new Promise((ok,fail)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=fail;reader.readAsDataURL(file)})
    data.image=offline?url:url.split(',')[1]
   }
   data.poll=data.poll.split('\n').map(s=>s.trim()).filter(Boolean)
   if(data.poll.length===1||data.poll.length>6||data.poll.some(s=>s.length>60))throw Error('Нужно 2–6 вариантов до 60 символов')
   if(!data.body.trim()&&data.image)data.body='Фото'
   if(!data.body.trim())throw Error('Введите сообщение или вопрос')
   if(form.isConnected&&$('#chatForm')===form&&modal.open)return chatUpdate(data)
   return
  }
  if(action==='erase'&&!confirm('Удалить аккаунт навсегда?'))return
  if(action==='sendmail'){
   const button=form.querySelector('button')
   if(button.disabled)return
   button.disabled=true
   try{return await sendmail(data)}finally{button.disabled=false}
  }
  if(action==='story'||action==='report')data.id=Number(data.id)
  if(action==='visibility'){
   const fields=['name','handle','bio','photo'].filter(k=>data[k])
   return save('visibility',{fields,consent:!!data.consent,legalRevision:state.legalRevision})
  }
  if(action==='sharePresence'&&data.consent)return attendeeList(+form.dataset.id,'show')
  if(action==='scan')return await scan(+form.dataset.id,form.pendingCode||data.code,ev.submitter?.value==='admit'||!!form.pendingCode)
  if(action==='issueScanner')return issueScanner(form,data)
  if(action==='setPromo')return save(action,{id:+form.dataset.id,promo:data.promo.trim().toUpperCase()})
  if(action==='purchase'){
   const id=Number(form.dataset.id),e=eventBy(id)
   data.promo=data.promo.trim().toUpperCase()
   if(offline)return save('demoBuy',{id,...data})
   if(e.demo)return save('join',{id,...data})
   return save('pay',{event:id,...data})
  }
  if(data.email)data.email=data.email.trim().toLowerCase()
  if(data.password&&!data.password.trim())throw Error('Пароль не может состоять только из пробелов')
  if(action==='applyHost'){
   data.npdConsent=!!data.npdConsent
   data.disclose=!!data.disclose
   data.legalRevision=state.legalRevision
  }
  if(action==='register'){
   if(data.password!==data.confirmation)throw Error('Пароли не совпадают')
   delete data.confirmation
   data.name=data.name.trim()
   if(!data.name)throw Error('Укажите имя или псевдоним')
   data.terms=!!data.terms
   data.privacy=!!data.privacy
   data.legalRevision=state.legalRevision
   data.adult=!!data.adult
  }
  if(action==='reject')data.id=Number(data.id)
  if(action==='create'||action==='resubmit'){
   if(action==='resubmit')data.id=Number(form.dataset.id)
   else data.submission=form.dataset.token??=Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')
   for(const k of ['title','city','place','description']){
    data[k]=data[k].trim()
    if(!data[k]){form.elements[k].focus();throw Error('Заполните поле без пустых пробелов')}
   }
   if((data.lat==='')!==(data.lng===''))throw Error('Заполните обе координаты или оставьте обе пустыми')
   if(+data.vip&&(!+data.price||+data.vip<+data.price))throw Error('VIP не может быть дешевле основного платного билета')
   if(+data.early>+data.price)throw Error('Early Bird не может быть дороже основного билета')
   data.promo=data.promo.trim().toUpperCase()
   if(offline)data.flags=[data.genre==='Квартирники'?'Квартирник':'',data.private?'Скрытый адрес':'',+data.cap>=150?'От 150 гостей':'',+data.price&&!me.trusted?'Платный вход без проверки организатора':''].filter(Boolean).join(' · ')
   data.capacity=+data.capacity;data.responsible=!!data.responsible;data.quiet=!!data.quiet
   if(+data.cap>data.capacity)throw Error('Мест больше, чем допускает площадка')
   if(data.genre==='Квартирники'&&!data.quiet)throw Error('Подтвердите правила квартирника на шаге 3')
   data.approval=!!data.approval;data.private=!!data.private;data.promoted=!!data.promoted
   for(const k of ['lat','lng'])data[k]=data[k]===''?null:Number(data[k])
   data.vip=Number(data.vip);data.early=Number(data.early)
   if(data.private&&data.description.includes(data.place))throw Error('Уберите адрес из публичного описания')
   if(data.weeks)data.weeks=Number(data.weeks)
   data.releaseAt=data.releaseAt?Date.parse(data.releaseAt):0
   const extras=[...form.elements.extraPhotos.files]
   delete data.extraPhotos
   if(extras.length)data.slides=await Promise.all(extras.map(readPicture))
   const picture=data.picture
   delete data.picture
   if(picture?.size){
    if(picture.size>3000000||!['image/png','image/webp','image/jpeg'].includes(picture.type))throw Error('Проверьте размер и формат')
    const url=await new Promise((ok,fail)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=fail;reader.readAsDataURL(picture)})
    data.poster=offline?url:url.split(',')[1]
   }
   if(!form.isConnected)return
   data.duration=Number(data.duration);data.art=Number(data.art);data.price=Number(data.price);data.cap=Number(data.cap);data.date=Date.parse(data.date)
   if(!(data.date>Date.now()+1000))throw Error('Выберите будущую дату')
   if(data.date>Date.now()+730*86400000)throw Error('Событие можно запланировать максимум на 730 дней вперёд')
  }
  if(action==='profile'){
   if(data.wall?.size)data.background=await readPicture(data.wall)
   delete data.wall

   data.cover=Number(data.cover)
   const file=data.upload
   delete data.upload
   if(data.remove)data.avatar=''
   else if(file.size){
    if(file.size>3000000||!['image/webp','image/jpeg','image/png'].includes(file.type))throw Error('Нужен JPG, PNG или WebP до 3 МБ')
    data.avatar=await new Promise((resolve,reject)=>{
     const r=new FileReader()
     r.onload=()=>resolve(r.result.split(',')[1])
     r.onerror=()=>reject(Error('Не удалось прочитать файл'))
     r.readAsDataURL(file)
    })
    if(offline)data.avatar='data:'+file.type+';base64,'+data.avatar
   }
   delete data.remove
  }
  await save(action,data)
 }catch(e){error(e)}
})
function filter(){
 if(['admin','account','finance'].includes(section))section='home'
 slide=0
 if(state)render()
}
$('#query').oninput=filter
$('#query').enterKeyHint='search'
$('#query').onkeydown=ev=>{if(ev.key==='Enter'){ev.target.blur();page.scrollIntoView({block:'start'})}}
document.body.insertAdjacentHTML('beforeend','<button id="toTop" data-do="top" aria-label="Наверх" hidden>↑</button>')
window.addEventListener('scroll',()=>{$('#toTop').hidden=scrollY<innerHeight||section==='map'},{passive:true})
$('#city').onchange=()=>{if(section==='venues')category='';if(section==='map'){atlas.target=0;mapMode='all';return manualAtlas()}filter()}
let mapInstance, dialogMap, mapMode='all', filterMode='all'
const pro=()=>active()&&me.pro>Date.now()
function schematic(map,points){
 const cities=[
  {name:'Москва',center:[55.752,37.617],
   lines:[
    [[55.76,37.53],[55.75,37.55],[55.732,37.55],[55.718,37.54],[55.712,37.553],[55.726,37.58],[55.742,37.598],[55.747,37.616],[55.746,37.632],[55.738,37.65],[55.72,37.655],[55.703,37.644]],
    [[55.735,37.59],[55.733,37.625],[55.738,37.652],[55.757,37.658],[55.773,37.647],[55.774,37.612],[55.765,37.588],[55.75,37.585],[55.735,37.59]],
    [[55.785,37.569],[55.766,37.602],[55.756,37.615],[55.741,37.63],[55.7,37.627]],
    [[55.749,37.53],[55.753,37.61],[55.757,37.64],[55.758,37.705]]],
   labels:[[55.752,37.617,'Кремль'],[55.75,37.593,'Арбат'],[55.767,37.61,'Пушкинская'],[55.731,37.602,'Парк Горького'],[55.757,37.66,'Курская']]},
  {name:'Казань',center:[55.794,49.106],lines:[[[55.792,49.065],[55.805,49.1],[55.808,49.12],[55.83,49.16]],[[55.799,49.108],[55.788,49.122],[55.77,49.14]]],labels:[[55.799,49.105,'Кремль'],[55.787,49.124,'Площадь Тукая']]},
  {name:'Санкт-Петербург',center:[59.937,30.31],lines:[[[59.922,30.45],[59.934,30.39],[59.95,30.35],[59.95,30.32],[59.939,30.3],[59.925,30.25]],[[59.936,30.308],[59.931,30.36],[59.924,30.384]]],labels:[[59.94,30.314,'Эрмитаж'],[59.932,30.36,'Восстания'],[59.95,30.32,'Петропавловская крепость']]}
 ]
 const layer=L.layerGroup().addTo(map)
 cities.forEach(city=>{
  city.lines.forEach((line,i)=>L.polyline(line,{color:i?'#756590':'#454f96',weight:i?3:12,opacity:i?.37:.55,interactive:false}).addTo(layer))
  city.labels.forEach(([lat,lng,title])=>L.marker([lat,lng],{interactive:false,zIndexOffset:-500,icon:L.divIcon({className:'district',html:title,iconSize:[94,20]})}).addTo(layer))
 })
 return layer
}

function makeMap(node,events,pick=false){
 const inside=modal.contains(node)
 if(inside)dialogMap?.remove()
 const points=events.filter(e=>Number.isFinite(e.lat)&&Number.isFinite(e.lng))
 const map=L.map(node,{preferCanvas:true,scrollWheelZoom:false,attributionControl:true,minZoom:2,maxZoom:18})
 if(inside)dialogMap=map
 else mapInstance=map
 map.attributionControl.setPrefix(false)
 map.setView(points.length?[points[0].lat,points[0].lng]:!pick&&atlas.position?[atlas.position.lat,atlas.position.lng]:[55.755,37.617],12)
 const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{referrerPolicy:'origin',maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'})
 L.control.scale({imperial:false,position:'bottomright'}).addTo(map)
 let loaded=false,fallback,waiting
 const showFallback=()=>{
  if(loaded||fallback||!node.isConnected)return
  node.classList.add('fallback')
  fallback=schematic(map,points)
 }
 map.on('unload',()=>clearTimeout(waiting))
 tiles.on('tileload',()=>{loaded=true;clearTimeout(waiting);if(fallback)fallback.remove();node.classList.add('loaded')})
 tiles.on('tileerror',showFallback)
 if(state.streetMaps&&streetTiles&&!atlas.position&&!points.some(e=>e.private)&&!pick){waiting=setTimeout(showFallback,5000);tiles.addTo(map)}
 else{node.classList.add('fallback');fallback=schematic(map,points)}
 const marker=(lat,lng,n)=>L.marker([lat,lng],{title:'Точка '+n,alt:'Точка '+n,icon:L.divIcon({className:'marker',html:'<b>'+n+'</b>',iconSize:[32,32]})}).addTo(map)
 if(pick){
  let pin=points.length?marker(points[0].lat,points[0].lng,'✓'):null
  map.on('click',ev=>{
   const {lat,lng}=ev.latlng
   if(pin)pin.remove()
   pin=marker(lat,lng,'✓')
   $('input[name=lat]').value=lat.toFixed(5)
   $('input[name=lng]').value=lng.toFixed(5)
  })
 }else{
  points.forEach((e,i)=>{
   const dot=marker(e.lat,e.lng,i+1)
   const tip=document.createElement('span')
   tip.textContent=e.title+' · '+date(e.date)
   dot.bindTooltip(tip,{direction:'top',offset:[0,-15]})
   dot.on('click',()=>details(e))
  })
  map.fitAll=()=>map.fitBounds(points.map(e=>[e.lat,e.lng]),{padding:[35,35],maxZoom:14,animate:false})
  if(points.length>1&&!atlas.position)map.fitAll()
 }
 setTimeout(()=>{if(node.isConnected)map.invalidateSize()},100)
 return map
}

function qr(code){
 const q=qrcode(0,'M')
 q.addData(code);q.make()
 return '<div class="passQR">'+q.createSvgTag(6,24)+'</div>'
}
function extraDetails(e){
 const owner=hosted(e)
 let html=''
 if(e.endsAt)html+='<p>Окончание · '+date(e.endsAt,true)+'</p>'
 if(e.surveyDue)html+=btn('survey','Как прошла встреча?','primary wide',e.id)
 if(owner&&e.status==='approved'&&e.date<=Date.now())html+=btn('writeStory','Как всё прошло?','wide',e.id)
 if(e.hostStats?.finished>=3)html+='<p>Доля событий без отмен · '+Math.round(100*(1-e.hostStats.canceled/e.hostStats.finished))+'% из '+e.hostStats.finished+'</p>'
 if(e.hostStats?.reliable)html+='<span class="badge">★ Надёжный организатор</span> '
 if(e.trusted)html+='<span class="badge">✓ Проверенный организатор</span> '
 if(e.rating)html+='<span class="badge">★ '+e.rating+' / 5</span>'
 if(e.promoted)html+='<span class="badge">Промо · PRO</span>'
 if(me&&!owner&&!e.demo)html+=btn('follow',state.following?.includes(e.owner)?'Отписаться от организатора':'Подписаться на организатора','wide',e.id)
 if(owner&&e.status==='approved'){
  html+='<div class="box">Просмотры · '+(e.views||0)+'<br>Билеты · '+(e.tickets??e.cap-e.remaining)+' · Прошли: '+(e.scanned||0)+'<br>Продажи: '+(e.income||0)+' ₽</div>'+(!offline&&canScan(e)?btn('scanner','Проверить билет','primary wide',e.id):'')
 }
 if(!owner&&published(e)){
  html+=meeting(e)
 }
 if(e.ticket&&!e.used&&(!e.amount||offline)&&!e.refund&&published(e))html+=btn('leave','Отменить запись','wide danger',e.id)
 if(!offline&&e.ticket&&e.amount&&!e.used)html+=e.refund?'<p>'+(e.refund===1?'Заявка на возврат рассматривается. Проход временно закрыт.':'Возврат отклонён')+'</p>':btn('refund','Запросить возврат','wide',e.id)
 if(e.used&&e.date<Date.now())html+='<p>Оценить организатора</p>'+[1,2,3,4,5].map(i=>btn('stars',i+'★','',e.id+'-'+i)).join('')
 if(me&&published(e))html+=btn('invitePicker','Позвать друга','wide',e.id)
 if(me)html+=btn('supportEvent','Связаться с поддержкой','wide',e.id)
 if(!owner&&me)html+=btn('report','Пожаловаться','wide danger',e.id)
 return html
}
function purchase(e){
 if(!me)return auth()
 const prices={}
 if(e.early&&e.date>Date.now()+86400000)prices['Early Bird']=e.early
 prices.Standard=e.price
 if(e.vip)prices.VIP=e.vip
 const demo=offline||e.demo
 show('<h2>'+esc(e.title)+'</h2><p class="localHint">'+date(e.date,true)+' · '+esc(e.city)+' · '+esc(e.place)+'</p>'+sellerBox(e.seller)+timingNote(e)+
 '<p class="localHint">После покупки откроется чат события. Создатель события увидит ваше имя и тариф. Одна отметка входа на билет.</p><form data-form="purchase" data-id="'+e.id+'"><label>Категория<select name="tier">'+Object.entries(prices).map(([k,v])=>'<option value="'+k+'">'+k+' · '+v+' ₽</option>').join('')+'</select></label>'+input('Промокод · скидка 10%','promo','',32,'text','')+
 '<details class="rules"><summary>Правила покупки и возврата</summary>'+policies(['sale','privacy','terms'])+'</details><p id="pricePreview" aria-live="polite"></p>'+ (demo?(e.demo&&!state.room?'<p>Демо без списания. Для примера введите PULSE.</p>':'<p>Демо без списания.</p>'):'<p>Действующий промокод уменьшит итоговую сумму на 10%. Проверьте сумму в ЮKassa.</p>')+submit(demo?'Получить демобилет':'Перейти к оплате')+'</form>')
 const form=content.querySelector('form')
 form.oninput=()=>{
  const base=prices[form.elements.tier.value]
  $('#pricePreview').textContent=form.elements.promo.value.trim()?'Если промокод действует: '+Math.max(1,Math.floor(base*90/100))+' ₽':'Итого: '+base+' ₽'
 }
 form.oninput()
}
function plans(){
 if(offline&&me?.admin)return show('<h2>Подписка организатора</h2><p>Для оформления демоподписки вернитесь к участнику.</p>'+btn('demo','Вернуться к участнику','wide primary'))
 const pending=state.orders?.find(o=>!o.event&&o.status==='pending')
 const option=(tier,amount,text)=>'<section class="tariff '+tier+'"><div>'+icon('crown')+tier+'</div><h3>'+amount+' ₽ <small>/ 30 дней</small></h3><p>'+text+'</p>'+
 (!me?btn('resumePlan','Войти','primary wide'):offline||state.room?btn('subscribe','Попробовать '+tier,'primary wide',tier):!state.payments?'<small>Магазин пока не подключён</small>':pending?pending.tier===tier?btn('subscribe','Продолжить оплату','primary wide',tier)+btn('verify','Проверить оплату','wide'):'Сначала завершите текущий заказ':btn('subscribe','Выбрать '+tier,'primary wide',tier))+'</section>'
 show('<h2>Организаторам</h2><p>30 дней доступа, без автоматических списаний. Билеты оплачиваются отдельно.</p>'+
 (me?btn('finance','Моя подписка и доход','wide'):'')+
 (offline||state.test?'<p class="badge">Деморежим · без реальных платежей</p>':'')+
 '<div class="tariffs">'+
 option('VIP',state.price,'Публикация после модерации, тарифы, промокоды, гости, статистика и проверка QR.')+
 (state.promotion?option('PRO',state.proPrice,'Всё из VIP и продвижение в верхней подборке. Значок проверенного организатора выдаёт администратор.'):'')+'</div>'+
 '<details class="rules"><summary>Условия подписки и выплат</summary>'+policies(['organizers','sale','terms'])+'</details>'+
 '<small>Комиссия с продажи билетов · '+feeLabel()+'. Каждая покупка добавляет 30 дней доступа организатора.</small>')
}
window.addEventListener('pagehide',stopCamera)
modal.addEventListener('close',()=>{
 stopCamera()
 if(!modal.open&&content.querySelector('.ticket,#gateSecret,.gateView,#guestPanel,#deviceList,.doorSuccess,#atVenue,.expandedPass,.samplePass')){
  clearTimeout($('#atVenue')?.expireTimer)
  content.replaceChildren()
 }
})
document.addEventListener('visibilitychange',()=>{
 const list=$('#atVenue')
 if(document.hidden){
  stopCamera()
  if(list){
   clearTimeout(list.expireTimer)
   list.lastMarkup=null
   list.innerHTML='<h2>Кто на месте</h2><p>Обновляем список…</p>'
  }
 }else if(modal.open&&list)attendeeList(+list.dataset.id,'list',true)
})


let demoCode=null
function mailbox(purpose){
 if(!offline&&!state.mail)return show('<h2>Почта пока недоступна</h2><p>Отправка писем ещё не настроена. Попробуйте позже.</p>')
 show('<h2>'+(purpose==='verify'?'Подтвердить почту':'Сбросить пароль')+'</h2><form data-form="sendmail"><input type="hidden" name="purpose" value="'+purpose+'">'+(purpose==='reset'?input('Email','email','',254,'email'):'<p class="break">'+(offline?'В HTML письмо не отправляется. Покажем учебный код для ':'Отправим код на ')+esc(me.email)+'</p>')+submit(offline?'Показать демокод':'Получить код')+'</form>')
}
async function sendmail(data){
 const verify=data.purpose==='verify'
 const accountId=me?.id
 if(offline){
  demoCode={id:accountId,value:String(crypto.getRandomValues(new Uint32Array(1))[0]%100000000).padStart(8,'0'),expires:Date.now()+900000}
 }else await request('sendmail',data)
 if(!modal.open||me?.id!==accountId)return
 const note=offline?'Демо · письмо не отправлено. Введите учебный код <b class="mailCode">'+demoCode.value+'</b>':verify?'Код отправлен на <b>'+esc(me.email)+'</b>. Проверьте также папку «Спам».':'Если аккаунт существует, письмо придёт на почту.'
 show('<h2>Введите код</h2><p class="break">'+note+'</p><p>Код действует 15 минут.</p><form data-form="reset"><input type="hidden" name="purpose" value="'+data.purpose+'"><input type="hidden" name="email" value="'+esc(data.email)+'">'+input('8 цифр из '+(offline?'примера':'письма'),'token','',8,'text','required inputmode="numeric" pattern="[0-9]{8}" autocomplete="one-time-code"')+(!verify?input('Новый пароль · от 10 символов','password','',128,'password'):'')+submit('Подтвердить')+'</form>'+btn('resend','Получить новый код','wide'))
 const resend=content.querySelector('[data-do=resend]')
 resend.onclick=async ev=>{
  ev.stopPropagation()
  resend.disabled=true
  try{await sendmail(data)}catch(e){error(e)}finally{resend.disabled=false}
 }
 if(!offline){
  const until=Date.now()+60000
  function tick(){
   if(!resend.isConnected)return
   const left=Math.ceil((until-Date.now())/1000)
   resend.disabled=left>0
   resend.textContent=left>0?'Новый код через '+left+' с':'Получить новый код'
   if(left>0)setTimeout(tick,1000)
  }
  tick()
 }
 content.querySelector('[name=token]').focus()
}

function moderation(){
 return '<details class="box"><summary>Жалобы и фотографии</summary>'+
 (state.stories||[]).map(s=>'<p>'+esc(s.title)+' · '+esc(s.body)+'</p>'+(s.approved?'':btn('publishStory','Опубликовать','',s.id))+btn('removeStory','Снять','',s.id)).join('')+
 btn('casesDesk','Открыть жалобы · '+state.reports.length,'wide')+
 state.users.filter(u=>u.photo&&!u.avatar_ok).map(u=>'<p>'+esc(u.name)+'</p><img width="100" src="/avatar/'+u.id+'">'+btn('photoOk','Одобрить','',u.id)+btn('photoRemove','Удалить','',u.id)).join('')+'</details>'
}

let room=null
const chatDrafts=new Map()
function chatList(){
 const chats=state.events.filter(e=>e.status==='approved'&&(hosted(e)||e.joined))
 show('<h2>Чаты событий</h2><input id="chatQuery" type="search" placeholder="Событие или город" aria-label="Поиск чатов"><div class="modes" id="chatKinds"></div><div id="chatMatches"></div>')
 let mode='all'
 const query=$('#chatQuery')
 function paint(){
  const tabs=[['all','Все'],['new','Непрочитанные'],['draft','Черновики']]
  $('#chatKinds').innerHTML=tabs.map(([key,label])=>'<button type="button" value="'+key+'" class="'+(key===mode?'active':'')+'">'+label+'</button>').join('')
  const clean=s=>s.toLowerCase().replaceAll('ё','е')
  const rows=chats.filter(e=>clean(e.title+' '+e.city).includes(clean(query.value.trim()))&&(mode==='all'||(mode==='new'?e.unread:chatDrafts.has(e.id))))
  $('#chatMatches').innerHTML=rows.sort((a,b)=>(b.unread||0)-(a.unread||0)).map(e=>btn('chat',artwork(e)+'<span>'+esc(e.title)+'<small>'+(chatDrafts.has(e.id)?'Черновик · ':'')+date(e.date)+(e.quiet?' · Без звука':'')+'</small></span>'+(e.unread?'<b>+'+e.unread+'</b>':icon('right')),'wide chatLine',e.id)).join('')||'<p>'+(chats.length?'Нет подходящих чатов':'Чат появится после получения билета')+'</p>'
 }
 $('#chatKinds').onclick=ev=>{if(ev.target.value){mode=ev.target.value;paint()}}
 query.oninput=paint;paint()
}
function extras(m){
 const buttons=(labels,kind)=>labels.map((v,i)=>{
  const c=m.counts?.find(c=>c.kind===kind&&c.value===i)
  return btn(kind,esc(v)+' '+(c?.n||''),(kind==='vote'?'wide ':'')+(c?.mine?'primary':''),m.id+'-'+i)
 }).join('')
 return (m.image?'<button class="chatImage" type="button" aria-expanded="false" aria-label="Увеличить фото" data-do="zoomChat"><img alt="Фото в чате" src="'+(offline?esc(m.image):'/media/'+m.id)+'"></button>':'')+'<div>'+buttons(m.poll||[],'vote')+buttons(['👍','🔥','❤️'],'reaction')+'</div>'
}
function resetChatSearch(){
 $('#findMessage').value=''
 $('#messages').photos=false
 $('.chatTabs button').setAttribute('aria-pressed','false')
 searchMessages()
}
function searchMessages(){
 const q=$('#findMessage').value.trim().toLowerCase().replaceAll('ё','е')
 let found=0
 for(const row of document.querySelectorAll('#messages .msg')){
  row.hidden=($('#messages').photos&&!row.querySelector('.chatImage'))||!row.dataset.search.replaceAll('ё','е').includes(q)
  if(!row.hidden)found++
 }
 $('#noResults').hidden=(!q&&!$('#messages').photos)||!!found
}
function historyBox(id){
 return '<details id="historyBox" data-event="'+id+'" class="box historyBox"><summary>Искать по более ранним сообщениям</summary><form data-form="historySearch"><label>Текст, имя или вариант опроса<input type="search" name="query" required minlength="2" maxlength="80" autocomplete="off" placeholder="Введите минимум 2 символа"></label>'+submit('Искать в истории')+'</form><p id="historyStatus" role="status" class="muted"></p><div id="historyResults"></div><button hidden class="wide" data-do="historyMore">Искать раньше</button></details>'
}
async function searchHistory(panel,more=false){
 if(!panel?.isConnected||!modal.open||panel.loading)return
 const form=panel.querySelector('form'),query=more?panel.query:form.elements.query.value.trim()
 if(query.length<2)return
 const previous=more?panel.cursor:null
 if(more&&!previous)return
 panel.loading=true
 const status=panel.querySelector('#historyStatus'),results=panel.querySelector('#historyResults'),moreButton=panel.querySelector('[data-do=historyMore]'),button=form.querySelector('button')
 if(!more){panel.query=query;panel.cursor=null;panel.searched=0;panel.matches=0;results.replaceChildren();moreButton.hidden=true}
 status.textContent='Ищем «'+query+'»…'
 button.disabled=moreButton.disabled=true
 try{
  const r=await fetch('/chat/'+panel.dataset.event+'/search',{method:'POST',headers:{'X-Tusa':'2','Content-Type':'application/json'},body:JSON.stringify({query,...(previous?{before:previous}:{})}),signal:AbortSignal.timeout(10000)})
  if(!panel.isConnected||!modal.open)return
  if(r.status===401||r.status===403){results.replaceChildren();moreButton.hidden=true;panel.cursor=null;status.textContent='Чат больше недоступен';return}
  if(!r.ok)throw Error('Не удалось выполнить поиск')
  const result=await r.json()
  if(!panel.isConnected||!modal.open)return
  panel.cursor=result.nextBefore;panel.searched+=result.searched;panel.matches+=result.items.length
  results.insertAdjacentHTML('beforeend',result.items.map(m=>'<article class="historyResult"><small>'+esc(m.name)+' · '+date(m.stamp,true)+'</small>'+(m.quote?'<blockquote>'+esc(m.quote)+'</blockquote>':'')+'<p>'+esc(m.body)+'</p>'+(m.poll.length?'<ul>'+m.poll.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'')+'</article>').join(''))
  status.textContent='Запрос «'+query+'» · найдено '+panel.matches+' · просмотрено '+panel.searched+(panel.cursor?' · можно продолжить':' · больше сообщений нет')
  moreButton.hidden=!panel.cursor
 }catch{
  if(panel.isConnected&&modal.open)status.textContent='Не удалось загрузить историю. Повторите поиск.'
 }finally{panel.loading=false;button.disabled=moreButton.disabled=false}
}
function openChat(id){
 const e=eventBy(id)
 show('<div class="roomTitle">'+artwork(e)+'<h2>'+esc(e.title)+'</h2></div><div id="roomInfo" class="bar"></div><input type="search" id="findMessage" placeholder="Поиск по последним 100 сообщениям" aria-label="Поиск по сообщениям">'+(offline?'':historyBox(id))+'<div id="pinBar"></div><div id="messages" role="log" aria-label="Чат события"></div><p id="noResults" hidden>Ничего не найдено</p><button hidden id="replyPreview" class="wide" data-do="clearReply"></button><form id="chatForm" data-form="chat"><input name="body" placeholder="Сообщение" maxlength="800"><button class="primary">Отправить</button><details><summary>Фото или опрос</summary><input type="file" name="picture" accept="image/png,image/jpeg,image/webp"><label>Вопрос укажите в сообщении, варианты по одному на строку<textarea name="poll"></textarea></label></details></form>')
 room=id
 const body=$('#chatForm').elements.body
 body.value=chatDrafts.get(id)||''
 body.addEventListener('input',()=>{if(body.value.trim())chatDrafts.set(id,body.value);else chatDrafts.delete(id)})
 $('#findMessage').oninput=searchMessages
 $('#findMessage').insertAdjacentHTML('afterend','<div class="chatTabs">'+btn('photosOnly',icon('image')+' Только фото')+btn('chatBottom',icon('arrow')+' К последним')+'</div>')
 $('.chatTabs button').setAttribute('aria-pressed','false')
 const picture=$('#chatForm').elements.picture
 picture.insertAdjacentHTML('afterend','<div id="chatPreview" hidden><img alt="Вложение"><button type="button" data-do="removePicture">Убрать фото</button></div>')
 picture.onchange=async()=>{
  const file=picture.files[0],preview=$('#chatPreview')
  preview.hidden=true
  if(!file)return
  try{
   const url=await readPicture(file)
   if(picture.isConnected&&file===picture.files[0]){
    preview.querySelector('img').src=offline?url:'data:'+file.type+';base64,'+url
    preview.hidden=false
   }
  }catch(err){if(picture.isConnected){picture.value='';error(err)}}
 }
 $('#chatForm').onreset=()=>{if($('#chatPreview'))$('#chatPreview').hidden=true}
 chatUpdate()
}
async function chatUpdate(data){
 const id=room,log=$('#messages')
 if(!id||!log||!modal.open||log.sending)return
 // A delayed poll must never overwrite the response to a newer chat action.
 const revision=log.revision=(log.revision||0)+1
 const form=$('#chatForm')
 if(data){
  log.sending=true
  if(form.elements.body)form.elements.body.readOnly=true
 }
 try{
  let result
  if(offline){
   const key='neon18-chat-'+local.account.id+'-'+id
   let items=JSON.parse(localStorage.getItem(key)||'[]')
   if(['reaction','vote'].includes(data?.op)){
    const m=items.find(m=>m.id===data.id)
    const old=m.counts?.find(c=>c.kind===data.op)
    m.counts=(m.counts||[]).filter(c=>c.kind!==data.op)
    if(old?.value!==data.value)m.counts.push({kind:data.op,value:data.value,n:1,mine:true})
   }
   if(data?.body)items.unshift({reply:data.reply,image:data.image,poll:data.poll,body:data.body,name:me.name,mine:true,id:Date.now(),stamp:Date.now()})
   if(data?.op==='delete')items=items.filter(m=>m.id!==data.id)
   if(data?.op==='unpin')items.forEach(m=>{if(m.id===data.id)m.pinned=false})
   if(data?.op==='pin')items.forEach(m=>m.pinned=m.id===data.id)
   localStorage.setItem(key,JSON.stringify(items))
   for(const m of items)m.quote=items.find(v=>v.id===m.reply)?.body.slice(0,100)
   if(data?.op==='quiet')localStorage.setItem(key+'-quiet',String(data.value))
   const pin=items.find(m=>m.pinned)
   items=items.slice(0,100)
   if(pin&&!items.includes(pin))items[99]=pin
   result={items,online:1,quiet:localStorage.getItem(key+'-quiet')==='true',mod:hosted(eventBy(id))||me.admin}
  }else{
   const r=await fetch('/chat/'+id,data?{method:'POST',headers:{'X-Tusa':'2','Content-Type':'application/json'},body:JSON.stringify(data)}:{})
   if(!log.isConnected||log.revision!==revision)return
   if(!r.ok){
    if(r.status===401||(!data&&r.status===403))modal.close()
    const info=await r.json().catch(()=>({}))
    throw Error(info.error||'Чат недоступен')
   }
   result=await r.json()
  }
  if(!log.isConnected||log.revision!==revision||!eventBy(id))return
  eventBy(id).quiet=result.quiet
  let infoHtml='<small>Онлайн · '+result.online+'</small>'+btn('quiet',result.quiet?'Включить уведомления':'Выключить уведомления','clear')
  if(!offline&&hosted(eventBy(id))&&published(eventBy(id)))infoHtml+=btn('announce','Объявление','wide')
  if(data?.op==='flag')$('.error').textContent='Жалоба отправлена модератору'
  const locked=result.locked>Date.now()
  if(!result.archived){
   for(const el of $('#chatForm').elements)el.disabled=locked
   if(locked)infoHtml+='<p>Только чтение до '+date(result.locked,true)+'</p>'
  }
  const info=$('#roomInfo')
  if(info.lastMarkup!==infoHtml)info.innerHTML=info.lastMarkup=infoHtml
  function controls(m){
   if(m.mine||offline)return ''
   let html=btn('flag','Пожаловаться','clear',m.id)+btn('ignore','Скрыть автора','clear',m.author)
   if(result.mod&&!m.staff&&m.author!==eventBy(id).owner){
    const paused=m.locked>Date.now()
    html+='<button data-do="silence" data-id="'+m.id+'" data-locked="'+paused+'">'+(paused?'Разблокировать':'Запретить писать на сутки')+'</button>'
   }
   return html
  }
  const bottom=log.scrollHeight-log.scrollTop-log.clientHeight<50
  const pinned=result.items.find(m=>m.pinned)
  const markup=result.items.sort((a,b)=>a.id-b.id).map(m=>{
   const terms=[m.name,m.body,m.quote,...(m.poll||[])].join(' ').toLowerCase()
   const reply=result.archived||locked?'':btn('reply','Ответить','clear',m.id)
   const tools=result.mod?btn(m.pinned?'unpin':'pin',m.pinned?'Открепить':'Закрепить','clear',m.id)+btn('delete','Удалить','clear',m.id):''
   return '<div class="msg '+(m.mine?'mine':'')+'" id="message-'+m.id+'" data-search="'+esc(terms)+'"><small>'+esc(m.name)+' · '+date(m.stamp)+'</small>'+
    (m.quote?btn('jumpPin','↳ '+esc(m.quote),'quoted',m.reply):'')+'<span class="original">'+esc(m.body)+'</span>'+extras(m)+reply+controls(m)+tools+'</div>'
  }).join('')||'<p>Здесь можно обсудить встречу с участниками события.</p>'
  if(markup!==log.lastMarkup){
   const scroll=log.scrollTop
   log.innerHTML=log.lastMarkup=markup
   searchMessages()
   log.scrollTop=bottom||data?.body?log.scrollHeight:scroll
  }
  const banner=pinned?btn('jumpPin','<b>Закреплено</b><span>'+esc(pinned.body)+'</span>','',pinned.id):''
  const bar=$('#pinBar')
  if(bar.lastMarkup!==banner)bar.innerHTML=bar.lastMarkup=banner
  if(data?.body&&!data.op){resetChatSearch();log.scrollTop=log.scrollHeight;chatDrafts.delete(id);$('#chatForm').reset();delete $('#chatForm').dataset.reply;$('#replyPreview').hidden=true}
  if(result.archived)$('#chatForm').innerHTML='Чат в архиве'
  eventBy(id).unread=0
  updateCount()
 }catch(err){if(log.isConnected&&revision===log.revision)error(err)}
 finally{
  if(data){
   log.sending=false
   if(form.elements.body)form.elements.body.readOnly=false
  }
 }
}
async function inbox(){
 if(!me)return auth()
 try{
  await load()
  if(me)renderInbox('all')
 }catch(e){error(e)}
}
function renderInbox(tab){
 const alerts=state.alerts||[]
 const chats=state.events.filter(e=>e.unread&&!e.quiet)
 const fresh=alerts.filter(a=>!a.seen)
 const chatRows=tab==='events'?[]:chats.map(e=>btn('chat','<b>'+esc(e.title)+'</b><small>Новых сообщений · '+e.unread+'</small>','notice fresh',e.id))
 const items=tab==='chats'?[]:tab==='new'?fresh:alerts
 const rows=items.map(a=>{
  const text='<b>'+esc(a.title)+'</b><span>'+esc(a.body)+'</span><small>'+date(a.stamp)+'</small>'
  const style='notice'+(a.seen?'':' fresh')
  if(a.body.startsWith('Как прошла встреча?')&&eventBy(a.event)?.surveyDue)return btn('survey',text,style,a.event)
  if(a.event===0)return btn(a.body.startsWith('Друзья')?'circle':a.body.startsWith('Поддержка')?'support':a.body.startsWith('Организатор')?'account':a.body.startsWith('Безопасность')?'security':a.body.startsWith('Подписка')?'plan':'finance',text,style)
  if((a.body.includes('упомянули')||a.body.startsWith('Объявление'))&&eventBy(a.event)?.joined)return btn('chat',text,style,a.event)
  return eventBy(a.event)?btn('detail',text,style,a.event):'<div class="'+style+'">'+text+'</div>'
 })
 const tabs=[['all','Все'],['new','Новые'],['events','Оповещения'],['chats','Чаты']]
 show('<h2>Уведомления</h2><div class="modes inboxTabs">'+tabs.map(([k,v])=>btn('inboxTab',v,k===tab?'active':'',k)).join('')+'</div>'+
 (fresh.length&&tab!=='chats'?btn('readAll','Прочитать все оповещения · '+fresh.length,'wide',alerts[0].id):'')+
 (chatRows.concat(rows.map((row,i)=>row+(!items[i].seen&&items[i].id?btn('readOne','✓ Отметить прочитанным','readSingle',items[i].id):''))).join('')||'<p class="localHint">Здесь пока нет уведомлений.</p>')+
 (offline?'<p class="localHint">В демо доступны локальные уведомления. Напоминания можно добавить в календарь из билета.</p>':
 '<h3>Напоминания о начале</h3><p class="localHint">За сутки и за два часа при открытом сайте. Не влияет на сообщения чатов и изменения событий.</p>'+btn('reminderMode',state.mutedReminders?'Включить напоминания':'Отключить напоминания','wide')))
}
async function inboxAction(action,id){
 const tab=$('.inboxTabs .active')?.dataset.id||'all'
 const current=content.firstChild
 try{
  await request(action==='reminderMode'?action:'read',action==='reminderMode'?{muted:!state.mutedReminders}:{id,one:action==='readOne'})
  await load()
  if(me&&modal.open&&current===content.firstChild)renderInbox(tab)
 }catch(e){error(e)}
}
function updateCount(){
 const count=state.events.reduce((sum,e)=>sum+(e.quiet?0:e.unread||0),0)
 const total=count+(state.alerts||[]).filter(a=>!a.seen).length
 $('#bell').hidden=!me
 $('#counter').textContent=total||''
 const el=$('nav [data-do=chats]')
 if(el)el.innerHTML=icon('talk')+'Чаты'+(count?' · '+count:'')
}
// The guest only reads their own state. The organizer's admission endpoint
// remains the single source of truth for check-in, including a revoked pass.
function planSnapshot(s){
 return JSON.stringify(s.events.filter(inSchedule).map(e=>[e.id,e.surveyDue,e.date,e.title,e.city,e.place,e.status,e.ticket,e.used,e.helper,e.waiting,e.queued,e.joined,e.refund,e.application,e.sent,e.incoming,e.tier,e.amount,e.lat,e.lng,e.remaining]))
}
function syncWallet(fresh){
 const open=modal.open&&content.querySelector('.ticket[data-pass-id]')
 const next=open&&fresh.events.find(e=>e.id===+open.dataset.passId)
 const old=open&&eventBy(+open.dataset.passId)
 const changed=open&&(!next||!old||next.ticket!==old.ticket||next.date!==old.date||next.place!==old.place||
  next.title!==old.title||next.city!==old.city||next.status!==old.status||next.used!==old.used||next.refund!==old.refund||
  (open.querySelector('.passQR')&&passStatus(next)))
 const onList=!modal.open&&['plans','home','account'].includes(section)
 if(!changed&&(!onList||planSnapshot(fresh)===planSnapshot(state)))return false
 state=fresh;me=state.me
 refreshCities();render()
 if(changed){
  if(!next?.ticket){
   show('<h2>Билет больше недоступен</h2><p>Проверьте статус заказа в профиле. Если билет передан другому гостю, старый QR-код уже не действует.</p>'+btn('plans','Мои билеты','primary wide'))
   return true
  }
  if(next.used){
   show('<div class="admittedGuest" role="status">'+icon('ticket')+'<h2>Вход отмечен</h2><p>'+esc(next.title)+'</p><p>Повторный проход по этому билету закрыт.</p></div>'+
    (canMeet(next)?btn('attendees',icon('users')+' Кто на месте','wide',next.id):'')+
    (next.status==='approved'?btn('chat','Чат события','primary wide',next.id):'')+btn('detail','К событию','wide',next.id))
   return true
  }
  expandPass(next.id)
 }
 return true
}
let refreshing=false
async function refreshSession(){
 if(document.hidden||!me||offline||busy||refreshing)return
 refreshing=true
 try{
  await pollSession()
 }finally{refreshing=false}
}
document.addEventListener('visibilitychange',()=>{
 if(!document.hidden&&modal.open&&content.querySelector('.ticket[data-pass-id]'))refreshSession()
})
setInterval(refreshSession,7000)
async function pollSession(){
 if(modal.open&&$('#atVenue'))await attendeeList(+$('#atVenue').dataset.id,'list',true)
 if(modal.open&&$('#messages'))await chatUpdate()
 if(modal.open&&$('#guestPanel'))await refreshGuests()
 try{
  const previous=state
  const fresh=await request()
  if(state!==previous||busy)return
  const hint=$('#passConnection')
  if(hint)hint.textContent=''
  if(fresh.legalRevision!==state.legalRevision){
   notify('Условия обновлены. Перезагрузите страницу перед продолжением.')
   return
  }
  if(fresh.me?.id!==me?.id){
   modal.close()
   await load()
   go('home')
   notify('Сеанс изменился. Проверьте аккаунт.')
   return
  }
  if(fresh.alerts?.[0]?.id>(state.alerts?.[0]?.id||0))notify([fresh.alerts[0].body,fresh.alerts[0].title].filter(Boolean).join(' · '))
  if(!modal.open&&['account','finance'].includes(section)&&fresh.me?.planRevision!==me?.planRevision){
   state=fresh;me=fresh.me;render();return
  }
  if(section==='admin'){
   for(const t of fresh.transfers||[]){
    const row=page.querySelector('[data-transfer="'+t.id+'"]')
    if(!row)continue
    const old=state.transfers.find(x=>x.id===t.id)
    if(t.suspended||t.status!==old?.status){
     row.outerHTML=transferRow(t,true)
     if(modal.open&&content.querySelector('form[data-id="'+t.id+'"]:is([data-form=payoutClaim],[data-form=payoutSent])')){
      modal.close();notify('Статус выплаты изменился. Обновите расчёты.')
     }
    }
   }
  }
  if(syncWallet(fresh))return
  if(section==='map'&&!busy){
   const snapshot=s=>JSON.stringify(s.events.map(e=>[e.id,e.date,e.lat,e.lng,e.place,e.status,e.used,e.helper,e.remaining,e.price,e.title,e.city,e.joined,e.host,e.liked,e.companions]))
   if(snapshot(fresh)!==snapshot(state)){
    const mapView=mapInstance&&[mapInstance.getCenter(),mapInstance.getZoom()]
    const detail=content.querySelector('[data-do=location]')
    if(detail&&modal.open){
     const current=fresh.events.find(e=>e.id===+detail.dataset.id)
     if(!current||!hasCoords(current))modal.close()
    }
    state=fresh;me=state.me
    refreshCities()
    render()
    if(mapView&&mapInstance)mapInstance.setView(...mapView,{animate:false})
    return
   }
  }
  if(state.room&&!busy&&!modal.open&&!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement?.tagName)&&['admin','home','account','plans'].includes(section)){
   const version=s=>JSON.stringify(s.events.map(e=>[e.id,e.remaining,e.status,e.used,e.revision,e.requests,e.helper,e.scanned]))
   if(version(fresh)!==version(state)){
    state=fresh;me=state.me
    render()
    return
   }
  }
  state.atVenue=fresh.atVenue
  state.alerts=fresh.alerts
  for(const e of state.events){
   const item=fresh.events.find(x=>x.id===e.id)
   e.quiet=item?.quiet
   if(!e.quiet&&item?.unread>(e.unread||0))notify('Новое сообщение · '+e.title)
   e.unread=item?.unread||0
  }
  updateCount()
 }catch{
  const hint=$('#passConnection')
  if(hint)hint.textContent='Не удалось обновить статус. Проверим снова при восстановлении связи.'
 }
}

load().then(()=>{
 if(!offline&&new URLSearchParams(location.search).has('second')){
  history.replaceState(null,'','/')
  return secondStep()
 }
 if(state.roomAccess&&!sessionStorage.getItem('roomHello')&&!location.hash){
  sessionStorage.setItem('roomHello','yes')
  roomPanel()
 }
 if(!offline&&!state.room&&'serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>notify('Установка недоступна на этом адресе'))
 if(!paymentReturn())openEventLink()
}).catch(e=>{
 page.setAttribute('aria-busy','false')
 page.innerHTML='<div class="box"><h2>Афиша временно недоступна</h2><p>'+esc(e.message)+'</p><button class="primary">Попробовать снова</button></div>'
 page.querySelector('button').onclick=()=>location.reload()
})



function organizerPanel(){
 const list=state.events.filter(hosted).sort((a,b)=>b.date-a.date)
 if(!list.length)return ''
 const sum=k=>list.reduce((v,e)=>v+(e[k]||0),0)
 const cards=offline?[[list.length,'Событий']]:[[sum('views'),'Просмотры'],[sum('tickets'),'Билеты'],[sum('scanned'),'Прошли на входе'],[sum('income').toLocaleString('ru')+' ₽','После возвратов']]
 return '<section class="box" id="studio"><div class="bar"><h3>Кабинет организатора</h3>'+btn('finance','Финансы')+'</div>'+btn('compare',icon('grid')+' Сравнить события','wide primary')+'<div class="metrics">'+cards.map(([v,t])=>'<div><h3>'+v+'</h3>'+t+'</div>').join('')+'</div>'+
 (offline?'<small>Демо · продажи и посещаемость доступны на сервере</small>':'<small>Выручка до комиссии, за вычетом завершённых возвратов.</small>')+
 list.map(e=>`<article class="saleRow"><div class="saleInfo">${btn('detail',esc(e.title),'clear',e.id)}
 <small>${date(e.date)} · ${esc(statusText[e.status]||e.status)}</small>
 ${offline?'':'<progress max="'+e.cap+'" value="'+e.tickets+'" aria-label="Заполненность"></progress><small>'+e.tickets+' из '+e.cap+' мест · '+e.income+' ₽</small>'}</div>
 <div class="actions">${e.status==='approved'?btn('guests','Контроль входа','',e.id):''}${btn('performance','Продажи и скидки','',e.id)}</div></article>`).join('')+'</section>'
}
function performance(e){
 const totals=e.breakdown||[]
 const sum=k=>totals.reduce((n,r)=>n+r[k],0)
 const money=n=>n.toLocaleString('ru')+' ₽'
 const report=offline?'<p>Отчёт по оплатам доступен на сервере.</p>':`
 <div class="metrics"><div><h3>${e.tickets} / ${e.cap}</h3>Места</div><div><h3>${e.scanned}</h3>На входе</div></div>
 ${totals.map(r=>'<div class="saleRow"><b>'+esc(r.tier)+' × '+r.sold+'</b><strong>'+money(r.gross)+'</strong></div>').join('')||'<p>Оплаченных заказов пока нет.</p>'}
 <div class="bar"><span>Возвращено</span><b>${money(sum('returned'))}</b></div>
 <div class="bar"><span>Выручка до комиссии</span><b>${money(e.income)}</b></div>
 <p>Покупок со скидкой · ${sum('discounted')}<br>Сумма скидок · ${money(sum('savings'))}</p>
 <small>Включены оплаченные заказы, в том числе с последующим возвратом. Учёт скидок ведётся с версии 32.</small>`
 show('<h2>'+esc(e.title)+'</h2>'+btn('trends',icon('grid')+' Динамика по дням','primary wide',e.id)+report+(published(e)&&e.price&&hosted(e)?'<form data-form="setPromo" data-id="'+e.id+'">'+input('Промокод на 10%', 'promo',e.promo||'',32,'text','autocomplete="off"')+'<small>Действует один код. Чтобы отключить скидку, очистите поле и сохраните. Суммы уже открытых заказов сохранятся.</small>'+submit('Сохранить промокод')+'</form>':''))
}

function program(e){
 return Object.entries({schedule:'Программа',dress:'Дресс-код',rules:'Правила',faq:'Вопросы и ответы'})
  .filter(([key])=>e[key])
  .map(([key,title])=>'<h3>'+title+'</h3><p style="white-space:pre-line">'+esc(e[key])+'</p>').join('')
}

function setupWizard(form,event,template){
 const panels=[...form.querySelectorAll('section')]
 const titles=['Место и время','Программа и правила','Места и билеты','Афиша','Как увидят гости']
 const fields=form.elements
 const key='tusa18-draft-'+(offline?'demo'+local.account.id:'site')+'-'+me.id+'-'+(event?.id||'new')
 form.dataset.draft=key
 form.noValidate=true
 let step=0
 let posterUrl
 const status=$('#draftState')
 const back=$('#backStep'),next=$('#nextStep'),send=form.querySelector('[type=submit]')
 const draft=()=>{
  if(state.room)return
  const values=Object.fromEntries(new FormData(form))
  delete values.picture
  delete values.extraPhotos
  for(const field of ['place','lat','lng','promo','responsible','quiet'])delete values[field]
  try{
   localStorage.setItem(key,JSON.stringify({values,token:form.dataset.token}))
   status.textContent='Черновик без адреса, координат, промокода и фото сохранён на устройстве.'
  }catch{status.textContent='Браузер не смог сохранить черновик'}
 }
 const apply=data=>{
  for(const [name,value] of Object.entries(data)){
   const field=fields.namedItem(name)
   if(!field||field.type==='file')continue
   if(field.type==='checkbox')field.checked=!!value
   else field.value=value
  }
 }
 if(event||template){
  const source=event||template
  const names=['age','schedule','dress','rules','faq']
  if(template)names.push('title','city','place','description','genre','cap','art','price','early','vip','private','approval')
  for(const k of names)if(source[k]!=null)apply({[k]:source[k]})
 }
 let saved
 try{if(!state.room)saved=JSON.parse(localStorage.getItem(key))}catch{}
 if(saved&&confirm('Восстановить черновик «'+(saved.values.title||'Без названия')+'»? Отмена откроет новую форму.')){
  for(const box of form.querySelectorAll('[type=checkbox]'))box.checked=false
  apply(saved.values)
  if(saved.token)form.dataset.token=saved.token
  status.textContent='Черновик восстановлен. Проверьте вложения.'
 }
 form.addEventListener('input',draft)
 function preview(){
  const v=Object.fromEntries(new FormData(form))
  const place=v.private?'Адрес после получения билета':v.place
  $('#review').innerHTML=artwork({...v,poster:event?.poster,id:event?.id})+
   '<h3>'+esc(v.title)+'</h3><b>'+date(Date.parse(v.date),true)+'</b><p>'+esc(v.city)+' · '+esc(place)+'</p>'+
   '<p>'+esc(v.description)+'</p>'+program(v)+'<p>'+Number(v.cap)+' мест · '+money({...v,price:+v.price})+
   (+v.vip?' · VIP '+Number(v.vip)+' ₽':'')+(+v.early?' · Early Bird '+Number(v.early)+' ₽':'')+
   (v.approval?' · По заявке':'')+'</p><small>Публикация после проверки модератором</small>'
  const review=$('#review')
  if(+v.price){
   const estimate=(v.price*100-ticketFee(+v.price))*v.cap
   review.insertAdjacentHTML('beforeend','<div class="box"><small>Если продать все места по обычному тарифу · комиссия '+feeLabel()+'</small>'+moneyLine('Организатору',estimate)+'</div>')
  }
  if(v.weeks>1)review.insertAdjacentHTML('beforeend','<p>Отдельные даты на модерацию</p>'+Array.from({length:Number(v.weeks)},(_,i)=>date(Date.parse(v.date)+i*604800000,true)).join('<br>'))
  if(v.releaseAt)review.insertAdjacentHTML('beforeend','<p>Публикация с '+date(Date.parse(v.releaseAt),true)+'</p>')
  for(const file of fields.extraPhotos.files){
   const image=new Image()
   image.src=URL.createObjectURL(file)
   image.onload=image.onerror=()=>URL.revokeObjectURL(image.src)
   image.className='slideImage'
   review.append(image)
  }
  if(v.picture.size){
   const image=new Image()
   posterUrl=URL.createObjectURL(v.picture)
   image.src=posterUrl
   image.className='posterFile'
   $('#review .art').replaceChildren(image)
  }
 }
 function renderStep(){
  if(posterUrl)URL.revokeObjectURL(posterUrl)
  panels.forEach((panel,index)=>panel.hidden=index!==step)
  $('#steps').value=step+1
  $('#quietRule').hidden=form.elements.genre.value!=='Квартирники'
  form.elements.quiet.required=!$('#quietRule').hidden
  form.elements.cap.max=form.elements.capacity.value||5000
  form.elements.capacity.oninput=()=>{form.elements.cap.max=form.elements.capacity.value||5000}
  $('#stepTitle').textContent=(step+1)+' / 5 · '+titles[step]
  back.hidden=step===0
  next.hidden=step===4
  send.hidden=step!==4
  next.textContent=step===3?'Предпросмотр':'Далее'
  $('.error').textContent=''
  if(step===4)preview()
  modal.scrollTop=0
 }
 back.onclick=()=>{step--;renderStep()}
 next.onclick=()=>{
  for(const el of panels[step].querySelectorAll('input,textarea,select')){
   if(el.required&&el.type!=='file')el.value=el.value.trim()
   if(!el.checkValidity()){
    const details=el.closest('details')
    if(details)details.open=true
    el.reportValidity()
    return
   }
  }
  const v=Object.fromEntries(new FormData(form))
  const start=Date.parse(v.date)
  if(step===0&&(!(start>Date.now()+1000)||start>Date.now()+730*86400000))return error(Error('Выберите будущую дату в пределах 730 дней'))
  if(step===0&&!!v.lat!==!!v.lng)return error(Error('Укажите обе координаты'))
  const publicText=step===0?[v.title]:[v.description,v.dress,v.rules,v.faq,v.schedule]
  if(step<=1&&v.private&&publicText.some(t=>t.toLowerCase().includes(v.place.toLowerCase())))return error(Error('Уберите адрес из публичных полей'))
  if(step===2&&(+v.early>+v.price||(+v.vip&&(!+v.price||+v.vip<+v.price))))return error(Error('Проверьте цены VIP и Early Bird'))
  if(step===0&&v.releaseAt&&Date.parse(v.releaseAt)>=start)return error(Error('Публикация должна быть до начала встречи'))
  if(step===0&&start+(Number(v.weeks||1)-1)*604800000>Date.now()+730*86400000)return error(Error('Последняя встреча должна быть в пределах двух лет'))
  const files=[...fields.picture.files,...fields.extraPhotos.files]
  if(step===3&&(fields.extraPhotos.files.length>2||files.reduce((sum,file)=>sum+file.size,0)>3000000))
   return error(Error('Афиша и до двух фото, суммарно до 3 МБ'))
  draft()
  step++
  renderStep()
 }
 if(!event){
  form.dataset.token??=Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')
 }
 modal.addEventListener('close',()=>{if(posterUrl)URL.revokeObjectURL(posterUrl)},{once:true})
 renderStep()
}

function passwordInput(){
 return input('Текущий пароль','password','',128,'password','required autocomplete="current-password"')
}
function codeInput(){
 return input('Код из приложения','code','',6,'text','required inputmode="numeric" autocomplete="one-time-code"')
}
function secondStep(){
 show('<h2>Второй шаг входа</h2><form data-form="second">'+input('Код приложения или резервный код','code','',40,'text','required autocomplete="one-time-code"')+submit('Войти')+'</form>'+btn('login','Вернуться к входу','wide'))
}
function securityPanel(){
 const devices=state.devices.map(d=>'<div class="box"><b>'+esc(d.label)+'</b><p>'+date(d.stamp,true)+' · '+(d.current?'Это устройство':d.active?'Активен':'Завершён')+'</p>'+
 (d.active&&!d.current?btn('revokeDevice','Завершить сеанс','wide',d.id):'')+'</div>').join('')
 const blocked=state.ignored.map(u=>'<div class="bar">'+esc(u.name)+btn('unignore','Показывать', '',u.id)+'</div>').join('')
 show('<h2>Безопасность</h2>'+btn('password','Сменить пароль','wide')+
 (state.factor&&state.safety?.mandatory?'<p>Для администратора второй шаг обязателен.</p>':state.factor?btn('disableFactor','Отключить второй шаг','wide'):btn('setupFactor','Подключить аутентификатор','primary wide'))+
 '<h3>История входов</h3>'+devices+btn('endSessions','Выйти на других устройствах','wide')+
 (blocked?'<h3>Скрытые авторы</h3>'+blocked:'')+(!me.admin?btn('erase','Удалить профиль','wide danger'):''))
}

function venueKey(e){
 return JSON.stringify([e.city,e.place].map(value=>value.trim().toLowerCase().replace(/\s+/g,' ')))
}
function publicShows(){
 return visible().filter(e=>!e.private&&e.place).sort((a,b)=>a.date-b.date)
}
function venues(){
 const city=$('#city').value
 const query=$('#query').value.trim().toLowerCase()
 const groups=new Map()
 const available=new Set()
 for(const e of publicShows()){
  if(city&&city!==e.city)continue
  available.add(e.genre)
  if(category&&e.genre!==category)continue
  if(![e.place,e.city,e.title,e.genre].join(' ').toLowerCase().includes(query))continue
  const key=venueKey(e)
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(e)
 }
 const filters=['',...available].map(g=>btn('venueType',esc(g||'Все форматы'),category===g?'active':'',esc(g))).join('')
 const cards=[...groups.values()].map(list=>{
  const first=list[0]
  const price=Math.min(...list.map(e=>e.price))
  const genres=[...new Set(list.map(e=>e.genre))].join(' · ')
  return '<article class="card venueCard">'+btn('venue',artwork(first)+
   '<strong>'+esc(first.place)+'</strong><small>'+esc(first.city)+' · '+esc(genres)+'</small>'+
   '<div class="bar"><span class="date">'+date(first.date)+'</span><span class="badge">'+
   (price?'от '+price+' ₽':'Есть бесплатный вход')+'</span></div>','open',first.id)+'</article>'
 }).join('')
 page.innerHTML='<div class="bar title"><h2>Площадки</h2>'+btn('map',icon('pin')+' Карта событий','dark')+'</div>'+
  '<div class="modes">'+filters+'</div><div class="grid venues">'+cards+'</div>'+
  (cards?'':'<div class="empty"><h3>Площадок по этому запросу нет</h3>'+btn('clearVenue','Сбросить фильтры','primary')+'</div>')
}
function venueDetails(e){
 if(!e||e.private)return
 const list=publicShows().filter(v=>venueKey(v)===venueKey(e))
 show('<h2>'+esc(e.place)+'</h2><p>'+esc(e.city)+'</p>'+grid(list))
}
window.addEventListener('popstate',()=>{
 if(offline||!state)return
 go(location.pathname==='/venues'?'venues':'home')
})

const npdLink='<a class="reportLink" href="https://npd.nalog.ru/check-status/" target="_blank" rel="noopener noreferrer">Проверить на сайте ФНС ↗</a>'
function npdCard(c,admin=false){
 const outdated=c.npdDay&&c.npdDay!==state.npdDay
 const valid=!outdated&&c.npdState==='yes'
 const title=offline?'Учебная заявка · ФНС не запрашивалась':outdated?'Обновите статус за сегодня':
  ({yes:'НПД подтверждён',no:'По этому ИНН НПД не подтверждён',waiting:'Проверка начата',unknown:'Сервис ФНС не ответил'})[c.npdState]||'Проверка ещё не выполнена'
 const actions=offline||valid?'':btn('checkNpd','Обновить статус НПД','',c.user)+
  (admin&&c.npdState==='unknown'&&!outdated?btn('manualNpd','Записать ручную сверку','',c.user):'')
 return '<div class="npdStatus"><b>'+title+'</b>'+
  (c.npdDay?'<small>'+esc(c.npdDay)+' · Москва'+(c.npdSource==='manual'?' · сверил администратор':'')+'</small>':'')+
  '<p>'+(offline?'Статус можно проверить в серверной версии.':valid?'Статус действует до конца дня по Москве. Для платных продаж обновляйте его ежедневно.':'Для платных продаж и выплат нужна положительная проверка за сегодня.')+'</p>'+
  '<div class="actions">'+actions+npdLink+'</div></div>'
}
function hostPanel(){
 if(state.room||offline&&me.admin)return ''
 const c=state.checks?.find(c=>c.user===me.id)
 const processing=me.trusted||c?.status==='pending'
 return '<section class="box hostVerify"><h3>Проверка организатора</h3><p>'+
  (me.trusted?'Организатор проверен':c?.status==='pending'?'Заявка на рассмотрении. Администратор отдельно сверит личность и реквизиты.':esc(c?.reason||'Выберите, от чьего имени будете продавать билеты.'))+'</p>'+
  (processing?c?.registry==='НПД'?npdCard(c):'':'<div class="actions">'+btn('npdForm','Самозанятый без ИП','primary')+btn('hostForm','ИП или организация')+'</div>')+'</section>'
}
function npdForm(){
 if(state.room||!me||offline&&me.admin)return
 if(!offline&&state.mail&&!me.verified)return mailbox('verify')
 const demo=offline?'<p>Демо · используются вымышленные данные. Запрос в ФНС не отправляется.</p>':''
 const fields=offline?'<input type="hidden" name="company" value="Демо"><input type="hidden" name="inn" value="Демо"><p>Учебный профиль · ИНН скрыт</p>':
  input('Фамилия, имя и отчество (если есть)','company','',140)+
  input('ИНН физического лица','inn','',12,'text','required inputmode="numeric" pattern="[0-9]{12}" autocomplete="off" placeholder="12 цифр"')+
  '<label><input name="npdConsent" type="checkbox" required> Разрешаю передавать мой ИНН в ФНС для проверки статуса НПД сегодня и при повторной сверке заявки или действующего профиля продавца.</label>'+
  legalLink('privacy','Обработка данных')+
  '<details class="rules" '+(state.live?'open':'')+'><summary>Публичные данные продавца</summary>'+
  '<p>Для реальных продаж заполните все поля. Укажите адрес для обращений, не адрес закрытого события.</p>'+
  input('Адрес для обращений','address','',258,'text',state.live?'required':'')+
  input('Электронная почта','contact','',160,'email',state.live?'required':'')+
  input('Часы работы','hours','',100,'text',state.live?'required':'')+
  '<label><input type="checkbox" name="disclose" '+(state.live?'required':'')+'> Разрешаю показывать покупателям ФИО, ИНН, статус продавца, адрес для обращений, почту и часы работы после одобрения.</label></details>'
 show('<div class="npdIntro"><small>Проверка организатора</small><h2>Самозанятый без ИП</h2>'+demo+
  '<p>Проверяем статус налога на профессиональный доход (НПД) на сегодня по Москве. Принадлежность ИНН отдельно проверяет администратор.</p></div>'+
  '<form data-form="applyHost"><input name="kind" type="hidden" value="npd">'+fields+
  submit(offline?'Создать учебную заявку':'Проверить и отправить заявку')+'</form>'+npdLink)
}

function hostForm(){
 const disclosure=offline?'':'<details class="rules" '+(state.live?'open':'')+'><summary>Публичные данные продавца</summary>'+
 '<p>Для платных событий нужны официальные реквизиты. Укажите адрес для обращений и рабочие контакты. Не публикуйте частный адрес проведения мероприятия.</p>'+
 input('Адрес продавца для обращений','address','',258,'text',state.live?'required':'')+
 input('Почта для покупателей','contact','',160,'email',state.live?'required':'')+
 input('Режим работы','hours','',100,'text',state.live?'required':'')+
 '<label><input name="disclose" type="checkbox" '+(state.live?'required':'')+'> Подтверждаю право разместить название, ИНН, ОГРН или ОГРНИП, адрес, почту и часы работы в карточках платных событий после проверки.</label>'+
 legalLink('organizers','Правила для организаторов')+'</details>'
 show('<h2>Проверка организатора</h2><p>'+(offline?'Демо · используйте только вымышленные реквизиты.':'Проверяем формат и контрольные цифры. Сотрудник вручную сверяет данные с реестром ФНС и проверяет полномочия.')+'</p><form data-form="applyHost">'+input('Название компании или ИП','company','',140)+input('ИНН','inn','',12,'text','required inputmode="numeric" pattern="[0-9]{10}([0-9]{2})?"')+input('ОГРН или ОГРНИП','registry','',15,'text','required inputmode="numeric" pattern="[0-9]{13}([0-9]{2})?"')+disclosure+submit('Отправить на проверку')+'</form>')
}
function hostQueue(){
 const pending=state.checks?.filter(c=>c.status==='pending'||c.registry==='НПД'&&c.status==='approved'&&
   (c.npdDay!==state.npdDay||c.npdState!=='yes'))||[]
 return pending.length?'<section class="box"><h3>Проверка организаторов · '+pending.length+'</h3>'+pending.map(c=>'<p class="break">'+esc(c.company)+' · '+esc(c.name)+' №'+c.user+'<br>ИНН '+esc(c.inn)+(c.registry==='НПД'?' · Самозанятый</p>'+npdCard(c,true):' · ОГРН / ИП '+esc(c.registry)+'</p>')+(c.contact?'<p class="break">Для покупателей · '+esc(c.address)+' · '+esc(c.contact)+' · '+esc(c.hours)+'</p>':'')+(c.status==='pending'?'<div class="actions">'+(c.registry==='НПД'?'':'<a href="https://egrul.nalog.ru/" target="_blank" rel="noopener noreferrer">Реестр ФНС ↗</a>')+
 (c.registry!=='НПД'||c.npdDay===state.npdDay&&c.npdState==='yes'?btn('trust','Подтвердить','primary',c.user):'')+btn('refuseHost','Отклонить','',c.user)+'</div>':'')).join('')+'</section>':''
}

function supportPanel(){
 const n=state.cases?.filter(c=>!c.closed).length||0
 return `<section class="box bar"><div><h3>Поддержка</h3>${n?'Открыто обращений · '+n:'Вопросы, жалобы и споры'}</div>${btn('support','Мои обращения')}</section>`
}
function helpDesk(){
 show('<h2>Поддержка</h2>'+(offline?'<p>Локальное демо. Для ответа переключитесь в демо админки.</p>':'')+btn('supportEvent','Новое обращение','primary wide')+(state.cases||[]).map(t=>btn('supportView',`№${t.id} · ${esc(t.topic)} · ${t.closed?'Закрыто':t.messages.at(-1)?.staff?'Ответ поддержки':'В работе'}`,'wide',t.id)).join(''))
}
function helpText(){return '<label>Сообщение<textarea required maxlength="1500" name="body" placeholder="Не указывайте пароли и данные карты"></textarea></label>'+submit('Отправить')}
function helpForm(id){
 show(`<h2>Новое обращение</h2><p>${esc(eventBy(id)?.title||'Связаться с администрацией')}</p><form data-form="supportNew" data-id="${id||''}"><label>Тема<select name="topic">${['Вопрос','Жалоба','Обжалование','Спор','Платёж'].map(t=>'<option>'+t+'</option>').join('')}</select></label>${helpText()}</form>`)
}
function helpThread(id){
 const t=state.cases?.find(x=>x.id===id)
 if(!t)return helpDesk()
 show(`<h2>${esc(t.topic)} №${t.id}</h2><p>${esc(t.name)}${t.event?' · Событие №'+t.event+' '+esc(eventBy(t.event)?.title||''):''}</p>`+
 t.messages.map(m=>`<div class="threadLine ${!!m.staff===!!me.admin?'mine':''}"><small>${m.staff?'Поддержка':'Участник'} · ${date(m.stamp,true)}</small>${esc(m.body)}</div>`).join('')+
 (t.closed?btn('supportOpen','Открыть снова','wide',id):`<form data-form="supportReply" data-id="${id}">${helpText()}</form>`+btn('supportClose','Закрыть обращение','wide',id))+
 '<div class="actions">'+btn('supportReload','Обновить','',id)+btn('support','Все обращения')+'</div>')
 modal.scrollTop=modal.scrollHeight
}
function receiptLabel(code){return ({succeeded:'зарегистрирован',canceled:'ошибка регистрации'})[code]||'ожидает регистрации'}
function incomeGraph(report){
 const max=Math.max(1,...report.events.map(e=>e.gross))
 return `<section class="moneyBox"><h3>Продажи · ${report.sold} бил.</h3><p>Средний чек ${rub(Math.round(report.gross/report.sold))} · доля возвратов по сумме ${(100*report.returned/Math.max(1,report.gross)).toFixed(1)}%</p>`+
 report.events.slice(0,8).map(e=>`<div class="bar"><span>${esc(e.title)}</span><b>${rub(e.gross)}</b></div><progress style="width:100%;accent-color:#baff51" max="${max}" value="${e.gross}"></progress>`).join('')+'</section>'
}
function circle(){
 if(!state.discover)return show('<h2>Друзья и компания</h2><p>Показывать другим участникам поиска имя, ник, город, интересы, описание и проверенную фотографию. Приглашения доступны только друзьям.</p>'+
 (offline?'<p>Демо · все участники вымышлены.</p>':'')+'<p>Показ в открытой афише не включается. Выход из поиска удалит связи, приглашения и личную переписку.</p>'+btn('circleJoin','Согласен, включить поиск','primary wide'))
 const people=state.people||[]
 const split=s=>(s||'').toLowerCase().split(',').map(x=>x.trim()).filter(Boolean)
 const own=split(me.interests)
 const common=u=>personalized()?split(u.interests).filter(x=>own.includes(x)):[]
 const invites=(state.invites||[]).map(i=>{
  const e=eventBy(i.event),u=people.find(p=>p.id===i.sender)
  return u?.accepted&&e?btn('detail',esc(u.name)+' зовёт на «'+esc(e.title)+'»','wide',e.id):''
 }).join('')
 show('<h2>Друзья и компания</h2>'+invites+(offline?'<p>Демонстрационные профили</p>':'')+'<input id="personSearch" type="search" autocomplete="off" placeholder="Имя, город или интерес" aria-label="Поиск участников"><label>Показать<select id="friendScope"><option value="all">Всех участников</option><option value="city">Из моего города</option><option value="requests">Входящие заявки</option><option value="friends">Моих друзей</option><option value="new">Новые знакомства</option></select></label><div id="circleList"></div>'+btn('circleQuit','Выйти из поиска и удалить связи','wide danger'))
 const search=$('#personSearch')
 search.oninput=()=>{
  const rank=u=>u.accepted?2:u.sender&&u.sender!==me.id?3:u.sender?0:1
  const scope=$('#friendScope').value
  const allowed=u=>scope==='all'||(scope==='city'&&me.city&&u.city?.trim().toLowerCase()===me.city.trim().toLowerCase())||(scope==='requests'&&!u.accepted&&u.sender&&u.sender!==me.id)||(scope==='friends'&&u.accepted)||(scope==='new'&&!u.accepted&&!u.sender)
  $('#circleList').innerHTML=people.filter(allowed).filter(u=>[u.name,u.city,u.handle,u.interests].join(' ').toLowerCase().includes(search.value.trim().toLowerCase().replace(/^@/,''))).sort((a,b)=>rank(b)-rank(a)||common(b).length-common(a).length).map(u=>`<button class="friendItem" data-do="person" data-id="${u.id}">${avatar(u)}<span>${esc(u.name)} ${esc(u.city)}<small>${u.accepted?'В друзьях':u.sender?u.sender===me.id?'Запрос отправлен':'Хочет дружить':common(u).length?'Общее · '+esc(common(u).join(', ')):esc(u.interests||'Участник')}</small></span></button>`).join('')||'<p>Пока никого. Попробуйте позже.</p>'
 }
 $('#friendScope').onchange=search.oninput
 search.oninput()
}
function person(id){
 const u=state.people.find(p=>p.id===id)
 if(!u)return circle()
 show(`${avatar(u)}<h2>${esc(u.name)}</h2><p>${esc(u.city)} ${u.handle?'@'+esc(u.handle):''}</p><p class="break">${esc(u.bio)}</p><p>${esc(u.interests)}</p>`+
 (u.accepted?'<p>Вы друзья. В карточке события нажмите «Позвать друга».</p>'+(state.dm?btn('friendChat','Сообщения','primary wide',id):''):u.sender?u.sender===me.id?'<p>Запрос отправлен</p>':btn('acceptFriend','Принять заявку','primary wide',id):btn('befriend','Добавить в друзья','primary wide',id))+
 (u.accepted||u.sender?btn('dropFriend',u.accepted?'Удалить из друзей':u.sender===me.id?'Отменить заявку':'Отклонить','wide',id):'')+
 (!offline?btn('ignore','Скрыть участника','wide',id):'')+btn('circle','К списку','wide'))
}
async function friendChat(id){
 const u=state.people.find(p=>p.id===id)
 if(!u?.accepted||!state.dm)return
 try{
  const {messages}=await request('readLetters',{id})
  show('<h2>'+esc(u.name)+'</h2>'+messages.map(m=>`<div class="threadLine ${m.sender===me.id?'mine':''}"><small>${date(m.stamp,true)}</small>${esc(m.body)}</div>`).join('')+`<form data-form="sendLetter" data-id="${id}"><textarea required name="body" maxlength="1000" aria-label="Сообщение"></textarea>${submit('Отправить')}</form>`+btn('friendChat','Обновить','wide',id)+btn('person','К профилю','wide',id))
  modal.scrollTop=modal.scrollHeight
 }catch(e){error(e)}
}

function profileLinks(){
 const upcoming=state.events.filter(e=>e.ticket&&!passStatus(e)).length
 const entries=[['plans','ticket','Билеты',upcoming],['likes','heart','Избранное',state.events.filter(e=>e.liked).length],['circle','user','Друзья',state.people?.filter(u=>u.accepted).length||0]]
 return '<div class="profileLinks">'+entries.map(([key,sym,name,n])=>btn(key,icon(sym)+'<b>'+n+'</b><small>'+name+'</small>')).join('')+'</div>'
}
function skinColors(){return {pulse:'#baff4f',lilac:'#c9b3ff',ice:'#91ecff'}}
function skinKey(){return 'tusa-ticket-'+me?.id}
function passSkin(){
 try{const x=localStorage.getItem(skinKey());if(Object.hasOwn(skinColors(),x))return x}catch{}
 return 'pulse'
}
function expandPass(id,skin=passSkin()){
 const ticket=eventBy(id)
 if(!ticket?.ticket)return notify('Обновите список билетов')
 const choices=Object.entries({pulse:'Пульс',lilac:'Сирень',ice:'Лёд'}).map(([v,t])=>`<button data-do="skin" data-id="${id}" data-skin="${v}" aria-pressed="${skin===v}"><i style="background:${skinColors()[v]}"></i>${t}</button>`).join('')
 show('<div class="expandedPass">'+admission(ticket,true,skin)+'</div>'+
  (offline?'':'<p id="passConnection" role="status"></p>')+(passStatus(ticket)?'':'<div class="palette">'+choices+'</div>'+btn('saveTicket','Сохранить билет · PNG','wide primary',id)+'<small>Не пересылайте QR-код. При передаче билета скачайте новый.</small>')+btn('detail','К событию','wide',id))
}

// Only published events have shareable links. A booking or a room code never goes into them.
function openEventLink(){
 if(!state)return
 const params=new URLSearchParams(location.hash.slice(1))
 if(state.room&&(params.has('host')||params.has('room'))){
  history.replaceState(null,'',location.pathname)
  return
 }
 if(!params.has('event'))return
 const id=params.get('event')
 const e=/^[1-9]\d{0,15}$/.test(id)?eventBy(Number(id)):null
 history.replaceState(null,'',location.pathname+location.search)
 if(e&&published(e))return details(e)
 show('<h2>Событие недоступно</h2><p>Проверьте ссылку. Возможно, встреча уже прошла или её отменили.</p>'+btn('home','Смотреть афишу','primary wide'))
}
window.addEventListener('hashchange',async()=>{
 if(!state||!location.hash)return
 const target=location.hash
 try{
  if(target.startsWith('#event=')&&!offline)await load()
  if(location.hash===target)openEventLink()
 }catch(err){error(err)}
})
function roomPanel(index=Math.max(0,state.roomAccess?.urls.indexOf(sessionStorage.getItem('tusa-network'))??0)){
 const room=state.roomAccess
 if(!room)return
 const url=room.urls[index]
 if(url)sessionStorage.setItem('tusa-network',url)
 const selector=room.urls.length<2?'':'<label>Сеть компьютера<select id="roomNetwork">'+room.urls.map((s,i)=>`<option value="${i}" ${i===index?'selected':''}>${esc(s)}</option>`).join('')+'</select></label>'
 show('<h2>Подключить телефон</h2><p>Подключитесь к одной сети Wi-Fi. Откройте камеру телефона и наведите её на код.</p>'+selector+
 '<div class="shareQR">'+(url?qr(url+'#room='+room.pin)+'<small class="break">'+esc(url)+'</small>':'<p>Адрес локальной сети не найден. Откройте адрес компьютера и введите код вручную.</p>')+
 '<strong>'+esc(room.pin)+'</strong><small>Код для гостей · не публикуйте его</small></div><p>Используйте только вымышленные данные. После остановки сервера тест закончится.</p>'+
 btn('close','К афише','primary wide')+btn('admin','Проверить заявки','wide'))
 if($('#roomNetwork'))$('#roomNetwork').onchange=ev=>roomPanel(+ev.target.value)
}
function publicPlace(e){
 return e.city+' · '+(e.private?'Адрес после получения билета':e.place)
}
function publicEventURL(e){
 if(offline||!e||!published(e))return ''
 const urls=state.roomAccess?.urls||[]
 const origin=urls.find(url=>url===sessionStorage.getItem('tusa-network'))||urls[0]||location.origin+'/'
 return origin+'#event='+e.id
}
function shareEvent(id){
 const e=eventBy(id)
 if(!e||!published(e))return notify('Событие недоступно')
 const url=publicEventURL(e)
 const summary=[e.title,date(e.date,true),publicPlace(e),money(e)].join(' · ')
 show('<h2>Поделиться событием</h2><div class="shareCard">'+artwork(e)+'<div class="shareBody"><b>'+esc(date(e.date,true))+'</b><h3>'+esc(e.title)+'</h3><p>'+esc(publicPlace(e))+'</p><p>'+esc(money(e))+'</p></div></div>'+
 (url?'':'<p>В HTML-демо можно отправить текст или сохранить афишу. Прямая ссылка доступна на сервере.</p>')+
 (navigator.share?btn('sendEvent','Отправить другу','primary wide',id):'')+
 '<div class="shareControls"><input readonly id="shareValue" aria-label="Приглашение" value="'+esc(url||summary)+'">'+btn('copyEvent','Копировать')+'</div>'+
 btn('savePoster','Сохранить афишу · PNG','wide'+(navigator.share?'':' primary'),id)+
 (url?'<div class="shareQR">'+qr(url)+'<small>Открывает карточку события. Для входа нужен отдельный билет.'+(state.room?' В тестовой комнате понадобится код ведущего.':'')+'</small></div>':'')+
 btn('detail','Назад к событию','wide',id))
}
async function copyEvent(){
 const field=$('#shareValue')
 field.focus();field.select();field.setSelectionRange(0,field.value.length)
 try{
  if(navigator.clipboard?.writeText)await navigator.clipboard.writeText(field.value)
  else if(!document.execCommand('copy'))throw Error()
  notify('Скопировано')
 }catch{notify('Выделенный текст можно скопировать вручную')}
}
async function sendEvent(id){
 const e=eventBy(id)
 if(!e||!published(e))return
 const url=publicEventURL(e)
 try{
  await navigator.share({title:e.title,text:[e.title,date(e.date,true),publicPlace(e),money(e)].join('\n'),...(url?{url}:{})})
 }catch(err){if(err.name!=='AbortError')notify('Скопируйте приглашение ниже')}
}
async function savePoster(id){
 const e=eventBy(id)
 if(!e||!published(e))return
 const card=$('.shareCard')
 const c=document.createElement('canvas'),x=c.getContext('2d')
 c.width=1080;c.height=1350
 x.fillStyle='#101018';x.fillRect(0,0,1080,1350)
 const img=new Image()
 const cover=card.querySelector('.posterFile')
 const sprite=card.querySelector('.photo')
 const meetup=sprite?.classList.contains('meetup')
 const pulse=sprite?.classList.contains('pulse')
 if(cover)img.src=cover.src
 else if(sprite)img.src=getComputedStyle(sprite,'::before').backgroundImage.slice(5,-2)
 try{
  await img.decode()
  if(!card.isConnected)return
  const i=cover||pulse?0:meetup?['Настолки','Квартирники','Кино','Квизы'].indexOf(e.genre):e.art
  const sw=img.width/(cover||pulse?1:2),sh=img.height/(cover||pulse?1:meetup?2:3)
  const scale=Math.max(1080/sw,760/sh)*1.025
  const w=1080/scale,h=760/scale
  x.drawImage(img,sw*(i%2)+(sw-w)*(pulse ? .88 : .5),sh*Math.floor(i/2)+(sh-h)/2,w,h,0,0,1080,760)
 }catch{error(Error('Не удалось загрузить обложку. Попробуйте ещё раз.'));return}
 const fade=x.createLinearGradient(0,0,0,760)
 fade.addColorStop(0,'#0c091e88');fade.addColorStop(.4,'#0c091e00');fade.addColorStop(1,'#101018')
 x.fillStyle=fade;x.fillRect(0,0,1080,760)
 const label=(s,y,size,color='#fafaff',weight='bold',left=64,width=950)=>{
  x.fillStyle=color;x.font=weight+' '+size+'px Arial';x.fillText(s,left,y,width)
 }
 const lime='#bcff55'
 label('TUSA',110,72,'white','italic 900')
 x.fillStyle=lime;x.fillRect(286,55,92,55)
 label('VIP',96,37,'#101018','italic bold',300)
 label(e.age||'18+',104,42,'white','bold',930,90)
 label(e.genre.toUpperCase(),660,37,lime)
 const words=e.title.trim().split(/\s+/),lines=['']
 x.font='bold 92px Arial'
 for(const word of words){
  const next=(lines.at(-1)+' '+word).trim()
  if(lines.length<2&&lines[0]&&x.measureText(next).width>950)lines.push(word)
  else lines[lines.length-1]=next
 }
 lines.forEach((s,i)=>label(s,765+i*96,92))
 label(date(e.date,true),970,49,lime)
 label(publicPlace(e),1047,39,'#e1e2f1','normal')
 x.fillStyle='#ffffff35';x.fillRect(64,1110,952,2)
 label(money(e),1220,66)
 label(offline||e.demo?'ДЕМО  /  БЕЗ СПИСАНИЯ':'АФИША СОБЫТИЙ',1290,26,'#c6c6d6')
 const url=publicEventURL(e)
 if(url){
  const code=qrcode(0,'M');code.addData(url);code.make()
  const n=code.getModuleCount(),px=Math.floor(212/(n+8)),side=(n+8)*px
  x.fillStyle='#fff';x.fillRect(1016-side,1126,side,side)
  x.fillStyle='#000'
  for(let row=0;row<n;row++)for(let col=0;col<n;col++)if(code.isDark(row,col))x.fillRect(1016-side+(col+4)*px,1126+(row+4)*px,px,px)
 }
 const link=document.createElement('a')
 link.href=c.toDataURL();link.download='TUSA-event-'+e.id+'.png';link.click()
}


function compareEvents(){
 if(!me||!state.events.some(hosted))return
 show(`<section id="compare"><small class="eyebrow">Кабинет организатора</small><h2>Сравнение событий</h2>
 <div class="reportSelect"><label>Период<select id="reportRange"><option value="all">Все даты</option><option value="past">Прошедшие</option><option value="month">За 30 дней</option><option value="next">Предстоящие</option></select></label>
 <label>Сортировка<select id="reportSort"><option value="date">По дате</option><option value="filled">По заполнению</option><option value="arrived">По проходам</option><option value="net">По выручке</option></select></label></div>
 <div id="reportStats"></div><button id="exportStats" class="wide">Скачать CSV</button></section>`)
 const range=$('#reportRange'),sort=$('#reportSort'),download=$('#exportStats')
 const pct=(n,d)=>d?Math.round(100*n/d):0
 function paint(){
  const stamp=Date.now()
  const records=state.events.filter(e=>hosted(e)&&e.status==='approved'&&
   (range.value==='all'||(range.value==='next'?e.date>stamp:e.date<=stamp&&(range.value!=='month'||e.date>=stamp-30*86400000)))).map(e=>{
    const sold=offline?(e.demoGuests||[]).length:e.tickets||0
    const arrived=offline?(e.demoGuests||[]).filter(g=>g.used).length:e.scanned||0
    const returned=(e.breakdown||[]).reduce((s,r)=>s+r.returned,0)
    return {e,date:e.date,sold,arrived,returned,net:e.income||0,filled:pct(sold,e.cap),rate:pct(arrived,sold)}
   }).sort((a,b)=>b[sort.value]-a[sort.value]||b.date-a.date)
  const sum=k=>records.reduce((n,r)=>n+r[k],0)
  const rub=n=>n.toLocaleString('ru')+' ₽'
  download.disabled=!records.length
  $('#reportStats').innerHTML=records.length?`<div class="reportTotal"><small>Прошли по билету · ${pct(sum('arrived'),sum('sold'))}%</small>
   <strong>${sum('arrived')} из ${sum('sold')}</strong><span>Выручка · ${rub(sum('net'))}</span><small>Возвраты · ${rub(sum('returned'))}</small></div>
   <p class="localHint">Только одобренные события. Выручка до комиссии, после возвратов. ${offline||state.room?'В демо учитываются тестовые билеты без списаний.':''}</p>`+
   records.map(r=>`<article class="compareRow"><b>${esc(r.e.title)}</b><small>${date(r.date)} · ${rub(r.net)}</small>
   <span>Занято мест · ${r.sold} / ${r.e.cap} · ${r.filled}%</span><progress max="100" value="${r.filled}"></progress>
   <span>Прошли · ${r.arrived} / ${r.sold} · ${r.rate}%</span><progress max="100" value="${r.rate}"></progress></article>`).join(''):'<p>Нет одобренных событий за этот период.</p>'
  download.onclick=()=>{
   const rows=[['Событие','Начало UTC','Вместимость','Билеты','Прошли','Заполнение %','Проходы %','Возвраты ₽','Выручка ₽'],...records.map(r=>[r.e.title,new Date(r.date).toISOString(),r.e.cap,r.sold,r.arrived,r.filled,r.rate,r.returned,r.net])]
   const cell=x=>'"'+String(x).replace(/[\r\n\t]/g,' ').replace(/^\s*[=+@-]/,"'$&").replaceAll('"','""')+'"'
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(cell).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
   a.download='TUSA-events.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  }
 }
 range.onchange=sort.onchange=paint;paint()
}



async function creatorPage(id){
 const e=eventBy(id)
 if(!e)return notify('Обновите афишу')
 const upcoming=visible().filter(x=>x.owner===e.owner)
 const follows=state.following?.includes(e.owner)
 const host={id:e.owner,name:e.host,photo:e.photo,color:e.color}
 show(`<section id="creatorPage">
 <div class="creatorBanner">${artwork(e)}<div>${avatar(host)}<div><small>${e.trusted?'Проверенный организатор':'Организатор'}</small><h2>${esc(e.host)}</h2>${e.handle?'@'+esc(e.handle):''}</div></div></div>
 ${e.bio?'<p>'+esc(e.bio)+'</p>':''}
 ${reputationPanel(e)}<div class="creatorStats"><span><b>${upcoming.length}</b>В афише</span><span><b id="followersTotal">…</b>Подписчики</span><span><b>${e.rating?'★ '+esc(e.rating):'—'}</b>Рейтинг</span></div>
 ${me&&!hosted(e)&&e.status==='approved'?btn('watchHost',follows?'Отписаться':'Подписаться',follows?'wide':'primary wide',id):''}
 <div class="switchRow" role="group" aria-label="Об организаторе">${['Афиша','Прошедшие','Отзывы','Фото'].map((t,i)=>`<button data-tab="${i}" aria-pressed="${!i}">${t}</button>`).join('')}</div>
 <div id="creatorList"></div></section>`)
 const panel=$('#creatorPage')
 let tab=0,info,failed=false
 const paint=()=>{
  if(tab===3&&info){
   panel.querySelector('#creatorList').innerHTML='<div class="pastPhotos">'+((info.photos||[]).map(x=>'<a href="/gallery/'+x.id+'" target="_blank" rel="noopener"><img loading="lazy" src="/gallery/'+x.id+'" alt="'+esc(x.title)+'"><span>'+esc(x.title)+'</span></a>').join('')||'Пока нет одобренных фото.')+'</div>'
   return
  }
  const past=tab===1
  const items=info?.[past?'history':'reviews']
  panel.querySelector('#creatorList').innerHTML=tab===0?(upcoming.length?grid(upcoming):'<p>Новых встреч пока нет.</p>'):
   failed?'<p>Не удалось загрузить архив.</p>'+btn('hostPage','Повторить','wide',id):!info?'<p>Загружаем…</p>':
   (items.map(x=>'<article class="pastShow"><small>'+date(x.date)+(past?' · '+esc(x.city):'')+'</small><h3>'+esc(x.title)+'</h3>'+(past?'':'<small>✓ Вход подтверждён '+(x.stars?' · ★ '+x.stars:'')+'</small>')+esc(past?x.genre:x.body)+'</article>').join('')||'<p>'+(past?'Публичных событий в архиве пока нет.':'Отзывов после модерации пока нет.')+'</p>')
 }
 panel.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
  tab=+b.dataset.tab
  panel.querySelectorAll('[data-tab]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)))
  paint()
 })
 paint()
 try{
  if(offline)info={history:state.events.filter(x=>x.owner===e.owner&&!x.private&&x.status==='approved'&&x.date<=Date.now()),reviews:[],followers:Number(!!follows)}
  else{
   const res=await fetch('/api/hosts/'+id,{cache:'no-store'})
   if(!res.ok)throw Error()
   info=await res.json()
  }
 }catch{failed=true}
 if(panel.isConnected){
  panel.querySelector('#followersTotal').textContent=info?.followers??'—'
  if(tab)paint()
 }
}



function milestones(){
 const used=state.events.filter(e=>e.used)
 const count=used.length,genresSeen=new Set(used.map(e=>e.genre)).size
 const steps=[['ticket','Первый выход',count,1],['fire','Постоянный гость',count,5],['grid','Три формата',genresSeen,3],['crown','Организатор',state.events.filter(e=>hosted(e)&&e.status==='approved').length,1]]
 return `<section class="milestones"><div class="bar"><h3>Достижения</h3><span>${3-count%3} до уровня ${2+Math.floor(count/3)}</span></div>
 <div>${steps.map(([i,t,n,goal])=>`<div class="${n>=goal?'earned':''}">${icon(i)}<b>${t}</b><small>${n>=goal?'Получено':n+' из '+goal}</small><progress max="${goal}" value="${Math.min(n,goal)}"></progress></div>`).join('')}</div></section>`
}
function initLook(){
 const preview=$('#lookPreview'),form=preview.closest('form'),f=form.elements
 const chips=[...form.querySelectorAll('.tastePicker button')]
 const tags=()=>f.interests.value.split(',').map(x=>x.trim()).filter(Boolean)
 const src={}
 function paint(){
  const name=f.namedItem('name').value.trim()||'Ваше имя'
  const color=f.color.value
  const portrait=src.upload||(!f.remove?.checked&&me.photo?(offline?me.photo:'/avatar/'+me.id):'')
  const cover=src.wall||(!f.clearBg?.checked&&state.background?(offline?state.background:'/background'):'')
  preview.dataset.frame=f.frame.value
  preview.innerHTML=(cover?'<img class="posterFile" src="'+esc(cover)+'" alt="">':photo(+f.cover.value))+
   (portrait?'<img class="avatar" alt="Предпросмотр" style="--ring:'+color+'" src="'+esc(portrait)+'">':avatar({name,color}))+
   '<h3>'+esc(name)+'</h3><small>'+esc(tags().slice(0,3).join(' · ')||'Предпросмотр профиля')+'</small>'
  for(const chip of chips)chip.setAttribute('aria-pressed',String(tags().some(x=>x.toLowerCase()===chip.textContent.toLowerCase())))
 }
 for(const field of ['wall','upload'])f[field].onchange=()=>{
  const input=f[field],file=input.files[0]
  delete src[field]
  paint()
  if(!file)return
  if(file.size>3000000||!['image/png','image/jpeg','image/webp'].includes(file.type)){
   input.value='';return error(Error('Нужно фото до 3 МБ'))
  }
  const check=f[field==='wall'?'clearBg':'remove']
  if(check)check.checked=false
  const reader=new FileReader()
  reader.onload=()=>{if(preview.isConnected&&file===input.files[0]){src[field]=reader.result;paint()}}
  reader.readAsDataURL(file)
 }
 form.oninput=ev=>{
  if(['remove','clearBg'].includes(ev.target.name)&&ev.target.checked){
   const key=ev.target.name==='remove'?'upload':'wall'
   f[key].value='';delete src[key]
  }
  paint()
 }
 for(const chip of chips)chip.onclick=()=>{
  const label=chip.textContent,values=tags()
  const next=chip.getAttribute('aria-pressed')==='true'?values.filter(x=>x.toLowerCase()!==label.toLowerCase()):[...values,label]
  if(next.join(', ').length>160)return error(Error('В интересах можно использовать до 160 символов'))
  f.interests.value=next.join(', ');paint()
 }
 paint()
}



async function trends(id){
 const e=eventBy(id)
 if(!e||!hosted(e))return
 show(`<section id="trends"><small>Статистика организатора</small><h2>${esc(e.title)}</h2>
 <div class="reportSelect"><label>Показатель<select id="indicator"><option value="visits">Проходы</option><option value="paid">Оплаты</option><option value="net">Выручка</option></select></label>
 <label>Период<select id="windowSize">${[7,14,30].map(n=>'<option value="'+n+'">'+n+' дней</option>').join('')}</select></label></div>
 <div id="curve">Загрузка…</div>${btn('performance','К отчёту','wide',id)}</section>`)
 const panel=$('#trends'),curve=$('#curve'),metric=$('#indicator'),period=$('#windowSize')
 try{
  let data
  if(offline)data=(e.demoGuests||[]).filter(g=>g.used).map(g=>({stamp:g.used,visits:1}))
  else{
   const r=await fetch('/api/trends/'+id,{cache:'no-store'})
   if(!r.ok)throw Error()
   data=(await r.json()).points
  }
  if(!panel.isConnected)return
  function paint(){
   const size=+period.value,key=metric.value,days=new Map()
   const value=x=>x.toLocaleString('ru')+(key==='net'?' ₽':'')
   for(let i=size-1;i>=0;i--){
    const t=new Date()
    t.setDate(t.getDate()-i)
    days.set(dayKey(t),{label:shortDate(t),value:0})
   }
   for(const p of data){const day=days.get(dayKey(p.stamp));if(day)day.value+=p[key]||0}
   const list=[...days.values()],max=Math.max(1,...list.map(d=>d.value))
   curve.innerHTML='<div class="reportTotal"><small>'+esc(metric.selectedOptions[0].textContent)+' за '+size+' дней</small><strong>'+value(list.reduce((s,d)=>s+d.value,0))+'</strong></div>'+
    '<div class="curveBars">'+list.map((d,i)=>'<button aria-label="'+d.label+' · '+value(d.value)+'" title="'+d.label+' · '+value(d.value)+'" aria-pressed="'+(i===size-1)+'"><i style="height:'+Math.max(2,d.value/max*100)+'%"></i></button>').join('')+'</div>'+
    '<div class="bar"><small>'+list[0].label+'</small><small>Сегодня</small></div><p id="dayValue" role="status"></p>'+
    '<p class="localHint">Дни по времени устройства. Оплаты учитываются по дате подтверждения, включая впоследствии возвращённые. Выручка показана до комиссии. Возврат уменьшает выручку в день продажи.'+((offline||state.room)?' В демо нет реальных платежей.':'')+'</p>'
   const bars=curve.querySelectorAll('button')
   for(const b of bars)b.onclick=()=>{
    for(const bar of bars)bar.setAttribute('aria-pressed',String(bar===b))
    curve.querySelector('#dayValue').textContent=b.title
   }
   bars[size-1].click()
  }
  metric.onchange=period.onchange=paint;paint()
 }catch{curve.innerHTML='Не удалось загрузить данные.'+btn('trends','Обновить','wide',id)}
}



function casesDesk(mode='open'){
 if(!me?.admin)return
 const labels={reviewed:'Рассмотрено',confirmed:'Нарушение подтверждено',dismissed:'Не подтвердилось',duplicate:'Повторная жалоба',reopened:'Снова на проверке'}
 show(`<h2>Жалобы</h2><div id="reviewTabs" class="switchRow"><button value="open">В очереди · ${state.reports.length}</button><button value="history">История</button></div>
 <input id="caseSearch" type="search" aria-label="Поиск по жалобам" placeholder="Номер, событие или причина">
 <label>Источник<select id="caseSource"><option value="all">Все</option><option value="event">События</option><option value="chat">Чаты</option></select></label>
 <div id="casesList"></div>`)
 const search=$('#caseSearch'),source=$('#caseSource'),tabs=$('#reviewTabs')
 function paint(){
  const history=mode==='history'
  for(const tab of tabs.children)tab.setAttribute('aria-pressed',String(tab.value===mode))
  const list=history?state.reviewLog:state.reports
  const used=new Set()
  $('#casesList').innerHTML=(history?'<p class="localHint">Последние 50 решений. Закрытие жалобы не удаляет контент.</p>':'')+
   ((list||[]).map(r=>{
    const event=eventBy(r.event)
    const title=r.title||event?.title||'Событие №'+r.event
    const kind=r.source==='chat'?'chat':'event'
    const latest=!used.has(r.id)
    used.add(r.id)
    if(source.value!=='all'&&source.value!==kind||!searchText([r.id,title,r.reason].join(' ')).includes(searchText(search.value)))return ''
    return '<article class="pastShow"><small>№'+r.id+' · '+(kind==='chat'?'Чат':'Событие')+'</small><h3>'+esc(title)+'</h3><p>'+esc(r.reason)+'</p>'+
      (event?btn('detail','Открыть событие','wide',r.event):'')+
      (history?'<p>'+esc(labels[r.decision])+'</p><small>'+date(r.stamp,true)+' · Администратор №'+r.actor+'</small>'+
      (r.closed&&latest?btn('reopen','Вернуть на проверку','wide',r.id):''):
      '<label>Решение<select>'+Object.entries(labels).filter(([v])=>v!=='reopened').map(([k,t])=>'<option value="'+k+'">'+t+'</option>').join('')+'</select></label>'+btn('caseDecision','Закрыть жалобу','wide primary',r.id))+'</article>'
   }).join('')||'<p class="localHint">Нет записей по этим условиям.</p>')
 }
 tabs.onclick=ev=>{if(ev.target.value){mode=ev.target.value;paint()}}
 search.oninput=source.onchange=paint;paint()
}


function taxDesk(income){
 const yearOf=t=>Number(new Intl.DateTimeFormat('en',{year:'numeric',timeZone:'Europe/Moscow'}).format(t))
 const now=yearOf(Date.now()),entries=income.entries||[]
 const budgets=income.budgets||state.budgets||[]
 const years=[...new Set([now,now-1,...entries.map(e=>yearOf(e.stamp)),...budgets.map(b=>b.year)])]
 const desk=$('#taxDesk')
 desk.innerHTML='<h3>Доход и лимит НПД</h3><div class="budgetGrid"><form data-form="budget"><label>Год · Москва<select id="taxYear" name="year">'+years.map(y=>'<option>'+y+'</option>').join('')+'</select></label><div id="inputsNpd"></div>'+submit('Сохранить расчёт')+'</form><output aria-live="polite"></output></div><p>Оценка по дате оплаты. Возвраты вычитаются из года продажи. 4% с продаж физлицам, 6% с продаж организациям и ИП. Комиссия и расходы не уменьшают базу. Доход вне площадки влияет только на лимит. Без вычета и сверки с ФНС.</p>'
 const year=$('#taxYear'),out=desk.querySelector('output'),f=desk.querySelector('form')
 year.onchange=()=>{
  const selected=entries.filter(e=>yearOf(e.stamp)===+year.value)
  const base=offline?(+year.value===now?income.gross:0):selected.reduce((a,e)=>a+e.gross-e.returned,0)
  const fee=offline?(+year.value===now?income.fees:0):selected.reduce((a,e)=>a+(e.status==='paid'?e.fee:0),0)
  const b=budgets.find(b=>b.year===+year.value)||{}
  $('#inputsNpd').innerHTML=[['business','Из них продажи бизнесу, ₽'],['cost','Расходы на события, ₽'],['outside','Другой доход по НПД, ₽']].map(([k,t])=>input(t,k,b[k]||0,11,'number','min="0" required step="1" max="'+(k==='business'?Math.min(1e9,base/100):1e9)+'"')).join('')
  f.oninput=()=>{
   const v=Object.fromEntries(new FormData(f)),business=+v.business*100
   if(!f.checkValidity()){out.textContent='Укажите целые суммы. Продажи бизнесу не могут превышать общую выручку.';return}
   const total=base+v.outside*100,limit=240000000,over=total>limit
   const tax=Math.round(base*.04+business*.02)
   out.innerHTML=moneyLine('Продажи за вычетом возвратов',base)+moneyLine('Комиссия по заказам',fee)+
    (over?'<p class="over">Лимит превышен. Уточните режим налогообложения. Расчёт приостановлен.</p>':
    moneyLine('НПД с билетов ≈',tax)+'<p>После комиссии, расходов и НПД</p><strong>'+rub(base-fee-tax-v.cost*100)+'</strong>')+
    moneyLine('Доход для лимита',total)+'<progress max="'+limit+'" value="'+Math.min(total,limit)+'"></progress>'+moneyLine(over?'Сверх лимита':'Осталось до 2,4 млн ₽',Math.abs(limit-total))+
    '<p>Заявки на возврат учтены как продажи до завершения возврата. Это прогноз, сумма к выплате показана выше.</p>'
  }
  f.oninput()
 }
 year.onchange()
}


function paymentDetails(r){
 const b=r?.binding
 return '<section class="box"><h3>Реквизиты для выплат</h3>'+
 (!b?.enabled?'<p>Партнёр выплат не подключён. Не отправляйте реквизиты в чат.</p>':!me.trusted?'<p>Сначала подтвердите профиль организатора.</p>':
 (b.last4?'<p>Подтверждено · •••• '+esc(b.last4)+'</p>':'')+(b.pending?btn('checkBinding','Проверить привязку','primary'):'')+btn('startBinding',b.pending?'Начать заново':b.last4?'Изменить':'Привязать у партнёра'))+
 '</section><details class="box"><summary>История начислений · '+(r?.entries.length||0)+'</summary>'+
 (r?.entries.map(x=>moneyLine(date(x.stamp,true)+' · '+x.title+(x.status==='refunded'?' · возврат':x.refund===1?' · на проверке':''),x.status==='refunded'?x.gross-x.returned:x.refund===1?0:x.gross-x.fee)).join('')||'<p>Нет операций.</p>')+'</details>'
}

function reputationPanel(e){
 const s=e.hostStats||{},n=s.finished||0,c=s.canceled||0
 return '<details class="reputation"><summary>'+(s.reliable?'★ Надёжный организатор · ':'')+'Проведено · '+(n-c)+' &nbsp; Отмены · '+(n?(100*c/n).toLocaleString('ru',{maximumFractionDigits:1})+'%':'—')+'</summary><p>Публичные встречи · '+c+' отмен. Оценок от разных гостей: '+(s.voters||0)+'. Учитываем оценки после отметки на входе.</p><p>Для значка нужны проверка организатора, 5 завершённых публичных событий, 10 разных гостей с оценками, средний балл от 4,5 и не более 10% отмен.</p></details>'
}

function moderatorPanel(){
 if(!state.moderation)return ''
 return '<details class="box"><summary>Модерация · '+state.moderation.length+'</summary>'+state.moderation.map(p=>'<h3>'+esc(p.title)+'</h3>'+(p.photo?'<img style="max-width:100%" src="/gallery/'+p.id+'">':'')+'<p>'+esc(p.body||'')+'</p>'+btn('publishPost','Опубликовать','primary',p.id)+btn('removePost','Удалить','danger',p.id)).join('')+'</details>'
}
function operationsPanel(){
 const o=state.ops
 if(!o)return '<p>Финансовая аналитика и настройка тарифов доступны в серверной версии.</p>'
 const n=o.cities.reduce((s,c)=>s+c.n,0)
 return `<section class="ops box"><small>Доход платформы · за всё время</small><h2>${rub(o.fees+o.subscriptions)}</h2>
 ${moneyLine('Подписки',o.subscriptions)+moneyLine('Начисленные комиссии',o.fees)}
 <h3>Продано билетов · ${o.sold}</h3>
 ${moneyLine('Оборот до возвратов',o.gross)+moneyLine('Возвраты · '+(o.refunds||0),o.returned)+moneyLine('Оспаривается',o.disputed)+moneyLine('После возвратов',o.gross-o.returned)}
 <small>Без демособытий. Комиссии по открытым спорам не включены в доход.</small></section>
 <details class="box"><summary>Проверить события · ${o.risks.length}</summary>${o.risks.map(r=>'<p>'+btn('detail',esc(r.title),'',r.id)+' '+[r.complaints?'Жалоб '+r.complaints:'',r.disputes?'Споров '+r.disputes:'',!r.trusted&&r.price?'Нет проверки организатора':'',r.price>=20000?'Цена от 20 000 ₽':''].filter(Boolean).join(' · ')+'</p>').join('')||'Нет сигналов'}</details>
 <details class="box"><summary>Пользователи по городам · ${n}</summary>${o.cities.map(c=>'<p>'+esc(c.city)+' · '+c.n+'</p><progress style="width:100%;accent-color:#bbff45" max="'+n+'" value="'+c.n+'"></progress>').join('')}</details>
 ${state.room?'':`<details class="box"><summary>Тарифы и комиссия</summary><form data-form="setTariffs">
 ${input('VIP, ₽','price',state.price,6,'number','required min="1" max="100000"')+input('PRO, ₽','pro',state.proPrice,6,'number','required min="1" max="100000"')+input('Комиссия, %','fee',state.feeBps/100,6,'number','required min="0" max="100" step="0.01"')+submit('Применить к новым заказам')}</form></details>
 <details class="box"><summary>Модераторы</summary><p>Проверка новых фото и отзывов без доступа к финансам.</p>${state.users.filter(u=>!u.admin&&!u.blocked).map(u=>'<div class="bar">'+esc(u.name)+' №'+u.id+' '+btn('toggleMod',u.moderator?'Снять права':'Назначить',u.moderator?'danger':'',u.id)+'</div>').join('')}</details>`}`
}

