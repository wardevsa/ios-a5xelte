import re,sys,pathlib,collections
root=pathlib.Path(sys.argv[1])        # the kernel tree
T={'ARM64_BOARD_CONFIG_HEROLTE','HEROLTE','ARM64_BOARD_CONFIG_A5XELTE','A5XELTE','SWEET','SWEET_HFS'}
F={'ARM64_BOARD_CONFIG_STARLTE','STARLTE','ARM64_BOARD_CONFIG_FRANKEL','FRANKEL','ARM64_BOARD_CONFIG_SWEET','HAKIOS_DEVICE_IS_DREAM2LTE','HAKIOS_DEVICE_IS_GREATLTE'}
def ev(e):
    e=re.sub(r'/\*.*?\*/|//.*','',e)
    names=set(re.findall(r'[A-Za-z_]\w*',e))-{'defined'}
    if not names or not names<=T|F: 
        # partially known: only decide when a known-false and / known-true or settles it
        s=re.sub(r'defined\s*\(?\s*(\w+)\s*\)?',lambda m:'1' if m[1] in T else '0' if m[1] in F else 'U',e)
        s=re.sub(r'\b(?!U\b)[A-Za-z_]\w*(\s*\([^()]*\))?','U',s)
        out=[]
        for u in '01':
            try: out.append(bool(eval(s.replace('U',u).replace('&&',' and ').replace('||',' or ').replace('!=','<>').replace('!',' not ').replace('<>','!='))))
            except Exception: return None
        return out[0] if out[0]==out[1] and s.count('U')<2 else None
    s=re.sub(r'defined\s*\(?\s*(\w+)\s*\)?',lambda m:str(m[1] in T),e)
    s=re.sub(r'\b(\w+)\b',lambda m:m[1] if m[1] in('True','False') or m[1].isdigit() else str(m[1] in T),s)
    try: return bool(eval(s.replace('&&',' and ').replace('||',' or ').replace('!',' not ')))
    except Exception: return None
def active(txt):
    txt=re.sub(r'\\\n',' ',txt); st=[]; out=[]
    for l in txt.split('\n'):
        m=re.match(r'\s*#\s*(ifdef|ifndef|if|elif|else|endif)\b(.*)',l)
        if m:
            k,e=m[1],m[2]
            if k in('if','ifdef','ifndef'):
                v=ev(e) if k=='if' else ev('defined('+(e.split() or ['?'])[0]+')')
                if k=='ifndef' and v is not None: v=not v
                st.append([v, v is True])
            elif k=='elif' and st:
                if st[-1][1]: st[-1][0]=False
                else: v=ev(e); st[-1]=[v,v is True]
            elif k=='else' and st:
                p=st[-1]; st[-1]=[False if p[1] else (True if p[0] is False else None),p[1]]
            elif k=='endif' and st: st.pop()
            continue
        if all(s[0] is not False for s in st): out.append(l)
    return '\n'.join(out)
