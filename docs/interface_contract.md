# Agent Extension Interface Contract

本文档冻结 B1-B5 联调阶段的公共接口。所有成员必须按本文档字段开发；公共字段不得私自改名、删除或改变含义。模块内部可新增私有字段，但必须放在 `metadata`、`extra`、`stats`、`reports` 等扩展对象中，避免污染公共结构。

## 1. 模块边界

| 模块 | 只负责 | 不负责 |
| --- | --- | --- |
| B1 Runtime | 读取 runtime input、构造 messages、控制 Agent Loop、调用 B5/B3/B4、保存输出 | 直接导入或执行 B2 Skill |
| B2 Skill | 实现可执行工具函数，返回 JSON 可序列化结果 | 生成 tools schema、处理 messages、调用 LLM |
| B3 Tool Layer | 生成 tools schema、校验 tool_calls、执行 B2 Skill、生成 ToolMessage | 决定是否调用工具、调用 LLM |
| B4 LLM | 接收 messages 和 tools_schema，输出 AIMessage | 执行工具、读写 memory |
| B5 Memory | 读取、检索、压缩、保存 memory | 参与模型推理、执行工具 |

## 2. Message 基础规范

### 2.1 SystemMessage

```json
{
  "role": "system",
  "content": "system prompt and optional memory context"
}
```

### 2.2 HumanMessage

```json
{
  "role": "user",
  "content": "用户输入"
}
```

### 2.3 AIMessage

B4 必须返回该结构，B1 只负责追加到 `messages`。

```json
{
  "role": "assistant",
  "content": "",
  "tool_calls": [
    {
      "id": "call_001",
      "name": "file_reader",
      "args": {
        "path": "docs/agent_intro.txt",
        "max_chars": 2000
      }
    }
  ],
  "metadata": {
    "plan": null,
    "model_profile": "qwen3_5_4b"
  }
}
```

冻结字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `role` | string | 是 | 固定为 `assistant` |
| `content` | string | 是 | 最终回答文本；调用工具时可为空字符串 |
| `tool_calls` | array | 是 | 无工具调用时为空数组 |
| `tool_calls[].id` | string | 是 | 单次工具调用唯一 ID，建议 `call_001` |
| `tool_calls[].name` | string | 是 | 工具名，必须存在于当前 `toolset` |
| `tool_calls[].args` | object | 是 | 工具参数对象 |
| `metadata` | object | 否 | B4 扩展信息，不参与公共解析 |

约束：

1. `content` 和 `tool_calls` 至少一个有效。
2. 最终回答必须使用 `content`，且 `tool_calls` 为 `[]`。
3. 工具调用可以一次返回多个 `tool_calls`，B1 保持原顺序交给 B3。

### 2.4 ToolMessage

B3 必须返回该结构，B1 只负责按顺序追加到 `messages`。

```json
{
  "role": "tool",
  "tool_call_id": "call_001",
  "name": "file_reader",
  "content": "{\"skill_name\":\"file_reader\",\"status\":\"success\",\"input\":{\"path\":\"docs/agent_intro.txt\",\"max_chars\":2000},\"output\":{\"content\":\"...\"},\"error\":null,\"latency_ms\":1.2}",
  "status": "success",
  "cache_hit": false,
  "metadata": {
    "attempts": 1
  }
}
```

冻结字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `role` | string | 是 | 固定为 `tool` |
| `tool_call_id` | string | 是 | 对应 AIMessage 中的 `tool_calls[].id` |
| `name` | string | 是 | 工具名 |
| `content` | string | 是 | `SkillResult` 的 JSON 字符串 |
| `status` | string | 是 | `success` 或 `error` |
| `cache_hit` | boolean | 否 | B3 缓存命中标记，默认 `false` |
| `metadata` | object | 否 | B3 扩展信息 |

## 3. SkillResult 标准格式

所有 B2 Skill 的原始结果由 B3 统一包装为 `SkillResult`，并序列化到 ToolMessage `content`。

成功：

```json
{
  "skill_name": "file_reader",
  "status": "success",
  "input": {
    "path": "docs/agent_intro.txt",
    "max_chars": 2000
  },
  "output": {
    "content": "...",
    "num_chars": 128,
    "truncated": false
  },
  "error": null,
  "latency_ms": 1.2
}
```

