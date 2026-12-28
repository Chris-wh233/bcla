# Codex 客户端

使用 Python 3.10+ 和真实 Codex 二进制。若 PATH 中的 codex 是包装脚本，先指定二进制所在目录：

```sh
export PATH=/path/to/codex-bin:$PATH
./install.sh --agent codex
codex
```

缺少 `file` 时需手动确认 PATH 指向真实二进制。

新会话中使用 `@BCLA 构建项目 A 的镜像`。生成经验和导出可分别指定 `@BCLA $bcla:gen-experience`、`@BCLA $bcla:gen-maker`。

运行 `./uninstall.sh --agent codex` 注销 bcla-local 市场并移除安装包。自定义路径和认证见[客户端参考](../client-reference.md)。
