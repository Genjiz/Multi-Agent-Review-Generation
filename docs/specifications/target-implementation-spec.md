# 目标实现规范

## 1. 状态与范围

- 状态：已确认并完成验收
- 确认日期：2026-07-17
- 验收日期：2026-07-20
- 目标：彻底采用“正式实验单元 + 镜像结果目录”的项目架构，不保留旧入口兼容层。
- 最终验收：新架构离线测试通过，且 DeepSeek official 的 proposed 单元成功生成 `topic_002/review_001` 一篇综述；重复运行能够增量跳过。

本规范记录长期目标，不记录任务过程。目标架构已通过离线测试、`topic_002/review_001` 五阶段正式生成和重复运行增量跳过验收；当前实现细节仍以 `docs/architecture/current-system-architecture.md` 和实际测试为准。

## 2. 顶层结构

```text
methods/
├── generation/
└── evaluation/
results/
├── generation/
└── evaluation/
data/
tests/
tmp/
apps/
└── workbench/
tools/
docs/
```

`apps/workbench/` 是本地实验工作台，其中 backend 是 FastAPI 服务、frontend 是 React 界面。`tools/` 是数据准备、合同导出、文档渲染和本地启动等非实验支撑程序。

## 3. 正式目录职责

- `methods/generation/` 是生成流程正式代码的唯一位置。
- `methods/evaluation/` 是评估流程正式代码的唯一位置。
- `results/generation/` 是生成流程正式结果的唯一位置。
- `results/evaluation/` 是评估流程正式结果的唯一位置。
- `data/` 存放实验输入、原始和清洗后数据、元数据、采样清单、参考答案和人工标注；不得写正式结果。
- `tests/` 存放自动化测试、测试样例和离线 fixture；测试代码不进入 `methods/`，测试产物不进入 `results/`。
- `tmp/` 存放 mock、调试探针、临时验证、临时启动脚本、可丢弃日志和其他非正式产物。

## 4. 生成实验单元

`methods/generation/` 固定为：

```text
methods/generation/
├── README.md
├── proposed/
├── baselines/
├── ablations/
└── shared/
```

- `proposed/`：本文提出的正式方法。
- `baselines/`：所有正式对比基线。
- `ablations/`：所有正式消融变体。
- `shared/`：与具体方法、后端、模型无关，预计被多数或全部生成单元长期复用的稳定模块。

每个正式生成实验单元命名为：

```text
<METHOD_ID>__<BACKEND_ID>__<MODEL_ID>
```

三个标识均使用小写蛇形命名。一个目录只对应一种方法或变体、一个 API 后端和一个具体模型；任一变化都新建目录。官方 API 与 relay 是不同后端。目录名不得包含 `new`、`latest`、`final`、`real`、`prod`、`正式版`、`新版` 等状态词。

每个正式实验单元必须有 `run.py` 统一入口。模型 SDK、请求参数、重试、限流、结构化输出解析和模型兼容逻辑默认留在单元内部。

## 5. 评估实验单元

评估分类根据实际方案建立，不预建未实施的空分类。当前分类索引由 `methods/evaluation/README.md` 维护。

调用外部大模型的评估单元命名为：

```text
<EVALUATION_ID>__<BACKEND_ID>__<MODEL_ID>
```

不调用外部大模型且不依赖具体模型的单元命名为 `<EVALUATION_ID>`。评价方法、API 后端或具体模型任一变化都建立新单元。每个单元必须有 `run.py`。

## 6. 复制优先与 shared 抽取

- 新增同一方法或评价流程的其他后端、模型时，默认复制最接近的完整单元后独立修改。
- 不因为表面相似而提前抽取统一基类、统一客户端或通用工作流。
- 只被少数单元使用的逻辑默认留在单元内部，即使存在重复。
- `shared/` 只接收与具体方法、后端、模型无关，并预计由大多数相关单元长期复用的稳定逻辑。
- 抽取前必须让相关单元先独立稳定运行，确认输入、输出、行为和错误处理实质一致，并先建立测试；抽取后验证所有相关测试和关键输出不变。
- 模型 SDK、模型参数、限流、重试、结构化输出和兼容处理默认不进入 `shared/`。
- `shared/` 不作为临时代码或归属未定代码的存放区。

## 7. 正式结果映射

生成结果：

```text
results/generation/<TYPE>/<METHOD_ID>__<BACKEND_ID>__<MODEL_ID>/
```

`TYPE` 对应 `proposed`、`baselines` 或 `ablations`。评估结果：

```text
results/evaluation/<EVALUATION_TYPE>/<EVALUATION_UNIT_ID>/
```

- 代码和结果使用完全相同的实验单元名。
- 每个方法或评价流程、后端和具体模型组合只维护一个长期结果目录，不按单次运行创建 run ID 子目录。
- 实验身份由稳定、完整的单元目录名表达，不强制 manifest。
- 不在一个结果目录混入其他方法、后端或模型的产物。
- 用户明确要求的实验、中间实验、重复运行和正式排查结果默认是正式产物，写入对应 `results/`。

## 8. 批量执行与恢复

- 批量实验必须支持增量执行，用稳定记录标识判断是否完成。
- 已存在且通过必要校验的正式结果默认跳过，不静默覆盖。
- 损坏、不完整或未通过校验的结果不得视为完成。
- 失败记录、默认重试和恢复策略由具体实验单元确定。
- 成功、失败、检查点和日志结构由单元代码及对应结果 README 说明。

## 9. 临时产物与扫描边界

`tmp/` 尽量镜像正式流程，例如：

```text
tmp/generation/
tmp/evaluation/
tmp/logs/
tmp/debug/
tmp/resume/
```

- 代理自行进行的 mock、单元测试、临时验证、调试探针、中断恢复草稿和可丢弃日志写 `tests/` 或 `tmp/`。
- 正式运行需长期保留的日志写对应结果目录；启动、轮询和临时调试日志写 `tmp/logs/`。
- 汇总、聚合、扫描、统计、对比和清理默认只处理 `results/`；只有显式要求才扫描 `tmp/`。
- `tmp/` 默认可清理；需长期保留的内容必须提炼或迁移。
- `tests/` 尽量镜像生成和评估单元，保证归属明确。

## 10. 配置与安全

外部模型配置只从根 `.env` 读取，后端连接键使用 `LLM_<BACKEND_ID>_<FIELD>`，模型名键使用 `LLM_<BACKEND_ID>_<MODEL_ID>_MODEL`。每个单元集中读取自己的变量并按 `API_STYLE` 选择协议；缺失值立即报变量名但不输出值。

`.env.example` 必须与当前实现同步，Base URL、模型名和 API style 填实际结构，API Key 为空。真实密钥不得进入代码、命令、日志、fixture、文档或结果。

## 11. 验收标准

1. 旧代码树、旧入口和旧正式结果体系完全移除，无兼容转发模块。
2. 新生成、评估、数据、Workbench、合同导出和目录检查测试通过。
3. Workbench 前端测试和生产构建通过。
4. `topic_001` 新 proposed 单元离线回归通过。
5. `topic_002/review_001` 由 DeepSeek official proposed 五阶段单元真实生成，正文、参考注册表、主张引用、引用映射和阶段工件通过确定性校验，重复运行不发起第二次模型调用。
6. 上述条件满足后删除旧运行产物目录，并完成 Git 提交与推送。
