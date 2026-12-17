# 任务分工

---

## 小组成员

| 学号      |  姓名  | GitHub    |
|-----------|:------:|-----------|
| 241250022 | 姚睿哲 | yaorz26   |
| 241250026 |  郑悫  | Cedar-bog |
| 241250064 | 王师师 | Shishi-w  |
| 241250103 |  刘雯  | Gogo1101  |

---

## E2 - 需求与接口契约

| 编号 | 状态 | 任务                    | 负责人 | 产物                                                |
|------|------|-------------------------|:------:|-----------------------------------------------------|
| 001  | DONE | 统一任务模型            |  郑悫  | `contracts/task.schema.json`                        |
| 002  | DONE | 状态与错误码约定        |  郑悫  | `contracts/conventions/status_error.json`           |
| 003  | DONE | 产物访问样例            |  郑悫  | `contracts/conventions/artifact.json`               |
| 004  | DONE | MD 报告消费约束         |  郑悫  | `contracts/conventions/error_report.json`           |
| 005  | DONE | DRAFT 请求样例          |  刘雯  | `contracts/examples/draft/request.json`             |
| 006  | DONE | DRAFT 响应样例          |  刘雯  | `contracts/examples/draft/response.json`            |
| 007  | DONE | REPAIR 请求样例         | 姚睿哲 | `contracts/examples/repair/request.json`            |
| 008  | DONE | REPAIR 响应样例         | 姚睿哲 | `contracts/examples/repair/response.json`           |
| 009  | DONE | 查询任务样例            | 姚睿哲 | `contracts/examples/job_query.json`                 |
| 010  | DONE | 失败输入和校验脚本      | 王师师 | `contracts/{negative,validate.py}`                  |
| 011  | DONE | ADR：异步任务模型       |  郑悫  | `design/adr/B07-ADR-0001-async-job-model.md`        |
| 012  | DONE | ADR：产物传递与可追溯性 |  郑悫  | `design/adr/B07-ADR-0002-artifact-passing.md`       |
| 013  | DONE | AI_USAGE.md             | 王师师 | `design/AI_USAGE.md`                                |
| 014  | DONE | 交换契约样例            | 王师师 | `contracts/examples/{full-check,incremental-check}` |
| 015  | DONE | 交换决定与未决追踪      | 王师师 | `design/backlog.md` `design/adr/PAIR07-ADR-*.md`    |

---

## E3 - 并行测试基线

| 编号 | 状态 | 任务                                | 负责人 | 产物                                                   |
|------|------|-------------------------------------|:------:|--------------------------------------------------------|
| 001  | DONE | DRAFT 样本项目与两层成功判据        |  郑悫  | `fixtures/draft/{main.c,Makefile,README.md}`           |
| 002  | DONE | DRAFT 失败样例                      |  郑悫  | `fixtures/draft/Dockerfile.broken`                     |
| 003  | DONE | DRAFT 参考成功                      |  郑悫  | `fixtures/draft/Dockerfile.reference` `evidence/draft` |
| 004  | DONE | MDFixer 固定 MD 报告与 Makefile     | 王师师 | `fixtures/md-fixer`                                    |
| 005  | DONE | MDFixer 四种声明风格与参考 Patch    | 王师师 | `fixtures/md-fixer/styles`                             |
| 006  | DONE | MDFixer 行为验证与无效候选拒绝/恢复 | 姚睿哲 | `evidence/md-fixer`                                    |
| 007  | DONE | 共同信息与失败记录                  |  刘雯  | `scripts` `fixtures/README.md`                         |

---

## E4 - 可重复工程环境

