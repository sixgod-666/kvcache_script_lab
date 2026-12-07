# 历史开发阶段记录

以下为整理前README原文，含过时能力状态和历史阻塞，不作为当前使用规范；请从项目README进入当前文档。保留它是为了不丢失演进记录。

# KVCache Script Lab

目标：支持多模型、多部署方式和多测试负载的KVCache自动化测试，与旧框架的测试目的保持一致；不再要求把完整原始Shell转成conf。当前已实现单文件配置、离线生成与本地宿主进程的执行/就绪/长文档结果闭环；真实模型、Docker和多机尚未集成验证，Docker实际执行暂时拒绝。

## 最新：每item独立DFS策略 + 多benchmark串行（本地通过，真实验证待解阻）

新格式示例`configs/batches/026_multi_benchmark_validation.json`：

```json
{
  "policy": {"on_benchmark_failure": "continue"},
  "items": [{
    "name": "p8_tests",
    "service_config": "configs/service/spark300b_p8.json",
    "cache": "clear",
    "benchmarks": [
      {"name": "c12", "workload_config": "configs/workload/longdoc_64k_1doc_c12.json"},
      {"name": "c24", "workload_config": "configs/workload/longdoc_64k_1doc_c24.json"}
    ],
    "output_dir": "/absolute/new_item_output"
  }]
}
```

每个item是一次服务生命周期：按其cache策略启动前清理一次或保留DFS→start_all→benchmark.sh依次运行全部负载→stop_all。组内benchmark不重启、不清DFS；即使item=clear，后续benchmark仍可能使用前序缓存，不称独立冷跑。需要重新冷跑请另建item。新格式cache必须在item内填写，不接受全局cache与新格式混用；旧单workload格式继续兼容。

每负载原始结果在benchmark/01_<name>、02_<name>等独立目录，单独进程归属/退出记录，避免warmup_round.csv等固定文件名覆盖。item的00_all_result.csv逐benchmark一行，整批汇总保留全部行及not_run。服务健康且benchmark确认退出后才继续；普通无效结果可按策略继续，健康/身份/连接/清理故障暂停后续。benchmark.sh一次只允许提交一次，不能覆盖重跑。

配置和CLI入口仍用compact-batch：

```bash
python -I src/kvcache_lab/cli.py compact-batch --config configs/batches/026_multi_benchmark_validation.json --state-dir /absolute/new_batch_state
```

本地预览log/026_multi_local_preview，两个item各两个benchmark，分别cache clear/preserve。62项测试和58份Shell语法通过。真实试跑尚未开始：新版6文件上传被auto权限拒绝，另发现025/C054的驻留服务占用目标资源；不会停止他人服务或清其缓存。待用户批准传输和资源交接后再实测。旧C003/C004已核验completed，不作为本轮新功能结果。

## 公共配置引用 + 精简可执行包（历史阶段）

日常服务参数只维护configs/service/spark300b_p8.json或spark300b_p24.json；负载维护configs/workload/longdoc_64k_1doc_c12.json或c24.json。批次configs/batches/026_compact_validation.json每项只写name/service_config/workload_config/output_dir，禁止patch内嵌服务参数。P24上限只在被引用服务配置中，组ID明确p0。

```bash
python -I src/kvcache_lab/cli.py compact-batch --config configs/batches/026_compact_validation.json --state-dir /absolute/new_batch_state
# 准备并立即执行需显式追加--execute；真实Linux/容器前置条件仍须现场核验
```

每项输出只有config.json、start_all.sh、stop_all.sh、benchmark.sh、env/、log/、benchmark/和.internal/。00_all_result.csv在实际benchmark后产生。三个顶层脚本可在配置的控制节点通过`bash /absolute/output/start_all.sh`等执行，不依赖cwd或开发checkout；使用冻结在.internal里的代码和输入，仍依赖目标容器、工具/模型路径与共享挂载。配置文件改变不影响已生成包；资产哈希变化时启动/测试拒绝。

start_all不清DFS、不自动接管或复用旧服务；stop_all从本包所有权记录恢复，只停止身份匹配的本轮进程；benchmark不启停服务。batch直接调用相同顶层入口，清DFS是单独受控步骤。每个输出包只允许一次启动，重试需新输出，不覆盖活动配置。运行时.internal内部env/log/benchmark软链接到公共目录以保持原模板路径语义，证据没有删除。

本地预览：log/026_compact_local_preview/C003_compact_p8_c12及C004_compact_p24_c24。新增6测试与原51项全通过，54份Shell语法通过。最新改动对应026/C003、C004，尚未真实运行：新版8文件上传被auto mode拒绝，等待逐项审批；不要引用旧C001/C002已完成结果来声称新包验证成功。

