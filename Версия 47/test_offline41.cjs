// Run with node test_offline41.cjs. Playwright intercepts every URL, no server is used.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
const demo={
 legalRevision:'demo',
 events:[350,0,500].map((price,i)=>({id:i+1,demo:1,owner:1,status:'approved',price,
   title:'Встреча '+i,vip:price*2,cap:2,remaining:2,joined:false,ticket:null}))
}
;(async()=>{
 const browser=await chromium.launch({
  executablePath:process.env.TUSA_CHROMIUM_PATH||undefined,
  args:process.env.TUSA_NO_SANDBOX==='1'?['--no-sandbox']:[]
 })
 try{
  const context=await browser.newContext()
  await context.route('**/*',r=>r.fulfill({contentType:'text/html',body:'<!doctype html><meta charset=utf-8>'}))
  async function tab(){
   const p=await context.newPage()
   await p.goto('https://offline.invalid/')
   await p.addScriptTag({content:'const DEMO='+JSON.stringify(demo)})
   await p.addScriptTag({path:path.join(__dirname,'offline.js')})
   return (action='',d={})=>p.evaluate(([op,payload])=>simulate(op,payload),[action,d])
  }
  const main=await tab(),second=await tab()
  const a={email:'Test@example.org',name:'Аня',password:'test-password',adult:true,privacy:true,terms:true,legalRevision:'demo'}
  const b={...a,email:'second@example.org',name:'Иван'}
  await assert.rejects(main('register',{...a,email:'bad@host'}),/Проверьте email/)
  await assert.rejects(main('register',{...a,password:'123'}),/10 до 128/)
  const first=(await main('register',a)).me
  await assert.rejects(second('register',{...a,email:' test@example.org '}),/уже зарегистрирован/)
  await second('login',a)
  const buy={id:1,tier:'VIP',promo:'PULSE'}
  await assert.rejects(main('demoBuy',{...buy,promo:'WRONG'}),/Промокод/)
  await assert.rejects(main('demoBuy',{...buy,tier:'Early Bird'}),/Тариф/)
  assert.equal((await main()).events[0].remaining,2)
  const pass=(await main('demoBuy',buy)).events[0]
  assert.equal(pass.amount,630)
  assert.ok(pass.ticket)
  await assert.rejects(main('demoBuy',buy),/билет уже получен/)
  await assert.rejects(second('like',{id:2}),/изменён в другой вкладке/)
  await second('logout')
  assert.equal((await second('login',a)).events[0].ticket,pass.ticket)
  const mod=await main('demoAdmin')
  assert.equal(mod.events[0].ticket,null)
  await assert.rejects(main('join',{id:2}),/вернитесь к участнику/)
  await assert.rejects(main('leave',{id:1}),/вернитесь к участнику/)
  assert.equal((await main('demo')).events[0].ticket,pass.ticket)
  assert.equal((await main('logout')).events[0].ticket,null)
  await assert.rejects(main('login',{...a,password:'another-password'}),/почту и пароль/)
  assert.equal((await main()).me,null)
  const other=await main('register',b)
  assert.notEqual(other.me.id,first.id)
  assert.equal(other.events[0].ticket,null)
  const another=(await main('demoBuy',buy)).events[0]
  assert.notEqual(another.ticket,pass.ticket)
  const released=(await main('leave',{id:1})).events[0]
  assert.equal(released.ticket,null)
  assert.equal(released.remaining,2)
  assert.equal(released.amount,undefined)
  await main('logout')
  assert.equal((await main('login',a)).events[0].ticket,pass.ticket)
  const results=await Promise.allSettled([main('join',{id:2}),second('join',{id:2})])
  assert.equal(results.filter(r=>r.status==='fulfilled').length,1)
  assert.match(results.find(r=>r.status==='rejected').reason.message,/изменён в другой вкладке/)
  await main('logout')
  const reloaded=await main('login',a)
  assert.equal(reloaded.events[1].remaining,1)
  assert.equal(reloaded.events[1].ticket,results.find(r=>r.status==='fulfilled').value.events[1].ticket)
  // A pre-41 profile had no revision and could have a seat stranded under the demo admin.
  await main('logout')
  await context.pages()[0].evaluate(async id=>{
   const {data}=await browserRecord('profiles','get',id)
   delete data.localRevision
   Object.assign(data.events[2],{joined:true,ticket:'legacy',buyer:101,remaining:1})
   const db=await new Promise(resolve=>{
    const op=indexedDB.open('tusa-local-v18',1)
    op.onsuccess=()=>resolve(op.result)
   })
   await new Promise((resolve,reject)=>{
    const tx=db.transaction('profiles','readwrite')
    tx.oncomplete=resolve
    tx.onabort=()=>reject(tx.error)
    tx.objectStore('profiles').put({id,data})
   })
   db.close()
  },first.id)
  const legacy=await main('login',a)
  assert.equal(legacy.events[2].remaining,2)
  assert.equal(legacy.events[0].ticket,pass.ticket)
  assert.ok((await main('demoBuy',{...buy,id:3})).events[2].ticket)
  console.log('PASS: offline signup, login, account and moderator isolation, paid and free bookings, cancellation, concurrent tabs.')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
