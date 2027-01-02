const { chromium }=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {spawn}=require('node:child_process');
const path=require('node:path');
const os=require('node:os');
const port=process.env.TUSA_TEST_PORT||'8300';
const base='http://127.0.0.1:'+port;
const screenshots=process.env.TUSA_TEST_SCREENSHOTS||fs.mkdtempSync(path.join(os.tmpdir(),'tusa-browser-'));
fs.mkdirSync(screenshots,{recursive:true});
(async()=>{
const server=spawn(process.env.TUSA_PYTHON||'python',['preview.py','--local','--port',port],{cwd:__dirname,stdio:['ignore','pipe','pipe']});
let browser;
try{
 const {host,pin}=await new Promise((resolve,reject)=>{
  let output='';const timer=setTimeout(()=>reject(Error('Local room startup timed out')),20000);
  server.on('error',err=>{clearTimeout(timer);reject(err)});
  server.on('exit',code=>{clearTimeout(timer);reject(Error('Local room stopped: '+code))});
  server.stdout.on('data',data=>{output+=data.toString();const host=output.match(/#host=([^\s]+)/),pin=output.match(/Код для гостей:\s*(\d+)/);if(host&&pin){clearTimeout(timer);resolve({host:host[1],pin:pin[1]})}});
  server.stderr.resume();
 });
 for(let i=0;i<100;i++){try{const r=await fetch(base);if(r.ok)break}catch{};await new Promise(r=>setTimeout(r,100))}
 browser=await chromium.launch({headless:true,...(process.env.TUSA_CHROMIUM_PATH?{executablePath:process.env.TUSA_CHROMIUM_PATH}:{}),...(process.env.TUSA_NO_SANDBOX==='1'?{args:['--no-sandbox']}:{})});
const errors=[];
 const mobile={viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1};
 const admin=await browser.newContext(), org=await browser.newContext({viewport:{width:1280,height:800}}), helper=await browser.newContext(mobile), buyer=await browser.newContext(mobile), second=await browser.newContext(mobile);
 async function post(c,action,data,expected=200){const r=await c.request.post(base+'/api/'+action,{data,headers:{'X-Tusa':'2'}});assert.equal(r.status(),expected,action);return r.json()}
 async function state(c){return (await c.request.get(base+'/api')).json()}
 await post(admin,'enterRoom',{code:host,adult:true});
 for(const [c,name] of [[org,'Организатор'],[helper,'Помощник'],[buyer,'Маша'],[second,'Ёлка']]) await post(c,'enterRoom',{code:pin,adult:true,name});
 await post(org,'roomPlan',{tier:'VIP'});
 await post(org,'create',{title:'Тест входа VIP',city:'Пермь',place:'Секретный адрес',lat:58.012,lng:56.235,date:Date.now()+3600000,cap:4,capacity:4,responsible:true,quiet:true,genre:'Квартирники',description:'Демо без платежей',art:0,private:true,price:200,vip:400});
 const eid=(await state(org)).events.find(e=>e.title==='Тест входа VIP').id;
 await post(admin,'approve',{id:eid,checked:true});
 assert.equal((await state(buyer)).events.find(e=>e.id===eid).place,'Адрес после получения билета');
 await post(org,'helper',{id:eid,target:(await state(helper)).me.id});
 await post(buyer,'join',{id:eid,tier:'VIP'});await post(second,'join',{id:eid,tier:'Standard'});
 const ticket=(await state(buyer)).events.find(e=>e.id===eid).ticket;
 // A paying guest, another organizer, a helper and the moderator cannot check a ticket.
 await post(helper,'roomPlan',{tier:'VIP'});
 for(const context of [buyer,helper,admin]){
  for(const action of ['checkTicket','scan'])await post(context,action,{id:eid,code:ticket},403);
  await post(context,'gates/'+eid,{op:'create',hours:1,label:'Phone'},403);
  assert.equal((await context.request.get(base+'/api/guests/'+eid)).status(),403);
 }
 for(const context of [buyer,helper]){
  const nonOwner=await context.newPage();
  nonOwner.on('pageerror',e=>errors.push(String(e)));
  await nonOwner.goto(base);await nonOwner.locator('#dock [data-do=plans]').click();
  await nonOwner.locator('#page [data-do=detail][data-id="'+eid+'"]').first().click();
  assert.equal(await nonOwner.locator('[data-do=guests],[data-do=scanner],[data-do=gateDevices],[data-do=doorList]').count(),0);
  await nonOwner.close();
 }
 assert.equal((await state(buyer)).events.find(e=>e.id===eid).used,0);
 await org.addInitScript(()=>{
  // Synthetic camera stream; tests stopping a stream, not physical hardware.
  navigator.mediaDevices.getUserMedia=async()=>{
   const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
   const ctx=canvas.getContext('2d');ctx.fillStyle='#eeeeee';ctx.fillRect(0,0,64,64);
   const stream=canvas.captureStream(10);window.__tusaTestTrack=stream.getVideoTracks()[0];
   let on=false;
   window.__tusaTestTrack.getCapabilities=()=>({torch:true});
   window.__tusaTestTrack.getSettings=()=>({torch:on});
   window.__tusaTestTrack.applyConstraints=async options=>{on=options.advanced[0].torch};
   const interval=setInterval(()=>{if(window.__tusaTestTrack.readyState==='ended'){clearInterval(interval);return}ctx.fillRect(0,0,64,64)},100);
   return stream;
  };
 });
 const page=await org.newPage();await page.setViewportSize({width:390,height:844});page.on('pageerror',e=>errors.push(String(e)));
 await page.goto(base);await page.locator('#dock [data-do=account]').click();
 await page.locator('.ownerCheck [data-do=doorList]').waitFor();
 await page.waitForTimeout(300);
 await page.screenshot({path:path.join(screenshots,'creator-35.png')});
 await page.locator('#studio [data-do=compare]').click();
 await page.locator('.reportTotal strong').getByText('0 из 2').waitFor();
 await page.selectOption('#reportRange','past');
 assert.ok(await page.locator('#exportStats').isDisabled());
 await page.selectOption('#reportRange','next');
 const [csv]=await Promise.all([page.waitForEvent('download'),page.locator('#exportStats').click()]);
 const report=fs.readFileSync(await csv.path(),'utf8');
 assert.ok(report.includes('Тест входа VIP')&&!report.includes(ticket)&&!report.includes('Маша'));
 await page.screenshot({path:path.join(screenshots,'compare.png')});
 await page.locator('dialog .close').click();
 await page.locator('.ownerCheck [data-do=doorList]').click();
 await page.locator('#guestMetrics').getByText('2 / 4',{exact:true}).waitFor();
 assert.match(await page.locator('#guestList').innerText(),/Маша/);
 assert.match(await page.locator('#guestList').innerText(),/VIP/);
 await page.locator('#guestSearch').fill('елка');
 assert.match(await page.locator('#guestList').innerText(),/Ёлка/);assert.doesNotMatch(await page.locator('#guestList').innerText(),/Маша/);
 await page.locator('#guestSearch').fill('');
 await page.screenshot({path:path.join(screenshots,'tusa-checkin-mobile.png'),fullPage:true});
 await page.locator('#guestPanel [data-do=refreshGuests]').click();
 await page.locator('#guestMetrics').getByText('2 / 4',{exact:true}).waitFor();
 await page.getByRole('button',{name:'Сканировать билет',exact:true}).click();
 await page.getByRole('button',{name:'Сканировать камерой',exact:true}).click();
 await page.locator('video').waitFor({state:'visible'});
 const torch=page.locator('.torch');
 await torch.click();
 assert.equal(await torch.getAttribute('aria-pressed'),'true');
 assert.equal(await page.evaluate(()=>window.__tusaTestTrack.getSettings().torch),true);
 await torch.click();
 assert.equal(await torch.getAttribute('aria-pressed'),'false');
 await page.locator('[data-do=stopCamera]').click();
 await page.waitForFunction(()=>window.__tusaTestTrack?.readyState==='ended');
 assert.ok(await torch.isHidden());
 assert.equal(await page.locator('video').evaluate(v=>v.srcObject),null);
 await page.getByRole('button',{name:'Сканировать камерой',exact:true}).click();
 await page.locator('video').waitFor({state:'visible'});
 await page.getByRole('button',{name:'К списку гостей'}).click();
 await page.waitForFunction(()=>window.__tusaTestTrack?.readyState==='ended');
 await page.getByRole('button',{name:'Сканировать билет',exact:true}).click();
 await page.locator('input[name=code]').fill(ticket);await page.getByRole('button',{name:'Отметить вход'}).click();
 await page.getByRole('heading',{name:'✓ Вход разрешён'}).waitFor();
 assert.match(await page.locator('.doorSuccess').innerText(),/Маша/);
 await page.getByRole('button',{name:'К списку гостей'}).click();
 await page.locator('#guestMetrics').getByText('Прошли').waitFor();
 await page.getByRole('button',{name:'Прошли',exact:true}).click();
 await page.locator('#guestList').getByText('Вход отмечен').waitFor();
 assert.match(await page.locator('#guestList').innerText(),/Маша/);assert.doesNotMatch(await page.locator('#guestList').innerText(),/Ёлка/);
 await page.screenshot({path:path.join(screenshots,'tusa-checkin-admitted.png'),fullPage:true});
 await page.getByRole('button',{name:'Сканировать билет',exact:true}).click();
 await page.locator('input[name=code]').fill(ticket);await page.getByRole('button',{name:'Отметить вход'}).click();
 await page.locator('dialog .error').getByText('Билет уже использован или недействителен').waitFor();
 await page.getByRole('button',{name:'К списку гостей'}).click();await page.locator('#guestMetrics').getByText('2 / 4',{exact:true}).waitFor();
 await post(org,'unhelper',{id:eid,target:(await state(helper)).me.id});
 assert.equal((await helper.request.get(base+'/api/guests/'+eid)).status(),403);
 await page.close();
 const desk=await org.newPage();desk.on('pageerror',e=>errors.push(String(e)));await desk.setViewportSize({width:1280,height:800});
 await desk.goto(base);
 await desk.locator('nav [data-do=plan]').click();
 await desk.locator('#earned').waitFor();
 const term=(await state(org)).me.until;
 await desk.locator('.planPass [data-do=cancelPlan]').click();
 await desk.locator('#planConfirm [data-do=applyPlan]').click();
 await desk.locator('.planPass [data-do=restorePlan]').waitFor();
 assert.equal((await state(org)).me.planCanceled,true);
 assert.equal((await org.request.get(base+'/api/guests/'+eid)).status(),200);
 await desk.locator('.planPass [data-do=restorePlan]').click();
 await desk.locator('#planConfirm [data-do=applyPlan]').click();
 await desk.locator('.passState.on').waitFor();
 assert.equal((await state(org)).me.until,term);
 console.log('PASS: membership cancellation, guest list access and same-term restoration.');
 await desk.locator('nav [data-do=plans]').click();
 await desk.locator(`#page [data-do=detail][data-id="${eid}"]`).first().click();
 await desk.getByRole('button',{name:'Контроль входа и гости'}).click();
 await desk.locator('#guestMetrics').getByText('2 / 4',{exact:true}).waitFor();
 await desk.screenshot({path:path.join(screenshots,'tusa-checkin-desktop.png'),fullPage:true});
 const msg=await buyer.request.post(base+'/chat/'+eid,{data:{body:'Тестовая ёлка',poll:['Вариант один','Вариант два']},headers:{'X-Tusa':'2'}});assert.equal(msg.status(),200);
 await desk.getByRole('button',{name:'К событию',exact:true}).click();
 await desk.getByRole('button',{name:'Чат события',exact:true}).click();
 await desk.locator('#messages').getByText('Тестовая ёлка').waitFor();
 await desk.locator('#chatForm input[name=body]').fill('Черновик без отправки');
 await desk.locator('#historyBox summary').click();
 await desk.locator('#historyBox input[name=query]').fill('ЕЛКА');
 await desk.getByRole('button',{name:'Искать в истории',exact:true}).click();
 await desk.locator('#historyResults').getByText('Тестовая ёлка').waitFor();
 assert.equal(await desk.locator('#chatForm input[name=body]').inputValue(),'Черновик без отправки');
 await desk.screenshot({path:path.join(screenshots,'tusa-chat-history.png'),fullPage:true});
 await desk.locator('dialog .close').click();
 await desk.locator('nav [data-do=chats]').click();
 await desk.fill('#chatQuery','Пермь');
 await desk.locator('#chatKinds [value=draft]').click();
 await desk.locator('#chatMatches button').first().click();
 assert.equal(await desk.locator('#chatForm input[name=body]').inputValue(),'Черновик без отправки');
 const guestPage=await buyer.newPage();guestPage.on('pageerror',e=>errors.push(String(e)));
 // The browser clock is advanced to demonstrate the UI after the actual event start.
 await guestPage.addInitScript(()=>{const realNow=Date.now.bind(Date);Date.now=()=>realNow()+2*3600000});
 await guestPage.goto(base);
 // First buyer was admitted, so the active QR is not shown for that ticket.
 assert.equal(await guestPage.locator('.nextPass').count(),0);
 const upcomingPage=await second.newPage();upcomingPage.on('pageerror',e=>errors.push(String(e)));
 await upcomingPage.addInitScript(()=>{const realNow=Date.now.bind(Date);Date.now=()=>realNow()+2*3600000});
 await upcomingPage.goto(base);await upcomingPage.locator('.nextPass').getByText('Тест входа VIP').waitFor();
 // Issue and revoke an API key through the UI. Never log the token or a QR.
 await desk.locator('dialog .close').click();
 await desk.locator('header [data-do=account],#account').first().click();
 await desk.locator('.ownerCheck [data-do=doorList]').click();
 await desk.locator('#guestPanel [data-do=gateDevices]').click();
 await desk.locator('#deviceList input[name=label]').fill('Стойка A');
 await desk.locator('#deviceList form [type=submit]').click();
 const secret=await desk.locator('#deviceToken').inputValue();
 assert.ok(/^tusa_[A-Za-z0-9_-]{43}$/.test(secret));
 await desk.locator('#gateSecret [data-do=gateDevices]').click();
 await desk.locator('.deviceLine').getByText('Стойка A').waitFor();
 const api=async(mode,code,expected)=>{
  const response=await fetch(`${base}/api/v1/events/${eid}/tickets/${mode}`,{
   method:'POST',headers:{Authorization:'Bearer '+secret,'Content-Type':'application/json','Idempotency-Key':'canary-device-key-0001'},
   body:JSON.stringify({code})
  });
  const result=await response.json();
  assert.equal(result.status,expected);
  assert.ok(!('guest' in result));
 };
 const secondTicket=(await state(second)).events.find(e=>e.id===eid).ticket;
 await api('check',secondTicket,'valid');
 await upcomingPage.locator('.nextPass [data-do=expandPass]').click();
 assert.equal(await upcomingPage.locator('[data-do=scanner],[data-do=guests],[data-do=doorList]').count(),0);
 const [download]=await Promise.all([upcomingPage.waitForEvent('download'),upcomingPage.locator('[data-do=saveTicket]').click()]);
 const exported=await fs.promises.readFile(await download.path());
 await download.delete();
 await desk.locator('#deviceList [data-do=guests]').click();
 await desk.locator('#guestPanel [data-do=scanner]').click();
 await desk.setViewportSize({width:390,height:844});
 await desk.screenshot({path:path.join(screenshots,'scanner-35.png')});
 await desk.locator('#scanFile').setInputFiles({name:'ticket.png',mimeType:'image/png',buffer:exported});
 await desk.getByRole('heading',{name:'Билет действителен'}).waitFor({timeout:8000});
 await desk.waitForTimeout(300);
 await desk.screenshot({path:path.join(screenshots,'valid-35.png')});
 // The same QR in a synthetic camera stream must reach the same read-only stage.
 await desk.locator('.gateView [data-do=scanner]').click();
 await desk.evaluate(async encoded=>{
  const image=new Image();image.src='data:image/png;base64,'+encoded;await image.decode();
  navigator.mediaDevices.getUserMedia=async()=>{
   const canvas=document.createElement('canvas');canvas.width=960;canvas.height=1500;
   const ctx=canvas.getContext('2d');const stream=canvas.captureStream(10);
   window.__tusaTestTrack=stream.getVideoTracks()[0];
   const loop=setInterval(()=>{
    if(window.__tusaTestTrack.readyState==='ended'){clearInterval(loop);return}
    ctx.drawImage(image,0,0);
   },80);
   return stream;
  };
 },exported.toString('base64'));
 await desk.locator('[data-do=camera]').click();
 await desk.getByRole('heading',{name:'Билет действителен'}).waitFor({timeout:8000});
 await desk.waitForFunction(()=>window.__tusaTestTrack.readyState==='ended');
 assert.equal((await state(second)).events.find(e=>e.id===eid).used,0);
 await desk.getByRole('button',{name:'Отметить вход'}).click();
 await desk.locator('.doorSuccess').getByText('Ёлка').waitFor();
 await api('admit',secondTicket,'used');
 await upcomingPage.bringToFront();
 await upcomingPage.locator('.admittedGuest').waitFor({timeout:18000});
 assert.equal(await upcomingPage.locator('dialog .passQR,dialog [data-do=saveTicket]').count(),0);
 await upcomingPage.screenshot({path:path.join(screenshots,'admitted-guest.png')});
 await upcomingPage.locator('dialog .close').click();
 await upcomingPage.locator('#dock [data-do=plans]').click();
 await upcomingPage.locator('.tripTabs [data-id=past]').click();
 await upcomingPage.locator('.tripCard').getByText('Вход отмечен').waitFor();
 assert.equal(await upcomingPage.locator('[data-do=expandPass]').count(),0);
 console.log('PASS: admitted on another device, guest QR replaced and ticket archived.');
 const extra=await browser.newContext(mobile);
 await post(extra,'enterRoom',{code:pin,adult:true,name:'Тимур'});
 await post(extra,'join',{id:eid,tier:'Standard'});
 const third=(await state(extra)).events.find(e=>e.id===eid).ticket;
 await api('check',third,'valid');
 await api('admit',third,'admitted');
 await api('admit',third,'already_recorded');
 await api('check',third,'used');
 await desk.locator('dialog [data-do=guests]').click();
 await desk.locator('#guestPanel [data-do=gateDevices]').click();
 await desk.locator('.deviceLine').getByText(/проходов 1/).waitFor();
 desk.once('dialog',d=>d.accept());
 await desk.locator('.deviceLine [data-do=revokeScanner]').click();
 await desk.locator('#deviceList input[name=label]').waitFor();
 assert.equal(await desk.locator('.deviceLine').count(),0);
 await api('check',third,'unauthorized');
 // Emulate granted permission and ensure precise coordinates never reach a request.
 await extra.grantPermissions(['geolocation']);await extra.setGeolocation({latitude:58.014271,longitude:56.235137,accuracy:75});
 const localPage=await extra.newPage();localPage.on('pageerror',e=>errors.push(String(e)));
 localPage.on('request',req=>{
  if(!req.url().startsWith(base)||/58\.014271|56\.235137/.test(req.url()+' '+req.postData()))errors.push('Unexpected request on map');
 });
 await localPage.goto(base);
 await localPage.locator('#dock [data-do=map]').click();
 await localPage.locator('.selfMarker').waitFor({state:'attached'});
 await localPage.selectOption('#geoRadius','1');
 await localPage.locator('.geoRadius [data-do=locate]').click();
 assert.equal(await localPage.locator('.mapLine').count(),1);
 assert.equal(await localPage.locator('[data-do=streetMap]').count(),0);
 await localPage.locator(`.mapLine [data-do=attendees][data-id="${eid}"]`).click();
 await localPage.locator('form[data-form=sharePresence] [name=consent]').check();
 await localPage.locator('form[data-form=sharePresence] [type=submit]').click();
 await localPage.locator('.guestsHere').getByText('Тимур · вы').waitFor();
 assert.equal((await post(second,'attendance/'+eid,{op:'list'})).items.length,1);
 await localPage.screenshot({path:path.join(screenshots,'presence-35.png')});
 await localPage.locator('[data-do=stopShare]').click();
 await localPage.getByRole('heading',{name:'Имя скрыто'}).waitFor();
 assert.equal((await post(second,'attendance/'+eid,{op:'list'})).items.length,0);
 await localPage.locator('dialog .close').click();
 await localPage.locator('[data-do=hidePosition]').click();
 await localPage.locator('.cityChoices').waitFor();
 assert.equal(await localPage.locator('.selfMarker').count(),0);
 console.log('PASS: saved PNG decoded, check before admission, external scanner and website share a database, replay and revocation, geolocation stays local, private addresses without tiles, opt-in and withdrawal.');
 const offline=await browser.newPage({viewport:{width:390,height:844}});offline.on('pageerror',e=>errors.push(String(e)));
 // Serve only the self-contained file in managed browsers that restrict file://.
 const single=path.join(__dirname,'TUSA-Neon-v52.html');
 if(process.env.TUSA_TEST_LOCAL_HTTP==='1'){
  await offline.route('http://127.0.0.1:3100/demo',r=>r.fulfill({path:single,contentType:'text/html'}));
  await offline.goto('http://127.0.0.1:3100/demo');
 }else await offline.goto(require('node:url').pathToFileURL(single).href);
 await offline.locator('#page .frame').waitFor();
 assert.ok(await offline.locator('#page .card').count()>0);
 const days=await offline.locator('.posters .card .open').evaluateAll(nodes=>nodes.map(n=>eventBy(+n.dataset.id).date));
 assert.ok(days.length>=2&&days.every((d,i)=>!i||d>=days[i-1]));
 // A standalone session can rehearse admission only for a party it has created.
 await offline.locator('.mobileRail [data-do=layout]').click();
 await offline.locator('.feed').waitFor();
 await offline.locator('.mobileRail [data-do=layout]').click();
 await offline.locator('.mobileRail [data-do=quickNav]').click();
 assert.equal(await offline.locator('.quickMenu [data-do=doorList]').count(),0);
 await offline.locator('dialog .close').click();
 await offline.fill('#query','НетТакогоСобытия');
 await offline.locator('[data-do=resetSearch]').click();
 assert.equal(await offline.inputValue('#query'),'');
 await offline.locator('#dock [data-do=plans]').click();
 await offline.locator('dialog [data-do=register]').click();
 for(const [key,value] of Object.entries({name:'Ира',email:'offline@example.org',password:'demo-tusa-2026',confirmation:'demo-tusa-2026'})){
  await offline.locator('dialog [name='+key+']').fill(value);
 }
 for(const key of ['terms','privacy','adult'])await offline.locator('dialog [name='+key+']').check();
 const submit=()=>offline.locator('dialog [type=submit]').first().click();
 await submit();
 await offline.getByText('Показать демокод',{exact:true}).click();
 await offline.locator('dialog [name=token]').fill(await offline.locator('.mailCode').innerText());
 await submit();
 await offline.locator('dialog').waitFor({state:'hidden'});
 await offline.locator('.tripBlank').waitFor();
 await offline.locator('#dock [data-do=home]').click();
 await offline.locator('.frame .cta').click();
 await offline.locator('dialog [data-do=purchase]').click();await submit();
 await offline.locator('dialog .ticket').waitFor();
 await offline.locator('dialog [data-do=expandPass]').click();
 await offline.locator('.expandedPass').waitFor();
 assert.equal(await offline.locator('[data-do=scanner],[data-do=guests],[data-do=doorList]').count(),0);
 await offline.locator('dialog .close').click();
 await offline.locator('.tripCard[data-group=pass]').waitFor();
 assert.equal(await offline.locator('.tripCard').count(),1);
 await offline.locator('[data-do=passTab][data-id=pass]').click();
 await offline.screenshot({path:path.join(screenshots,'wallet.png')});
 // Simulate overlapping demo times and verify actual calendar options.
 const booking=await offline.evaluate(()=>{
  const e=state.events.find(x=>x.ticket);
  return {id:e.id,title:e.title,date:e.date};
 });
 await offline.evaluate(({date,id})=>{
  const e=state.events.find(x=>x.id!==id&&x.remaining>0);
  details({...e,date:date+3600000});
 },booking);
 await offline.locator('.timingNote').getByText(booking.title,{exact:false}).waitFor();
 await offline.locator('dialog .close').click();
 await offline.evaluate(id=>eventBy(id).date=Date.now()+600000,booking.id);
 await offline.locator('.tripTools [data-do=ics]').click();
 assert.equal(await offline.locator('#alarmTime option').count(),1);
 await offline.locator('dialog .close').click();
 await offline.evaluate(({id,date})=>eventBy(id).date=date,booking);
 await offline.locator('.tripTools [data-do=ics]').click();
 const [ics]=await Promise.all([offline.waitForEvent('download'),offline.locator('dialog [data-do=downloadCalendar]').click()]);
 const exportedCalendar=await fs.promises.readFile(await ics.path(),'utf8');
 assert.ok(exportedCalendar.includes('BEGIN:VALARM')&&!exportedCalendar.includes('DEMO-'));
 await ics.delete();
 await offline.locator('dialog .close').click();
 await offline.locator('.tripTabs [data-id=past]').click();
 await offline.locator('[data-do=allPlans]').click();
 assert.equal(await offline.locator('.tripCard').count(),1);
 await offline.locator('#dock [data-do=account]').click();
 assert.equal(await offline.locator('.ownerCheck').count(),0);
 await offline.locator('nav [data-do=plan]').click();
 await offline.locator('dialog [data-do=subscribe][data-id=VIP]').click();
 assert.equal(await offline.locator('[data-do=doorList]').count(),0);
 await offline.locator('.sampleEntry [data-do=sampleEvent]').click();
 await offline.locator('#guestMetrics').getByText('2 / 10').waitFor();
 // A guest QR can be rehearsed end-to-end entirely within the local owner's sample.
 assert.equal(await desk.locator('[data-do=demoPass],[data-do=saveSample]').count(),0);
 await offline.screenshot({path:path.join(screenshots,'samples-35.png')});
 await offline.getByRole('button',{name:'QR гостя · Алиса'}).click();
 const [example]=await Promise.all([offline.waitForEvent('download'),offline.locator('[data-do=saveSample]').click()]);
 const demoTicket=await fs.promises.readFile(await example.path());await example.delete();
 assert.ok(example.suggestedFilename().startsWith('TUSA-demo-'));
 await offline.waitForTimeout(300);
 await offline.screenshot({path:path.join(screenshots,'sampleQR-35.png')});
 await offline.locator('.samplePass [data-do=scanner]').click();
 await offline.locator('#scanFile').setInputFiles({name:'invalid.png',mimeType:'image/png',buffer:Buffer.from('bad file')});
 await offline.locator('.cameraState').getByText(/открыть фото|прочитать файл/).waitFor();
 await offline.locator('#scanFile').setInputFiles({name:'server.png',mimeType:'image/png',buffer:exported});
 await offline.locator('dialog .error').getByText(/Это не QR/).waitFor();
 await offline.locator('#scanFile').setInputFiles({name:'sample.png',mimeType:'image/png',buffer:demoTicket});
 await offline.locator('.gateValid').getByText('Алиса').waitFor();
 // Test the fallback for browsers without createImageBitmap, and the rear photo input.
 await offline.locator('.gateView [data-do=scanner]').click();
 assert.equal(await offline.locator('#captureQR').getAttribute('capture'),'environment');
 await offline.evaluate(()=>{window.createImageBitmap=undefined});
 await offline.locator('#captureQR').setInputFiles({name:'phone.png',mimeType:'image/png',buffer:demoTicket});
 await offline.locator('.gateValid').getByText('Алиса').waitFor();
 await offline.locator('[data-form=scan] [value=admit]').click();
 await offline.locator('.doorSuccess').waitFor();
 await offline.locator('dialog [data-do=guests]').click();
 await offline.locator('[data-do=demoScan]').first().click();
 await offline.locator('[data-form=scan] [value=admit]').click();
 await offline.locator('.gateBlocked').waitFor();
 await offline.locator('dialog .close').click();
 await offline.locator('.ownerCheck [data-do=doorList]').click();
 assert.match(await offline.locator('#guestMetrics > :nth-child(2)').innerText(),/1/);
 console.log('PASS: standalone HTML, registration and demo code, purchase, buyer wallet without admission, owner demo event, one entry and repeat rejected.');
 console.log('PASS: sample owner QR export, image and phone capture, bad image, mixed-mode QR denied, fallback decoder, torch on/off, explicit stop and chronological feed.');
 assert.equal(errors.length,0,errors.join('\n'));
 console.log('PASS: local room, separate browser contexts, private address, mobile 390×844, name/ё search, admission status, duplicate scan, owner-only controls, buyer and helper denied, synthetic camera stopped on navigation, desktop 1280×800, history search preserving chat draft, current ticket shortcut after start, standalone HTML. No page errors.');
} finally {if(browser)await browser.close();server.kill()}
})().catch(err=>{console.error(err);process.exit(1)});