以下章节保留旧版接口和历史阶段，当前状态以上节与任务台账为准。

## 批量顺序重建（旧版历史）

`batch.py`独立展开公共base与items.patch，数组是整项替换而非猜测按索引合并。策略cache明确clear/preserve，每项结束后stop+verify_stopped屏障，停止失败阻塞后续；单benchmark返回failed可在环境正常且完成停止后继续。每项独立env包、原始输入和指标文件，根00_all_result.csv保留pending/failed等状态，不伪造性能。

```bash
# 仅离线展开，不连接服务器、不停止服务、不清理缓存
python -I src/kvcache_lab/cli.py batch --config configs/025_two_item_validation.json --output-dir log/my_batch_preview
```

本次准备：`log/025_two_item_prepared_v2/`，两项分别P8/c12、P24/c24，均65536×1/out1/ratio.99。对应台账025/C051、C052；框架不解释这些编号。当前两项仍pending，未实际执行。

新增supervisor.py记录PID/PGID/proc starttime/唯一token，身份不符或所属进程组退出未完成则拒绝继续；TERM超时不擅自全局kill。distributed.py为控制节点本机Docker+明示SSH目标的试验适配器，仅在独立授权与现场核验后使用，默认generate不调用。真实文件挂载/工具哈希、包版本/设备、rank健康、端口释放及外部dio状态仍需核验；不能把mock通过当Docker生产可用。

**实际测试阻塞**：jsc核验过程中报告会话无响应/重置（exit99），已停止远端操作。P24发现C050遗留服务，用户允许核实D归属且无活动任务后停止，但尚未停止。无清DFS、上传或真实启动。新版多机执行代码尚未经过Linux容器集成验证，不建议未经审查直接--execute。旧run/bench Docker拒绝机制仍保留，batch是单独试验入口。

本轮新增6项batch mock测试、4项supervisor身份保护mock测试，连同41项既有测试共51项通过；两项48份Shell（含基线）语法通过。不声称已完成实际两轮重启验证。

## 试验模式：env参数包

```bash
python -I src/kvcache_lab/cli.py generate --config configs/examples/spark300b_long_doc.json --script-mode env-package --output-dir log/my_env_preview
```

首份预览：log/demo_env_package_v1。baseline/原始脚本字节不变；templates/为首次加hook的角色脚本；env/<实例>.sh集中环境变量；params/<实例>.json集中CLI变化；scripts/<实例>.sh为短启动入口。两个P共用同一模板，分别加载自己的参数。Router仍按组列表生成，不伪装成原始脚本。

模板初始化后加载env使rank/派生变量使用本次值，参数数组前再次加载以覆盖原脚本固定赋值；readonly变量覆盖拒绝。CLI在数组生成后由Python标准库辅助工具按argv修改，通过NUL传递，不使用eval；辅助工具失败即停止，不启动服务。目标需要Python3和支持mapfile -d的Bash。

该模式当前仅generate，不接入run/bench，也不生成压测脚本；旧inline模式保持不变。当前仅新增4项测试（含八组独立参数包、不串值、合成Shell字面量安全与辅助失败拦截），连同旧37项共41项通过。

### 连续8组测试的重启要求

每组从公共基线独立生成到不同输出目录，禁止覆盖正在使用的env/params；下次重启必须调用下组自己的scripts入口。不能因端口健康自动复用旧进程，不允许把重新source环境当成已重启。重启与清DFS分别授权和配置。

目前只验证八份包的参数隔离，尚未实现批量队列、Docker/跨机归属停止与自动重启，因此不能说已能自动跑8组。后续执行器需：保存本组结果→确认所属进程并停止→确认端口释放→加载下组参数包启动→就绪→测试；停止失败则阻塞后续，不全局kill。

## 最新入口：单文件配置与长文档

只编辑`configs/examples/spark300b_long_doc.json`：内联deployment维护IP/卡号/端口、defaults维护角色参数、组/成员overrides紧邻部署成员，test维护benchmark参数与执行环境。旧格式仍兼容，以下旧章节仅作历史接口参考。

容器继承：deployment.default_container→组container→成员container；Master/Store/Router可独立覆盖；null代表宿主机，空字符串拒绝。test.execution.container独立指定。output_mount表示本次整个输出目录在容器内的可见绝对路径，必须由使用者提供真实挂载，框架不创建挂载。

