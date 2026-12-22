'use strict'
const $ = s=>document.querySelector(s)
const modal=$('dialog'), page=$('#page'), content=$('#content')
const offline=typeof DEMO !== 'undefined'
const genres=['Техно','Фестивали','Хаус','На крыше','Знакомства','Концерты','Вечеринки','Квартирники','Настолки','Квизы','Кино']
const statusText={pending:'На проверке',approved:'Опубликовано',rejected:'Отклонено',canceled:'Отменено'}
const payments={pending:'Ожидает оплаты',paid:'Оплачено',canceled:'Отменено'}
const icons={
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
let state, me, section='home', category='', period=0, slide=0, timer, busy=false
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(action,text,classes='',id='')=>`<button class="${classes}" data-do="${action}" data-id="${id}">${text}</button>`
const photo=i=>`<span class="photo" style="--x:${i%2*100}%;--y:${Math.floor(i/2)*50}%"></span>`
const date=(t,full=false)=>new Date(t).toLocaleString('ru-RU',{day:'numeric',month:full?'long':'short',year:full?'numeric':undefined,hour:'2-digit',minute:'2-digit'})
const active=()=>me?.until>Date.now()
const avatar=u=>u.photo?`<img class="avatar" alt="Аватар" style="--ring:${u.color}" src="${offline?u.photo:'/avatar/'+u.id}">`:`<span class="avatar" style="--ring:${u.color}">${esc(Array.from(u.name)[0])}</span>`
const price=()=>state.price+' ₽'
const published=e=>e.status==='approved'&&e.date>Date.now()
const hosted=e=>e.owner===me?.id
const eventBy=id=>state.events.find(e=>e.id===id)
let chosen='',cost=0,offset=0
const dayKey=t=>new Date(t).toLocaleDateString('sv-SE')
const shortDate=t=>new Date(t).toLocaleDateString('ru',{day:'numeric',month:'long',weekday:'short'})
const money=e=>e.price?e.price+' ₽':'Бесплатно'
function calendar(events){
 const dates=new Set(events.map(e=>dayKey(e.date)))
 let buttons=''
 for(let i=offset;i<offset+21;i++){
  const d=new Date();d.setDate(d.getDate()+i)
  const key=dayKey(d)
  const label=d.toLocaleDateString('ru',{weekday:'short'})
  buttons+='<button data-do="day" data-key="'+key+'" class="'+(chosen===key?'on ':'')+(dates.has(key)?'has ':'')+(d.getDay()%6===0?'weekend':'')+'"><small>'+d.toLocaleDateString('ru',{month:'short'})+'</small><b>'+d.getDate()+'</b><small>'+label+'</small></button>'
 }
 return '<div class="calendar">'+btn('earlier',icon('back'),'circle')+'<div class="days">'+buttons+'</div>'+btn('later',icon('arrow'),'circle')+'</div>'
}
function timeline(events){
 if(!events.length)return grid([])
 const groups=new Map()
 for(const e of [...events].sort((a,b)=>a.date-b.date)){
  const key=shortDate(e.date)+(new Date(e.date).getFullYear()!==new Date().getFullYear()?' · '+new Date(e.date).getFullYear():'')
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(e)
 }
 return [...groups].map(([label,list])=>'<h3 class="stamp">'+label+'</h3>'+grid(list)).join('')
}
const visible=()=>state.events.filter(published)
function notify(text){
 clearTimeout(timer)
 $('#toast').textContent=text
 $('#toast').hidden=false
 timer=setTimeout(()=>$('#toast').hidden=true,3600)
}
function show(html){
 content.innerHTML=html
 $('.error').textContent=''
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
function error(e){
 if(modal.open)$('.error').textContent=e.message
 else notify(e.message)
}
async function request(action='',data={}){
 if(offline)return simulate(action,data)
 const r=await fetch('/api'+(action?'/'+action:''),action?{
  method:'POST',headers:{'Content-Type':'application/json','X-Tusa':'2'},body:JSON.stringify(data)
 }:{cache:'no-store'})
 if(!r.headers.get('Content-Type')?.includes('application/json'))throw Error('Сервер недоступен. Повторите позже.')
 const result=await r.json()
 if(!r.ok)throw Error(result.error||'Не удалось выполнить действие')
 return result
}
async function load(){
 state=await request()
 me=state.me
 const city=$('#city'),old=city.value
 city.replaceChildren(new Option('Все города',''),...Array.from(new Set(visible().map(e=>e.city)),c=>new Option(c,c)))
 city.value=old
 if(city.selectedIndex<0)city.selectedIndex=0
 if(!me||section==='admin'&&!me.admin)section='home'
 render()
}
function go(where){
 if(where!=='home'&&!me)return auth()
 section=where
 category='';period=0;slide=0;chosen='';cost=offset=0
 $('#query').value='';$('#city').value=''
 modal.close();render();window.scrollTo(0,0)
}
function artwork(e){
 return `<div class="art">${photo(e.art)}<span class="pill genre">${esc(e.genre)} · 18+</span></div>`
}
function feature(e,i,total){
 return `<article class="frame">${photo(e.art)}
 <div class="bar"><span class="pill">${icon('spark')}${i?'Выбор недели':'В центре внимания'}</span><span class="pill">18+</span></div>
 <div class="bottom"><h${i+1}>${esc(e.title)}</h${i+1}><p>${date(e.date)} · ${esc(e.city)} · ${esc(e.place)}</p>
 <div class="bar">${btn('detail',(e.price?'Билет · '+money(e):'Подробнее')+' '+icon('arrow'),'cta',e.id)}
 ${!i&&total>1?'<div class="row"><button class="circle" aria-label="Предыдущая вечеринка" data-do="prev">'+icon('back')+'</button><button class="circle" aria-label="Следующая вечеринка" data-do="next">'+icon('arrow')+'</button></div>':''}</div></div></article>`
}
function card(e){
 const badge=!published(e)?(e.date<=Date.now()&&e.status==='approved'?'Завершено':statusText[e.status]):hosted(e)?'Вы организатор':e.waiting?'Ожидает оплаты':e.ticket?'Мой билет':e.joined?'Вы идёте':e.remaining?money(e):'Мест нет'
 return `<article class="card">
 <button class="open" data-do="detail" data-id="${e.id}">${artwork(e)}
 <span class="date">${date(e.date)}</span><strong>${esc(e.title)}</strong>
 <small>${esc(e.city)} · ${esc(e.place)}</small><span class="badge">${badge}</span>${e.demo?' <small style="display:inline"> · Демо</small>':''}</button>
 ${published(e)?`<button class="save circle" aria-label="В избранное" aria-pressed="${!!e.liked}" data-do="${e.liked?'unlike':'like'}" data-id="${e.id}">${icon('heart')}</button>`:''}</article>`
}
const grid=events=>events.length?'<div class="grid">'+events.map(card).join('')+'</div>':'<div class="empty"><h3>Здесь пока пусто</h3>'+btn('home','Смотреть всю афишу','primary')+'</div>'
function render(){
 $('#account').innerHTML=me?avatar(me)+'<span>'+esc(me.name)+'</span>':icon('user')+' Войти'
 const links=[['home','Афиша'],['likes',icon('heart')+'Избранное'],['plans',icon('ticket')+'Мои билеты']]
 if(me?.admin)links.push(['admin','Админка'])
 $('nav').innerHTML=links.map(([k,label])=>btn(k,label,k===section?'selected':'')).join('')+
  btn('plan',icon('spark')+'Подписка','plus')+btn('create','＋ Создать событие')
 if(section==='account')return profile()
 if(section==='admin')return admin()
 let events=section==='plans'?state.events.filter(e=>e.waiting||e.joined||hosted(e)):visible().filter(e=>section!=='likes'||e.liked)
 const city=$('#city').value,q=$('#query').value.trim().toLowerCase()
 if(city)events=events.filter(e=>e.city===city)

 const day=n=>{const t=new Date();t.setDate(t.getDate()+n);return t.setHours(0,0,0,0)}
 const weekend=(6-new Date().getDay())%7
 events=events.filter(e=>(!category||category===e.genre)&&[e.city,e.place,e.genre,e.title,e.host].join(' ').toLowerCase().includes(q)
  &&(!period||(period===3?e.date>=day(weekend===6?-1:weekend)&&e.date<day(weekend===6?1:weekend+2):e.date>=day(period-1)&&e.date<day(period))))
 events=events.filter(e=>!cost||(cost===1?!e.price:cost===2?e.price&&e.price<=500:e.price>500))
 const base=events
 if(chosen)events=events.filter(e=>dayKey(e.date)===chosen)
 const featured=events.filter(e=>e.title.length<=32).slice(0,8)
 let hero=''
 if(section==='home'&&!q&&!category&&!period&&!chosen&&!cost&&featured.length){
  const n=featured.length
  hero='<div class="hero" '+(n===1?'style="grid-template-columns:1fr"':'')+'>'+feature(featured[((slide%n)+n)%n],0,n)+(n>1?feature(featured[(((slide+1)%n)+n)%n],1,n):'')+'</div>'
 }
 const heading={home:q?'Результаты':'Афиша событий',plans:'Мои билеты',likes:'Избранное'}[section]
 const focus=section==='home'
 page.innerHTML='<div class="bar title"><h2>'+heading+'</h2>'+ (focus?'<input type="date" id="exact" aria-label="Выбрать дату" value="'+chosen+'">':'')+'</div>'+
 (focus?calendar(base):'')+
 '<div class="tools"><select id="type" aria-label="Формат">'+['Все форматы',...genres.slice(6),...genres.slice(0,6)].map((g,i)=>'<option '+(category===g?'selected':'')+'>'+g+'</option>').join('')+'</select>'+
 '<select id="cost" aria-label="Цена">'+['Любая цена','Бесплатно','До 500 ₽','Дороже 500 ₽'].map((v,i)=>'<option '+(cost===i?'selected':'')+'>'+v+'</option>').join('')+'</select>'+
 '<select id="period" aria-label="Дата">'+['Все даты','Сегодня','Завтра','Выходные'].map((v,i)=>'<option '+(period===i?'selected':'')+'>'+v+'</option>').join('')+'</select>'+
 (chosen?btn('resetDay',shortDate(chosen+'T12:00')+' ×','primary'):'')+btn('home','Сбросить','clear')+'</div>'+
 hero+(focus?'<div class="feed">'+timeline(events)+'</div>':grid(events))
 $('#period').onchange=e=>{period=e.target.selectedIndex;chosen='';render()}
 $('#type').onchange=e=>{category=e.target.selectedIndex?e.target.value:'';render()}
 $('#cost').onchange=e=>{cost=e.target.selectedIndex;render()}
 if(focus){
  $('#exact').onchange=e=>{chosen=e.target.value;period=0;render()}
  $('.days .on')?.scrollIntoView({block:'nearest',inline:'center'})
 }
}
function details(e){
 if(!e)return notify('Событие больше недоступно')
 const host={id:e.owner,name:e.host,photo:e.photo,color:e.color}
 let controls=''
 if(hosted(e)&&['rejected','pending'].includes(e.status))controls+=btn('revise','Изменить заявку','primary wide',e.id)
 if(hosted(e)&&e.status==='approved')controls+=btn('guests','Список гостей','wide',e.id)
 if(published(e)&&!hosted(e)){
  controls=e.joined?btn('leave','Отменить запись','wide',e.id):e.remaining?btn('join','Я иду · Бесплатно','primary wide',e.id)+'<small>Организатор увидит ваше имя в списке гостей.</small>':'<p>Свободных мест нет</p>'
 }
 if(e.ticket)controls='<div class="ticket"><small>Билет · 1 гость · '+money(e)+'</small><h3>'+esc(e.ticket)+'</h3>'+(published(e)?'Покажите код на входе':'Билет недействителен')+'</div>'
 else if(e.price&&published(e)&&!hosted(e)){
  if(!me)controls=btn('login','Войти для покупки · '+money(e),'primary wide')
  else if(offline||e.demo)controls=e.joined?btn("leave","Отменить демозапись","wide",e.id):btn(offline?'demoBuy':'join','Демо · Получить билет за '+money(e),'primary wide',e.id)+'<small>Без списания денег</small>'
  else if(!state.payments)controls='<p>Билет · '+money(e)+' · Приём платежей пока не подключён</p>'
  else controls=e.waiting?btn('check','Проверить оплату','primary wide',e.id)+btn('buy','Продолжить оплату','wide',e.id):e.remaining?btn('buy','Купить билет · '+money(e),'primary wide',e.id):'Распродано'
 }
 if(me?.admin&&e.status==='pending'&&e.date>Date.now())controls+=btn('approve','Опубликовать','primary wide',e.id)+btn('reject','Отклонить','wide danger',e.id)
 if((me?.admin||hosted(e))&&['pending','approved'].includes(e.status)&&e.date>Date.now())controls+=btn('cancel','Отменить событие','wide danger',e.id)
 show(artwork(e)+`<h2>${esc(e.title)}</h2><b>${date(e.date,true)}</b><p>${esc(e.city)} · ${esc(e.place)}</p>
 <div class="box">${statusText[e.status]} · Свободно ${e.remaining} из ${e.cap}${e.demo?'<br>Демособытие. Реальная встреча не проводится.':''}</div>
 <p style="white-space:pre-line">${esc(e.description)}</p>
 <div class="row">${avatar(host)}<div class="break"><small>Организатор</small><br>${esc(e.host)}</div></div>
 <p class="muted">${esc(e.bio)}</p><p class="danger">${esc(e.reason)}</p>`+controls)
}
const input=(title,name,value='',limit=60,type='text',extra='required')=>`<label>${title}<input type="${type}" name="${name}" maxlength="${limit}" value="${esc(value)}" ${extra}></label>`
const submit=label=>'<button class="primary" type="submit">'+label+'</button>'
function auth(signup=false){
 if(offline)return show('<h2>Демонстрационный вход</h2><p>Попробуйте функции сайта в учебном аккаунте. Пароль и личные данные не нужны.</p>'+btn('demo','Войти как участник','primary wide')+btn('demoAdmin','Войти как администратор','wide'))
 show(`<h2>${signup?'Регистрация':'Вход в TUSA'}</h2><form data-form="${signup?'register':'login'}">
 ${signup?input('Имя или псевдоним','name','',36):''}
 ${input('Электронная почта','email','',254,'email','required autocomplete="email"')}
 ${input('Пароль · от 10 символов','password','',128,'password','required minlength="10" autocomplete="'+(signup?'new':'current')+'-password"')}
 ${signup?'<label><input type="checkbox" name="adult" required> Мне исполнилось 18 лет</label>':''}
 ${submit(signup?'Зарегистрироваться':'Войти')}</form>`+btn(signup?'login':'register',signup?'Уже есть аккаунт':'Создать аккаунт','wide'))
}
function plan(){
 const pending=state.orders?.some(o=>!o.event&&o.status==='pending')
 show(`<span class="badge">TUSA VIP · Организатор</span><h2 style="margin-top:16px">${price()} за 30 дней</h2>
 <p>Создавайте свои события и публикуйте их после проверки администратором. Следите за количеством гостей в личном кабинете.</p>
 <p>Один платёж, без автосписаний. Продление добавляет ещё 30 дней. Билеты на платные события приобретаются отдельно.</p>
 ${active()?'<div class="box">Доступ до '+date(me.until,true)+'</div>':''}
 ${offline?'<p>Демонстрация оплаты. Деньги не списываются.</p>':!state.payments?'<p class="danger">Приём платежей пока не подключён.</p>':state.test?'<p>Тестовый магазин ЮKassa. Используйте тестовые данные.</p>':''}
 ${!me?btn('login','Войти','primary wide'):offline?btn('demoPay','Попробовать подписку бесплатно в демо','primary wide'):state.payments?btn('pay',pending?'Вернуться к оплате':(active()?'Продлить':'Оплатить')+' · '+price(),'primary wide')+(pending?btn('verify','Проверить оплату','wide'):''):''}`)
}
function profile(){
 page.innerHTML=`<section class="profile shade">${photo(me.cover)}${avatar(me)}
 <h2>${esc(me.name)}</h2><div class="break">${esc(me.city)} · ${esc(me.email)}</div><p>${esc(me.bio)}</p>
 <div class="actions">${btn('edit','Оформить профиль')}${offline?'':btn('password','Сменить пароль')}${btn('logout','Выйти')}</div></section>
 <div class="box bar"><div><h3>Подписка организатора</h3>${active()?'Активна до '+date(me.until,true):'Создавайте свои события за '+price()+' на 30 дней'}</div>
 ${btn('plan',active()?'Продлить':'О подписке','primary')}</div>
 ${state.orders?.length?'<details><summary>История платежей</summary>'+state.orders.map(o=>'<p>'+date(o.created,true)+' · '+o.amount+' ₽ · '+payments[o.status]+'</p>').join('')+'</details>':''}
 <div class="title bar"><h2>Мои события</h2>${btn('create','＋ Создать','primary')}</div>`+grid(state.events.filter(hosted))
}
function covers(name,selected){
 return '<div class="swatches">'+genres.slice(0,6).map((g,i)=>`<label>${photo(i)}<input type="radio" name="${name}" value="${i}" aria-label="${g}" ${i===selected?'checked':''}></label>`).join('')+'</div>'
}
function edit(){
 show(`<h2>Оформление профиля</h2><form data-form="profile">
 ${avatar(me)}<label>Новая аватарка · JPG, PNG или WebP до 3 МБ<input type="file" name="upload" accept="image/png,image/jpeg,image/webp"></label>
 ${me.photo?'<label><input type="checkbox" name="remove"> Удалить фото</label>':''}
 ${input('Имя','name',me.name,36)}${input('Город','city',me.city,60,'text','')}
 <label>О себе<textarea name="bio" maxlength="300">${esc(me.bio)}</textarea></label>
 <small>Имя, фото и описание будут видны в карточках ваших событий.</small>
 ${input('Цвет рамки аватара','color',me.color,7,'color')}
 <p>Обложка кабинета</p>${covers('cover',me.cover)}${submit('Сохранить')}</form>`)
}
async function guests(id){
 try{
  let names
  if(offline)names=[]
  else{
   const r=await fetch('/api/guests/'+id)
   if(!r.ok)throw Error('Список гостей недоступен')
   names=(await r.json()).guests
  }
  show('<h2>Гости · '+names.length+'</h2>'+ (names.length?'<ol>'+names.map(u=>'<li>'+esc(u.name)+(u.code?' · '+esc(u.code):'')+'</li>').join('')+'</ol>':'Пока никто не записался'))
 }catch(e){error(e)}
}
function create(e){
 if(!me)return auth()
 if(!active())return plan()
 show(`<h2>Новое событие</h2><form data-form="create">
 ${input('Название','title','',70)}${input('Город','city',me.city)}${input('Место и адрес','place','',100)}
 ${input('Дата и время на устройстве','date','',30,'datetime-local')}
 <label>Формат<select name="genre">${genres.map(g=>'<option>'+g+'</option>').join('')}</select></label>
 ${input('Количество мест','cap',30,4,'number','min="1" max="5000" required')}
 ${input('Цена билета в ₽ · 0 для бесплатного входа','price',0,6,'number','min="0" max="100000" required')}
 <label>Описание<textarea name="description" maxlength="1500" required></textarea></label>
 Обложка${covers('art',0)}<p class="muted">18+ · После проверки событие появится в афише.</p>${submit('Отправить на проверку')}</form>`)
 if(e){
  const form=content.querySelector('form')
  form.dataset.form='resubmit'
  form.dataset.id=e.id
  content.querySelector('h2').textContent='Изменить заявку'
  for(const key of ['title','city','place','description','genre','cap','art','price'])form.elements[key].value=e[key]
  const local=new Date(e.date)
  form.elements.date.value=new Date(e.date-local.getTimezoneOffset()*60000).toISOString().slice(0,16)
 }
}
function admin(){
 const queue=state.events.filter(e=>e.status==='pending'&&e.date>Date.now())
 page.innerHTML=`<h2>Управление сайтом</h2><div class="box">На проверке: ${queue.length} · Аккаунтов: ${state.users.length} · Активных подписок: ${state.users.filter(u=>u.until>Date.now()).length}</div>
 ${queue.length?grid(queue):'<p>Все заявки рассмотрены.</p>'}
 <details class="box"><summary>Участники и подписки</summary>${state.users.map(u=>`<div class="bar"><p>#${u.id} · ${esc(u.name)} · ${esc(u.email)}<br>${u.until>Date.now()?'VIP до '+date(u.until,true):'Нет подписки'}</p>${u.admin?'Администратор':btn(u.blocked?'unblock':'block',u.blocked?'Разблокировать':'Заблокировать','',u.id)}</div>`).join('')}</details>
 <details class="box"><summary>Последние платежи</summary>${state.sales.map(o=>'<p>#'+o.user+' · '+o.amount+' ₽ · '+payments[o.status]+' · '+date(o.created,true)+'</p>').join('')||'<p>Платежей пока нет</p>'}</details>
 <h3>Опубликованные вечеринки</h3>`+grid(visible())
}
async function save(action,data={}){
 if(busy)return
 busy=true
 const submitter=content.querySelector('[type=submit]')
 if(submitter)submitter.disabled=true
 try{
  const result=await request(action,data)
  if(result.url){location.assign(result.url);return}
  modal.close()
  await load()
  if(['login','register','demo','profile','create','demoPay','verify'].includes(action))go('account')
  if(action==='demoAdmin')go('admin')
  if(action==='logout')go('home')
  if(data.event||action==='demoBuy'){
   go('plans')
   const e=eventBy(data.event||data.id)
   if(e)details(e)
  }else if(action==='verify')notify(payments[state.orders?.find(o=>!o.event)?.status]||'Проверка завершена')
  const texts={join:'Вы в списке гостей',leave:'Запись отменена',profile:'Профиль обновлён',resubmit:'Заявка обновлена',create:'Заявка на проверке',approve:'Опубликовано',reject:'Заявка отклонена',cancel:'Событие отменено',password:'Пароль изменён',demoPay:'Демоподписка активна'}
  if(texts[action])notify(texts[action])
 }catch(e){error(e)}
 finally{busy=false;if(submitter)submitter.disabled=false}
}
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-do]')
 if(!b||busy||!state)return
 const action=b.dataset.do,id=Number(b.dataset.id)
 if(['home','likes','plans','account','admin'].includes(action))return go(action)
 if(['like','join'].includes(action)&&!me)return auth()
 switch(action){
  case 'day':chosen=chosen===b.dataset.key?'':b.dataset.key;period=0;return render()
  case 'resetDay':chosen='';return render()
  case 'later':offset+=7;return render()
  case 'earlier':offset=Math.max(0,offset-7);return render()
  case 'buy':if(!me)return auth();return save('pay',{event:id})
  case 'check':return save('verify',{event:id})
  case 'demoBuy':if(!me)return auth();return save('demoBuy',{id})
  case 'close':return modal.close()
  case 'login':return auth()
  case 'register':return auth(true)
  case 'create':return create()
  case 'revise':return create(eventBy(id))
  case 'guests':return guests(id)
  case 'plan':return plan()
  case 'edit':return edit()
  case 'password':return show('<h2>Смена пароля</h2><form data-form="password">'+input('Текущий пароль','old','',128,'password')+input('Новый пароль','password','',128,'password','minlength="10" required')+submit('Изменить пароль')+'</form>')
  case 'detail':return details(eventBy(id))
  case 'genre':category=genres[id-1]||'';render();$('.filters .dark')?.scrollIntoView({block:'nearest',inline:'nearest'});return
  case 'next':slide++;return render()
  case 'prev':slide--;return render()
  case 'reject':return show('<h2>Причина отказа</h2><form data-form="reject">'+input('Сообщение организатору','reason','',200)+'<input type="hidden" name="id" value="'+id+'">'+submit('Отклонить заявку')+'</form>')
  case 'cancel':if(!confirm('Отменить событие для всех участников?'))return;break
  case 'block':if(!confirm('Заблокировать аккаунт, отменить его события и снять записи?'))return;break
 }
 save(action,{id})
})
document.addEventListener('submit',async ev=>{
 ev.preventDefault()
 const form=ev.target, data=Object.fromEntries(new FormData(form)), action=form.dataset.form
 try{
  if(action==='register')data.adult=!!data.adult
  if(action==='reject')data.id=Number(data.id)
  if(action==='create'||action==='resubmit'){
   if(action==='resubmit')data.id=Number(form.dataset.id)
   data.art=Number(data.art);data.price=Number(data.price);data.cap=Number(data.cap);data.date=Date.parse(data.date)
   if(!(data.date>Date.now()))throw Error('Выберите будущую дату')
  }
  if(action==='profile'){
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
 if(['admin','account'].includes(section))section='home'
 slide=0
 if(state)render()
}
$('#query').oninput=filter
$('#city').onchange=filter
load().then(()=>{
 if(!offline&&new URLSearchParams(location.search).has('payment')){
  const eid=Number(new URLSearchParams(location.search).get('payment'))
  history.replaceState(null,'','/')
  if(me)save('verify',eid?{event:eid}:{})
  else auth()
 }
}).catch(e=>{page.textContent='Не удалось загрузить афишу. Обновите страницу.';error(e)})
