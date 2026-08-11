---
name: novel-review
description: 审校小说章节并生成修订稿和发布判断。Use when 用户要求审稿、润色、去机械感、检查逻辑或判断能否发布。
---
# Novel Review
## 触发条件
- 审校章节初稿或修订稿。
## 必须读取
- 待审章节、本章召回包、`shared/quality-standards.md`。
## 执行
1. 使用 `prompts/review-chapter.md` 提供证据化问题。
2. 修订稿另存，不覆盖输入文件。
## 输出
- 分级审校报告、修订稿和发布判断。
## 禁止行为
- 不直接覆盖初稿或定稿，不虚构冲突证据。
## 完成标准
- 每个高优问题有位置、影响和修改方案。