```bash
# 仅生成完整计划（不会启动任何服务）
python -I src/kvcache_lab/cli.py generate --config configs/examples/spark300b_long_doc.json --output-dir log/preview_new
# 以下不带--execute也只生成；仅对已准备好的单机宿主机配置使用
python -I src/kvcache_lab/cli.py run --config /absolute/local_config.json --output-dir /absolute/new_output --execute
# 已有服务，仅运行benchmark，不启停服务
python -I src/kvcache_lab/cli.py bench --config /absolute/local_config.json --output-dir /absolute/new_bench --execute
```

示例含文档IP、容器与模型占位路径，只能预览，不能直接执行。run/bench真实执行要求本机host、container=null、已安装工具的绝对tool_path及匹配tool_sha256；不安装依赖。不支持远端传输、SSH或jsc，跨节点执行前拒绝。Docker目前可生成命令/执行计划，但因容器内进程所有权与超时清理尚未闭环，--execute会拒绝，不能宣称容器执行已完成。

输出包括inputs/config.json原始输入、归一化快照、scripts/benchmark.sh、log/、benchmark/、execution_plan.json；执行时另有execution.json和00_all_result.csv。CSV保留原始summary字段并提取Query吞吐/TTFT/E2E及Warmup吞吐/TTFT（来自原始请求CSV），缺失指标unknown；失败或空响应标invalid，不以HTTP200或退出0证明有效。未执行不会创建结果CSV。

默认保留本轮服务，不停止他人进程；lifecycle.cleanup_owned=true仅清理本轮可核验宿主子进程组。无DFS清理、重启、换包。测试夹具只启动临时HTTP CPU服务与合成结果工具，37项测试通过不代表真实模型性能验证。新预览：log/demo_unified_longdoc_v1。

### 当前TODO
- [x] 单文件、容器继承、长文档命令、本地进程闭环、统一CSV及失败记录。
- [ ] Docker进程监督与归属清理、真实Linux/GPU/容器验证。
- [ ] 多机传输与分布式执行、队列、真实025条件迁移，均未实施。
- [ ] 检查并补齐就绪探针与实际运行包端口/接口的兼容性。
- [ ] 先前远端上传权限拒绝仍保留，未重试。

详见docs/unified-config.md。旧章节中“尚未实现”的描述以本节最新范围为准。

## 目录导航

| 目录 | 职责 |
|---|---|
| `models/<模型>/baselines/<版本>/` | 原始cookbook、角色脚本、来源哈希；不放运行日志 |
| `models/<模型>/deployments/` | 选择基线与部署角色；不复制全部模型参数 |
| `overlays/<功能>/` | L4等独立环境变量/CLI增量及兼容范围 |
| `workloads/` | 测试负载接入规范；目前没有压测执行实现 |
| `experiments/` | 组合模型、部署和增量；examples仅为预览示例 |
| `src/kvcache_lab/` | 通用catalog、生成器及有限Shell适配器 |
| `tests/` | 单元与迁移一致性测试 |
| `artifacts/previews/` | 可重新生成的完整Shell、diff和manifest |
| `artifacts/legacy/` | 旧原型、旧输出和被阻止的同步工具原件；不作为入口 |
| `docs/` | 架构与模型接入说明 |

## 输出命名约定

新生成的服务日志目录统一为`<output-dir>/log/`，脚本中的LOG_DIR指向`../log/<实例>`。旧预览保持历史原样，不批量重写。未来统一指标文件为`<output-dir>/00_all_result.csv`；当前结果提取与测试执行尚未实现，不生成空CSV或伪造指标。压测原始证据后续保存在benchmark/，不被汇总CSV替代。下文旧版预览的services描述仅说明历史布局。

## 通用参数覆盖

在experiment输入中增加`overrides`，不改原始基线。支持`roles`（prefill/decode）、`groups`（p0/d0等）、`instances`（decode_d0_rank1等）；优先级：基线→L4→部署→角色→组→成员。每层按env/cli键合并。

```json
"overrides": {
  "groups": {
    "p1": {
      "cli": {"max-running-requests": "8"},
      "env": {"MOONCAKE_DFS_BATCH_READ_THREADS": "16"}
    }
  },
  "instances": {
    "decode_d0_rank1": {
      "env": {"KVCACHE_LAB_EXAMPLE_LABEL": "decode rank 1 only"}
    }
  }
}
```

完整示例：`experiments/examples/spark300b_multi_pd_overrides.json`。生成：

```bash
python -I src/kvcache_lab/cli.py generate --experiment experiments/examples/spark300b_multi_pd_overrides.json --output-dir log/my_override_preview
```

首份产物：`log/demo_overrides_v1/`。查看diffs以及manifest的effective_overrides，inputs保留完整输入。

