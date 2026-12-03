# 获取容器环境

触发条件：初始缺少辅助容器、用户环境待验证、Dockerfile 存在外部镜像，或后续需要不同工具链/libc 的环境。

目的：取得真实可用、语义兼容的 LoongArch64 镜像及辅助容器。

功能：根据上游文档、Dockerfile 和项目配置，优先选择匹配或经兼容性判断的近似专用语言/工具链镜像；无法推断环境时才默认使用 Debian forky。适合通用 Alpine 环境时选择满足约束的最高稳定版本，构建环境与最终运行镜像分别判断。创建辅助容器，安装 git、ca-certificates、curl 和 docker-cli；apt/apk 环境同时安装 ripgrep。随后验证 Docker socket 和工作区。没有合理可用镜像时保存等待条件，用户提供镜像后验证恢复。

详细规则见 [SKILL.md](SKILL.md)。

Java 优先使用 LCR openjdk 的合适版本，Debian 默认避免从系统源安装 JDK/JRE；已选路线允许 Alpine 时可使用其可用的 LoongArch JRE 包。实际执行 `java -version` 确认 Server VM 而非 Zero VM，需要编译时提供完整 JDK，不擅自切换发行版或路线。

标签查询使用插件根目录中的 `python3 scripts/image_tags.py library/golang`（按需替换仓库名），自动跟随响应头的下一页链接，全部读取后返回标签和页数。查询失败不能视为镜像不存在。按项目的最低版本或精确版本约束评估完整结果，不排除尚未检查的更高版本；选定后仍需验证镜像架构、libc 和实际工具版本。

环境证据记录在资源清单中，注明服务的产物以及环境、命令的标识；获得环境后继续对应构建操作。
