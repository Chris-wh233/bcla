# 服务器连接与任务定位

客户端安装 Skills 和 MCP 网关；Server 保存任务并控制构建机器上的 Docker。两者独立安装，客户端不要求 LoongArch64 或 Docker。

## 配置

在 `~/.config/bcla/servers.json` 配置服务器，参考 [示例](../gateway/servers.example.json)。`BCLA_SERVERS_FILE` 可覆盖配置路径，`BCLA_CLIENT_STATE` 可覆盖客户端连接索引（默认 `~/.local/state/bcla/client.sqlite3`）。这些文件不放在插件缓存中。

- `local-docker`：本机 `docker exec`，默认容器 `bcla-server`。
- `ssh-docker`：SSH 到指定机器，再连接同一种常驻服务容器。支持 host、user、port、container 和 auth。
- `local-native`：高级原生目录模式，必须显式给出 root（服务源码目录）、home（数据目录）和可选 python；不从 Docker 模式自动回退。不要与容器同时管理同一数据目录。

认证优先使用 SSH config 和 agent（`{"method":"agent"}`）；指定密钥用 `{"method":"key","identity_file":"~/.ssh/id_ed25519"}`。密码可用 `{"method":"password","password_env":"BCLA_BUILD_PASSWORD"}`，或权限为 0600 的配置中的 password。环境变量引用需要由 Agent 的 MCP 启动配置明确传给网关；安装器自动登记安装时已有配置中的 password_env 名称，新增名称后重新安装或调整 Agent 启动配置。CLI 调用可直接继承当前环境。不在提示词、工具参数或日志中填写密码。

先由用户验证并登记 SSH 主机密钥。网关使用 StrictHostKeyChecking=yes、不分配 TTY，不自动 sudo 或部署服务。密码方式通过 OpenSSH askpass，不把密码拼进 argv；不会把主机确认提示作为密码回答。

## 选择与验证

新任务使用显式 server_id，否则用 default_server；默认留空则先 server_list 并询问。默认失效、服务不在运行、认证失败或无构建能力均反馈错误，不改投本机或其他服务器。

server_list 只显示脱敏配置，不连接全部机器。server_probe 检查实际服务、API、实例 UUID、Docker 和数据目录就绪状态；ready=false 不应继续创建或启动构建。

首次连接记录实例身份；重建容器保留数据目录就保留 UUID。别名连接到新 UUID 时停止，只有用户确认后才用 server_probe 的 accept_instance_id 接受新实例；原任务仍绑定旧 UUID，不随确认自动迁移。

已有任务优先使用记录的 server_id、instance_id、task_id。仅有任务 ID 且客户端没有绑定时要求指定服务器，不套用 default_server。不同会话没有共享的 current-server。配置默认值改变不影响旧任务或已登记的幂等创建请求。

## 文件与操作位置

工具返回的 server 定位适用于所有路径和镜像。本地机器上即使存在同名目录也不能代替远端文件。

- 项目分析、修改、编译、安装和测试：environment_exec，在目标任务辅助容器执行。
- 任务数据：task_*、execution_read；小型服务文件：service_file。写入限于 workspace、knowledge、exports、packages，不覆盖任务库和 accepted 记录。
- 镜像标签查询、知识库 Git/索引、导出组装和静态检查：service_exec，purpose 为 metadata、knowledge 或 export。命令异步执行，轮询 execution_read；使用 `$BCLA_PLUGIN_ROOT` 访问服务端共享脚本/模板，`$BCLA_HOME` 访问服务数据。它不是另一个项目构建 shell。
- 客户端输入与输出：file_transfer。指定 direction、local_path、server_path 和服务器定位；目标不能存在，父目录必须存在。传输失败不覆盖已存在文件。目录支持内部相对符号链接；特殊文件或硬链接请先封装为归档文件再传输。

file_transfer 的数据通过独立流传输，不进入 JSON；单次上限 20 GiB、100 万条目、一小时，超限需拆分或另行传输。上传后仍需在实际消费者环境验证。默认知识库与 gen-maker 导出都留在 Server；下载到本地需明确请求。

## 不依赖 Agent 的调用

任意支持 stdio MCP 的 Host 可注册：`python3 /path/to/bcla/gateway/main.py`。不要注册 runtime/server.py 作为统一客户端入口。

也可直接诊断，不加载任何 Codex 会话信息：

```sh
printf '{}' | python3 gateway/main.py --call server_list
printf '{"server_id":"builder-01"}' | python3 gateway/main.py --call server_probe
```

断线、超时不代表命令停止；保留 request_key，先读执行记录和真实容器状态。网关不自动重试有副作用调用，不自行恢复 Agent 循环。
