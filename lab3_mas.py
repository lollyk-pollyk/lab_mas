import random, math, statistics as st
SP=['fire','medical','structural']
CAP=500;SLA=45;AGE=30
class Sq:
    def __init__(s,i,r,greedy):
        s.id=i;s.spec=set(r.sample(SP,r.choice([1,2])));s.speed=r.uniform(1.5,3.5)
        s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.stock=0;s.state='AVAILABLE';s.task=None;s.t=0
        s.greedy=greedy;s.rep=1.0;s.mult=r.uniform(1.8,2.5) if greedy else 1.0;s.over=0
class Task:
    def __init__(s,i,r,T):
        s.id=i;s.arr=r.randint(0,T);s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.vic=r.randint(2,20)
        s.dang=r.randint(1,5);s.need=r.choice(SP);s.res=r.randint(3,10);s.pr=s.vic*s.dang
        s.work=s.vic*r.uniform(1.5,3);s.start=None;s.done=None
def d(a,b):return math.hypot(a.x-b.x,a.y-b.y)
def eta(q,t):return d(q,t)/q.speed
def gini(v):
    v=sorted(v);n=len(v);s=sum(v)
    return 0 if n==0 or s==0 else sum((2*i-n+1)*x for i,x in enumerate(v))/(n*s)
def run(mech,seed,N=10,M=30,T=120,scarcity=0.7,gfrac=0.3,rep_on=True,neg_on=True,clip=True):
    r=random.Random(seed)
    gset=set(r.sample(range(N),int(round(N*gfrac))))
    sq=[Sq(i,r,i in gset) for i in range(N)];tasks=[Task(i,r,T) for i in range(M)]
    total=sum(k.res for k in tasks);pool=int(scarcity*total);pool0=pool
    minpool=pool;msgs=0;t=0;pend=[];nxt={};granted=0;sla_bad=0;overdraw=0;sanc=0;negot=0;donated=0
    while t<CAP:
        for k in tasks:
            if k.arr==t:pend.append(k);msgs+=1
        used=set()
        if mech=='base':
            order=sorted(pend,key=lambda k:k.arr)
            for k in order:
                if nxt.get(k.id,0)>t:continue
                c=[q for q in sq if q.state=='AVAILABLE' and k.need in q.spec and q.id not in used]
                if not c:continue
                q=min(c,key=lambda q:eta(q,k));msgs+=2
                want=max(0,math.ceil(k.res*q.mult)-q.stock);msgs+=2
                if want>pool:
                    nxt[k.id]=t+10;continue
                pool-=want;q.stock+=want;granted+=want;used.add(q.id)
                pend.remove(k);q.task=k;q.t=eta(q,k);q.state='MOVING'
        else:
            cand=[]
            for k in pend:
                c=[q for q in sq if q.state=='AVAILABLE' and k.need in q.spec]
                if not c:continue
                q=min(c,key=lambda q:eta(q,k)/max(q.rep,.3))
                score=k.pr*(1+(t-k.arr)/AGE)*q.rep
                cand.append((score,k,c))
            cand=[x for x in cand if nxt.get(x[1].id,0)<=t]
            cand.sort(key=lambda x:-x[0])
            for score,k,c in cand:
                c=[q for q in c if q.id not in used]
                if not c:continue
                q=min(c,key=lambda q:eta(q,k)/max(q.rep,.3));msgs+=2
                asked=max(0,math.ceil(k.res*q.mult)-q.stock)
                need=max(0,k.res-q.stock);msgs+=2
                over=asked>1.2*need+1e-9
                want=need if (clip and (q.rep<1 or over)) else asked
                if want>pool and neg_on:
                    donors=[o for o in sq if o is not q and o.state=='AVAILABLE' and o.stock>0]
                    for o in sorted(donors,key=lambda o:-o.stock):
                        if want<=pool:break
                        g=o.stock;o.stock=0;pool+=g;donated+=g;msgs+=2;negot+=1
                    if want>pool:want=need
                if want>pool:
                    nxt[k.id]=t+3;continue
                if over and rep_on:
                    q.rep=max(.3,q.rep*0.8);q.over+=1;sanc+=1;msgs+=1
                pool-=want;q.stock+=want;granted+=want;used.add(q.id)
                pend.remove(k);q.task=k;q.t=eta(q,k);q.state='MOVING'
        for q in sq:
            if q.state=='MOVING':
                q.t-=1
                if q.t<=0:
                    q.state='WORKING';q.t=q.task.work;q.task.start=t;q.stock=max(0,q.stock-q.task.res);msgs+=1
            elif q.state=='WORKING':
                q.t-=1
                if q.t<=0:
                    k=q.task;k.done=t;q.x,q.y=k.x,k.y;q.state='AVAILABLE';q.task=None;msgs+=3
                    if mech!='base' and q.stock>0:
                        pool+=q.stock;q.stock=0;msgs+=1
                        if q.over==0 or True:q.rep=min(1,q.rep+0.05) if rep_on else 1
        minpool=min(minpool,pool);t+=1
        if t>T and not pend and all(q.state=='AVAILABLE' for q in sq):break
    waits=[(k.start if k.start is not None else CAP)-k.arr for k in tasks]
    crit=[w for k,w in zip(tasks,waits) if k.dang>=4]
    sv=[k for k in tasks if k.done is not None]
    wr=sum(w*k.pr for k,w in zip(tasks,waits))/sum(k.pr for k in tasks)
    hoard=sum(q.stock for q in sq)
    return dict(done=len(sv)/M,wait=st.mean(waits),wwait=wr,gini=gini(waits),
        crit_viol=sum(1 for w in crit if w>SLA)/max(1,len(crit)),hoard=hoard/max(1,granted),
        msgs=msgs,mpt=msgs/M,sanc=sanc,overdraw=int(minpool<0),
        served_hi=(sum(1 for k in sv if k.dang>=4)/max(1,sum(1 for k in tasks if k.dang>=4))),
        )
S=30
def agg(mechs=('base','arb'),**kw):
    out={}
    for m in mechs:
        rs=[run(m,s,**kw) for s in range(S)];out[m]={k:(st.mean(x[k] for x in rs),st.stdev(x[k] for x in rs)) for k in rs[0]}
    return out


if __name__=="__main__":
    print("Лаб. 3: запас 70%, 30% жадных отрядов, 30 запусков")
    res=agg()
    keys=[("done","Доля выполненных"),("wait","Среднее ожидание, мин"),("wwait","Взвеш. ожидание, мин"),("gini","Джини по ожиданию"),("crit_viol","Нарушение SLA критичных"),("hoard","Накопленный ресурс"),("overdraw","Превышений запаса"),("mpt","Сообщений на задачу"),("sanc","Санкций")]
    print("%-28s%14s%14s"%("Показатель","До","После"))
    for k,n in keys:print("%-28s%14.2f%14.2f"%(n,res["base"][k][0],res["arb"][k][0]))