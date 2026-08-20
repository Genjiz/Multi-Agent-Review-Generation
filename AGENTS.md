# AGENTS.md

## 0. 项目特定配置

- 操作系统：Windows
- 项目根目录：`C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation`
- 项目 Python 环境名：`AutoReview`
- 本机网络代理地址：`http://127.0.0.1:7897`

本文中的：

- `<PROJECT_ROOT>` 指上述项目根目录。
- `<ENV_NAME>` 指上述项目 Python 环境名。
- `<LOCAL_PROXY_URL>` 指上述本机网络代理地址。

---

## 1. Shell、工作目录与 Python 环境约束（强制）

### 1.1 Shell 与工作目录

- 所有 PowerShell 命令均以 PowerShell 7（`pwsh`）为目标环境，不使用 Windows PowerShell 5.1 作为默认执行环境。
- Codex 自行执行命令时，必须优先将命令工作目录直接设置为 `<PROJECT_ROOT>`。
- 向用户提供可手动执行的 PowerShell 命令时，每个可独立执行的命令块必须首先切换到项目根目录：

```powershell
Set-Location -LiteralPath "<PROJECT_ROOT>"
```

- 不得假定 PowerShell 启动位置、当前工作目录或已激活的 Conda 环境正确。
- 涉及项目文件的相对路径，均以项目根目录为基准。

### 1.2 Python 环境

- 所有 Python 脚本、模块、测试和 Python 包管理命令必须显式使用 `<ENV_NAME>` 环境。
- 默认 Python 执行模板：

```powershell
Set-Location -LiteralPath "<PROJECT_ROOT>"
conda run --no-capture-output -n <ENV_NAME> python -X utf8 <script_or_args>
```

- 调用环境内的其他命令行工具时，使用：

```powershell
Set-Location -LiteralPath "<PROJECT_ROOT>"
conda run --no-capture-output -n <ENV_NAME> <command_and_args>
```

- 不得直接调用无法确认环境归属的 `python`、`python3`、`pip` 或其他全局可执行文件。
- 不得以“当前 Shell 已激活正确环境”为由省略 `conda run -n <ENV_NAME>`。

### 1.3 命令运行方式

- 默认使用前台同步运行，以直接获取完整的标准输出、标准错误和退出码。
- 只有任务必须脱离当前会话持续运行，或必须在运行期间周期性检查日志、检查点或输出目录时，才使用后台进程。
- 复杂后台任务必须先写入独立的 `.ps1` 启动脚本，再通过 PowerShell 7 执行；不得优先使用包含复杂多层引号的 `pwsh -Command`。
- 临时后台启动脚本写入 `tmp/`，临时标准输出和标准错误写入 `tmp/logs/`。
- 后台任务必须通过进程状态、日志内容、退出状态和预期产物共同验证。
- 不得仅根据后台进程成功创建、进程仍在运行或日志文件已经生成，就判断任务执行成功。

### 1.4 文件检索与 ripgrep

- 在 Windows 环境中，项目文件名检索和文本内容检索统一优先使用本机已安装的 ripgrep（`rg`）。
- 所有 `rg` 命令必须直接在沙箱外执行，并直接以 `rg` 作为命令首项，以匹配 `rules/default.rules` 中的允许规则。
- 不得将 `rg` 包装在 `pwsh -Command`、`powershell -Command`、`cmd /c`、`conda run` 或其他命令中。
- 推荐调用方式：

```powershell
rg --files
rg -n "search_pattern" .
rg -n --glob "*.py" "search_pattern" methods
```

- 如果沙箱外的 `rg` 执行失败，应报告实际错误，并改用 PowerShell 7 自带的 `Get-ChildItem` 进行文件枚举、使用 `Select-String` 进行内容检索；不得回退到 Codex 沙箱内置的 ripgrep。

---

## 2. 外部大模型配置、API 与网络代理约束（强制）

### 2.1 模型后端标识

当前项目使用以下后端标识：

| 后端标识 | 模型类别 | API 访问方式 | 接口协议 |
|---|---|---|---|
| `GEMINI_OFFICIAL` | Gemini | 官方 API | `gemini` |
| `GEMINI_RELAY` | Gemini | 中转站 API | `openai` |
| `GPT_RELAY` | GPT | 中转站 API | `openai` |
| `DEEPSEEK_OFFICIAL` | DeepSeek | 官方 API | `openai` |
| `MINIMAX_OFFICIAL` | MiniMax | 官方 API | `openai` |
| `GLM_RELAY` | GLM | 中转站 API | `openai` |
| `GLM_MAAS` | GLM | 阿里云 MaaS 专属兼容端点 | `openai` |
| `QWEN_OFFICIAL` | Qwen | 官方 API | `openai` |
| `QWEN_MAAS` | Qwen | 阿里云 MaaS 专属兼容端点 | `openai` |
| `KIMI_RELAY` | Kimi | 中转站 API | `openai` |

