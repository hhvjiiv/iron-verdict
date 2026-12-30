"""Release builds. usage: release.py web|apk|server|host [--server=wss://your.host]
host makes the browser build and the server and puts both into host/, in pieces small enough for GitHub. The Dockerfile takes it from there.
--server bakes the address of your matchmaking service into the client.
APK signing uses build/debug.keystore unless IV_KEYSTORE, IV_KEY_ALIAS and IV_KEY_PASS point at your own key.
Copies the game into a staging folder, resizes and recompresses textures for the target there, then exports into build/.
The development project is never modified."""
import sys, os, re, subprocess, shutil, glob, json, gzip, time
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); STAGE = os.environ.get('IV_STAGE', '/tmp/iron-verdict-stage'); GODOT = os.environ.get('GODOT', 'godot')
# shrink factors per texture family: (colour, relief). chr: soldiers, arm: the player's own arms, always in view
PROFILE = {
    'web': dict(mat=(2, 2), prop=(2, 2), wpn=2, chr=(2, 8 / 3), arm=(1, 2), shared=2, sky=2048, rdo=2.0),
    'apk': dict(mat=(4 / 3, 2), prop=(4 / 3, 2), wpn=1, chr=(1, 2), arm=(1, 1), shared=1, sky=4096, rdo=1.5),
    'server': dict(mat=(64, 64), prop=(64, 64), wpn=64, chr=(64, 64), arm=(64, 64), shared=64, sky=64, rdo=4.0),
}
def run(c, **k): r = subprocess.run(c, capture_output=True, text=True, **k); return r.stdout + r.stderr
def stage(t):
    """mirrors the project into the staging folder. returns it with the files that are new or changed since the last build"""
    d = f'{STAGE}/{t}'; os.makedirs(d, exist_ok=True); mf = f'{d}/.stage.json'; old = json.load(open(mf)) if os.path.exists(mf) else {}; new = {'#profile': json.dumps(PROFILE[t])}; changed = set()
    if old.get('#profile') != new['#profile']: old = {} # other texture sizes: process everything again
    for r, ds, fs in os.walk(f'{ROOT}/game'):
        rel = os.path.relpath(r, f'{ROOT}/game'); ds[:] = [x for x in ds if x != '.godot' and not (rel == '.' and x == 'tools')]
        for f in fs:
            if f in ('map.bin', 'map.json'): continue
            q = os.path.normpath(os.path.join(rel, f)); st = os.stat(os.path.join(r, f)); new[q] = [st.st_mtime_ns, st.st_size]
    for q in [x for x in new if x != '#profile']: # a texture and its import settings travel together, both are rewritten for the target
        pair = [q, q[:-7] if q.endswith('.import') else q + '.import']
        if any(old.get(x) != new.get(x) for x in pair) or not os.path.exists(f'{d}/{q}'): changed.add(q)
    changed.add('project.godot')
    if os.path.exists(mf): os.remove(mf) # written again once this build has processed everything
    for q in changed: os.makedirs(os.path.dirname(f'{d}/{q}') or d, exist_ok=True); shutil.copyfile(f'{ROOT}/game/{q}', f'{d}/{q}')
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != '.godot']
        for f in fs:
            q = os.path.relpath(os.path.join(r, f), d)
            if q not in new and q != '.stage.json': os.remove(os.path.join(r, f))
    print(f'staged {len(new)} files, {len(changed)} changed', flush=True); return d, changed, new
def licences():
    """the texts that have to travel with the game, as one file: inside the app and next to the page"""
    f = f'{ROOT}/game/licences.txt'; t = open(f'{ROOT}/docs/CREDITS.md').read() + ''.join(f'\n\n{"=" * 78}\n{os.path.basename(p)[:-4]}\n{"=" * 78}\n\n' + open(p).read() for p in sorted(glob.glob(f'{ROOT}/docs/licenses/*.txt')))
    if not os.path.exists(f) or open(f).read() != t: open(f, 'w').write(t)
    return f
