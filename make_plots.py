import matplotlib;matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"]="DejaVu Sans"
import lab2_sim as L2, lab3_sim as L3

def draw(data,mechs,labels,key,xl,yl,fn,log=False):
    plt.figure(figsize=(6,3.6))
    for m in mechs:plt.plot(list(data),[data[x][m][key][0] for x in data],marker="o",label=labels[m])
    plt.xlabel(xl);plt.ylabel(yl);plt.legend();plt.grid(alpha=.3)
    if log:plt.yscale("log")
    plt.tight_layout();plt.savefig(fn,dpi=150);plt.close()

n2={"central":"Централизованная","cnp":"Контрактная сеть","deleg":"Делегирование"}
loads={M:L2.agg(M=M) for M in (10,20,40,60)}
sizes={N:L2.agg(N=N) for N in (5,10,20,40)}
draw(loads,L2.mechs,n2,"msgs","Число зон","Число сообщений","lab2_msgs_vs_zones.png",True)
draw(sizes,L2.mechs,n2,"msgs","Число отрядов","Число сообщений","lab2_msgs_vs_squads.png",True)
draw(loads,L2.mechs,n2,"resp","Число зон","Среднее время до начала работ, мин","lab2_resp_vs_zones.png")

n3={"base":"До (FCFS)","arb":"После (механизм)"}
scar={s:L3.agg(scarcity=s) for s in (1.0,0.7,0.5)}
gr={g:L3.agg(gfrac=g) for g in (0.0,0.3,0.6)}
draw(scar,["base","arb"],n3,"done","Запас ресурса, доля от потребности","Доля выполненных задач","lab3_done_vs_scarcity.png")
draw(scar,["base","arb"],n3,"wwait","Запас ресурса, доля от потребности","Взвеш. время ожидания, мин","lab3_wait_vs_scarcity.png")
draw(gr,["base","arb"],n3,"crit_viol","Доля жадных отрядов","Нарушения SLA критичных зон","lab3_sla_vs_greedy.png")
print("Графики сохранены")