| 编号 | 状态 | 任务                   | 负责人 | 产物                                               |
|------|------|------------------------|:------:|----------------------------------------------------|
| 001  | DONE | 服务骨架与命令行入口   |  郑悫  | `services/draft/draft/{cli.py,smoke.py}`           |
| 002  | DONE | 依赖声明与锁文件       |  郑悫  | `requirements-dev.in` `requirements-dev.lock`      |
| 003  | DONE | 环境变量样例与忽略规则 |  郑悫  | `.env.example` `.gitignore` `.dockerignore`        |
| 004  | DONE | 服务 Dockerfile        |  刘雯  | `services/draft/Dockerfile`                        |
| 005  | DONE | Compose 运行配置       |  刘雯  | `compose.yaml`                                     |
| 006  | DONE | 环境自检脚本           |  刘雯  | `scripts/doctor.py`                                |
| 007  | DONE | 密钥扫描脚本           | 姚睿哲 | `scripts/secret_scan.py`                           |
| 008  | DONE | 一键命令 Makefile      | 姚睿哲 | `Makefile`                                         |
| 009  | DONE | 服务单元测试           | 王师师 | `services/draft/tests/{test_cli.py,test_smoke.py}` |
| 010  | DONE | 运行验证与证据归档     | 王师师 | `work/<timestamp>/`                                |

---

## E5 - DRAFT 复现

| 状态 | 负责人 |
|------|:------:|
| DONE |  刘雯  |

#### 任务

- 复用 E3 fixtures/draft 样例，手动复现初始构建失败
- 构造包含失败日志与当前 Dockerfile 的修复提示词，保存原始回复
- 提取候选 Dockerfile，人工挑选候选并记录选择依据
- 重复直到构建成功，保留构建与验证日志

#### 产物

```
evidence/e5/
├─── inputs/            # 复用 E3 样例
├─── candidates/        # 候选 Dockerfile
├─── logs/
│   ├─── build-broken.log   # 初始失败日志
│   ├─── build-01.log       # 构建日志
│   ├─── verify-01.log      # 验证日志
│   └─── ...
└─── report.md          # 实验报告，包含提示词与回复、选择依据
```

---

## E6 - DRAFT MVP

| 编号 | 状态 | 任务                                                                  | 负责人 | 产物                                |
|------|------|-----------------------------------------------------------------------|:------:|-------------------------------------|
| 001  | DONE | 扩展环境变量样例：LLM API 地址、密钥、模型                            |  郑悫  | `.env.example`                      |
| 002  | DONE | 可注入的 LLM 适配层：读取 API 配置、发送提示词、返回原始回复          |  郑悫  | `services/draft/draft/llm.py`       |
| 003  | DONE | 构建指定 Dockerfile，采集退出码与日志，成功时返回镜像 ID              | 姚睿哲 | `services/draft/draft/docker.py`    |
| 004  | DONE | 运行构建出的镜像，检查退出码与预期输出，记录验证结果                  | 姚睿哲 | `services/draft/draft/verify.py`    |
| 005  | DONE | 使用当前 Dockerfile、该轮失败日志与项目 README 生成完整提示词         | 姚睿哲 | `services/draft/draft/prompt.py`    |
| 006  | DONE | 从回复中提取候选 Dockerfile，校验必要指令并选择                       | 姚睿哲 | `services/draft/draft/candidate.py` |
| 007  | DONE | 自动修复循环，直到成功或达到上限                                      | 姚睿哲 | `services/draft/draft/pipeline.py`  |
| 008  | DONE | 汇总自动修复循环的每轮结果，创建 work/<timestamp>/ 并写入 result.json | 姚睿哲 | `services/draft/draft/result.py`    |
| 009  | DONE | 扩展 DRAFT CLI，增加自动修复运行子命令                                | 姚睿哲 | `services/draft/draft/cli.py`       |
| 010  | DONE | 在 fixtures/draft 上执行一次完整自动修复                              |  郑悫  | `work/<timestamp>/`                 |

---

## E7 - DRAFT 验证