- 后端标识统一使用大写蛇形命名。
- 新增模型类别、访问渠道或中转站时，必须新增独立后端标识，不得复用含义不同的已有标识。
- API 中转站统一使用 `RELAY` 表示，不得使用 `PROXY` 表示，以免与 HTTP/HTTPS 网络代理混淆。

### 2.2 `.env` 配置与命名

- 所有外部大模型的 Base URL、API Key、接口协议和具体模型名称必须配置在项目根目录的 `.env` 文件中。
- 后端连接配置统一采用：

```text
LLM_<BACKEND_ID>_<FIELD>
```

- 每个后端至少包含：

```text
BASE_URL
API_KEY
API_STYLE
```

- 具体模型名称统一采用：

```text
LLM_<BACKEND_ID>_<MODEL_ID>_MODEL
```

- `<BACKEND_ID>` 使用第 2.1 节定义的后端标识。
- `<MODEL_ID>` 使用大写蛇形命名，并与代码或配置中的小写模型标识保持语义一致。
- `.env` 保存本机真实配置和 API Key，必须加入 `.gitignore`，不得提交到版本库。
- 项目必须维护可提交的 `.env.example`，其变量结构必须与 `.env` 保持一致。
- `.env.example` 中的 Base URL、模型名称和 `API_STYLE` 应直接填写项目实际使用值；API Key 必须留空或使用明显的非真实占位符。
- 新增、删除或重命名模型配置变量时，必须同步更新 `.env.example`。
- 项目缺少 `.env` 时，应从 `.env.example` 复制创建，不得在代码中临时硬编码缺失配置：

```powershell
Copy-Item -LiteralPath ".env.example" -Destination ".env"
```

- 不得把真实 API Key、访问令牌或其他密钥写入代码、Markdown 文档、PowerShell 命令、测试数据、fixture、日志或结果文件。
- 不得通过命令行参数直接传递 API Key。

### 2.3 配置读取与模型专属实现

- 每个调用外部大模型的流程或组件必须集中读取与自身后端和模型对应的 `.env` 变量，不得在多个业务文件中分散读取。
- 同一流程内部应使用单一配置入口，例如专属 `config.py`、配置对象或等价模块。
- 后端标识、模型标识与实际读取的环境变量必须一致。
- 缺少必要变量时必须立即终止，并明确报告缺失的变量名；错误信息不得输出变量值。
- 代码必须根据 `API_STYLE` 使用对应客户端或请求协议，不得仅根据模型类别推断接口协议。
- 不得为了统一不同模型调用而在首个实现阶段提前建立通用大模型客户端、统一基类或包含大量模型分支的适配层。
- 不同后端或具体模型的实现默认独立维护；只有经过多个稳定实现验证、并预计被大多数相关流程长期复用的模块，才考虑抽取为共享模块。

### 2.4 网络代理

- 只有使用 `GEMINI_OFFICIAL` 后端时，才在执行调用命令前设置当前 PowerShell 进程的代理：

```powershell
$env:HTTPS_PROXY = "<LOCAL_PROXY_URL>"
$env:HTTP_PROXY = "<LOCAL_PROXY_URL>"
```

- 使用 `GEMINI_RELAY`、`GPT_RELAY` 或 `DEEPSEEK_OFFICIAL` 时，不得设置上述本机代理。
- 如果当前 PowerShell 会话曾设置上述代理，在切换到其他后端前必须清除：

```powershell
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
```

- 代理变量只能设置在当前 PowerShell 进程中，不得写入 Windows 用户级或系统级环境变量。

---

## 3. 编码与文本 I/O 约束（强制）

- 仓库内新增或修改的文本文件统一使用 UTF-8 无 BOM。
- 已有文件明确采用其他编码且必须保持兼容时，不得未经确认擅自转换编码。
- PowerShell 读取或写入文本时必须显式指定 UTF-8：

```powershell
Get-Content <file> -Encoding utf8
Set-Content <file> -Encoding utf8
Out-File <file> -Encoding utf8
```

