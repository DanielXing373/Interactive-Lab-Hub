# 舵机测试：第一轮

目标：8 个舵机都能正常动；舵盘按"home"位置装上；量出每个 MG90S 能不能转满 180°；存下第一版校准值。

**本轮夹子上不要放牌。** 叠放状态下翻牌会撞到相邻的牌。

## 文件

| 文件 | 用途 |
|---|---|
| `rig.py` | 公共模块：通道表、脉宽限制、缓慢移动。不直接运行 |
| `home.py` | 所有舵机逐个回到 home 并保持，按 Enter 松开。装舵盘、复位时用 |
| `selftest.py` | 逐个小幅摆动，你回答 y/n，最后打印汇总 |
| `calibrate.py` | 交互微调，存姿态到 `calibration.json` |
| `flip_test.py` | 只测 4 个小 motor。输入 1–4 看哪个在动，`1s` 转半圈，`u 3 1200` 指定脉宽 |
| `poses.py` | 按表演阶段（叠放 → 揭示 1 → 2a/2b → 3a/3b，红桃/方块两个分支）逐个摆好，8 个舵机同时保持，在原地微调并保存 |

所有脚本都是**一次只动一个舵机**、小步慢走（同 Lab 4 的做法）。pHAT 的 USB-C 有保险丝（2.5 A 持续 / 5 A 断开），一次只动一个也是为了不超过它。

## 通道表

每两组之间空一个通道，插头才不挤（通道表在 `rig.py` 的 `SERVOS`）。

| 臂 | 槽 | 大 motor | 小 motor |
|---|---|---|---|
| 臂 0（最前，立柱 45） | 最高 | 0 | 6 |
| 臂 1（立柱 30） | 第二高 | 1 | 7 |
| 臂 2（结局牌，立柱 15） | 第三高 | 3 | 9 |
| 臂 3（最后，立柱 0） | 最低 | 4 | 10 |

## 1. 接线（全部断电时做）

1. Servo pHAT 插在 Pi 的 40 针上，和 Lab 4 一样，针脚全部对齐。**任何东西通电时都不要插拔 pHAT。**
2. 舵机插到 pHAT 上对应通道的 3 针排针，板子边上印着通道号 0–15。
3. 方向按板上的丝印对：
   - **GND** ← 黑线（MS24）/ 棕线（MG90S）
   - **V+**（中间）← 红线
   - **信号（PWM）** ← 白线（MS24）/ 橙线（MG90S）
   插反了一般不会烧，但舵机不会动，插反了就掉个头。
4. MG90S 用 30 cm 延长线时，两头的颜色要对上，同一种颜色接在一起。
5. 板上两个跳线都**不要动**：电源隔离跳线和保险丝旁路跳线。SparkFun 的建议是不确定时别切。

## 2. 上电顺序

1. 先给 **Pi** 接它自己的电源，开机，SSH 进去。
2. 再把**充电宝**（5 V，≥ 3 A）插到 **pHAT 的 USB-C**。这时舵机还是软的，脚本发指令才会动。

断电反过来：先退出脚本（会自动松开所有舵机）→ 拔充电宝 → 关 Pi。

隔离跳线没切时，pHAT 和 Pi 的 5 V 是连着的，SparkFun 说明这样两路一起供电是可以的。如果出现 **Pi 自己重启**，或者**舵机一起抽一下**，说明充电宝供电不够，记下来告诉我。

## 3. 软件准备（在 Pi 上）

```bash
cd ~/Interactive-Lab-Hub && git pull
source /home/pi/venv/bin/activate     # 装了 adafruit-blinka 和 adafruit-circuitpython-pca9685
i2cdetect -y 1                        # 应该看到 40（和 70）
cd Final/code
RIG_DRY=1 python home.py --no-hold    # 空跑：不碰硬件，只看脚本能不能运行
```

`i2cdetect` 里没有 40 → 检查 pHAT 是否插好，以及 `sudo raspi-config` 里 I2C 是否已打开。