| 编号 | 状态 | 任务                                                           | 负责人 | 产物                                     |
|------|------|----------------------------------------------------------------|:------:|------------------------------------------|
| 001  | DONE | 实现 fake LLM 测试替身，按预置候选回复模拟模型输出，供测试注入 |  郑悫  | `services/draft/tests/fake_llm.py`       |
| 002  | DONE | 覆盖正常修复路径，验证从初始失败到候选成功                     | 姚睿哲 | `services/draft/tests/test_pipeline.py`  |
| 003  | DONE | 覆盖无效候选，验证改动 CMD 或缺少必要指令的候选                | 姚睿哲 | `services/draft/tests/test_candidate.py` |
| 004  | DONE | 覆盖候选构建失败，验证该轮不进入运行验证                       | 姚睿哲 | `services/draft/tests/test_pipeline.py`  |
| 005  | DONE | 覆盖输出不符，验证运行输出不匹配时该轮失败并继续下一轮         | 姚睿哲 | `services/draft/tests/test_pipeline.py`  |
| 006  | DONE | 覆盖运行超时，验证超时后终止并清理运行容器                     | 王师师 | `services/draft/tests/test_pipeline.py`  |
| 007  | DONE | 运行全部测试与场景，汇总通过情况和退出码                       | 王师师 | `scripts/run_e7_gate.py`                 |
| 008  | DONE | 接入 GitHub Actions，在提交和 PR 上运行 E7 门禁并归档结果      |  郑悫  | `.github/workflows/e7-quality-gate.yml`  |
| 009  | DONE | 配置 main 分支保护，将 E7 门禁设为必需检查                     |  郑悫  | -                                        |
| 010  | DONE | 归档 E7 运行证据                                               |  郑悫  | `evidence/e7/<timestamp>/`               |

---

## E8 - MDFixer 复现

| 状态 | 负责人 |
|------|:------:|
| DONE | 王师师 |

#### 任务

- 复用 E3 的 md-fixer 样例与固定 MD 报告，确认报告与样例版本一致
- 人工定位缺失依赖的声明位置，按原声明风格补入 Makefile
- 对比修复前后的程序输出与增量重建行为，确认未修复时漏重建、修复后自动重建
- 整理修复位置、依据与验证结果，写入复现实验报告

#### 产物

```
evidence/e8/
├─── inputs/        # 复用 E3 样例与固定 MD 报告
├─── fixed/
│   └── Makefile        # 人工修复后的 Makefile
├─── logs/
│   ├─── before.log     # 修复前运行与增量重建
│   └─── after.log      # 修复后运行与增量重建
└─── report.md      # 实验报告，包含修复位置与依据
```

---

## E9 - MDFixer MVP

| 编号 | 状态 | 任务                                                                                | 负责人 | 产物                                             |
|------|------|-------------------------------------------------------------------------------------|:------:|--------------------------------------------------|
| 001  | DONE | 服务骨架与命令行入口                                                                |  郑悫  | `services/md-fixer/mdfixer/cli.py`               |
| 002  | DONE | Makefile 解析与声明图构建                                                           | 姚睿哲 | `services/md-fixer/mdfixer/makefile.py`          |
| 003  | DONE | 声明风格识别：直接、宏、混合、隐式                                                  | 姚睿哲 | `services/md-fixer/mdfixer/style.py`             |
| 004  | DONE | MD 报告校验与错误定位：只消费 MISSING，校验提交与字段，定位目标与缺失依赖           | 姚睿哲 | `services/md-fixer/mdfixer/report.py`            |
| 005  | DONE | 前置拒绝与源项目保护：旧报告、不安全路径、不支持目标                                | 姚睿哲 | `services/md-fixer/mdfixer/guard.py`             |
| 006  | DONE | 显式声明补丁生成：只补 MISSING，保留 REDUNDANT 与原风格，生成补丁与计划，不写源项目 | 姚睿哲 | `services/md-fixer/mdfixer/{patch.py,plan.py}`   |
| 007  | DONE | 隐式声明补丁生成：简单模式规则生成 .d 方案，复杂规则交由 LLM                        | 姚睿哲 | `services/md-fixer/mdfixer/{implicit.py,llm.py}` |
| 008  | DONE | 单元测试：解析、风格、报告校验、补丁、拒绝与源项目保护                              | 姚睿哲 | `services/md-fixer/tests/`                       |
| 009  | DONE | 运行证据：在四种样例风格上生成补丁与计划，保存命令、输入与结果                      |  郑悫  | `evidence/e9/<timestamp>/`                       |