def shrink(p, k, cap=None):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED); h, w = a.shape[:2]
    if cap: k = max(1, w // cap)
    if k > 1: a = cv2.resize(a, (max(4, round(w / k)), max(4, round(h / k))), interpolation=cv2.INTER_AREA); cv2.imwrite(p, a, [cv2.IMWRITE_PNG_COMPRESSION, 1] if p.endswith('png') else [cv2.IMWRITE_JPEG_QUALITY, 92])
def compress(p, rdo, mode=4):
    f = p + '.import'; s = open(f).read(); s = re.sub(r'compress/mode=\d', f'compress/mode={mode}', s); s = re.sub(r'compress/uastc_level=\d', 'compress/uastc_level=1', s); s = re.sub(r'compress/rdo_quality_loss=[\d.]+', f'compress/rdo_quality_loss={rdo}', s)
    if 'compress/uastc_level' not in s: s = s.replace(f'compress/mode={mode}', f'compress/mode={mode}\ncompress/uastc_level=1\ncompress/rdo_quality_loss={rdo}')
    open(f, 'w').write(s)
def textures(d, P, changed):
    hit = lambda p: os.path.relpath(p, d) in changed
    for m in sorted(glob.glob(f'{d}/maps/*/')):
        for k in ('mat', 'prop'):
            for i, sfx in enumerate('an'):
                p = f'{m}{k}_{sfx}.png'
                if os.path.exists(p) and hit(p): shrink(p, P[k][i]); compress(p, P['rdo'])
        for p in (f'{m}lm_a.png', f'{m}lm_b.png'):
            if os.path.exists(p) and hit(p): (shrink(p, 8) if P['mat'][0] > 8 else None); compress(p, .8)
        if os.path.exists(f'{m}sky.jpg') and hit(f'{m}sky.jpg'): shrink(f'{m}sky.jpg', 1, P['sky']); compress(f'{m}sky.jpg', .8, 1)
    for g, k, r in (('weapons/tex/*.png', 'wpn', P['rdo']), ('actors/tex/*.png', 'chr', P['rdo']), ('world/tex/decals.png', 'shared', P['rdo']), ('world/tex/cutouts.png', 'shared', P['rdo'])):
        for p in glob.glob(f'{d}/{g}'):
            if os.path.basename(p) in ('white.png',) or not hit(p): continue
            f = os.path.basename(p); q = P['arm' if f.startswith('arms_') else k][not f.endswith('_c.png')] if k == 'chr' else P[k]
            shrink(p, q); compress(p, r)
def sdk():
    """Godot only needs apksigner and a place it recognises as an SDK for prebuilt template exports"""
    s = f'{STAGE}/sdk'; os.makedirs(f'{s}/platform-tools', exist_ok=True); os.makedirs(f'{s}/build-tools', exist_ok=True); os.makedirs(f'{s}/platforms/android-36', exist_ok=True); os.makedirs(f'{s}/cmdline-tools/latest/bin', exist_ok=True)
    for v in ('35.0.0', '36.0.0', '36.1.0'): # the export only calls apksigner from here, any recent one works
        t = f'{s}/build-tools/{v}'
        if not os.path.exists(t): os.symlink(os.environ.get('IV_BUILD_TOOLS', '/usr/lib/android-sdk/build-tools/debian'), t)
    a = f'{s}/platform-tools/adb'
    if not os.path.exists(a): open(a, 'w').write('#!/bin/sh\nexit 0\n'); os.chmod(a, 0o755)
    ks = f'{ROOT}/build/debug.keystore'
    if not os.path.exists(ks): subprocess.run(['keytool', '-genkeypair', '-keystore', ks, '-storepass', 'android', '-alias', 'androiddebugkey', '-keypass', 'android', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Android Debug,O=Android,C=US'], check=True, capture_output=True)
    e = os.path.expanduser('~/.config/godot/editor_settings-4.8.tres'); s0 = open(e).read()
    for k, v in (('export/android/android_sdk_path', s), ('export/android/java_sdk_path', '/usr/lib/jvm/java-21-openjdk-amd64'), ('export/android/debug_keystore', ks), ('export/android/debug_keystore_user', 'androiddebugkey'), ('export/android/debug_keystore_pass', 'android')):
        s0 = re.sub(rf'^{re.escape(k)} = .*\n', '', s0, flags=re.M); s0 = s0.rstrip('\n') + f'\n{k} = "{v}"\n'
    open(e, 'w').write(s0)
PACK = '''extends SceneTree
func _init() -> void:
	for m in OS.get_cmdline_user_args():
		var o := m.split("="); var p := PCKPacker.new(); p.pck_start(o[1]); var n := 0
		for f in DirAccess.get_files_at("res://maps/" + o[0]):
			var s := "res://maps/%s/%s" % [o[0], f]
			if f.ends_with(".scn"): p.add_file(s, s); n += 1
			elif f.ends_with(".import"):
				p.add_file(s, s); n += 1; var c := ConfigFile.new(); c.load(s)
				for q in c.get_value("deps", "dest_files", []): p.add_file(q, q); n += 1
		p.flush(); print("pack ", o[0], " files ", n, " size ", FileAccess.get_file_as_bytes(o[1]).size())
	quit()
'''
def main(t):
    import soundcheck; lost = soundcheck.missing(); assert not lost, f'sounds that do not exist: {lost}'
    t0 = time.time(); licences(); d, changed, files = stage(t); textures(d, PROFILE[t], changed); json.dump(files, open(f'{d}/.stage.json', 'w')); addr = next((a[9:] for a in sys.argv if a.startswith('--server=')), '')
    if addr: q = f'{d}/project.godot'; s = open(q).read(); open(q, 'w').write(s.replace('config/service_url=""', f'config/service_url="{addr}"'))
    log = run([GODOT, '--headless', '--path', d, '--import']); err = [l for l in log.split('\n') if re.search(r'^(SCRIPT )?ERROR|Parse Error', l)]; print('import', len(err), 'errors', err[:4], f'{time.time() - t0:.0f}s', flush=True); out = f'{ROOT}/build/{t}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out, exist_ok=True)
    if t == 'web':
        print(run([GODOT, '--headless', '--path', d, '--export-release', 'Web', f'{out}/index.html'])[-300:]); open(f'{d}/pack_maps.gd', 'w').write(PACK); os.makedirs(f'{out}/maps', exist_ok=True); maps = [os.path.basename(m.rstrip('/')) for m in sorted(glob.glob(f'{d}/maps/*/'))]
        print('\n'.join(l for l in run([GODOT, '--headless', '--path', d, '--script', 'res://pack_maps.gd', '--'] + [f'{m}={out}/maps/{m}.pck' for m in maps]).split('\n') if l.startswith('pack') or 'ERROR' in l)); os.remove(f'{d}/pack_maps.gd'); sys.path.insert(0, f'{HERE}/web'); import page; page.build(out, ROOT); shutil.copyfile(licences(), f'{out}/licences.txt')
    elif t == 'apk': sdk(); ks = os.environ.get('IV_KEYSTORE', f'{ROOT}/build/debug.keystore'); env = {**os.environ, 'GODOT_ANDROID_KEYSTORE_RELEASE_PATH': ks, 'GODOT_ANDROID_KEYSTORE_RELEASE_USER': os.environ.get('IV_KEY_ALIAS', 'androiddebugkey'), 'GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD': os.environ.get('IV_KEY_PASS', 'android')}; print(run([GODOT, '--headless', '--path', d, '--export-release', 'Android', f'{out}/iron-verdict.apk'], env=env)[-900:])
    else: print(run([GODOT, '--headless', '--path', d, '--export-release', 'Server', f'{out}/iron-verdict-server.x86_64'])[-300:])
    for r, _, fs in os.walk(out):
        for f in sorted(fs): print(f'{os.path.getsize(os.path.join(r, f)) / 1048576:8.1f} MB  {os.path.relpath(os.path.join(r, f), out)}')
    print(f'done {time.time() - t0:.0f}s')
def host():
    for t in ('web', 'server'): main(t)
    out = f'{ROOT}/host'; shutil.rmtree(out, ignore_errors=True); shutil.copytree(f'{ROOT}/build/web', f'{out}/web'); os.makedirs(f'{out}/game')
    b = gzip.compress(open(f'{ROOT}/build/server/iron-verdict-server.x86_64', 'rb').read(), 9, mtime=0); n = 40 << 20 # GitHub refuses files above 100 MB
    for i in range(0, len(b), n): open(f'{out}/game/server.gz.{i // n:02d}', 'wb').write(b[i:i + n])
    print(f'host/ {sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs) / 1048576:.0f} MB, server in {-(-len(b) // n)} pieces')
if __name__ == '__main__': host() if sys.argv[1] == 'host' else main(sys.argv[1])
