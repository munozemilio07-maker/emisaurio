import json,glob,re,ast,os,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
import gen
from es import ES,GODS_ES,PAN_ES,STAT_ES,PCT
from aspects_es import ASPECTS_ES,CLASS_OF
from PIL import Image
items=gen.items
OUT=sys.argv[1]
STAT_EN={'MaxHealth':'Health','MagicalPower':'Intelligence','PhysicalPower':'Strength','ManaPerTime':'MP5','CooldownReductionPercent':'Cooldown Rate','AttackSpeedPercent':'Attack Speed','MaxMana':'Mana','MagicalProtectionItem':'Magical Prot.','PhysicalProtectionItem':'Physical Prot.','LifeStealPercent':'Lifesteal','PhysicalProtection':'Physical Prot.','MagicalProtection':'Magical Prot.','HealthPerTime':'HP5','InhandPower':'Attack Damage','MagicalPenetrationPercent':'Penetration','MagicalPenetrationFlat':'Penetration','CritChance':'Crit Chance','Plating':'Plating','CrowdControlReductionItem':'Tenacity','Dampening':'Dampening','EchoItem':'Echo','PathfindingItem':'Pathfinding','MovementSpeed':'Movement Speed','PhysicalPenetrationPercent':'Penetration'}
def clean_en(d,n=240):
    d=re.sub(r'Adaptive Stat:[^/]*/','',d)
    d=re.sub(r'\s*(/\s*)+',' ',d).replace('• ','').strip(' /')
    d=re.sub(r'\s+',' ',d)
    if len(d)>n: d=d[:n].rsplit(' ',1)[0].rstrip(',.;:')+'…'
    return d
def cat(sl):
    if sl=='shifters-shield': return 'hyb'
    c=gen.cat(sl); return 'def' if c=='util' else c
def isAA(sl):
    st=dict(items[sl]['stats']); return 'InhandPower' in st or 'CritChance' in st or ('AttackSpeedPercent' in st and cat(sl)=='off')
DEF_DEFAULT={'mage':['freyas-tears','spirit-robe','magis-cloak','genjis-guard'],
 'phys':['shifters-shield','freyas-tears','magis-cloak','genjis-guard'],
 'aa':['magis-cloak','berserkers-shield','freyas-tears','spectral-armor'],
 'tank':['genjis-guard','breastplate-of-valor','spirit-robe','freyas-tears']}
