import matplotlib;matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"]="DejaVu Sans"
import lab2_mas as L2, lab3_mas as L3, lab4_mas as L4
import numpy as np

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


nom=L4.base()
A4={s:(L4.agg(s,False),L4.agg(s,True)) for s in L4.SCEN}
short=["Ложные\nзаявки","Накопление\nресурса","Агент ресурсов\nнедоступен","Неверная\nспециализация","Цикл\nпередачи","Дубли\nназначений"]

def bars(key,yl,fn):
    x=np.arange(len(L4.SCEN));w=0.27
    plt.figure(figsize=(8,4))
    plt.bar(x-w,[nom[key][0]]*len(x),w,label="Норма")
    plt.bar(x,[A4[s][0][key][0] for s in L4.SCEN],w,label="Без защит")
    plt.bar(x+w,[A4[s][1][key][0] for s in L4.SCEN],w,label="С защитами")
    plt.xticks(x,short,fontsize=8);plt.ylabel(yl);plt.legend();plt.grid(axis="y",alpha=.3)
    plt.tight_layout();plt.savefig(fn,dpi=150);plt.close()

bars("wwait","Взвеш. ожидание, мин","lab4_wait.png")
bars("sla","Доля критичных зон с нарушением SLA","lab4_sla.png")

ps=(0.1,0.3,0.5)
fig,ax=plt.subplots(2,3,figsize=(10,5.5))
for a,s in zip(ax.flat,L4.SCEN):
    a.plot(ps,[L4.agg(s,False,p)["wwait"][0] for p in ps],marker="o",label="Без защит")
    a.plot(ps,[L4.agg(s,True,p)["wwait"][0] for p in ps],marker="o",label="С защитами")
    a.set_title(L4.NAMES[s],fontsize=8);a.set_xlabel("Интенсивность p",fontsize=8);a.grid(alpha=.3)
ax[0][0].legend(fontsize=7);ax[0][0].set_ylabel("Взвеш. ожидание, мин")
plt.tight_layout();plt.savefig("lab4_intensity.png",dpi=150);plt.close()

print("Графики сохранены")

