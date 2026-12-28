# 连接层验证

## 自动测试

```sh
python3 -m unittest discover -s tests
```

覆盖服务器选择、默认值变化、任务绑定、实例替换、创建响应丢失与幂等、权限和路径限制、文件流与不完整输入、协议握手，以及宿主 ABI 和部署脚本。部署-shell 测试隔离宿主环境并模拟 Docker；SSH 参数与密码隔离测试不等同于实际认证。

## 真实 Docker 冒烟

先构建服务镜像，选取已存在的 LoongArch64 辅助镜像：

```sh
docker build -f server/Dockerfile -t bcla-server:test .
python3 scripts/smoke_gateway.py \
  --service-image bcla-server:test \
  --helper-image lcr.loongnix.cn/library/alpine:3.24.4
```

脚本只使用临时目录、独立服务和自建辅助容器，验证双实例、默认隔离、任务恢复、二进制上传/下载、辅助执行和服务工具。结束清理测试容器/数据，不删除镜像，也不连接已安装服务或现有任务库。

本轮已在原生 LoongArch64 上用本地 Debian forky 基础镜像构建服务，并通过此测试。它证明本机真实容器链路，不证明独立远端机器或完整项目构建已验收。

## 仍需用户环境联调

- 独立远端机器上的 SSH 密钥/agent/密码认证、主机密钥登记、Docker 账户权限。
- 真实网络断线与远端重启，确认既有执行状态后恢复，不重复提交。
- 非 LoongArch 客户端以及实际 Agent 的插件安装和 Skills 加载。
- 真实任务的 KB 同步、经验生成、gen-maker 和客户端下载；结构/脚本测试不能替代这些模型行为验收。

参考 [服务器配置](servers.md)、[环境需求](server-requirements.md) 和 [行为验收](behavior-evaluation.md)。协议层沿用共享的 stdio 适配，网关不依赖 特定 Agent 的 SDK 或会话数据库。
