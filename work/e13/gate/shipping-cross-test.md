# E13 运费样例交叉测试记录

2026 年 12 月 1 日，B07 使用自己维护的运费计算样例测试 A07 部署的 BuildChecker 和 EChecker。样例可从 [B07 样例分支](https://github.com/Cedar-bog/DevOps-B07/tree/sample/e13-b07) 获取。

| 检查 | 样例提交 | 预期与实测 |
| --- | --- | --- |
| BuildChecker 全量 | `0773c286d5a1f7429a4bb6c22e5404df12cea43d` | 构建与验证成功，基线缺陷列表为空 |
| EChecker 增量 | `c2260e1310afa6a2d0f46380b529a6dd62d82903` | 增量请求引用同一次全量任务的缓存，报告只列出 `main.o` 缺少 `policy.h` |

首次任务克隆仓库时达到 120 秒时限。复测沿用相同样例和构建命令，时限改为 900 秒并更换幂等键。全量耗时 11.67 秒，增量耗时 11.41 秒。B07 核对了两次任务的报告、缓存及日志包共六份下载产物的 SHA-256。首次超时的根因仍待确认。[首次任务记录](../test-a07/shipping-clone-timeout.json) · [复测结果、任务编号与哈希](a07-shipping-attempt-2.json) · [Issue #19 关闭记录](https://github.com/jkiuiui0058/DevOps-A07/issues/19#issuecomment-7303069526)

| 可复查的输入与输出 | 请求 | 服务终态及产物清单 | 原始报告 |
| --- | --- | --- | --- |
| 全量检查 | [请求](../test-a07/hosted-20261201T063132Z-apish5q_/full/request.json) | [任务结果](../test-a07/hosted-20261201T063132Z-apish5q_/full/state.json) | [基线报告](../test-a07/hosted-20261201T063132Z-apish5q_/full/report.json) |
| 增量检查 | [请求](../test-a07/hosted-20261201T063132Z-apish5q_/incremental/request.json) | [任务结果](../test-a07/hosted-20261201T063132Z-apish5q_/incremental/state.json) | [目标报告](../test-a07/hosted-20261201T063132Z-apish5q_/incremental/report.json) |

### B07 本地修复

B07 将上述增量报告的原始字节交给本地 MDFixer。提交 `5be939f` 生成了补丁，在 Makefile 中为 `main.o` 补上 `policy.h`。修复后程序输出 19，再将头文件中的附加费从 7 调到 9，增量构建输出 21。A07 本地检测器对应用补丁的目标提交复检，缺陷列表为空。[修复请求](a07-report-b07-local-repair/repair-request.json) · [补丁](a07-report-b07-local-repair/candidate.patch) · [复检报告](a07-report-b07-local-repair/recheck-report.json) · [结果与源码版本](a07-report-b07-local-repair/result.json)

### B07 已部署服务

B07 线上 MDFixer 健康检查返回 HTTP 200，服务自报版本 `0.1.0`。以同一修复请求调用线上服务返回 HTTP 202。随后按任务编号查询，确认输入的报告 URI、SHA-256 和样例提交与原请求一致。

任务 `job-82f8e6f65cbd456e81c39a9d1207d95d` 于 12 月 1 日 14:52（北京时间）结束，状态为 `FAILED`。错误码为 `REPAIR_6001`，错误信息指向请求中的报告 URI。流程停在读取 A07 报告，未生成补丁。当前仓库的 MDFixer 支持通过 `MDFIXER_ARTIFACT_BASE_URL` 读取外部报告，独立部署的 Compose 文件未传入该配置。部署机的实际配置与镜像提交仍需从运行容器核对。[线上任务记录](b07-shipping-hosted-repair.json) · [服务的报告解析逻辑](../../../services/md-fixer/mdfixer/service_runner.py) · [独立部署配置](../../../deploy/mdfixer/compose.yaml)

E13 的双向验收还需 A07 提供其样例对 B07 部署服务的测试记录，以及双方复测签收和课程门禁结论。
