# 执行、缓存与恢复

## 1. 正常生命周期

一个item先根据cache执行独立清理步骤，再调用start_all.sh→benchmark.sh→stop_all.sh。多个benchmark共用本item服务；下一个item须在停止/端口释放检查通过后重建。手动顶层脚本与compact.execute共用package_entry和Backend，不是两套命令实现。

启动依赖：Master→Store→发起所有P/D成员再等待→Router。Backend当前就绪循环每阶段期限约1800秒；并非service里的lifecycle.readiness_timeout一定控制这条执行路径。进程status检查及HTTP/TCP探针只代表现有实现门槛，不能保证scheduler、所有rank、存储挂载完整健康；生产发车还需实际日志与服务状态核对。

## 2. 启动前检查

确认控制节点身份、主机/服务IP、容器、GPU/卡号、共享目录、模型/模板/source脚本、运行包、工具SHA256及端口。不得凭高显存低计算判僵尸。不同容器可能共享卡、端口、IPC；冲突必须确认归属，不能按名称清场。

展示本次实际顺序、服务配置引用/最终P-D映射、benchmark长度/篇数/并发/ratio、DFS处理、总数、结束点与失败策略。只查询配置不构成启动许可；用户明确启动且范围无变化，无需形式性重复确认。

## 3. 缓存语义

| 操作 | 实际作用 | 不能推断 |
|---|---|---|
| item cache=clear | item服务启动前清一次指定DFS根内容 | 每个benchmark都是独立冷跑 |
| item cache=preserve | 不主动清DFS；item间仍重建服务 | 保留了前轮所有内存/显存缓存 |
| 同item下一benchmark | 服务不重启，默认不删DFS | 与前一负载缓存相互独立 |
| flush_after_warmup | 工具向目标服务请求flush | 一定只清显存、或已经清DFS |
| remove_all(force=True) | 另一个工具包的对象层操作 | 当前框架已有该功能或有执行授权 |

当前distributed.ALLOWED_CACHE限定`/mnt/DFS_test4/yb_space/dfs_300B_14`，拒绝不符/符号链接根/解析变化。该硬编码是实现限制，不是所有项目使用者的清理授权。4B路径不在支持范围，不能改用300B路径绕过。清理前本item active必须为空且端口释放；仍需核验其他任务没有使用该根。

不要在存活Master服务中手工删除DFS文件，文件与元数据可能不一致；当前批量clear设计在服务外执行。K3 remove_all经验需要按实际模型/版本单独适配。

## 4. 所属进程

supervisor在目标Linux容器内创建独立会话/进程组，记录pid、pgid、/proc starttime、唯一owner token及脚本路径。停止前验证身份，只TERM本包所属组；超时不默认KILL。PID复用、token不符或leader消失但仍有组成员时阻塞，人工核验而非盲杀。

stop_all可在另一个控制进程恢复ownership；不要删除记录让同一包重新启动。wrapper退出证据与客户端docker/SSH退出码不同；不以本机ssh断开证明容器服务已停。僵尸Z不作为活进程，但日志/未回收状态仍保留证据。

## 5. 失败策略

- benchmark普通退出/结果invalid：写入本条失败，确认压测进程组结束且服务健康后，根据on_benchmark_failure决定继续/停止。
- 连接、归属、健康、清理、服务启动/停止故障：阻塞后续，不把它们当普通压测错误忽略。
- 某条未执行：保留not_run，不填0性能、不从汇总删除。
- 自动继续不等于无限重试，不修包、不恢复其他队列、不默认安装/切版本。

当前没有自动资源锁、断点自动恢复、控制器故障后自主清理或监控。存在并发命令/控制器中断等风险；包的状态检查不是分布式互斥锁。

## 6. 断连恢复

1. 遇权限拒绝、认证异常、会话重置即停止对应动作，不换工具、账号、编码或链路绕过。
2. 恢复连接先做只读身份核验；检查批次execution.json、包actions/benchmark_state、ownership、原始日志/CSV和当前进程。
3. 区分调用失败与业务失败：可能远端已经完成，也可能仍在运行或留下部分服务。不要重新提交批次、再次清DFS或启动第二runner。
4. 原操作结果未知时报告unknown，查证后才决定新输出重试或只停止明确所属进程。执行中的包冻结代码，不能中途覆盖脚本。

环境连接由当前可用的kvcache-envs或用户明确规范提供；此项目不保存账号密钥。外部任务台账记录授权及case归属，框架只处理配置和路径。
