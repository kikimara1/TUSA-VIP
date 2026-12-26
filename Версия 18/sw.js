self.addEventListener('fetch',e=>{
 if(e.request.mode==='navigate')e.respondWith(fetch(e.request).catch(()=>new Response('<meta charset="utf-8"><h1>TUSA VIP</h1>Проверьте интернет и обновите страницу.',{headers:{'Content-Type':'text/html'}})))
})
