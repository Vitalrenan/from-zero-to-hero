import random, sys, statistics as st
from mastery import KT
P={'solid':(.97,.92,.85),'slow':(.95,.90,.80),'memorizer':(.95,.40,.25),'guesser':(.25,)*3,'clicker':(.25,)*3}
L=("easy","medium","hard")
def run(kind,exams,H=60):
    k=KT();known=random.random()<.6;hs=4;last=0;n=0;seen=set();got=None
    def ask(day,lv,place,new=False):
        nonlocal known,n
        i=L.index(lv);r=random.lognormvariate(0,.45);n+=1
        if kind=='learner':
            ok=random.random()<((.95,.88,.78)[i] if known else .25)
            if not ok and random.random()<.5:known=True
        elif kind=='answers':ok=random.random()<(.35 if new or lv not in seen else .95);seen.add(lv)
        else:ok=random.random()<P[kind][i]
        if kind=='clicker':r=random.uniform(.08,.28)
        if kind=='slow':r=random.uniform(2.6,4)
        k.answer(day,lv,ok,"fast" if r<.3 else "slow" if r>2.5 else "normal",place);return ok
    ask(0,"easy","class");due=1;at={}
    for day in range(1,H+1):
        ex=day in exams
        if day>=due or ex:
            if kind=='learner' and known and random.random()>2**(-(day-last)/hs):known=False
            last=day
            if ex:ok=ask(day,"medium","exam",True)
            else:
                lv=("easy","medium") if k.recall(day)<.5 else((random.choice(("medium","hard")),) if k.mastered else("medium","hard"))
                ok=all([ask(day,l,"review") for l in lv])
            k.end_day(day);hs=hs*1.8 if ok else max(3,hs*.7);due=day+k.wait
            if k.mastered and not got:got=(day,n,known)
        if day in(14,30,60):at[day]=(got is not None,k.status(day)=="mastered")
    return got,at
for kind in sys.argv[1].split(','):
    for exams in((),(20,45)):
        random.seed(11);N=3000;R=[run(kind,exams) for _ in range(N)];g=[r[0] for r in R if r[0]]
        f=lambda d,j:100*sum(r[1][d][j] for r in R)/N
        print(f"{kind:9} {'exams d20,d45' if exams else 'review only  '} reached mastered by d14/30/60: {f(14,0):5.1f} {f(30,0):5.1f} {f(60,0):5.1f} | mastered and fresh on d60 {f(60,1):5.1f} | median day {st.median(x[0] for x in g) if g else '-'} questions {st.median(x[1] for x in g) if g else '-'}"+(f" | really knows {100*sum(x[2] for x in g)/len(g):.0f}%" if kind=='learner' and g else ''))
