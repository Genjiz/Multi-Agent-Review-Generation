# 生成实验代码

## 目录职责

本目录是正式生成流程代码的唯一位置，不保存评估实现、测试、正式结果或临时产物。本 README 维护生成分类职责、实验单元索引和统一运行约束。

## 固定分类

- `proposed/`：本文提出的正式方法。
- `baselines/`：正式对比基线。
- `ablations/`：已经实施的正式消融变体；当前没有已确认单元。
- `shared/`：与方法、后端和模型无关，并被多数生成单元稳定复用的模块。

正式实验单元统一使用 `<METHOD_ID>__<BACKEND_ID>__<MODEL_ID>` 小写蛇形目录名，并以单元内 `run.py` 作为入口。

## 实验单元索引

| 分类 | 方法 | 后端与模型 | 当前数量 |
|---|---|---|---:|
| `proposed` | `highlight_aware_multi_agent`：作者研究亮点直接进入规划、比较与写作 | DeepSeek Reasoner | 1 |
| `proposed` | `controlled_highlight_multi_agent`：按子主题将作者研究亮点分为 A/B/C 后受控路由 | DeepSeek Reasoner | 1 |
| `baselines` | `multi_agent_no_highlight` | DeepSeek Reasoner、MiniMax M2.7、GLM-5 | 3 |
| `baselines` | `single_agent_no_highlight` | DeepSeek Reasoner、MiniMax M2.7、GLM-5 | 3 |
| `baselines` | `single_agent_with_highlight` | DeepSeek Reasoner、MiniMax M2.7、GLM-5 | 3 |

当前共 11 个正式生成单元：2 个 proposed 与 9 个 baseline。受控亮点方法保持五个智能体角色，但为 Comparator 增加独立的 `comparator_control` 调用模式；它不是第六个智能体。

`multi_agent_no_highlight` 由当前 `highlight_aware_multi_agent` DeepSeek 单元复制后移除作者亮点字段，再复制为三个后端单元；它保留相同的 Planner、逐子主题 Comparator、逐子主题 Section Writer、全文统筹、证据核验和条件单轮修订闭环。`single_agent_no_highlight` 与 `single_agent_with_highlight` 均保持单个 Single Writer 一次成功生成，使用同构的严格输入输出合同、最多 3 次无反馈内容重试、检查点和引用门禁；两者只在每篇论文是否携带原始 `author_highlights` 上不同。三类 baseline 的正式结果均保存 review、citation map 和阶段快照，不再要求模型额外生成最终 `claim_citation`。
