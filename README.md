# B2：Skill 工具函数模块

本仓库为 Agent 实训项目的个人模块仓库，主要记录本人负责的 **B2：Skill 工具函数模块**。

B2 为完整 Agent 系统提供可以实际执行的底层工具能力，包括安全计算、本地文件读取、文件检索、表格分析、格式转换，以及进阶的复合工具、受限代码执行、统一错误处理和风险控制。

---

## 1. 模块概述

### 1.1 模块名称

`B2：Skill 工具函数模块`

### 1.2 模块说明

B2 模块负责实现 Agent 系统中可以被实际执行的工具函数，使 Agent 不仅能够生成文本，还能够完成计算、读取本地文件、检索资料、分析表格和生成结构化文件等操作。

本模块支持两种使用方式：

1. 通过 `code/b2_run_skill.py` 独立读取 JSON 输入并运行指定 Skill；
2. 由 B3 工具层根据 `configs/tools.yaml` 动态加载并执行。

B2 只负责实现可执行函数及其业务结果，不负责：

- 调用大语言模型；
- 生成 AIMessage；
- 决定 Agent 的规划流程；
- 管理对话记忆；
- 生成 Tool Schema。

各 Skill 返回可 JSON 序列化的 Python `dict`。B3 在此基础上进一步包装统一的 `SkillResult` 和 `ToolMessage`，并交回 Agent Runtime 继续执行。

### 1.3 完成情况概览

| 类型 | 完成情况 |
|---|---|
| 基础要求 | 已完成 calculator、file_reader、local_file_search、table_analyzer、format_converter 五个基础 Skill |
| 进阶要求 | 已完成增强文件检索、复合 Skill、安全代码执行、统一错误码和风险限制 |
| 可独立运行的演示 | 支持通过 `code/b2_run_skill.py` 读取 JSON 输入并独立执行 |
| 与团队系统集成情况 | 已通过 B3 Tool Layer、`tools.yaml` 和 Tool Call 机制接入完整 Agent |
| 回归测试 | B2 回归测试 23 项全部通过，`passed=23`、`failed=0` |
| 安全测试 | 动态导入、反射访问、符号链接越界和风险上限测试均通过 |

---

## 2. 环境、模型与数据依赖

### 2.1 运行环境

| 项目 | 要求 |
|---|---|
| Python 版本 | 推荐 Python 3.10 |
| 必要依赖 | 项目 `requirements.txt` 中声明的 Python 依赖 |
| 是否需要模型 | 不需要 |
| 是否需要 GPU | 不需要 |
| 是否需要外部数据集 | 不需要 |

B2 可以脱离大语言模型独立运行。模块中的计算、文件处理、检索和表格分析均在本地完成，不需要加载 Qwen 等模型。

### 2.2 模型依赖

本模块不依赖任何大语言模型，独立演示时无需下载模型。

团队完整系统中的模型加载由 B4 模块负责，不属于 B2 的职责范围。

### 2.3 数据集或样例数据依赖

本模块不需要下载外部数据集，演示和测试数据均已包含在项目中。

| 数据或文件 | 来源 | 项目内相对路径 | 用途 |
|---|---|---|---|
| 文本与 Markdown 样例 | 自行构造 / 项目自带 | `data/docs/` | 文件读取、文件检索和格式转换 |
| CSV/TSV 表格 | 自行构造 / 项目自带 | `data/tables/`、`data/b2_search_demo/` | 表格分析和多格式检索 |
| Skill 输入样例 | 自行构造 | `data/tool_inputs/` | 正常、异常和边界场景测试 |
| Tool Call 样例 | 自行构造 | `data/messages/` | 验证 B3 对 B2 的加载和调用 |
| 搜索演示文件 | 自行构造 | `data/b2_search_demo/` | 验证 txt、md、csv、tsv、json、py 检索 |

### 2.4 安装步骤

```bash
conda create -n agent python=3.10 -y
conda activate agent

pip install -r requirements.txt
```

以下演示命令默认从项目根目录执行。

---

## 3. 文件结构与接口边界

### 3.1 文件结构

以下只列出与 B2 模块直接相关的文件。

