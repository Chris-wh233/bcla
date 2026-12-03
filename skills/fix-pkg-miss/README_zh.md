# 缺失资源处理

触发条件：已识别的必需非镜像产物尚未验证并可用，包括项目自身发行包、库、工具和生成文件；在选择源码构建之前触发，不必先构建失败。

目的：优先复用现有资源，避免不必要的源码构建和辅助生成链移植。

功能：按指定顺序查找资源并验证真实消费者，评估现有 CI、源码兜底或外部生成，记录来源和恢复条件。支持 manual/auto 两种 CI 行为；符合条件的架构无关产物可等待用户在 x86 等环境生成。Java 产物使用前扫描本地库并处理不兼容依赖。

完整流程见 [SKILL.md](SKILL.md)，来源及 LuaJIT 特例见 [sources.md](references/sources.md)，Java 检查见 [java-native.md](references/java-native.md)。