---

## E10 - MDFixer 验证

| 编号 | 状态 | 任务                                                                               | 负责人 | 产物                                                                        |
|------|------|------------------------------------------------------------------------------------|:------:|-----------------------------------------------------------------------------|
| 001  | DONE | 独立沙箱与补丁应用：复制项目副本，执行应用检查并应用候选补丁                       |  刘雯  | `services/md-fixer/mdfixer/sandbox.py`                                      |
| 002  | DONE | 构建与程序验证：clean 构建、运行程序、检查输出                                     |  刘雯  | `services/md-fixer/mdfixer/build.py`                                        |
| 003  | DONE | 增量重建与重检：修改头文件后不 clean 构建，检查重建与 MISSING 消除，保留 REDUNDANT |  刘雯  | `services/md-fixer/mdfixer/recheck.py`                                      |
| 004  | DONE | 接受与写回：全部检查通过后写回源项目并记录结果                                     |  刘雯  | `services/md-fixer/mdfixer/accept.py`                                       |
| 005  | DONE | 拒绝与回滚：覆盖测试拒绝与补丁拒绝，确认源文件保持不变                             |  刘雯  | `services/md-fixer/mdfixer/rollback.py`                                     |
| 006  | DONE | 验证入口与场景编排：正常接受、测试拒绝、补丁拒绝                                   |  刘雯  | `services/md-fixer/mdfixer/gate.py`                                         |
| 007  | DONE | 端到端测试与门禁汇总：运行三类事务，汇总检查结果与退出码                           |  刘雯  | `services/md-fixer/tests/test_e2e.py` `services/md-fixer/mdfixer/result.py` |
| 008  | DONE | 接入 CI：离线运行 E9 单元测试与 E10 端到端验证，归档结果                           |  郑悫  | `.github/workflows/e8e10-quality-gate.yml`                                  |
| 009  | DONE | 配置 main 分支保护：将 E10 门禁设为必需检查，确认失败阻止合并、修复后恢复通过      |  郑悫  | -                                                                           |
| 010  | DONE | 归档 E10 运行证据                                                                  |  郑悫  | `evidence/e10/<timestamp>/`                                                 |

---

## E11 - 轨道内集成

| 编号 | 状态 | 任务                                 | 负责人 | 产物                                                                                            |
|------|------|--------------------------------------|:------:|-------------------------------------------------------------------------------------------------|
| 001  | DONE | DRAFT 契约驱动服务与 HTTP 入口       |  郑悫  | `services/draft/draft/{service_runner.py,api.py,job_store.py}`                                  |
| 002  | DONE | DRAFT 独立镜像、compose 与一键部署   |  郑悫  | `deploy/draft/compose.yaml` `scripts/deploy/deploy-draft.sh`                                    |
| 003  | DONE | MDFixer 契约驱动服务与 HTTP 入口     |  郑悫  | `services/md-fixer/mdfixer/{service_runner.py,api.py,job_store.py}`                             |
| 004  | DONE | MDFixer 独立镜像、compose 与一键部署 |  郑悫  | `services/md-fixer/Dockerfile` `deploy/mdfixer/compose.yaml` `scripts/deploy/deploy-mdfixer.sh` |
| 005  | DONE | 公网入口、Basic Auth 与用户管理 CLI  |  郑悫  | `scripts/admin/b07_users.py`                                                                    |
| 006  | DONE | 服务单元与契约测试                   |  郑悫  | `services/draft/tests/test_service.py` `services/md-fixer/tests/test_service.py`                |
| 007  | DONE | 建立集成输入                         |  郑悫  | `fixtures/e11/`                                                                                 |
| 008  | DONE | 集成测试脚本                         |  郑悫  | `scripts/e11/`                                                                                  |
| 009  | DONE | 归档运行证据                         |  郑悫  | `work/e11/<timestamp>/`                                                                         |

