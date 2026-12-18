# BCLA Server

在实际构建机器上安装；客户端安装不会自动部署 Server。先阅读 [环境需求](../docs/server-requirements.md)。

```sh
cp server/deploy.env.example server/deploy.env
# 按需编辑镜像名、容器名和 BCLA_DATA_DIR
./server/deploy.sh check
./server/deploy.sh deploy
```

deploy 构建并启动；build 仅构建；up 使用已有镜像启动；status 查看状态；stdio 提供 MCP 连接；down 只删除受管理服务容器，不删除数据、镜像或任务辅助容器。

镜像定义和容器入口集中在本目录；直接构建时使用源码根目录作为上下文：`docker build -f server/Dockerfile -t bcla-server:local .`。

默认服务容器/镜像为 bcla-server / bcla-server:local。BCLA_DATA_DIR 默认部署用户的 ~/.local/share/bcla；同路径绑定此目录并挂载宿主 Docker socket，无需 DinD。部署配置是受信任 Bash 文件，不应提交秘密。

新服务与原生 BCLA 不得同时写相同数据目录。已有活跃任务先处理进程与备份，再明确切换，不自动迁移。重启服务可能终止 worker，但辅助容器命令未必停止。

服务入口随镜像打包；更新时需重建镜像，并在确认活跃执行后重新创建服务容器，保留数据目录，不能只更新客户端文件。

部署成功后，在客户端按 [服务器配置](../docs/servers.md) 登记 local-docker 或 ssh-docker。不用生成固定远端插件，也不用在提示词中传密码。

高级原生目录模式：`python3 server/native.py check --home /absolute/data`，然后显式运行同参数的 install。它只初始化数据并输出 local-native 配置，不启动独立 Agent、不注册 Codex，也不从容器模式自动回退。旧数据需先离线处理，不能直接并行接入。
