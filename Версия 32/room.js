'use strict'
const form=document.querySelector('form')
const fragment=new URLSearchParams(location.hash.slice(1))
const secret=fragment.get('host')
const roomPin=fragment.get('room')
if(secret||roomPin)history.replaceState(null,'',location.pathname)
if(secret){
 document.querySelector('#intro').textContent='Вы входите как ведущий. Покажите гостям QR-код из панели комнаты. Остановите сервер после проверки.'
 for(const el of document.querySelectorAll('#who,#access')){
  el.hidden=true
  el.querySelector('input').disabled=true
 }
}else if(roomPin)form.elements.code.value=roomPin
form.onsubmit=async ev=>{
 ev.preventDefault()
 const button=form.querySelector('button')
 button.disabled=true
 try{
  const response=await fetch('/api/enterRoom',{method:'POST',headers:{'Content-Type':'application/json','X-Tusa':'2'},
   body:JSON.stringify({name:form.elements.nickname.value,code:secret||form.elements.code.value,adult:form.elements.adult.checked})})
  const data=await response.json()
  if(!response.ok)throw Error(data.error||'Вход недоступен')
  location.reload()
 }catch(e){document.querySelector('#error').textContent=e.message;button.disabled=false}
}
