# 日常开发与发布新版本

推送代码会更新 [GitHub 仓库](https://github.com/jerseybeyondlimit/hard-working-hamster) 的当前分支。用户通过安装助手下载的是 [Latest 正式版](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/latest) 中与检出版本同名的安装包。普通 `git push` 不会生成或替换安装包。

以下命令在仓库根目录的 macOS 终端执行。每一步成功后再继续。例子中的 `0.3.3` 仅表示待发布的新版本。

## 日常提交

开始开发前检查当前分支和本地改动。在干净的 `main` 上同步远端。

```sh
git status -sb
git pull --ff-only
uv sync --locked --group build
```

修改后运行测试，选择要提交的文件，核对差异再推送。下面以修改 README 为例。新增文件也要显式加入。

```sh
uv run --locked --group build python -m pytest -q
uv run --locked --group build python -m desk_rat --self-test
git add -- README.md
git diff --cached --check
git diff --cached
git commit -m "Update the installation guide"
git push
git status -sb
```

如果远端已有新提交，先用 `git fetch origin` 和 `git log --oneline --left-right HEAD...origin/main` 检查分叉，再合并或变基。不要强推覆盖别人的工作。推送后可用 `git rev-list --left-right --count HEAD...@{upstream}` 检查，两个数字都是 0 表示提交已同步。

## 发布新版本

### 1. 准备版本和源码

1. 把 [pyproject.toml](../pyproject.toml) 的 `[project].version` 和 [src/desk_rat/__init__.py](../src/desk_rat/__init__.py) 的 `__version__` 改成相同的三段数字，例如 `0.3.3`。仅 Git 标签带 `v` 前缀。
2. 运行 `uv lock` 后检查 `uv.lock`。若依赖有变，按[维护依赖与插画](BUILD.md#维护依赖与插画)同步两份依赖清单。更新 [AI_INSTALL.md](../AI_INSTALL.md) 的包名、升级说明与[验证记录](TESTING.md)，保留历史记录的原始版本号。
3. 按[日常提交](#日常提交)测试并提交本次代码、版本文件和文档。先在本地完成[恢复路径验证](TESTING.md#隐藏和恢复)，运行 `git rev-parse HEAD` 记下完整提交号，使用该提交打包。验证通过后再从 `main` 运行 `git push`。在新版本号进入 `main` 到正式包发布这段时间内，安装助手找不到同版本的包时会转入源码构建。

### 2. 用同一个提交打包

在每个构建环境检出上一步的提交，核对 `git rev-parse HEAD`。使用干净的构建目录，按[各平台打包步骤](BUILD.md#按平台打包)生成 macOS ARM64、macOS Intel、Windows x64、Linux x64 和 Linux ARM64 五个包。Windows 与 Linux x64 也可以[跨平台组包](BUILD.md#从其他系统组装-x64-便携包)。每个平台都要核实实际测试范围。

在汇总机上新建空目录 `dist/0.3.3/`。只放入这次的 5 个压缩包和对应的 5 个 `.sha256`。保留原文件名和原始校验文件。下面的命令先校验各包，再用原始校验文件生成汇总清单。目录中已有 `SHA256SUMS` 时先检查其来源，不要覆盖。

```sh
(
  set -eu
  version=$(uv run --locked --group build python -c 'import desk_rat; print(desk_rat.__version__)')
  out="dist/$version"
  uv run --locked --group build python tools/verify_release.py --all --dir "$out"
  cd "$out"
  set -- Hard-working-Hamster-"$version"-*.sha256
  test "$#" -eq 5
  for sum in "$@"; do
    shasum -a 256 -c "$sum"
  done
  set -C
  cat "$@" > SHA256SUMS
  shasum -a 256 -c SHA256SUMS
)
```

### 3. 打标签并发布

在构建所用的同一份源码上运行，先把 `version` 改成实际版本号。提示输入时粘贴各平台构建记录中相同的完整提交号。已有同名标签时停下核对，不要移动或覆盖已发布的标签。

```sh
(
  set -eu
  version=0.3.3
  printf '请输入构建所用的完整提交号 '
  read -r build_commit
  git fetch origin main --tags
  test "$(git branch --show-current)" = main
  test -z "$(git status --porcelain)"
  test "$(git rev-parse HEAD)" = "$build_commit"
  test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
  test "$(uv run --locked --group build python -c 'import desk_rat; print(desk_rat.__version__)')" = "$version"
  uv run --locked --group build python tools/verify_release.py --all --dir "dist/$version"
  (cd "dist/$version" && shasum -a 256 -c SHA256SUMS)
  git tag -a "v$version" -m "Hard-working Hamster $version" "$build_commit"
  git push origin "refs/tags/v$version"
)
```

1. 登录 GitHub，打开[新建 Release](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/new)。选择刚推送的标签，例如 `v0.3.3`。填写标题、变更摘要、平台限制和升级注意事项。
2. 在 **Attach binaries** 区域上传 5 个压缩包、5 个同名 `.sha256` 和 1 个 `SHA256SUMS`。逐个核对共 11 个附件。保留 `dist/` 在本地，不提交安装包、凭据、日志或个人设置。
3. 需要稍后发布时选 **Save draft**。正式发布时取消 **Pre-release**，如显示 **Set as the latest release** 就勾选它，再点 **Publish release**。确认 [Latest](https://github.com/jerseybeyondlimit/hard-working-hamster/releases/latest) 指向新标签。GitHub 另行提供两个源码包。[GitHub 发布说明](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

### 4. 验证公开下载

以下命令从公开地址全新克隆，强制使用正式包，在独立临时目录安装、自检并卸载。核对输出版本和目标架构。检查失败时保留临时目录排查。Mac 缺少 Python 根证书时，先按[安装指南](../AI_INSTALL.md#mac-下载证书排查)处理。

```sh
(
  set -eu
  work=$(mktemp -d)
  echo "$work"
  git clone --depth 1 https://github.com/jerseybeyondlimit/hard-working-hamster.git "$work/source"
  cd "$work/source"
  sh install.sh --release-only --no-start --prefix "$work/app"
  sh install.sh status --prefix "$work/app"
  sh uninstall.sh --prefix "$work/app"
)
```

Linux 可用相同的安装检查。Windows 在 PowerShell 使用 `install.ps1` 和 `uninstall.ps1`，沿用相同参数并指定临时目录。详细步骤见 [Agent 安装指南](../AI_INSTALL.md)。