OFF_DEFAULT=['brawlers-beat-stick','gladiators-shield','runeforged-hammer','shifters-shield']
SITU_IDS=['divine-ruin','brawlers-beat-stick','stygian-anchor','toxic-blade','sundering-arc','contagion','soul-reaver','obsidian-shard','heartseeker','titans-bane','qins-blade','the-executioner','dominance','void-shield','void-stone','genjis-guard','oni-hunters-garb','sphere-of-negation','wyrmskin-hide','breastplate-of-valor','leviathans-hide','hide-of-the-nemean-lion','spectral-armor','midgardian-mail','pharaohs-curse','phantom-shell','purification-beads','magis-cloak','spirit-robe','talisman-of-purification','resolute-mantle','hussars-wings','erosion','mystical-mail','shield-splitter','lernaean-bow','aegis-of-acceleration','mantle-of-discord','shifters-shield','freyas-tears','prophetic-cloak','draconic-scale','dwarven-plate','time-lock-aegis','stone-of-binding','screeching-gargoyle','avenging-blade','helm-of-radiance']
HEAL_EXTRA={'Anubis','Hades','Hercules','Chaac','Cerberus','Artio','Thanatos','Amaterasu'}
SHIELD_EXTRA={'Khepri'}
used=set(SITU_IDS)
for v in DEF_DEFAULT.values(): used|=set(v)
used|=set(OFF_DEFAULT)
def build_role(rn,r):
    P=gen.pool(r)
    for it in P: it['cat']=cat(it['id'])
    P=[it for it in P if it['pick']>=3][:16]
    if len(P)<6: return None
    meta=sorted(P[:6],key=lambda x:x['slot'])
    dc=sum(1 if x['cat']=='def' else .5 if x['cat']=='hyb' else 0 for x in meta)
    kind='off' if dc<=1 else 'hyb' if dc<=3.5 else 'def'
    offp=[x for x in P if x['cat']=='off']
    fm=sum(1 for x in offp[:8] if gen.flavor(x['id'])=='M'); fp=sum(1 for x in offp[:8] if gen.flavor(x['id'])=='P')
    aa=sum(1 for x in meta if isAA(x['id']))
    prof='tank' if kind=='def' else 'aa' if aa>=3 else 'mage' if fm>fp else 'phys'
    flav='M' if fm>fp else 'P'
    mids={x['id'] for x in meta}
    def mk(nO,nD):
        offs=[x for x in P if x['cat']=='off']+[x for x in P if x['cat']=='hyb']
        defs=[x for x in P if x['cat']=='def']+[x for x in P if x['cat']=='hyb']
        ch=[]; ids=set()
        for x in offs:
            if len(ch)>=nO: break
            ch.append(x); ids.add(x['id'])
        extra=[]
        if len(ch)<nO:
            for d in OFF_DEFAULT:
                if len(ch)+len(extra)>=nO: break
                if d not in ids: extra.append(d); ids.add(d)
        cd=[]
        for x in defs:
            if len(cd)>=nD: break
            if x['id'] in ids: continue
            cd.append(x); ids.add(x['id'])
        if len(cd)<nD:
            for d in DEF_DEFAULT[prof]:
                if len(cd)+len(extra)>=nD+ (nO-len(ch)) : break
                if d not in ids: extra.append(d); ids.add(d)
        rows=sorted(ch+cd,key=lambda x:x['slot'])
        out=[[x['id'],x['pick'],0 if x['id'] in mids else 1] for x in rows]+[[d,None,2] for d in extra]
        return out[:6] if len(out)>=6 else None
    M=[[x['id'],x['pick'],0] for x in meta]
    if kind=='off': b=dict(off=M,hyb=mk(4,2),**{'def':mk(3,3)})
    elif kind=='hyb': b=dict(off=mk(5,1),hyb=M,**{'def':mk(2,4)})
    else:
        noff=len([x for x in P if x['cat'] in('off','hyb')])
        b=dict(off=mk(3,3) if noff>=2 else None,hyb=mk(2,4),**{'def':M})
    sets={k:frozenset(x[0] for x in v) if v else None for k,v in b.items()}
    for k in ('off','hyb','def'):
        if k!=kind and sets[k] and sets[k]==sets[kind]: b[k]=None
    if b['off'] and b['hyb'] and sets['off']==sets['hyb']:
        b['off' if kind!='off' else 'hyb']=None
    for v in b.values():
        if v:
            for x in v: used.add(x[0])
    def top(lst,n=2):
        o=[[a,round(p),round(w)] for a,p,w in lst if a in items and p>=8][:n]
        for a in o: used.add(a[0])
        return o
    asp=None
    if r['aspects']:
        a=max(r['aspects'],key=lambda x:x[1]); nm=items.get(a[0],{}).get('name',a[0]).replace('Aspect of ','').strip()
        none=r.get('aspect_none') or [0,0]
        asp=dict(n=nm,p=round(a[1]),w=round(a[2]),np=round(none[0]),nw=round(none[1]))
    return dict(t=r['rtier'],wr=round(r['wr'],1),n=r['n'],prof=prof,flav=flav,meta=kind,st=top(r['starters']),re=top(r['relics']),asp=asp,b=b,evo=r.get('evo'))
raw=open('dl/items_latest.js',encoding='utf8').read()
IDB,_=json.JSONDecoder().raw_decode(raw[raw.find('{'):])
def _sl(n): return re.sub(r'[^a-z0-9]+','-',n.lower().replace("'",'').replace('\u2019','')).strip('-')
ID2SL={k:_sl(v['data']['name']) for k,v in IDB.items() if 'data' in v}
# Familia de iniciales: cada inicial básico apunta a su versión mejorada (sale del catálogo).
# Necesita src/curado/items_catalogo.json: corre tools/gen_items.py antes que este script.
_CAT=json.load(open(os.path.join(OUT,'src','curado','items_catalogo.json'),encoding='utf8'))['items']
STARTER_UP={}
for _r in _CAT:
    if _r['tipo']=='inicial':
        for _c in _r['componentes']: STARTER_UP[_c]=_r['id']
