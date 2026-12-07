# KVCache Script Lab

用模型原始启动脚本和显式参数包组织KV缓存测试，避免完整的Shell→conf→Shell转换。使用者维护公共服务配置、公共负载配置和item列表；框架生成可审阅、可执行的独立输出包。

**一个item＝一次服务生命周期；一个benchmark＝该服务上的一组负载。** 框架不识别任务/case/run编号，输出路径由使用者指定，任务归属与授权在外部台账维护。

## 当前能力

| 能力 | 状态 |
|---|---|
| 300B P/D基线、env/CLI覆盖、公共配置引用 | 已实现 |
| 精简输出包及start_all/benchmark/stop_all入口 | 已实现；既有两项小规模实际验证通过 |
| 跨24/25/26同名容器的试验执行后端 | 已有指定环境验证，不等于任意集群支持 |
| 每item独立clear/preserve、多benchmark串行、多行CSV | 已实现、本地测试通过；尚未完成该新功能真实验证 |
| 4B历史脚本及单节点2P2D配置 | 已归档/草案；运行适配未完成，不能直接发车 |
| 任意模型、单机非PD、自动资源锁/恢复/监控 | 未实现 |

能力状态记录日期：2026-12-07。真实任务进度以外部台账和原始执行证据为准；本仓库示例不是现场资源状态或授权。

## 最短入口

从项目根目录运行，**不带`--execute`只生成，不连接服务器**：

```bash
python -I src/kvcache_lab/cli.py compact-batch --config configs/batches/026_multi_benchmark_validation.json --state-dir log/my_new_batch_state
```

先复制并修改示例中的全部item.output_dir，使用新的、互不重叠的空目录；示例路径可能已存在，不能直接复用。该命令会按item指定的路径创建产物，并不把产物放入state-dir。

实际执行必须先核验节点、容器、模型/工具依赖、共享挂载、资源与清理授权，再显式使用`--execute`。生成包的顶层Shell本身会执行动作，不再有额外确认开关。详见快速开始。

## 使用文档

1. [快速开始](docs/quickstart.md)：配置、生成、手动入口和批量执行。
2. [配置规范](docs/configuration.md)：字段、作用域、优先级、路径与兼容格式。
3. [执行与缓存](docs/execution-and-cache.md)：服务归属、重建、DFS/flush、失败与断连。
4. [输出与结果](docs/output-and-results.md)：目录、状态、CSV及性能口径。
5. [模型接入](docs/model-onboarding.md)：新模型原件、适配和验证步骤。
6. [代码架构](docs/architecture.md)：主调用链与兼容模块。

模型：[300B](models/spark_300b/README.md) / [4B](models/spark_x2_5_4b/README.md)；工具：[长文档](workloads/long_doc_qa/README.md)。[历史记录](docs/history.md)仅供追溯，不作为现行规范。

## 项目skills

为助手提供按需工作指引，不替代人读文档、不提供操作授权：

- `kvcache-lab-config`：公共配置、item与离线生成。
- `kvcache-lab-model`：原始脚本归档及模型适配。
- `kvcache-lab-run`：获准执行、资源/所属核验、故障恢复。
- `kvcache-lab-results`：日志、原始指标与有效性核验。

见[skill导航](.claude/skills/README.md)。新会话从本项目启动或附加本项目后检查是否发现skills；不保证已有会话立即注册。

## 目录职责

`configs/service`存服务配置，`configs/workload`存负载，`configs/batches`只组合引用；`models`存原始基线，`overlays`存功能增量，`src/kvcache_lab`存执行代码，`tests`存框架测试，`log`及自选路径存产物。根目录一次性导入/同步脚本不是日常入口，运行前需单独审阅。

## 安全与验证

- 不覆盖已生成/启动的输出包；修改公共配置后生成新包，保留原始证据。
- 只停止经PID/starttime/PGID/token核验的本包服务；其他任务占用时暂停。
- clear目前有特定路径白名单，不是任意目录清理能力；配置文件不是清理许可。
- jsc/SSH断连不代表远端失败或停止，先查状态，不重复发车。
- 本地62项既有测试通过不等于真实模型性能验证。1篇文档不能证明12/24并发性能；`valid`不代表答案正确或目标命中达标。

本仓库文档不建立自动监控，也不授权上传、提交或修改服务器。连接规范使用当前可用的环境skill或明确的现场规范，不在仓库保存凭据。
