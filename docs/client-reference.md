# 客户端进阶配置

基本安装与发起任务见 [README](../README.md)，服务器地址与连接检查见 [连接配置](servers.md)。下列命令从客户端源码根目录执行。

## SSH 认证

仅用于 `ssh-docker`。SSH 登录的是远端宿主机，再由宿主执行 `docker exec` 连接 Server。

支持以下三种方式，修改 `servers.json` 中目标服务器的 `auth` 字段即可：

| method | 客户端准备 | 远端宿主准备 |
| --- | --- | --- |
| `agent`（默认） | 配好默认密钥、SSH config 或 ssh-agent | 允许公钥认证，登录账户登记对应公钥 |
| `key` | 指定私钥文件；有口令时先用 ssh-agent 解锁 | 同上 |
| `password` | 用环境变量或受限配置提供账户密码 | 允许该账户通过密码或兼容的静态密码交互认证登录 |

远端还需运行 SSH 服务、启动 BCLA Server，并授予登录账户直接操作 Docker 的权限；不自动 sudo。具体准备见 [Server 环境要求](server-requirements.md#账户与权限)。

下例使用 `builder@192.168.1.50:22`；请替换地址、账户和端口。首次先手动登录，核实主机身份后退出：

```sh
ssh -p 22 builder@192.168.1.50
exit
```

### 1. 默认密钥、SSH config 或 ssh-agent

适合已有 SSH 免交互登录配置的情况。省略 `auth` 时也采用此方式。

客户端可在 `~/.ssh/config` 中配置别名：

```sshconfig
Host build-host
    HostName 192.168.1.50
    User builder
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

在 `servers.json` 的 `servers` 中添加如下条目：

```json
{
  "builder-01": {
    "transport": "ssh-docker",
    "host": "build-host",
    "container": "bcla-server",
    "auth": { "method": "agent" }
  }
}
```

远端账户尚未登记公钥时，从客户端执行；需已有可用登录方式，或请管理员安装公钥：

```sh
ssh-copy-id -i ~/.ssh/id_ed25519.pub -p 22 builder@192.168.1.50
```

如私钥有口令，在启动 Agent 的终端提前解锁；已有 ssh-agent 时不必重新启动：

```sh
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
```

使用 ssh-agent 时，在根目录 `.mcp.json` 的 `mcpServers.bcla.env_vars` 中追加 `SSH_AUTH_SOCK`，再在同一终端安装并启动客户端，确保网关能访问已解锁的密钥。

验证不需要交互即可登录：

```sh
ssh -o BatchMode=yes build-host true
```

私钥仅保留在客户端，远端只登记公钥。`SSH config` 是连接参数配置方式，不是额外的认证类型。

### 2. 指定私钥文件

客户端在已有服务器条目中设置地址、账户和 `auth`，无需配置 SSH 别名：

```json
{
  "builder-01": {
    "transport": "ssh-docker",
    "host": "192.168.1.50",
    "user": "builder",
    "port": 22,
    "container": "bcla-server",
    "auth": {
      "method": "key",
      "identity_file": "~/.ssh/id_ed25519"
    }
  }
}
```

远端同样需要登记对应公钥，操作见上一节。有口令的私钥也需提前 `ssh-add`，不能在 BCLA 调用过程中等待输入口令。

### 3. 账户密码

密码有两种提供方式，二选一。

**环境变量（推荐）：**

```json
{ "auth": { "method": "password", "password_env": "BCLA_BUILD_PASSWORD" } }
```

在同一个 Bash 终端输入密码并启动客户端：

```bash
read -rsp 'SSH 密码: ' BCLA_BUILD_PASSWORD
printf '\n'
export BCLA_BUILD_PASSWORD
./install.sh
codex
```

安装器只登记变量名称，不保存密码。首次新增 `password_env` 名称时需重新安装；之后每次从新终端启动 Agent，重新提供变量即可，不必每次安装。其他 Agent 需在其 MCP 启动配置中传入此变量。

**配置文件明文（不推荐）：**

```json
{ "auth": { "method": "password", "password": "替换为账户密码" } }
```

```sh
chmod 600 ~/.config/bcla/servers.json
```

不要同时设置 `password` 和 `password_env`，不要将含密码的配置提交到仓库，也不要把密码发给模型。网关通过 OpenSSH askpass 提供静态密码，不支持验证码等多轮交互登录，也不会替用户输入私钥口令。

### 验证 BCLA 连接

完成任一方式后，从源码根目录执行：

```sh
printf '{"server_id":"builder-01"}' | python3 gateway/main.py --call server_probe
```

确认输出中 `ready: true` 后再发起任务。完整地址配置与默认服务器选择见 [连接配置](servers.md)，失败原因见本页 [常见问题](#常见问题)。

## 安装选项

| 需求 | 命令或设置 |
| --- | --- |
| 只准备包与配置，不向 Codex 注册 | `./install.sh --prepare-only` |
| 使用其他服务器配置文件 | `./install.sh --servers-file "$HOME/.config/bcla/work-servers.json"` |
| 改客户端安装包存储目录 | `./install.sh --home /writable/path/bcla-client` |
| 改客户端任务定位索引 | 启动 Agent 前设置 `BCLA_CLIENT_STATE=/writable/path/client.sqlite3`；默认 `~/.local/state/bcla/client.sqlite3` |

`BCLA_SERVERS_FILE` 也可指定安装器及未带 `--config` 的网关所读配置。已安装插件固定使用安装时的路径；更换路径后重新安装，已有文件不会被安装器覆盖。

`--home`（或安装时的 `BCLA_HOME`）影响客户端包存储，不更改 Server 数据目录；后者在 [服务配置](../server/README.md#修改配置) 中设置。

安装/卸载要求 PATH 指向真实 Codex 二进制。若 `codex` 是包装脚本，替换为实际二进制所在目录：

```sh
PATH=/path/to/codex-bin:$PATH ./install.sh
PATH=/path/to/codex-bin:$PATH ./uninstall.sh
```

缺少 `file` 工具时脚本要求手动确认；这不是让用户确认包装脚本可用。

## 个人配置

辅助容器的[代理配置](proxies.md)可随时修改，无需重新安装。自定义知识库则需要修改技能并重新安装：

默认使用作者的 [bcla-kb](https://github.com/Chris-wh233/bcla-kb.git)。维护自己的知识库时，调整 [use-experience](../skills/use-experience/SKILL.md) 和 [gen-experience](../skills/gen-experience/SKILL.md) 的仓库地址，并遵守 [经验格式](knowledge-layout.md)。

## 任务选项

这些是由 Skills 解释的任务偏好，不是新的命令行参数。

| 选项 | 默认值 | 作用 |
| --- | --- | --- |
| `release_ci_mode` | `manual` | 缺少 Release 但有适用 CI 时，等待用户提供产物；设为 `auto` 则在执行服务器上运行容器构建入口 |
| `kb_publication` | `local-commit` | 生成经验后仅在 Server 上提交；设为 `push-main` 才授权推送知识库 main |

```text
@BCLA 在 builder-01 上构建项目 A 的镜像，release_ci_mode=auto。
@BCLA $bcla:gen-experience 为任务 bcla-... 生成经验，kb_publication=push-main。
```

也可直接在提示词中要求跳过知识库、已有产物或 CI 中的某几项检索，或全部跳过，无需修改配置。可限定整个任务或指定依赖；未跳过的检索及必要的兼容性、ABI 检查和产物验证仍会进行。

```text
@BCLA 构建项目 A 的镜像，本任务跳过知识库、已有产物和 CI 检索。
@BCLA 构建项目 A 的镜像，仅跳过知识库检查。
```

经验默认写在原任务 Server 的知识库；gen-maker 默认导出到该 Server 的 `<BCLA_HOME>/exports/<任务ID>/`。未指定任务时，gen-maker 选择当前会话最近创建的任务，不选择全局最近任务。

## 常见问题

| 提示或现象 | 处理 |
| --- | --- |
| 没有服务器可选 | 检查 `servers.json`，补充服务器条目；不是在提示词中填写密码 |
| `HOST_KEY_UNVERIFIED` | 按连接配置中的 SSH 命令手动核实主机身份 |
| `AUTH_OR_PERMISSION_FAILED` | 检查账户认证、密码变量和构建机 Docker 权限 |
| `SERVICE_NOT_RUNNING` | 在构建机运行 `./server/deploy.sh status`，再按部署说明处理 |
| `SERVER_NOT_READY` 或探测的 `ready` 为 false | 检查服务数据目录可写性及 Docker daemon；不要仅凭 CLI 退出码判断就绪 |
| `INSTANCE_CHANGED` | 核对地址和数据目录是否变更；确认实例身份后再处理绑定，不能直接改投其他机器 |
| `Legacy task data ...` | 按 [修改服务配置](../server/README.md#修改配置) 选择独立目录，或清空旧目录；当前不会自动迁移旧任务 |

实例绑定与断线语义见 [架构说明](architecture.md)，不要把连接失败当作构建已经停止。
