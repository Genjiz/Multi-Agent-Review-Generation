# AGENTS.md

## 1. Python 环境执行约束（强制）
- 后续所有 Python 代码执行统一使用 `mac_auto_review` 环境。
- 推荐命令：

```powershell
conda run -n mac_auto_review python <your_script>.py
```

---

## 2. 编码与文本 I/O 约束（强制）
- 仓库内新增或修改的文本文件统一使用 `UTF-8` 编码；除非用户明确要求或文件本身已明确采用其他编码，否则不要引入 `GBK/ANSI` 等本地编码。
- 读取或写入包含中文的代码、文档、prompt、配置、日志时，不要依赖 PowerShell 默认编码，必须显式指定 `UTF-8`。
- PowerShell 读取文本时优先显式写法：

```powershell
Get-Content <file> -Encoding utf8
```

- PowerShell 写入文本时优先显式写法：

```powershell
Set-Content <file> -Encoding utf8
Out-File <file> -Encoding utf8
```

- 如果命令行输入、输出或管道中包含中文内容，先显式把控制台输入输出编码设为 `UTF-8`，再执行后续命令，避免乱码影响判断或重试。
- 在 Windows PowerShell 中，凡使用 `conda run` 执行且命令包含中文路径、中文输入、中文输出，或需要打印文档内容时，必须先显式切换控制台编码为 `UTF-8`。
- 上述场景下优先使用以下命令模板：

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 <script_or_args>
```

- 不要默认依赖 `conda run` 的输出捕获回显；涉及中文输出时优先使用 `--no-capture-output`。
- 对包含较长逻辑或多行内容的 Python 校验，不要优先使用多行 `python -c`；应优先写成脚本文件再执行，避免 `conda run` 包装参数时报错。
- Python 中读取/写入文本文件时必须显式写 `encoding=\"utf-8\"`；除非确有必要保留其他编码，否则不要省略。
- 对 `json`、`md`、`txt`、`yaml`、`py`、`bat`、`ps1` 等文本产物，出现乱码风险时优先先检查编码，再判断是否是逻辑问题，避免把编码问题误判成内容问题。

---

## 3. 依赖安装策略（强制顺序）
- 缺少依赖时，严格按以下顺序执行：
1. 先用 `conda` 默认频道安装。
2. 默认频道不行，再用 `conda-forge` 频道安装。
3. `conda-forge` 仍不行，再用 `pip` 安装。
4. `pip` 仍不行，停止尝试任何替代方案；直接把已使用/应使用的 `conda` 或 `pip` 安装命令给你，由你手动安装。

- 标准命令模板：

```powershell
# 1) conda 默认频道
conda install -n mac_auto_review <package> -y

# 2) conda-forge 频道
conda install -n mac_auto_review -c conda-forge <package> -y

# 3) pip（在 mac_auto_review 环境内）
conda run -n mac_auto_review pip install <package>
```

---

## 4. 运行产物隔离约束（强制）
- 对任一脚本、流程或工具链，先识别其“正式输出根目录”；后续所有正式产物都必须写入该根目录定义的正式路径，不得混入临时、mock、测试、补跑或调试子树。
- mock、测试、补跑、恢复、调试、人工排查等非正式产物，统一写入对应正式输出根目录下的 `tmp/` 子树，按用途继续细分，例如 `tmp/mock/`、`tmp/tests/`、`tmp/resume/`、`tmp/debug/`、`tmp/logs/`。
- 非正式产物目录结构应尽量镜像正式目录结构，便于对照、迁移、清理和脚本复用；除非有明确理由，不要单独发明一套平行但不兼容的层级。
- 如果某条链路存在运行级唯一标识（如 `run_id`、实验 id、输出目录 token 等），mock 标记应优先附着在该运行标识或对应目录名上，例如 `__mock`；不要在已经位于 `tmp/mock/` 子树下的所有文件名里重复附加 `_mock`，除非存在同目录冲突风险。
- 正式产物默认使用正常命名，不要为了区分真实流量而额外添加 `real`、`prod` 等标记；真实产物是否正式，以其是否位于正式输出目录为准。
- 所有汇总、聚合、扫描、统计、对比、清理脚本，默认只处理正式输出目录；只有在显式传入“包含 mock/临时产物”的参数时，才允许扫描 `tmp/` 子树。
- 临时目录是否可清理，应按“非正式产物默认可清理、正式产物默认不可清理”的原则处理；如果需要保留补跑或恢复现场，也应保留在 `tmp/` 子树内，而不是提升为正式目录。
- 就当前项目而言：
1. 正式运行产物放在 `runs/topics/<topic_id>/...`
2. mock 运行产物放在 `runs/tmp/mock/topics/<topic_id>/...`
3. 测试临时产物放在 `runs/tmp/tests/` 或等价的 `runs/_tmp_tests/` 过渡目录时，应优先收口到 `runs/tmp/tests/`

