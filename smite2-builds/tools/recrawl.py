# Descarga de nuevo todas las partidas de Joust que smite2.live muestra hoy, guardando el id de partida.
import re,json,subprocess,time,os,sys,hashlib
# El id del jugador se guarda cifrado (sha256 recortado): sirve para no contar dos veces, sin guardar quién jugó.
H=lambda pid: hashlib.sha256(pid.encode()).hexdigest()[:12] if pid else ''
D=sys.argv[1]; OUT=sys.argv[2]
gods=json.load(open(os.path.join(D,'gods.json')))
RX=re.compile(r'<div class="ovm ovm--(win|loss)"\s+id="match-[^"]*"\s+data-match-id="([^"]+)"\s+data-player-id="([^"]*)"\s+data-build-ids="([^"]*)"(.*?)(?=<div class="gb-match-item">|\Z)',re.S)
def get(url):
    for a in range(3):
        r=subprocess.run(['curl','-sS','-A','Mozilla/5.0','--max-time','60',url],capture_output=True)
        if r.returncode==0 and len(r.stdout)>20000: return r.stdout.decode('utf8','replace')
        time.sleep(2+3*a)
    return ''
for g in gods:
    fn=os.path.join(OUT,g['key']+'.json')
    if os.path.exists(fn): continue
    seen={}
    for pg in range(1,41):  # hasta 40 páginas; para cuando una página no trae nada nuevo
        s=get(f"https://smite2.live/god/{g['key']}/builds?mode=joust&page={pg}")
        before=len(seen)
        for res,mid,pid,ids,rest in RX.findall(s):
            mode=re.search(r'ovm__mode">([^<]+)<',rest); patch=re.search(r'ovm__patch[^>]*>([^<]+)<',rest)
            if not mode or mode.group(1).strip()!='Joust': continue
            seen[mid+'|'+pid]=dict(id=mid+'|'+H(pid),w=res=='win',ids=ids,patch=patch.group(1).strip() if patch else '')
        time.sleep(0.3)
        if len(seen)==before: break
    json.dump(list(seen.values()),open(fn,'w'))
    print(g['key'],len(seen),sum(1 for m in seen.values() if m['patch']=='ob48'),flush=True)
print('DONE')