## 4. 测试步骤

**第一次动作前手离开。** 舵机通电后的第一下会直接跳到目标位置，之后的动作才是慢慢走。

**听到持续"嗡嗡"声或看到抖动，立刻按 Ctrl+C。** 这说明舵机顶住了：它会发热、吃大电流。

### 步骤 1：裸机自检（舵盘不装，或者只松松地套上看角度）

```bash
python selftest.py            # 8 个逐个摆：大 motor ±10°，小 motor +20°
python selftest.py flip --sweep
```

- 第一条：每个舵机摆完问你一次，回答 y / n / r（再来一次）/ s（跳过）。
- 第二条：小 motor 另外从 home 慢慢转约 180° 再回来。看三件事：真的转了半圈吗？末端有没有嗡嗡声？转得顺不顺？

### 步骤 2：回到 home，装舵盘

```bash
python home.py
```

8 个舵机会逐个到 home 并保持：大 motor 在 1500 µs，即 270° 的正中间；小 motor 在 550 µs，靠近一端。保持期间：

- **大 motor**：把"舵盘 + 立柱 + 臂"按到花键上，让臂尽量指向叠放的位置。对不准就挑最近的一个齿，剩下的偏差在步骤 4 用软件补。
- **小 motor**：把"舵盘 + 夹子"按上去，让夹子面朝观众、和画板平行。

装完按 Enter 松开。

### 步骤 3：装好后再自检

```bash
python selftest.py
```

这次看：臂摆的时候有没有碰到立柱、盒子或别的臂；胶有没有松；臂末端有没有晃。

### 步骤 4：校准

```bash
python calibrate.py
```

常用命令：
- `ch N`：选通道
- `+` / `-`：微调 5 µs
- `++` / `--`：微调 50 µs
- `s 名字`：保存当前位置
- `l`：列出已存的位置
- `q`：退出

- **大 motor（ch 0–3）**：微调到臂在叠放位置，然后 `s home`。四根臂都对过以后，再回头看四张牌的位置是否对齐（本轮没放牌，先按夹子的位置大概对）。
- **小 motor（ch 4–7）**：
  1. 微调到夹子正对观众，`s home`；
  2. 再用 `++` 往另一边走，直到夹子转过 180°，`s back`；
  3. 如果到 2500 µs 还没转满 180°，或者没到 180° 就开始嗡嗡，**记下实际停在哪里**，不要硬顶。

### 步骤 5：确认复位

```bash
python home.py
```

所有舵机应该回到刚才校准的 home。

## 5. 测完把这些发给我

1. `selftest.py` 最后打印的汇总表；
2. `calibration.json` 的内容（或者直接 commit）；
3. 每个小 motor 从 home 转到 back 是否满 180°，在多少 µs 到位；
4. 有没有出现：Pi 重启、舵机一起抽动、某个位置嗡嗡响、臂碰撞、胶松、末端晃。

## 开机自启（show_test.py --auto）

插上电约 30–60 s 后，表演程序会自己启动：8 个舵机依次回 home，**响两声 beep = 可以开始**。不需要 SSH、电脑或网络。

- 开始：摇杆往下推，或者按下再松开。
- 关机：牌在 home 等待时，**按住摇杆 10 s**，会响两声，牌回 home，舵机放松，Pi 关机。等绿灯不再闪烁后再拔电。
- 服务文件：`bwave.service`。程序崩溃后 5 s 自动重启。

安装（只做一次，在 Pi 上）：

```bash
sudo cp ~/Interactive-Lab-Hub/Final/code/bwave.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bwave
```

想用 SSH 调 `poses.py` / `calibrate.py` 时，先停掉表演，否则两个程序会同时控制舵机：

```bash
sudo systemctl stop bwave      # 牌回 home，舵机放松
# ……调完……
sudo systemctl start bwave
```

查看表演程序的输出：`journalctl -u bwave -f`。取消开机自启：`sudo systemctl disable --now bwave`。
