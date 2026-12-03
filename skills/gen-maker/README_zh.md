# gen-maker：生成扁平构建项目

触发条件：用户明确要求将成功的 BCLA 镜像任务导出为独立 Dockerfile/Makefile 项目。不支持独立产物任务。

```text
@BCLA $bcla:gen-maker 为任务 bcla-... 生成扁平构建项目
```

未指定任务时，选择当前会话最近创建的任务；无法确认归属时询问任务 ID。默认输出到 `<BCLA_HOME>/exports/<任务ID>/`，也可指定目录。

功能：从实际验收文件和执行证据恢复构建，保留上游 Dockerfile 风格、有效适配及全部目标，仅携带构建必需输入和许可证。根据真实来源决定在线下载或本地 COPY；替换过依赖的 Java 发行包携带已验证的最终产物。详细来源决策见 [SKILL.md](SKILL.md#decide-what-belongs-in-the-project)。

生成时检查输入、补丁准备和 Make 命令，不自动构建、推送、生成经验或恢复任务，也不修改原任务及工作区。静态检查不代表导出的项目已经实际构建通过。

交付回复说明输出位置、用法、前置产物、镜像标签及验证范围。完整规则见 [SKILL.md](SKILL.md)。