---

## 5. 文档维护约束（强制）
- 每次改动项目后，必须评估是否需要更新 `README.md`。
- 每次改动项目后，必须评估是否需要更新 `docs/architecture/current-system-architecture.md`。
- 每次改动项目后，必须评估是否需要重新导出 `docs/architecture/agent-io-contracts.md`。
- 每次改动项目后，必须评估是否需要更新 `docs/plans/07-target-multi-agent-implementation-spec.md`。
- 每次完成一个 `docs/plans/` 下的实施计划或 design/implementation plan 后，必须向用户确认是否要归档到 `docs/plans/archive/`，未经确认不要自行移动。
- 以下场景必须更新 `README.md`：
1. 新增/删除关键脚本或目录结构变化。
2. 输入输出格式变化（如 `papers.jsonl`、`reference_registry.json`）。
3. 运行命令、环境要求、依赖安装方式变化。
4. 主流程阶段或项目状态发生明显变化。

- 以下场景必须更新 `docs/architecture/current-system-architecture.md`：
1. 项目整体架构、目录分层或脚本职责发生变化。
2. 端到端数据流、主流程阶段、运行目录或中间/最终产物发生变化。
3. 配置字段语义、核心数据契约或校验链路发生变化。
4. 当前实现与 `docs/plans/07-target-multi-agent-implementation-spec.md` 的差异清单发生变化。

- 以下场景必须重新导出 `docs/architecture/agent-io-contracts.md`：
1. `review_pipeline/agent_contracts/*.py` 中任一 agent 或共享对象的输入输出字段、字段语义或字段归属发生变化。
2. `review_pipeline/agent_contracts/doc_export.py` 的渲染结构、字段展开规则或绑定表发生变化。
3. agent 绑定的 prompt 路径、schema 快照路径或模型映射发生变化。
4. 需要让仓库内文档快照反映最新合同模型时。

- 以下场景必须更新 `docs/plans/07-target-multi-agent-implementation-spec.md`：
1. 已确认的设计决策与当前目标规范不一致，且该决策属于目标态而不是过渡实现。
2. 项目目标架构、agent 职责边界、核心数据契约或最终验收闭环发生变化。
3. 目标目录结构、目标运行阶段或目标交付物定义发生变化。
4. 明确决定放弃、替换或新增某项目标能力。

- 如果只是当前实现暂时未达到目标规范，或采用临时过渡方案，只更新 `docs/architecture/current-system-architecture.md`，不直接修改 `docs/plans/07-target-multi-agent-implementation-spec.md`。

### 5.1 论文写作约束读取（强制）
- 当任务涉及 `docs/paper_jqxb/` 下的论文主稿、论文说明文档、成稿 `.docx`、或其渲染脚本 `tmp_render_manuscript_docx.py` 时，动手前必须先读取：
1. `docs/paper_jqxb/18_general_academic_writing_constraints.md`
2. `docs/paper_jqxb/19_jqxb_paper_specific_constraints.md`

- 若 `docs/paper_jqxb/` 下的历史工作底稿与上述两份约束冲突，以约束文档为准。
- 修改论文相关内容后，必须评估是否需要同步更新：
1. `docs/paper_jqxb/README.md`
2. `docs/paper_jqxb/output/*.docx`
3. `tmp_render_manuscript_docx.py` 及其测试

---

## 6. TDD 与测试约束（强制）

### 6.1 非大模型调用代码（必须执行 TDD）
- 对不涉及真实大模型调用的代码（解析、校验、数据处理、文件读写、工具脚本、业务逻辑），执行 `Red -> Green -> Refactor`。
- 强制要求：
1. 新增功能必须有对应测试文件或测试用例。
2. 修复缺陷必须先补可复现缺陷的回归测试。
3. 代码变动后，如已有测试受影响，必须同步修改测试。

### 6.2 涉及真实大模型调用代码（允许替代策略）
- 可以不做“每次在线调用”的单元测试，但至少满足其一：
1. 对可纯化部分做单元测试（prompt 组装、输出解析、后处理、校验逻辑）。
2. 在一次成功运行后保存模型输出样例（fixture/golden file），用于离线回放测试。

### 6.3 完成前最低检查
1. 新增/变更代码对应测试可运行。
2. 测试通过后才可标记任务完成。
3. 暂无法测试的部分，必须在变更说明中写明原因与后续补测计划。

---

## 7. 注释维护约束（强制）
- 新增代码和修改代码时，必须评估是否需要新增注释或更新现有注释。
- 当代码意图不直观、存在阶段边界、过渡实现、非显然约束或容易误解的流程时，应补充简洁注释。
- 新增或更新的注释统一使用中文。
