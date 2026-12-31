import unittest
from thief import Thief, Mock, config, check


class Tests(unittest.TestCase):
    def setUp(self):
        self.c = config()
        seed = self.c["mock"]["seed"]
        self.world = Mock(self.c, seed)
        self.agent = Thief(self.c, self.world, seed, 0)
        self.c["mock"]["events"] = [{}]

    def test_three_days(self):
        c = config()
        seed = c["mock"]["seed"]
        agent = Thief(c, Mock(c,seed),seed,0)
        rows = [agent.step() for _ in range(72)]
        self.assertEqual(len({r["当前时间"] for r in rows}),72)
        self.assertEqual(sum("次日意向" in r["记忆变化"] for r in rows),3)
        self.assertGreater(len({r["当前属性"]["CurrentShelter"] for r in rows}),1)
        self.assertEqual(len({tuple(r["行动描述"] for r in rows[i:i+24]) for i in range(0,72,24)}),3)
        for i,r in enumerate(rows):
            start = i+1-r["已执行小时"]
            self.assertLessEqual(r["已执行小时"],r["计划持续小时"])
            self.assertEqual(rows[start]["当前时间"],r["行动开始时间"])
            if i and rows[i-1]["已执行小时"] < rows[i-1]["计划持续小时"]:
                if r["已执行小时"] == 1:
                    self.assertIn("中断",r["记忆变化"])
                else:
                    self.assertEqual(r["行动开始时间"],rows[i-1]["行动开始时间"])
            for name,(a,b) in c["mock"]["closures"].items():
                if a <= i < b:
                    self.assertNotEqual(r["行动地址"],name)

    def test_closure(self):
        self.agent.step()
        self.agent.bases[self.agent.base]["available"] = False
        r = self.agent.step()
        self.assertEqual(r["记忆变化"]["中断"],"Sleeping")
        self.assertEqual(r["行动描述"],"切换据点")
        for b in self.agent.bases.values():
            b["available"] = False
        self.agent.s["Energy"] = 0
        r = self.agent.step()
        self.assertIsNone(self.agent.base)
        self.assertIn("警告",r["记忆变化"])
        self.assertEqual(r["行动地址"],"公共区域")
        self.agent.bases["树林"]["available"] = True
        self.assertEqual(self.agent.step()["行动地址"],"树林")

    def test_greeting(self):
        a=self.agent
        p=dict(id="1",role="居民",xy=[6,5],facing=[-1,0])
        for expected in [True,False]:
            mem={}
            a.greet(p,[5,5],mem,"Moving")
            self.assertEqual("招呼" in mem,expected)
        a.step() # midnight
        mem={}
        a.greet(p,[5,5],mem,"Moving")
        self.assertIn("招呼",mem)
        for i,(pos,direction) in enumerate([([6,5],[1,0]),([7,5],[-1,0]),([4,5],[1,0])]):
            mem={}
            a.greet(dict(p,id=str(10+i),xy=pos,facing=direction),[5,5],mem,"Moving")
            self.assertNotIn("招呼",mem)

    def test_food_balance(self):
        for offset in [44,18,46,95]:
            c=config()
            c["weather"]["offset"]=offset
            a=Thief(c,Mock(c,42),42,0)
            self.assertEqual((a.s["Wealth"],a.s["Inventory"]),(0,[]))
            bought=food=0
            for i in range(72):
                cash=a.s["Wealth"]
                row=a.step()
                m=row["记忆变化"]
                if "交易" in m:
                    bought+=1
                    self.assertEqual(m["交易"]["金额"], c["mock"]["menu"][m["交易"]["菜品"]]["price"])
                    self.assertEqual(a.s["Wealth"],cash-m["交易"]["金额"])
                    self.assertEqual(m["资源"]["财富变化"],-m["交易"]["金额"])
                    food+=1
                event=m.get("偷窃事件",{})
                if event.get("来源")=="食物事件":
                    self.assertLess(cash,5)
                    self.assertEqual(food,0)
                food+=event.get("食物变化",0)
                if event and not event["成功"]:
                    self.assertNotIn("资源",m)
                if row["行动描述"]=="进食": food-=1
                self.assertEqual(food,a.s["Inventory"].count("食物"))
                if i%24==23:self.assertLessEqual(a.eaten,3)
            self.assertGreaterEqual(bought,1)
            self.assertEqual(bought,sum(c["mock"]["menu"][n]["stock"]-v["stock"] for n,v in a.world.canteen.menu.items()))

    def test_resources(self):
        self.agent.s["Wealth"] = 0
        self.c["mock"]["events"] = [{"resource":"困难"}]
        self.agent.step()
        self.assertEqual(self.agent.s["Wealth"],0)
        self.agent.s["Energy"] = 10
        self.c["mock"]["events"] = [{"resource":"充足"}]
        self.agent.step()
        self.assertEqual(self.agent.s["Wealth"],0)

    def test_bounds(self):
        for k,v in [("Wealth",-1),("Hunger",101),("Energy",-1)]:
            with self.assertRaises(ValueError):
                check({k:v})

    def test_stealing(self):
        a=self.fixture("low",1,50)
        a.outcomes.random=lambda:0
        a.rng.randrange=lambda n,*args:n if args else 0
        row=a.step()
        self.assertEqual(row["记忆变化"]["偷窃事件"]["财富变化"],20)
        self.assertEqual(a.world.people["npc-0"][1],30)
        self.assertEqual(a.world.resolve(1,"Stealing",dict(person={"id":"npc-0"},authorized=True),20),{})

    def test_ruin(self):
        for name,base in self.agent.bases.items():
            base["available"] = name == "废弃建筑角落"
        row = self.agent.step()
        self.assertEqual(row["行动地址"],"废弃建筑角落")
        self.assertEqual(row["坐标"],self.agent.bases["废弃建筑角落"]["xy"])

    def fixture(self, risk, gap, wealth):
        c = config()
        role = "警察" if risk=="high" else "老奶奶"
        c["mock"]["encounters"] = {"0":[role,risk,gap,wealth]}
        c["mock"]["offers"]["0"]=[wealth,20]
        a = Thief(c,Mock(c,42),42,12)
        a.xy = c["mock"]["public"]
        return a

    def test_radius(self):
        from unittest.mock import Mock as Spy
        for risk,limit in [("high",8),("low",6)]:
            for d in [limit,limit+1]:
                a=self.fixture(risk,d,50)
                a.world.retrieve=Spy(wraps=a.world.retrieve)
                row=a.step()
                self.assertEqual(a.world.retrieve.call_count,int(d==limit and risk=="low"))
                self.assertEqual("财富" in row["记忆变化"].get("检索",{}),d==limit and risk=="low")
                if risk=="high" and d<=limit:
                    self.assertEqual(row["行动描述"],"跑开")
                    self.assertGreater(abs(row["地图格"][0]-(16+d)),d)

    def test_low_wealth_rolls(self):
        for wealth,expected in [(149,0),(150,0),(151,80)]:
            attempts=0
            for roll in range(100):
                a=self.fixture("low",1,wealth)
                a.s["Wealth"]=100
                a.rng.randrange=lambda n,*args:n if args else roll
                attempts+=a.step()["行动描述"]=="偷窃"
            self.assertEqual(attempts,expected)

    def test_volunteer(self):
        a=self.agent
        self.c["mock"]["volunteerSteps"]=[0]
        r=a.step()
        self.assertEqual(r["行动描述"],"做义工")
        self.assertEqual(r["变化"]["Reputation"],5)
        self.assertEqual(r["变化"]["Guilt"],0)
        self.assertEqual(r["当前属性"]["Inventory"],[])

    def test_workday(self):
        c=config()
        a=Thief(c,Mock(c,42),42,0)
        rows=[a.step() for _ in range(72)]
        self.assertEqual([r["时步"] for r in rows if r["日任务完成"]],[23,47,71])
        for r in rows[23::24]:
            self.assertEqual(r["已消耗食物"],sum(x["行动描述"]=="进食" for x in rows[r["时步"]-23:r["时步"]+1]))
        for i,r in enumerate(rows):
            if i and r["行动描述"] in ("做义工","偷窃"):
                change=5 if r["行动描述"]=="做义工" else (-5 if r["记忆变化"]["偷窃事件"]["成功"] else 0)
                self.assertEqual(r["当前属性"]["Reputation"],rows[i-1]["当前属性"]["Reputation"]+change)

    def test_absolute_priority(self):
        a=self.fixture("low",1,30)
        a.s["Wealth"]=120
        row=a.step()
        self.assertNotIn("偷窃事件",row["记忆变化"])
        self.assertEqual(row["行动描述"],"默默离开")

    def test_replay_coordinates(self):
        c=config()
        a=Thief(c,Mock(c,42),42,0)
        previous=c["tiles"]["1,2"]
        for _ in range(72):
            row=a.step()
            self.assertEqual(row["起始地图格"],previous)
            previous=row["地图格"]
            q=row["记忆变化"].get("检索")
            if q and q["角色"]=="疗愈师":
                self.assertEqual(row["行动描述"],"交流")
                self.assertEqual(sum(abs(x-y) for x,y in zip(previous,q["位置"])),1)

    def test_weather_boundary(self):
        for sky,rate in [('晴天',70),('阴天',70),('多云',70),('雾气',70)]:
            for win in [False,True]:
                a=self.fixture("low",1,30)
                a.c['weather']['types']=[sky]
                a.s['Wealth']=0
                a.rng.randrange=lambda n,*args:n if args else 0
                a.outcomes.random=lambda:(rate+(-.5 if win else .5))/100
                r=a.step()
                event=r['记忆变化']['偷窃事件']
                self.assertEqual(event['成功率'],rate)
                self.assertEqual(len(r['赃物库存']),int(win))
                self.assertEqual(r['变化']['Mood'],0 if win else -10)

    def test_sky_and_stats(self):
        rows=[self.agent.step() for _ in range(72)]
        self.assertEqual(len(set(r['时段'] for r in rows)),4)
        self.assertTrue(any('起雾' in r['行动原因'] for r in rows))
        previous=self.c['initial']
        for r in rows:
            self.assertFalse(r['不可用据点'])
            for k,v in r['变化'].items():
                self.assertEqual(previous[k]+v,r['当前属性'][k])
            previous=r['当前属性']

    def test_food_price(self):
        for money,action in [(4,"Wandering"),(5,"Shopping"),(7,"Shopping"),(50,"Shopping")]:
            a=Thief(self.c,self.world,42,7)
            a.s["Wealth"]=money
            r=a.step()
            self.assertEqual(r["当前属性"]["CurrentAction"],action)
            self.assertEqual(a.s["Wealth"],money if money<5 else money-(5 if money<7 else 7))

    def test_public_and_weather(self):
        for offset in [44,18,46,95]:
            c=config()
            c["weather"]["offset"]=offset
            agent=Thief(c,Mock(c,42),42,0)
            for day in range(3):
                rows=[agent.step() for _ in range(24)]
                skies=[r["天气"] for r in rows]
                self.assertLessEqual(sum(a!=b for a,b in zip(skies,skies[1:])),1)
                for r in rows:
                    public=r["社区公开记录"]
                    self.assertEqual(set(public),{"人物","时间","内容"})
                    self.assertEqual(public["人物"],c["identity"]["name"])
                    self.assertNotRegex(public["内容"],"偷|潜行|得手|失败|检索|财富|据点|目标")
                    if r["当前属性"]["CurrentAction"] in ("Eating","Anxious","Observing"):
                        self.assertEqual(r["起始地图格"],r["地图格"])

    def test_greet_priority(self):
        for action in ("Moving","Watching","SeekingCare","Stealing","Approaching","Fleeing","Leaving"):
            self.agent.met.clear()
            mem={}
            p=dict(id="x",role="居民",xy=[6,5],facing=[-1,0])
            self.agent.greet(p,[5,5],mem,action)
            self.assertEqual("招呼" in mem,action in ("Moving","Watching","SeekingCare"))
        for _ in range(72):
            row=self.agent.step()
            if row["当前属性"]["CurrentAction"] in ("Approaching","Stealing"):
                self.assertNotIn("招呼",row["记忆变化"])
