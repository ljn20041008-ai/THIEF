import json
from pathlib import Path
from thief import Thief, Mock, config

def run(seed):
    c=config()
    return Thief(c,Mock(c,seed),seed,0)

def simulate(agent):
    return [[agent.step()] for _ in range(72)]

rows=simulate(run(42))
assert [r[0] for r in rows]==list(map(json.loads,Path("thief_log.jsonl").read_text().splitlines()))
runs={config()["weather"]["offset"]:rows}
for offset in [18,46,95]:
    c=config()
    c["weather"]["offset"]=offset
    a=Thief(c,Mock(c,42),42,0)
    runs[offset]=simulate(a)
data=json.dumps([runs,config(),Path("thief_persona.txt").read_text()],ensure_ascii=False).replace("</","<\\/")
html=(Path("template.html").read_text().replace("PIXEL_JS",Path("pixel.js").read_text()).replace("DATA_HERE",data))

for name in ("index.html","demo.html","Autolycus_animated.html"):
    Path(name).write_text(html,encoding="utf8")