- Python 读取或写入文本文件时必须显式指定：

```python
encoding="utf-8"
```

- JSON 中需要保留中文字符时，必须使用：

```python
ensure_ascii=False
```

- Python 命令统一使用 `python -X utf8`。
- 需要直接观察 Python 输出时，必须使用 `conda run --no-capture-output`。
- 较长、多行或包含复杂引号的 Python 逻辑必须写入脚本文件，不得优先使用复杂的 `python -c`。
- 不得把 `chcp 65001` 作为所有 PowerShell 命令的固定前置步骤；只有确认外部旧程序仍依赖控制台代码页并实际出现乱码时，才可作为兼容性处理。
- 出现乱码时，必须先检查文件编码、PowerShell 文本编码、Python UTF-8 模式和外部程序编码，再判断是否为程序逻辑错误。

---

## 4. 依赖管理约束（强制）

- 项目环境以 `conda-forge` 作为主要 Conda 频道。
- 科学计算、数据处理及具有复杂二进制依赖的包，优先通过 `conda-forge` 安装。
- 仅在 PyPI 提供、官方主要推荐通过 pip 安装，或 `conda-forge` 中没有合适版本的 Python 包，可以通过当前环境的 pip 安装。
- Conda 安装命令使用：

```powershell
conda install -n <ENV_NAME> -c conda-forge <packages> -y
```

- pip 必须通过当前环境的 Python 调用：

```powershell
conda run -n <ENV_NAME> python -m pip install <package>
```

- 不得使用无法确认环境归属的全局 `pip install`。
- 不得把 `defaults` 或其他 Conda 频道作为安装失败后的无条件自动回退方案。
- 确实需要从其他 Conda 频道安装时，应先说明原因，并不得无意修改全局 `.condarc` 或全局频道优先级。
- Conda 与 pip 可以在同一环境中按实际需要配合使用，不得仅因环境已经安装过 pip 包，就禁止后续正常增加 Conda 依赖。
- 新增、删除或变更依赖后，必须同步更新项目现有的环境定义或依赖清单；如果项目尚未建立相应文件，不得未经用户确认自行新增。
- 依赖安装或升级完成后，必须执行与本次依赖相关的导入验证或测试。
- 使用 pip 安装或升级依赖后，应运行：

```powershell
conda run -n <ENV_NAME> python -m pip check
```

- 只有出现实际依赖冲突、二进制不兼容或环境无法可靠求解时，才考虑重建环境；不得把重建环境作为普通依赖变动的默认要求。
- 不得未经用户确认创建新的 Conda 环境或改用其他包管理器。

---

## 5. 代码、实验单元、结果与临时产物组织约束（强制）

### 5.1 正式目录职责

- `methods/generation/` 是生成流程正式代码的唯一位置。
- `methods/evaluation/` 是评估流程正式代码的唯一位置。
- `results/generation/` 是生成流程正式结果的唯一位置。
- `results/evaluation/` 是评估流程正式结果的唯一位置。
- `data/` 用于存放实验输入数据、原始数据、清洗后数据、元数据、采样清单、参考答案和人工标注资料；不得写入代码运行产生的正式结果。
- `tests/` 用于存放自动化测试、测试样例和离线 fixture；测试代码不得混入 `methods/`，测试产物不得混入 `results/`。
- `tmp/` 用于存放 mock、调试探针、临时验证、临时启动脚本、可丢弃日志和其他非正式产物；临时产物不得混入 `results/`。

### 5.2 生成实验单元

`proposed/`、`baselines/`、`ablations/` 和 `shared/` 是 `methods/generation/` 下实际建立的固定分类目录。

- `proposed/`：存放本文提出的正式方法。
- `baselines/`：存放所有正式对比基线。
- `ablations/`：存放所有正式消融变体。
- `shared/`：存放与具体方法、后端和模型无关，并预计会被本类别中大多数或全部实验单元长期复用的稳定模块。

正式生成实验单元命名为 `<METHOD_ID>__<BACKEND_ID>__<MODEL_ID>`；三个标识统一使用小写蛇形命名。一个目录只能对应一种方法或变体、一个 API 后端和一个具体模型；任一发生变化时必须新建目录。官方 API 与中转站 API 视为不同后端。不得使用 `new`、`latest`、`final`、`real`、`prod`、`正式版`、`新版` 等不稳定状态词。

