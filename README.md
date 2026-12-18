# BCLA (Build Container for LoongArch)

BCLA 是通过本机或远端原生 LoongArch64 服务执行任务的 Codex 构建插件，支持容器镜像，以及二进制、库、RPM、DEB、分发压缩包等独立产物。它复用 Codex 当前会话和 Agent Loop，通过 Skills 提供构建经验，通过 MCP 工具保存任务状态、管理辅助容器、执行命令并记录结果。

用户可以在同一会话中启动、暂停和恢复构建，也可以在不触发 BCLA 的普通对话中分析任务日志或讨论构建方案。

## 工作方式

使用 `@BCLA` 后，Codex 会根据项目和目标选择构建路线：

1. 选择并验证构建服务器，识别仓库、版本、目标类型及用户约束；多条上游路线尚未选定时先询问用户。
2. 查找可复用的构建经验、LoongArch64 产物和容器镜像。
3. 在 LoongArch64 辅助容器中分析、构建和测试。
4. 保存检查点、资源来源、执行记录和最终产物信息，供后续会话恢复。

Skills 负责镜像选择、依赖获取、源码适配、网络配置和经验复用等决策。MCP 层只提供持久化与执行能力，不替模型选择构建路线。

## 安装

客户端需要 Python 3.10+ 和支持插件的 Codex CLI；远端连接还需 OpenSSH 客户端。客户端不要求 Docker、LoongArch64 或 ABI2.0。实际构建服务单独部署，见 [Server 安装](server/README.md) 和 [基础环境要求](docs/server-requirements.md)。

在源码根目录执行：

```bash
./install.sh
```

安装或更新后开启新的 Codex 会话。只准备本地安装包时使用：

```bash
./install.sh --prepare-only
```

安装器不部署服务、不修改已有服务器配置。编辑 `~/.config/bcla/servers.json`（参考 [示例](gateway/servers.example.json)）后使用；默认服务器留空时会先询问。`BCLA_SERVERS_FILE` 可覆盖配置路径，`BCLA_CLIENT_STATE` 指定客户端定位索引。每台 Server 的任务数据默认位于其 `~/.local/share/bcla`，与客户端安装包存储分开。

卸载插件：

```bash
./uninstall.sh
```

卸载会保留任务记录、workspace、日志、知识库和本地安装包。

安装和卸载会使用 `file` 检查 PATH 中的 `codex`，拒绝脚本包装器；没有 `file` 时请手动确认并输入 y/n。若需指定真实二进制目录，使用 `PATH=/path/to/codex:$PATH ./install.sh` 或对应的 `./uninstall.sh`。帮助及 `--prepare-only` 无需检查 Codex。

## 本机与远端

本机和远端使用同一插件、Skills 和 MCP 网关。服务器配置为 local-docker 或 ssh-docker；无需手写 SSH 调用、传递聊天密码或切换全局插件。不同会话可同时使用不同服务器。

新任务按显式服务器、配置默认值选择；没有默认值则询问。已有任务始终回到原服务器/实例，连接失败不回退本机。服务不存在或未就绪时明确报错，不自动部署。配置、认证、文件上传下载和高级原生模式见 [服务器连接](docs/servers.md)。

例如：

```text
@BCLA 在 builder-01 上构建 beszel 的 Alpine 镜像。
@BCLA 继续 builder-01 上的任务 bcla-...。
```

任务记录、镜像、知识库和导出属于执行服务器。要求保存到客户端时需显式下载，不能把远端路径当作本地文件。服务部署/升级需处理原有活跃执行；不要让原生与容器服务同时写同一数据目录。

## 使用

直接使用 `@BCLA` 加自然语言描述即可，不需要附加技能限定名。每个任务都有 `bcla-...` 格式的 ID。恢复、清理、重启或生成经验时建议明确提供任务 ID。

