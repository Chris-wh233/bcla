# 部署 BCLA Server

在实际构建机执行；本机和远端部署方式相同。先满足 [环境要求](../docs/server-requirements.md)，再进入完整 BCLA 源码的根目录。

## 启动

如果这台机器有 BCLA 1.0 留下的工作目录，先按 [修改配置](#修改配置) 处理，避免默认目录与旧任务库冲突。

```sh
./server/deploy.sh check
./server/deploy.sh deploy
./server/deploy.sh status
```

`check` 只检查，不安装软件或创建数据；`deploy` 构建镜像并启动服务。

默认配置：

| 项目 | 默认值 |
| --- | --- |
| 服务容器 | `bcla-server` |
| 服务镜像 | `bcla-server:local` |
| 宿主数据目录 | 部署用户的 `~/.local/share/bcla` |

启动后，回到客户端按 [连接配置](../docs/servers.md) 登记此服务。

## 修改配置

`Legacy task data ... choose a separate BCLA_DATA_DIR` 表示所选目录已有旧数据库，缺少服务实例标识。不需要旧数据时直接删除旧目录即可，或者通过 BCLA_DATA_DIR 指定新的 BCLA 数据库目录。

首次需要自定义时复制示例；已有配置直接编辑，不要覆盖：

```sh
cp server/deploy.env.example server/deploy.env
```

例如，在 `server/deploy.env` 中设置独立数据目录：

```sh
BCLA_IMAGE=bcla-server:local
BCLA_CONTAINER=bcla-server
BCLA_DATA_DIR="$HOME/.local/share/bcla-server"
```

保存后重新执行启动步骤。新目录应为空，或已属于当前服务；旧目录及其中任务、文件保持不动，不会自动导入新 Server。

没有 `server/deploy.env` 时，也可以在同一终端临时指定目录后启动：

```sh
export BCLA_DATA_DIR="$HOME/.local/share/bcla-server"
./server/deploy.sh check
./server/deploy.sh deploy
```

要让之后的启动、升级和删除命令持续使用相同目录，请写入上述配置文件；文件中的设置优先于同名环境变量。仅需替换构建基础镜像时设置 `BCLA_BASE_IMAGE`；可用字段以源码中的 `server/deploy.env.example` 为准。

## 管理服务

所有命令从源码根目录执行：

| 命令 | 用途 |
| --- | --- |
| `./server/deploy.sh build` | 只构建服务镜像 |
| `./server/deploy.sh up` | 使用已有本地镜像启动服务 |
| `./server/deploy.sh status` | 查看状态 |
| `./server/deploy.sh stdio` | 连接服务的 MCP 标准输入输出入口，供诊断使用 |
| `./server/deploy.sh down` | 删除受管理的服务容器，保留数据、镜像和任务辅助容器 |

升级前先处理活跃任务并备份数据，再执行：

```sh
./server/deploy.sh build
./server/deploy.sh down
./server/deploy.sh up
```

不要让多个服务实例管理同一数据目录。停止服务不保证辅助容器里的命令停止；进程、挂载及恢复细节见 [执行边界](../docs/architecture.md#连接与执行生命周期)。

