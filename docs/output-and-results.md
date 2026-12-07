# 输出与结果口径

## 1. 使用者目录

```text
<item.output_dir>/
  config.json
  start_all.sh
  stop_all.sh
  benchmark.sh
  env/
  log/
  benchmark/
    01_<name>/
      stdout.log
      warmup_round.csv
      query_round.csv
      execution.json
      00_all_result.csv
    02_<name>/
  00_all_result.csv
  .internal/
```

新多benchmark格式每负载独立cwd，避免原工具固定文件名覆盖。旧单负载格式原始文件直接在benchmark/，不要强行用新路径解释旧数据。未执行时没有请求CSV、性能汇总是正常的。

config.json保存实际服务/负载快照、引用和哈希；env保存实例变量与只读CLI摘要。修改公共配置不会改变旧包；直接改生成资产会导致启动/测试哈希检查失败。顶层脚本是真执行入口，不是示意命令。

log/controller.log记录批量调用输出，手动直接执行不会自动把终端输出写进这份日志；各服务/benchmark supervisor标准输出另存log/*.stdout.log。服务自己的日志可能位于log/<instance>/，以脚本为准。

## 2. .internal的内容

baseline原件、templates适配模板、scripts实例入口、params CLI数据、runtime辅助工具、framework冻结代码、entry.py、inputs快照、diffs、manifest、execution_plan、package设置/资产哈希。运行中生成ownership、actions.jsonl、owned_started/owned_stopped、cache_cleanup、benchmark_state等证据。

env/log/benchmark在运行时以内部软链接映射到公共目录，不是复制三份。不得删除归属记录或清空.internal来重跑。里面包含可能影响安全停止的PID/starttime/token，不要当临时缓存。

## 3. 状态文件

| 文件 | 含义 |
|---|---|
| state-dir/batch_input.json | 批次原始输入 |
| state-dir/execution.json | 批次和item状态 |
| .internal/execution_plan.json | 计划命令与探针，不代表已执行 |
| .internal/actions.jsonl | 顶层start/bench/stop/clear动作、时间和错误 |
| .internal/benchmark_state.json | 新格式逐负载状态 |
| .internal/ownership/*.json及.exit | 容器内进程身份、退出证据 |
| .internal/owned_stopped.json | 停止返回事实，仍应结合现场资源确认 |
| benchmark/<name>/execution.json | 本次benchmark退出/超时及结果有效性 |

prepared/未创建指标≠failed；not_run必须保留；running/starting/testing不当成最终状态。completed通常代表编排结束，还需查看结果validity和质量限制。jsc exit99不直接对应任何case失败。

## 4. 00_all_result.csv

- benchmark子目录：本负载一行，保留原始工具summary的raw_字段。
- item顶层：每benchmark一行，含name/status/原始结果目录，失败和not_run不省略。
- state-dir：展开所有item的全部benchmark行；不能只取每item第一行。

准备阶段state-dir汇总可含prepared/not_run状态但没有性能；不要称为实测结果。生成失败/未开始没有summary时不编造吞吐0。

| 字段 | 单位/来源 |
|---|---|
| query_input_throughput_tok_s | 工具query_input_throughput；包含缓存输入token |
| query_ttft_s | query_ttft_per_prompt；有效文本样本的TTFT |
| query_e2e_s | query_mean_e2e_s |
| warmup_input_throughput_tok_s | warmup_input_throughput |
| warmup_ttft_s | warmup_round.csv中success_text的ttft平均，不用每请求总耗时替代 |
| target_ratio | 工具hit_miss_ratio；full省略时不能随便补1.0 |
| actual_query_hit | 服务返回缓存token口径，缺失为unknown |
| raw_* | 原工具summary保留字段，不重算/隐去失败数据 |

缺失值保留unknown，不等于0。空输出没有可靠文本首token时间，不能填0TTFT。JSON summary必须唯一且满足必需schema；不从多个结果挑最好的一行。

## 5. 有效性边界

当前解析检查退出码、超时、必需字段、成功样本、失败/空响应、有限正指标、Warmup TTFT等。valid仅代表这些检查通过，不代表：

- 答案正确或内容质量合格；
- 目标命中已达标或命中一定来自DFS；
- CPU无驱逐、DFS带宽已充分利用；
- 服务所有rank和依赖持续健康。

同item后续负载复用服务与可能已有缓存，必须单列Warmup/Query与冷热口径。不能把缓存输入吞吐直接当GPU算力或存储带宽；1篇文档不形成12/24实际并发性能对照。比较实验先核对版本、拓扑、文档/seed、缓存构造、输出及计时口径。

本文件只规定核验方法，不授权补跑、停止服务、修改原始CSV或对外发布结果。