## E12 - 接口联调

- 联调由 A07 组完成，已向其提供服务调用方式。

## E13 - 交叉测试与质量门禁

| 状态 | 负责人 |
|------|:------:|
| 已完成 | 姚睿哲 |

#### 任务

- 准备真实项目样例，登记仓库 URL、完整 SHA、请求文件和预期结果
- 测试 A07 的 BuildChecker 与 EChecker，发现问题时随 Issue 提交样例和日志
- 接收 A07 对 DRAFT 与 MDFixer 的交叉测试，按 Issue 修复并提交关联 Issue 的 PR
- 用同一用例复测，双方签收，汇总质量门禁结论

#### 进展

- B07 调用 A07 的 BuildChecker 和 EChecker，全量、增量复测通过。[A07 #19](https://github.com/jkiuiui0058/DevOps-A07/issues/19#issuecomment-7303069526)
- A07 的首轮互测验证了 DRAFT 构建，并发现 MDFixer 误拒绝正确补丁。MDFixer 已改为按请求的 `recheck.expected_output` 校验增量输出。构建或运行验证超时会标记为 `TIMED_OUT`，在 Linux 上终止进程组并清理验证目录。[A07 首轮报告](https://github.com/jkiuiui0058/DevOps-A07/tree/30a025e6ff9776e6694f9ba660af23287cd11b7f/E13/241098114) · [B07 #54](https://github.com/Cedar-bog/DevOps-B07/issues/54)
- 修复上线后，A07 校准样例和 B07 运费样例用原输入复测通过，输出分别为 `27` 和 `21`，两项补丁均被接受。#54 已关闭，#55 已合并到 `main`，合并提交 `ceee122` 的 E7 和 E10 检查均通过。[PR #55](https://github.com/Cedar-bog/DevOps-B07/pull/55) · [CI 检查](https://github.com/Cedar-bog/DevOps-B07/commit/ceee122d2a2916ff8ee63911eab6a16854fba84b/checks)
- C1–C8 检查、部署扫描和复测证据已归档到 `B07-E13-evidence.zip`。本次作业按双方互测、上线复测和 CI 结果结项。A07 的额外签收与教师隐藏测试摘要不列入本次作业的结项条件。

#### 产物

```
work/e13/
├─── exchange/        # 样例、SHA、请求与预期结果
├─── test-a07/        # 对 A07 服务的测试结果
├─── test-b07/        # A07 对 B07 服务的测试结果
└─── gate/            # 复测结果、Issue/PR 记录与签收结论
```

- （如有）对本组项目的修复

## E14 - 集成候选发布

| 状态  | 负责人 |
|-----|:---:|
| 已完成 | 刘雯  |

#### 任务

- 从 E13 通过状态确定候选提交，核对 CI 与阻断缺陷
- 固定四服务 compose、镜像 digest、健康检查与资源边界
- 用真实项目跑五阶段端到端，核对产物哈希与证据链
- 注入超时、坏补丁、单服务不可用，验证故障隔离与恢复
- 整理 Release Notes、已知问题与回退步骤，在验收提交打 RC 标签

#### 产物

```
work/e14/
├─── candidate/       # 候选 SHA 与 CI 检查
├─── deploy/          # 四服务配置、镜像与健康检查
├─── e2e/             # 五阶段请求、结果与日志
├─── faults/          # 故障注入与恢复记录
├─── release/         # Release Notes、已知问题与回退步骤
└─── final/           # RC 标签与验收归档
```

## 项目报告与汇报

| 编号 | 状态                | 任务          | 负责人 | 产物                          |
|------|-------------------|---------------|:---:|-------------------------------|
| 001  | 已认领               | 收集整理项目证据 | 刘雯  | `work/` `evidence/`           |
| 002  | 初稿已完成(E14联调结果待补充) | 完成项目报告  | 王师师 | `DevOps 课程期末项目报告.pdf` |
| 003  |                   | 进行汇报      |     | -                             |
