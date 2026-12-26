// Only included in the separate demo, never served by the application.
const storageKey='tusa-v17-demo'
let local
try{local=JSON.parse(localStorage.getItem(storageKey))}catch{}
if(!local){
 const account={id:100,name:'Саша',city:'Москва',email:'demo@example.org',bio:'Люблю винил и вечеринки на крышах.',photo:null,color:'#b5ff60',cover:3,until:0}
 local={...DEMO,alerts:[],stories:[{id:1,title:'Пятница на виниле',body:'Начали с хауса и устроили обмен пластинками. Самым неожиданным треком вечера стал джазовый финал от гостя из Казани.',art:2,approved:true}],following:[],reports:[],refunds:[],account,me:null,orders:[],sales:[],users:[account]}
 local.events.forEach((e,i)=>{
  const t=new Date()
  t.setDate(t.getDate()+1+Math.floor(i/2))
  t.setHours([22,18,21,17,19,20,19,21,17,20][i],0,0,0)
  e.date=t.getTime();if(i===3)e.remaining=0
 })
}
function simulate(action,d){
 const l=structuredClone(local)
 for(const item of l.events)if(item.status==="scheduled"&&item.releaseAt<=Date.now())item.status="approved"
 const e=l.events.find(x=>x.id===d.id)
 switch(action){
  case 'demo':l.me=l.account;break
  case 'demoAdmin':l.me={...l.account,id:101,admin:1,name:'Администратор',until:0};break
  case 'logout':l.me=null;break
  case 'story':l.stories.unshift({id:d.id,title:e.title,art:e.art,body:d.body});break
  case 'publishStory':l.stories.find(x=>x.id===d.id).approved=true;break
  case 'removeStory':l.stories=l.stories.filter(x=>x.id!==d.id);break
  case 'read':l.alerts.forEach(a=>a.seen=true);break
  case 'editLive':e.revision=d;break
  case 'publishEdit':Object.assign(e,e.revision);delete e.revision;break
  case 'denyEdit':delete e.revision;break
  case 'apply':e.application='pending';break
  case 'queue':e.queued=true;break
  case 'unqueue':e.queued=false;break
  case 'company':
   e.company=!e.company;e.group=e.company?[l.me.name]:[];e.companions=e.group.length;break
  case 'report':l.reports.push({id:Date.now(),event:e.id,reason:d.reason});break
  case 'resolve':l.reports=l.reports.filter(r=>r.id!==d.id);break
  case 'refund':e.refund=1;l.refunds.push({id:String(e.id),amount:e.amount,remote:'Демо'});break
  case 'refundCheck':case 'refundDeny':{
   const order=l.events.find(x=>String(x.id)===d.order)
   if(action==='refundCheck'){order.ticket=null;order.joined=false;order.remaining++;order.company=false;order.companions=0;order.refund=0}
   else order.refund=2
   l.refunds=l.refunds.filter(x=>x.id!==d.order)
   break
  }
  case 'scan':if(!e.ticket||e.ticket!==d.code||e.used||e.refund)throw Error('Код недействителен');e.used=Date.now();break
  case 'demoPay':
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
  case 'resubmit':Object.assign(e,d,{reason:'',status:'pending'});break
  case 'create':
   if(d.submission&&l.events.some(x=>x.submission===d.submission))break
   if(l.me.until<=Date.now())throw Error('Включите демоподписку')
   const first=Date.now()
   for(let week=0;week<(d.weeks||1);week++)l.events.unshift({...d,date:d.date+week*604800000,id:first+week,owner:l.me.id,host:l.me.name,bio:l.me.bio,photo:l.me.photo,color:l.me.color,status:'pending',remaining:d.cap})
   break
  case 'demoBuy':
   if(!e.remaining||e.joined)throw Error('Нет мест или билет уже получен')
   if(d.promo&&d.promo.toUpperCase()!==(e.demo?'PULSE':e.promo))throw Error('Промокод не подходит')
   if(!e.joined&&e.remaining>0){
    e.buyer=l.me.id;e.remaining--;e.joined=true;e.ticket='DEMO-'+e.id;e.tier=d.tier
    e.amount=Math.max(1,Math.floor(({Standard:e.price,VIP:e.vip,'Early Bird':e.early}[d.tier])*(d.promo?.length?0.9:1)))
   }
   break
  case 'join':if(!e.joined&&e.remaining>0){e.buyer=l.me.id;e.remaining--;e.joined=true;e.ticket='DEMO-'+e.id}break
  case 'leave':if(e.joined){e.remaining++;e.joined=false;e.ticket=null;e.group=[];e.companions=0;e.company=false}break
  case 'like':case 'unlike':e.liked=action==='like';break
  case 'approve':case 'reject':case 'cancel':
   e.status={approve:e.releaseAt>Date.now()?'scheduled':'approved',reject:'rejected',cancel:'canceled'}[action]
   e.reason=d.reason;break
  case 'trust':l.account.trusted=!l.account.trusted;break
  case 'block':case 'unblock':throw Error('Блокировка доступна на сервере')
 }
 if(['join','demoBuy','queue'].includes(action))l.alerts.unshift({id:Date.now(),stamp:Date.now(),event:e.id,title:e.title,body:action==='queue'?'Вы в листе ожидания':'Билет получен'})
 if(l.me?.id===100)l.account=l.me
 l.users=[l.account]
 try{localStorage.setItem(storageKey,JSON.stringify(l))}catch{notify('Изменения сохранятся только до закрытия страницы')}
 local=l
 if(action==='scan')return {guest:l.me.name}
 const view=structuredClone(l)
 for(const item of view.events){
  if(item.owner===l.account.id)item.handle=l.account.hidden?null:l.myHandle
  if(!view.me||item.buyer!==undefined&&view.me.id!==item.buyer){item.joined=false;item.ticket=null;item.company=false;item.group=[]}
  if(item.private&&!item.joined&&!view.me?.admin&&item.owner!==view.me?.id){item.lat=item.lng=null;item.place='Адрес после получения билета'}
 }
 return view
}
