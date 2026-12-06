"""Real cached legacy apps -> redirect-only gateways -> current Apps, using dummy data only.
Requires public source snapshots at /tmp/apps-legacy-source-<repo>; blocks all external APIs.
"""
import json,os,re,shutil,tempfile,threading,time
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright,expect,Error
ROOT=Path(__file__).resolve().parents[1];sites=json.loads((ROOT/'legacy-sites.json').read_text())['sites'];engine=os.environ.get('OSH_TEST_BROWSER','chromium');sites=[s for s in sites if not os.environ.get('LEGACY_TEST_APP') or s['slug']==os.environ['LEGACY_TEST_APP']]
PROOF_JS='''async(slug)=>{localStorage.setItem('migration-proof-'+slug,'dummy-local');sessionStorage.setItem('migration-proof-'+slug,'dummy-session');await new Promise((resolve,reject)=>{const r=indexedDB.open('migration-proof-'+slug,1);r.onupgradeneeded=()=>r.result.createObjectStore('records');r.onerror=()=>reject(r.error);r.onsuccess=()=>{const db=r.result,tx=db.transaction('records','readwrite');tx.objectStore('records').put({id:'dummy',amount:123},'dummy');tx.oncomplete=()=>{db.close();resolve()}}});await caches.open('unrelated-app-proof')}'''
CHECK_JS='''async(slug)=>{if(localStorage.getItem('migration-proof-'+slug)!=='dummy-local'||sessionStorage.getItem('migration-proof-'+slug)!=='dummy-session')return false;const value=await new Promise((resolve,reject)=>{const r=indexedDB.open('migration-proof-'+slug,1);r.onerror=()=>reject(r.error);r.onsuccess=()=>{const db=r.result,q=db.transaction('records').objectStore('records').get('dummy');q.onsuccess=()=>{db.close();resolve(q.result)}}});return value?.amount===123&&(await caches.keys()).includes('unrelated-app-proof')}'''
RETIRED_JS='''()=>new Promise(resolve=>{const sw=navigator.serviceWorker.controller;if(!sw)return resolve(false);const channel=new MessageChannel(),timer=setTimeout(()=>resolve(false),300);channel.port1.onmessage=e=>{clearTimeout(timer);resolve(e.data.retired===true)};sw.postMessage({type:'GET_VERSION'},[channel.port2])})'''
with tempfile.TemporaryDirectory(prefix='apps-legacy-browser-') as tmp,sync_playwright() as pw:
 root=Path(tmp);shutil.copytree(ROOT/'.site',root/'Apps')
 for site in sites:
  src=Path('/tmp/apps-legacy-source-'+site['repo']);assert src.is_dir(),src
  shutil.copytree(src,root/site['repo'],ignore=shutil.ignore_patterns('.git','node_modules','.venv','test-results','__pycache__'))
 # Render the old Italy Jekyll build marker into synthetic fixture content.
 if (root/'Italy').exists():(root/'Italy/version.txt').write_text('1'*40)
 for f in (root/'Italy').rglob('*.html'):f.write_text(f.read_text().replace('{{ site.github.build_revision }}','1'*40))
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
 handler=partial(Handler,directory=str(root));server=ThreadingHTTPServer(('127.0.0.1',0),handler);port=server.server_port
 def serve():threading.Thread(target=server.serve_forever,daemon=True).start()
 serve();base='http://127.0.0.1:'+str(port);browser=getattr(pw,engine).launch()
 for site in sites:
  slug,repo=site['slug'],site['repo'];old=base+'/'+repo+'/';target=base+'/Apps/'+slug+'/'
  context=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce')
  context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
  if slug=='homestock':context.add_init_script("localStorage.setItem('homestock.profileChosen','1')")
  if slug=='italy-trip':context.add_init_script("localStorage.setItem('italy-site-build-version','"+('1'*40)+"')")
  if slug=='italy-trip':
   # Prime the ACTUAL old worker outside its scope. Its historical activate
   # handler navigates every client and can deadlock a first in-scope install.
   # A previously installed phone shortcut already has an activated worker.
   primer=context.new_page();primer.goto(base+'/Apps/',wait_until='domcontentloaded')
   try:primer.evaluate('async()=>{await navigator.serviceWorker.register("/Italy/sw.js",{scope:"/Italy/",updateViaCache:"none"})}')
   except Error as error:
    if 'Execution context was destroyed' not in str(error):raise
   primer.wait_for_function('async()=>((await navigator.serviceWorker.getRegistration("/Italy/"))?.active?.state)==="activated"')
   primer.close()

  page=context.new_page();page.goto(old+('?currency=ILS#loan' if slug=='mmp' else ''),wait_until='domcontentloaded' if slug=='italy-trip' else 'networkidle')
  if slug=='italy-trip':page.wait_for_function('()=>typeof checkForSiteUpdate==="function"')
  if slug=='osh':
   page.locator('[name=displayName]').fill('Redirect dummy');page.locator('[name=pin]').fill('2468');page.get_by_role('button',name='כניסה',exact=True).click();expect(page.locator('.shell')).to_be_visible();page.locator('[data-view=expenses]').click();page.locator('.header-actions [data-action=new-transaction]').click();page.locator('dialog [name=name]').fill('KSP');page.locator('dialog [name=amount]').fill('42');page.locator('dialog button[type=submit]').click();expect(page.locator('dialog')).not_to_be_visible();expect(page.locator('.summary strong')).to_contain_text('42')
  elif slug=='homestock':
   page.wait_for_function('()=>Boolean(window.PantryDB&&window.CurrentUser?.get()&&PantryDB.currentUser()===CurrentUser.get().id)')
   hs_before=page.evaluate('''async()=>{const item=await PantryDB.create({name:'Synthetic migration item',quantity:2,categoryId:'other',unit:'unit',location:'pantry'});await PantryDB.putImage({hash:'dummy-photo',full:'data:image/png;base64,ZHVtbXk=',thumb:'data:image/png;base64,ZHVtbXk='});await PantryDB.putShopping({id:'dummy-shopping',name:'Synthetic shopping',quantity:1});return {user:CurrentUser.get().id,item:await PantryDB.getItem(item.id),images:await PantryDB.getAllImages(),shopping:await PantryDB.getAllShopping()}}''')
  elif slug=='mmp':
   expect(page.locator('#calculator')).to_be_visible();page.locator('#calculator [name=amount]').fill('23456');page.locator('#calculator [name=amount]').dispatch_event('change')
   page.evaluate("localStorage.setItem('monpeak-saved',JSON.stringify([{id:123,tool:'loan',name:'Synthetic saved scenario',date:'2099-01-01',data:{amount:12345,years:3,rate:8,method:'spitzer'}}]))")
  # Ensure there is a real old-scope worker before retiring that cached app.
  page.evaluate("async(path)=>{await navigator.serviceWorker.register(path+'sw.js',{scope:path,updateViaCache:'none'});await navigator.serviceWorker.ready}",'/' +repo+'/')
  page.wait_for_function('(repo)=>navigator.serviceWorker.controller?.scriptURL.includes("/"+repo+"/sw.js")',arg=repo)
  page.evaluate(PROOF_JS,slug)
  if slug=='osh':
   page.locator('.header-actions [data-action=new-transaction]').click();page.locator('dialog [name=name]').fill('KSP');page.locator('dialog [name=amount]').fill('17')
  # Atomically replace the served branch with the tested redirect bundle.
  shutil.rmtree(root/repo);shutil.copytree(ROOT/'.legacy-pages'/repo,root/repo)
  try:page.evaluate('async()=>{await (await navigator.serviceWorker.getRegistration()).update()}')
  except Error as error:
   if 'Execution context was destroyed' not in str(error):raise
  if slug=='osh':
   page.wait_for_function(RETIRED_JS,timeout=20000);expect(page.locator('dialog')).to_be_visible();expect(page.locator('dialog [name=amount]')).to_have_value('17');assert page.url.startswith(old)
   page.locator('dialog button[type=submit]').click();expect(page.locator('dialog')).not_to_be_visible();page.evaluate('()=>dispatchEvent(new Event("focus"))')
  elif slug=='mmp':
   # The old updater preserves its calculator draft after its typing grace period.
   page.wait_for_timeout(3200)
   if page.url.startswith(old):page.evaluate('()=>dispatchEvent(new Event("focus"))')
  elif page.url.startswith(old):
   try:page.evaluate('()=>dispatchEvent(new Event("focus"))')
   except Error as error:
    if 'Execution context was destroyed' not in str(error):raise
  try:expect(page).to_have_url(re.compile(re.escape(target)),timeout=20000)
  except Exception:
   print('Migration diagnostics',slug,page.evaluate('''async()=>{const reg=await navigator.serviceWorker.getRegistration();const v=await (await fetch('./version.json',{cache:'no-store'})).json();const html=await (await fetch('./index.html?update=9000.0.0',{cache:'no-store'})).text();return {url:location.href,hidden:document.hidden,online:navigator.onLine,active:document.activeElement?.tagName,modal:document.querySelector('dialog')?.open,disabled:document.querySelector('button:disabled')?.outerHTML,installing:reg.installing?.state,waiting:reg.waiting?.state,worker:reg.active?.state,version:v,compatible:html.includes('./app.js?v=9000.0.0')}}'''),flush=True)
   raise
  page.wait_for_load_state('networkidle');assert page.evaluate(CHECK_JS,slug),slug
  if slug=='osh':page.locator('[data-view=expenses]').click();expect(page.locator('.summary strong')).to_contain_text('59')
  if slug=='mmp':
   expect(page.locator('#calculator [name=amount]')).to_have_value('23,456');assert page.evaluate("JSON.parse(localStorage.getItem('monpeak-saved'))[0].name")=='Synthetic saved scenario'
  if slug=='homestock':
   hs_after=page.evaluate('''async(id)=>({user:CurrentUser.get().id,item:await PantryDB.getItem(id),images:await PantryDB.getAllImages(),shopping:await PantryDB.getAllShopping()})''',hs_before['item']['id']);assert hs_after==hs_before,(hs_before,hs_after)
  # A new launch of the original shortcut must forward without executing old assets.
  page.goto(old+('?currency=USD#portfolio' if slug=='mmp' else ''),wait_until='networkidle');expect(page).to_have_url(re.compile(re.escape(target)))
  if slug=='mmp':assert page.url.endswith('?currency=USD#portfolio'),page.url
  assert page.evaluate(CHECK_JS,slug)
  if slug=='italy-trip':
   page.goto(old+'hotels/?room=2#best',wait_until='networkidle');assert page.url==target+'hotels/?room=2#best',page.url
  # Preserve the existing installed-app identity but advertise its new launch URL.
  manifest=page.evaluate('async(url)=>await (await fetch(url)).json()',old+'manifest.webmanifest')
  assert manifest['id']=='/'+repo+'/' and manifest['start_url']=='/Apps/'+slug+'/'
  # New scope has installed normally. Offline old shortcuts use the new cached app;
  # Italy has no offline app and must show only a retired notice, never its old UI.
  page.wait_for_function('(slug)=>navigator.serviceWorker.controller?.scriptURL.includes("/Apps/"+slug+"/sw.js")',arg=slug)
  print('Cache diagnostics',slug,page.evaluate('''async()=>{const out={};for(const name of await caches.keys())out[name]=(await (await caches.open(name)).keys()).map(r=>r.url).filter(u=>u.includes('index.html'));return out}'''),flush=True)
  if engine=='webkit':server.shutdown();server.server_close()
  else:context.set_offline(True)
  try:
   offline_response=page.goto(old,wait_until='domcontentloaded');print('Offline navigation',slug,offline_response.status if offline_response else None,page.url,flush=True)
  except Error:
   if not (engine=='webkit' and slug=='italy-trip'):raise
  if slug!='italy-trip':expect(page).to_have_url(re.compile(re.escape(target)));assert page.evaluate(CHECK_JS,slug)
  elif engine!='webkit':expect(page.locator('[data-legacy-retired]')).to_be_visible();expect(page.locator('#status')).to_contain_text('להתחבר לרשת')
  if engine=='webkit':server=ThreadingHTTPServer(('127.0.0.1',port),handler);serve()
  else:context.set_offline(False)
  context.close()
  # Cold direct links (no previous service worker) also forward with no data reset.
  cold=browser.new_context();cold.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort());p=cold.new_page();p.goto(old+'?source=shortcut#saved',wait_until='networkidle');expect(p).to_have_url(re.compile(re.escape(target)),timeout=15000);assert p.url.endswith('?source=shortcut#saved');cold.close()
  print('PASS',slug,engine,': cached app upgrade, storage retention, old shortcut redirect, query/hash, PWA identity and offline retirement',flush=True)
 browser.close();server.shutdown();server.server_close()
