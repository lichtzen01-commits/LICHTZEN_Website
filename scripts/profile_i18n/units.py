import fitz,json,re,sys
SYM=re.compile(r'^[-••▪●\s]+$')
KEEP=re.compile(r'^([A-Z&]{2,4}|[\d.,/ ~]+|R&D|CEO|UV LED|POWER|2D \+ 3D|INNO-CURE 5000|GLASS)$')
def is_sym(s): return 'Wingdings' in s['font'] or 'Symbol' in s['font'] or bool(SYM.match(s['text'] or ' '))
def page_lines(p):
    L=[]
    for b in p.get_text('dict')['blocks']:
        if b['type']!=0: continue
        for l in b['lines']:
            sp=[s for s in l['spans'] if s['text'].strip()]
            while sp and is_sym(sp[0]): sp.pop(0)
            if not sp: continue
            rs=[s for s in sp if not re.search(r'[\U0001F000-\U0001FFFF]',s['text'])] or sp
            r=fitz.Rect(rs[0]['bbox'])
            for s in rs[1:]: r|=fitz.Rect(s['bbox'])
            s0=sp[0]
            L.append({'text':''.join(s['text'] for s in sp).strip(),'rect':r,'size':s0['size'],'color':s0['color'],
                      'bold':'Bold' in s0['font'] or bool(s0['flags']&16),'lines':[fitz.Rect(r)]})
    # 1) same baseline merge
    out=[]
    for l in L:
        m=None
        for o in out[-6:]:
            if abs(o['rect'].y1-l['rect'].y1)<2.5 and abs(o['size']-l['size'])<0.6 and -1<=l['rect'].x0-o['rect'].x1<l['size']*1.3 and len(o['lines'])==1:
                m=o;break
        if m:
            sep='' if re.match(r'^[.,)]',l['text']) or m['text'].endswith('.') and re.match(r'^\d+\.$',m['text']) is None and False else ' '
            if re.match(r'^[.,)]',l['text']) or re.match(r'^\d+$',m['text']) and l['text']=='.': sep=''
            if re.match(r'^\d+\.?$',m['text'].split()[-1]) and m['text'].endswith('.') : sep=' '
            if m['text'].endswith(' C') and l['text'][:1].islower(): sep=''
            m['text']+=sep+l['text']; m['rect']|=l['rect']; m['lines'][0]|=l['rect']
        else: out.append(l)
    # 2) paragraph merge
    res=[]
    for l in out:
        c=res[-1] if res else None
        if c and abs(l['rect'].x0-c['rect'].x0)<6 and -2<=l['rect'].y0-c['rect'].y1<l['size']*0.9 and abs(l['size']-c['size'])<0.6 \
           and (l['text'][:1].islower() or c['text'].endswith(' of') or re.search(r'[-,&(]$',c['text']) or l['text'][:1] in '&(' and not l['text'].startswith('(management')):
            sep='' if re.search(r'[a-z]-$',c['text']) and c['text'].endswith('reli') is False else ' '
            if re.search(r'(reli|manageme)$',c['text']): sep=''
            c['text']+=sep+l['text']; c['rect']|=l['rect']; c['lines'].append(l['rect'])
        else: res.append(l)
    for u in res: u['text']=re.sub(r'\s+',' ',u['text']).strip()
    return res
if __name__=='__main__':
    d=fitz.open(sys.argv[1]); uniq=[]
    for p in d:
        for u in page_lines(p):
            if KEEP.match(u['text']) or u['text'] in uniq: continue
            uniq.append(u['text'])
    json.dump(uniq,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
    for i,t in enumerate(uniq): print(i,t)
