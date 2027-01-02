// The standalone HTML keeps credentials separate from the simulated site state.
function browserRecord(store,method,value){
 return new Promise((resolve,reject)=>{
  const open=indexedDB.open('tusa-local-v18',1)
  open.onupgradeneeded=()=>{
   open.result.createObjectStore('accounts',{keyPath:'email'})
   open.result.createObjectStore('profiles',{keyPath:'id'})
  }
  open.onerror=()=>reject(open.error)
  open.onsuccess=()=>{
   const db=open.result
   const tx=db.transaction(store,method==='get'?'readonly':'readwrite')
   const table=tx.objectStore(store)
   let req,conflict=false
   if(store==='profiles'&&method==='put'){
    // Read and replace in one IndexedDB transaction so two tabs cannot drop a booking.
    req=table.get(value.id)
    req.onsuccess=()=>{
     const prior=req.result?.data
     if((prior?.localRevision??0)!==value.data.localRevision-1||
        (prior&&prior.account?.email!==value.data.account.email)){
      conflict=true
      tx.abort()
      return
     }
     req=table.put(value)
    }
   }else req=table[method](value)
   tx.oncomplete=()=>{db.close();resolve(req.result)}
   tx.onabort=()=>{db.close();reject(conflict?new Error('Профиль изменён в другой вкладке. Выйдите и войдите снова, чтобы загрузить изменения.'):tx.error)}
  }
 }).catch(e=>{
  if(e instanceof Error&&e.name==='Error')throw e
  if(e?.name==='ConstraintError')throw Error('Этот email уже зарегистрирован. Выберите «Уже есть аккаунт».')
  throw Error('Браузер не смог сохранить или прочитать данные. Проверьте доступ к хранилищу и свободное место.')
 })
}
async function verifier(password,salt){
 const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(password),'PBKDF2',false,['deriveBits'])
 const bits=await crypto.subtle.deriveBits({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},key,256)
 return Array.from(new Uint8Array(bits)).join('.')
}
async function openProfile(action,d){
 if(!globalThis.crypto?.subtle)throw Error('Откройте скачанный HTML в обычном браузере или используйте HTTPS.')
 const email=d.email.trim().toLowerCase()
 let record=await browserRecord('accounts','get',email)
 if(action==='register'){
  if(record)throw Error('Этот email уже зарегистрирован. Выберите «Уже есть аккаунт».')
  if(email.length>254||!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email))throw Error('Проверьте email')
  if(!d.password?.trim()||[...d.password].length<10||[...d.password].length>128)throw Error('Пароль должен содержать от 10 до 128 символов')
  const salt=crypto.getRandomValues(new Uint8Array(16))
  const id=1000+crypto.getRandomValues(new Uint32Array(1))[0]
  if(!(d.adult&&d.privacy&&d.terms&&d.legalRevision===DEMO.legalRevision))throw Error('Подтвердите условия регистрации')
  const accepted=['adult','terms','privacy'].map(kind=>({kind,revision:d.legalRevision,stamp:Date.now()}))
  record={email,id,accepted,name:d.name,salt,hash:await verifier(d.password,salt)}
  await browserRecord('accounts','add',record)
 }else if(!record||record.hash!==await verifier(d.password,record.salt)){
  throw Error('Проверьте почту и пароль')
 }
 const saved=await browserRecord('profiles','get',record.id)
 if(saved&&saved.data?.account?.email!==email)throw Error('Не удалось открыть сохранённый профиль. Используйте другой демоаккаунт.')
 const profile=saved?.data??freshLocal()
 if(!saved)Object.assign(profile.account,{name:record.name,email,id:record.id,hidden:true})
 // Cached profiles created by older releases keep their account, never old legal text.
 profile.legalRevision=DEMO.legalRevision
 profile.legal=DEMO.legal
 profile.promotion=DEMO.promotion
 profile.feeBps=DEMO.feeBps
 profile.accepted??=record.accepted||[]
 // Older releases allowed a booking under the temporary moderator (id 101).
 // That role never had its own stored profile or wallet.
 for(const item of profile.events)if(item.buyer===101)releaseLocalTicket(item)
 profile.me=profile.account
 return profile
}
function freshLocal(){
 let local
 const account={id:100,name:'',city:'Москва',email:'',bio:'',photo:null,color:'#b5ff60',cover:3,until:0}
 local={...structuredClone(DEMO),alerts:[],stories:[{id:1,title:'Пятница на виниле',body:'Начали с хауса и устроили обмен пластинками. Самым неожиданным треком вечера стал джазовый финал от гостя из Казани.',art:2,approved:true}],following:[],reports:[],refunds:[],account,me:null,orders:[],sales:[],users:[account]}
 local.events.forEach((e,i)=>{
  const t=new Date()
  t.setDate(t.getDate()+1+Math.floor(i/2))
  t.setHours([18,22,17,21,19,20,19,21,17,20][i],0,0,0)
  e.date=t.getTime();e.endsAt=e.date+(e.duration||4)*3600000;if(i===3)e.remaining=0
 })
 return local
}
let local=freshLocal()
function demoGuest(n){
 return {name:['Алиса','Марк','Елена','Виктор','Соня'][n],tier:n===0?'VIP':'Standard',used:0,
  code:'DEMO-'+Array.from(crypto.getRandomValues(new Uint8Array(12)),b=>b.toString(16).padStart(2,'0')).join('').toUpperCase()}
}
function releaseLocalTicket(e){
 if(e.joined)e.remaining=Math.min(e.cap,e.remaining+1)
 Object.assign(e,{joined:false,ticket:null,group:[],meetCounts:[],companions:0,company:false,used:0})
 for(const key of ['buyer','tier','amount','refund'])delete e[key]
}
async function simulate(action,d){
 const signingIn=['register','login'].includes(action)
 const l=signingIn?await openProfile(action,d):action==='logout'?freshLocal():structuredClone(local)
 if(action&&!l.me&&action!=='logout')throw Error('Войдите в аккаунт')
 for(const item of l.events)if(item.status==="scheduled"&&item.releaseAt<=Date.now())item.status="approved"
 if(['create','sampleEvent','resubmit'].includes(action)&&(l.me.planCanceled||!(l.me.until>Date.now())))
  throw Error('Для публикации нужна активная подписка')
 const e=l.events.find(x=>x.id===d.id)
 if(l.me?.admin&&['demoBuy','join','leave','demoPay','company','queue','unqueue','apply'].includes(action))
  throw Error('Для этого действия вернитесь к участнику в профиле.')
 if(action==='demoBuy'||action==='join'){
  if(!e||e.status!=='approved'||e.date<=Date.now())throw Error('Запись на это событие закрыта')
  if(e.owner===l.me.id)throw Error('Нельзя купить билет на своё событие')
  if(e.remaining<=0||e.joined)throw Error('Нет мест или билет уже получен')
  if(action==='join'&&e.price)throw Error('Выберите категорию билета')
 }
 let admissionResult
 switch(action){
  case 'budget':l.budgets=[...(l.budgets||[]).filter(b=>b.year!==d.year),d];break
  case 'applyHost':l.checks=[{...d,registry:d.kind==='npd'?'НПД':d.registry,status:'pending',user:l.account.id,name:l.account.name}];break
  case 'trust':case 'refuseHost':case 'revokeHost':
   l.account.trusted=action==='trust'
   if(l.checks?.length)Object.assign(l.checks[0],{status:l.account.trusted?'approved':'rejected',reason:d.reason})
   break
  case 'supportNew':case 'supportReply':case 'supportOpen':case 'supportClose':{
   l.cases??=[]
   if(action==='supportNew')l.cases.unshift({id:l.cases.length+1,topic:d.topic,user:l.me.id,name:l.me.name,event:d.event,messages:[]})
   const t=d.id?l.cases.find(x=>x.id===d.id):l.cases[0]
   t.closed=action==='supportClose'
   t.messages.push({body:d.body||(t.closed?'Обращение закрыто':'Обращение открыто повторно'),stamp:Date.now(),staff:l.me.admin})
   break
  }
  case 'circleJoin':
   l.discover=true;l.dm=false;l.people=[
    {name:'Алиса',id:805,accepted:1,city:'Москва',interests:'Хаус, Кино',color:'#fbbbff'},
    {name:'Миша',id:806,sender:806,city:'Пермь',interests:'Настолки, Квизы',color:'#afffe2'},
    {name:'Полина',id:807,city:'Москва',interests:'Концерты, Техно',color:'#cfabff'}];break
  case 'circleQuit':l.discover=false;l.people=[];l.outgoing=[];break
  case 'befriend':case 'acceptFriend':case 'dropFriend':{
   const u=l.people.find(x=>x.id===d.id)
   u.accepted=action==='acceptFriend';u.sender=action==='befriend'?l.me.id:null
   break
  }
  case 'inviteFriend':
   if((l.outgoing??=[]).some(x=>x.event===d.event&&x.id===d.id))throw Error('Приглашение уже отправлено')
   l.outgoing.push(d);break
  case 'reset':
   if(d.purpose!=='verify'||demoCode?.id!==l.me.id||demoCode.expires<Date.now()||d.token!==demoCode.value)throw Error('Код неверный или устарел')
   l.me.demoVerified=true
   demoCode=null
   break
  case 'demo':l.me=l.account;break
  case 'demoAdmin':l.me={...l.account,id:101,admin:1,name:'Администратор',until:0};break
  case 'logout':l.me=null;break
  case 'story':l.stories.unshift({id:d.id,title:e.title,art:e.art,body:d.body});break
  case 'publishStory':l.stories.find(x=>x.id===d.id).approved=true;break
  case 'removeStory':l.stories=l.stories.filter(x=>x.id!==d.id);break
  case 'read':l.alerts.filter(a=>!d.one||a.id===d.id).forEach(a=>a.seen=true);break
  case 'editLive':e.revision=d;break
  case 'publishEdit':Object.assign(e,e.revision);delete e.revision;break
  case 'denyEdit':delete e.revision;break
  case 'apply':e.application='pending';break
  case 'queue':e.queued=true;break
  case 'unqueue':e.queued=false;break
  case 'company':
   if(!e.joined||e.date<=Date.now()||e.status!=='approved')throw Error('Нужен билет на предстоящее событие')
   e.company=d.slot;e.group=e.company?[l.me.name]:[];e.companions=e.group.length
   e.meetCounts=[1,2,3].map(i=>Number(i===d.slot));break
  case 'follow':
   if(!e||e.owner===l.me.id)throw Error('Этот организатор недоступен')
   if(l.following.includes(e.owner))l.following=l.following.filter(id=>id!==e.owner)
   else l.following.push(e.owner)
   break
  case 'report':l.reports.push({id:Date.now(),event:e.id,reason:d.reason});break
  case 'resolve':case 'reopen':{
   if(!l.me.admin)throw Error('Нужны права администратора')
   const record=l.reports.find(r=>r.id===d.id)
   const closing=action==='resolve'
   if(!record||!!record.closed===closing)throw Error('Статус уже изменился')
   record.closed=closing
   ;(l.reviewLog??=[]).unshift({...record,stamp:Date.now(),actor:l.me.id,decision:closing?d.decision:'reopened'})
   l.reviewLog=l.reviewLog.slice(0,50)
   break
  }
  case 'refund':e.refund=1;l.refunds.push({id:String(e.id),amount:e.amount,remote:'Демо'});break
  case 'refundCheck':case 'refundDeny':{
   const order=l.events.find(x=>String(x.id)===d.order)
   if(action==='refundCheck'){order.ticket=null;order.joined=false;order.remaining++;order.company=false;order.companions=0;order.refund=0}
   else order.refund=2
   l.refunds=l.refunds.filter(x=>x.id!==d.order)
   break
  }
  case 'sampleEvent':{
   if(l.me.until<=Date.now()||l.me.id!==l.account.id)throw Error('Для создания нужна подписка')
   const id=Date.now()
   l.events.unshift({id,date:id+3600000,owner:l.me.id,host:l.me.name,city:l.me.city||'Москва',place:'Тестовая площадка',
    title:'Моя вечеринка · тест входа',genre:'Вечеринки',price:500,vip:900,cap:10,remaining:8,
    description:'Репетиция контроля входа для создателя события',status:'approved',art:0,demo:true,
    demoGuests:[demoGuest(0),demoGuest(1)],color:l.me.color,age:'18+'})
   admissionResult={id}
   break
  }
  case 'demoGuest':{
   if(!e||e.owner!==l.me.id||e.status!=='approved'||e.remaining<=0||(e.demoGuests||[]).length>=5)
    throw Error('Нельзя добавить гостя')
   e.demoGuests??=[]
   e.demoGuests.push(demoGuest(e.demoGuests.length))
   e.remaining--
   admissionResult={id:e.id}
   break
  }
  case 'checkTicket':case 'scan':{
   if(!e||e.owner!==l.me.id||e.status!=='approved'||e.buyer===l.me.id)
    throw Object.assign(Error('Вход доступен только создателю события'),{status:403})
   const guest=e.demoGuests?.find(item=>item.code===d.code)
   if(!guest||guest.used){
    const err=Error(guest?.used?'Билет уже использован':'Демобилет не найден в списке вашего события')
    err.status=409;err.result={status:guest?.used?'used':'not_found',stamp:guest?.used}
    throw err
   }
   if(action==='checkTicket')return {status:'valid',tier:guest.tier,guest:guest.name}
   guest.used=Date.now()
   admissionResult={status:'admitted',guest:guest.name,tier:guest.tier,stamp:guest.used}
   break
  }
  case 'cancelPlan':case 'restorePlan':{
   const cancel=action==='cancelPlan'
   if(l.me.id!==l.account.id||l.me.id!==d.account||d.revision!==(l.me.planRevision||0)||
      l.me.until!==d.until||l.me.until<=Date.now()||!!l.me.planCanceled===cancel)
    throw Error('Подписка изменилась или истекла. Обновите кабинет.')
   l.me.planCanceled=cancel
   l.me.planRevision=d.revision+1
   break
  }
  case 'demoPay':
   l.me.planCanceled=false
   l.me.planRevision=(l.me.planRevision||0)+1
   if(d.tier==='PRO')l.me.pro=Math.max(Date.now(),l.me.pro||0)+30*86400000
   l.me.until=Math.max(Date.now(),l.me.until)+30*86400000
   l.orders.unshift({user:l.me.id,status:'paid',tier:d.tier,amount:d.tier==='PRO'?l.proPrice:l.price,created:Date.now()})
   l.sales=l.orders
   break
  case 'post':l.community??=[];l.community.push({id:Date.now(),event:e.id,body:d.body,name:l.me.name,photo:d.image});break
  case 'publishPost':case 'removePost':{
   const post=l.community.find(x=>x.id===d.id)
   const event=l.events.find(x=>x.id===post.event)
   event.posts??=[]
   if(action==='publishPost'){post.approved=true;event.posts.push(post)}
   else{event.posts=event.posts.filter(x=>x.id!==post.id);l.community=l.community.filter(x=>x.id!==post.id)}
   break
  }
  case 'visibility':{
   if(d.fields.length&&(!d.consent||d.legalRevision!==DEMO.legalRevision))throw Error('Подтвердите выбор')
   l.publicFields=d.fields
   l.me.hidden=!d.fields.length
   ;(l.accepted??=[]).unshift({kind:l.me.hidden?'hide':'publish',revision:DEMO.legalRevision,stamp:Date.now()})
   break
  }
  case 'profile':{
   l.prefs={frame:d.frame,styles:d.styles}
   l.myHandle=d.handle.toLowerCase()
   if(d.background)l.background=d.background
   else if(d.clearBg)l.background=null
   delete d.background
   const {avatar,...rest}=d
   Object.assign(l.me,rest)
   if(avatar!==undefined)l.me.photo=avatar
   break
  }
  case 'resubmit':Object.assign(e,d,{endsAt:d.date+(d.duration||4)*3600000,remaining:d.cap,reason:'',status:'pending'});break
  case 'create':
   if(d.submission&&l.events.some(x=>x.submission===d.submission))break
   if(l.me.until<=Date.now())throw Error('Включите демоподписку')
   const first=Date.now()
   for(let week=0;week<(d.weeks||1);week++)l.events.unshift({...d,date:d.date+week*604800000,endsAt:d.date+week*604800000+(d.duration||4)*3600000,id:first+week,owner:l.me.id,host:l.me.name,bio:l.me.bio,photo:l.me.photo,color:l.me.color,status:'pending',remaining:d.cap})
   break
  case 'setPromo':
   if(!e||e.owner!==l.me.id||!e.price||e.status!=='approved'||e.date<=Date.now())throw Error('Промокод недоступен')
   if(d.promo&&!/^[А-ЯЁA-Z0-9_-]{1,32}$/.test(d.promo))throw Error('Используйте буквы, цифры, дефис или подчёркивание')
   e.promo=d.promo
   break
  case 'demoBuy':case 'join':{
   if(action==='demoBuy'){
    const base=({Standard:e.price,VIP:e.vip,'Early Bird':e.date>Date.now()+86400000?e.early:0})[d.tier]
    if(!Number.isFinite(base)||base<=0)throw Error('Тариф уже недоступен. Выберите другой билет.')
    if(d.promo&&d.promo.toUpperCase()!==(e.demo?'PULSE':e.promo))throw Error('Промокод не подходит')
    e.tier=d.tier
    e.amount=d.promo?Math.max(1,Math.floor(base*90/100)):base
   }
   e.buyer=l.me.id;e.remaining--;e.joined=true;e.used=0;e.queued=false
   e.ticket='DEMO-'+Array.from(crypto.getRandomValues(new Uint8Array(8)),n=>n.toString(16).padStart(2,'0')).join('').toUpperCase()
   break
  }
  case 'leave':
   if(!e?.joined||e.used||e.buyer!==undefined&&e.buyer!==l.me.id)throw Error('Нельзя отменить эту запись')
   releaseLocalTicket(e)
   break
  case 'like':case 'unlike':e.liked=action==='like';break
  case 'approve':case 'reject':case 'cancel':
   e.status={approve:e.releaseAt>Date.now()?'scheduled':'approved',reject:'rejected',cancel:'canceled'}[action]
   e.reason=d.reason;break

  case 'block':case 'unblock':throw Error('Блокировка доступна на сервере')
 }
 if(['join','demoBuy','queue'].includes(action))l.alerts.unshift({id:Date.now(),stamp:Date.now(),event:e.id,title:e.title,body:action==='queue'?'Вы в листе ожидания':'Билет получен'})
 if(l.me?.id===l.account.id)l.account=l.me
 l.users=[l.account]
 if(l.me&&action&&!signingIn&&action!=='demoAdmin'&&action!=='demo'){
  l.localRevision=(l.localRevision??0)+1
  await browserRecord('profiles','put',{id:l.account.id,data:{...l,me:null}})
 }
 local=l
 if(admissionResult)return admissionResult
 const view=structuredClone(l)
 if(view.me&&view.me.until<=Date.now())view.me.planCanceled=false
 if(!view.me?.admin){view.reports=[];view.reviewLog=[]}
 else{
  view.reviewLog=(view.reviewLog||[]).map(r=>({...r,closed:view.reports.some(x=>x.id===r.id&&x.closed)}))
  view.reports=view.reports.filter(r=>!r.closed).reverse()
 }
 for(const item of view.events){
  if(item.owner===l.account.id){
   if(l.account.planCanceled||!(l.account.pro>Date.now()))item.promoted=false
   const fields=l.publicFields||[]
   item.handle=fields.includes('handle')?l.myHandle:null
   item.bio=fields.includes('bio')?l.account.bio:''
   item.photo=fields.includes('photo')?l.account.photo:null
   item.host=fields.includes('name')||item.owner===view.me?.id?l.account.name:'Организатор №'+l.account.id
  }
  if(!view.me||view.me.admin||item.buyer!==undefined&&view.me.id!==item.buyer){item.joined=false;item.ticket=null;item.company=false;item.group=[]}
  if(item.private&&!item.joined&&!view.me?.admin&&item.owner!==view.me?.id){item.lat=item.lng=null;item.place='Адрес после получения билета'}
 }
 return view
}
