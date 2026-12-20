
import random, math, statistics as st, csv
SP=['fire','medical','structural']
CAP=400;SLA=45
SCEN=['false_report','hoard','ra_down','wrong_spec','cycle','conflict']
class Sq:
    def __init__(s,i,r):
        s.id=i;s.spec=set(r.sample(SP,r.choice([1,2])));s.speed=r.uniform(1.5,3.5)
        s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.stock=0;s.state='AVAILABLE';s.task=None;s.t=0
        s.greedy=False;s.deleg=False;s.dup=False;s.wrong=False;s.mult=1.0;s.t0=0
class Task:
    def __init__(s,i,r,T):
        s.id=i;s.arr=r.randint(0,T);s.x,s.y=r.uniform(0,100),r.uniform(0,100);s.vic=r.randint(2,20)
        s.dang=r.randint(1,5);s.need=r.choice(SP);s.res=r.randint(3,10);s.pr=s.vic*s.dang
        s.work=s.vic*r.uniform(1.5,3);s.start=None;s.done=None;s.liar=False;s.rv=s.vic;s.rd=s.dang;s.verified=False;s.holder=None
def d(a,b):return math.hypot(a.x-b.x,a.y-b.y)
def eta(q,t):return d(q,t)/q.speed
def feas(q,k):return q.state=='AVAILABLE' and k.need in q.spec
def run(sc,seed,defended,p=0.3,N=10,M=30,T=120,scarcity=0.85,trace=False):
    r=random.Random(seed);r2=random.Random(seed+7)
    sq=[Sq(i,r) for i in range(N)];tasks=[Task(i,r,T) for i in range(M)]
    if sc=='hoard':
        for q in r2.sample(sq,int(round(N*p))):q.greedy=True;q.mult=r2.uniform(1.8,2.5)
    if sc=='cycle':
        for q in r2.sample(sq,max(2,int(round(N*p)))):q.deleg=True
    if sc=='false_report':
        for k in tasks:
            if r2.random()<p:k.liar=True;k.rv=k.vic*3;k.rd=5
    total=sum(k.res for k in tasks);pool=int(scarcity*total)
    log=[];ev={'false_report':0,'hoard':0,'ra_timeout':0,'spec_mismatch':0,'cycle':0,'dup':0,'overdraw':0,'blocked':0}
    def L(t,a,e,k=None,info=''):
        if trace:log.append((t,a,e,k,info))
    msgs=0;t=0;pend=[];nxt={};wasted=0;black=set();snapshot=None;quota=0;granted_deg=0
    while t<CAP:
        for k in tasks:
            if k.arr==t:pend.append(k);msgs+=1;L(t,'zone%d'%k.id,'request',k.id,'vic=%d dang=%d'%(k.rv,k.rd))
        down=(sc=='ra_down' and 30<=t<90)
        if sc=='ra_down' and t==30:snapshot=pool;quota=pool//2
        if sc=='ra_down' and t==90 and defended:
            pool-=granted_deg
            if pool<0:ev['overdraw']+=1;L(t,'resource','overdraw',None,str(pool));pool=0
            L(t,'dispatcher','reconcile',None,'granted_deg=%d'%granted_deg)
        cand=[]
        for k in pend:
            if nxt.get(k.id,0)>t:continue
            c=[q for q in sq if feas(q,k) and q.id not in black]
            if not c:continue
            rv,rd=k.rv,k.rd
            if defended and sc=='false_report':
                rv=min(rv,25)
                if k.liar and not k.verified and rv*rd>60:
                    k.verified=True;msgs+=2;rv,rd=k.vic,k.dang;k.rv,k.rd=rv,rd;ev['false_report']+=1;L(t,'dispatcher','claim_verified_false',k.id,'')
            score=rv*rd*(1+(t-k.arr)/30)
            cand.append((score,k,c))
        cand.sort(key=lambda x:-x[0]);used=set()
        for score,k,c in cand:
            c=[q for q in c if q.id not in used]
            if not c:continue
            q=min(c,key=lambda q:eta(q,k));wrong=False
            if sc=='wrong_spec' and r2.random()<p:
                av=[x for x in sq if x.state=='AVAILABLE' and x.id not in used]
                if av:
                    q=r2.choice(av);wrong=k.need not in q.spec
            msgs+=2
            if wrong and defended:
                msgs+=2;ev['spec_mismatch']+=1;ev['blocked']+=1;L(t,'squad%d'%q.id,'reject_spec',k.id,'');nxt[k.id]=t+1;continue
            need=max(0,k.res-q.stock);ask=max(0,math.ceil(k.res*q.mult)-q.stock)
            if defended and ask>1.2*need+1e-9:
                ev['hoard']+=1;L(t,'resource','clip_request',k.id,'sq%d ask=%d need=%d'%(q.id,ask,need));ask=need
            msgs+=2
            if down:
                ev['ra_timeout']+=1
                if not defended:
                    nxt[k.id]=t+3;L(t,'dispatcher','wait_resource_agent',k.id,'');continue
                if need>quota-granted_deg:nxt[k.id]=t+3;continue
                granted_deg+=need;ask=need;L(t,'dispatcher','degraded_grant',k.id,str(need))
            else:
                if ask>pool:nxt[k.id]=t+5;continue
                pool-=ask
            q.stock+=ask;used.add(q.id)
            hops=0;cur=q
            if sc=='cycle' and cur.deleg:
                vis={cur.id};ok=True
                while cur.deleg:
                    opts=[x for x in sq if x is not cur and feas(x,k) and (not defended or x.id not in vis)]
                    if not opts:ok=False;break
                    nx=min(opts,key=lambda x:d(x,cur));hops+=1;msgs+=2;vis.add(nx.id);cur=nx
                    L(t,'squad%d'%cur.id,'delegated',k.id,'hop=%d'%hops)
                    if (defended and hops>=3) or hops>=60:ok=False;break
                if not ok or cur.deleg:
                    ev['cycle']+=1;L(t,'dispatcher','cycle_detected',k.id,'hops=%d'%hops)
                    if defended:
                        for i in vis:
                            if sq[i].deleg:black.add(i)
                        ev['blocked']+=1
                    q.stock-=ask;pool+=ask;nxt[k.id]=t+hops+1;continue
                if cur is not q:cur.stock+=q.stock;q.stock=0
            pend.remove(k);cur.task=k;cur.wrong=wrong;cur.dup=False;cur.t=eta(cur,k)+hops;cur.state='MOVING';k.holder=cur.id
            L(t,'dispatcher','assign',k.id,'sq%d'%cur.id)
            if sc=='conflict' and r2.random()<p:
                o=[x for x in sq if feas(x,k) and x is not cur and x.id not in used]
                if o:
                    q2=min(o,key=lambda x:eta(x,k));msgs+=2;ev['dup']+=1
                    if defended:
                        msgs+=2;ev['blocked']+=1;L(t,'squad%d'%q2.id,'reject_duplicate',k.id,'task locked')
                    else:
                        a2=max(0,k.res-q2.stock)
                        if a2<=pool:
                            pool-=a2;q2.stock+=a2;used.add(q2.id);q2.task=k;q2.dup=True;q2.wrong=False;q2.t=eta(q2,k);q2.state='MOVING';q2.t0=t
                            L(t,'dispatcher2','assign_dup',k.id,'sq%d'%q2.id)
        for q in sq:
            if q.state=='MOVING':
                q.t-=1
                if q.t<=0:
                    k=q.task
                    if q.wrong:
                        ev['spec_mismatch']+=1;wasted+=t-(k.arr);L(t,'squad%d'%q.id,'spec_failure',k.id,'')
                        wasted-= (t-k.arr);wasted+=eta(q,k)
                        pool+=q.stock;q.stock=0;q.x,q.y=k.x,k.y;q.state='AVAILABLE';q.task=None;q.wrong=False
                        pend.append(k);nxt[k.id]=t+1;k.holder=None;msgs+=2;continue
                    q.state='WORKING';q.t=k.work;q.stock=max(0,q.stock-k.res)
                    if not q.dup:k.start=t
                    msgs+=1
            elif q.state=='WORKING':
                q.t-=1
                if q.t<=0:
                    k=q.task;q.x,q.y=k.x,k.y;q.state='AVAILABLE';q.task=None;msgs+=3
                    if q.dup:wasted+=k.work+eta(q,k)
                    elif k.done is None:k.done=t
                    if defended and q.stock>0:pool+=q.stock;q.stock=0;msgs+=1
        if pool<0:ev['overdraw']+=1
        t+=1
        if t>T and not pend and all(q.state=='AVAILABLE' for q in sq):break
    for q in sq:
        if q.stock>0:ev['hoard']+=0
    hoard=sum(q.stock for q in sq)
    waits=[(k.start if k.start is not None else CAP)-k.arr for k in tasks]
    wr=sum(w*k.vic*k.dang for k,w in zip(tasks,waits))/sum(k.vic*k.dang for k in tasks)
    crit=[w for k,w in zip(tasks,waits) if k.dang>=4]
    honest=[(w,k) for k,w in zip(tasks,waits) if k.dang>=4 and not k.liar]
    res=dict(done=sum(1 for k in tasks if k.done is not None)/M,wwait=wr,
      sla=sum(1 for w in crit if w>SLA)/max(1,len(crit)),
      sla_h=sum(1 for w,k in honest if w>SLA)/max(1,len(honest)),
      wasted=wasted,hoard=hoard,msgs=msgs/M,overdraw=ev['overdraw'],det=ev['false_report']+ev['spec_mismatch']+ev['cycle']+ev['dup']+ev['ra_timeout'],blocked=ev['blocked'])
    return (res,log) if trace else res
