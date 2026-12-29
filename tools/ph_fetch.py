"""Fetch CC0 assets from Poly Haven. usage: ph_fetch.py <tex|model|hdri> <outdir> <res> name [name...]"""
import sys, os, json, urllib.request, concurrent.futures as cf, ssl
UA={'User-Agent':'game-asset-pipeline/1.0'}
def get(u,tries=4):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90).read()
        except Exception as e:
            err=e
    raise err
def save(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return 0
    os.makedirs(os.path.dirname(p),exist_ok=True); b=get(u); open(p,'wb').write(b); return len(b)
def one(kind,out,res,name):
    try: f=json.loads(get(f'https://api.polyhaven.com/files/{name}'))
    except Exception as e: return f'{name}: MISSING {e}'
    jobs=[]
    if kind=='tex':
        for key,short in (('Diffuse','diff'),('nor_gl','nor'),('arm','arm'),('Displacement','disp')):
            if key in f and res in f[key]:
                x=f[key][res].get('jpg') or f[key][res].get('png'); jobs.append((x['url'],f"{out}/{name}/{short}.{x['url'].rsplit('.',1)[1]}"))
        if 'arm' not in f:
            for key,short in (('AO','ao'),('Rough','rough'),('Metal','metal')):
                if key in f and res in f[key]:
                    x=f[key][res].get('jpg') or f[key][res].get('png'); jobs.append((x['url'],f"{out}/{name}/{short}.jpg"))
    elif kind=='model':
        g=f['gltf'][res]['gltf']; jobs.append((g['url'],f'{out}/{name}/{name}.gltf'))
        for rel,inc in g.get('include',{}).items(): jobs.append((inc['url'],f'{out}/{name}/{rel}'))
    elif kind=='hdri':
        x=f['hdri'][res]['hdr']; jobs.append((x['url'],f'{out}/{name}_{res}.hdr'))
    n=0
    for u,p in jobs:
        try: n+=save(u,p)
        except Exception as e: return f'{name}: FAIL {u} {e}'
    return f'{name}: ok {n/1e6:.1f}MB'
if __name__=='__main__':
    kind,out,res,*names=sys.argv[1:]
    with cf.ThreadPoolExecutor(12) as ex:
        r=list(ex.map(lambda n: one(kind,out,res,n),names))
    bad=[x for x in r if ': ok' not in x]; print(len(r)-len(bad),'ok'); print('\n'.join(bad))
