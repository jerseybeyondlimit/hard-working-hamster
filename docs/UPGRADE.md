# 在同一台电脑上卸载旧版并安装 v0.3.3

**保留个人偏好即可保留开关。** 同一系统账户在 v0.3.3 中选择「开启并记住」后，重启、升级和保留偏好重装都会恢复上次选择。v0.3.2 及更早版本的「仅本次开启」从未写入偏好，第一次升级后需要你确认一次。

[交给 Agent 换版](#交给-agent-换版) · [自己换版](#自己换版) · [验收与回退](#验收与回退)

## 交给 Agent 换版

把下面的话复制给这台电脑上能执行命令的 Agent。若你之前指定过安装位置，请补上原来的安装父目录。

```text
请在这台电脑上保留我的个人偏好，卸载旧版 Hard-working Hamster，再安装并启动 v0.3.3。
从 https://github.com/jerseybeyondlimit/hard-working-hamster 获取 v0.3.3 标签的源码，先读 AI_INSTALL.md 和 docs/UPGRADE.md。识别系统、架构、原安装方式和路径。先下载并核对同版本正式包及 SHA-256，备好旧版回退材料，再确认旧程序已完全退出。
如果 status 确认为安装助手管理的版本，请沿用原来的安装位置和 --prefix 参数，用项目脚本卸载旧版，再用 --package 和 --no-start 安装已校验的新版。运行 status 核对 0.3.3、路径及自检，成功后启动，并告诉我结果。手动解压版请指出要由我移走的原程序，等我处理完成后继续。校验失败、收据冲突或目录不明时保留现场，不强删、不覆盖。
不要删除或改写偏好，不替我授权或切换真实键名，不收集输入，不设置开机自启。
```

## 自己换版

### 先准备新版和回退材料

1. 在 [v0.3.3 正式版](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/tag/v0.3.3) 的 **Assets** 展开附件，下载与你的系统和处理器对应的压缩包及同名 `.sha256`。放入同一空目录，保留原文件名。保留原版安装包及校验文件，或从[历史版本](https://github.com/jerseybeyondlimit/hard-working-hamster/releases)取得。用脚本安装的旧版还需要对应版本的安装助手，以便回退。
2. 对照下表校验。下载失败、校验不符或系统版本不兼容时保留旧版。详见[平台条件](BUILD.md#平台条件)和[完整文件名](../AI_INSTALL.md#系统和文件名)。
3. 点击小鼠右上角 `×` 或菜单中的「退出 Hard-working Hamster」。**暂时隐藏仍会占用旧版进程。** 看不到小鼠时，从菜单栏或托盘选择「显示小鼠」，也可[重新打开原应用](../README.md#暂时隐藏后怎么找回小鼠)。
4. 根据旧版的安装方式选择下面一种流程。保留当前账户的 `Desk Rat` 偏好目录。使用清理工具时不要勾选清除应用数据。

| 系统 | 下载文件名的结尾 | 在下载目录中核对 SHA-256 |
| --- | --- | --- |
| macOS 15+ | Apple 芯片选 `macos-arm64.zip`，Intel 选 `macos-x86_64.zip` | `shasum -a 256 -c *.zip.sha256` 必须显示 `OK` |
| Windows 10 / 11 x64 | `windows-x86_64.zip` | PowerShell 执行 `Get-FileHash -Algorithm SHA256 -LiteralPath .\Hard-working-Hamster-0.3.3-windows-x86_64.zip`，与同名校验文件中的 64 位摘要逐位比较 |
| Linux | `uname -m` 显示 x86_64 选 `linux-x86_64.tar.gz`，aarch64 或 arm64 选 `linux-arm64.tar.gz` | `sha256sum -c *.tar.gz.sha256` 必须显示 `OK` |

### 安装助手管理的旧版

以前运行过 `install.sh` 或 `install.ps1`，通常属于这一类。下载并解压 [v0.3.3 安装助手源码](https://github.com/jerseybeyondlimit/hard-working-hamster/archive/refs/tags/v0.3.3.zip)，在含有 `install.sh` 和 `install.ps1` 的目录打开终端。需要 Python 3.9+ 或 uv。

**按表逐行执行，每步成功再继续。** 把示例中的压缩包路径替换为实际完整路径。若原安装指定了 `--prefix`，每条命令都需加上相同的 `--prefix "原安装父目录"`。第一步如果没有识别到原程序，先核实路径和安装方式，保留原文件。

| 操作 | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| 1. 确认旧版名称、路径、版本和自检 | `sh install.sh status` | `.\install.ps1 status` |
| 2. 卸载旧程序，保留个人偏好 | `sh uninstall.sh` | `.\uninstall.ps1` |
| 3. 安装本地压缩包并自检 | `sh install.sh --package "/完整路径/压缩包文件名" --no-start` | `.\install.ps1 --package "C:\完整路径\压缩包文件名.zip" --no-start` |
| 4. 核对输出包含 0.3.3 和「应用自检通过」 | `sh install.sh status` | `.\install.ps1 status` |
| 5. 启动 | `sh install.sh start` | `.\install.ps1 start` |

需要直接升级时，可以跳过第 2 步。受管原地升级会先验证新版，替换后自检失败可自动恢复旧版。分开卸载和安装时，旧版需要自行重装。

### 手动解压的旧版

先将新版解压到**新的临时目录**，确认应用完整。把旧程序移到单独的备份目录，待新版验证完成再决定是否移除备份。不要把新旧文件夹合并。只有自己手动创建的旧快捷方式才需要手动调整。

- **macOS**　访达中按 `⌘⇧G`，输入 `~/Applications` 或原来的安装目录，移走旧的 `Hard-working Hamster.app`。用归档实用工具解压新版 ZIP，把新应用拖到原位置。按[手动安装说明](../AI_INSTALL.md#手动安装)验证签名和自检，再双击打开。Mac 包为本地临时签名，未经公证。若系统拦截，请保留系统保护设置，核实来源后可选择从源码构建。
- **Windows**　打开 `%LOCALAPPDATA%\Programs` 或原安装目录，移走旧的整个 `Hard-working Hamster` 文件夹。将解压后的同名文件夹整体放回，保留 `Lib`、`DLLs` 等文件。运行下方自检后双击 `Hard-working Hamster.exe`。确认快捷方式指向新程序。此包未做发布者签名。
- **Linux**　从 `~/.local/opt` 或原安装目录移走旧的 `Hard-working Hamster` 文件夹，解压新版 tar.gz，将完整目录放回并保留可执行权限。检查自己创建的 `.desktop` 文件指向新路径。只在图形会话中启动。Wayland 下保留组件内交互，不支持跨应用显示键名。

手动版可在正常启动前运行以下自检。macOS 和 Linux 命令使用默认位置，Windows 命令在新程序目录里运行。退出码应为 0。

| 系统 | 自检命令 |
| --- | --- |
| macOS | `"$HOME/Applications/Hard-working Hamster.app/Contents/MacOS/Hard-working Hamster" --self-test` |
| Windows | `(Start-Process -FilePath ".\Hard-working Hamster.exe" -ArgumentList '--self-test' -Wait -PassThru).ExitCode` |
| Linux | `"$HOME/.local/opt/Hard-working Hamster/Hard-working Hamster" --self-test` |

## 验收与回退

- 确认应用能打开，原有角色、画风、位置和快捷键仍符合你的选择。Mac 如果要求重新确认[输入监控](../README.md#mac-输入监控已打开仍然无法联动)，请由本人决定。系统授权和应用偏好分开管理。
- 键鼠联动可用时，右键小鼠 →「显示真实键名…」→「开启并记住」。完全退出再打开，菜单应保持勾选。取消勾选后再重启应保持关闭。若出现「已暂停」，请检查联动、锁屏或安全输入状态。无须键入敏感内容。**共享屏幕、输入密码或验证码前先关掉真实键名。**
- 如需回退，先完全退出新版。受管安装先确认收据与路径，卸载新版，再用旧版助手和对应的已校验旧包安装。手动版将新版移至其他目录后把旧副本放回。旧版可能在保存偏好时移除它不认识的新开关，之后回到新版需重新确认。
