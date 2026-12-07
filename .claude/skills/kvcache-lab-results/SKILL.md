---
name: kvcache-lab-results
description: 查询或核验kvcache_script_lab测试进度、原始日志和00_all_result.csv，比较Warmup/Query、目标/实测命中及同服务多benchmark冷热影响时使用。用户问测试完成了吗、结果是否有效、某项失败原因或性能对照时触发；不自动补跑、清理、停止服务或发布结果。
---

# 结果与有效性核验

## 阅读

读取docs/output-and-results.md；涉及缓存和断连再读docs/execution-and-cache.md。定位用户实际输出目录/台账证据，不由模型名或旧聊天拼run路径。需要远端查询时先当前连接规范和只读身份核验，权限/连接失败停止，不绕过。

## 核对顺序

1. config.json及引用/hash、最终env/params明确本轮条件；公共当前配置不反写历史。
2. state-dir/execution.json、actions.jsonl、benchmark_state核对计划/实际阶段；prepared/running、not_run、failed、blocked、completed分开。
3. ownership/退出文件、owned_started/stopped和当前必要进程证据：客户端退出、health200或stop返回不直接证明所有资源已释放。
4. 每benchmark独立stdout与warmup_round/query_round原始CSV、唯一JSON摘要；旧单负载路径与新多负载路径区别读取。
5. 比对item顶层和整批00_all_result.csv是否保留全部负载、失败/未执行，不能只取每item第一行。

## 指标原则

- Warmup和Query分列，输入吞吐tok/s、TTFT/E2E秒、TPOT/ITL按原工具单位；来源不明确不换算或猜填。
- Warmup TTFT来自原始成功文本请求的ttft，不用每请求总耗时代替。
- 空输出TTFT不填0，缺失指标unknown不等于0；退出0或HTTP200不足以证明有效。
- full省略ratio与0.99部分前缀、99:1数量比例分清；目标命中不当实测，命中来源未核不称DFS达标。
- 同item共享服务和前序缓存，第二个benchmark不称独立冷跑；preserve重建不等于保留所有CPU/GPU池。
- 输入吞吐含缓存token，不直接等价GPU计算或DFS带宽；1文档不能比较12/24实际并发性能。
- valid仅代表当前解析的样本/错误/数值检查，不代表答案正确、目标命中、无驱逐或rank完整健康。
- 不挑最好结果、不删失败/中断、不把旧功能run替代最新改动验证。多summary/缺schema/协议错留证。

## 输出格式

给出证据时间/来源、逐benchmark状态与条件、Warmup/Query指标、有效性限制、服务停止/缓存证据和原始路径。不同条件/版本先列混杂项再比较；未知明确写未知。原始记录不覆盖；修改汇总先读最新版保留别人更新，台账只按其规定维护。

不因查询自动补跑、重试、停进程、flush/clear或commit/push；skill不会建立监控。若需要修复或实际执行，分别先明确范围，再按config/run指引处理。测试提示见evals/evals.json，未做独立agent评测。
