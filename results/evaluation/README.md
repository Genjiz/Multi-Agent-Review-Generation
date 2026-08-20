# 评估正式结果

## 目录职责

本目录只保存正式评估结果，不保存代码、测试或临时产物。本 README 维护结果校验、增量恢复和扫描规则。

结果路径同时镜像评估代码和被评价生成代码：

```text
<EVALUATION_TYPE>/
└── <EVALUATION_UNIT_ID>/
    └── <GENERATION_TYPE>/
        └── <GENERATION_UNIT_ID>/
            └── <TOPIC_ID>/
                └── <RECORD_ID>/
                    └── <REPLICATION_ID>/
```

支持独立重复测量的评价以稳定 `replication_NNN` 作为候选内层目录；当前 DeepSeek 七分制绝对评价和模拟专家评价采用该结构。尚未启用重复测量轴的单次评价仍直接把三文件保存在 `<RECORD_ID>/`，统计时等价识别为 `replication_001`。

调用外部模型的每个评价记录目录包含：

```text
request.json
response.json
score.json
```

- `request.json` 保存实际发送给评价模型的匿名输入，不包含生成类型、生成单元或生成记录。
- `response.json` 保存通过严格量表合同校验并由代码补充正式均值后的标准化响应。
- `score.json` 保存四轴候选身份、可选的 `replication_id`、正式分数、completed 状态和完成时间，并且最后提交。
- 只有三个文件都存在，且 `score.json` 的候选身份和 `replication_id` 与目录一致时才视为有效结果；同一次有效评价再次运行会直接跳过，新的 `replication_id` 则形成独立结果。
- 绝对评分的 `overall_score` 是 6 个正式维度的算术平均；模拟专家的 `overall_score` 是 3 个正式维度的算术平均，不包含“总体使用意愿”辅助项。
- 默认统计和扫描只处理本正式结果树中的 `score.json`，不会扫描 `tmp/`。
- 跨生成方法的无模型统计结果按统计单元自身的聚合合同保存，不伪装为任一生成单元；其输入仍只来自本正式结果树。