每个正式生成单元必须具有 `run.py` 统一入口。模型 SDK 调用、请求参数、重试策略、限流处理、结构化输出解析和模型特有兼容逻辑默认保留在对应实验单元中。

### 5.3 评估实验单元

- `methods/evaluation/` 用于存放正式评估代码。
- 每个独立的评估方法、指标或分析流程必须拥有语义明确的分类目录和实验单元目录。
- 评估分类根据项目实际方案建立，不在 `AGENTS.md` 中预先固定全部类别。
- 下列结构仅为可能的组织示例，不代表必须建立全部目录：

```text
methods/evaluation/
├── README.md
├── llm_judges/
├── automatic_metrics/
├── statistics/
└── shared/
```

- 实际存在的评估分类、各分类职责及当前评估单元索引，由 `methods/evaluation/README.md` 维护。
- 不得为尚未实施的评估类型提前创建空目录。
- 调用外部大模型的评估单元命名为：

```text
<EVALUATION_ID>__<BACKEND_ID>__<MODEL_ID>
```

- 不调用外部大模型且不依赖具体模型的评估单元命名为：

```text
<EVALUATION_ID>
```

- 评估方法、API 后端或具体模型任一发生变化时，必须建立新的评估单元目录。
- 每个正式评估单元必须具有明确的统一入口，例如 `run.py`。
- 评估流程中的 `shared/` 适用第 5.4 节的同一抽取标准。

### 5.4 复制优先与共享模块抽取

- 新增同一方法或评估流程的其他后端、模型实现时，默认复制最接近的完整实验单元再独立修改。
- 不得仅因代码表面相似就在实现尚未稳定时提前抽取统一基类、统一客户端或通用工作流。
- 只被少数单元使用的逻辑默认保留在单元内部，即使存在一定重复。
- `shared/` 只存放与具体方法、后端和模型无关，并预计由大多数或全部相关单元长期复用的稳定模块。
- 提取前必须让相关单元独立稳定运行，确认输入、输出、行为和错误处理实质一致，并先建立测试；提取后确认受影响测试和关键输出保持一致。
- 模型 SDK、模型特有参数、限流、重试、结构化输出和兼容性处理默认不得抽取到 `shared/`。
- `shared/` 不得作为归属未定代码、临时代码或杂项工具的存放位置。

### 5.5 正式结果目录映射

生成结果必须镜像代码分类和实验单元名：

```text
results/generation/<TYPE>/<METHOD_ID>__<BACKEND_ID>__<MODEL_ID>/
```

评估结果必须镜像实际分类和实验单元名：

```text
results/evaluation/<EVALUATION_TYPE>/<EVALUATION_UNIT_ID>/<GENERATION_TYPE>/<GENERATION_UNIT_ID>/<TOPIC_ID>/<RECORD_ID>/
```

- 代码目录与结果目录必须使用完全相同的实验单元目录名。
- 评估结果必须同时镜像评价实验单元和被评价生成实验单元：`<EVALUATION_TYPE>/<EVALUATION_UNIT_ID>` 对应评价代码分类与单元，`<GENERATION_TYPE>/<GENERATION_UNIT_ID>` 对应被评价生成代码分类与单元。
- 每个待评价候选必须使用稳定的 `<TOPIC_ID>/<RECORD_ID>/` 独立目录，不得把不同生成方法、topic 或 record 的请求、响应和分数混入共享 JSONL 或哈希文件池。
- 同一评价方法、后端、模型和量表对同一候选执行独立重复测量时，不得为每次评价复制代码单元；必须在 `<RECORD_ID>/` 内增加稳定 `<REPLICATION_ID>/`，其中 `<REPLICATION_ID>` 使用 `replication_NNN`。`RECORD_ID` 表示生成候选，`REPLICATION_ID` 表示对该候选的评价次数，两者不得混用。
- 每个调用外部模型的正式评价记录目录固定包含：

```text
request.json
response.json
score.json
```

- `request.json` 保存实际发送给评价模型的匿名输入；`response.json` 保存通过量表合同校验的标准化响应；`score.json` 保存四轴候选身份、正式分数、完成状态和完成时间，并且必须最后提交。
- 不调用外部模型的评估单元可以按其确定性输入输出合同定义记录文件。若结果对应单一生成候选或生成单元，仍必须按评价单元和被评价生成单元分层；跨生成方法的聚合分析必须使用语义明确的聚合层级，不得伪装为某一生成单元的结果。
- 每个评价方法、后端、模型与被评价生成方法、后端、模型组合只维护一个长期结果目录，不按单次运行创建 `RUN_ID` 子目录。
- 实验身份以稳定、完整的实验单元目录名为准，不强制使用 manifest。
- 不得在同一结果目录混入其他方法、后端或模型产生的结果。
- 用户明确要求的实验、中间实验、补充实验、重复运行和正式排查结果默认属于正式产物，必须写入对应 `results/`。

