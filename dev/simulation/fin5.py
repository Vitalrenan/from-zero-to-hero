import random, sys, statistics as st
from ref import KT
MODE=sys.argv[-1]
if MODE=='easy3':
    _n=KT.next_levels
    KT.next_levels=lambda k,d:['medium','hard','easy'] if k.right_days>=2 and not k.mastered else _n(k,d)
if MODE=='keep':
    _e=KT.end_day
    def _k(k,d):
        b=k.right_days;_e(k,d);k.right_days=max(b,k.right_days)
    KT.end_day=_k
if MODE=='notime':
    _a=KT.answer
    KT.answer=lambda k,d,l,r,pace='normal',place='review':_a(k,d,l,r,'normal',place)
if MODE=='one':
    _n=KT.next_levels
    KT.next_levels=lambda k,d:_n(k,d)[:1] if k.right_days>=2 else _n(k,d)
    import inspect,ref;src=inspect.getsource(ref.KT.end_day)
L=("easy","medium","hard")
P={'solid':(.97,.92,.85),'slow':(.95,.90,.80),'memorizer':(.95,.40,.25),'guesser':(.25,)*3,'clicker':(.25,)*3}
W={'learner':(.6,.5),'weak':(.4,.35)}      # (knows after class, learns from a wrong answer)
class S:                                     # one student on one KT
    def __init__(s,kind):
        s.kind=kind;s.kn=random.random()<W.get(kind,(1,0))[0];s.hs=4;s.last=0;s.seen=set()
    def forget(s,day):
        if s.kind in W and s.kn and random.random()>2**(-(day-s.last)/s.hs):s.kn=False
        s.last=day
    def ans(s,lv):
        i=L.index(lv);r=random.lognormvariate(0,.45)
        if s.kind in W:
            ok=random.random()<((.95,.88,.78)[i] if s.kn else .25)
            if not ok and random.random()<W[s.kind][1]:s.kn=True
        elif s.kind=='answers':ok=random.random()<(.95 if lv in s.seen else .35);s.seen.add(lv)
        else:ok=random.random()<P[s.kind][i]
        if s.kind=='clicker':r=random.uniform(.08,.28)
        if s.kind=='slow':r=random.uniform(2.6,4)
        return ok,"fast" if r<.3 else "slow" if r>2.5 else "normal"
    def done(s,ok):s.hs=s.hs*1.8 if ok else max(3,s.hs*.7)
def review(k,s,day):
    s.forget(day);all_ok=True;lv=k.next_levels(day)
    for l in lv:
        ok,pace=s.ans(l);k.answer(day,l,ok,pace);all_ok&=ok
    k.end_day(day);s.done(all_ok);return len(lv)
def types(kind,N,H=60):
    R=[]
    for _ in range(N):
        k=KT();s=S(kind);k.answer(0,"easy",s.ans("easy")[0],place="class");n=1;due=1
        for day in range(1,H+1):
            if day<due:continue
            n+=review(k,s,day);due=day+k.wait
            if k.mastered:R.append((day,n,s.kn));break
    w=lambda x:100*sum(r[0]<=x for r in R)/N
    print(f"{kind:9} d14 {w(14):5.1f} d30 {w(30):5.1f} d60 {w(60):5.1f} median day {st.median(r[0] for r in R) if R else '-'} questions {st.median(r[1] for r in R) if R else '-'}"+(f" really knows {100*sum(r[2] for r in R)/len(R):.0f}%" if kind in W else ''))
def course(kind,K,limit,per=6,H=400):
    kts=[];tot=0;read=None
    for day in range(1,H+1):
        asked=0
        for x in sorted((x for x in kts if x[2]<=day),key=lambda x:x[0].recall(day)):
            if asked+len(x[0].next_levels(day))>limit:break
            asked+=review(x[0],x[1],day);x[2]=day+x[0].wait
        tot+=asked
        if len(kts)<K and asked<=limit*.7:
            for _ in range(min(per,K-len(kts))):
                k=KT();s=S(kind);s.last=day;k.answer(day,"easy",s.ans("easy")[0],place="class");kts.append([k,s,day+1])
            if len(kts)==K:read=day
        if sum(1 for x in kts if x[0].mastered)>=.9*K:return read or day,day,tot
    return read or H,H,tot
random.seed(21)
if sys.argv[1]=='types':
    for kind in sys.argv[2].split(','):print(MODE,end=' ');types(kind,4000)
else:
    K,lim=int(sys.argv[2]),int(sys.argv[3])
    for kind in('solid','learner'):
        R=[course(kind,K,lim) for _ in range(8 if K<100 else 4)];md=lambda i:st.median(r[i] for r in R)
        print(f"{kind:7} {K:3} KTs {lim} a day: classes read day {md(0):.0f}, 90% mastered day {md(1):.0f}, {md(2):.0f} questions ({md(2)/K:.0f} per KT, {md(2)/md(1):.0f} a day)")
