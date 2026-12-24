import json
from copy import deepcopy
from pathlib import Path
from thief import Thief, Mock, config

def run(seed):
    c=config()
    return Thief(c,Mock(c,seed),seed,0)

def fork(agent,case):
    a=deepcopy(agent)
    sense=a.world.sense
    def changed(*args):
        v=sense(*args)
        if case=="关闭据点":
            v["closed"].append(a.base)
        else:
            v["event"]={"OthersNeed":95,"ObserverCount":2,"Urgency":int(case[-2:]),"id":"B"}
        return v
    a.world.sense=changed
    return a.step()

cases=["关闭据点","求助 89","求助 90"]
agent=run(42)
rows=[]
for i in range(72):
    branches=[fork(agent,k) for k in cases]
    rows.append([agent.step(),*branches])
assert [r[0] for r in rows]==list(map(json.loads,Path("thief_log.jsonl").read_text().splitlines()))
counts=[0,0]
for seed in range(100):
    a=run(seed)
    a.step()
    for j,k in enumerate(cases[1:]):
        counts[j]+=fork(a,k)["行动描述"]=="临时帮助"
print(counts, [r["记忆变化"] for r in rows[1]])
data=json.dumps([rows,counts,config(),Path("thief_persona.txt").read_text()],ensure_ascii=False).replace("</","<\\/")
html=(Path("template.html").read_text().replace("PIXEL_JS",Path("pixel.js").read_text()).replace("DATA_HERE",data))

for name in ("demo.html","Autolycus_animated.html"):
    Path(name).write_text(html,encoding="utf8")