def starter_family(st,n):
    # Objeto 7: la mejora del inicial más usado (el mismo que se muestra como «Objeto inicial»).
    # El porcentaje es de la familia completa (básico + mejorado).
    if not st: return None
    top=st.most_common(1)[0][0]
    up=STARTER_UP.get(top,top)
    if up not in STARTER_UP.values(): return None
    c=sum(v for sl,v in st.items() if STARTER_UP.get(sl,sl)==up)
    return [up,round(100*c/n)]
def joust_stats(ms):
    n=len(ms); wins=sum(m['w'] for m in ms)
    cnt=Counter(); win=Counter(); slot=Counter(); st=Counter(); stw=Counter(); re_=Counter(); rew=Counter(); asp=Counter(); aspw=Counter()
    for m in ms:
        p=(m['ids'].split('|')+['','','',''])[:4]
        its=[ID2SL.get(x) for x in p[1].split(',')]
        for i,sl in enumerate(its):
            if sl and gen.finished(sl) and i<6:
                cnt[sl]+=1; win[sl]+=m['w']; slot[sl]+=i+1
        for fld,c,cw in ((p[0],st,stw),(p[2],re_,rew),(p[3],asp,aspw)):
            sl=ID2SL.get(fld)
            if sl: c[sl]+=1; cw[sl]+=m['w']
    pc=lambda c:100*c/n
    slots={'1':[[sl,pc(c),100*win[sl]/c] for sl,c in cnt.most_common() if c>=2]}
    r=dict(rtier='',wr=100*wins/n,n=n,evo=starter_family(st,n),slots={},starters=[[sl,pc(c),100*stw[sl]/c] for sl,c in st.most_common(6)],relics=[[sl,pc(c),100*rew[sl]/c] for sl,c in re_.most_common(6)],aspects=[[sl,pc(c),100*aspw[sl]/c] for sl,c in asp.most_common(3)])
    na=n-sum(asp.values()); naw=wins-sum(aspw.values())
    if asp and na>0: r['aspect_none']=[pc(na),100*naw/na]
    r['_pool']=[dict(id=sl,pick=round(pc(c)),win=round(100*win[sl]/c),slot=slot[sl]/c,cat=None) for sl,c in cnt.most_common() if c>=2]
    return r
gen.pool=lambda r:[dict(x) for x in r['_pool']]
def aspinfo(sl):
    en=items[sl]['name'].replace('Aspect of ','').strip(); es=ASPECTS_ES.get(en,(en,''))
    return dict(e=en,es=es[0],d=es[1],de=clean_en(items[sl]['desc'],300))
STATS_PATCHES=('ob47','ob48','ob49')  # parches de las partidas usadas; cambiar al re-descargar
STATS_LABEL='OB47 al OB49'
GAME_PATCH='OB49'
G0={g['key']:g for g in json.load(open('gods.json'))}
# Tier y % de la descarga anterior (para las flechas de «subió / bajó»).
# Por defecto, el data.json que está publicado; PREV_DATA=<ruta> para comparar contra otra descarga.
PREV_FILE=os.environ.get('PREV_DATA') or os.path.join(OUT,'src','data.json')
try:
    _pd=json.load(open(PREV_FILE)); PREV={g['s']:(g.get('tier'),g.get('wr'),g.get('tn')) for g in _pd['gods']}; PREV_DATE=_pd.get('fecha','')
except Exception: PREV={}; PREV_DATE=''
def per_patch(allm):
    out={}
    for m in allm:
        if m['patch'] in STATS_PATCHES: o=out.setdefault(m['patch'],[0,0]); o[0]+=1; o[1]+=m['w']
    return out
