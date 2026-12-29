'use strict'
// No camera frame or selected file leaves the device. Only the decoded pass goes to the API.
function ticketTier(tier){
 return tier==='Free'?'Бесплатный':tier||'Стандарт'
}
function gateBack(id){
 return btn('guests','К списку гостей','wide',id)
}
function scanner(id){
 const e=eventBy(id)
 if(!hosted(e)||e.status!=='approved')return notify('Только создатель события может проверять билеты')
 show(`<section class="gateView">
 <small class="eyebrow">${offline?'Демо · только в браузере':'Контроль входа'}</small>
 <h2>${esc(e.title)}</h2>
 <div class="scanView"><div class="viewTarget">${icon('scan')}<strong>Наведите камеру на QR</strong><small>Проверка без отметки входа</small></div>
 <video muted playsinline hidden></video></div>
 ${btn('camera',icon('scan')+' Сканировать камерой','wide primary',id)}
 <label class="uploadQR">Считать QR с изображения<input id="scanFile" type="file" accept="image/png,image/jpeg,image/webp"></label>
 <form data-form="scan" data-id="${id}">
 <label>Код под QR<input name="code" maxlength="50" required autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="Введите или вставьте код"></label>
 <div class="scanButtons"><button type="submit" value="check">Проверить</button><button type="submit" value="admit">Отметить вход</button></div></form>
 <small class="scanNote">${offline?'Проверяются только вымышленные гости вашего события. Для настоящих билетов подключите сервер.':'«Проверить» не меняет билет. «Отметить вход» погасит его сразу.'}</small>
 ${gateBack(id)}</section>`)
 $('#scanFile').onchange=ev=>scanImage(id,ev.currentTarget)
}
async function scanImage(id,input){
 const file=input.files[0]
 if(!file)return
 stopCamera()
 const video=$('.gateView video')
 if(video)video.hidden=true
 input.value=''
 let bitmap
 try{
  if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>10*1024*1024)throw Error('Выберите PNG, JPG или WebP до 10 МБ')
  bitmap=await createImageBitmap(file)
  const scale=Math.min(1,1800/Math.max(bitmap.width,bitmap.height))
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true})
  canvas.width=Math.max(1,Math.round(bitmap.width*scale))
  canvas.height=Math.max(1,Math.round(bitmap.height*scale))
  ctx.drawImage(bitmap,0,0,canvas.width,canvas.height)
  const result=jsQR(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height)
  if(!result)throw Error('QR не найден. Попробуйте другое фото или введите код.')
  if(input.isConnected&&modal.open)await scan(id,result.data)
 }catch(err){
  if(input.isConnected&&modal.open)error(Error(err.name==='Error'?err.message:'Не удалось открыть фото. Введите код вручную.'))
 }finally{bitmap?.close()}
}
async function scan(id,raw,admit=false){
 const form=content.querySelector('[data-form=scan]')
 if(!form||form.scanning||!modal.open||!hosted(eventBy(id))||+form.dataset.id!==id)return
 stopCamera()
 const video=$('.gateView video')
 if(video)video.hidden=true
 const code=raw.trim().toUpperCase()
 if(!(offline?/^DEMO-[0-9A-F-]{1,40}$/:/^[A-F0-9]{24}$/).test(code)){
  error(Error('Это не QR билета TUSA. Откройте QR-код в «Моих билетах».'))
  return
 }
 const panel=$('.gateView')
 form.scanning=true
 const buttons=panel.querySelectorAll('button,input')
 for(const b of buttons)b.disabled=true
 $('.error').textContent=''
 panel.setAttribute('aria-busy','true')
 try{
  const result=await request(admit?'scan':'checkTicket',{id,code})
  if(result?.status!==(admit?'admitted':'valid'))throw Error('Сервер не подтвердил статус билета')
  if(form.isConnected&&modal.open){
   const info='<p>'+esc(result.guest)+'</p><b>'+esc(ticketTier(result.tier))+'</b><small>'+esc(eventBy(id)?.title)+'</small>'
   if(!admit){
    show('<section class="gateView"><div class="gateValid">'+icon('ticket')+'<h2>Билет действителен</h2>'+info+
     '<small>Вход ещё не отмечен</small></div><form data-form="scan" data-id="'+id+'"><button class="primary" type="submit" value="admit">Отметить вход</button></form>'+
     btn('scanner','Другой билет','wide',id)+gateBack(id)+'</section>')
    $('[data-form=scan]').pendingCode=code
   }else{
    show('<div class="doorSuccess"><h2>✓ Вход разрешён</h2>'+info+'<small>'+date(result.stamp,true)+'</small></div>'+
     btn('scanner','Следующий билет','primary wide',id)+gateBack(id))
   }
  }
  if(admit)try{await load()}catch{notify('Вход отмечен. Не удалось обновить афишу.')}
 }catch(err){
  if(!form.isConnected||!modal.open)return
  if(err.status===409){
   const used=err.result?.status==='used'
   show('<section class="gateView"><div class="gateBlocked"><h2>'+(used?'Повторный вход':'Проход закрыт')+'</h2>'+
    (used&&err.result.stamp?'<p>Первая отметка · '+date(err.result.stamp,true)+'</p>':'')+'</div>'+
    btn('scanner','Следующий билет','primary wide',id)+gateBack(id)+'</section>')
   $('.error').textContent=err.message
  }else if(err.status===403||err.status===401){
   show('<h2>Нет доступа к входу</h2><p>Проверьте аккаунт и роль на событии.</p>'+btn('close','Закрыть','wide'))
  }else if(!err.status&&admit){
   show('<h2>Нет подтверждения</h2><p>Проверьте статус билета до прохода. Сервер мог уже сохранить отметку.</p>'+btn('scanner','Проверить билет','primary wide',id)+gateBack(id))
  }else error(err)
 }finally{
  form.scanning=false
  for(const b of buttons)b.disabled=false
  panel.removeAttribute('aria-busy')
 }
}

