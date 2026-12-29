# Hard-working Hamster · 本机 Agent 安装指南

适用于用户明确要求安装、启动、检查或卸载 Hard-working Hamster 时。只在当前用户目录操作，不修改系统 Python，不设置开机自启。任何系统隐私授权都由用户本人决定。

## 最短流程

1. 代码来自 [jerseybeyondlimit/hard-working-hamster](https://github.com/jerseybeyondlimit/hard-working-hamster)。用户要求最新版时，先核对已有检出的来源、版本和工作区状态。推荐在全新目录执行以下命令，不要覆盖已有文件。

   ```sh
   git clone --depth 1 https://github.com/jerseybeyondlimit/hard-working-hamster.git
   cd hard-working-hamster
   ```

   仅在克隆成功后进入目录。没有 Git 时可下载[主分支源码 ZIP](https://github.com/jerseybeyondlimit/hard-working-hamster/archive/refs/heads/main.zip)，解压到新目录，安装时附加 `--repo jerseybeyondlimit/hard-working-hamster`。没有 Python 和 uv 时请看[手动安装](#手动安装)。
2. 进入含 `pyproject.toml`、`install.sh`、`install.ps1` 的仓库根目录。检查系统、处理器架构与图形会话。当前版本见 `pyproject.toml` 的 `version`。
3. **按用户要求只运行对应的命令。** 安装默认会校验、试启动并在成功后显示小鼠。如果用户只要求安装，加 `--no-start`。

| 操作 | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| 自动安装并启动 | `sh install.sh` | `.\install.ps1` |
| 安装当前源码 | `sh install.sh --source` | `.\install.ps1 --source` |
| 安装已有压缩包 | `sh install.sh --package "/path/to/package.zip"` | `.\install.ps1 --package "C:\Downloads\package.zip"` |
| 检查已安装版本 | `sh install.sh status` | `.\install.ps1 status` |
| 启动或唤回 | `sh install.sh start` | `.\install.ps1 start` |
| 卸载，保留个人偏好 | `sh uninstall.sh` | `.\uninstall.ps1` |

`--package` 后面使用原始文件名和实际路径。Linux 使用 `.tar.gz`。`--release-only` 只允许使用发布包。用户指定独立位置时，在每个命令中传入相同的 `--prefix "父目录"`。

安装助手只依赖 Python 3.9+ 标准库，可使用已有的 uv 引导。Windows 的脚本执行受限时可以直接执行 `py -3 -B tools\install.py`，其他参数保持一致。不要调整系统执行策略。安装完成后用 `status` 再次检查。该命令只做离屏自检，不连接键鼠，不改变偏好。

## Mac 下载证书排查

在 macOS 上，如果安装助手使用的是 `python3`，可在首次下载前或遇到 `CERTIFICATE_VERIFY_FAILED` 时执行以下检查。它只读取本机的默认证书配置。

```sh
python3 -I -c 'import ssl; print(ssl.get_default_verify_paths().cafile, ssl.create_default_context().cert_store_stats()["x509_ca"])'
```

如果输出为 `None 0`，且没有自定义证书配置或组织指定的信任策略，可仅为本次安装使用 macOS 自带的根证书。下面的命令会保留 HTTPS 和 SHA-256 校验，不会更改系统设置。只安装不启动时，在 `sh install.sh` 后加 `--no-start`。其他已选参数也应保留。

```sh
test -z "${SSL_CERT_FILE:-}" && test -z "${SSL_CERT_DIR:-}" &&
test -r /etc/ssl/cert.pem &&
SSL_CERT_FILE=/etc/ssl/cert.pem sh install.sh
```

如果已有自定义证书配置、检查条件不满足或仍报错，停下并说明原因。不要跳过 TLS 校验、替换系统证书或改用其他下载源。安装包 SHA-256 不匹配时立即停止，这个步骤只用于排查下载前的证书问题。

## 脚本如何选包

- 自动识别平台和架构，从 `git remote get-url origin` 或 `--repo` 解析公开 GitHub 仓库。仅识别 `github.com` 的 HTTPS 地址、常见 Git SSH 地址或 `jerseybeyondlimit/hard-working-hamster` 这样的仓库名。
- 在[最新正式发布](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/latest)中按当前检出版本精确匹配文件名，文件名里的版本号不含 `v`。从这个公开仓库安装无需 GitHub 令牌。
- 下载压缩包后取同名 `.sha256`，缺少单包校验时尝试 `SHA256SUMS`。手动下载时将校验文件放在安装包旁边。只使用来自用户认可仓库的文件。哈希一致能检测下载损坏，不能单独证明发布者身份。
- 没有 Git 远端或目标包返回 404 时，从当前检出的源码构建。出现 TLS、超时、权限错误、校验损坏、校验文件缺失、解压路径异常或自检失败时，报告原始原因。**校验失败后停止，不要改走其他下载源。**
- 源码路径优先使用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 准备 Python 3.12。没有 uv 时使用已有的 Python 3.12–3.14、venv 和 pip。依赖来自 `packaging/build.txt`，逐个校验 SHA-256。PyInstaller 在临时目录生成自带解释器的应用，成功后可以移走源码目录。
- 即使正在运行的版本可用，更新前也要先退出小鼠。安装器先在暂存区检查程序，再替换已经识别的旧版。安装后的自检失败时会回滚。已有同名目录、入口被修改或目录中增加了个人文件时，脚本保留原文件并报错。

## 找回暂时隐藏的小鼠

先确认用户要唤回窗口还是完全退出。不要删除偏好、重置系统权限、强制结束所有同名进程或安装另一份应用。

- macOS 从 0.3.2 起可在访达双击原来的 `Hard-working Hamster.app`，或点菜单栏单色小鼠头像 →「显示小鼠」。默认组合键为 `Control + Option + Command + H`。
- Windows 和 Linux 可从原来的开始菜单、应用菜单或安装目录重新打开，也可用托盘的「显示小鼠」。Windows 和原生 X11 默认使用 `Ctrl + Alt + Shift + H`。Wayland 不注册全局快捷键。
- 用户可能已在「显示 / 隐藏快捷键」里修改或关闭默认组合键。不要替用户更改。如果窗口在「仅桌面显示」层级，移开遮挡桌面的窗口后再检查。
- 对受管安装，在本版本仓库内运行 `sh install.sh start` 或 `.\install.ps1 start`，自定义路径要带上原来的 `--prefix`。Mac 的 `start` 也可唤回旧版。手动解压的 Mac 旧版可用 `open -n "/实际路径/Hard-working Hamster.app"`。同一用户的普通实例会通过单实例锁唤回原窗口。

## 升级至 0.3.3

用户要求先卸载再安装时，按[同机换版教程](docs/UPGRADE.md)执行。只要求升级时，安装助手支持原地替换，安装后自检失败会自动回滚。分开卸装前需先备好新版和可用的旧版回退材料。

1. 核实用户的系统、架构、安装方式与原路径。使用与目标发布包同版本的助手。先取正式包并核对 SHA-256。下载、校验或收据检查失败，保留旧版并说明原因。
2. 通过「退出 Hard-working Hamster」或窗口的 `×` 完全退出，暂时隐藏仍占用单实例锁。受管安装先运行 `status`，自定义路径全程沿用原来的 `--prefix`。手动解压版由用户按[人工步骤](docs/UPGRADE.md#手动解压的旧版)处理。不要强制删除同名目录、入口或个人文件。
3. 用户明确要求分开卸装且已确认受管安装时，执行上表的卸载命令，再以 `--package` 指向已校验的同版本压缩包并加 `--no-start`。普通原地升级跳过卸载。运行 `status` 复核 **Hard-working Hamster 0.3.3**、路径与自检，按用户要求启动。
4. 沿用原来的 `desk_rat` 标识和偏好目录。角色、位置、层级、画风、快捷键和联动偏好继续有效。**不编辑偏好文件，不替用户开启或关闭真实键名。** v0.3.2 及更早版本的「仅本次开启」没有保存。首次升级默认关闭，用户本人选择「开启并记住」后，同一账户保留偏好重装会自动恢复其选择。提醒用户在共享屏幕、输入密码或验证码前关闭真实键名。

Mac 只对正在运行的版本检查输入监控。用户希望排查时，按 [README](README.md#mac-输入监控已打开仍然无法联动) 核对设置和应用路径。在应用已退出时，`open -n "/当前路径/Hard-working Hamster.app" --args --setup-input` 可以直接打开引导窗口。不要自动批准权限。重置会撤销旧授权，不能当作日常安装步骤。

## 系统和文件名

下表列出 [0.3.3 发布页](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/tag/v0.3.3)对应的五个文件名。选择与系统和处理器匹配的一项。若缺少对应文件，用本次源码构建，不要换用旧版压缩包。

| 系统 | 识别方式 | 发布资产 |
| --- | --- | --- |
| macOS Apple 芯片 | `arm64` | `Hard-working-Hamster-0.3.3-macos-arm64.zip` |
| macOS Intel | `x86_64` | `Hard-working-Hamster-0.3.3-macos-x86_64.zip` |
| Windows x64 | `AMD64` / `x86_64` | `Hard-working-Hamster-0.3.3-windows-x86_64.zip` |
| Linux 64 位 Intel / AMD | `x86_64` | `Hard-working-Hamster-0.3.3-linux-x86_64.tar.gz` |
| Linux 64 位 ARM | `aarch64` / `arm64` | `Hard-working-Hamster-0.3.3-linux-arm64.tar.gz` |

本批 Mac 动态库要求 macOS 15 或更新版本。Linux x64 和 ARM64 的 glibc 分别需要 2.34 和 2.39 或更新版本。选包前请核对[平台条件](docs/BUILD.md)，源码构建也需要与本机兼容的依赖。

- macOS 的安装路径为 `~/Applications/Hard-working Hamster.app`。本机构建版使用本地临时签名，尚无 Developer ID 公证。公开下载的版本被系统阻止时，说明签名状态。保留 Gatekeeper 和隔离属性，优先使用用户信任的源码在本机构建。
- Windows 的安装路径为 `%LOCALAPPDATA%\Programs\Hard-working Hamster`，默认创建当前用户开始菜单的 `Hard-working Hamster.lnk`。便携包内的 `Hard-working Hamster.exe` 和旁边的 `Lib`、`DLLs` 等文件必须一起保留。
- Linux 的安装路径为 `~/.local/opt/Hard-working Hamster`。应用菜单入口默认位于 `~/.local/share/applications/io.deskrat.DeskRat.desktop`，支持 `XDG_DATA_HOME`。依赖检查见 [构建说明](docs/BUILD.md)。若没有图形会话，只做 `--no-start` 安装与自检，并在交付中说明没有打开桌面窗口。

## 手动安装

在 [Releases](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/latest) 的 **Assets** 里下载上表对应的压缩包和同名 `.sha256` 到同一空目录。无需 Python 或 uv。确认校验文件指向相同的文件名，并用系统命令核对 SHA-256。结果不一致立即停止。只解压到全新临时目录，确认只包含预期的应用与相对路径，保留原有文件。手动安装不使用脚本收据，之后也要按手动方式更新或卸载。

- **macOS** 使用 `shasum -a 256 -c 文件名.zip.sha256`。使用归档实用工具或 `ditto -x -k` 保留应用符号链接。用 `codesign --verify --deep --strict "Hard-working Hamster.app"` 检查完整性。将应用放到没有同名项目的 `~/Applications`，运行 `"$HOME/Applications/Hard-working Hamster.app/Contents/MacOS/Hard-working Hamster" --self-test` 自检，通过后用 `open "$HOME/Applications/Hard-working Hamster.app"` 启动。
- **Windows** 在 PowerShell 里用 `Get-FileHash -Algorithm SHA256 -LiteralPath .\Hard-working-Hamster-0.3.3-windows-x86_64.zip` 计算摘要，与校验文件的完整 64 位十六进制值比较。通过后用 `Expand-Archive` 解压，保留整个 `Hard-working Hamster` 目录，放入当前用户程序目录。根据用户要求创建指向 `Hard-working Hamster.exe` 的快捷方式。在解压后的应用目录执行 `Start-Process -FilePath ".\Hard-working Hamster.exe" -ArgumentList '--self-test' -Wait -PassThru` 检查退出码，再启动应用。
- **Linux** 在下载目录执行 `sha256sum -c 文件名.tar.gz.sha256`，用 `tar -tzf` 先检查内容，再将目录完整解压到用户可写位置。保留可执行位，运行 `"./Hard-working Hamster/Hard-working Hamster" --self-test` 再正常启动。可以参照 [安装器](tools/install.py) 的 `shortcut` 函数创建桌面入口。

## 完成交付

报告安装来源、系统和架构、版本、应用路径以及自检结果。区分「已通过离屏自检」「已看见窗口」和「已验证跨应用联动」。没有实际验证的项目不要写成通过。在 macOS 上提醒用户可以右键选择「允许键鼠联动…」。如用户已保存开启偏好，联动恢复后会显示键名。不要替用户更改该选择、录制屏幕或输入密码。