```text
B2/
├── code/
│   ├── b2_run_skill.py
│   └── b3_tool_layer.py
├── skills/
│   ├── __init__.py
│   ├── calculator.py
│   ├── file_reader.py
│   ├── local_file_search.py
│   ├── table_analyzer.py
│   ├── format_converter.py
│   ├── read_and_convert.py
│   ├── code_executor.py
│   ├── common_errors.py
│   └── common_paths.py
├── configs/
│   ├── tools.yaml
│   └── tools_code_executor_enabled.yaml
├── data/
│   ├── tool_inputs/
│   ├── messages/
│   ├── docs/
│   ├── tables/
│   └── b2_search_demo/
├── scripts/
│   ├── check_b2_error_codes.py
│   ├── render_b2_regression_report.py
│   ├── run_b2_regression.py
│   └── run_b2_regression.sh
├── docs/
│   ├── b2_skill_extension.md
│   └── images/
│       ├── b2_calculator_success.png
│       ├── b2_file_reader_error.png
│       ├── b2_local_file_search.png
│       ├── b2_read_and_convert.png
│       ├── b2_code_executor_sandbox.png
│       └── b2_b3_code_executor_disabled.png
└── README.md
```

### 3.2 主要文件说明

| 文件 / 模块 | 作用 |
|---|---|
| `code/b2_run_skill.py` | B2 独立命令行入口，负责读取输入、调用 Skill、包装结果和保存日志 |
| `skills/calculator.py` | 安全计算算术表达式 |
| `skills/file_reader.py` | 读取 data 目录中的本地文本文件 |
| `skills/local_file_search.py` | 对本地多种格式文件进行排序检索 |
| `skills/table_analyzer.py` | 分析 CSV 或 TSV 表格 |
| `skills/format_converter.py` | 将文本转换为 Markdown 或 JSON 文件 |
| `skills/read_and_convert.py` | 组合文件读取和格式转换 |
| `skills/code_executor.py` | 在受限环境中执行 Python 代码 |
| `skills/common_errors.py` | 将异常转换为统一错误码和错误结构 |
| `skills/common_paths.py` | 统一处理路径、允许目录和文件大小限制 |
| `code/b3_tool_layer.py` | B3 对 B2 的参数校验、动态加载、风险控制和结果包装 |
| `configs/tools.yaml` | 定义基础工具集、高级工具集和默认风险控制 |
| `scripts/run_b2_regression.py` | 执行完整 B2 回归测试 |

### 3.3 接口边界

| 类型 | 来源 / 去向 | 数据格式 | 说明 |
|---|---|---|---|
| 独立输入 | 用户或测试脚本 | JSON 文件 | 由 `b2_run_skill.py` 读取 |
| 函数输入 | B3 Tool Layer | Python 关键字参数 | 根据 Tool Call 中的 `args` 调用 |
| 业务输出 | CLI 或 B3 | 可 JSON 序列化的 `dict` | 包含各 Skill 的实际业务结果 |
| 包装输出 | B3 | SkillResult / ToolMessage | 包含状态、输入、输出、错误和耗时 |
| 文件输出 | `outputs/` | JSON、JSONL、Markdown、JSON 文件 | 保存执行结果、生成文件和运行日志 |

B2 与其他模块的边界如下：

```text
B1 / Agent Runtime
        ↓ Tool Call
B3 / Tool Layer
        ↓ 参数校验、风险控制、动态加载
B2 / Skill 函数
        ↓ 业务结果 dict
B3 / SkillResult 与 ToolMessage
        ↓
B1 继续执行后续 Agent 流程
```

---

## 4. 基础要求实现与演示

### 4.1 基础功能说明

本模块完成了项目要求中的五个基础 Skill。

| Skill | 主要输入 | 主要输出 | 功能 |
|---|---|---|---|
| `calculator` | `expression` | `result` | 安全计算算术表达式 |
| `file_reader` | `path`、`max_chars` | 文件内容、字符数、来源、截断状态 | 读取 txt 或 md 文件 |
| `local_file_search` | `query`、`root_dir`、`file_types`、`top_k` | 路径、分数、行号、摘要 | 检索本地文件 |
| `table_analyzer` | `path`、`max_rows_preview`、`describe` | 行列数、列名、预览、统计结果 | 分析 CSV/TSV 表格 |
| `format_converter` | `text`、`target_format`、`output_filename` | 转换文本、生成文件路径 | 转换为 Markdown 或 JSON |

所有基础 Skill 均具备：

- 输入类型和必填字段校验；
- 正常输入样例；
- 异常输入样例；
- 可 JSON 序列化的输出；
- 统一的状态、错误和耗时记录；
- 独立命令行运行入口。

