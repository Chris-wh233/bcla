# 架构与执行边界

本文件说明模型和工具必须遵守的执行位置、路由及数据规则。安装使用从 [README](../README.md) 开始；配置字段与认证示例见 [客户端参考](client-reference.md)。

## 组件

```text
Agent + 客户端 Skills
       │ MCP
       ▼
连接网关 ── 本机 Docker / SSH + Docker ── Server 容器
                                              │ 宿主 Docker socket
                                              ▼
                                        任务辅助容器
```

- Agent 负责循环、工具调用和技术判断。
- Skills 随客户端安装，指导资源获取、适配、验证与经验复用。
- 网关只管理连接、服务探测、任务定位和传输。
- Server 保存事实并执行操作，不运行独立模型或另一个 Agent Loop。

主要目录：`gateway/` 为连接层，`server/` 为镜像与部署，`runtime/` 为服务业务核心，`skills/` 为工作指引，`scripts/` 为安装和维护工具，`tests/` 为统一测试入口。

## 服务器路由

1. 新任务使用显式指定的服务器，否则读取配置默认值；两者都没有时先 `server_list`，等待用户选择，不创建任务或环境。
2. `server_list` 返回脱敏配置，不逐个连接；`server_probe` 验证实际 BCLA 服务、接口、实例、Docker 和数据可写性。构建前须确认就绪，配置中有条目不代表服务存在。
3. 默认值失效、认证失败、服务不可达或接口不兼容时反馈错误；不自动部署服务、不回退客户端或其他机器。
4. 任务使用 `server_id + instance_id + task_id` 定位。返回的服务身份适用于环境、执行和文件引用；恢复与经验/项目生成沿用原绑定，不套用新默认值。
5. 仅有任务 ID、且客户端没有唯一绑定时，询问服务器或依据明确证据定位；不能选择全局最近任务或编造会话 ID。

Server 数据目录保存稳定实例 UUID；保留数据重建容器不改变它。首次连接登记身份；已知别名对应新 UUID 时停止，核实并取得用户确认后才可通过 `server_probe(accept_instance_id=...)` 接受新实例。旧任务不会因此迁移到新实例。

客户端索引只保存实例信任、任务定位和幂等创建绑定，不复制进度。任务状态、决策和产物事实以服务端为准；读写与 request_key 规则见 [任务协议](task-protocol.md)。

## 文件与工具归属

"Host"、`BCLA_HOME`、工具返回的路径及本地镜像均属于所选 Server，不是 Agent 机器。远端和客户端恰好有同名路径也不能互换。

- 项目分析、源码获取/修改、安装、编译和测试：通过 `environment_exec` 在辅助容器执行。
- 任务记录与日志：使用 task_*、execution_read；accepted 小文件仍由 task_file 保存和读取。
- 服务端小文件：使用 service_file，写入限于 workspace、knowledge、exports、packages，不覆盖任务库或 accepted 证据。
- 镜像标签查询、知识库 Git/索引、导出组装及静态检查：使用 service_exec，purpose 为 metadata、knowledge 或 export；它是异步操作，须轮询 execution_read，不是项目构建 shell。
- 服务端共享脚本/模板通过 service_exec 的 `$BCLA_PLUGIN_ROOT` 访问；数据目录使用 `$BCLA_HOME`。不把服务端路径交给客户端普通 shell/文件工具。

知识库读写、Git 身份/凭据及默认导出位于原 Server，不复制客户端全局配置。需要本地输入或输出时显式传输；仅给出客户端路径不意味着 Server 已取得该文件。

### 文件传输

file_transfer 指定 direction、local_path、server_path 和服务/任务定位。字节通过独立流传输，不进入模型 JSON 上下文。

- 目标不能存在，父目录须存在；不覆盖用户文件，不把未完成的本地下载发布为最终输出。
- 目录保留必要权限和内部相对符号链接，拒绝路径逃逸；特殊文件或硬链接需先封装归档再传。
- 单次上限为 20 GiB、100 万条目、一小时；超过时拆分或另行传输。
- 上传后仍需在真实消费者中验证版本、格式和兼容性；不能仅凭传输成功接受产物。

## 连接与执行生命周期

网关只转发请求，不自动重试有副作用的操作。异步命令在 Server 中保存记录；连接或 Agent 会话结束不等于取消命令，也不会触发下一轮模型分析。

Server 重启可能终止 worker，辅助容器里的进程却可能继续运行。恢复前检查执行记录及真实容器状态；UNKNOWN、TIMED_OUT 或响应丢失不代表未执行，不能盲目重新提交。

停止任务容器不代表独立后台进程已退出。连接失败无法保存远端检查点时，必须说明未保存，不能声称已将任务置为暂停。工作记录的字段、事务和结果解释规则由 [任务协议](task-protocol.md) 定义。

任务进入成功或取消状态后，Server 按完整 `bcla.task` 标签停止运行中的容器；暂停和等待用户不触发。仅在用户要求清理环境时批量删除容器。排除用户提供的容器，保留 workspace、镜像和卷。详见[容器生命周期](task-protocol.md#environment-cleanup)。

## 部署与数据边界

宿主安装检查验证原生 Linux/LoongArch64、glibc 和 ABI2.0，仅在部署入口检查，不重复判断自有服务镜像的 ABI。新加载器为 `/lib64/ld-linux-loongarch-lp64d.so.1`，旧加载器为 `/lib64/ld.so.1`；仅有新路径允许、仅有旧路径拒绝；双路径时检查实际 ls 的 interpreter，无法确认则拒绝。

服务数据以宿主相同绝对路径绑定，辅助容器沿用工作区路径，以便宿主 Docker 正确解析兄弟容器 bind 来源。默认 bootstrap 工具与实现见 [get-container-image](../skills/get-container-image/SKILL.md)；具体工具链不放进宿主。

兄弟容器的 bind 来源必须是宿主可见的工作区绝对路径，不能使用只在辅助容器内存在的路径。

`BCLA_HOME/records.sqlite3` 与 tasks 目录共同构成任务数据；备份需停止写入并一同保留。旧库没有实例标识时不自动接管，需备份、离线迁移或另选空目录。多个运行实例不能同时管理同一目录，数据复制也不应造成两个活跃实例冒用同一 UUID。

Server 通过 Docker socket 获得高权限执行能力，不提供多租户安全隔离。任务的“成功”是模型依据实际交付物和验证记录作出的结论，不是工具认证；知识库不可用可回退分析，缺少验证事实不能靠聊天推测补齐。
