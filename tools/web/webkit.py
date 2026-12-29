"""Plays the browser build in WebKit, the engine of Safari and of every browser on an iPhone, and keeps pictures and messages.
Needs Ubuntu packages webkit2gtk-driver and xvfb. usage: webkit.py build/web <folder for pictures> "match=tdm&map=whiteout&touch&nopop" <seconds to wait> <seconds to measure> [width height]
Without a query it stops in the menu; TAPS="x,y,wait;x,y,wait" presses there. SHOTS and GAP take further pictures. HOOK names a script that runs before the page."""
import sys,os,json,time,subprocess,threading,urllib.request,http.server,functools,base64,socket
d,out,query,settle,sample=sys.argv[1:6]; W,H=(int(sys.argv[6]),int(sys.argv[7])) if len(sys.argv)>7 else (844,390); os.makedirs(out,exist_ok=True)
def port(): s=socket.socket(); s.bind(('127.0.0.1',0)); p=s.getsockname()[1]; s.close(); return p
class Q(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.pck':'application/octet-stream','.bin':'application/octet-stream','.js':'text/javascript'}
    def log_message(s,*a): pass
    def do_GET(s):
        if s.path.split('?')[0]=='/' and os.environ.get('HOOK'):
            b=open(d+'/index.html').read().replace('<head>','<head><script>'+open(os.environ['HOOK']).read()+'</script>',1).encode(); s.send_response(200); s.send_header('Content-Type','text/html'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
    def end_headers(s): s.send_header('Cache-Control','no-store'); super().end_headers()
sp=port(); srv=http.server.ThreadingHTTPServer(('127.0.0.1',sp),functools.partial(Q,directory=d)); threading.Thread(target=srv.serve_forever,daemon=True).start()
dn=90+os.getpid()%400; xv=subprocess.Popen(['Xvfb',f':{dn}','-screen','0',f'{W+60}x{H+160}x24'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
env={**os.environ,'DISPLAY':f':{dn}','LIBGL_ALWAYS_SOFTWARE':'1','NO_AT_BRIDGE':'1','GDK_BACKEND':'x11','GST_REGISTRY_FORK':'no','no_proxy':'127.0.0.1,localhost','NO_PROXY':'127.0.0.1,localhost'}; env.pop('HTTPS_PROXY',None) if False else None
dp=port(); log=open(out+'/driver.log','w'); wd=subprocess.Popen(['WebKitWebDriver',f'--port={dp}'],env=env,stdout=log,stderr=log); time.sleep(1); op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(m,p,b=None,t=100):
    r=urllib.request.Request(f'http://127.0.0.1:{dp}{p}',method=m,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json'})
    try: return json.load(op.open(r,timeout=t))['value']
    except urllib.error.HTTPError as e: raise SystemExit('driver: '+e.read().decode()[:600])
sid=None
try:
    v=call('POST','/session',{'capabilities':{'alwaysMatch':{'webkitgtk:browserOptions':{'binary':'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser','args':['--automation','--enable-write-console-messages-to-stdout=true',f'--geometry={W}x{H+80}']}}}}); sid=v['sessionId']; print('browser',v['capabilities'].get('browserName'),v['capabilities'].get('browserVersion')); S=f'/session/{sid}'
    call('POST',S+'/window/rect',{'x':0,'y':0,'width':W,'height':H+48}); call('POST',S+'/timeouts',{'script':90000,'pageLoad':90000}); js=lambda s,*a,sync=True: call('POST',S+('/execute/sync' if sync else '/execute/async'),{'script':s,'args':list(a)}); n=[0]
    def shot(k): open(f'{out}/{n[0]}_{k}.png','wb').write(base64.b64decode(call('GET',S+'/screenshot'))); n[0]+=1
    call('POST',S+'/url',{'url':f'http://127.0.0.1:{sp}/?{query}'}); t0=time.time()
    js("window.__log=[];const e=console.error,w=console.warn,l=console.log;for(const [k,f] of [['error',e],['warn',w],['log',l]])console[k]=(...a)=>{__log.push(k[0]+' '+a.join(' ').slice(0,260));f(...a)};addEventListener('error',(x)=>__log.push('X '+x.message));addEventListener('unhandledrejection',(x)=>__log.push('R '+x.reason))")
    while time.time()-t0<70:
        s=js("return [document.querySelector('#gate')?.className, document.querySelector('#msg')?.textContent]")
        if s[0] and 'ready' in s[0] or 'could not' in str(s[1]): break
        time.sleep(1)
    print('entry page after %.0f s:'%(time.time()-t0),s); print('page',js("const g=document.createElement('canvas').getContext('webgl2'); const e=g&&g.getExtension('WEBGL_debug_renderer_info'); return [innerWidth,innerHeight,devicePixelRatio,navigator.userAgent,g&&g.getParameter(e?e.UNMASKED_RENDERER_WEBGL:g.RENDERER),!!(g&&g.getExtension('WEBGL_provoking_vertex'))]")); shot('entry')
    el=call('POST',S+'/element',{'using':'css selector','value':'#go'}); call('POST',S+f"/element/{list(el.values())[0]}/click",{}); time.sleep(float(settle)); shot('match')
    for i in range(int(os.environ.get('SHOTS','0'))): time.sleep(float(os.environ.get('GAP','1.5'))); shot('s%d'%i)
    for q in filter(None,os.environ.get('TAPS','').split(';')): # x,y,seconds to wait
        x,y,w=[float(v) for v in q.split(',')]; call('POST',S+'/actions',{'actions':[{'type':'pointer','id':'m','parameters':{'pointerType':'mouse'},'actions':[{'type':'pointerMove','duration':50,'x':int(x),'y':int(y)},{'type':'pause','duration':200},{'type':'pointerDown','button':0},{'type':'pause','duration':120},{'type':'pointerUp','button':0}]}]}); time.sleep(w); shot('tap')
    r=js("const done=arguments[arguments.length-1]; let n=0,t=performance.now(),w=0,last=t; const end=t+arguments[0]*1000; const f=(x)=>{n++; w=Math.max(w,x-last); last=x; if(performance.now()<end) requestAnimationFrame(f); else done([n/((performance.now()-t)/1000),w])}; requestAnimationFrame(f)",float(sample),sync=False); print('frames per second %.1f, longest gap %.0f ms'%tuple(r)); shot('later')
    if os.environ.get('HOOK'):
        q=js("return [__b.n,__b.ev,__b.shots.length]"); print('watched',q[0],'frames, sudden black:',q[1][:10])
        open(out+'/trace.txt','w').write('\n'.join(js('return __b.T||[]')))
        for i in range(q[2]): open(f'{out}/black_{i}.png','wb').write(base64.b64decode(js('return __b.shots[arguments[0]]',i).split(',')[1]))
    L=js("return __log"); ls=[x for x in L if '[t=' in x]; print('\n'.join(x[:230] for x in ls[-3:])); bad=[x for x in L if x[0] in 'XR' or 'ERROR' in x or 'INVALID' in x or 'WebGL' in x and 'OpenGL API' not in x]; print('messages:',list(dict.fromkeys(bad))[:8] or 'none')
finally:
    try:
        if sid: call('DELETE',f'/session/{sid}',t=10)
    except BaseException as e: print('close:',str(e)[:100])
    wd.terminate(); xv.terminate(); srv.shutdown()
