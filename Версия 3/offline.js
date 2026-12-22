// Only included in the separate demo, never served by the application.
const storageKey='tusa-v3-demo'
let local
try{local=JSON.parse(localStorage.getItem(storageKey))}catch{}
if(!local){
 const account={id:100,name:'Саша',city:'Москва',email:'demo@example.org',bio:'Люблю винил и вечеринки на крышах.',photo:null,color:'#b5ff60',cover:3,until:0}
 local={...DEMO,account,me:null,orders:[],sales:[],users:[account]}
 local.events.forEach((e,i)=>{
  const t=new Date()
  t.setDate(t.getDate()+1+Math.floor(i/2))
  t.setHours([22,18,21,17,19,20,19,21,17,20][i],0,0,0)
  e.date=t.getTime()
 })
}
function simulate(action,d){
 const l=structuredClone(local)
 const e=l.events.find(x=>x.id===d.id)
 switch(action){
  case 'demo':l.me=l.account;break
  case 'demoAdmin':l.me={...l.account,id:101,admin:1,name:'Администратор',until:0};break
  case 'logout':l.me=null;break
  case 'demoPay':
   l.me.until=Math.max(Date.now(),l.me.until)+30*86400000
   l.orders.unshift({user:l.me.id,status:'paid',amount:l.price,created:Date.now()})
   l.sales=l.orders
   break
  case 'profile':{
   const {avatar,...rest}=d
   Object.assign(l.me,rest)
   if(avatar!==undefined)l.me.photo=avatar
   break
  }
  case 'resubmit':Object.assign(e,d,{reason:'',status:'pending'});break
  case 'create':
   if(l.me.until<=Date.now())throw Error('Включите демоподписку')
   l.events.unshift({...d,id:Date.now(),owner:l.me.id,host:l.me.name,bio:l.me.bio,photo:l.me.photo,color:l.me.color,status:'pending',remaining:d.cap})
   break
  case 'demoBuy':if(!e.joined&&e.remaining>0){e.remaining--;e.joined=true;e.ticket='DEMO-'+e.id}break
  case 'join':if(!e.joined&&e.remaining>0){e.remaining--;e.joined=true}break
  case 'leave':if(e.joined){e.remaining++;e.joined=false}break
  case 'like':case 'unlike':e.liked=action==='like';break
  case 'approve':case 'reject':case 'cancel':
   e.status={approve:'approved',reject:'rejected',cancel:'canceled'}[action]
   e.reason=d.reason;break
  case 'block':case 'unblock':throw Error('Блокировка доступна на сервере')
 }
 if(l.me?.id===100)l.account=l.me
 l.users=[l.account]
 try{localStorage.setItem(storageKey,JSON.stringify(l))}catch{notify('Изменения сохранятся только до закрытия страницы')}
 local=l
 return l
}
