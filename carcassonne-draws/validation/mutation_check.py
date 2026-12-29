import sys, json, copy, random
from collections import Counter
from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))   # usage: mutation_check.py trace.jsonl ...
import reference_engine as R
rnd=random.Random(1)
games=[json.loads(l) for f in sys.argv[1:] for i,l in zip(range(100),open(f))]
def turn(g,pred=lambda t:True):
    c=[t for t in g['turns'] if not t.get('unplaceable') and pred(t)]
    return rnd.choice(c) if c else None
def m_score(g): t=turn(g); t['scores'][rnd.randrange(3)]+=rnd.choice([-1,1])
def m_supply(g): t=turn(g); t['supply'][rnd.randrange(3)]+=1
def m_claim_drop(g): t=turn(g,lambda t:len(t['claimable'])>0 ); c=[x for x in t['claimable'] if x!=t['meeple']]; 
def m_claimable_drop(g):
    t=turn(g,lambda t:t['claimable']); t['claimable'].pop(rnd.randrange(len(t['claimable'])))
def m_claimable_add(g):
    def missing(t): return [list(n) for n in R.ORIENT[t['tile']][t['edges']].by_name if list(n) not in t['claimable']]
    t=turn(g,missing); t['claimable'].append(rnd.choice(missing(t)))
def m_farm(g): g['farm'][rnd.randrange(3)]+=3
def m_final(g): g['final'][rnd.randrange(3)]+=1
def m_nlegal(g): turn(g)['n_legal']+=rnd.choice([-1,1])
def m_shift(g): turn(g)['x']+=1
def m_seat(g): t=turn(g); t['seat']=(t['seat']+1)%3
def m_unpl(g):
    i=rnd.randrange(71); g['turns'][i]={'tile':g['turns'][i]['tile'],'unplaceable':True}
def m_letter(g): t=turn(g,lambda t:t['tile']!='U'); t['tile']='U'
def m_drop(g): g['turns'].pop()
def m_rotate(g):
    t=turn(g,lambda t:len(set(t['edges']))>1); e=t['edges']; t['edges']=e[1:]+e[0]
def m_barred(g):
    def missing(t): return t['supply'][t['seat']]>0 and t['meeple'] is None and [list(n) for n in R.ORIENT[t['tile']][t['edges']].by_name if list(n) not in t['claimable']]
    t=turn(g,missing)
    if t is None: return False
    t['meeple']=rnd.choice(missing(t))
print("TRACE CORRUPTIONS (one per game)")
for name,f in list(globals().items()):
    if not name.startswith('m_') or name=='m_claim_drop': continue
    n=det=0; types=Counter()
    for g in games:
        h=copy.deepcopy(g)
        if f(h) is False: continue
        n+=1; bad=R.GameChecker(h).run()[3]
        det+=bool(bad)
        if bad: types[bad[0][0]]+=1
    print(f"  {name:16} detected {det}/{n}  first reported as {dict(types)}")
print("RULE MUTANTS of the reference (games of the sample that expose each)")
import contextlib
@contextlib.contextmanager
def patch(o,a,v):
    old=getattr(o,a); setattr(o,a,v)
    try: yield
    finally: setattr(o,a,old)
V=R.Board.value; CT=R.Board.cities_touching; MJ=R.majority; FE=R.Board.feature; CL=R.Board.claimable; PN=R.Board.pennants
def two(self,k,n,c): return 2 if k=='city' and c and len({q[:2] for q in n})==2 else V(self,k,n,c)
def segs(self,k,n,c): return V(self,k,n,c)+((len(n)-len({q[:2] for q in n}))*(2 if k=='city' and c else 1) if k in('city','road') else 0)
def openc(self,n):
    out=set()
    for x,y,i in n:
        t=self.tiles[x,y]
        for p in t.segs[i].touches: out.add(self.feature(x,y,t.by_port[p])[0])
    return out
def dedupseg(self,n):
    out=[]
    for x,y,i in n:
        t=self.tiles[x,y]
        for p in t.segs[i].touches:
            c,cl=self.feature(x,y,t.by_port[p])
            if cl: out.append(c)
    return out
def ownok(self,x,y): return {s.name for i,s in enumerate(self.tiles[x,y].segs) if s.kind!='field' or True and not self.meeples_in(self.feature(x,y,i)[0])}
muts=[('2-tile city = 2',R.Board,'value',two),('tile counted per segment',R.Board,'value',segs),
 ('ties: nobody scores',R,'majority',lambda m:(lambda w:w if len(w)==1 else [])(MJ(m))),
 ('ties: lowest seat only',R,'majority',lambda m:MJ(m)[:1]),
 ('any meeple shares',R,'majority',lambda m:sorted({q[0] for q in m})),
 ('fields count unfinished cities',R.Board,'cities_touching',openc),
 ('city counted per contact',R.Board,'cities_touching',dedupseg),
 ('pennants ignored',R.Board,'pennants',lambda s,n:0)]
def run(): 
    c=Counter(); k=0
    for g in games:
        b=R.GameChecker(copy.deepcopy(g)).run()[3]; k+=bool(b)
        if b: c[b[0][0]]+=1
    return k,dict(c)
print('  unmodified',run())
for n,o,a,v in muts:
    with patch(o,a,v): print(f"  {n:32}",run())
# tile-table mutants: field touch / field split errors
for L in 'DJKLSOPQ':
    rows=R.ORIENT[L]
    saved={e:t for e,t in rows.items()}
    for e,t in saved.items():
        cityp=[p for s in t.segs if s.kind=='city' for p in s.ports][:1]
        s2=[R.Seg(s.kind,s.ports,(() if s.touches else cityp) if s.kind=='field' else ()) for s in t.segs]
        rows[e]=R.Tile(L,e,s2,t.pennants)
    print(f"  tile {L}: field/city contact inverted ",run()); rows.update(saved)
