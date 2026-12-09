# M02 期货正式观察账户激活

**上海时间 2026 年 12 月 9 日 09:22:53，正式模拟观察账户 `m02-futures-observation-v2` 已激活，首个交易日为 12 月 10 日。** 12 月 8 日 21:10 的影子日结单行推进、目标有效、零告警，23:55 的同账户独立验收 12 项全部通过，累计五个合格自然夜。12 月 9 日 09:19 复查时，原定 08:30 的激活窗口已过。用户确认将正式首日顺延至 12 月 10 日，沿用五晚原件，重新准备并激活。[五晚原件摘要](../2026-12-07-m02-shadow-window/window-2026-12-08.json) · [激活回执](activate-receipt.json)

期货方使用现役发布与新首日日历，在独立目录于 09:22:47 初始化。四道初始化检查全部通过。新旧配置仅有日历 ID 和日历摘要两处变化，剩余 259 个区间逐一相同。准备和激活均重新核对了五个自然夜；原 12 月 9 日待启账本摘要与其准备回执一致。[新首日构建清单](candidate-production/build-manifest.json) · [初始化四闸](account.sqlite.genesis.json) · [准备回执](prepare-receipt.json)

09:23 从正式 SQLite 只读核实，完整性检查通过，账户状态与新待启账本相同。初始净资产为 100,000,000 元，持仓为空，已结算 0 个区间。首区间起点为 12 月 9 日 15:00，信号日为 12 月 9 日，执行时点为 12 月 10 日 09:30，区间终点为当日 15:00。已读回 Debian 的 08:30 目标、21:05 正式日结及 23:55 独立验收定时任务，并核实首日晨检区间和独立验收的正式收益路径。

| Debian 原件 | 绝对路径 |
| --- | --- |
| 正式账户 | `/home/elfbob/jobs/m02-futures-v2/state-production/account.sqlite` |
| 激活回执 | `/home/elfbob/jobs/m02-futures-v2/config/reschedule-20261209/activate-receipt.json` |
| 12 月 10 日首份收益的预计落点 | `/home/elfbob/jobs/m02-futures-v2/state-production/feed/latest.json` |
| 首日独立验收的预计落点 | `/home/elfbob/jobs/m02-acceptance/futures-v2-production-2026-12-10.json` |

消费方已按用户授权在 `multi_asset_backtest_db` 本地工作区同步 `daily_follow_v2` 的收益登记、拉取首日及日历来源。正常入口读回的首日为 12 月 10 日，日历 ID 为 `m02-futures-v2-cn-2026-12-10_2027-12-31`，259 个交易日与正式账户逐日一致。切换后在消费项目工作区运行 `test_m02_return_integration.py`，17 项全部通过。首份正式收益须等 12 月 10 日实际日结和当晚独立验收通过，再由消费方通过 `bash deploy/operations/run.sh --returns-only --pull-m02` 核对相同字节、账本行数、费用后日收益与单位净值。[已应用的消费端切换补丁](consumer-cutover.patch)