### 5.6 批量运行与恢复

- 批量实验应支持增量执行；记录级批处理必须用稳定标识判断是否完成。
- 已存在且通过必要校验的正式结果默认跳过，不得静默覆盖。
- 损坏、不完整或未通过校验的结果不得视为完成。
- 调用外部模型的评价记录只有在 `request.json`、`response.json` 和候选身份、`replication_id` 均与目录一致的 completed `score.json` 全部存在且通过校验时，才能视为完成。
- 失败记录、默认重试、恢复策略以及成功、失败、检查点和日志结构由具体单元及对应结果 README 说明。

### 5.7 临时产物与扫描边界

- `tmp/` 下结构尽量镜像正式流程，例如 `tmp/generation/`、`tmp/evaluation/`、`tmp/logs/`、`tmp/debug/` 和 `tmp/resume/`。
- 只有代理自行进行的 mock、单元测试、临时验证、调试探针、中断恢复草稿和可丢弃日志才写入 `tests/` 或 `tmp/`。
- 正式运行需长期保留的日志写对应结果目录；启动、轮询和临时调试日志写 `tmp/logs/`。
- 汇总、聚合、扫描、统计、对比和清理默认只处理 `results/`；只有显式要求才扫描 `tmp/`。
- `tmp/` 默认可清理；需长期保留的内容必须提炼或迁移到对应正式位置。
- `tests/` 目录结构应尽量与生成、评估单元对应，保证测试归属明确。

---

## 6. 文档与项目记忆维护约束（强制）

### 6.1 文档体系与职责

本项目长期文档按以下结构组织：

```text
docs/
├── architecture/
│   ├── current-system-architecture.md
│   └── agent-io-contracts.md
├── specifications/
│   └── target-implementation-spec.md
├── decisions/
│   └── project-decisions.md
├── lessons/
│   └── engineering-lessons.md
├── plans/
│   └── archive/
└── paper_jqxb/
    └── README.md
```

各文档职责如下：

- 根目录 `README.md`：项目简介、快速上手、环境要求、主要运行命令、关键入口和项目状态。
- `docs/architecture/current-system-architecture.md`：记录已经实现并经过验证的当前系统架构、目录分层、脚本职责、端到端数据流、运行产物和当前限制。
- `docs/architecture/agent-io-contracts.md`：由代码导出的 agent 输入输出合同快照，不作为手工维护的唯一事实来源。
- `docs/specifications/target-implementation-spec.md`：记录已经确认的目标态多智能体实现规范。
- `docs/decisions/project-decisions.md`：记录长期有效的重要设计与工程决策及其理由。
- `docs/lessons/engineering-lessons.md`：记录已经验证、可复用的工程经验。
- `docs/plans/`：存放任务级设计和实施计划。
- `docs/plans/archive/`：只存放少量经用户确认需要保留的历史任务计划。
- `docs/paper_jqxb/`：存放论文主稿、论文约束、论文说明、渲染相关资料和成稿。
- `docs/paper_jqxb/README.md`：维护 `docs/paper_jqxb/` 内资料的局部导航和状态。

- `docs/specifications/target-implementation-spec.md` 是长期目标规范，不属于 `docs/plans/` 下的普通任务级计划，不适用任务完成后的删除或归档规则。
- 上述文档或目录尚不存在时，不得把缺失本身视为错误，也不得无依据一次性补齐。
- 不得建立与现有职责重复的长期任务流水或记忆目录。

### 6.2 README 职责与新增规则

`AGENTS.md` 是 README 职责划分和更新规则的权威来源。

- 根目录 `README.md` 只维护项目级信息，不承载详细架构、长期设计决策、任务流水或论文写作约束。
- `docs/paper_jqxb/README.md` 只维护论文资料目录的局部导航、文件职责和当前状态。
- 如果项目已经存在 `docs/README.md`，其职责是维护正式文档索引和读取入口，不复制各文档正文。
- 各 README 开头应使用简短的“目录职责”小节，说明本目录保存什么、不保存什么以及该 README 维护什么。
- 不得为每个文件夹机械创建 `README.md`。
- Codex 认为任何目录需要新增 `README.md` 时，必须先向用户说明新增原因、拟维护内容及其与现有 README 的区别，并在获得确认后创建。
- `README.md` 只用于目录入口、导航和局部使用规则；具有独立长期语义的内容必须使用语义明确的文件名。
- README 不得只重复目录名称、文件列表或上级文档已经明确的规则。

