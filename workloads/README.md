# 测试负载接入契约（规划，未实现）

按负载而非模型分组，例如long_doc_qa、multiturn_mao、accuracy。未来每个适配器明确：工具路径/版本、输入参数与单位、请求模型名和endpoint、容器/节点要求、warmup与query语义、超时/退出码、原始产物及有效性字段。

部署参数归models/deployments，压测长度/文档数/用户数/并发/轮次归实验的workload参数。相同工具尽量复用，不能把原旧框架case逐个改名搬到这里便声称完成适配。

当前没有复制或执行旧benchmark工具；不提供启动命令。后续接入需要真实run对照，验证请求与指标口径一致。
