"""python qalqon7.py ZIP review.json assets.json chromium axe.min.js"""
import hashlib,json,sys,zipfile,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
if not __debug__: raise SystemExit('Assertions required')
archive,review,config,chrome,axe=map(Path,sys.argv[1:])
def sha(b): return hashlib.sha256(b).hexdigest()
for f,h in zip([archive,review,config],['10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8','a72a16356f39fb7471e98131f0f3286cffcb1d2fdff30509b961590940409356','ab7bb3478b504e6f12a39bb4628ca85f23389c24201562f18d077f1ab2cb95e1']):
    assert sha(f.read_bytes())==h,f
d=json.loads(review.read_bytes())
with zipfile.ZipFile(archive) as z:
    files={k:z.read(k) for k in z.namelist()}
    assert len(z.namelist())==len(files)==54 and not z.testzip()
pins={k:dict(bytes=len(v),sha256=sha(v)) for k,v in files.items()}
assert pins==d['public']|d['provider_only']
assert {k:v for k,v in pins.items() if k not in ('manifest.json','_headers')}==json.loads(files['manifest.json'])['files']
headers=dict(line.strip().split(': ',1) for line in files.pop('_headers').decode().splitlines() if ': ' in line)
origin='https://sel.invalid/'
errors=[]
def serve(route):
    req=route.request
    if not req.url.startswith(origin) or req.method!='GET':
        errors.append('unexpected request')
        return route.abort()
    key=req.url[len(origin):] or 'index.html'
    if key+'.html' in files: key+='.html'
    if key not in files:
        errors.append(key)
        return route.abort()
    route.fulfill(body=files[key],headers=headers,content_type=mimetypes.guess_type(key)[0]+'; charset=utf-8')
def tab(p,selector):
    for i in range(80):
        p.keyboard.press('Tab')
        if p.evaluate('(s)=>document.activeElement.matches(s)',selector):
            assert p.evaluate('document.activeElement.matches(":focus-visible")')
            p.keyboard.press('Enter')
            return
    raise AssertionError((p.url,selector))
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--disable-gpu'])
    print('pins PASS',b.version)
    c=b.new_context(service_workers='block')
    c.route('**/*',serve)
    p=c.new_page()
    p.set_default_timeout(4000)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:errors.append(m.text[:100]) if m.type=='error' else None)
    for width in [360,390,1440]:
        p.set_viewport_size({'width':width,'height':844})
        count=nav=keys=0
        for f in sorted(files):
            if not f.endswith('.html'): continue
            path='' if f=='index.html' else f[:-5]
            p.goto(origin+path)
            p.evaluate('document.fonts.ready')
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f
            if p.evaluate('Array.from(document.querySelectorAll("nav a")).some(a=>a.pathname===location.pathname)'):
                assert p.locator('nav a[aria-current=page]').count()==1,f
                nav+=1
            if 'museum' in f:
                p.wait_for_selector('[data-id=B1]:enabled')
                tab(p,'[data-id=B1]')
                a=p.locator('#aligned')
                assert a.is_visible(),f
                a.press('Space')
                assert not a.is_checked()
                keys+=1
            elif 'methods' in f:
                tab(p,'[data-group=dedication]')
                assert p.locator('[data-group=dedication]').get_attribute('aria-pressed')=='true'
                keys+=1
            elif 'academy' in f:
                tab(p,'[data-response]')
                assert p.locator('#feedback').inner_text()
                keys+=1
            elif p.locator('#show').count():
                p.wait_for_selector('#show:enabled')
                tab(p,'#show')
                assert p.locator('#list').is_visible()
                keys+=1
            assert p.evaluate('async()=>!localStorage.length&&!sessionStorage.length&&!(await indexedDB.databases()).length&&!(await caches.keys()).length')
            p.evaluate(axe.read_text())
            violations=p.evaluate('async()=> (await axe.run(document,{runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa"]}})).violations.map(v=>v.id)')
            if violations: errors.append((width,f,violations))
            count+=1
        print(width,count,nav,keys,len(errors),errors[:2])
        assert count==43 and nav==12 and keys==24 and not c.cookies()
    b.close()
assert not errors,errors[:10]
