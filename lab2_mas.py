
import random, math, statistics as st
SP=['fire','medical','structural']
class Sq:
    def __init__(s,i,r):
        s.id=i;s.spec=set(r.sample(SP,r.choice([1,2])));s.pers=r.randint(4,12);s.speed=r.uniform(1.5,3.5)
        s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.stock=r.randint(15,30);s.state='AVAILABLE';s.task=None;s.t=0;s.busy=0
class Task:
    def __init__(s,i,r,T):
        s.id=i;s.arr=r.randint(0,T);s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.vic=r.randint(2,20)
        s.dang=r.randint(1,5);s.need=r.choice(SP);s.res=r.randint(3,10);s.pr=s.vic*s.dang
        s.work=s.vic*r.uniform(1.5,3);s.start=None;s.done=None
def d(a,b):return math.hypot(a.x-b.x,a.y-b.y)
def eta(q,t):return d(q,t)/q.speed
def feasible(q,t):return q.state=='AVAILABLE' and t.need in q.spec
def run(mech,seed,N=10,M=30,T=120,fail=False):
    r=random.Random(seed);sq=[Sq(i,r) for i in range(N)];tasks=[Task(i,r,T) for i in range(M)]
    pool=N*8;msgs=0;evals=0;t=0;pend=[];r2=random.Random(seed+999);nextTry={}
    while t<3000:
        for k in tasks:
            if k.arr==t:pend.append(k);msgs+=1
        if fail and t==40:
            for q in sq[:2]:
                if q.task:pend.append(q.task);q.task=None
                q.state='UNAVAILABLE';msgs+=2
        for k in sorted(pend,key=lambda k:-k.pr):
            if nextTry.get(k.id,0)>t:continue
            av=[q for q in sq if q.state=='AVAILABLE'];best=None
            if mech=='central':
                c=[q for q in av if feasible(q,k)];evals+=len(c)
                if not c:continue
                best=min(c,key=lambda q:eta(q,k));msgs+=2
            elif mech=='cnp':
                c=[q for q in av if feasible(q,k)]
                if not c:continue
                msgs+=len(av)+len(c);evals+=len(c)
                best=min(c,key=lambda q:eta(q,k)+0.5*max(0,k.res-q.stock));msgs+=2
            else:
                nextTry[k.id]=t+5
                cur=min(sq,key=lambda q:d(q,k));hops=0;vis=set();evals+=1
                while hops<4 and cur.id not in vis:
                    vis.add(cur.id)
                    if feasible(cur,k) and r2.random()>0.05:best=cur;msgs+=1;break
                    nb=[q for q in sq if q.id not in vis]
                    if not nb:break
                    msgs+=2;evals+=1;cur=min(nb,key=lambda q:d(q,cur));hops+=1
            if best:
                need=max(0,k.res-best.stock);msgs+=2
                if need>pool:nextTry[k.id]=t+10;continue
                pool-=need;best.stock+=need-k.res
                pend.remove(k);best.task=k;best.t=eta(best,k);best.state='MOVING'
        for q in sq:
            if q.state=='MOVING':
                q.busy+=1;q.t-=1
                if q.t<=0:q.state='WORKING';q.t=q.task.work;q.task.start=t;msgs+=1
            elif q.state=='WORKING':
                q.busy+=1;q.t-=1
                if q.t<=0:
                    k=q.task;k.done=t;q.x,q.y=k.x,k.y;q.state='AVAILABLE';q.task=None;msgs+=3;pool+=1
        t+=1
        if t>T and not pend and all(q.state in('AVAILABLE','UNAVAILABLE') for q in sq):break
    dn=[k for k in tasks if k.done is not None]
    resp=[k.start-k.arr for k in dn]
    wr=sum((k.start-k.arr)*k.pr for k in dn)/max(1,sum(k.pr for k in dn))
    return dict(makespan=max([k.done for k in dn],default=0),resp=st.mean(resp) if resp else 0,wresp=wr,msgs=msgs,mpt=msgs/M,evals=evals,done=len(dn)/M,util=sum(q.busy for q in sq)/(N*max(1,t)))
mechs=['central','cnp','deleg']
S=30
def agg(**kw):
    out={}
    for m in mechs:
        rs=[run(m,s,**kw) for s in range(S)];out[m]={k:(st.mean(x[k] for x in rs),st.stdev(x[k] for x in rs)) for k in rs[0]}
    return out