def clean(t): return re.sub(r'__attribute__\s*\(\((?:[^()]|\([^()]*\))*\)\)|__printflike\([^()]*\)|__unused\b',' ',re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"',' ',t,flags=re.S))
files=[]
for c in root.glob('*/conf/files*'):
    for l in c.read_text(errors='replace').split('\n'):
        w=l.split()
        if len(w)>=2 and re.search(r'\.(c|cpp|s)$',w[0]) and 'scion_frankel' not in l and (root/w[0]).is_file(): files.append(w[0])
files=sorted(set(files))
defre=re.compile(r'^(?:[A-Za-z_][\w \t\*]*[ \t\*])?([a-z_]\w+)\([^;{}]*\)[^;{}]*\{',re.M)
vre=re.compile(r'^(?!extern|static|typedef|return)[A-Za-z_][\w \t\*\(\)]*?[ \*]\(?(\w+)(?:\[[^\]]*\])*\)?\s*(?:=[^;]*)?;',re.M)
allt,act={},{}
alldef,actdef=collections.defaultdict(set),set()
for f in files:
    t=(root/f).read_text(errors='replace'); a=clean(active(t)); c=clean(t); act[f]=a
    if f.endswith('.s'):
        for m in re.findall(r'(?:LEXT|EXT|_)\(?_?(\w+)\)?',a): actdef.add(m)
    for r in (defre,vre):
        for m in r.findall(c): alldef[m].add(f)
        for m in r.findall(a): actdef.add(m)
lost={s for s in alldef if s not in actdef and len(s)>5}
print(len(files),'files;',len(lost),'symbols gone from an S7 build')
tok=re.compile(r'\b[a-z_]\w+\b')
for f in files:
    if not re.search(r'sweet|hero|starl|dream|hakios|Sweet|Hero|Starb|STARLTE|A5XELTE',(root/f).read_text(errors='replace')): continue
    u=set()
    for l in act[f].split('\n'):
        if re.match(r'\s*extern\b',l) or re.match(r'\s*#',l): continue
        u|=set(tok.findall(l))&lost
    u={s for s in u if re.search(r'\b'+s+r'\s*(\(|[;=,\)\[<>&|?+\-*/])',act[f]) and re.search(r'sweet|hero|starl|dream|hakios|exynos|star|sm3',s)}
    if u: print(f,'->',' '.join(sorted(u)))
print('== C++ methods defined only outside an S7 build')
mre=re.compile(r'^(?:[\w\*& ]+[\s\*&])?(\w+)::(~?\w+)\s*\([^;{}]*\)[^;{}]*\{',re.M)
A,B=set(),set()
for f in files:
    if f.endswith('.cpp'):
        A|=set(mre.findall(clean((root/f).read_text(errors='replace')))); B|=set(mre.findall(act[f]))
hdr=''.join(clean(active(h.read_text(errors='replace'))) for d in('iokit/Kernel','iokit/IOKit') for h in (root/d).rglob('*.h'))
for c,m in sorted(A-B):
    own=''.join(act[f] for f in files if f.endswith('.cpp') and re.search(r'class\s+'+c+r'\b',act[f]))
    src=own or hdr
    b=re.search(r'class\s+'+c+r'\b[^;{]*\{(.*?)\n\};',src,re.S)
    if b and re.search(r'\b'+re.escape(m)+r'\s*\(',b[1]): print(' ',c+'::'+m)
print('== starts by itself in an S7 build (STARTUP in the port\'s own drivers)')
for f in files:
    if re.search(r'hakios|starlte|dream|sweet|Sweet|Starb',f):
        for l in act[f].split('\n'):
            if re.match(r'\s*STARTUP\w*\(',l): print(' ',f,l.strip()[:110])
port=re.compile(r'hakios|starlte|dream|sweet|Sweet|Starb|hero|Hero|frankel')
print('== functions defined twice in an S7 build')
nst=re.compile(r'^((?:[A-Za-z_][\w \t\*]*[ \t\*\n])?)([a-z_]\w+)\([^;{}]*\)[^;{}()]*\{',re.M)
kw={'if','for','while','switch','return','sizeof','defined'}
twice=collections.defaultdict(set)
for f in files:
    if f.endswith('.s') or 'optional' in f: continue
    for m in nst.finditer(act[f]):
        if m[2] not in kw and not re.search(r'\bstatic\b|\bSTATIC\b',m[1]) and '::' not in m[0]: twice[m[2]].add(f)
for n,w in sorted(twice.items()):
    if len(w)>1 and any(port.search(f) for f in w): print(' ',n,sorted(w))
print('== called by the port, declared, defined nowhere in an S7 build')
decl=re.compile(r'^\s*(?!static|return|else|typedef|#)(?:extern\s+)?[A-Za-z_][\w \t\*]*?[ \t\*]([a-z_]\w+)\s*\([^;{}]*\)\s*(?:__\w+[^;]*)?;',re.M)
protos=set()
for d in('bsd','osfmk','iokit','pexpert','libkern'):
    for h in (root/d).rglob('*.h'):
        if port.search(h.name): protos|=set(decl.findall(clean(active(h.read_text(errors='replace')))))
for f in files:
    if port.search(f):
        for l in act[f].split('\n'):
            if re.match(r'\s*extern\b',l): protos|=set(decl.findall(l))
hdef=set()
for d in('bsd','osfmk','iokit','pexpert','libkern'):
    for h in (root/d).rglob('*.h'):
        t=h.read_text(errors='replace')
        hdef|=set(re.findall(r'#\s*define\s+(\w+)\(',t))|set(re.findall(r'^\s*(?:[\w \t\*]*[ \t\*])?([a-z_]\w+)\([^;{}]*\)\s*\{',t,re.M))
for f in files:
    if port.search(f) or port.search(act[f]):
        u={m for m in re.findall(r'\b([a-z_]\w+)\s*\(','\n'.join(x for x in act[f].split('\n') if not re.match(r'\s*extern\b',x))) if m not in('volatile','kernelAddress') and m in protos and m not in actdef and m not in hdef and m not in alldef.keys()-lost}
        if u: print(' ',f,'->',' '.join(sorted(u)))