### 4.2 基础功能实现路径

| 文件 / 函数 | 作用 |
|---|---|
| `calculator.calculator` | 解析 AST，仅允许受支持的算术节点和运算符 |
| `file_reader.file_reader` | 检查文件路径、格式、大小和最大返回字符数 |
| `local_file_search.local_file_search` | 遍历文件、计算排序分数并生成摘要片段 |
| `table_analyzer.table_analyzer` | 读取 CSV/TSV 数据并计算行列信息和数值统计 |
| `format_converter.format_converter` | 将键值文本转换为 Markdown 或格式化 JSON |
| `b2_run_skill.py` | 负责统一执行、异常捕获、结果保存和日志记录 |

基础功能执行流程：

```text
输入 JSON
→ 选择 Skill
→ 参数检查
→ 执行业务函数
→ 捕获异常
→ 生成 SkillResult
→ 保存 JSON 结果与 JSONL 日志
```

### 4.3 基础功能输入格式与样例

| Skill | 样例文件 | 主要字段 |
|---|---|---|
| calculator | `data/tool_inputs/tool_input_calculator.json` | `expression` |
| file_reader | `data/tool_inputs/tool_input_file_reader.json` | `path`、`max_chars` |
| local_file_search | `data/tool_inputs/tool_input_file_search.json` | `query`、`root_dir`、`file_types`、`top_k` |
| table_analyzer | `data/tool_inputs/tool_input_table_analyzer.json` | `path`、`max_rows_preview`、`describe` |
| format_converter | `data/tool_inputs/tool_input_format_converter.json` | `text`、`target_format`、`output_filename` |

异常样例包括：

| 样例文件 | 用途 |
|---|---|
| `data/tool_inputs/tool_input_calculator_error.json` | 验证非法算术表达式 |
| `data/tool_inputs/tool_input_file_reader_error.json` | 验证文件不存在错误 |
| `data/tool_inputs/tool_input_file_search_error.json` | 验证搜索参数不合法 |
| `data/tool_inputs/tool_input_table_analyzer_error.json` | 验证表格路径或格式不合法 |
| `data/tool_inputs/tool_input_format_converter_error.json` | 验证不支持的目标格式 |

### 4.4 基础功能演示命令

#### Calculator

```bash
python code/b2_run_skill.py \
  --skill calculator \
  --input data/tool_inputs/tool_input_calculator.json \
  --outdir outputs/B2_skills/calculator
```

#### File Reader

```bash
python code/b2_run_skill.py \
  --skill file_reader \
  --input data/tool_inputs/tool_input_file_reader.json \
  --outdir outputs/B2_skills/file_reader
```

#### Local File Search

```bash
python code/b2_run_skill.py \
  --skill local_file_search \
  --input data/tool_inputs/tool_input_file_search.json \
  --outdir outputs/B2_skills/local_file_search
```

#### Table Analyzer

```bash
python code/b2_run_skill.py \
  --skill table_analyzer \
  --input data/tool_inputs/tool_input_table_analyzer.json \
  --outdir outputs/B2_skills/table_analyzer
```

#### Format Converter

```bash
python code/b2_run_skill.py \
  --skill format_converter \
  --input data/tool_inputs/tool_input_format_converter.json \
  --outdir outputs/B2_skills/format_converter
```

运行后应观察到：

- 终端输出生成结果文件路径；
- 输出目录中生成 `<skill_name>_result.json`；
- 结果中包含 `status`、`input`、`output`、`error` 和 `latency_ms`；
- 异常样例被转换为结构化错误，不会直接导致完整系统崩溃。

### 4.5 基础功能输出格式

统一结果示例：

```json
{
  "skill_name": "calculator",
  "status": "success",
  "input": {
    "expression": "23 * 17 + 9"
  },
  "output": {
    "result": 400
  },
  "error": null,
  "latency_ms": 0.044
}
```

主要输出文件：

| 输出文件 | 格式 | 说明 |
|---|---|---|
| `<skill>_result.json` | JSON | 最近一次 Skill 执行结果 |
| `skill_run_log.jsonl` | JSONL | 多次运行的追加日志 |
| `converted.md` / `converted.json` | Markdown / JSON | format_converter 生成的文件 |

### 4.6 基础功能结果截图

#### Calculator 正常执行

输入表达式 `23 * 17 + 9`，返回计算结果 `400`，并记录输入、输出、执行状态和耗时。

