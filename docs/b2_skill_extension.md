# B2 Skill 工具函数模块扩展说明

## 模块定位

B2 是 Agent 系统中的 Skill 工具函数模块，只负责实现可执行工具函数，不生成 Tool Schema，不处理 messages，不调用 LLM。B2 接收工具参数，执行确定性工具函数，并返回 JSON 可序列化的 SkillResult。

## 已完成内容

### 基础 Skill

- calculator
- file_reader
- local_file_search
- table_analyzer
- format_converter

### 进阶功能

- enhanced local_file_search：支持多文件类型、Top-K、score、snippet、line_start、line_end。
- read_and_convert：复合 Skill，支持读取 txt/md、截断、转换为 markdown/json 并保存。
- code_executor：受限 Python 代码执行，支持 sandbox、timeout、max_output_chars。
- common_errors：统一 9 类错误码。
- common_paths：统一 allowed_roots 与 max_file_size_mb 文件安全控制。
- risk_control：在 B3 工具层对高风险工具和文件型工具注入限制。
- regression scripts：提供 B2 一键回归测试和 Markdown 报告。

## 统一错误码

已验证 9 类错误码：

- E_VALIDATION
- E_FILE_NOT_FOUND
- E_PERMISSION_DENIED
- E_UNSUPPORTED_FORMAT
- E_TIMEOUT
- E_SANDBOX_VIOLATION
- E_RUNTIME
- E_OUTPUT_TOO_LARGE
- E_IO_TRANSIENT

## B3 接口验证

已验证：

- advanced_tools schema 能生成；
- schema 中包含 read_and_convert 和 code_executor；
- B3 能调用 read_and_convert；
- B3 默认能拦截 code_executor；
- B3 显式启用后能调用 code_executor。

## 回归测试

运行命令：

```bash
bash scripts/run_b2_regression.sh
```
