# 配置服务器连接

在客户端操作，先确认 [Server 已启动](../server/README.md)。本页命令均从客户端 BCLA 源码根目录执行。

## 1. 创建配置文件

```sh
mkdir -p ~/.config/bcla
```

将下面一种配置保存为 `~/.config/bcla/servers.json`。已有配置时合并所需条目，不覆盖原文件。

### 服务在本机

```json
{
  "schema_version": 1,
  "default_server": "localhost",
  "servers": {
    "localhost": {
      "transport": "local-docker",
      "container": "bcla-server"
    }
  }
}
```

### 服务在远端

替换下面的地址、账户和端口。SSH 账户权限见 [环境要求](server-requirements.md#账户与权限)。

```json
{
  "schema_version": 1,
  "default_server": "builder-01",
  "servers": {
    "builder-01": {
      "transport": "ssh-docker",
      "host": "192.168.1.50",
      "user": "builder",
      "port": 22,
      "container": "bcla-server",
      "description": "构建机1",
      "auth": { "method": "agent" }
    }
  }
}
```

服务器 ID（如 `builder-01`）须以英文字母或数字开头，只能包含英文字母、数字、`_`、`.` 和 `-`；`default_server` 和工具参数 `server_id` 均填写此 ID。`description` 可填写中文名称，建议各服务器名称唯一。

`agent` 使用已配置的 SSH 密钥/agent。先在客户端手动登录并确认主机身份：

```sh
ssh -p 22 builder@192.168.1.50
# 登录后执行 exit 返回客户端
```

SSH config 别名、指定密钥和密码认证见 [ssh认证](client-reference.md#ssh-认证)。

## 2. 验证连接

辅助容器默认直连。需要按服务器设置代理时，见[代理配置](proxies.md)。

选择上面配置的服务器 ID：

```sh
printf '{}' | python3 gateway/main.py --call server_list
printf '{"server_id":"builder-01"}' | python3 gateway/main.py --call server_probe
```

本机服务将 `builder-01` 换为 `localhost`。探测结果中应有 `ready: true`；失败时先按 [常见问题](client-reference.md#常见问题) 排查，再开始构建。

## 3. 安装客户端

返回 [快速开始](../README.md#快速开始) 安装插件并开启新会话。

## 多台服务器

将多个条目放进同一个 `servers` 对象，参考 [完整示例](../gateway/servers.example.json)。`default_server` 填默认服务器 ID；设为 `null` 时，新任务先询问使用哪一台。

指定执行机器的提示词：

```text
@BCLA 在 builder-01 上构建项目 A 的镜像。
```

也可以使用 `description` 中的中文名称，例如 `@BCLA 在构建机1上构建项目 A 的镜像`。模型通过服务器列表将描述匹配到对应 ID；描述不是工具参数支持的别名。

任务恢复时仍使用原服务器。路径归属、任务绑定及连接失败的处理规则见 [架构说明](architecture.md)。