![Calculator 正常执行结果](docs/images/b2_calculator_success.png)

#### File Reader 异常处理

当目标文件不存在时，模块返回结构化错误 `E_FILE_NOT_FOUND`，不会使主程序直接崩溃。

![File Reader 文件不存在错误](docs/images/b2_file_reader_error.png)

---

## 5. 进阶要求实现与演示

### 5.1 选择的进阶要求

| 进阶要求 | 是否完成 | 对应文件 / 函数 | 简要说明 |
|---|---|---|---|
| 增强本地文件检索 | 是 | `skills/local_file_search.py` | 支持多格式、排序、行号和摘要 |
| 复合 Skill | 是 | `skills/read_and_convert.py` | 将读取和格式转换组合为一次调用 |
| 安全代码执行 | 是 | `skills/code_executor.py` | 提供超时、输出限制和沙箱检查 |
| 统一错误码 | 是 | `skills/common_errors.py` | 将不同异常转换为统一错误结构 |
| 文件与路径风险限制 | 是 | `skills/common_paths.py` | 提供允许目录、文件大小和真实路径检查 |
| B3 风险控制 | 是 | `code/b3_tool_layer.py`、`configs/tools.yaml` | 高风险工具默认关闭并统一注入风险参数 |
| 自动回归测试 | 是 | `scripts/run_b2_regression.py` | 自动执行正常、异常和集成测试 |

---

### 5.2 进阶功能一：增强本地文件检索

#### 功能说明

基础搜索只能判断关键词是否存在。增强后的 `local_file_search` 支持：

- txt、md、csv、tsv、json、py 多种文件格式；
- 查询词词频统计；
- IDF 权重；
- 文件名匹配加分；
- `SequenceMatcher` 模糊匹配；
- 结果综合排序；
- 返回最佳摘要片段；
- 返回命中行号；
- 文件大小限制；
- 允许访问目录限制；
- 符号链接真实路径检查；
- 防止通过 symlink 读取允许目录以外的文件。

#### 实现路径

| 文件 / 函数 | 作用 |
|---|---|
| `_normalize_extensions` | 校验并标准化文件扩展名 |
| `_query_terms` | 拆分和校验查询词 |
| `_document_frequency` | 计算查询词文档频率 |
| `_line_score` | 计算单行关键词和模糊匹配得分 |
| `_best_snippet` | 提取最佳命中片段和行号 |
| `_resolve_search_file` | 解析真实路径并阻止符号链接越界 |
| `local_file_search` | 完成遍历、读取、排序和结果返回 |

处理流程：

```text
遍历候选文件
→ 解析真实路径
→ 检查 allowed_roots
→ 检查文件大小
→ 读取文本
→ 计算词频与 IDF
→ 计算模糊匹配分数
→ 提取最佳片段
→ 排序并返回 top_k
```

#### 输入格式与样例

```json
{
  "query": "Agent 工具调用",
  "root_dir": "docs",
  "file_types": ["txt", "md"],
  "top_k": 5
}
```

#### 演示命令

```bash
python code/b2_run_skill.py \
  --skill local_file_search \
  --input data/tool_inputs/tool_input_local_file_search_advanced.json \
  --outdir outputs/B2_advanced/local_file_search
```

#### 输出格式

| 字段 | 格式 | 说明 |
|---|---|---|
| `path` | 字符串 | 相对于 data 根目录的文件路径 |
| `score` | 数值 | 综合相关性得分 |
| `line_start` | 整数 | 摘要开始行 |
| `line_end` | 整数 | 摘要结束行 |
| `snippet` | 字符串 | 最相关的文本片段 |

#### 示例图片

![增强本地文件检索结果](docs/images/b2_local_file_search.png)

---

### 5.3 进阶功能二：复合 Skill `read_and_convert`

#### 功能说明

`read_and_convert` 将两个连续步骤组合为一次工具调用：

1. 读取本地 txt 或 Markdown 文件；
2. 将读取内容转换为 Markdown 或 JSON；
3. 将转换结果写入输出目录。

相比 Agent 分别调用 `file_reader` 和 `format_converter`，复合 Skill 可以减少工具调用轮数，并降低中间文本在消息链中的传输开销。

#### 实现路径

| 文件 / 函数 | 作用 |
|---|---|
| `skills/read_and_convert.py` | 组合读取和转换流程 |
| `skills/file_reader.py` | 提供安全文件读取 |
| `skills/format_converter.py` | 提供格式转换与文件写入 |
| `configs/tools.yaml` | 将复合 Skill 注册到 `advanced_tools` |

