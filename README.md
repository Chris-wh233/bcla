# BCLA

面向 LoongArch64 ABI2.0 的 AI Agent 插件，目前支持 Codex。用于便捷构建容器镜像，以及二进制、库、RPM、DEB、分发压缩包等独立产物。

## 快速开始

客户端运行 Agent，构建机运行容器形式的 Server。两者可以是同一台机器。

取得完整源码；后续命令均在项目根目录执行。远端构建机也需要一份源码。

```sh
git clone https://github.com/Chris-wh233/bcla.git
cd bcla
```

1. 在构建机按 [Server 部署](server/README.md) 启动服务。
2. 在客户端按 [连接配置](docs/servers.md) 配置本机或远端服务器，并验证连接。
3. 按需配置[服务器代理](docs/proxies.md)或[个人知识库](docs/client-reference.md#个人配置)，然后安装客户端：

安装/卸载时要求 PATH 指向真实 Codex 二进制。若 codex 是包装脚本，替换为实际二进制所在目录。

```sh
PATH=/path/to/codex-bin:$PATH ./install.sh
codex
```

安装或更新后开启新会话。客户端需要 Bash、Python 3.10+ 和 Codex CLI；连接远端时还需 OpenSSH 客户端。

## 发起任务

在会话中输入 `@BCLA` 加需求即可。把下列示例的项目、版本和任务 ID 换成实际值。

任务 ID 为 `bcla-...`，通常包含在回复的工作区路径中；不确定时可直接询问模型当前任务 ID。

| 操作 | 示例 |
| --- | --- |
| 构建镜像 | `@BCLA 在 builder-01 上构建 beszel v0.18.8 的 hub 和 agent 镜像，只要 Alpine 版本` |
| 构建独立产物 | `@BCLA 从源码构建 MySQL 8.4.0 的 LoongArch64 RPM，不构建镜像` |
| 暂停 | `@BCLA 暂停任务 bcla-... 并保存检查点` |
| 恢复 | `@BCLA 恢复 builder-01 上的任务 bcla-...，所需资源位于该服务器的 /tmp/static.zip` |
| 提供本地文件 | `@BCLA 将客户端 /tmp/static.zip 上传到任务 bcla-... 的工作区，验证后恢复任务` |
| 修正成功任务 | `@BCLA 根据刚刚定位的问题修复任务 bcla-... 的镜像，并重新验证` |
| 清理任务容器 | `@BCLA 清理任务 bcla-... 的环境，保留工作区` |
| 生成经验 | `@BCLA $bcla:gen-experience 为任务 bcla-... 生成构建经验` |
| 导出镜像项目 | `@BCLA $bcla:gen-maker 为任务 bcla-... 生成扁平项目，并下载到客户端 /tmp/bcla-export` |

只讨论、不继续执行时，省略 `@BCLA` 并指出任务 ID，例如：`给我一个简易的 Workflow ，使用 github 的 x86 机器生成任务 bcla-... 需要的前端资源`。

经验生成和项目导出均需主动请求；gen-maker 只支持成功的镜像任务。任务选项见 [进阶用法](docs/client-reference.md#任务选项)。

任务完成或取消后自动停止带任务标签的容器；暂停或等待用户时保留运行环境。主动清理会删除任务所属的辅助容器和临时容器，保留工作区和镜像。

## 更新与卸载

更新源码后再次运行 `./install.sh`；Server 更新按 [服务管理](server/README.md#管理服务) 操作。

```sh
PATH=/path/to/codex-bin:$PATH ./uninstall.sh
```

卸载会注销本地市场并清理 BCLA 的 `marketplace` 和 `packages`，保留 Server、连接配置和历史任务数据。安装时指定了 `--home`，卸载时请传入相同路径。详见[客户端参考](docs/client-reference.md)。

## 进一步阅读

- [Server 环境要求](docs/server-requirements.md)：安装前准备与权限。
- [架构与执行边界](docs/architecture.md)：组件、任务定位、数据和工具职责。
- [知识库结构](docs/knowledge-layout.md)：经验文件与目录规范。
- [验证方法](docs/connection-validation.md)：自动测试与真实容器冒烟。