| 操作 | 示例 |
| --- | --- |
| 开始任务 | `@BCLA 构建 beszel 指定版本的 hub 和 agent 镜像，仅构建 Alpine 版本` |
| 构建独立产物 | `@BCLA 从源码构建 MySQL 8.4.0 的 LoongArch64 RPM，不构建镜像` |
| 恢复任务 | `@BCLA 恢复任务 bcla-...，所需静态资源位于 /tmp/static.zip` |
| 暂停任务 | `@BCLA 暂停当前构建并保存检查点` |
| 重启任务 | `@BCLA 根据刚刚审计结果找出的镜像缺陷重构镜像，已有成功证据和已验证资源可复用，被当前缺陷推翻的那部分证据标记为过期` |
| 清理环境 | `@BCLA 清理任务 bcla-... 的辅助容器` |
| 生成经验 | `@BCLA $bcla:gen-experience 为已完成的任务 bcla-... 生成构建经验` |
| 普通讨论 | `如需讨论任务细节而不继续执行 BCLA，请省略 @BCLA。模型可以结合任务的记录和日志进行分析，但不会主动推进构建。例如：请给我一个简洁的 GitHub Actions 工作流，用于在 x86_64 环境中构建任务 bcla-... 所需的前端资源` |
| 导出构建项目 | `@BCLA $bcla:gen-maker 为任务 bcla-... 生成扁平 Makefile/Dockerfile 项目` |

gen-maker 仅支持镜像任务。导出时可省略任务 ID，默认选择当前会话最近创建的任务，且该任务须为已成功完成的镜像任务。默认输出到执行服务器的 `~/.local/share/bcla/exports/<任务ID>/`。

可选参数：
本质是由 Skills 解释的任务偏好，并无强制校验

| 参数 | 可选值 | 默认值 | 作用 |
| --- | --- | --- | --- |
| release_ci_mode | manual、auto | manual | 当 loongarch64-releases 有可用 CI、但没有所需 Release 时，选择暂停并让用户构建（manual），或在执行服务器上自动运行该 CI 的 scripts/build_in_docker.sh（auto）|
| kb_publication | local-commit、push-main | local-commit | 生成经验后只提交到本地知识库，或明确允许推送到知识库远端 main |

可在首轮请求中指定，例如：

  @BCLA 构建项目 A 的镜像，release_ci_mode=auto

## 数据与边界

- 项目分析、依赖安装、编译和测试在任务辅助容器中执行。workspace 位于所选服务器的 `~/.local/share/bcla/tasks/<task-id>/workspace`，并挂载到容器中的相同路径。
- 辅助容器可以访问宿主 Docker socket。默认安装 git、ca-certificates、curl 和 docker-cli。（使用 apt 或 apk 的环境会额外安装 ripgrep）
- 命令异步执行并保存日志。会话结束不会删除任务，后续可以通过任务 ID 恢复。
- BCLA 只在用户明确要求时清理已登记且归属于该任务的辅助容器。清理不会删除 workspace、镜像或卷。
- 知识库在项目版本下分为 `images/<运行家族>/` 和 `artifacts/<产物类型>/<兼容变体>/`。镜像经验可以引用独立产物经验；先匹配目标类型、已选路线与兼容性，再比较版本。生成经验需要用户主动触发，发布或推送需要明确授权。
- 每条经验通过中文 `README.md` 提供快速构建指导、英文 `recipe.md` 说明详细复用条件，`experience.json` 保存结构化事实；三者共享实际构建定义与补丁。
- 独立产物任务仍在辅助容器中构建和验证，但不强制提供 Dockerfile 或最终镜像。明确要求源码构建时不会用现成主产物代替，第三方依赖仍优先复用。
- Skills 和模型负责技术判断。实际构建结果、镜像架构及基础功能仍需通过任务中的构建和测试证据确认。

## 文件结构

```text
.codex-plugin/plugin.json   插件清单
.mcp.json                   MCP 服务配置
install.sh                  安装入口
uninstall.sh                卸载入口
gateway/                    通用 MCP 网关、连接配置和任务路由
server/                     Server 镜像、容器入口、部署与宿主准入检查
runtime/                    服务端任务存储、辅助容器和命令执行
skills/                     BCLA 构建 Skills
docs/                       任务协议和行为验收说明
scripts/install.py          本地打包与安装实现
scripts/image_tags.py       LCR 镜像标签完整分页查询
scripts/kb_index.py         知识库校验与索引生成
scripts/smoke_container.py  辅助容器冒烟检查
tests/                      运行时与持久化测试
```
