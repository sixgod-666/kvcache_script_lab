# 代码架构

## 主路径：公共配置引用与可执行包

```text
cli.py compact-batch
  → compact.references()：service/workload引用、itemcache与benchmark列表
  → catalog + configuration：基线哈希、配置归一化、容器继承
  → deployment + overrides：拓扑检查、角色/组/成员覆盖
  → env_package：原件/模板/实例env与CLI增量
  → compact.package()：顶层脚本、.internal冻结代码与配置、资产哈希
  → compact.execute()：cache→start_all→benchmark→stop_all→下一item
      → package_entry.py（输出包内entry.py）
          → distributed.Backend：Docker/SSH、启动/探测/监督/停止
          → multi_benchmark：同服务串行负载、独立ownership/目录
          → results.long_doc：原件解析及逐负载/逐item/批次CSV
```

手动顶层脚本和自动执行共用package_entry入口。已生成包冻结框架源码，不读取开发checkout的新代码或可变公共配置；更新开发目录不改变正在执行的包。

## 模块职责

| 模块 | 职责 |
|---|---|
| cli.py | 解析compact-batch及兼容命令，显式execute |
| compact.py | schema、引用/快照、精简包与item编排、CSV合并 |
| catalog.py / configuration.py | 路径范围、基线/overlay兼容、统一配置/内联覆盖归一化 |
| deployment.py | 已知300B拓扑/端口/设备检查、旧部署文本适配及Router构造 |
| overrides.py | env/cli类型和保护字段、作用域合并、已知数组修改 |
| env_package.py | 未改原件＋一次适配模板＋实例env/CLI，非通用Shell解析 |
| argv_patch.py | token层CLI替换/新增/删除，NUL输出 |
| package_entry.py | 生成包start/bench/stop/clear及归属恢复，动作证据 |
| distributed.py | 控制宿主机docker/明示root SSH，supervisor调用及工具hash、结果采集 |
| supervisor.py | 容器内独立进程组、PID/starttime/token核验、TERM及退出记录 |
| multi_benchmark.py | 同服务健康检查→逐负载执行→多行状态/指标，故障分类 |
| benchmarking/long_doc.py | 当前长文档CLI白名单、类型/target/执行路径检查 |
| results/long_doc.py | JSON唯一摘要和Warmup原始CSV，unknown/invalid保留 |

## 数据边界

- models只存不可随实验修改的基线和版本证据，不把运行日志当源码。
- configs/service维护完整服务条件，configs/workload维护负载，batch只引用并排序。
- overlays是功能增量，不复制模型所有参数；来源conf是审计快照，不再全量sh→conf转换。
- 生成包config及env是快照；.internal保存实现和证据；log和benchmark保存运行原件。
- 外部台账维护任务归属/编号/授权/待办；框架只认识item、benchmark、配置和输出路径。

## 兼容路径

generation.py为旧完整脚本文本输出；workflow.py、execution/为旧本地run/bench；batch.py为旧base＋patch。不要将旧后端的Docker拒绝或lifecycle字段语义直接解释成compact当前行为。artifacts/legacy保留更早代码和产物；根目录一次性导入/部署脚本需独立审阅，不是框架自动步骤。

## 测试与扩展

tests/test_compact.py验证引用/冻结/入口，test_multi_benchmark.py验证新schema、逐item缓存/多行结果和错误屏障；其余test_catalog/deployment/overrides/env_package/batch/supervisor/workflow及legacy测试覆盖兼容能力。当前62项既有本地测试不等于所有Docker/多机故障已验证。

新模型先按[接入规范](model-onboarding.md)，新增模型约束/适配器和假命令测试，不复制通用执行器；新负载新增benchmarking适配和results解析，不让负载自启停服务。没有自动资源锁、监控、任意多容器/单机引擎兼容承诺。
