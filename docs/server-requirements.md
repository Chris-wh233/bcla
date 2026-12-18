# Server 基础环境需求

## 宿主

- 原生 Linux/LoongArch64、glibc、新世界 ABI2.0；musl、ABI1.0 和其他架构拒绝部署。客户端不做这些检查。
- Python 3.10+、Bash、coreutils（uname、ls、mkdir、realpath、sha256sum 等）、glibc 信息工具 getconf。
- 双链接器路径同时存在时，需要 readelf（通常由 binutils 提供）检查宿主实际 ls 的 interpreter。只有新路径存在则不额外要求 readelf。
- Docker Engine 与 CLI，可访问本机 `/var/run/docker.sock`，支持 build、exec、inspect、同路径 bind、init、重启策略和 nofile 配置；不继承指向其他机器的 Docker context。
- 从源码取部署文件时需要 Git；归档部署则需要相应解包工具。仅启动已有服务镜像不要求 Git。
- 远端连接需要运行中的 SSH 服务；纯本机部署不要求 sshd。SSH 客户端在网关机器上。

不要求宿主安装项目的 Go、JDK、Rust、Node.js 或 GCC。不要为了构建缺包自动修改宿主系统。

## 账户和目录

SSH 账户不必是 root，但必须能免交互连接并直接使用 Docker inspect/exec；管理部署时还需对应的 build/run/start/remove 权限。网关不自动 sudo 或修改账户组。

Docker socket 授权本身具有高权限含义，不是多租户隔离。不使用 chmod 666 开放 socket；由管理员配置账户/组并重新登录验证。

安装账户需有数据目录或其父目录的写入/进入权限。服务容器以 root 写出的文件通过服务工具读取和传输，不要求 SSH 用户绕过权限直接读取。

BCLA_HOME 使用本机文件系统，支持 SQLite 锁和原子重命名，并以宿主相同绝对路径挂载。保留足够磁盘空间、inode、内存和 Docker 存储；实际需求随任务变化，不预设统一容量门槛。Git 身份、私有源认证和网络能力按任务需要准备，不复制客户端凭据。

## 容器与原生模式

服务 Dockerfile 提供 Python（含 sqlite3）、Docker CLI、Git、CA、curl、ripgrep、tar、Bash、make、patch。实际项目工具链仍在辅助容器中。

辅助容器继续安装 git、ca-certificates、curl、docker-cli；apt/apk 环境附加 ripgrep。只安装 Docker 客户端，不默认安装 daemon、compose 或 buildx。

高级 local-native 模式要求宿主具备相同服务依赖，部署前仍先执行宿主检查。原生与容器服务不能同时写同一数据目录；升级不会自动迁移旧 worker。

## 只读检查

```sh
./server/deploy.sh check
```

检查宿主、ABI、必需命令、Docker 权限及数据目录/父目录可写性，不创建目录、安装软件或启动容器。缺失可选 Git 不阻止已有镜像启动；必需项失败则拒绝部署。正式 build/up/deploy 使用同一检查，status/down 不受 ABI 检查阻止。

检测到没有实例标识的旧任务库时拒绝自动接管，需另选空 BCLA_DATA_DIR 或先显式离线迁移、备份。不要直接用仍有原生 worker 运行的数据目录部署服务。

仅有 `/lib64/ld-linux-loongarch-lp64d.so.1` 允许；仅有 `/lib64/ld.so.1` 拒绝；两者都有以 ls 的 ELF interpreter 判断；均无或无法确认则拒绝。安装检查只针对宿主，不在服务容器内重复判断 ABI。
