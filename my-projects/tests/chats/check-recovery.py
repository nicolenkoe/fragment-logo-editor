from pathlib import Path
import http.server,functools,threading,json,hashlib,subprocess,re
from playwright.sync_api import sync_playwright
root=Path('/workspace/hub/my-projects');legacy=json.loads((root/'releases.json').read_text());recovery=json.loads((root/'releases-recovery.json').read_text());assert legacy['packageName']=='com.nicolenkoe.hub' and legacy['releases'][0]['versionName']=='1.20';entry=recovery['releases'][0];apk=root/'my-projects-recovery-1.21.apk';assert apk.stat().st_size==entry['sizeBytes'];assert hashlib.sha256(apk.read_bytes()).hexdigest()==entry['sha256'];bt=Path('/workspace/build-tools/android-15');badging=subprocess.check_output([str(bt/'aapt2'),'dump','badging',str(apk)],text=True);assert "name='com.nicolenkoe.hub.recovery'" in badging and "versionName='1.21'" in badging;assert "launchable-activity: name='com.nicolenkoe.hub.MainActivity'" in badging
cert=subprocess.check_output(['java','-jar',str(bt/'lib/apksigner.jar'),'verify','--print-certs',str(apk)],text=True);assert recovery['signingCertificateSha256'] in cert;manifest=subprocess.check_output([str(bt/'aapt2'),'dump','xmltree',str(apk),'--file','AndroidManifest.xml'],text=True);assert 'com.nicolenkoe.hub.recovery.updates' in manifest and 'myprojects-recovery' in manifest;assert 'com.nicolenkoe.hub.updates' not in manifest
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port);errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**',lambda r:r.abort());page.goto(base+'/recovery.html?app=1');page.wait_for_selector('#personal-chats');assert page.locator('.card').count()==6;assert 'V1.21' in page.locator('[data-project=my-projects] h2').inner_text();assert page.locator('[data-project=my-projects] .apk').get_attribute('href').endswith('my-projects-recovery-1.21.apk');assert page.evaluate("BuildCatalog.sources['my-projects']").endswith('releases-recovery.json');assert page.evaluate('buildCacheKey')=='hub-builds-recovery'
 handler=page.locator('.launch').first.evaluate('(el)=>el.onclick.toString()');assert 'com.nicolenkoe.hub.recovery' in handler and 'myprojects-recovery' in handler
 for width in [320,390,768]:
  page.set_viewport_size({'width':width,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.goto(base+'/recovery.html?download=1');page.wait_for_selector('.release');assert page.locator('.recovery-info').is_visible();assert page.locator('#release-list a[download]').get_attribute('href').endswith('my-projects-recovery-1.21.apk')
 page.goto(base+'/owner.html?app=1');page.wait_for_selector('.card');assert page.evaluate('buildCacheKey')=='hub-builds';assert page.evaluate("BuildCatalog.sources['my-projects']").endswith('/releases.json');assert 'V1.20' in page.locator('[data-project=my-projects] h2').inner_text()
 page.goto(base+'/');assert page.locator('article').count()==5;assert page.locator('#personal-chats').count()==0
 assert not errors,errors;b.close()
server.shutdown();print('PASS recovery package/signature/version, unique provider and deep link, separate release feed/cache, web downloads, owner legacy and public showcase preserved')
