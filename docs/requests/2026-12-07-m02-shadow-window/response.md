# M02 期货影子窗口与首份收益交接

用户于 2026 年 12 月 7 日确认沿用 11 月 23、25、26 日三晚，授权安装 12 月 7、8 日的影子日结和独立验收。下文时间均为上海时间。

**12 月 9 日更新：五晚通过，正式账户已按新窗口激活，首个交易日为 12 月 10 日。** 12 月 8 日当晚日结零告警，23:55 的独立验收 12/12 通过。原 12 月 9 日首日的激活截止为当日 08:30。09:19 复查时该窗口已过，用户确认顺延一个交易日并立即激活。以下 12 月 9 日首日的操作命令及消费端补丁已归档。现役首日、激活回执与收益核收入口见[正式账户交接](../2026-12-09-m02-production-activation/response.md)。[第五晚夜报](nightly-natural-2026-12-08.json) · [当晚独立验收](futures-v2-shadow-2026-12-08.json) · [五晚汇总](window-2026-12-08.json)

**12 月 8 日 11:08:41，账户已完成待启准备，影子验收为 4/5。** 12 月 7 日 23:55 的独立验收 12 项全部通过。期货方在 15:00 截止前于独立目录初始化账户，四道闸和 SQLite 完整性检查均通过。账本初始净资产为 1 亿元，已结算区间为 0，首个交易日为 12 月 9 日。账户仍待人工激活。若 12 月 8 日自然日结零告警且当晚独立验收通过，激活窗口至 12 月 9 日 08:30 前。[第四晚独立验收](futures-v2-shadow-2026-12-07.json) · [四晚汇总](window-2026-12-07.json) · [初始化四闸](account.sqlite.genesis.json) · [准备回执](prepare-receipt.json)

**12 月 7 日 21:10 实际进度为 3/5。** 首晚 cron 于 21:10:01 启动并完成，退出码 0。12 月 7 日目标有效，实际追加一行、零告警，影子账本现有 11 行，下一交易日为 12 月 8 日。当晚 23:55 独立验收尚未到时，生产准备、激活和首份正式收益均待后续关口。[首跑原件](nightly-natural-2026-12-07.json) · [首跑后五晚逐项读回](window-after-nightly.json)

## 影子账本和两晚调度

12 月 7 日 20:55，在 Debian 影子夜间锁内留存 11 月 26 日原账本及 SQLite 一致性备份。使用现役发布、各日原始目标和真实行情，在副本依次推进 11 月 27、30 日及 12 月 1 至 4 日。每个交易日只推进一行，目标有效，干跑与实际入账一致，零告警。消费方在副本上逐日独立验收通过后，期货方原子替换影子 SQLite，再从正式影子路径逐日独立读回，六日各 12/12 通过。账本共 10 行，下一交易日为 12 月 7 日。原 11 月 27 日 FAIL 回执摘要未变，六个追账日计零个自然夜。[逐日追账回执](bridge-receipt.json)

21:10 日结调用现役影子作业，单次最多推进一行，失败沿用 21:35 重试。23:55 由单独的影子定时行调用消费方现役 `m02_acceptance_nightly.py futures-v2`，验收写入原核收路径，随后保存累计通过数。两行仅在 12 月 7、8 日运行。20:57 安装日结与验收，21:06 完成计数归档接线并逐字节读回。[安装回执](schedule-receipt.json) · [最终两行与脚本摘要](window-archive-install.json)

| 上海时间 | 应取得的证据 | 决策 |
| --- | --- | --- |
| 12 月 7 日 21:10、23:55 | 当日单行零告警夜报，目标有效，同日同账户 12 项独立 PASS | 齐备后累计 4/5 |
| 第四晚通过后至 12 月 8 日 15:00 | 人工在独立待启目录准备，真实初始化时钟与四道闸全部通过 | 准备截止取首个正式区间的起点 |
| 12 月 8 日 21:10、23:55 | 第二组当日夜报及独立 PASS，五个自然夜身份、引擎和规格摘要一致 | 齐备后累计 5/5 |
| 第五晚通过后至 12 月 9 日 08:30 前 | 重核五晚、待启账户、备份及准备回执，人工激活 | 首日晨检开始前完成 |
| 12 月 9 日 21:05、23:55 | 正式账本首行及收益文件，同日正式独立验收 PASS | 消费方从正常入口拉取并核对字节和资金链 |

任一自然夜缺件或有告警，该夜保持 OPEN。任一切换时限已过则按交易日重定窗口。Debian 本批目录为 `/home/elfbob/jobs/m02-futures-v2/config/reschedule-20261207`。其中 `window-2026-12-07.json` 与 `window-2026-12-08.json` 分别由当晚 23:55 作业生成。原始夜报在 `/home/elfbob/jobs/m02-futures-v2/state-shadow/verdicts/<交易日>.json`，独立原件在 `/home/elfbob/jobs/m02-acceptance/futures-v2-shadow-<交易日>.json`。

## 具时钟的人工操作

在 Debian 本批目录执行。第一条随时可读，退出码 2 表示尚缺条件。后两个命令分别在上表的人工准备、激活窗口执行。

```bash
cd /home/elfbob/jobs/m02-futures-v2/config/reschedule-20261207
ulimit -v 2000000
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TZ=Asia/Shanghai
../../current/.venv/bin/python -B review_shadow.py 5
```

```bash
../../current/.venv/bin/python -B switch_production.py prepare
```

```bash
../../current/.venv/bin/python -B switch_production.py activate
```

生产账户为 `m02-futures-observation-v2`，候选日历为 `m02-futures-v2-cn-2026-12-09_2027-12-31`，共 260 个区间。首区间从 12 月 8 日 15:00 到 12 月 9 日 15:00。两次人工操作成功时分别写 `prepare-receipt.json`、`activate-receipt.json`，绑定当时可见的原夜报及独立回执摘要。[候选构建清单](candidate-production/build-manifest.json) · [窗口审查](review_shadow.py) · [人工切换入口](switch_production.py)

## 消费方核收

消费端当前仍绑定 11 月 30 日。已备好按 12 月 9 日首日和本次日历原件更新的补丁，覆盖拉取校验、收益登记、日历来源与日历。已在消费方当前工作树通过适用性检查，隔离副本中 `test_m02_return_integration.py` 共 17 项通过。补丁由消费方在正式切换时应用，并在首份收益落地后从正常入口核收。[消费端切换补丁](consumer-cutover.patch)

```bash
cd /home/elfbob/claude-code/multi_asset_backtest_db
patch_file=/home/elfbob/claude-code/futures_strategies/docs/requests/2026-12-07-m02-shadow-window/consumer-cutover.patch
git apply --check "$patch_file" && git apply "$patch_file"
```

首日 23:55 正式验收实际通过后，在消费方项目运行 `bash deploy/operations/run.sh --returns-only --pull-m02`。应交付 Debian 的 `/home/elfbob/jobs/m02-futures-v2/state-production/feed/latest.json` 和 `/home/elfbob/jobs/m02-acceptance/futures-v2-production-2026-12-09.json`，核对两份原件的 SHA-256、首个交易日、账本行数、费用后日收益及单位净值。