执行流程：

```text
文件路径
→ 安全读取
→ 按 max_chars 截断
→ 转换目标格式
→ 写入 generated 目录
→ 返回源文件、目标格式、输出路径和字符数
```

#### 输入格式与样例

```json
{
  "path": "docs/agent_intro.txt",
  "target_format": "markdown",
  "output_filename": "agent_intro_summary.md",
  "max_chars": 500
}
```

#### 演示命令

```bash
python code/b2_run_skill.py \
  --skill read_and_convert \
  --input data/tool_inputs/tool_input_read_and_convert.json \
  --outdir outputs/B2_advanced/read_and_convert
```

#### 输出格式

| 字段 | 格式 | 说明 |
|---|---|---|
| `source` | 字符串 | 源文件相对路径 |
| `target_format` | 字符串 | 目标格式 |
| `output_path` | 字符串 | 生成文件路径 |
| `num_chars` | 整数 | 转换字符数 |
| `truncated` | 布尔值 | 是否发生截断 |

#### 示例图片

![Read and Convert 执行结果](docs/images/b2_read_and_convert.png)

---

### 5.4 进阶功能三：受限代码执行 `code_executor`

#### 功能说明

`code_executor` 用于在本地执行受限 Python 代码。

由于代码执行属于高风险能力，该工具默认不会在基础工具集中开启，只有使用明确允许代码执行的配置时才能被 B3 调用。

当前安全措施包括：

- 使用 AST 解析并检查代码；
- 禁止危险模块导入；
- 禁止 `importlib` 动态导入；
- 禁止 `eval`、`exec`、`compile`、`open` 等函数；
- 禁止 `getattr`、`setattr`、`globals`、`locals` 等反射能力；
- 禁止访问 `__class__`、`__builtins__` 等双下划线名称或属性；
- 在独立临时目录中执行；
- 使用 Python `-I` 隔离模式；
- 禁止程序读取标准输入；
- 限制执行时间；
- 限制 stdout 和 stderr 长度；
- 执行结束后自动删除临时目录。

#### 主要风险限制

| 限制 | 默认值 |
|---|---:|
| 最大执行时间 | 3 秒 |
| 最大输出字符数 | 8000 |
| 是否默认启用 | 否 |
| 危险模块导入 | 禁止 |
| 动态导入和反射访问 | 禁止 |
| 双下划线属性访问 | 禁止 |

#### 输入格式与样例

正常执行样例：

```json
{
  "code": "print(23 * 17 + 9)",
  "timeout_seconds": 3,
  "max_output_chars": 8000
}
```

沙箱违规样例：

```json
{
  "code": "import socket\nprint('network')",
  "timeout_seconds": 3,
  "max_output_chars": 8000
}
```

#### 演示命令

正常代码执行：

```bash
python code/b2_run_skill.py \
  --skill code_executor \
  --input data/tool_inputs/tool_input_code_executor.json \
  --outdir outputs/B2_advanced/code_executor_normal
```

沙箱违规测试：

```bash
python code/b2_run_skill.py \
  --skill code_executor \
  --input data/tool_inputs/tool_input_code_executor_sandbox_error.json \
  --outdir outputs/B2_advanced/code_executor_sandbox_error
```

超时测试：

```bash
python code/b2_run_skill.py \
  --skill code_executor \
  --input data/tool_inputs/tool_input_code_executor_timeout.json \
  --outdir outputs/B2_advanced/code_executor_timeout
```

#### 输出格式

当代码尝试导入受限模块时，返回：

```json
{
  "status": "error",
  "output": null,
  "error": {
    "code": "E_SANDBOX_VIOLATION",
    "type": "SandboxViolationError",
    "message": "blocked import: socket",
    "retriable": false
  }
}
```

#### 示例图片

![Code Executor 沙箱拦截结果](docs/images/b2_code_executor_sandbox.png)

> 说明：当前实现属于课程项目中的受限代码执行环境，并不等同于 Docker、虚拟机或操作系统低权限用户提供的生产级强隔离沙箱。

---

### 5.5 进阶功能四：统一错误处理

#### 功能说明

`skills/common_errors.py` 将 Python 异常转换为统一的结构化错误。

统一错误结构：

