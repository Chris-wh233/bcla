# Server 环境要求

仅针对构建机；安装步骤见 [Server 部署](../server/README.md)。

## 必需环境

- 原生 Linux/LoongArch64、glibc、ABI2.0；不支持 musl、ABI1.0 或其他架构。
- Python 3.10+、Bash、coreutils、glibc 的 `getconf`。
- Docker Engine 与 CLI，可访问本机 `/var/run/docker.sock`。
- SSH 服务仅在远端连接时需要；从 Git 获取源码时需要 Git。

## 账户与权限

SSH 账户不必为 root，但需能免交互认证、执行 Docker `inspect/exec`；负责部署的账户还需 `build/run/start/remove` 权限。可先在构建机检查：

```sh
id
docker --host unix:///var/run/docker.sock info
```

无权限时由管理员配置账户/组后重新登录，不要用 `chmod 666` 开放 socket。BCLA 不自动 sudo；Docker socket 授权具有高权限含义，不提供多租户隔离。

## 数据与运行依赖

数据目录或其父目录须允许安装账户写入/进入，位于支持 SQLite 锁和原子重命名的本机文件系统；同时为 Docker 存储和任务准备足够空间、inode 与内存。

Server 镜像自带服务工具；辅助容器按任务安装工具链。Git 提交身份、私有源凭据和网络访问按需在服务端准备，不复制客户端全局凭据。

旧任务库、挂载、ABI 检查细节见 [部署与数据边界](architecture.md#部署与数据边界)。安装器报告缺失条件，不自动安装宿主软件。
