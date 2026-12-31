# 奥托里柯丝 · 小偷

13 岁，棕色低丸子头，青绿机能外套、蓝色背包、波点袜和轮滑鞋。日常装、护目镜和猫耳兜帽会随动作切换。

![三种造型](assets/looks.png)

打开 [index.html](index.html) 运行单人演示。点击角色查看背包、属性和记忆。动作预览包含 37 项，地图下方有 7 条串联演示，包括得手、失手、被发现逃跑和被逮捕。追捕使用项目已有执法者动画。演示不改写模拟记录。

![动作预览](assets/actions.gif)

[地图截图](assets/preview.png) · [潜行动作](assets/动作预览.png) · [角色小传](thief_persona.txt) · [详细规则](thief_requirements.md)

## 社区联调

[初始状态](character.json) 由 [角色配置](thief_config.json) 映射。饱腹值等于 100 减饥饿值。初始余额为 0 Nacaa 币，食物为零，普通料理按菜单实价 5–18 币交付后结算，每日目标 3 份。个人日志仅供本地调试，对外使用社区公开记录。

[四方向精灵](assets/walk.png) 每帧 88 × 88，按行向下、左、上、右，每行 4 帧，4 fps，脚底锚点 (44,70)。其他动作由 pixel.js 的 pose 绘制。目标评估原地进行，潜行按格移动，急停有扬尘效果。

thief.py 提供 Community 接口、Thief 和 Mock。每小时一步，每日 24 步。独立演示使用四组三日记录，尚未接入社区每分钟的 tick 调度。

## 重建与测试

进入角色目录后用 Python 3.12 运行以下命令。

```sh
python3 -m unittest
python3 thief.py --days 3 --seed 42 > thief_log.jsonl
python3 build_demo.py
```

界面源文件为 template.html 和 pixel.js。构建时会校验种子 42 的 72 步日志。

### R004 第五版

清扫验收只恢复名誉 5 点。对低风险目标按公开线索估值，严格超过自身余额的 150% 且其他条件允许时，每次相遇仅抽一次 80% 触发判定。接近后再独立判定 70% 成功率，雾天相同。动机分数只用于说明。

单次金额公式待确认。mock.offers 以相遇时步为键，值为 [公开估值, 场景测试金额]。实际转移不超过可用余额，双方等额扣增。没有目标的环境事件不发币或食物，三餐是目标，实际可能吃不满。用 python3 rules.py 验证边界。
