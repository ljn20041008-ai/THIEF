import argparse
import json
import random
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Protocol

CONFIG = Path(__file__).with_name("thief_config.json")
LABEL = dict(Volunteer="做义工",Fleeing="跑开",Approaching="接近",Leaving="默默离开",Sleeping="睡眠", Eating="进食", Resting="休息", Wandering="闲逛",
             Observing="观察周围", Watching="围观", Stealing="偷窃",
             Socializing="交流", Helping="临时帮助", Anxious="紧张，暂停活动",
             Moving="移动", ChangingShelter="切换据点", Entertaining="娱乐",
             Shopping="购买食物", SeekingCare="寻求医疗帮助")
SENSE = ("RiskPerception", "EventAttraction", "OthersNeed", "Urgency", "ObserverCount")


def config():
    return json.loads(CONFIG.read_text(encoding="utf8"))


def tile(c, xy):
    return c["tiles"].get(",".join(map(str,xy)), xy)


def distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b))


class Community(Protocol):
    def sense(self, tick, xy, radius, attention) -> dict: ...
    def retrieve(self, person_id) -> int: ...
    def resolve(self, tick, action, event, wealth) -> dict: ...


class Mock:
    def __init__(self, c, seed):
        self.c = c
        self.people = {}
        self.m = c["mock"]
        self.rng = random.Random(seed)

    def sense(self, tick, xy, radius, attention):
        m = self.m
        visible = sum((a-b)**2 for a, b in zip(xy, m["public"])) <= radius**2
        event = self.rng.choice(m["events"]) if visible and attention else {}
        # Short-lived test fixtures. Only retrieve() exposes the balance.
        if attention and str(tick) in m.get("encounters",{}):
            role,risk,gap,balance = m["encounters"][str(tick)]
            x,y = tile(self.c,xy)
            sign = 1 if x <= 16 else -1
            code,_,risk,_ = next((r for r in self.c["roles"] if r[1]==role),("",role,risk,""))
            person = dict(code=code,id=f"npc-{tick}",role=role,risk=risk,xy=[x+sign*gap,y])
            self.people[person["id"]] = (person,balance)
            event = dict(person=person)
        elif f"npc-{tick-1}" in self.people and self.people[f"npc-{tick-1}"][0]["risk"]=="low":
            event = dict(person=self.people[f"npc-{tick-1}"][0])
        if tick in m.get("volunteerSteps",[]):
            event = {"volunteer":True}
        return dict(closed=[k for k, (a,b) in m["closures"].items() if a <= tick < b],
                    places={"公共区域":m["public"], "商店":m["shop"], "医疗设施":m["clinic"]},
                    event=event,
                    walk=m["walk"], price=m["price"])

    def retrieve(self, person_id):
        return self.people[person_id][1]

    def resolve(self, tick, action, event, wealth):
        m = self.m
        if action == "Shopping":
            n = min(m["batch"], wealth // m["price"])
            return dict(Wealth=-n*m["price"], Inventory=["食物"]*n)
        if action == "SeekingCare":
            return dict(Health=m["care"])
        if action == "Stealing" and "person" in event:
            p,balance = self.people[event["person"]["id"]]
            if p["risk"] != "low" or p["role"]=="警察":
                return {}
            gain = min(balance,m["gain"])
            self.people[p["id"]] = (p,balance-gain)
            return dict(Wealth=gain)
        if action == "Stealing" and event.get("resource") == "充足":
            return dict(Wealth=m["gain"])
        return {}


def check(s):
    for k,v in s.items():
        if k == "Inventory":
            if not isinstance(v, list):
                raise ValueError(k)
        elif not (0 <= v and (k in ("Wealth","ObserverCount") or v <= 100)):
            raise ValueError(f"属性越界 {k}={v}")


class Thief:
    def __init__(self, c, world: Community, seed, hour=None):
        self.c, self.world, self.rng = c, world, random.Random(seed)
        self.s = {**c["initial"], "Inventory":list(c["initial"]["Inventory"])}
        check(self.s)
        check(c["traits"])
        self.bases = {k:v.copy() for k,v in c["shelters"].items()}
        self.base = c["start"]
        self.xy = self.bases[self.base]["xy"]
        self.hour = datetime.now().hour if hour is None else hour
        self.t = self.end = 0
        self.memory = deque(maxlen=c["memory"])
        self.plan = ""
        self.work_progress = 0
        self.eaten = 0
        self.loot = []
        self.target = None
        self.finished = set()

    def chance(self, score):
        return self.rng.randrange(100) < score

    def encounter(self, p, view, mem):
        cfg = self.c["retrieval"]
        x,y = here = tile(self.c,self.xy)
        tx,ty = p["xy"]
        d = distance(here,p["xy"])
        high = p["role"]=="警察" or p["risk"]=="high"
        limit = cfg["high" if high else p["risk"]]
        if d > self.c["vision"] or (not high and p["id"] in self.finished):
            return None
        info = mem["检索"] = dict(编号=p.get("code"),风险=p["risk"],角色=p["role"],位置=p["xy"],起点=here,距离=d,范围=limit,可检索=d<=limit)
        if d <= limit:
            info["财富"] = self.world.retrieve(p["id"])
        self.s["RiskPerception"]=self.c["riskScores"][p["risk"]]
        if d<=limit and p["risk"]=="medium":
            self.finished.add(p["id"])
            if p["role"]=="Meta捣蛋鬼":
                return "Observing","遇见捣蛋鬼，停下观察"
            self.destination = self.xy if d<=1 else [tx+(1 if x>tx else -1),ty] if x!=tx else [tx,ty+(1 if y>ty else -1)]
            return "Socializing","与"+p["role"]+"交谈"
        if high:
            action = ("Fleeing","遇到高风险角色，立即跑开")
        elif d > limit:
            return None
        else:
            floor = view.get("minimumAverage",cfg["minimumAverage"])
            info["财富基准"] = floor
            A,B=self.s["Wealth"],info["财富"]
            info.update(自身财富=A,低于自身一半=B<A*cfg["halfRatio"])
            if floor is not None and A>floor>B:
                info["判定"]="绝对值触发"
            elif floor is not None and B<A<floor:
                info["判定"]="相对值判定"
            elif B<A*cfg["halfRatio"]:
                info["判定"]="低于自身一半"
            else:
                info["判定"]="动机评估"
            if self.target != p["id"] and info["判定"] in ("相对值判定","低于自身一半"):
                info["离开概率"] = cfg["leavePercent"]
                if self.chance(cfg["leavePercent"]):
                    self.finished.add(p["id"])
                    action = ("Leaving","财富低于基准，放弃本次尝试")
                else:
                    action = None
            else:
                action = None
            if (action is None and self.target!=p["id"] and info["判定"]=="动机评估"
                    and not self.chance(self.s["TheftDesire"])):
                self.finished.add(p["id"])
                action=("Leaving","当前动机不足")
            if action is None:
                if d <= 1:
                    self.finished.add(p["id"])
                    self.destination = self.xy
                    return "Stealing","已接近，尝试游戏资源事件"
                self.destination = [tx+(1 if x>tx else -1),ty] if x!=tx else [tx,ty+(1 if y>ty else -1)]
                return "Approaching","检索后接近，准备尝试偷窃"
        options = view.get("walk",[]) + [view["places"]["公共区域"]]
        self.destination = max(options,key=lambda pt: distance(tile(self.c,pt),p["xy"]))
        if y==ty and x!=tx:
            edge = cfg["roadEnds"][int(x>tx)]
            if edge!=x:
                self.destination = [edge,y]
        return action

    def choose(self, e, places, price, hour):
        s, p, h = self.s, self.c["traits"], self.c["threshold"]
        if self.base not in self.open and self.open:
            return "ChangingShelter", "原据点不可用"
        if s["Health"] <= h["Health"] and "医疗设施" in places:
            return "SeekingCare", "健康偏低"
        if s["RiskPerception"] > p["RiskThreshold"] and (self.chance(p["TroubleAversion"]) or s["RiskPerception"] >= h["Urgency"]):
            return "Anxious", "风险超过承受范围"
        if e.get("volunteer"):
            return "Volunteer","在疗愈师处扫地，恢复名誉"
        if self.eaten < self.c["foodPerDay"] and (self.eaten<sum(hour>=m for m in self.c["mock"]["meals"]) or s["Hunger"] >= h["Hunger"]):
            if "食物" in s["Inventory"]:
                return "Eating", "进食补给"
            if "商店" in places and s["Wealth"] >= price:
                return "Shopping", "缺少食物"
        if s["Energy"] <= h["Energy"]:
            return ("Sleeping" if self.open else "Resting"), "精力不足"
        if s["Urgency"] >= h["Urgency"]:
            return "Helping", "紧急求助"
        if self.t < self.end and self.action in ("Sleeping","Resting"):
            return None
        known = e.get("id") and any(m.get("帮助")==e["id"] for m in self.memory)
        if s["OthersNeed"] >= h["OthersNeed"] and not s["ObserverCount"]:
            if self.chance(p["Generosity"] + s["Guilt"] + (self.c["repeatBonus"] if known else 0)):
                return "Helping", "熟悉的求助者" if known else "无人旁观，顺手帮忙"
        if e.get("resource") == "充足" and (s["Wealth"] <= h["Wealth"] or self.chance(p["Greed"])):
            return "Stealing", "财富不足" if s["Wealth"] <= h["Wealth"] else "额外收益"
        if s["EventAttraction"] >= h["EventAttraction"] and self.chance(p["Curiosity"]):
            if self.t >= self.end or self.chance(p["ScheduleDeviation"]):
                return "Watching", "新事件吸引注意"
        if self.t < self.end:
            return None
        if hour < h["nightEnd"] and s["Energy"] < h["sleepBelow"] and self.open:
            return "Sleeping", "夜间困倦"
        if self.plan and self.chance(100-p["ScheduleDeviation"]):
            a, self.plan = self.plan, ""
            if a != "Shopping" or ("商店" in places and s["Wealth"] >= price):
                return a, "沿用前日意向"
        weights = self.c["leisure"].copy()
        if len(self.open) < 2:
            weights.pop("ChangingShelter", None)
        return self.rng.choices(list(weights), list(weights.values()))[0], "自由活动"

    def step(self):
        t, s, c = self.t, self.s, self.c
        _, hour = divmod(self.hour+t, 24)
        if hour==0:
            self.eaten=0
        origin = tile(c,self.xy)
        view = self.world.sense(t, self.xy, c["vision"], c["attention"])
        e, places = view["event"], view["places"]
        self.open = [k for k,b in self.bases.items() if b["available"] and k not in view["closed"]]
        s.update({k:e.get(k,0) for k in SENSE})
        check(s)
        mem = {}
        if e:
            mem["事件"] = e
        if not self.open:
            if self.base is not None:
                self.xy = places["公共区域"]
            mem["警告"] = "无可用据点，转公共区域"
            self.base = None
            if self.end > t and self.addr in self.bases:
                self.end = t
                mem["中断"] = self.action
        s["TheftDesire"]=round((s["Hunger"]+max(0,100-s["Wealth"])+s["TheftHabit"]+c["traits"]["Greed"])/4)
        p = e.get("person")
        choice = None
        if p and (self.base in self.open or not self.open):
            choice = self.encounter(p,view,mem)
        if not choice:
            choice = self.choose(e, places, view["price"], hour)
        self.target = p["id"] if p and choice and choice[0]=="Approaching" else None
        if choice:
            a, reason = choice
            if t < self.end and a == self.action:
                choice = None
        if choice:
            if t < self.end:
                mem["中断"] = self.action
            dest = {"Shopping":"商店","SeekingCare":"医疗设施"}.get(a,"公共区域")
            if a=="Volunteer":
                dest="医疗设施"
            if a == "ChangingShelter":
                candidates = [k for k in self.open if k != self.base]
                self.base = self.rng.choices(candidates, [
                    self.bases[k]["comfort"]+self.bases[k]["familiarity"] for k in candidates])[0]
                mem["据点"] = self.base
                dest = self.base
            elif a in ("Sleeping","Resting") and self.base:
                dest = self.base
                if self.xy != self.bases[dest]["xy"]:
                    a, reason = "Moving", reason+"，返回据点"
                else:
                    self.bases[dest]["uses"] += 1
                    mem["使用次数"] = self.bases[dest]["uses"]
            elif a in ("Eating","Anxious") and self.base and self.xy == self.bases[self.base]["xy"]:
                dest = self.base
            self.addr = dest
            if a=="Socializing" and p and p["risk"]=="medium" and mem.get("检索",{}).get("可检索"):
                self.xy = self.destination
            elif "检索" in mem and a in ("Approaching","Leaving","Fleeing","Stealing"):
                self.xy = self.destination
            else:
                self.xy = self.bases[dest]["xy"] if dest in self.bases else places[dest]
            self.action, self.reason, self.start = a, reason, t
            self.end = t + self.rng.randint(*c["duration"].get(a,[1,1]))
        a = self.action
        if a == "Wandering" and view.get("walk"):
            self.xy = self.rng.choice([pt for pt in view["walk"] if pt != self.xy] or [self.xy])
        if not self.start <= t < self.end or (self.addr in self.bases and self.addr not in self.open):
            raise RuntimeError("行动时段或据点无效")
        before = s["Wealth"], list(s["Inventory"])
        if t == self.start:
            if a == "Eating":
                self.eaten+=1
                s["Inventory"].remove("食物")
            if a in ("Shopping","SeekingCare","Stealing","Helping","Watching"):
                delta = self.world.resolve(t,a,e,s["Wealth"])
                s["Inventory"].extend(delta.get("Inventory",[]))
                s["Wealth"] += delta.get("Wealth",0)
                s["Health"] += delta.get("Health",0)
            if a == "Stealing":
                mem["偷窃事件"] = dict(来源=e.get("id",e.get("person",{}).get("id")), 财富变化=s["Wealth"]-before[0],
                                    结果="偷窃成功" if s["Wealth"]>before[0] else "未获得资源")
                if s["Wealth"]>before[0]:
                    kind="生存" if s["Hunger"]>=c["threshold"]["Hunger"] else "报复" if e.get("revenge") else "贪欲"
                    self.loot.append(dict(编号=f"loot-{t}",来源=mem["偷窃事件"]["来源"],物品="数字货币",类别=kind,金额=s["Wealth"]-before[0],时步=t))
                    mem["偷窃事件"]["类别"]=kind
                    mem["偷窃事件"]["隐藏字段"]=c["hiddenFields"] if self.chance(s["Concealment"]) else []
            if a == "Helping":
                mem["帮助"] = e.get("id","匿名")
                mem["匿名"] = not s["ObserverCount"]
                if s["ObserverCount"] and self.chance(max(c["traits"]["ImageDefense"],c["traits"]["Embarrassment"])):
                    mem["对白"] = "我可不是在帮你，只是刚好路过，顺手而已。"
            if a == "Watching" and self.chance(c["involvement"]):
                mem["卷入"] = True
        for changes in (c["hourly"], {} if a=="Stealing" and before[0]==s["Wealth"] else c["effects"].get(a,{})):
            for k,v in changes.items():
                if k == "Energy" and v > 0:
                    v = round(v * (self.bases[self.base]["efficiency"] if self.base else c["publicRest"]))
                s[k] += v
        for k in s.keys() - {"Inventory","Wealth","ObserverCount"}:
            s[k] = max(0,min(100,s[k]))
        check(s)
        if before != (s["Wealth"],s["Inventory"]):
            mem["资源"] = {"财富变化":s["Wealth"]-before[0],"库存":list(s["Inventory"])}
        if hour == 23:
            self.plan = ("Shopping" if "食物" not in s["Inventory"] else
                         "Resting" if s["Energy"] < c["threshold"]["sleepBelow"] else "Wandering")
            mem["次日意向"] = self.plan
        mem["行动"] = a
        self.memory.append(mem)
        self.work_progress += 1
        complete = self.work_progress == c["workSteps"]
        if complete:
            self.work_progress = 0
        self.t += 1
        def stamp(i):
            d,h = divmod(self.hour+i,24)
            return f"第{d+1}日 {h:02}:00"
        public = {"时间":stamp(t),"人物":c["identity"]["name"],"内容":LABEL[a]}
        for field in mem.get("偷窃事件",{}).get("隐藏字段",[]):
            public.pop(field,None)
        return dict(起始地图格=origin,社区公开记录=public,时步=t,日任务完成=complete,任务已用步数=c["workSteps"] if complete else self.work_progress,日任务步数=c["workSteps"],已消耗食物=self.eaten,当日进度=hour+1,赃物库存=list(self.loot),地图格=tile(c,self.xy),不可用据点=[n for n in self.bases if n not in self.open],当前时间=stamp(t),坐标=self.xy,行动地址=self.addr,行动描述=LABEL[a],
                    行动开始时间=stamp(self.start),计划持续小时=self.end-self.start,
                    已执行小时=t-self.start+1,当前属性={**s,"Inventory":list(s["Inventory"]),
                    "CurrentShelter":self.base,"CurrentAction":a},行动原因=self.reason,记忆变化=mem)


if __name__ == "__main__":
    c = config()
    parser = argparse.ArgumentParser()
    parser.add_argument("--days",type=int,default=c["mock"]["days"])
    parser.add_argument("--seed",type=int,default=c["mock"]["seed"])
    args = parser.parse_args()
    if args.days < 1:
        parser.error("天数必须为正")
    agent = Thief(c,Mock(c,args.seed),args.seed,c["mock"]["startHour"])
    for _ in range(c["stepBudget"]*args.days):
        print(json.dumps(agent.step(),ensure_ascii=False))
