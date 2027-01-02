"""Mobile scenarios in an isolated browser. Requires Python Playwright and Chromium."""
import os
from playwright.sync_api import sync_playwright
from pathlib import Path
shots=os.environ.get('TUSA_TEST_SCREENSHOTS')
if shots:
 Path(shots).mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('TUSA_CHROMIUM_PATH'),
                      args=['--no-sandbox'] if os.environ.get('TUSA_NO_SANDBOX')=='1' else [])
 p=b.new_page(viewport=dict(width=390,height=844),locale='ru-RU')
 errors=[]
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.set_default_timeout(10000)
 p.route('**/*',lambda r:r.abort())
 p.route('http://127.0.0.1:3000/',lambda r:r.fulfill(content_type='text/html',body=Path('TUSA-Neon-v60.html').read_text()))
 p.goto('http://127.0.0.1:3000/')
 def fill(k,v):p.fill('dialog [name='+k+']',v)
 def submit():p.click('dialog [type=submit]')
 def creds(password='test-for-ui-2026'):
  fill('email','test@example.org');fill('password',password)
 def fit():
  assert p.evaluate("document.documentElement.scrollWidth===innerWidth && document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth")
 try:
  p.wait_for_selector('.frame')
  p.click('#account');p.click('dialog [data-do=register]')
  fill('name','Алиса');creds();fill('confirmation','test-for-ui-2026')
  for k in ['terms','privacy','adult']:p.check('dialog [name='+k+']')
  submit();p.get_by_text('Показать демокод',exact=True).click();fill('token',p.inner_text('.mailCode'));submit()
  p.wait_for_selector('dialog',state='hidden')

  c=p.click;w=p.wait_for_selector
  def act(a,loc='dialog'):
   c(loc+' [data-do="'+a+'"]')
  def shot(name):
   p.wait_for_timeout(370);fit()
   if shots:p.screenshot(path=str(Path(shots)/('60-'+name+'.jpg')))
   print(name,flush=True)
  def top():
   p.evaluate("window.scrollTo(0,0);document.querySelector('dialog').scrollTop=0")
  def close():c('dialog .close')
  def detail():act('home','#dock');c('.frame .cta')
  act('home','#dock');w('.frame');p.wait_for_timeout(3300);shot('home')
  act('account','#dock');act('edit','.profile')
  p.select_option('dialog [name=frame]','gold')
  p.locator('.tastePicker button').first.click()
  w('#lookPreview[data-frame=gold]');top();shot('edit');submit()
  w('.profile[data-frame=gold]');w('.milestones');p.wait_for_timeout(3300);top();shot('profile')
  act('privacyCenter','.profile')
  act('personalize');close()
  detail();act('hostPage');w('#creatorPage');act('watchHost')
  p.wait_for_timeout(350);top();shot('creator')
  for i in [1,2]:c('#creatorPage [data-tab="'+str(i)+'"]')
  close()
  c('[data-do=mode][data-id=mine]');p.locator('[data-do=explain]').first.click()
  w('.matchReasons');shot('reco');act('skipShow');c('[data-do=restoreShows]')
  detail();act('report');fill('reason','В описании указаны разные часы начала');submit()
  w('dialog',state='hidden');detail();act('purchase');submit()
  w('.ticket');act('chat')
  def say(t):
   p.fill('#chatForm [name=body]',t);c('#chatForm button.primary')
  say('Во сколько собираемся?');p.locator('[data-do=reply]').last.click()
  say('Встречаемся у входа в 19:30');act('jumpPin');w('.msg.flashQuote')
  c('#chatForm details summary');p.set_input_files('#chatForm input[type=file]','assets/icon192.png');w('#chatPreview img')
  act('removePicture');w('#chatPreview',state='hidden');c('#chatForm details summary');act('photosOnly');act('photosOnly');shot('chat')
  c('#chatForm details summary')
  p.set_input_files('#chatForm input[type=file]','assets/icon192.png');w('#chatPreview img')
  say('Фото');act('photosOnly');act('zoomChat');w('.chatImage.zoomed')
  assert p.locator('.msg:visible').count()==1
  act('chatBottom')
  assert p.locator('.msg:visible').count()==3
  close();act('account','#dock')
  p.set_viewport_size(dict(width=1200,height=920))
  act('plan','nav');c('dialog [data-do=subscribe][data-id=VIP]')
  act('sampleEvent','.sampleEntry');w('#guestMetrics')
  p.locator('[data-do=demoScan]').first.click()
  c('[data-form=scan] [value=admit]');w('.doorSuccess');close()
  p.set_viewport_size(dict(width=390,height=844))
  act('performance','#studio');act('trends');w('.curveBars')
  for days in ['7','30','14']:
   p.select_option('#windowSize',days)
   assert p.locator('.curveBars button').count()==int(days)
  p.select_option('#indicator','visits')
  assert p.inner_text('.reportTotal strong')=='1'
  shot('stats');close()
  act('finance','.profile');w('#earned')
  def earned():
   return ''.join(p.inner_text('#earned').split())
  assert earned()=='1330₽',earned()
  p.select_option('#partyRate','6')
  p.fill('#partyCost','1000')
  assert '27480₽' in ''.join(p.inner_text('#projection').split())
  p.select_option('#partyRate','4')
  p.fill('#partyCost','0')
  p.fill('#taxDesk input[name=cost]','100')
  assert ''.join(p.inner_text('#taxDesk strong').split())=='1174₽'
  p.fill('#taxDesk input[name=outside]','2400000')
  assert p.locator('#taxDesk .over').count()==1
  p.fill('#taxDesk input[name=outside]','0')
  w('#toast',state='hidden')
  act('previewSurvey','#settlements')
  c('dialog [value=issue]');p.fill('dialog textarea','Проверка формы')
  submit();w('dialog h2');assert 'Пример ответа' in p.inner_text('dialog')
  close()
  for width in (320,390,768,1280):
   p.set_viewport_size(dict(width=width,height=920))
   top();shot('wallet'+str(width))
  p.set_viewport_size(dict(width=390,height=844))
  act('cancelPlan','.planPass');act('close','#planConfirm')
  w('.passState.on')
  act('cancelPlan','.planPass');shot('confirmation');act('applyPlan','#planConfirm')
  w('.planPass [data-do=restorePlan]')
  assert earned()=='1330₽'
  act('account','#dock');act('logout','.profileTop');creds();submit()
  w('.profile');act('plan','nav');w('.planPass [data-do=restorePlan]')
  assert earned()=='1330₽'
  act('restorePlan','.planPass');act('applyPlan','#planConfirm');w('.passState.on')
  act('account','#dock')
  act('npdForm','.hostVerify');w('.npdIntro');fit();shot('npd')
  assert not p.locator('dialog input[name=inn]').is_visible()
  submit();w('dialog .npdStatus');assert 'ФНС не запрашивалась' in p.inner_text('dialog .npdStatus')
  close()
  act('demoAdmin','.profile');act('casesDesk','.adminLaunch')
  w('#casesList article');shot('cases');act('caseDecision')
  act('reopen');w('#casesList [data-do=caseDecision]')
  assert not errors,errors
  print('PASS')
 finally:
  b.close()
