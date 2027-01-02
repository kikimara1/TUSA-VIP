'use strict'
// Geolocation is a one-shot, local calculation. No GPS positions in URLs, storage or API calls.
const atlas={phase:'idle',radius:0,generation:0,position:null,notice:'',target:0,permission:null}
function distanceTo(e,p){
 const rad=Math.PI/180
 const a=Math.sin((p.lat-e.lat)*rad/2)**2+
  Math.cos(e.lat*rad)*Math.cos(p.lat*rad)*Math.sin((p.lng-e.lng)*rad/2)**2
 return 12742*Math.asin(Math.sqrt(Math.min(1,a)))
}
function distanceLabel(km){
 if(km<1)return Math.max(10,Math.round(km*100)*10)+' м'
 return km.toLocaleString('ru',{maximumFractionDigits:km<10?1:0})+' км'
}
function forgetPosition(){
 ++atlas.generation
 if(atlas.permission)atlas.permission.onchange=null
 atlas.permission=null
 atlas.position=null
 atlas.radius=0
 atlas.phase='idle'
 atlas.notice=''
 atlas.target=0
}
function manualAtlas(message=''){
 const previousTarget=atlas.target
 forgetPosition()
 atlas.target=previousTarget
 atlas.phase='manual'
 atlas.notice=message
 if(section==='map')render()
}
function requestAtlas(){
 if(atlas.permission)atlas.permission.onchange=null
 atlas.permission=null
 const serial=++atlas.generation
 atlas.phase='pending'
 atlas.notice=''
 atlas.position=null
 streetTiles=false
 if(mapInstance){mapInstance.remove();mapInstance=null}
 page.innerHTML='<section class="geoIntro">'+icon('pin')+'<h2>Где вы сейчас?</h2><p role="status">Разрешите браузеру определить ваше местоположение, чтобы найти события поблизости.</p><small>Координаты останутся на этом устройстве. Участники их не увидят.</small>'+btn('manualAtlas','Выбрать город без геолокации','wide')+'</section>'
 const current=()=>serial===atlas.generation&&section==='map'
 function fail(err){
  if(!current())return
  manualAtlas(err?.code===1?'Доступ к геолокации закрыт. Можно выбрать город или изменить разрешение в браузере.':
   err?.code===3?'Не дождались ответа GPS. Выберите город или попробуйте ещё раз.':
   'Геолокация недоступна. Выберите город вручную или откройте сайт через HTTPS.')
 }
 if(!navigator.geolocation||!window.isSecureContext)return fail()
 try{
  navigator.geolocation.getCurrentPosition(({coords})=>{
   if(!current())return
   if(!Number.isFinite(coords.latitude)||!Number.isFinite(coords.longitude))return fail()
   atlas.phase='ready'
   atlas.position={lat:coords.latitude,lng:coords.longitude,accuracy:coords.accuracy}
   if(!atlas.target)$('#city').value=''
   render()
   if(navigator.permissions)navigator.permissions.query({name:'geolocation'}).then(p=>{
    if(!current())return
    atlas.permission=p
    p.onchange=()=>{if(current()&&p.state!=='granted')manualAtlas('Геолокация отключена. Выберите город.')}
    if(p.state==='denied')p.onchange()
   }).catch(()=>{})
  },fail,{enableHighAccuracy:false,timeout:10000,maximumAge:60000})
 }catch{fail()}
}
function changeStreets(){
 if(!state.streetMaps)return notify('Внешняя карта отключена оператором')
 if(!streetTiles&&!confirm('Загрузить улицы OpenStreetMap? Внешний сервис получит IP и область карты. Включение уберёт вашу геопозицию. Для закрытых адресов остаётся локальная схема.'))return
 streetTiles=!streetTiles
 if(streetTiles){
  if(atlas.position&&!$('#city').value&&page.nearCity)$('#city').value=page.nearCity
  manualAtlas()
 }
 else if(section==='map')render()
}
function mapFocus(id){
 const e=eventBy(id)
 if(!e||!hasCoords(e))return
 atlas.target=e.id
 $('#city').value=e.city
 go('map')
}
const hasCoords=e=>Number.isFinite(e.lat)&&Number.isFinite(e.lng)
function mapEvents(){
 return state.events.filter(e=>published(e)||(canScan(e)&&(e.joined||e.helper||hosted(e))))
}
function distanceBadge(e){
 return atlas.position&&hasCoords(e)?'<span class="distance">'+distanceLabel(distanceTo(e,atlas.position))+'</span>':''
}
function showCity(city){
 $('#city').value=city
 mapMode='all'
 atlas.target=0
 manualAtlas()
}
function atlasHome(events){
 const cities=[...new Set(events.map(e=>e.city))]
 page.innerHTML='<section class="geoIntro">'+icon('pin')+'<h2>Выберите город</h2><p>'+esc(atlas.notice||'Посмотрите события без определения местоположения.')+'</p>'+
 '<div class="cityChoices">'+cities.map((city,i)=>btn('pickCity',esc(city),i===0?'primary':'',i+1)).join('')+'</div>'+
 (cities.length?'':'<p>Для этих событий ещё нет доступных точек. Попробуйте изменить поиск.</p>')+
 btn('myPosition','Запросить геолокацию','wide')+btn('home','Вернуться к афише','wide clear')+'</section>'
 page.atlasCities=cities
}
function displayMap(events){
 if(atlas.phase==='idle')return requestAtlas()
 if(atlas.phase==='pending')return
 const city=$('#city').value
 const pos=atlas.position
 if(!city&&!pos)return atlasHome(events)
 const options=[['all','Все'],['open','Есть места'],['free','Бесплатно'],['group','Ищут компанию'],['saved','Избранное и билеты']]
 const filtered=events.filter(e=>mapMode==='free'?!e.price&&e.remaining>0:mapMode==='open'?e.remaining>0:mapMode==='group'?e.companions>0:mapMode==='saved'?e.liked||e.joined:true)
 const points=filtered.filter(e=>hasCoords(e)&&(!pos||!atlas.radius||distanceTo(e,pos)<=atlas.radius))
 if(pos)points.sort((a,b)=>distanceTo(a,pos)-distanceTo(b,pos))
 const target=points.find(e=>e.id===atlas.target)
 const local=pos&&!city?points.filter(e=>distanceTo(e,pos)<=50):points
 page.nearCity=local[0]?.city||''
 const missing=filtered.filter(e=>!hasCoords(e)&&!(pos&&atlas.radius))
 const nearby=pos&&!city?'События рядом':'События на карте'
 const streets=state.streetMaps&&!filtered.some(e=>e.private)&&!!points.length&&!points.some(e=>e.private)
 page.innerHTML='<div class="atlasTitle"><div><h2>'+nearby+'</h2><small>'+
 (pos?'Расстояния по прямой · точность GPS около '+distanceLabel((pos.accuracy||100)/1000):esc(city)+' · без геолокации')+'</small></div><div class="atlasTools">'+
 btn('myPosition',icon('pin')+(pos?'Обновить':'Где я?'))+(pos?btn('hidePosition','Скрыть меня'):'')+
 (streets?btn('streetMap',streetTiles?'Убрать улицы':'Улицы OSM'):'')+'</div></div>'+
 (pos?'<div class="geoRadius"><label>Радиус<select id="geoRadius">'+[0,1,3,5,10,50].map(n=>'<option value="'+n+'" '+(n===atlas.radius?'selected':'')+'>'+(n?n+' км':'Любой')+'</option>').join('')+'</select></label><span>Найдено · '+points.length+'</span>'+(points.length?btn('locate','Ближайшее','',points[0].id):btn('allRadii','Сбросить'))+'</div>':'')+
 '<div class="modes">'+options.map(([key,label])=>btn('mapMode',label,mapMode===key?'active':'',key)).join('')+'</div>'+
 (!points.length&&!pos?'<div class="mapEmpty"><h3>Нет открытых точек</h3><p>'+(missing.length?'Организаторы не опубликовали координаты. Адрес может открыться после получения билета.':'Измените фильтр или выберите другой город.')+'</p>'+btn('hidePosition','Сменить город')+'</div>':
 '<section class="mapLayout"><div class="atlasCanvas"><div id="geo" aria-label="Расположение мероприятий"></div>'+(pos?btn('focusMe',icon('pin')+' Вы здесь','focusMe'):'')+'</div>'+
 '<div class="mapList"><div class="bar mapCount"><b id="found"></b>'+btn('fit','Все точки','clear')+'</div><div class="places"></div></div></section>')+
 (missing.length?'<details class="box atlasMissing" '+(!points.length?'open':'')+'><summary>Без открытых координат · '+missing.length+'</summary>'+missing.map(e=>btn('detail',esc(e.title)+' · '+esc(e.city),'wide',e.id)).join('')+'</details>':'')+
 '<p class="atlasNote">Метки показывают площадки. Местоположение гостей не отслеживается. «Кто на месте» доступно после отметки билета.</p>'
 const selector=$('#geoRadius')
 if(selector)selector.onchange=()=>{atlas.radius=+selector.value;atlas.target=0;render()}
 const node=$('#geo')
 if(!node)return
 const map=makeMap(node,points)
 const fit=(items,includeMe)=>{
  const coords=items.map(e=>[e.lat,e.lng])
  if(includeMe&&pos)coords.push([pos.lat,pos.lng])
  if(coords.length)map.fitBounds(coords,{padding:[40,45],maxZoom:14,animate:false})
 }
 if(pos){
  const center=[pos.lat,pos.lng]
  for(const radius of atlas.radius?[atlas.radius*1000]:[1000,3000]){
   L.circle(center,{radius,color:'#c9afff',opacity:.28,dashArray:'4 7',weight:1,fillOpacity:.038,interactive:false}).addTo(map)
  }
  L.circle(center,{radius:Math.max(25,Math.min(3000,pos.accuracy||50)),color:'#bd9cff',weight:1,fillOpacity:.14,interactive:false}).addTo(map)
  L.marker(center,{title:'Вы здесь',keyboard:false,interactive:false,zIndexOffset:-10,icon:L.divIcon({className:'selfMarker',html:'<i></i>',iconSize:[24,24]})}).addTo(map)
  map.focusMe=()=>map.setView(center,14,{animate:false})
 }
 map.fitAll=()=>fit(points,!!pos&&!city&&local.length>0)
 if(target)map.setView([target.lat,target.lng],15,{animate:false})
 else if(pos&&atlas.radius)map.fitBounds(L.latLng(pos.lat,pos.lng).toBounds(atlas.radius*2000),{padding:[12,12],animate:false})
 else if(pos&&!city)fit(local,true)
 else if(points.length)map.fitAll()
 atlas.target=0
 function list(){
  if(!node.isConnected)return
  const bounds=map.getBounds()
  const inView=points.map((e,i)=>({e,i})).filter(({e})=>bounds.contains([e.lat,e.lng]))
  $('#found').textContent='На карте · '+inView.length
  const other=pos&&!atlas.radius&&!local.length&&points.length
  const rows=inView.length?inView:other?points.slice(0,3).map((e,i)=>({e,i})):[]
  const note=pos&&atlas.radius&&!points.length?'<p>В этом радиусе событий нет. Увеличьте расстояние или сбросьте радиус.</p>':!inView.length&&other?'<p>В радиусе 50 км событий нет. Ближайшие в других городах</p>':''
  $('.places').innerHTML=note+(rows.map(({e,i})=>'<article class="mapLine">'+
   btn('locate',String(i+1),'spot',e.id).replace('<button','<button aria-label="Приблизить точку '+(i+1)+'"')+
   btn('detail','<span><small>'+date(e.date)+' '+distanceBadge(e)+'</small><strong>'+esc(e.title)+'</strong><span>'+esc(e.city)+' · '+esc(e.place)+'</span><span class="mapBy">'+esc(e.host)+' · '+(!published(e)?'Уже началось':e.remaining?money(e):'Мест нет')+'</span></span>','place',e.id)+
   (canMeet(e)?btn('attendees','Кто на месте','atMap',e.id):'')+'</article>').join('')||
   '<p>'+(points.length?'Сдвиньте карту или выберите «Все точки».':'Нет доступных точек. Измените фильтр или город.')+'</p>')
 }
 map.on('moveend',list)
 list()
}
function canMeet(e){
 return !offline&&!!e.used&&canScan(e)
}
function myShares(){
 return (state.atVenue||[]).filter(s=>s.expires>Date.now()).map(s=>btn('stopShare','Скрыть моё имя · '+esc(eventBy(s.event)?.title||'событие'),'wide',s.event)).join('')
}
async function attendeeList(id,op='list',silent=false){
 const e=eventBy(id)
 if(!e&&op!=='hide')return
 if(!silent)show('<section id="atVenue" data-id="'+id+'"><h2>Кто на месте</h2><p>Проверяем билеты…</p></section>')
 const root=$('#atVenue')
 if(!root||root.loading)return
 root.loading=true
 try{
  const requestBody=op==='show'?{op,consent:true,revision:state.legalRevision}:{op}
  const data=await request('attendance/'+id,requestBody)
  if(!root.isConnected||!modal.open||document.hidden)return
  if(op==='hide'&&!silent){
   state.atVenue=(state.atVenue||[]).filter(s=>s.event!==id)
   return show('<h2>Имя скрыто</h2><p>Вас больше нет в списке «Кто на месте».</p>'+btn('detail','К событию','wide',id))
  }
  state.atVenue=(state.atVenue||[]).filter(s=>s.event!==id)
  if(data.until)state.atVenue.push({event:id,expires:data.until})
  const html='<small class="eyebrow">'+esc(e.title)+'</small><h2>Кто на месте</h2><p>Здесь гости, которые прошли по билету и сами включили показ имени. Это отметка на площадке, без GPS.</p>'+
   '<div class="guestsHere">'+(data.items.map(u=>'<span>'+esc(u.name)+(u.mine?' · вы':'')+'</span>').join('')||'<small>Пока никто не отметился.</small>')+'</div>'+
   (data.until?'<p>Ваше имя видно до '+date(data.until)+'</p>'+btn('stopShare','Скрыть моё имя','wide',id):
    legalLink('presence','Условия показа имени')+'<form data-form="sharePresence" data-id="'+id+'"><label><input type="checkbox" required name="consent"> Разрешаю показать имя «'+esc(me.name)+'» и мой статус «На месте» другим прошедшим по билету участникам этого события на срок до 90 минут. Могу отключить показ в любой момент здесь или в «Данные и правила».</label>'+submit('Я на месте')+'</form>')+
   btn('detail','К событию','wide',id)
  clearTimeout(root.expireTimer)
  if(data.items.length){
   // Remove stale names on time even when polling stalls or the clock differs from the server.
   const ms=Math.min(...data.items.map(u=>u.until))-data.stamp
   root.expireTimer=setTimeout(()=>{
    if(!root.isConnected||!modal.open)return
    root.innerHTML='<h2>Кто на месте</h2><p>Обновляем список…</p>'+btn('stopShare','Скрыть моё имя','wide',id)
    root.lastMarkup=null
    if(!document.hidden)attendeeList(id,'list',true)
   },Math.max(0,ms))
  }
  if(root.lastMarkup!==html){
   const consent=root.querySelector('[name=consent]')?.checked
   root.innerHTML=root.lastMarkup=html
   if(consent&&root.querySelector('[name=consent]'))root.querySelector('[name=consent]').checked=true
  }
 }catch(err){
  if(root.isConnected&&modal.open){
   clearTimeout(root.expireTimer)
   root.innerHTML='<h2>Список недоступен</h2>'+btn('attendees','Обновить','wide',id)+btn('stopShare','Скрыть моё имя','wide',id)
   root.lastMarkup=null
   error(err)
  }
 }finally{root.loading=false}
}
