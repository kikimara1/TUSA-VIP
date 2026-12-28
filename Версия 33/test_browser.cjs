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
 await post(org,'create',{title:'Тест входа VIP',city:'Пермь',place:'Секретный адрес',date:Date.now()+3600000,cap:4,capacity:4,responsible:true,quiet:true,genre:'Квартирники',description:'Демо без платежей',art:0,private:true,price:200,vip:400});
 const eid=(await state(org)).events.find(e=>e.title==='Тест входа VIP').id;
 await post(admin,'approve',{id:eid,checked:true});
 assert.equal((await state(buyer)).events.find(e=>e.id===eid).place,'Адрес после получения билета');
 await post(org,'helper',{id:eid,target:(await state(helper)).me.id});
 await post(buyer,'join',{id:eid,tier:'VIP'});await post(second,'join',{id:eid,tier:'Standard'});
 const ticket=(await state(buyer)).events.find(e=>e.id===eid).ticket;
 await helper.addInitScript(()=>{
  // Synthetic camera stream; tests stopping a stream, not physical hardware.
  navigator.mediaDevices.getUserMedia=async()=>{
   const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
   const ctx=canvas.getContext('2d');ctx.fillStyle='#eeeeee';ctx.fillRect(0,0,64,64);
   const stream=canvas.captureStream(10);window.__tusaTestTrack=stream.getVideoTracks()[0];
   const interval=setInterval(()=>{if(window.__tusaTestTrack.readyState==='ended'){clearInterval(interval);return}ctx.fillRect(0,0,64,64)},100);
   return stream;
  };
 });
 const page=await helper.newPage();page.on('pageerror',e=>errors.push(String(e)));
 await page.goto(base);await page.locator('#dock [data-do=plans]').click();
 await page.locator(`#page [data-do=detail][data-id="${eid}"]`).first().click();
 await page.getByRole('button',{name:'Контроль входа и гости'}).click();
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
 await page.getByRole('heading',{name:'Доступ к списку закрыт'}).waitFor({timeout:15000});
 assert.equal(await page.locator('#guestList').count(),0);
 const desk=await org.newPage();desk.on('pageerror',e=>errors.push(String(e)));await desk.setViewportSize({width:1280,height:800});
 await desk.goto(base);await desk.locator('nav [data-do=plans]').click();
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
 const guestPage=await buyer.newPage();guestPage.on('pageerror',e=>errors.push(String(e)));
 // The browser clock is advanced to demonstrate the UI after the actual event start.
 await guestPage.addInitScript(()=>{const realNow=Date.now.bind(Date);Date.now=()=>realNow()+2*3600000});
 await guestPage.goto(base);
 // First buyer was admitted, so the active QR is not shown for that ticket.
 assert.equal(await guestPage.locator('.nextPass').count(),0);
 const upcomingPage=await second.newPage();upcomingPage.on('pageerror',e=>errors.push(String(e)));
 await upcomingPage.addInitScript(()=>{const realNow=Date.now.bind(Date);Date.now=()=>realNow()+2*3600000});
 await upcomingPage.goto(base);await upcomingPage.locator('.nextPass').getByText('Тест входа VIP').waitFor();
 const offline=await browser.newPage({viewport:{width:390,height:844}});offline.on('pageerror',e=>errors.push(String(e)));
 await offline.goto(require('node:url').pathToFileURL(path.join(__dirname,'TUSA-Neon-v32-local.html')).href);
 await offline.locator('#page .frame').waitFor();
 assert.ok(await offline.locator('#page .card').count()>0);
 assert.equal(errors.length,0,errors.join('\n'));
 console.log('PASS: local room, separate browser contexts, private address, mobile 390×844, name/ё search, admission status, duplicate scan, automatic role revocation, synthetic camera stopped on navigation, desktop 1280×800, history search preserving chat draft, current ticket shortcut after start, standalone HTML. No page errors.');
} finally {if(browser)await browser.close();server.kill()}
})().catch(err=>{console.error(err);process.exit(1)});