async function gateRequest(id,body){
 const res=await fetch('/api/gates/'+id,{method:'POST',headers:{'X-Tusa':'2','Content-Type':'application/json'},body:JSON.stringify(body)})
 const value=await res.json()
 if(!res.ok)throw Error(value.error||'Не удалось получить данные')
 return value
}
async function gateDevices(id,device=null){
 if(offline||!hosted(eventBy(id)))return
 if(device&&!confirm('Отключить этот сканер? Старый ключ перестанет работать.'))return
 show('<div id="deviceList"><h2>Внешние сканеры</h2><p>Проверяем доступ…</p></div>')
 const el=$('#deviceList')
 try{
  const data=await gateRequest(id,device?{op:'revoke',device}:{op:'list'})
  if(!el.isConnected||!modal.open)return
  el.innerHTML='<small class="eyebrow">API · '+esc(eventBy(id).title)+'</small><h2>Внешние сканеры</h2>'+
   '<p>Подключайте только доверенные устройства. Одно устройство — один ключ. Доступ ограничен проверкой и погашением билетов этого события.</p>'+
   data.devices.map(d=>'<article class="deviceLine"><div><b>'+esc(d.label)+'</b><small>До '+date(d.expires)+' · проходов '+d.admitted+'</small></div>'+
    btn('revokeScanner','Отключить','',id).replace('<button','<button data-device="'+d.id+'"')+'</article>').join('')+
   (data.open?'<form data-form="issueScanner" data-id="'+id+'">'+input('Название устройства','label','',40)+
   '<label>Срок действия<select name="hours"><option value="1">1 час</option><option value="4" selected>4 часа</option><option value="8">8 часов</option><option value="12">12 часов</option></select></label>'+
   (state.room?'<small>Ключ этой комнаты предназначен только для локального теста.</small>':passwordInput())+
   submit('Создать ключ')+'</form>':'<p>Ключи можно создать за сутки до начала и до закрытия входа.</p>')+
   gateBack(id)
 }catch(err){if(el.isConnected&&modal.open)error(err)}
}
async function issueScanner(form,data){
 if(form.pending)return
 form.pending=true
 const id=+form.dataset.id
 try{
  const grant=await gateRequest(id,{...data,op:'create',hours:+data.hours})
  if(!form.isConnected||!modal.open)return
  const path=location.origin+'/api/v1/events/'+id+'/tickets/'
  show('<section id="gateSecret"><h2>Сканер подключён</h2><p>'+esc(data.label)+' · до '+date(grant.expires,true)+'</p>'+
    '<label>Ключ · показываем один раз<input readonly autocomplete="off" type="password" id="deviceToken"></label>'+
    btn('copyScanner','Копировать ключ','wide primary')+
    '<p>Отправляйте POST с заголовком Authorization: Bearer и ключом. Никогда не передавайте ключ в ссылке.</p>'+
    '<label>Проверка<input readonly value="'+esc(path)+'check"></label><label>Отметка входа<input readonly value="'+esc(path)+'admit"></label>'+
    '<p>Тело JSON — {"code":"код из QR"}. Для входа нужен уникальный заголовок Idempotency-Key. Пропускайте гостя только при статусе admitted. Подробности в SCANNER.md в архиве.</p>'+
    btn('gateDevices','Готово','wide',id)+'</section>')
  $('#deviceToken').value=grant.token
 }catch(err){if(form.isConnected&&modal.open)error(err)}
 finally{form.pending=false}
}
async function copyScanner(button){
 const token=$('#deviceToken')
 try{await navigator.clipboard.writeText(token.value);button.textContent='Ключ скопирован'}
 catch{token.type='text';token.select();button.textContent='Скопируйте выделенный ключ'}
}
function demoGuestTools(e){
 const guests=e.demoGuests||[]
 return '<div class="sampleTickets"><small>Демо организатора · только вымышленные билеты. Для билетов с других устройств нужен сервер.</small>'+
 guests.map((g,i)=>btn('demoScan',icon('ticket')+' Взять код · '+esc(g.name)+' · '+(g.used?'прошёл':'ждёт'),'wide',e.id).replace('<button','<button data-guest="'+i+'"')).join('')+
 (e.remaining>0&&guests.length<5?btn('demoGuest','＋ Добавить демогостя','wide',e.id):'')+'</div>'
}
function staffEvents(){
 return !me?[]:state.events.filter(e=>hosted(e)&&e.status==='approved'&&e.date+86400000>Date.now())
}
function doorList(){
 const events=staffEvents()
 if(!events.length)return notify('Нет своих событий для контроля входа')
 if(events.length===1)return guests(events[0].id)
 show('<h2>Контроль входа</h2>'+events.map(e=>btn('guests',artwork(e)+'<span>'+esc(e.title)+'<small>'+date(e.date)+' · '+(offline?'Репетиция':canScan(e)?'Вход открыт':'По расписанию')+'</small></span>'+icon('right'),'wide chatLine',e.id)).join(''))
}