### 6.3 任务计划的创建与执行

- 复杂、多步骤、跨会话或需要先设计后执行的任务，必须在 `docs/plans/` 中创建任务计划。
- 本项目的任务计划路径优先于外部 skill 的默认计划路径；使用相关 skill 时，计划仍保存到 `docs/plans/`。
- 普通、短小且可在单次操作中直接完成的任务，不强制创建计划文档。
- 新建任务计划统一命名为：

```text
YYYY-MM-DD-<TASK_ID>-<任务名称>.md
```

- `<TASK_ID>` 使用稳定、简短且唯一的任务编号。
- `<任务名称>` 使用简洁中文，直接说明任务目标，不使用“新任务”“修改版”“最终版”等模糊名称。
- 同一任务默认只维护一份主文档，不得无必要同时创建计划文档、执行文档和完成总结。
- 任务计划至少包含：
  1. 目标与范围。
  2. 已确认决策与约束。
  3. 实施步骤。
  4. 当前进度。
  5. 计划偏差。
  6. 验证结果。
  7. 遗留问题。
- 执行任务时必须根据该计划推进，并在同一文件中更新进度、偏差、验证和遗留问题。
- 计划发生实质变化时必须先更新计划文档，再继续执行，不得让计划与实际实施长期脱节。

### 6.4 写入—提炼—删除或归档闭环

任务完成后，必须先将长期有效的信息提炼到对应位置：

| 长期信息类型 | 写入位置 |
|---|---|
| 已实现并验证的当前结构、流程、配置和限制 | `docs/architecture/current-system-architecture.md` |
| 已确认的目标态多智能体设计 | `docs/specifications/target-implementation-spec.md` |
| 长期有效的重要决策及理由 | `docs/decisions/project-decisions.md` |
| 已验证、可复用的工程经验 | `docs/lessons/engineering-lessons.md` |
| agent 输入输出合同 | 更新正式生成单元内的 `contracts/` 后，通过 `tools/exports/export_agent_contracts.py` 重新导出 `docs/architecture/agent-io-contracts.md` |
| 快速上手、环境、命令和关键入口变化 | 根目录 `README.md` |
| 论文主稿、论文约束和论文说明 | `docs/paper_jqxb/` 中对应文件 |

- 提炼完成后，普通已完成任务的计划文档默认从 `docs/plans/` 删除。
- 只有具有独立审计价值、可复用模板价值、重要失败路线或用户明确要求保留时，才可归档到 `docs/plans/archive/`。
- 将任务计划移入 `docs/plans/archive/` 前必须向用户确认；未经确认不得自行归档。
- 已归档计划不得作为后续任务的默认上下文，不得无差别加载。
- 不得以“以后可能有用”为由保存重复、过时或已经完成提炼的任务流水。

### 6.5 文档写入可信度

- 代理可以主动更新任务进度、已执行验证、已修改文件清单和现有文档索引。
- 当前系统架构、数据契约、模块职责和正式运行方式只有经过代码检查或运行验证后，才能写入 `docs/architecture/current-system-architecture.md`。
- 目标架构、agent 职责边界、目标数据契约、能力新增或放弃以及最终验收闭环，只有用户明确确认后，才能写入 `docs/specifications/target-implementation-spec.md`。
- `docs/decisions/project-decisions.md` 只记录已经确认、具有长期影响的重要决策；普通实现细节、短期任务选择和未确认方案不得写入。
- `docs/lessons/engineering-lessons.md` 只记录已经复现、验证并可能再次使用的工程经验；一次性错误堆栈、普通调试过程和未经验证的猜测不得写入。
- 暂时猜测、讨论中的备选方案、尚未实现的计划和一次性调试判断不得写成稳定事实。
- 项目文档用于提供上下文和记录知识，不得作为关键约束的唯一执行机制。
- 能通过代码、测试、Schema、导出脚本、检查脚本、Hook 或 CI 自动验证的关键约束，应优先建立可执行检查。

### 6.6 当前架构、目标规范与 agent 合同

