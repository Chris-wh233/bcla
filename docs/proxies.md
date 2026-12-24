# 辅助容器代理

在客户端配置。不需要代理时跳过本文档。使用自定义服务器配置路径时，将 `proxies.json` 放在该配置文件旁。

已有部署首次启用此功能时，请先[升级 Server](../server/README.md) 并重新安装客户端，以便辅助容器初始化也能使用代理。

## 1. 定义代理

在 BCLA 源码根目录执行：

```sh
mkdir -p ~/.config/bcla
cp -n gateway/proxies.example.json ~/.config/bcla/proxies.json
```

编辑 [示例配置](../gateway/proxies.example.json)，将 `office` 下的地址改为**构建机辅助容器能访问的代理地址**，不是客户端的回环地址。可在 `proxies` 中添加更多标签，命名规则同服务器 ID。

- `http_proxy` 和 `https_proxy` 均必填，使用 HTTP 或 HTTPS URL，可指向同一地址。不支持账号密码、令牌或 SOCKS。执行诊断记录可能保留地址。
- `no_proxy` 可选，填写绕过代理的主机或域名数组。网关自动生成大小写环境变量，具体匹配由容器内的工具执行。

## 2. 绑定服务器

在 `servers.json` 中为目标服务器添加 `proxy` 和可选的 `proxy_mode`。例如：

```json
{
  "schema_version": 1,
  "default_server": "builder-01",
  "servers": {
    "builder-01": {
      "transport": "ssh-docker",
      "host": "build-host",
      "proxy": "office",
      "proxy_mode": "fallback"
    }
  }
}
```

本机服务同样适用。每台服务器可绑定一个标签，多台服务器可共用同一标签。删除两个字段即可恢复直连。

| 配置 | 默认路线 | 网络故障时可尝试 |
| --- | --- | --- |
| 不绑定 | 直连 | 无代理备选 |
| `fallback`（默认） | 直连 | 代理 |
| `always` | 代理 | 直连 |

按[验证连接](servers.md#2-验证连接)检查返回的 `proxy` 字段。列表和探测只展示配置状态、标签及模式，不测试代理连通性。`INVALID_PROXY` 表示应检查该服务器的引用、模式及配置文件。修改后下一次调用生效，无需重装或重建辅助容器；已启动的命令不变。

## 使用范围

仅影响辅助容器初始化和直接执行的命令。网络故障时，Skill 判断能否安全切换路线并重试一次；工具不会自动重放命令。必需操作无可用路线时暂停，修正配置后可恢复任务。

不改变 SSH、知识库同步、Docker 守护进程拉取镜像、Dockerfile 构建阶段或测试容器的网络。