```json
{
  "code": "E_FILE_NOT_FOUND",
  "type": "FileNotFoundError",
  "message": "file not found: docs/missing.txt",
  "retriable": false
}
```

主要错误码：

| 错误码 | 典型场景 |
|---|---|
| `E_VALIDATION` | 参数类型错误、缺少字段或数值范围非法 |
| `E_FILE_NOT_FOUND` | 输入文件不存在 |
| `E_PERMISSION_DENIED` | 文件路径超出允许目录 |
| `E_UNSUPPORTED_FORMAT` | 输入或目标格式不支持 |
| `E_SANDBOX_VIOLATION` | 代码违反沙箱限制 |
| `E_TIMEOUT` | 代码执行超过最大时间 |
| `E_OUTPUT_TOO_LARGE` | 文件或程序输出超过上限 |

统一错误处理使 B1 和 B3 不需要根据不同 Skill 解析不同异常类型。

---

### 5.6 进阶功能五：路径和风险控制

#### 文件路径控制

`skills/common_paths.py` 提供：

- data 根目录路径解析；
- 相对路径规范化；
- `allowed_roots` 检查；
- 文件大小检查；
- 符号链接真实路径检查；
- 越界路径拒绝。

文件类工具在实际读取文件前会检查解析后的真实路径，防止通过 `../` 或符号链接访问允许目录之外的文件。

#### 风险控制配置

默认配置示例：

```yaml
risk_control:
  code_executor_enabled: false
  max_file_size_mb: 5
  max_output_chars: 8000
  allowed_roots:
    - ../data
    - ../outputs
```

风险控制规则：

- `code_executor` 默认关闭；
- 文件类工具不能突破最大文件大小；
- 调用方设置更严格的限制时，保留更严格限制；
- 调用方设置更宽松的限制时，压缩到系统上限；
- 文件只能位于配置允许的目录中。

---

### 5.7 自动回归测试

#### 演示命令

Linux 环境：

```bash
bash scripts/run_b2_regression.sh
```

也可以直接运行 Python 脚本：

```bash
python scripts/run_b2_regression.py
```

#### 回归结果

```text
total: 23
passed: 23
failed: 0
all_passed: true
```

回归测试覆盖：

- 五个基础 Skill 正常执行；
- 增强文件检索；
- 路径越界；
- 文件大小限制；
- `read_and_convert` 正常和异常流程；
- `code_executor` 正常执行；
- 沙箱违规；
- 执行超时；
- 输出超限；
- B3 高级 Tool Schema；
- B3 执行复合 Skill；
- B3 默认禁用代码执行；
- B3 显式启用代码执行；
- 统一错误码映射。

额外定向安全测试覆盖：

- 正常代码仍可执行；
- `importlib` 动态导入被拒绝；
- 双下划线反射访问被拒绝；
- Linux 符号链接越界被拒绝；
- 文件大小上限合并逻辑正确。

---

## 6. 与团队系统的集成说明

### 6.1 集成方式

B2 通过 B3 Tool Layer 接入团队完整 Agent。

完整调用链：

```text
用户输入
→ B1 Agent Runtime
→ B4 或 Mock LLM 生成 Tool Call
→ B3 读取 tools.yaml
→ B3 校验工具名称和参数
→ B3 应用 risk_control
→ B3 动态导入 B2 Skill
→ B2 返回业务结果 dict
→ B3 包装为 SkillResult 和 ToolMessage
→ B1 将工具结果加入消息链
→ Agent 继续生成最终回答
```

### 6.2 Tool 配置

`configs/tools.yaml` 定义了两个工具集合：

```yaml
toolsets:
  basic_tools:
    - calculator
    - file_reader
    - local_file_search
    - table_analyzer
    - format_converter

  advanced_tools:
    - calculator
    - file_reader
    - local_file_search
    - table_analyzer
    - format_converter
    - read_and_convert
    - code_executor
```

B3 根据每个工具的以下配置生成 Tool Schema，并在收到 Tool Call 后执行对应函数：

- `module`
- `function`
- `description`
- `parameters`
- `required`
- `returns`
- `risk_level`

### 6.3 B3 集成演示

导出高级工具 Schema：

```bash
python code/b3_tool_layer.py \
  --tools_config configs/tools.yaml \
  --toolset advanced_tools \
  --export_schema \
  --outdir outputs/B3_advanced/schema
```

执行复合 Skill：

