# Hard-working Hamster 0.3.3 验证记录

2026-12-29，使用临时用户偏好、测试窗口、模拟权限和合成事件验证真实键名的开启、暂停、恢复与撤销。测试没有读取个人偏好或采集真实键鼠输入。安装包的验证范围见 [v0.3.3 发布说明](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/tag/v0.3.3)。

## 真实键名

- 首次启动和旧版迁移默认关闭，忽略未知字段、非法类型和损坏数据。确认框默认保留装饰，取消、关闭和 Esc 均不会开启。
- 确认「开启并记住」后关闭窗口，重新创建窗口会恢复选择。偏好新增一项布尔值，不含按键内容。手动关闭立即清空键名，下次打开仍关闭。保存失败时提示用户。
- 隐藏、暂停联动、预览、锁屏、macOS 安全输入和权限撤销期间不显示键名。可用后只显示后续按键。临时暂停时也能撤销已保存的选择。监听失败不会每帧反复重试。
- 在三个平台的模拟安装目录中分别验证开启和关闭状态。卸载和重装后偏好文件逐字节一致。自检和演示不加载保存的真实键名选择。
- 需要在本机自行核对时，先结束共享屏幕，再按[换版教程](UPGRADE.md#验收与回退)操作。离屏自检不能证明系统已授权，也不能证明真实跨应用联动可用。

## 隐藏和恢复

| 环境 | 本次源码验证 | 限制 |
| --- | --- | --- |
| macOS Apple 芯片 | 224 项通过，1 项跳过。离屏自检、Cocoa 确认框、菜单唤回、临时快捷键、隐藏、重启、撤销和未投递的 Quartz 事件通过 | 跳过 Windows 专属测试。测试进程无法注册默认组合键，通过临时组合键验证回调与释放，未更改个人设置 |
| macOS Intel | Rosetta 下 224 项通过，1 项跳过。与 Apple 芯片版相同的窗口、菜单及临时快捷键检查通过 | 未在 Intel 实机上验证 |
| Linux ARM64 | Debian 13 断网容器中 202 项通过，23 项跳过。Xvfb 与 Openbox 下通过合成输入、锁屏恢复、快捷键和暂停后关闭测试。无头 Weston 下组件内交互通过 | 跳过其他系统专属测试。无头 Wayland 有光标和菜单抓取限制 |
| Windows x64 | 通过模拟系统消息测试锁屏、解锁、键名开关与暂停时清除 | 这些测试没有接入原生 Windows 桌面 |

## 复测

按[构建说明](BUILD.md)准备环境。只在无个人图形会话的 Linux 临时容器里执行 `sh tools/linux_smoke.sh`。macOS 可在默认快捷键空闲时运行 `uv run --locked --group build python tools/mac_recovery_probe.py`。原生恢复测试会短暂显示窗口和菜单。

```sh
uv run --locked --group build ruff check .
uv run --locked --group build ruff format --check .
uv run --locked --group build python -m pytest -q
uv run --locked --group build python -m desk_rat --self-test
uv run --locked --group build python tools/verify_release.py --all --dir dist/0.3.3
```

<details>
<summary>历史测试记录（0.3.2）</summary>

2026-12-27，在 macOS 26.5.2 Apple 芯片设备上验证「暂时隐藏」的三个恢复入口。测试版使用独立应用标识、临时目录和停用输入联动的测试窗口。三个入口均先确认窗口已隐藏、动画已暂停，再检查原窗口和动画恢复。

### 隐藏和恢复

| 入口 | 本地验证结果 |
| --- | --- |
| Mac 菜单栏 | 隐藏后原生状态按钮仍可见，图标使用系统模板。测试在进程内打开 Cocoa 菜单并选择第一项「显示小鼠」，窗口和动画恢复。切换画风不会替换菜单栏图标 |
| 访达双击 | 在访达中双击同一份已运行的测试应用，原进程处理重新打开事件并恢复窗口。普通 `open` 命令也通过。单实例锁的第二次启动唤醒路径另有自动化覆盖 |
| 全局快捷键 | 在这台 Mac 上用实体键盘按 **Control + Option + Command + H**，确认小鼠重新出现。另测系统注册、进程内快捷键事件、连续按住只切换一次、退出后释放和再次注册 |
| 首次提示与异常 | 首次取消后小鼠仍可见，再次确认才隐藏。无图标、快捷键冲突、禁用或改绑、屏幕变化、暂停联动后恢复和退出期间的延迟事件分别有回归测试 |

图标可能受菜单栏可用空间和系统显示策略影响。自动化只检查应用本身的原生按钮和菜单，并不保证所有桌面都能看到图标。未读取个人按键内容，未请求输入监控权限，也没有向其他应用发送测试用的 Carbon 事件。常规 `--self-test` 与 `--demo` 不注册快捷键。

### 构建与安装

五个压缩包均核对 SHA-256、应用入口、处理器架构和平台插件，并检查是否夹带偏好、日志、测试启动器或系统附加文件。两个 Mac 包和 Linux ARM64 包各有 19 个冻结应用模块及标准启动入口，与本次源码编译结果一致。Windows 和 Linux x64 便携包内的 20 个 Python 应用文件逐个与源码匹配。

| 环境 | 已验证 | 边界 |
| --- | --- | --- |
| Mac · Apple 芯片 | 188 项通过，1 项跳过。签名、版本、离屏和 Cocoa 自检通过。临时中文路径完成 0.3.1 → 0.3.2 受管升级、状态检查和卸载。独立源码安装也通过 | 使用本地临时签名，未公证 |
| Mac · Intel | Rosetta 下 188 项通过，1 项跳过。签名、版本、原生菜单、快捷键回调、窗口、离屏和 Cocoa 自检通过 | 未在 Intel Mac 实机验证 |
| Linux · ARM64 | Debian 13 容器 172 项通过，17 项跳过。安装、桌面入口、状态、卸载及离屏、虚拟 X11 和无头 Wayland 自检通过。X11 虚拟桌面还验证了快捷键恢复、隐藏和再次恢复 | 无头 Weston 的光标与弹出菜单抓取有限。Wayland 不注册全局快捷键 |
| Linux · x64 | 在 x64 模拟容器内验证发布包的安装、状态、桌面入口、版本、离屏、X11 和 Wayland 自检及卸载 | 未在物理 x64 Linux 桌面验证 |
| Windows · x64 | 在 Wine 10 虚拟桌面验证 EXE 离屏和窗口自检、版本、快捷键注册与释放。向测试进程投递 `WM_HOTKEY` 消息，验证恢复、隐藏和再次恢复 | 兼容环境另配[微软 ICU 运行库](https://www.nuget.org/packages/Microsoft.ICU.ICU4C.Runtime.win-x64/72.1.0.3)和测试适配层，均未随包发布。未在原生 Windows 或 PowerShell 上实测。未做发布者签名 |

### 复测命令

在仓库根目录按[构建说明](BUILD.md)准备开发环境。Mac 的恢复探针需要当前用户有可用的菜单栏，且默认快捷键未被其他实例占用。它会短暂显示测试小鼠和原生菜单，退出后释放快捷键。

```sh
uv run --locked --group build python -m pytest -q
uv run --locked --group build python -m desk_rat --self-test
uv run --locked --group build python tools/mac_recovery_probe.py
uv run --locked --group build python tools/mac_probe.py
uv run --locked --group build python tools/desktop_probe.py
uv run --locked --group build python tools/verify_release.py --all --dir dist/0.3.2
```

非 Mac 环境跳过两个 `mac_*` 探针。Linux 的 `sh tools/linux_smoke.sh` 只能在没有个人桌面会话的隔离环境执行。手动验证时，在测试用户下打开同一份 Mac 应用，每项操作前都从小鼠菜单选择「暂时隐藏」。分别用菜单栏「显示小鼠」、访达双击、在其他应用里按默认快捷键恢复。确认仍是原来的一个窗口，退出后不再响应快捷键。

</details>

<details>
<summary>历史测试记录（0.3.1）</summary>

2026-12-25，使用同一份 0.3.1 源码核对五个[发布包](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/tag/v0.3.1)。源代码仓库不包含构建产物。五个包均核对了 SHA-256、应用入口与处理器架构，并检查了日志、偏好和系统附加文件。Windows 与 Linux x64 包内的 Python 源码逐文件匹配本次源码。

| 平台 | 本次发布验证 | 范围 |
| --- | --- | --- |
| Mac · Apple 芯片 | 168 项通过，1 项 Windows 专用测试跳过。压缩包安装、源码安装、状态查询和卸载均在临时路径通过 | 本地临时签名，未公证 |
| Mac · Intel | 签名、版本、架构、Rosetta 下的离屏自检通过 | 未在 Intel Mac 实机验证 |
| Linux · ARM64 | Debian 13 容器内 152 项通过，17 项跳过。安装、状态查询、应用菜单入口、卸载和离屏、X11、Wayland 自检通过 | 虚拟 X11 桌面验证合成输入。无头 Weston 的光标和弹出菜单抓取有局限 |
| Linux · x64 | 在 QEMU 下运行包内解释器，确认版本和离屏、X11、Wayland 自检 | 未在 x64 实机验证 |
| Windows · x64 | 已检查 EXE 架构与版本、Qt 插件和文件完整性。在 Wine 10 虚拟桌面下通过离屏与窗口自检，并用 Python 入口验证安装、开始菜单快捷方式、状态查询和卸载 | Wine 环境补充了[微软 ICU 运行库](https://www.nuget.org/packages/Microsoft.ICU.ICU4C.Runtime.win-x64/72.1.0.3)和测试适配层，两者均未随包发布。未在原生 Windows 或 PowerShell 实测，未做发布者签名 |

## Mac 输入监控修复

- Apple 芯片原生环境与 Rosetta 的 Intel 环境各通过 168 项，分别跳过 1 项 Windows 专用测试。两个安装包均通过 SHA-256、代码签名、版本检查以及离屏与 Cocoa 自检。每个安装包内的 16 个冻结应用模块与本次源码编译结果一致。两个包均使用本地临时签名，未公证。
- 检查用户尚未决定、系统拒绝、当前进程需要重新打开和已授权四种情况。在同一轮待确认状态连续操作，只请求一次。仅当 Core Graphics 确认当前进程已获准才启动。检查接口异常和观察器注册失败不会触发重复授权请求。启动过程只完成部分注册时会释放已取得的资源。
- 在隔离的 Cocoa 测试窗口中用模拟的系统返回值检查设置窗口、手动复查与自动恢复。授权生效后引导关闭，装饰模式继续可用。窗口菜单打开期间授权生效，再点击原有开启选项也不会误关。另测恢复后暂停、撤销授权、重开指定版本、显示键名与清除，以及原有悬停、拖动和关闭操作。
- 以上自动化测试未向个人桌面发送按键、请求系统授权或读取个人输入。用户在系统中的实际授权与跨应用体验需单独确认。稳定签名参数仅检查了调用路径，未使用开发者证书。

复测可在项目根目录运行。其他平台无需运行 Mac 窗口探针。最后一行需要先按[构建说明](BUILD.md)将五个包和校验文件放入 `dist/0.3.1/`。

```sh
uv run --locked --group build python -m pytest -q
uv run --locked --group build python tools/mac_probe.py
uv run --locked --group build python tools/desktop_probe.py
uv run --locked --group build python tools/verify_release.py --all --dir dist/0.3.1
```

</details>

<details>
<summary>历史测试记录（0.3.0，仅供回归对照，复现时需要对应版本源码）</summary>

2026-12-25 在隔离环境完成。本次交付的五个安装包、单包校验值、汇总清单 `SHA256SUMS` 和 Apple 芯片版应用都位于 `dist/0.3.0/`。旧包保留在原位置。未安装到个人应用目录，未发布到 GitHub。

## 画风与动作

| 场景 | 验证结果 |
| --- | --- |
| 旧设置与首次启动 | 新用户、旧版没有画风记录、画风字段无效时默认使用「蜡笔绘本」。选择「软糖插画」后重新加载仍为原版画风。旧版角色、位置、大小、层级和联动选择保留。偏好白名单仅新增 `style` |
| 菜单与切换 | 检查小鼠菜单、托盘菜单、隐藏和恢复。两项互斥，头像随选择更新。敲键、演示、两只小鼠碰鼻和已有下一次换班排队时切换，动画时间与队列保留。演示模式不落盘 |
| 敲键 | 首击立即落爪，连续输入时两爪交替，眼神随整段输入变化，停手后抬头。按每秒 18 和 24 次的节奏模拟连续敲击，检查爪子抬落、键名、装饰和动作结束 |
| 摸鼠标 | 移动时先偷瞄再探爪，手比肩先伸到鼠标。原地点击时手指在按下的一刻已到按键，松开后回弹。点击和敲键交替时检查动作优先级 |
| 六只小鼠 | 两种画风分别在宽 164、296、860 像素下检查全部 30 种换班顺序，每组取 71 帧，共 12,780 帧。另取 9,720 帧检查敲键、左右点击和轻点小鼠。共 22,500 帧，检查画面裁切、键盘位置和换班碰鼻区域，全部通过 |
| 原画风保留 | 与 0.2.0 的同一时刻逐像素比较，待机、进食、睡眠、轻点互动和换班的 360 帧均一致。按要求改动的敲键和摸鼠标动作另行检查 |

[两套画风对照](styles.png) · [蜡笔绘本正侧面](profiles.png) · [软糖插画正侧面](profiles-classic.png) · [键鼠动作](hard-working-hamster.mp4) · [六鼠换班](handover.mp4)

## 窗口与输入

- 实测非激活窗口、透明区域悬停、边框恢复、拖动、菜单、层级和退出。另有四边与四角缩放、拖到窗口外、菜单关闭、暂停联动和隐藏后恢复的回归测试。
- Mac 测试在进程内创建未投递的 Quartz 事件，覆盖 A、B、Y、T、空格、左方向键和回调与计数的两种到达顺序。每次事件只敲一次，中途切换画风仍显示对应键名。另测回调缺失、权限变化、锁屏、安全输入、关闭键名和停止联动。
- [缩放边框](resize.png)和[键名气泡](key-name.png)取自 Cocoa 测试窗口。测试没有连接用户的真实输入监听器、发送按键到个人桌面、读写个人偏好或请求系统隐私权限。授权后的跨应用输入仍取决于实际系统。

## 平台与打包

| 环境 | 结果 | 验证边界 |
| --- | --- | --- |
| macOS Apple 芯片 | 158 个测试通过，跳过 1 个 Windows 专属测试。Cocoa 窗口交互、离屏与 Cocoa 自检、签名和版本检查通过 | 仅本地临时签名，未经 Apple 公证。系统授权与输入注册使用测试替身 |
| macOS Intel | Intel 应用的架构、签名、版本和 Rosetta 下的离屏及 Cocoa 自检通过 | 未在 Intel Mac 实机验证 |
| Linux ARM64 | Debian 13 容器内 150 个测试通过，跳过 9 个。Xvfb 与 Openbox 下合成键鼠、锁屏与释放通过，Weston 下局部交互通过。打包后离屏、X11 和 Wayland 自检通过 | 无头 Weston 报告光标和弹出菜单抓取限制。Wayland 的层级、托盘、窗口位置和拖动取决于桌面环境 |
| Linux x86_64 | QEMU 下解包验证，包内解释器与程序在离屏、X11、Wayland 下自检通过 | 未在独立 x64 Linux 物理桌面试装 |
| Windows x64 | Wine 10 和 QEMU 下 151 个测试通过，跳过 8 个。独立验证发布包中的 EXE 和 Qt 窗口交互。首次测试缺少图标资源且便携解释器限制测试脚本导入，在完整开发环境复测通过 | 兼容环境使用测试专用的 Microsoft ICU 库，未随包发布。未在原生 Windows 或 PowerShell 实测，包未做发布者签名 |

五个包均核对了 SHA-256、解压结构、应用入口、架构、平台插件，并排查了偏好及日志文件。两个 Mac 包和 Linux ARM64 包内各 15 个冻结应用模块与交付源码编译结果一致。Windows 与 Linux x64 便携包逐文件核对了应用源码。

在包含中文与空格的 Mac 临时路径，将 0.2.0 受管安装升级至 0.3.0，再查询状态并卸载。使用本地缓存的锁定依赖另测了离线源码安装、自检、状态查询和卸载。两条流程均通过，均使用 `--no-start`。

## 复测

按[构建说明](BUILD.md)准备环境，在项目根目录执行。

```sh
uv run --locked --group build python -m pytest -q
uv run --locked --group build python -m desk_rat --self-test
uv run --locked --group build python tools/check_art.py --all
uv run --locked --group build python tools/desktop_probe.py
uv run --locked --group build python tools/verify_release.py --all --dir dist/0.3.0
```

Mac 另可运行 `uv run --locked --group build python tools/mac_probe.py`。如需导出窗口截图，把 `DESK_RAT_CHECK_DIR` 指向已有的临时目录。Linux 的 `sh tools/linux_smoke.sh` 仅在隔离测试环境运行。自行构建到默认的 `dist/` 时，去掉最后一条命令的 `--dir dist/0.3.0`，只有当前平台包时再去掉 `--all`。

在个人桌面体验时，先完全退出旧应用再打开新版。右键选择「预览动作」，播放中切换「画风」。也可在「换班」时切换，观察交接是否连贯。若自行授权联动，请在空白编辑器中使用测试字母，先看默认装饰，再选择「显示真实键名」并确认「仅本次开启」。避开密码、验证码和共享屏幕。重新启动后，画风应保留，键名恢复为装饰模式。

</details>
