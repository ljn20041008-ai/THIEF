# THIEF
小偷角色资源包

## 奥托里柯丝 · Autolycus

13 岁女孩，棕色低丸子头，穿打补丁的青色外套。她好奇、怕麻烦、嘴硬心软，住在帐篷、废弃卡车、树林或废弃建筑角落。无固定住宅、工作或收入。

![角色与地图](preview.png)

### 快速运行

下载仓库后用浏览器打开 [Autolycus_animated.html](Autolycus_animated.html)。点击角色查看档案，点击「动作预览」查看分组动画。网页包含四组三日离线回放，可在「回放设置与数据」中切换天气记录。相遇角色由模拟环境提供。

Python 3.12 标准库即可运行。在仓库根目录执行以下命令。

```bash
python3 -m unittest -v
python3 thief.py --days 3 --seed 42 > thief_log.jsonl
python3 build_demo.py
```

演示固定使用种子 42。其他实验请另存日志，例如 `python3 thief.py --days 7 --seed 11 > run.jsonl`。

### 设定与协作入口

| 任务 | 文件 |
|---|---|
| 对齐角色设定 | [设计稿](小偷角色设计.pdf) · [可编辑版](小偷角色设计.docx) · [小传](thief_persona.txt) · [文字版](thief_requirements.md) |
| 合并参数 | [JSON](thief_config.json) · [导出包](角色参数包.zip) · [七列汇总与风险表](角色汇总.xlsx) |
| 接入社区 | [Community 接口、Mock 和 Thief](thief.py) · [回归测试](test_thief.py) |
| 调整画面 | [像素绘制](pixel.js) · [网页模板](template.html) · [生成脚本](build_demo.py) |
| 核对事件 | [72 步内部日志](thief_log.jsonl) · [动作截图](动作预览.png) |

### 其他 Agent 如何接入

由社区调度器持有同一个角色实例。每模拟小时调用一次 step，每日 24 步。固定动作时长与不规律作息并存。正常日食物目标为 3 份。

```python
from thief import config, Thief, Mock
c = config()
world = Mock(c, seed=42)  # 换成实现 Community 的环境
agent = Thief(c, world, seed=42, hour=0)
for tick in range(c["stepBudget"]):
    row = agent.step()
    print(row["社区公开记录"])
```

- sense(tick, xy, radius, attention) 返回 closed、places、walk、price、event。places 至少提供公共区域、商店、医疗设施。用 tile(c, xy) 将旧节点坐标转换到地图格。event.person.xy 直接使用地图格，距离取曼哈顿距离。
- person.code 对应 roles 中两位角色编号，id 是本次相遇的唯一标识，连续接近与结算须保持一致。role 为名称，risk 由社区显式指定为 high、medium 或 low。不要按外貌或年龄推断。角色 03 为自身。
- retrieve(person_id) 仅在检索范围内读取非负财富。resolve(tick, action, event, wealth) 由环境负责一次性结算，返回 Wealth、Health 增量和 Inventory 新增列表。社区应校验余额、防止重复记账。内部日志包含未公开信息，对其他居民只分发「社区公开记录」。
- 当前模拟仅支持每步一个焦点事件。地图相遇使用水平道路，完整二维可达性和跨角色账本需在社区环境中联调。

### 当前规则与版本

按修订稿执行。高、中、低风险检索半径为 8、8、6 格。执法者优先避开，Meta 捣蛋鬼优先观察，疗愈师优先交谈。A 为自身财富，B 为目标财富。先判断 A > 100 且 B < 100，再判断 B < A < 100，最后判断 B < A × 50%。后两种情况每次相遇只抽一次，70% 离开。其余情况由动机判定。所有资源事件均为抽象游戏数值变化。

参数以 thief_config.json 为准。修改后重建日志及网页，重新打包 thief_config.json 和 thief_persona.txt 为角色参数包.zip。修改界面请编辑模板与 pixel.js，两个 HTML 都由脚本生成。动作预览包括物品归还等尚未接入自主触发的动作，reservedSkills 中的技能默认关闭。

### 演示与导出

下载 Autolycus_animated.html 后在 Chrome 或 Edge 打开。「快进」启动播放并循环切换 2×、4×、1×。地图下方的「偷窃成功回放」和「偷窃失败回放」可查看完整动作。背包展示余额、食物和战利品。日记按回放进度生成，可导出 TXT。截屏和录屏只采集模拟画面，不采集桌面和声音。

- 开局有 50 Nacaa币，食物库存为零。每份 12 Nacaa币，每日目标三份。缺粮时优先购买，余额不足才尝试获取食物。
- 每天最多改变一次天气。雾气只覆盖临时据点周边。偷窃事件通常有 70% 成功率，雾中为 85%。
- 赶路和闲逛有不同节奏，移动避开建筑、水池和道路边界。求医时流泪，失手时僵住、冒出感叹号并挠头。
- 普通活动允许当天首次迎面挥手。评估、潜行、偷窃、撤离和逃跑不触发招呼。居民持久标识使用 person.resident，朝向 person.facing 使用二维单位向量。
- 脚下显示当前动作，身旁浮字使用实际净变化。个人日志、日记与背包只在个人视角展示。共享时只分发每步的「社区公开记录」，不要转发完整日志或画面。

[动画、属性浮字和日记示例](examples/) · [最新角色参数包](角色参数包.zip)