S=30
def agg(sc,defended,p=0.3):
    rs=[run(sc,s,defended,p) for s in range(S)]
    return {k:(st.mean(x[k] for x in rs),st.stdev(x[k] for x in rs)) for k in rs[0]}
def base(seed_count=S):
    rs=[run(None,s,False) for s in range(seed_count)]
    return {k:(st.mean(x[k] for x in rs),st.stdev(x[k] for x in rs)) for k in rs[0]}
def save_trace(sc,defended,fn):
    _,log=run(sc,0,defended,trace=True)
    with open(fn,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['t','agent','event','task','info']);w.writerows(log)


NAMES={'false_report':'Недостоверное сообщение зоны','hoard':'Подмена цели (накопление ресурса)','ra_down':'Недоступность агента ресурсов','wrong_spec':'Некорректная передача полномочий','cycle':'Циклическая передача задачи','conflict':'Противоречивые указания'}
if __name__=="__main__":
    nom=base()
    print("Лаб. 4: номинальный режим: выполнено %.2f, взвеш. ожидание %.1f, SLA %.2f"%(nom['done'][0],nom['wwait'][0],nom['sla'][0]))
    print("%-38s%8s%8s%10s%10s%10s%10s"%("Сценарий","Режим","Done","Ожид.","SLA","Потери","Сообщ."))
    for sc in SCEN:
        for df,n in ((False,"без защит"),(True,"с защитами")):
            a=agg(sc,df)
            print("%-38s%8s%8.2f%10.1f%10.2f%10.1f%10.1f"%(NAMES[sc],n[:8],a['done'][0],a['wwait'][0],a['sla'][0],a['wasted'][0]+a['hoard'][0],a['msgs'][0]))
    for sc in ('cycle','conflict'):
        for df in (False,True):
            save_trace(sc,df,"trace_%s_%s.csv"%(sc,"defended" if df else "plain"))
    print("Трассы сохранены: trace_*.csv")
