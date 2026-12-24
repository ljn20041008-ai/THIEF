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

    def test_emergency(self):
        self.agent.step()
        self.c["mock"]["events"] = [{"Urgency":90,"ObserverCount":2}]
        r = self.agent.step()
        self.assertEqual(r["记忆变化"]["中断"],"Sleeping")
        self.assertFalse(r["记忆变化"]["匿名"])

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
        self.agent.s["Wealth"] = 0
        self.c["mock"]["events"] = [{"resource":"充足","id":"C"}]
        row = self.agent.step()
        self.assertEqual(row["当前属性"]["CurrentAction"],"Stealing")
        event = row["记忆变化"]["偷窃事件"]
        self.assertEqual(event["财富变化"], self.c["mock"]["gain"])
        self.assertEqual(self.agent.s["Wealth"],event["财富变化"])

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
                self.assertEqual(a.world.retrieve.call_count,int(d==limit))
                self.assertEqual("财富" in row["记忆变化"].get("检索",{}),d==limit)
                if risk=="high" and d<=limit:
                    self.assertEqual(row["行动描述"],"跑开")
                    self.assertGreater(abs(row["地图格"][0]-(16+d)),d)

    def test_low_wealth_rolls(self):
        from unittest.mock import patch
        choices=[]
        for roll in range(100):
            a=self.fixture("low",5,49)
            with patch.object(a.rng,"randrange",side_effect=[roll,1]):
                row=a.step()
            choices.append(row["行动描述"])
            next_row=a.step()
            if roll<70:
                self.assertNotIn("偷窃事件",next_row["记忆变化"])
            else:
                self.assertIn("偷窃事件",next_row["记忆变化"])
        self.assertEqual(choices.count("默默离开"),70)
        self.assertEqual(choices.count("接近"),30)

    def test_no_floor(self):
        a=self.fixture("low",5,1)
        a.c["retrieval"]["minimumAverage"]=None
        self.assertEqual(a.step()["行动描述"],"接近")
        self.assertEqual(a.step()["记忆变化"]["偷窃事件"]["财富变化"],1)

    def test_workday(self):
        c=config()
        a=Thief(c,Mock(c,42),42,0)
        rows=[a.step() for _ in range(72)]
        self.assertEqual([r["时步"] for r in rows if r["日任务完成"]],[23,47,71])
        for r in rows[23::24]:
            self.assertEqual(r["已消耗食物"],3)
        self.assertEqual(rows[8]["当前属性"]["Reputation"],25)
        self.assertEqual(rows[18]["当前属性"]["Reputation"],30)

    def test_absolute_priority(self):
        a=self.fixture("low",1,30)
        a.s["Wealth"]=120
        row=a.step()
        self.assertEqual(row["记忆变化"]["检索"]["判定"],"绝对值触发")
        self.assertEqual(row["行动描述"],"偷窃")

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
