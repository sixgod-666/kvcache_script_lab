---
name: kvcache-lab-run
description: 用户明确要求使用kvcache_script_lab生成包实际启动、串行压测、重启、停止或恢复检查时使用。覆盖start_all/benchmark/stop_all、item独立DFS策略、多benchmark健康与退出屏障及网络断连排查；只解释配置时用config技能，本技能不赋予任何服务器、停服或清理权限。
---

# 获准执行与恢复

## 判定范围

先读取docs/execution-and-cache.md、docs/quickstart.md、当前README能力矩阵及实际batch/service/workload。用户提供外部任务ID时读取该台账的最新README/state/TODO/CASES，按其编号/授权/并发规则维护；框架本身不解析任务层级。历史状态不当实时资源锁，旧授权不自动扩大。

若输入只是“看看配置/写个skill”，不执行。明确启动且范围/条件无变化可按授权推进，不反复形式确认；真实资源冲突、未知旧执行、必要清理权限或条件变化要报告具体阻塞。

## 发车前

1. 远端必须先加载当前可用kvcache-envs或读取用户明确连接规范，核验hostname/IP/whoami；本项目不保存凭据，不猜账号或依赖旧网络默认。
2. 核对正在运行的runner/benchmark、服务argv、节点/容器、GPU/端口/IPC及存储。其他任务驻留服务不因本次测试而可停止；停服先核验PID/starttime/token或明确历史run归属。
3. 既有包已经提交过或状态未知：只读检查execution、actions、benchmark_state、ownership和结果，禁止重放、删记录或启动第二runner。
4. 核对基线/hash、最终env/CLI、工具SHA、模型/模板路径、运行包版本、共享绝对路径与所有依赖。配置表达了容器继承不代表当前后端支持多容器。
5. 确认每itemcache与精确路径、授权和实际实现白名单；clear与preserve都不等于容量已验证。CPU测试按适用项目规则记录预算，不凭模型名估算。
6. 展示完整顺序、放行子集/未跑项、实例与公共配置引用、每负载长度/篇数/并发/目标ratio、服务保留/重建、清理根、失败策略、自动继续门槛及终点。

## 执行

用用户选择的新输出目录；先离线生成并检查，实际批量使用当前CLI的--execute或获准维护入口。已生成包的start_all.sh、benchmark.sh、stop_all.sh是真动作，不带--execute也会执行。

通过相同顶层入口执行，不以直接调用旧backend替代新功能验证。每item：受控cache步骤→start→串行benchmarks→stop→释放屏障。item内不重启/不自动清DFS，后续负载可能热缓存。stop失败不能进入下一item。

只管理本包所属进程；TERM超时/归属不符停止受影响范围，不全局kill、不擅自KILL/换包/热修/改系统/安装。普通benchmark失败在服务健康且压测无残留时可依显式策略继续，连接/服务/权限故障不能硬闯。

## 异常与证据

工具拒绝立即尊重，不换账号、agent、编码或传输方式绕过。会话重置/超时先报告业务结果未知，停止循环重试。用户后续明确继续时先身份只读探测，再查真实状态；本地客户端exit99不等于远端失败或停止。不要因上一组可能完成就清缓存重跑。

记录计划与事实、返回码/超时、服务身份、原始日志、每benchmark状态和未测项；最终用结果skill核验。仅模拟通过不称真实通过，旧case成功不称新功能验证成功。长任务使用已有可追踪后台执行，不自动创建监控/告警/重试器。

## 回报

报告实际执行子集、各阶段/负载状态、结果路径、缓存与停止证据、残留/未知项及恢复条件。按外部台账规则维护，不改他人更新，不默认commit/push/发布。测试提示见evals/evals.json，独立agent评测未进行。
