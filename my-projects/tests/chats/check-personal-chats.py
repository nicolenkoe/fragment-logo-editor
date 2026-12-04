from pathlib import Path
import http.server,functools,threading,json
from playwright.sync_api import sync_playwright
root=Path('/workspace/hub/my-projects')
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port);errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);context=b.new_context(viewport={'width':390,'height':844},permissions=['clipboard-read','clipboard-write']);page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**',lambda r:r.abort());page.goto(base+'/owner.html?app=1');section=page.locator('#personal-chats');assert section.locator('.chat-row').count()==1
 section.locator('.chat-open').first.click();dialog=page.locator('dialog');assert dialog.get_by_role('textbox',name='Название чата').is_disabled();dialog.get_by_role('textbox',name='Ссылка чата').fill('https://chatgpt.com/local/00000000-0000-0000-0000-000000000001');dialog.get_by_role('button',name='Сохранить',exact=True).click();assert page.locator('dialog').count()==0
 general={'id':'general','title':'Импорт не меняет закреплённое имя','url':'https://chatgpt.com/local/00000000-0000-0000-0000-000000000001'}
 model={'schemaVersion':1,'sortByUsage':False,'chats':[general]+[{'id':'test'+str(i),'title':'Тест '+str(i),'url':'https://chatgpt.com/c/00000000-0000-0000-0000-'+str(i+1).zfill(12)} for i in range(1,10)]}
 section.get_by_role('button',name='Изменить',exact=True).first.click();page.get_by_role('button',name='Вставить список',exact=True).click();page.get_by_role('textbox',name='Список JSON').fill(json.dumps(model,ensure_ascii=False));page.get_by_role('button',name='Импортировать',exact=True).click();assert section.locator('.chat-row').count()==10;assert section.locator('.chat-open').first.inner_text()=='Общие вопросы'
 section.get_by_role('button',name='Изменить',exact=True).first.click();assert page.get_by_role('button',name='Добавить чат',exact=True).is_disabled();page.get_by_role('checkbox',name='Сначала частые').check();page.locator('dialog').get_by_role('button',name='Закрыть',exact=True).click()
 page.evaluate('()=>{window.chatOpens=[];window.open=(url)=>{window.chatOpens.push(url);return null};}')
 section.locator('[data-chat=test9] .chat-open').click();assert page.evaluate('chatOpens.length')==1;assert section.locator('.chat-row').nth(0).get_attribute('data-chat')=='general';assert section.locator('.chat-row').nth(1).get_attribute('data-chat')=='test9'
 page.reload();section=page.locator('#personal-chats');assert section.locator('.chat-row').nth(1).get_attribute('data-chat')=='test9'
 section.get_by_role('button',name='Изменить',exact=True).first.click();page.get_by_role('checkbox',name='Сначала частые').uncheck();page.locator('dialog').get_by_role('button',name='Закрыть',exact=True).click();assert section.locator('.chat-row').nth(1).get_attribute('data-chat')=='test1'
 section.get_by_role('button',name='Изменить',exact=True).first.click();page.get_by_role('button',name='Копировать список',exact=True).click();copied=json.loads(page.evaluate('navigator.clipboard.readText()'));assert len(copied['chats'])==10;assert copied['chats'][0]['title']=='Общие вопросы';page.get_by_role('button',name='Вставить список',exact=True).click();bad=json.loads(json.dumps(model));bad['chats'][1]['url']='javascript:alert(1)';page.get_by_role('textbox',name='Список JSON').fill(json.dumps(bad));page.get_by_role('button',name='Импортировать',exact=True).click();assert page.locator('[role=alert]').inner_text();assert len(json.loads(page.evaluate("localStorage.getItem('hub-personal-chats-v1')"))['chats'])==10;page.locator('dialog').get_by_role('button',name='Закрыть',exact=True).click()
 for width in [320,360,390,768]:
  page.set_viewport_size({'width':width,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.evaluate("localStorage.removeItem('hub-personal-chats-v1')");page.reload();page.set_viewport_size({'width':390,'height':844});page.evaluate("document.getElementById('notice').textContent=''");page.screenshot(path='/workspace/build-check/personal-chats-preview.png',full_page=True);page.locator('#personal-chats').screenshot(path='/workspace/build-check/personal-chats-detail.png')
 page.goto(base+'/');assert page.locator('#personal-chats').count()==0;assert page.locator('script[src*=personal-chats]').count()==0;assert page.locator('article').count()==5
 assert not errors,errors;b.close()
server.shutdown();print('PASS: fixed General, edit/add/import/export, max10, pin and popularity, manual order preserved, persistence, invalid URL rejection, responsive widths, public showcase unchanged')
