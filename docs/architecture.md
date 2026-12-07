# 架构与边界

## 数据流
模型原始基线 + 部署选择 + 参数增量 + 实验定义 → 离线校验/生成 → 审阅产物。
后续才是：显式授权部署 → 就绪检查 → 测试负载 → 原始运行证据 → 结果分析。

## 六个独立维度
1. models：模型及不可随实验修改的版本基线。原脚本保存模型/量化/TP/EP参数，不全量翻译成配置。
2. deployments：单机或PD的逻辑角色组合。目前只实现300B两种PD选择；instances是描述信息，尚未驱动远端部署，Store数量与目标映射须现场确认。
3. overlays：按角色指定env/CLI增量，兼容部署白名单。source.conf只为审计来源，生成读取profile.json；不是另一个完整conf系统。当前shell适配器只覆盖已审阅的命令形态。
4. workloads：长文档、多轮、准确性等负载接口，不能为每个模型复制一套压测工具。目前仅定义契约。
5. experiments：组合以上维度，未来包含负载参数、冷/热模式和失败策略。示例仅用于生成预览，不是执行授权。
6. 输出目录：使用者通过--output-dir指定任意新建/空目录，内含scripts、diffs、inputs、services和manifest.json。默认在项目log下创建唯一时间目录。框架完全不感知任务/case/run分级，不创建对应层级；层级归台账管理。services仅为未来日志预留，当前没有执行逻辑。旧artifacts是历史预览，不再是新多实例生成的默认出口。

## 代码职责
catalog.py读取引用、校验角色及基线哈希；generation.py生成审阅文件；adapters/shell.py只做有限结构修改；adapters/spark_cookbook.py负责首次导入特定格式cookbook，不用于任意Shell理解。cli.py统一入口，不依赖cwd。

## 后续模块规划（未实现）
- execution：节点/容器传输、组件依赖、启动/停止与就绪检查；权限、清理和复用策略显式化。
- benchmarking：负载适配、进程退出码、超时和结果有效性信号。
- queue：读取实验case列表，失败隔离和恢复记录；不把退出成功等同有效。
- reporting：统一结果字段，区分Warmup/Query、冷/热和目标/实测命中。

不预建这些模块的空实现文件，不声称已有自动资源锁或监控。

## 台账边界
registry/tasks仍是任务README/state/TODO/CASES的唯一正本。框架只接收部署、增量、测试输入和自定义输出路径，不要求任务ID、case编号或run编号，不解析这些层级，也不复制任务状态台账。

## 迁移
旧baseline/profiles/output、旧生成器、测试及同步工具保存于artifacts/legacy/v0_1。旧输出不删除。新预览分别选择双节点/四节点Decode，其余角色脚本必须与旧版生成字节一致。reorganize_once.py是一次性本地迁移记录，不应重复运行；不是日常框架入口。