失败：

```json
{
  "skill_name": "file_reader",
  "status": "error",
  "input": {
    "path": "docs/missing.txt"
  },
  "output": null,
  "error": {
    "code": "E_FILE_NOT_FOUND",
    "message": "File not found: docs/missing.txt",
    "retriable": false
  },
  "latency_ms": 0.8
}
```

冻结字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `skill_name` | string | 是 | Skill 函数名 |
| `status` | string | 是 | `success` 或 `error` |
| `input` | object | 是 | 本次工具调用参数 |
| `output` | object/null | 是 | 成功结果；失败时为 `null` |
| `error` | object/null | 是 | 失败信息；成功时为 `null` |
| `error.code` | string | 错误时必填 | 统一错误码 |
| `error.message` | string | 错误时必填 | 可读错误描述 |
| `error.retriable` | boolean | 错误时必填 | 是否允许 B3 自动重试 |
| `latency_ms` | number/null | 是 | 执行耗时毫秒 |

统一错误码：

| 错误码 | 是否重试 | 说明 |
| --- | --- | --- |
| `E_TIMEOUT` | 是 | 执行超时 |
| `E_IO_TRANSIENT` | 是 | 临时 IO 错误 |
| `E_RATE_LIMIT` | 是 | 限流 |
| `E_FILE_NOT_FOUND` | 否 | 文件不存在 |
| `E_VALIDATION` | 否 | 参数或格式校验失败 |
| `E_PERMISSION_DENIED` | 否 | 权限不足 |
| `E_SANDBOX_VIOLATION` | 否 | 沙箱违规 |
| `E_TOOL_NOT_FOUND` | 否 | 工具不存在 |
| `E_TOOL_NOT_ALLOWED` | 否 | 工具不属于当前 toolset |

## 4. selected_memory 标准格式

B5 返回给 B1 的 memory 选择结果必须使用该结构。B1 可将 `selected_memory_docs` 注入 system prompt 或 memory context。

```json
{
  "status": "success",
  "query": "Agent 工具调用",
  "selected_memory_docs": [
    {
      "memory_id": "mem_course_001",
      "memory_type": "global",
      "title": "Agent 基础概念",
      "path": "global/mem_course_001.md",
      "content": "...",
      "score": 0.82,
      "source": "keyword",
      "original_chars": 1800,
      "included_chars": 1200,
      "truncated": false
    }
  ],
  "max_memory_chars": 2000,
  "total_chars": 1200,
  "truncated": false,
  "errors": [],
  "metadata": {
    "retrieval_mode": "keyword",
    "top_k": 3
  }
}
```

冻结字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `status` | string | 是 | `success`、`partial` 或 `error` |
| `query` | string/null | 是 | 检索查询 |
| `selected_memory_docs` | array | 是 | 注入上下文的 memory 文档 |
| `selected_memory_docs[].memory_id` | string | 是 | memory 唯一 ID |
| `selected_memory_docs[].memory_type` | string | 是 | `global` 或 `conversation` |
| `selected_memory_docs[].title` | string | 是 | 标题 |
| `selected_memory_docs[].content` | string | 是 | 注入内容 |
| `total_chars` | integer | 是 | 实际注入字符数 |
| `truncated` | boolean | 是 | 是否被截断 |
| `errors` | array | 是 | 结构化错误列表 |

## 5. runtime_input_ext.json 字段

`runtime_input_ext.json` 是扩展版运行输入。基础版 `user_input` 保持兼容；扩展版优先支持 `user_inputs`。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `conversation_id` | string | 是 | 无 | 对话 ID |
| `user_input` | string | 否 | 无 | 单轮输入，兼容基础版 |
| `user_inputs` | array[string] | 否 | 无 | 多轮输入；存在时优先使用 |
| `system_prompt_path` | string | 是 | 无 | 主 system prompt 路径 |
| `prompt_profile` | string | 否 | `default` | prompt 配置档 |
| `extra_system_prompts` | array[string] | 否 | `[]` | 附加 system prompt |
| `selected_memory_ids` | array[string] | 否 | `[]` | 指定 memory ID |
| `use_global_memory` | boolean | 否 | `false` | 是否加载全局 memory |
| `memory_search` | object | 否 | `null` | B5 检索配置 |
| `toolset` | string | 否 | `basic_tools` | 当前工具集 |
| `model_profile` | string | 否 | 配置默认值 | 当前模型配置档 |
| `max_turns` | integer | 否 | `3` | 每轮最大工具循环次数 |
| `save_memory` | string | 否 | `none` | `none`、`conversation` 或 `global` |
| `enable_history_summary` | boolean | 否 | `false` | 是否允许 B1 触发历史压缩 |
| `max_message_chars_before_summary` | integer | 否 | `6000` | 历史压缩触发阈值 |
| `resume` | boolean | 否 | `false` | 是否从 runtime_state 恢复 |
| `runtime_state_path` | string | 否 | 输出目录下 | 断点恢复状态文件 |
| `metadata` | object | 否 | `{}` | 任务扩展信息 |

