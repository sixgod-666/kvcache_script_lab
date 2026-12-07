# 统一配置与执行范围

## 输入
configs/examples/spark300b_long_doc.json为完整结构示例，使用文档地址和占位模型路径，不能当025实际复现配置。

- model/baseline：定位只读模型资产与哈希manifest。
- overlay：公共L4增量引用，兼容范围仍须白名单确认；不自动升级。
- deployment：内联Master/Store/Router、P/D组、members、IP/设备/端口/rank。
- defaults.prefill/decode：env/cli角色默认值。
- group.overrides、member.overrides：本组/本成员覆盖；与旧overrides同选择器重复时拒绝。
- deployment.default_container、group.container、member.container：逐级继承；null明确宿主机；组件独立指定。
- test.execution：host/container/python/tool_path/tool_sha256/output_mount。tool_path是执行环境内的工具路径，需已安装依赖；SHA256在宿主执行前核对。容器路径不会自动传输/挂载。
- test.target：显式base_url（包含工具所需/v1）或endpoint_from=router；请求model必须明确。
- test.parameters：明确单组长文档参数，不展开矩阵；random文本必须明确tokenizer。
- lifecycle：cleanup_owned默认false；readiness_timeout_seconds默认600。

## 处理链
normalize生成内存副本→catalog校验/读基线→实例脚本与覆盖→benchmark参数/argv→保存原始config和归一化输入→生成执行计划。generate无副作用服务器动作；run/bench只有显式--execute才启动进程。

服务启动顺序：Master→Store→同时提交全部P/D成员后等待→Router。每阶段检查已有子进程是否提前退出；模型/Router探测使用模型列表接口，不发推理请求。探针仅为当前适配版本的端口/接口假设，必须用真实运行包验证，不能以TCP监听证明完整分布式健康。

本地fixture闭环证明控制流程，不证明生产性能。实际执行仅本机host的宿主进程；Docker和跨主机均fail-closed。输出映射/容器继承已生成但Docker内进程监督尚未实现。

## 输出
- inputs/config.json：用户原始输入，不改写。
- inputs/experiment.json、deployment.json、overlay.json：归一化配置快照。
- scripts及diffs：完整脚本与基线差异；benchmark.sh与执行计划argv一致。
- log：服务标准输出；服务本身按实例写子目录。
- benchmark：工具工作目录，保留stdout.log、warmup_round.csv、query_round.csv等原件。
- execution_plan.json：计划，不等于执行事实。
- execution.json：阶段事实、返回码、超时、所属服务PID与保留/停止情况。
- 00_all_result.csv：工具唯一JSON摘要和Warmup请求CSV提取；失败/缺失结果明确invalid，未知不填0。原始工具字段raw_前缀完整保留。合法统计不等于答案准确，也不证明目标命中或DFS无驱逐。

未实现：真实GPU试跑、Docker进程监督、多机分发、服务自动恢复、资源锁、队列、监控、清DFS。默认不进行任何重建/清理；执行前仍须当次资源与授权检查。