env仅接受字符串并按字面量引用，不执行变量或命令展开。CLI键不带`--`：字符串表示单值、非空字符串数组表示多值、JSON true表示裸flag、null删除flag。JSON false拒绝；传递字面false使用字符串`"false"`。非白名单运行参数仍需使用者核对运行包支持。

仅支持已适配P/D的SERVER_ARGS单行参数结构；重复/复合参数、unset冲突或未知作用域报错。IP/卡号/端口/rank/并行拓扑等部署管理字段禁止通过覆盖层修改，仍须在deployment或新基线处理。本功能不是任意Shell解释器；未实现环境变量删除。失败在写输出前报告。新增7项覆盖测试加原16项均通过。

## 多P/多D与自定义输出（新版）

框架不感知任务/case/run层级。使用者自行选择输出路径，任务归属只在外部台账管理。

```bash
python -I src/kvcache_lab/cli.py generate --experiment experiments/examples/spark300b_multi_pd.json --output-dir "D:/my_test_logs/preview01"
```

--output-dir/--output相对路径按当前工作目录解析；省略则写入项目log/<唯一时间目录>。输入experiment相对路径仍按项目根目录解析。拒绝非空输出，不覆盖上次脚本。每次调用基于原始脚本生成一次完整快照，不在产物上重复叠加。

示例：`models/spark_300b/deployments/example_multi_pd.json`，使用192.0.2.*文档示例IP，不代表真实部署。groups列表区分独立P/D组与组内rank，成员设置host、service_ip、device_ids、port；P配置bootstrap_port。组配置device_env与dist_port。当前基线支持单节点P、双节点/四节点D，每成员八张可见卡；不自动推导或缩减TP/EP。device_ids是目标进程可见设备编号，不自动换算宿主机/容器设备。支持多D组；同host卡号重叠、端口冲突和不连续rank会拒绝。

首份新结果：`log/demo_multi_pd_v1/`，包含scripts/、diffs/、inputs/、services/与manifest.json；services目前为空，没有实际服务日志。按实例生成7份脚本，Router只登记每个D组rank0。分发需保持scripts与services相邻布局；Router重复后端flag及设备环境需实际运行包验证。

测试：`python -I tests/test_deployment.py`。新增4项测试、原有5+7项测试通过，7份生成Shell语法通过。当前仅离线预览，未启动/部署/清理。

## 查看早期首版（兼容历史）

- `artifacts/previews/spark300b_l4_dp16ep16/`：双节点Decode方案。
- `artifacts/previews/spark300b_l4_dp16ep32/`：四节点Decode方案。
- 每份只含一个选定Decode，使用统一文件名`decode.sh`。从`prefill.diff`开始审阅。

## 生成命令

从项目根目录运行（也可给CLI绝对路径；配置相对路径始终以项目根解析）：

```bash
python -I src/kvcache_lab/cli.py generate --experiment experiments/examples/spark300b_l4_dp16ep16.json --output artifacts/previews/my_new_preview
python -I tests/test_catalog.py
python -I artifacts/legacy/v0_1/tests/test_generate.py
```

输出目录必须不存在或为空，不覆盖已有预览。无需安装第三方库。

## 已实现 / 尚未实现

已实现：模型与部署选择、独立L4 JSON增量、有限Shell修改、来源哈希、完整脚本/diff/manifest、两套300B预览。

尚未实现：部署执行器、单机/其他模型实际适配、benchmark运行、队列调度、结果汇总、资源锁及监控。目录可扩展不代表上述能力已存在。

## 当前预览限制

DFS根仍是`__DFS_CACHE_ROOT__`；Master/Store依赖外部LOG_DIR；Router地址与P/D默认地址不同；包兼容性和存储接入完整性未验证。临时MOONCAKE_EXT_DIR默认排除，可选观测参数未自动启用。禁止把静态检查通过当成可部署验证。没有启动服务或清理缓存。

## TODO

- [x] 目录分层与旧版归档；正式生成不再读取conf。
- [x] 两套部署独立预览及一致性测试。
- [ ] 用户审阅目录与生成结果。
- [ ] 确认DFS路径、节点/容器、端口、LOG_DIR和运行包兼容性。
- [ ] 后续讨论测试负载、队列及执行接口。
- [ ] 远端创建/同步/验证：前轮上传被权限拒绝，本轮未重试，远端仍未建立。

详见`docs/architecture.md`、`docs/model-onboarding.md`。旧入口已迁入`artifacts/legacy/v0_1/`，旧生成器依旧可用于历史测试，但不要运行其中同步工具。