## 6. tools.yaml 字段

公共字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `default_toolset` | string | 默认工具集 |
| `settings.data_root` | string | 工具读取数据根目录 |
| `toolsets` | object | 工具集到工具名列表的映射 |
| `tools` | object | 工具注册表 |
| `tools.<name>.module` | string | Python 模块路径 |
| `tools.<name>.function` | string | 函数名 |
| `tools.<name>.description` | string | 工具说明 |
| `tools.<name>.parameters` | object | 参数 schema |
| `tools.<name>.required` | array[string] | 必填参数 |
| `tools.<name>.returns` | object | 返回字段说明 |
| `tool_execution.max_retries` | integer | 可重试错误最大重试次数 |
| `tool_execution.retry_backoff_seconds` | number | 重试退避秒数 |
| `tool_execution.enable_cache` | boolean | 是否启用工具结果缓存 |
| `risk_control` | object | 高风险工具和路径限制 |

## 7. model.yaml 字段

公共字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `runtime.default_mode` | string | 默认 LLM 模式 |
| `model` | object | 基础版单模型配置，保留兼容 |
| `models` | object | 扩展版多模型配置 |
| `routing.default_model` | string | 默认模型 profile |
| `generation` | object | 通用生成参数 |
| `context.max_input_tokens` | integer | 最大上下文 token |
| `tool_calling.mode` | string | 工具调用模式 |
| `tool_calling.allow_multi_tool_calls` | boolean | 是否允许多工具调用 |
| `tool_calling.enable_plan_execute` | boolean | 是否启用 Plan-and-Execute |
| `outputs` | object | LLM 产物保存开关 |

## 8. memory.yaml 字段

公共字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `memory.root_dir` | string | memory 根目录 |
| `memory.global_memory_dir` | string | 全局 memory 子目录 |
| `memory.conversation_memory_dir` | string | 对话 memory 子目录 |
| `memory.index_path` | string | memory 索引路径 |
| `memory.max_memory_chars` | integer | 单次注入最大字符数 |
| `retrieval.default_mode` | string | 默认检索模式 |
| `retrieval.enable_keyword` | boolean | 是否启用关键词检索 |
| `retrieval.enable_vector` | boolean | 是否启用向量检索 |
| `retrieval.vector_index_path` | string | 向量索引路径 |
| `retrieval.top_k` | integer | 默认 Top-K |
| `compression.enable` | boolean | 是否启用压缩 |
| `compression.max_saved_chars` | integer | 保存 memory 最大字符数 |
| `compression.max_context_chars` | integer | 注入上下文最大字符数 |
| `update.enable_conflict_mark` | boolean | 是否标记 memory 冲突 |

## 9. 输出文件约定

联调输出目录必须尽量使用以下文件名：

```text
messages.json
trace.json
final_answer.md
selected_memory.json
tools_schema.json
tool_messages.json
tool_call_log.jsonl
saved_memory.json
memory_log.jsonl
runtime_state.json
tool_stats_report.json
memory_retrieval_report.json
llm_eval_report.json
```

## 10. 冻结规则

1. 公共字段新增必须先更新本文档。
2. 不允许修改已有公共字段的类型和含义。
3. 不允许把错误作为未捕获异常传给上游模块；必须结构化记录。
4. JSON 输出必须可被 `json.loads` 解析。
5. YAML 配置必须可被 `yaml.safe_load` 解析。
6. 模块私有字段统一放入 `metadata`、`extra`、`stats` 或模块私有输出文件。