gods=[]
for key,g in G0.items():
    fn=f'joust/{key}.json'
    allm=json.load(open(fn)) if os.path.exists(fn) else []
    ms=[m for m in allm if m['patch'] in STATS_PATCHES]
    old=False
    if len(ms)<70 and len(allm)>len(ms): ms=allm; old=True
    tags=[x for l in re.findall(r'\[[^\]]*\]',g['filt']) for x in ast.literal_eval(l)]
    if len(ms)<12:
        # Sin partidas suficientes (p. ej. un dios recién salido): se publica sin builds y la página lo dice.
        print('sin datos de Joust',key,len(ms))
        cls=CLASS_OF.get(g['name'],'Mago'); prof={'Guardián':'tank','Cazador':'aa','Mago':'mage'}.get(cls,'phys')
        asp=None
        an=((IDB.get(key) or {}).get('aspect_data') or {}).get('name')
        if an and _sl(an) in items:
            asp=dict(n=an.replace('Aspect of ','').strip(),p=0,w=0,np=0,nw=0,nuevo=True); asp.update(aspinfo(_sl(an)))
        role=dict(t='',wr=None,n=len(ms),prof=prof,flav='M' if 'magical' in tags else 'P',meta='def' if prof=='tank' else 'off',st=[],re=[],asp=asp,b={'off':None,'hyb':None,'def':None},old=False,nodata=True)
        tr=[]
        if 'healing' in tags or 'sustain' in tags: tr.append('heal')
        if 'shielding' in tags: tr.append('shield')
        if 'lockdown' in tags or 'crowd control' in tags: tr.append('cc')
        if prof=='tank': tr.append('tank')
        slug=re.sub(r'[^a-z0-9]+','-',g['name'].lower()).strip('-')
        gods.append(dict(k=key,s=slug,n=GODS_ES.get(g['name'],g['name']),e=g['name'],p=PAN_ES.get(g['pan'],g['pan']),pe=g['pan'],dmg='M' if 'magical' in tags else 'P',tr=tr,cls=cls,tier='?',wr=None,tn=len(ms),nuevo=True,pp=per_patch(allm),prev=PREV.get(slug),roles={'all':role}))
        continue
    def asp_of(m):
        sl=ID2SL.get((m['ids'].split('|')+['']*4)[3]); return sl if sl and sl.startswith('aspect') else None
    ac=Counter(asp_of(m) for m in ms); ac.pop(None,None)
    roles={}
    if ac:
        topa=ac.most_common(1)[0][0]; A=[m for m in ms if asp_of(m)==topa]; B=[m for m in ms if asp_of(m) is None]
        if len(A)>=25 and len(B)>=25:
            for k,grp in sorted((('asp',A),('base',B)),key=lambda kv:-len(kv[1])):
                br=build_role('joust',joust_stats(grp))
                if br: br['asp']=None; br['var']=dict(k=k,**aspinfo(topa)); br['old']=old; roles[k]=br
    if not roles:
        br=build_role('joust',joust_stats(ms))
        if not br: print('skip',key,len(ms)); continue
        if br['asp'] and ac:
            br['asp'].update(aspinfo(ac.most_common(1)[0][0]))
        br['old']=old; roles={'all':br}
    top=next(iter(roles.values()))
    N=len(ms); W=sum(m['w'] for m in ms); adj=100*(W+20)/(N+40)
    tier='S' if adj>=55 else 'A' if adj>=52.5 else 'B' if adj>=49.5 else 'C' if adj>=46 else 'D'
    if g['name'] not in CLASS_OF: print('SIN CLASE',g['name'])
    tr=[]
    if 'healing' in tags or 'sustain' in tags or g['name'] in HEAL_EXTRA: tr.append('heal')
    if 'shielding' in tags or g['name'] in SHIELD_EXTRA: tr.append('shield')
    if 'lockdown' in tags or 'crowd control' in tags: tr.append('cc')
    if top['meta']=='def': tr.append('tank')
    if top['prof']=='aa': tr.append('aa')
    if 'burst damage' in tags or 'stealth' in tags: tr.append('burst')
    slug=re.sub(r'[^a-z0-9]+','-',{'Daji':'Da Ji'}.get(g['name'],g['name']).lower()).strip('-')
    gods.append(dict(k=key,s=slug,n=GODS_ES.get(g['name'],g['name']),e=g['name'],p=PAN_ES.get(g['pan'],g['pan']),pe=g['pan'],dmg='M' if 'magical' in tags else 'P',tr=tr,cls=CLASS_OF.get(g['name'],'Mago'),tier=tier,wr=round(100*W/N),tn=N,tnp=sum(1 for m in ms if m['patch']==GAME_PATCH.lower()),pp=per_patch(allm),prev=PREV.get(slug),roles=roles))
