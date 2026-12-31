import argparse
import json
import random
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Protocol

CONFIG = Path(__file__).with_name("thief_config.json")
LABEL = dict(Volunteer="做义工",Fleeing="跑开",Approaching="目标评估与潜行",Leaving="默默离开",Sleeping="睡眠", Eating="进食", Resting="休息", Wandering="闲逛",
             Observing="观察周围", Watching="看乐子", Stealing="偷窃",
             Socializing="交流", Anxious="紧张，暂停活动",
             Moving="赶路", ChangingShelter="切换据点", Entertaining="娱乐",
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
    def retrieve(self, person_id) -> int | None: ...
    def resolve(self, tick, action, event, wealth) -> dict: ...


class Mock:
    def __init__(self, c, seed):
        self.c = c
        self.people = {}
        self.settled=set()
        self.m = c["mock"]
        from copy import deepcopy
        from canteen import Canteen
        self.canteen=Canteen(deepcopy(self.m["menu"]))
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
            person = dict(resident=code or role,facing=[-sign,0],code=code,id=f"npc-{tick}",role=role,risk=risk,xy=[x+sign*gap,y])
            estimate,amount=m["offers"].get(str(tick),(None,0))
            person["estimate"]=estimate
            self.people[person["id"]] = (person,balance,amount)
            event = dict(person=person)
        elif f"npc-{tick-1}" in self.people and self.people[f"npc-{tick-1}"][0]["risk"]=="low":
            event = dict(person=self.people[f"npc-{tick-1}"][0])
        if tick in m.get("volunteerSteps",[]):
            event = {"volunteer":True}
        return dict(closed=[k for k, (a,b) in m["closures"].items() if a <= tick < b],
                    places={"公共区域":m["public"], "商店":m["shop"], "医疗设施":m["clinic"]},
                    event=event,
                    walk=m["walk"], price=None)

    def retrieve(self, person_id):
        return self.people[person_id][0]["estimate"]

    def resolve(self, tick, action, event, wealth):
        m = self.m
        if action == "Shopping":
            now=event["minute"]
            self.canteen.order(tick,now-now%1440+360 if "pickup" in event else now,event["dish"],event.get("pickup"))
            return self.canteen.deliver(tick,now+3,wealth,event.get("made",True))
        if action == "SeekingCare":
            return dict(Health=m["care"])
        if action == "Stealing" and "person" in event:
            p,balance,amount = self.people[event["person"]["id"]]
            if p["risk"] != "low" or p["role"]=="警察":
                return {}
            if p["id"] in self.settled or not event.get("authorized"):
                return {}
            self.settled.add(p["id"])
            gain=min(balance,amount)
            self.people[p["id"]]=(p,balance-gain,amount)
            return dict(Wealth=gain)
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
        self.weather_rng=random.Random(seed+c["weather"]["offset"])
        self.outcomes=random.Random(f"{seed}:theft")
        self.weather=None
        self.fog_move=False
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
        self.facing=[1,0]
        self.met=set()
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
        if d <= limit and not high and p["risk"]=="low":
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
            from rules import trigger
            A,B=self.s["Wealth"],info["财富"]
            info["自身财富"]=A
            action=None
            if B is None or 2*B<=3*A:
                info["判定"]="线索不足或估值未超过自身150%"
                action=("Leaving",info["判定"])
            elif self.target!=p["id"] and not trigger(A,B,True,self.rng.randrange(100)):
                info["判定"]="80%判定未触发"
                action=("Leaving",info["判定"])
            if action:
                self.finished.add(p["id"])
            else:
                info["判定"]="已通过80%触发判定"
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

    def greet(self,p,here,mem,action):
        if not p: return
        dx,dy=[a-b for a,b in zip(p["xy"],here)]
        if abs(dx)+abs(dy)!=1: return
        key=p.get("resident") or p["id"]
        if action in self.c["greetingActions"] and key not in self.met and self.facing==[dx,dy] and p.get("facing")==[-dx,-dy]:
            mem["招呼"]={"居民":key,"角色":p["role"],"位置":p["xy"],"方向":self.facing,"地点":here}
        self.met.add(key)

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
        m=self.c["mock"]
        if self.eaten < self.c["foodPerDay"]:
            due=m["meals"][self.eaten]
            hungry=s["Hunger"]>=h["Hunger"]
            if "食物" in s["Inventory"]:
                if hour>=due or hungry:
                    return "Eating","进食补给"
            elif hour>=due-m["lead"] or hungry:
                if price is None: return "Wandering","食堂暂不可购餐，稍后再看"
                if s["Wealth"]>=price:
                    if "商店" in places:
                        return "Shopping",f"余额{s['Wealth']} Nacaa币，{e["dish"]}，实际菜价{price}币"
                else:
                    return "Wandering","余额不足，寻找其他食源或符合条件的目标"
        if s["Energy"] <= h["Energy"]:
            return ("Sleeping" if self.open else "Resting"), "精力不足"
        if self.t < self.end and self.action in ("Sleeping","Resting"):
            return None
        if s["EventAttraction"] >= h["EventAttraction"] and self.chance(p["Curiosity"]):
            if self.t >= self.end or self.chance(p["ScheduleDeviation"]):
                return "Watching", "新事件吸引注意"
        if self.t < self.end:
            return None
        if hour < h["nightEnd"] and s["Energy"] < h["sleepBelow"] and self.open:
            return "Sleeping", "夜间困倦"
        if self.plan and self.chance(100-p["ScheduleDeviation"]):
            a, self.plan = self.plan, ""
            return a, "沿用前日意向"
        if s["Mood"] <= h["lowMood"]:
            return "Entertaining","心情低落，找点乐子"
        weights = self.c["leisure"].copy()
        if len(self.open) < 2:
            weights.pop("ChangingShelter", None)
        return self.rng.choices(list(weights), list(weights.values()))[0], "自由活动"

    def step(self):
        t, s, c = self.t, self.s, self.c
        _, hour = divmod(self.hour+t, 24)
        if hour==0:
            self.eaten=0
            self.met.clear()
        climate=c["weather"]
        if t==0 or hour==0:
            self.first_sky=self.weather_rng.choice(climate["types"])
            options=[v for v in climate["types"] if v!=self.first_sky]
            self.change_hour=self.weather_rng.randint(*climate["changeWindow"])
            self.later_sky=(self.weather_rng.choice(options) if options and
                            self.weather_rng.randrange(100)<climate["changeChance"] else self.first_sky)
        sky=self.first_sky if hour<self.change_hour else self.later_sky
        if sky!=self.weather:
            self.fog_move=sky=="雾气"
        self.weather=sky
        phase="白天" if 6<=hour<11 or 14<=hour<17 else "中午" if 11<=hour<14 else "傍晚" if 17<=hour<20 else "黑夜"
        prior={k:s[k] for k in ("Energy","Hunger","Mood","Health","Reputation","Guilt","Wealth","Anxiety")}
        origin = tile(c,self.xy)
        view = self.world.sense(t, self.xy, c["vision"], c["attention"])
        e, places = dict(view["event"]), view["places"]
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
            from canteen import counter_open
            now=(self.hour+t)*60
            options=[(n,v["price"]) for n,v in self.world.canteen.menu.items()
                     if v["stock"]>0 and not v.get("special") and
                     (counter_open(now) or (7<=hour<=9 and v.get("breakfast")))]
            affordable=[o for o in options if o[1]<=s["Wealth"]]
            if options:
                picks=affordable or options
                dish,price=picks[(now//1440+self.eaten)%len(picks)]
                e.update(dish=dish,minute=now)
                if not counter_open(now): e["pickup"]=now
            else: price=5 if s["Wealth"]<5 else None
            choice = self.choose(e, places, price, hour)
        if self.fog_move and not p and len(self.open)>1 and choice and choice[0] in ("Wandering","Observing","Entertaining","ChangingShelter","Resting","Socializing"):
            choice="ChangingShelter","起雾了，换个临时据点"
            self.fog_move=False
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
            if a in ("Eating","Anxious","Observing"):
                self.addr=next((n for n,b in self.bases.items() if b["xy"]==self.xy and n in self.open),next((n for n,pos in places.items() if pos==self.xy),"街边"))
            elif a=="Socializing" and p and p["risk"]=="medium" and mem.get("检索",{}).get("可检索"):
                self.xy = self.destination
            elif "检索" in mem and (a in ("Approaching","Leaving","Fleeing") or (a=="Stealing" and mem["检索"]["可检索"])):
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
        self.greet(p,origin,mem,a)
        end=tile(c,self.xy)
        if a=="Shopping":
            p=dict(id="厨师",resident=next(r[0] for r in c["roles"] if r[1]=="厨师"),role="厨师",xy=[end[0]+1,end[1]],facing=[-1,0])

        if p and (a in ("Shopping","Approaching","Socializing","Stealing")):
            diff=[x-y for x,y in zip(p["xy"],end)]
            if sum(map(abs,diff))==1:
                self.facing=diff
                self.greet(p,end,mem,a)
        elif end!=origin:
            i=int(end[0]==origin[0])
            self.facing=[0,0]
            self.facing[i]=1 if end[i]>origin[i] else -1
            self.greet(p,end,mem,a)
        before = s["Wealth"], list(s["Inventory"])
        if t == self.start:
            if a == "Eating":
                self.eaten+=1
                s["Inventory"].remove("食物")
            if a in ("Shopping","SeekingCare","Stealing","Watching"):
                rate=climate["success"]
                passed=True
                if a=="Stealing":
                    passed=self.outcomes.random()*100<rate
                    e["authorized"]=passed
                delta = self.world.resolve(t,a,e,s["Wealth"]) if passed else {}
                if a=="Shopping":
                    if delta:
                        mem["交易"]=dict(菜品=delta["dish"],金额=-delta["Wealth"],交付T=delta["delivered"],方式="早餐预约自取" if "pickup" in e else "现场外带")
                    else: mem["未交付"]=True
                s["Inventory"].extend(delta.get("Inventory",[]))
                s["Wealth"] += delta.get("Wealth",0)
                s["Health"] += delta.get("Health",0)
            if a == "Stealing":
                food=delta.get("Inventory",[]).count("食物")
                won=bool(food or s["Wealth"]>before[0])
                mem["偷窃事件"] = dict(食物变化=food,成功=won,成功率=rate,来源=e["person"]["id"], 财富变化=s["Wealth"]-before[0],
                                    结果="偷窃成功" if won else "偷窃失败")
                if won:
                    kind="生存" if food or s["Hunger"]>=c["threshold"]["Hunger"] else "报复" if e.get("revenge") else "贪欲"
                    self.loot.append(dict(编号=f"loot-{t}",来源=mem["偷窃事件"]["来源"],物品="食物" if food else "Nacaa币",数量=food,类别=kind,金额=s["Wealth"]-before[0],时步=t))
                    mem["偷窃事件"]["类别"]=kind
                    mem["偷窃事件"]["隐藏字段"]=c["hiddenFields"] if self.chance(s["Concealment"]) else []
            if a == "Watching" and self.chance(c["involvement"]):
                mem["卷入"] = True
        from canteen import meal_effect
        if a=="Eating":
            mem["进食完成T"]=(self.hour+t)*60+10
            effect=meal_effect(10,c["effects"][a],c.get("personalMealEffect"))
        else: effect=c["effects"].get(a,{})
        for changes in (c["hourly"], c["effects"]["TheftFailed"] if a=="Stealing" and not mem.get("偷窃事件",{}).get("成功") else effect):
            for k,v in changes.items():
                if k == "Energy" and v > 0 and a!="Eating":
                    v = round(v * (self.bases[self.base]["efficiency"] if self.base else c["publicRest"]))
                s[k] += v
        for k in s.keys() - {"Inventory","Wealth","ObserverCount"}:
            s[k] = max(0,min(100,s[k]))
        check(s)
        if before != (s["Wealth"],s["Inventory"]):
            mem["资源"] = {"财富变化":s["Wealth"]-before[0],"库存":list(s["Inventory"])}
        if hour == 23:
            self.plan = (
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
        # Only deliberately public phrases can cross the community interface.
        phrase={
            "Sleeping":"正在睡觉","Wandering":"正慢悠悠地逛着社区",
            "Moving":"正在赶路","Eating":"正在吃东西","Resting":"正在休息",
            "Watching":"停下来看热闹","Shopping":"正在买食物",
            "Volunteer":"正在打扫卫生","Socializing":"正在和人聊天",
            "SeekingCare":"正在看医生","Entertaining":"正在找乐子",
            "Observing":"正四处张望","Fleeing":"匆匆跑过街角"
        }.get(a,"正在社区里活动")
        if a=="Shopping" and prior["Hunger"]>=c["threshold"]["Hunger"]:
            phrase="肚子饿了，正在买食物"
        public={"时间":stamp(t),"人物":c["identity"]["name"],"内容":phrase}
        return dict(天气=self.weather,时段=phase,变化={k:s[k]-v for k,v in prior.items()},起始地图格=origin,社区公开记录=public,时步=t,日任务完成=complete,任务已用步数=c["workSteps"] if complete else self.work_progress,日任务步数=c["workSteps"],已消耗食物=self.eaten,当日进度=hour+1,赃物库存=list(self.loot),地图格=tile(c,self.xy),不可用据点=[n for n in self.bases if n not in self.open],当前时间=stamp(t),坐标=self.xy,行动地址=self.addr,行动描述=LABEL[a],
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
