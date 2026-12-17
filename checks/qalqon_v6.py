"""Run from repo root with python -m checks.qalqon_v6 OWNER.tar [OWNER.zip] [--browser]."""
import sys, json, tarfile, base64, re, threading, shutil, tempfile
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from zipfile import ZipFile

from checks.qalqon_v5_zip import sha, blob, MANIFEST_BLOB, verify_exact, ZIP_SHA, ZIP_BYTES

def require(ok, label):
    if not ok:
        raise ValueError(label)

def audit(path):
    require(sha(path.read_bytes()) == '765b838b7ab3b828cd769194f85e9d31249a24ebead60e7031468e8696d2b05d','TAR')
    with tarfile.open(path) as t:
        files = {m.name:t.extractfile(m).read() for m in t if m.isfile()}
        require(len(files)==len(t.getmembers())==52,'members')
    manifest=files['manifest.json']
    require(blob(manifest)==MANIFEST_BLOB,'manifest')
    entries=json.loads(manifest)['files']
    require(set(files)==set(entries)|{'manifest.json'},'inventory')
    for name,row in entries.items():
        require(len(files[name])==row['bytes'] and sha(files[name])==row['sha256'],name)
    for name,pin in [('collection/544320.webp.js','577837f7cc1fabca01be8860e3f30cc8ac10e61e895e441351a8da6b74c5f05a'),
                     ('evidence/plate.png.js','6b5bee58fa1272f2647f4b24534eae993d38fef531deb3fa5203cafceb139f1e')]:
        data=re.fullmatch(rb'const bundledPhoto = "data:image/(?:webp|png);base64,([^"]+)";',files[name].strip())
        require(data and sha(base64.b64decode(data[1],validate=True))==pin,name)
    print('TAR 52, payloads 51, decoded images 2 PASS')
    if len(sys.argv)>2 and sys.argv[2]!="--browser":
        z=Path(sys.argv[2])
        verify_exact(z,manifest,ZIP_SHA,ZIP_BYTES)
        with ZipFile(z) as archive:
            require(all(archive.read(k)==v for k,v in files.items()),'ZIP parity')
        print('ZIP PASS')
    return files

from html.parser import HTMLParser
from urllib.parse import urlsplit

class Page(HTMLParser):
    def __init__(self,data):
        super().__init__()
        self.ids=set()
        self.links=[]
        self.lang=''
        self.feed(data.decode())
        self.close()

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='html': self.lang=a.get('lang')
        if 'id' in a:
            require(a['id'] not in self.ids,a['id'])
            self.ids.add(a['id'])
        require(tag not in ('form','iframe','object','embed','base'),tag)
        if tag=='img': require('alt' in a,tag)
        for attr in ('href','src'):
            if attr in a: self.links.append((tag,urlsplit(a[attr])))

def static(files):
    pages={k:Page(v) for k,v in files.items() if k.endswith('.html')}
    require(len(pages)==42,'page count')
    external=set()
    local=fragments=0
    for name,page in pages.items():
        require(page.lang==('en' if name=='index.html' else name[:2]),name)
        for tag,u in page.links:
            if u.scheme or u.netloc:
                require(tag=='a' and u.scheme=='https' and u.hostname,name)
                external.add(u.geturl())
                continue
            target=u.path or name
            require(target in files,(name,target))
            local+=1
            if u.fragment:
                require(u.fragment in pages[target].ids,(name,target,u.fragment))
                fragments+=1
    print('HTML, local references, fragments, distinct external HTTPS',len(pages),local,fragments,len(external))

def navigation(files):
    """Exercise the real frozen nav handler with a small Node DOM stub."""
    import subprocess
    source=files['evidence/site.js'].decode().split('for (const answer')[0]
    cases=[]
    for k,v in files.items():
        if k.endswith('.html'):
            nav=re.search(r'<nav[^>]*>(.*?)</nav>',v.decode(),re.S)
            if nav and 'href="'+k+'"' in nav[1]:
                cases.append('/'+k)
    js="""
    function current(pathname,target){
      const location={pathname},link={pathname:target,setAttribute(k,v){this[k]=v}};
      const document={querySelectorAll:()=>[link]};
    """+source+"""
      return link['aria-current']==='page';
    }
    const paths=JSON.parse(process.argv[1]);
    for(const p of paths) {
      const clean=p==='/index.html'?'/':p.slice(0,-5);
      if(!current(p,p)||current(clean,p)) throw Error(p);
    }
    console.log('Current nav matched literal paths but missed clean paths:',paths.length);
    """
    require(cases,'navigation')
    subprocess.run(['node','-e',js,json.dumps(cases)],check=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def run(files,root):
    from playwright.sync_api import sync_playwright
    for name,data in files.items():
        dest=root/name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    url='http://127.0.0.1:%d/'%srv.server_port
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        print(browser.version)
        ctx=browser.new_context(service_workers='block')
        def route(r):
            if r.request.url.startswith(url) and r.request.method=='GET': return r.continue_()
            errors.append('unexpected request')
            r.abort()
        ctx.route('**/*',route)
        p=ctx.new_page()
        p.set_default_timeout(3000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('response',lambda r:errors.append(r.status) if r.status>=400 else None)
        for width in (360,390,1440):
            p.set_viewport_size(dict(width=width,height=844))
            keys=count=0
            for name in sorted(files):
                if not name.endswith('.html'): continue
                p.goto(url+name)
                count+=1
                p.evaluate('document.fonts.ready')
                if not p.evaluate('document.documentElement.scrollWidth<=innerWidth && !!document.title && !!document.documentElement.lang && !localStorage.length && !sessionStorage.length'):
                    errors.append((width,name))
                if 'museum' in name:
                    p.locator('[data-id=B1]').press('Enter')
                    a=p.locator('#aligned')
                    before=a.is_checked()
                    a.press('Space')
                    require(a.is_checked()!=before,name)
                    keys+=1
                if 'methods' in name:
                    b=p.locator('[data-group=dedication]')
                    b.press('Enter')
                    require(b.get_attribute('aria-pressed')=='true',name)
                    keys+=1
                if p.locator('#show').count():
                    p.wait_for_selector("#show:enabled")
                    p.locator('#show').press('Enter')
                    require(p.locator('#list').is_visible(),name)
                    keys+=1
            print(width,count,keys)
        require(not ctx.cookies(),'cookies')
        browser.close()
    srv.shutdown()
    require(not errors,errors)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        files=audit(Path(sys.argv[1]))
        static(files)
        navigation(files)
        if "--browser" in sys.argv: run(files,Path(tmp))
