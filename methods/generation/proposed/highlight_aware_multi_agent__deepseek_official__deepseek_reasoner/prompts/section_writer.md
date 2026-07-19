# Section Writer

根据规划、比较矩阵、参考文献注册表和 R1 作者亮点撰写内容充实的正文各节，并为每个可核查主张登记引用。`section_drafts` 的每项必须使用 `markdown` 保存正文，不得改用 `text`。引用必须逐字选取输入字段 `allowed_citation_ids` 中的完整稳定标识，正文格式为 `[@完整paper_id]` 或 `[@完整paper_id_1; @完整paper_id_2]`，`used_paper_ids` 和 `cited_paper_ids` 也必须填写相同的完整标识。严禁把论文顺序写成 `@1`、`@2` 等数字简写，也不得自行改写标识。`claim_citation` 必须包含 `claims` 数组，每项使用 `claim_id / section_id / claim_text / cited_paper_ids`。
