# BCLA

面向 LoongArch64 ABI2.0 的 AI Agent 插件，支持 Codex 和 DeepSeek Harness（DSH）。用于便捷构建容器镜像，以及二进制、库、RPM、DEB、分发压缩包等独立产物。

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

| Agent | 安装命令 | 使用入口 |
| --- | --- | --- |
| [Codex](docs/agents/codex.md) | `./install.sh --agent codex` | 输入 `@BCLA` |
| [DSH](docs/agents/dsh.md) | `./install.sh --agent dsh` | 输入 `/bcla` |

直接运行 `./install.sh` 可交互选择。安装或更新后重启 Agent 并开新会话。客户端需要 Bash、Python 和对应 Agent，远端连接还需 OpenSSH。

## 发起任务

选中入口后（codex 使用 @bcla；dsh 使用 /bcla），输入需求。把下列示例的项目、版本和任务 ID 换成实际值。

任务 ID 为 `bcla-...`，通常包含在回复的工作区路径中；不确定时可直接询问模型当前任务 ID。

| 操作 | 示例 |
| --- | --- |
| 构建镜像 | `在 builder-01 上构建 beszel v0.18.8 的 hub 和 agent 镜像，只要 Alpine 版本` |
| 构建独立产物 | `构建 MySQL 8.4.0 的 RPM 包` |
| 暂停 | `暂停任务 bcla-...` |
| 恢复 | `恢复 builder-01 上的任务 bcla-...，所需资源位于该服务器的 /tmp/static.zip` |
| 提供本地文件 | `将客户端 /tmp/static.zip 上传到任务 bcla-... 的工作区，验证后恢复任务` |
| 修正成功任务 | `根据刚刚定位的问题修复任务 bcla-... 的镜像，并重新验证` |
| 清理任务容器 | `清理任务 bcla-... 的环境` |
| 生成经验 | `为任务 bcla-... 生成构建经验` |
| 导出镜像项目 | `为任务 bcla-... 生成扁平项目，并下载到客户端 /tmp/bcla-export` |

只讨论任务、不继续执行时，不必调用 BCLA，例如：`给我一个简易的 Workflow ，使用 github 的 x86 机器生成任务 bcla-... 需要的前端资源`。

经验生成和项目导出均需主动请求；gen-maker 只支持成功的镜像任务。任务选项见 [进阶用法](docs/client-reference.md#任务选项)。

任务完成或取消后自动停止带任务标签的容器；暂停或等待用户时保留运行环境。主动清理会删除任务所属的辅助容器和临时容器，保留工作区和镜像。

## 更新与卸载

更新源码后再次运行 `./install.sh`；Server 更新按 [服务管理](server/README.md#管理服务) 操作。

```sh
./uninstall.sh --agent codex  # 或 --agent dsh
```

卸载只移除所选 Agent 的 BCLA 注册和安装文件，保留 Server、连接配置和历史任务数据。安装时指定了 `--home`，卸载时请传入相同路径。详见[客户端参考](docs/client-reference.md)。

## 进一步阅读

- [Server 环境要求](docs/server-requirements.md)：安装前准备与权限。
- [架构与执行边界](docs/architecture.md)：组件、任务定位、数据和工具职责。
- [知识库结构](docs/knowledge-layout.md)：经验文件与目录规范。
- [验证方法](docs/connection-validation.md)：自动测试与真实容器冒烟。
