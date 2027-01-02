"""Run with Playwright and the server dependencies installed. No network or live payments."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import test_settlement53
from urllib.parse import urlsplit
t=test_settlement53.Settlement()
t.setUp()
try:
 t.setup_sale()
 from unittest.mock import patch
 client=t.guest
 with patch("server.now",return_value=t.end+90000000),sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('TUSA_CHROMIUM_PATH'),
                      args=['--no-sandbox'] if os.environ.get('TUSA_NO_SANDBOX')=='1' else [])
  p=b.new_page(viewport=dict(width=390,height=844),locale='ru-RU',service_workers='block')
  p.set_default_timeout(12000)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  def route(r):
   req=r.request
   url=urlsplit(req.url)
   if url.hostname!='example.org':
    return r.abort()
   res=client.open(url.path,method=req.method,data=req.post_data_buffer,headers={'Content-Type':'application/json','X-Tusa':req.headers.get('x-tusa','')})
   r.fulfill(status=res.status_code,body=res.get_data(),content_type=res.content_type)
   res.close()
  p.route('**/*',route);p.goto('https://example.org/')
  c=p.click;w=p.wait_for_selector
  c('#dock [data-do=plans]');c('.surveyInvite [data-do=survey]')
  if os.environ.get('TUSA_TEST_SCREENSHOTS'):
   dest=Path(os.environ['TUSA_TEST_SCREENSHOTS'])
   dest.mkdir(parents=True,exist_ok=True)
   p.wait_for_timeout(380)
   p.screenshot(path=str(dest/'53-survey.jpg'))
  c('dialog [value=issue]');p.fill('dialog textarea','Проверка формы')
  c('dialog [value=ok]');c('dialog [type=submit]')
  p.get_by_text('Спасибо за ответ',exact=True).wait_for()
  assert t.summary()['events'][0]['positive']==1
  client=t.admin;p.reload();p.set_viewport_size(dict(width=1260,height=1000))
  c('nav [data-do=admin]');c('.releaseDesk summary');c('[data-do=releaseFunds]')
  p.check('dialog [name=checked]');p.fill('dialog [name=note]','Сверены входы и отзыв');c('dialog [type=submit]')
  w('dialog',state='hidden')
  assert t.summary()['balance']==48221
  client=t.user;p.reload();c('nav [data-do=plan]');w('#earned')
  p.on('dialog',lambda msg:msg.accept())
  c('[data-do=payoutRequest]');w('.ledgerLine')
  client=t.admin;p.reload();c('nav [data-do=admin]');p.locator('summary').filter(has_text='Выплаты · в работе').click()
  c('[data-do=payoutClaim]');p.check('dialog [name=recipientChecked]');c('dialog [type=submit]');w('dialog',state='hidden')
  assert t.summary()['history'][0]['status']=='processing'
  t.post(t.guest,'report',dict(id=1,reason='Спор после одобрения'))
  p.reload()
  c('nav [data-do=admin]')
  p.locator('summary').filter(has_text='Выплаты · в работе').click()
  w('.paymentWarning')
  assert not p.locator('[data-do=payoutSent]').count()
  assert not errors,errors
  print('PASS survey, review, payout request and operator verification')
  b.close()
finally:t.doCleanups()
