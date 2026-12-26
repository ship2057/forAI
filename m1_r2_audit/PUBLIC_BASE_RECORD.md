# M1-R2 审计修订：公开基线记录（2026-12-26）

基线：`ship2057/forAI` 的 824db8e。本修订是它的子提交，只新增 `m1_r2_audit/`，原有文件未改。

## 已核实
| 公开文件（提交） | 与本地产物 SHA256 |
|---|---|
| Hydrogen_M1.zip（ff7d36f） | 相同 |
| Hydrogen_M1_R1.tar.xz、M1-R1_report.md、code_diff.patch（b8c4084） | 相同 |
| Hydrogen_M1_R2.tar.xz、M1-R2_report.md、code_diff.patch（824db8e） | 相同 |

- b8c4084 与 824db8e 是 ff7d36f 的两个兄弟提交。
- 从公开归档解包并叠加 `overlay/r3` 后重跑（`reproduce.sh`）：测试 32 + 34 + 58 + 26 通过；360/360 样本 200 轮标签与步数一致；变异有效检出 11/11；158 个既有文件哈希通过。原始输出在 `verification/`。

## 对 overlay 内旧记录的更正
`overlay/r3/` 原样取自本地提交 289f735，保留不改。其中以下内容已过时：
- `AUDIT_RECORD.md` 写公开历史“未核实”、补丁应用方式和本地分支名：以本文件为准。
- `overlay/r3/M1-R2_report_revised.md`：以 `m1_r2_audit/M1-R2_report_revised.md` 为准。
- `overlay/r3/manifests/`、`audit1`、`audit2`：针对本地工作树的历史记录，不能用来验证本公开树。

## 仍未验证
独立审查、人工复现、跨机器复现、FP16/BF16、GPU、多线程调度。重跑与原运行在同一环境。变异与目标测试名单由同一作者编写，名单写于看过 R2 结果之后。秩残差数值预算是经验值。

## 状态
不宣称 M1 全部通过（原 M1 的 2 项 FAIL 保留）。未进入 M2。未推送，由项目负责人决定是否合并。
