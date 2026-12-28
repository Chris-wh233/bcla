# DSH 客户端

在运行 DSH 的 Linux 机器上安装。需要 PATH 中有 dsh、Python 3.7+（推荐受维护的较新版本）和支持独立 MCP server row 的 Web profile。客户端不检查 LoongArch ABI。

```sh
./install.sh --agent dsh
```

重启 Web，开新会话，在技能菜单中选择：

- `bcla`：构建、暂停、恢复或清理任务。例如“在 builder-01 上构建项目 A 的镜像”。
- `bcla-gen-experience`：为已完成任务生成经验。
- `bcla-gen-maker`：导出已完成的镜像项目。

恢复或跨 Agent 操作建议写明任务 ID。普通讨论无需选技能。内部规则由入口按需读取，允许 Agent 读取 BCLA 客户端安装目录；不要另行全局安装内部技能。

## 注册与排查

安装器在 `$DSH_HOME`（默认 `~/.dsh`）的 `profiles/web/cordis.patch.yml` 注册一个 `bcla` stdio 服务，在 `skills/` 写入三个入口。其他 profile 可能看见用户技能，但只有 Web 注册了服务。无需再从设置中重复添加 MCP。

标准 CLI 可用 `dsh --profile web --dump-config` 在本地检查 `bcla-mcp-server`；此命令只验证配置合成。若 dsh 是固定启动 Web 的包装脚本，直接重启 Web 即可。在会话中让 Agent 调用 `server_list` 确认工具可用；实际构建机还需按[连接配置](../servers.md)验证。

重复安装可更新。已有同名技能、服务或手动修改的受管内容需先检查冲突。卸载执行 `./uninstall.sh --agent dsh`，保持相同的 DSH_HOME 和安装路径，随后重启 Web。