```bash
python code/b3_tool_layer.py \
  --tools_config configs/tools.yaml \
  --toolset advanced_tools \
  --tool_calls data/messages/b3_tool_call_read_and_convert_valid.json \
  --execute \
  --outdir outputs/B3_advanced/read_and_convert
```

默认配置下测试 `code_executor`：

```bash
python code/b3_tool_layer.py \
  --tools_config configs/tools.yaml \
  --toolset advanced_tools \
  --tool_calls data/messages/b3_tool_call_code_executor_valid.json \
  --execute \
  --outdir outputs/B3_advanced/code_executor_disabled
```

默认配置中：

```yaml
code_executor_enabled: false
```

因此 B3 会返回 `E_SANDBOX_VIOLATION`，拒绝执行高风险代码工具。

![B3 默认禁用 Code Executor](docs/images/b2_b3_code_executor_disabled.png)

使用显式开启代码执行的配置：

```bash
python code/b3_tool_layer.py \
  --tools_config configs/tools_code_executor_enabled.yaml \
  --toolset advanced_tools \
  --tool_calls data/messages/b3_tool_call_code_executor_valid.json \
  --execute \
  --outdir outputs/B3_advanced/code_executor_enabled
```

### 6.4 联调过程中解决的问题

在团队联调过程中，主要处理了以下接口问题：

| 问题 | 处理方式 |
|---|---|
| 默认配置中缺少 `advanced_tools` | 补全高级工具集及风险控制配置 |
| B3 需要统一处理不同 Skill 异常 | 增加 `common_errors.py` 和统一错误码 |
| 文件类工具需要统一注入安全参数 | B3 注入 `max_file_size_mb` 和 `allowed_roots` |
| 调用方较严格的文件上限被覆盖 | 修改为保留调用方更严格限制 |
| 高风险代码工具不应默认执行 | 增加 `code_executor_enabled` 开关并默认关闭 |
| 本地检索存在符号链接越界风险 | 在读取每个文件前重新检查真实路径 |
| AST 沙箱存在动态导入绕过风险 | 禁止动态导入、反射函数和双下划线访问 |

### 6.5 集成验证结果

目前已完成以下集成验证：

- B3 可以生成基础和高级工具 Schema；
- B3 可以加载并执行五个基础 Skill；
- B3 可以执行 `read_and_convert`；
- B3 默认拒绝执行高风险 `code_executor`；
- 使用明确开启配置后，B3 可以执行正常代码；
- B2 与 B3 相关回归测试全部通过；
- 合并后的团队 `master` 可以完成 mock 模式的完整 Agent 演示。

mock 模式主要验证模块链路和接口正确性，不代表真实大语言模型的工具选择和回答质量。

---

## 7. 已知问题与后续改进

| 问题 | 当前原因 | 后续改进 |
|---|---|---|
| `code_executor` 不是操作系统级强隔离 | 当前主要使用 AST、独立进程、临时目录和资源限制 | 使用 Docker、低权限用户、容器沙箱或虚拟机执行 |
| 本地检索仍属于轻量关键词检索 | 当前采用词频、IDF 和模糊匹配 | 增加向量索引、Embedding 和语义召回 |
| 大文件检索需要读取完整文本 | 当前面向课程样例和中小型本地文件 | 增加流式读取、分块索引和增量缓存 |
| 代码执行限制仍可继续细化 | 当前采用危险模块和反射能力黑名单 | 改为更严格的 AST 节点白名单和受限内置函数集合 |
| Windows 符号链接测试需要额外权限 | Windows 默认普通用户无法创建符号链接 | 在 Linux 环境或开启开发者模式后测试 |
| 当前回归以功能和接口为主 | 尚未进行高并发和超大规模文件压力测试 | 增加性能测试、并发测试和资源占用统计 |

---

## 8. 总结

本人负责的 B2 模块已完成：

- 五个基础 Skill；
- 独立命令行入口；
- 正常和异常输入样例；
- 可 JSON 序列化的统一结果；
- 增强本地文件检索；
- 复合 Skill `read_and_convert`；
- 受限代码执行 `code_executor`；
- 统一错误码；
- 文件路径和大小风险限制；
- B3 Tool Layer 集成；
- 自动化回归测试和安全测试。

最终 B2 回归结果为：

```text
23 / 23 passed
failed = 0
all_passed = true
```

本模块已经合并进团队仓库的 `master` 分支，并通过 B3 和完整 Agent mock 流程完成集成验证。