gods.sort(key=lambda g:g['e'])
# sprites
os.makedirs(OUT+'/img',exist_ok=True); os.makedirs(OUT+'/cards',exist_ok=True); os.makedirs('img/item',exist_ok=True)
GC=10; S=96
sheet=Image.new('RGB',(GC*S,((len(gods)+GC-1)//GC)*S),(10,10,16))
for i,g in enumerate(gods):
    g['i']=i
    im=Image.open(f"img/portrait/{g['k']}.webp").convert('RGB').resize((S,S),Image.LANCZOS)
    sheet.paste(im,((i%GC)*S,(i//GC)*S))
sheet.save(OUT+'/img/gods.webp',quality=82,method=6)
ids=sorted(used); miss=[k for k in ids if k not in ES]; print('sin traduccion',miss)
IC=16; T=64
sh=Image.new('RGB',(IC*T,((len(ids)+IC-1)//IC)*T),(10,10,16))
I={}
for i,k in enumerate(ids):
    x=items[k]; fn=f'img/item/{k}.webp'
    if not os.path.exists(fn) or os.path.getsize(fn)<300:
        subprocess.run(['curl','-sS','-A','Mozilla/5.0','--max-time','30','-o',fn,f"https://static.smite2.live/smite2/items/icons/{x['icon']}.webp"])
    try:
        im=Image.open(fn).convert('RGBA'); bg=Image.new('RGBA',im.size,(16,16,24,255)); bg.alpha_composite(im)
        sh.paste(bg.convert('RGB').resize((T,T),Image.LANCZOS),((i%IC)*T,(i//IC)*T))
    except Exception as e: print('icon fail',k,e)
    chips=[]
    for a,b in x['stats']:
        if a in STAT_ES and b: chips.append(f"+{b:g}{'%' if a in PCT else ''} {STAT_ES[a]}")
    m=re.search(r'Adaptive Stat: \+(\d+) Strength or \+(\d+) Intelligence',x['desc'])
    if m: chips.insert(0,f"+{m.group(1)} Fuerza o +{m.group(2)} Inteligencia")
    chipsE=[f"+{b:g}{'%' if a in PCT else ''} {STAT_EN[a]}" for a,b in x['stats'] if a in STAT_EN and b]
    if m: chipsE.insert(0,f"+{m.group(1)} Strength or +{m.group(2)} Intelligence")
    es=ES.get(k,(x['name'],''))
    I[k]=dict(n=es[0],e=x['name'].strip(),d=es[1],de=clean_en(x['desc']),s=chips[:4],se=chipsE[:4],c=cat(k) if x['type'] in('Passive','Active') else 'x',i=i,g=round(x['cost']))
sh.save(OUT+'/img/items.webp',quality=84,method=6)
# Tier list de objetos: victorias por encima de lo esperado para los dioses que lo compran
# (cada partida espera el % de victorias crudo de su dios), y el puntaje del objeto se suaviza con K=40 partidas.
def item_tiers():
    _cat={r['id']:r for r in _CAT}
    def ok(x):
        r=_cat.get(x); return r and r['tipo'] in('pasivo','activo') and r['categoria']!='de_un_dios' and (r['nivel']=='T3' or (r['nivel']=='' and r['costo']>=2000))
    acc={}
    for f in glob.glob('joust/*.json'):
        ms=[m for m in json.load(open(f)) if m['patch'] in STATS_PATCHES]
        if not ms: continue
        p=sum(m['w'] for m in ms)/len(ms)  # % de victorias crudo del dios: así los residuos se cancelan por dios
        for m in ms:
            its=[ID2SL.get(x) for x in (m['ids'].split('|')+[''])[1].split(',')][:6]
            for i,x in enumerate(its):
                if x and ok(x):
                    a=acc.setdefault(x,[0,0.0,0,0]); a[0]+=1; a[1]+=m['w']-p; a[2]+=m['w']; a[3]+=i+1
    out={}
    for x,(n,ex,w,sl_) in acc.items():
        d=100*ex/(n+40)
        t=('S' if d>=5 else 'A' if d>=2 else 'B' if d>=-2 else 'C' if d>=-5 else 'D') if n>=100 else '?'
        out[x]=dict(t=t,n=n,wr=round(100*w/n,1),d=round(d,1),slot=round(sl_/n,1))
    return out
ITEM_TIERS=item_tiers()
from collections import Counter as _C
print('tiers de objetos:',_C(v['t'] for v in ITEM_TIERS.values()))
# Duplas: dos dioses en la misma partida con el mismo resultado = mismo equipo (de las descargas con id).
# Se guarda cuántas parejas de jugadores distintas hay detrás, para no confundir a dos amigos que juegan mucho con una dupla buena.
def duo_stats():
    seen={}
    for d in sorted(glob.glob('joust_new*')):
        for f in os.listdir(d):
            k=f[:-5]
            for m in json.load(open(os.path.join(d,f))):
                if m['patch'] not in STATS_PATCHES: continue
                mid,pid=m['id'].split('|',1); seen[(mid,k)]=(m['w'],pid)
    bym={}
    for (mid,k),(w,pid) in seen.items(): bym.setdefault(mid,[]).append((k,w,pid))
    tot={}; vs={}
    for v in bym.values():
        for i in range(len(v)):
            for j in range(i+1,len(v)):
                (a,wa,pa),(b,wb,pb)=v[i],v[j]
                if a==b: continue
                if wa!=wb:
                    # rivales: se guarda desde el dios que va primero en orden alfabético
                    (x,wx,px),(y,wy,py)=sorted([(a,wa,pa),(b,wb,pb)])
                    t=vs.setdefault((x,y),[0,0,set()]); t[0]+=1; t[1]+=wx; t[2].add((px,py)); continue
                key=tuple(sorted((a,b))); t=tot.setdefault(key,[0,0,set()]); t[0]+=1; t[1]+=wa; t[2].add(tuple(sorted((pa,pb))))
    slug={g['k']:g['s'] for g in gods}
    fmt=lambda D: [[slug[a],slug[b],n,w,len(pp)] for (a,b),(n,w,pp) in sorted(D.items()) if n>=5 and a in slug and b in slug]
    return fmt(tot),fmt(vs)
DUOS,VS=duo_stats(); print('duplas con 5+ partidas:',len(DUOS),'enfrentamientos:',len(VS))
import datetime
data=dict(patch=STATS_LABEL,fecha=os.environ.get('DATA_FECHA') or datetime.date.today().isoformat(),fecha_prev=PREV_DATE,duos=DUOS,vs=VS,item_tiers=ITEM_TIERS,parche_juego=GAME_PATCH,mode='joust',gc=GC,gr=sheet.height//S,ic=IC,ir=sh.height//T,items=I,gods=gods)
json.dump(data,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(gods),'dioses',len(ids),'items')

print('null builds',Counter(k for g in gods for r in g['roles'].values() for k,v in r['b'].items() if v is None))
print('n partidas: min',min(g['tn'] for g in gods if not g.get('nuevo')),'mediana',sorted(g['tn'] for g in gods)[len(gods)//2])
print(Counter(g['tier'] for g in gods),Counter(g['cls'] for g in gods),'con dos variantes',[g['e'] for g in gods if len(g['roles'])>1])
for nm in ['Zeus','Ares','Anubis','Hel']:
    g=next((x for x in gods if x['e']==nm),None)
    if not g: continue
    for rk,r in g['roles'].items():
        print(nm,rk,g['tier'],g['wr'],r['n'],r['prof'],r['meta'],g['tr'],r['st'],r['re'],r['asp'],r.get('var'))
        for k,v in r['b'].items(): print('  ',k,[(x[0],x[1]) for x in v] if v else None)