- 首次系统性阅读代码并梳理当前实现时，应优先创建或更新 `docs/architecture/current-system-architecture.md`。
- `docs/architecture/current-system-architecture.md` 只记录已经实现并验证的当前状态，不记录未经确认的未来设想。
- `docs/specifications/target-implementation-spec.md` 只记录已经确认的目标态，不因当前实现暂时未达到目标规范或采用过渡方案而修改。
- 当前实现发生变化但目标态未变时，只更新 `docs/architecture/current-system-architecture.md`。
- `docs/architecture/agent-io-contracts.md` 必须由现有导出机制生成，不得把手工修改该快照作为修改 agent 合同的方式。
- 以下任一情况发生时，必须更新源代码并重新导出 `docs/architecture/agent-io-contracts.md`：
  1. 正式生成实验单元 `contracts/*.py` 中 agent 输出字段、字段语义或字段归属发生变化。
  2. `tools/exports/export_agent_contracts.py` 的渲染结构或字段展开规则发生变化。
  3. agent 绑定的 prompt 路径、schema 快照路径或模型映射发生变化。
  4. 仓库内合同快照需要反映最新合同模型。
- 重新导出后必须检查生成文档是否与源合同一致，并运行相关测试。

### 6.7 决策与工程经验

- `docs/decisions/project-decisions.md` 只记录已经确认、具有长期影响的重要设计与工程决策。
- 每条决策至少记录稳定编号、状态、日期、决策内容、理由和影响。
- 普通实现细节、短期任务选择和未确认方案不得写入决策记录。
- `docs/lessons/engineering-lessons.md` 只记录已经复现、验证并可能再次使用的工程经验。
- 一次性错误堆栈、普通调试过程、未经验证的猜测和已由代码彻底消除且无复用价值的问题不得写入工程经验。
- 决策或经验文件明显过大、出现清晰主题边界时，才按主题拆分；拆分前必须向用户确认，并同步更新现有文档索引。

### 6.8 论文写作约束

- 当任务涉及 `docs/paper_jqxb/` 下的论文主稿、论文说明文档、成稿 `.docx`，或渲染脚本 `tools/documents/render_manuscript_docx.py` 时，动手前必须先读取：
  1. `docs/paper_jqxb/18_general_academic_writing_constraints.md`
  2. `docs/paper_jqxb/19_jqxb_paper_specific_constraints.md`
- 如果 `docs/paper_jqxb/` 下的历史工作底稿与上述两份约束冲突，以上述约束文档为准。
- 修改论文相关内容后，必须评估是否需要同步更新：
  1. `docs/paper_jqxb/README.md`
  2. `docs/paper_jqxb/output/*.docx`
  3. `tools/documents/render_manuscript_docx.py`
  4. 与渲染脚本或论文生成相关的测试
- 论文资料沿用本项目现有的编号和命名体系，不得仅为统一风格批量重命名既有文件。
- 需要新增论文资料文件或新增 README 时，必须先向用户说明拟新增文件名、职责和必要性并获得确认。

### 6.9 任务开始时的文档读取

- 开始任务时，先读取根目录 `AGENTS.md` 和 `README.md`；如果存在 `docs/README.md`，同时读取该文件。
- 执行 `docs/plans/` 中已有任务计划时，必须读取对应计划文件。
- 修改代码、目录结构、运行流程、配置或数据契约时，必须读取：
  - `docs/architecture/current-system-architecture.md`；
  - `docs/specifications/target-implementation-spec.md`。
- 涉及 agent 输入输出字段、prompt 绑定、schema 快照或模型映射时，必须读取：
  - `docs/architecture/agent-io-contracts.md`；
  - 对应正式生成实验单元 `contracts/` 下直接相关的源文件。
- 涉及已有长期设计决策时，读取 `docs/decisions/project-decisions.md`。
- 遇到可能重复出现的工程问题时，读取 `docs/lessons/engineering-lessons.md`。
- 涉及论文任务时，按照第 6.8 节读取对应约束和资料。
- 只读取与当前任务直接相关的文档，不得无差别加载 `docs/plans/archive/`、全部历史计划或全部论文底稿。

### 6.10 改动后的文档更新

每次改动项目后，必须评估并更新受影响文档：

- 环境、依赖、`.env`、`.env.example`、运行命令、关键入口或项目状态变化：更新根目录 `README.md`。
- 项目整体架构、目录分层、脚本职责、数据流、配置语义、运行目录、中间产物或最终产物变化：更新 `docs/architecture/current-system-architecture.md`。
- 已确认的目标架构、agent 职责边界、目标数据契约、目标目录结构、目标运行阶段、目标交付物或最终验收闭环变化：更新 `docs/specifications/target-implementation-spec.md`。
- 形成长期有效的重要设计或工程决策：更新 `docs/decisions/project-decisions.md`。
- 形成已经验证、可复用的工程经验：更新 `docs/lessons/engineering-lessons.md`。
- agent 合同相关源代码、导出逻辑、prompt 绑定、schema 快照或模型映射变化：重新导出并验证 `docs/architecture/agent-io-contracts.md`。
- 论文主稿、论文说明、渲染流程或成稿变化：按照第 6.8 节评估并更新对应文件。
- 任务计划、正式文档或局部导航发生变化时，更新现有对应索引；不存在合适索引时，不得未经用户确认新增 README。
- `docs/architecture/current-system-architecture.md` 尚未建立，且本次任务不是系统性架构梳理时，不得臆造该文档；应在变更说明中记录“当前架构文档尚未建立，本次未创建”。

---

## 7. 测试与完成前验证约束（强制）

### 7.1 TDD

- 项目中存在 Superpowers 的 `test-driven-development` skill 时，新增功能、缺陷修复、重构和行为变化必须在编写实现代码前调用并遵循该 skill。
- `test-driven-development` skill 不可用时，必须执行 `Red -> Green -> Refactor`：
  1. 先编写能够正确失败的测试。
  2. 运行并确认测试因目标功能缺失或缺陷存在而失败。
  3. 编写使测试通过的最小实现。
  4. 运行受影响测试并确认通过。
  5. 在测试保持通过的前提下重构。
- 修复缺陷时必须先增加能够稳定复现缺陷的回归测试。
- 新增或变更代码后，必须同步维护对应测试。
- 仅修改 Markdown 文档、注释或不影响程序行为的静态配置时，不要求构造无意义的失败测试，但必须执行与该文件类型相匹配的格式、语法、导出或加载验证。

### 7.2 外部服务调用测试

- 涉及真实大模型 API、第三方 API、数据库或其他远程高成本服务时，不要求每次自动化测试都发起真实调用。
- Prompt 组装、请求参数构造、配置加载、配置校验、输出解析、后处理和结果校验等可纯化逻辑必须进行离线单元测试。
- 外部调用的主要控制流应使用 mock、stub、fake client、离线响应样例或 golden file 进行测试。
- 失败重试、超时、异常、空结果、格式错误、限流和部分响应等边界情况必须尽可能通过离线测试覆盖。
- 真实 API 集成测试产生的临时响应、日志和调试输出必须写入 `tmp/`；用户明确要求保留的正式结果除外。
- 测试和 fixture 中只能使用虚假或脱敏后的 API Key。

### 7.3 完成前验证

- 宣称任务完成前，必须运行本次变更直接相关的测试。
- 受影响的已有测试必须通过；条件允许时应运行完整测试集。
- 必须检查测试命令的退出码、标准输出和标准错误，不得只依据部分日志判断通过。
- 涉及正式流程时，还必须检查预期结果文件、记录数量和必要字段。
- 涉及批量恢复时，必须按照对应流程已经确定的跳过、失败和恢复规则进行验证。
- 涉及 agent 合同变化时，必须验证合同导出结果和相关测试。
- 涉及论文渲染时，必须验证渲染脚本、输出文件和相关测试。
- 暂时无法执行测试或验证时，必须在变更说明中明确写明原因、未覆盖范围、具体风险和后续补测要求。
- 测试失败、测试未执行且未说明原因，或预期正式产物未验证时，不得宣称任务完成、问题已修复或结果可用。

---

## 8. 注释维护约束（强制）

- 新增代码注释和解释性 docstring 统一使用中文。
- 修改代码时必须评估相关注释是否需要新增、更新或删除。
- 当代码意图不直观，存在阶段边界、过渡实现、非显然约束或容易误解的流程时，应补充简洁中文注释。
- 复杂流程、关键数据契约、兼容性逻辑、错误恢复逻辑、编码处理逻辑和临时过渡方案，应优先注释设计原因和约束，不得只复述代码行为。
- 不得为显而易见的代码添加逐行解释式冗余注释。
- 修改代码导致原有注释过期时，必须同步更新或删除。
- 不要求为了统一语言而批量翻译与本次改动无关的历史英文注释。
