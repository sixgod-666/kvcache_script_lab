# KVCache Script Lab工作入口

先读README.md能力矩阵，再按需求读docs/对应规范。给助手的工作指引见.claude/skills/README.md，给使用者的步骤见docs/quickstart.md；不要一次加载历史输出。

- 公共service维护部署/参数，workload维护负载，batch item只引用；新格式每item独立cache与多个串行benchmark。
- 框架不感知任务/case/run；外部任务台账是编号、授权、状态的正本。不复制台账或把旧授权当新执行许可。
- 保留原始基线/hash和既有未提交改动，已有输出包不覆盖。默认查询/配置/文档不触发服务器操作。
- 真执行前核对当前资源、配置、包版本、目标节点/容器及精确清理授权，展示实际有序清单。只停本包确认所属服务；其他任务占用就暂停，不自动接管、清场、安装、换包或热修。
- 远端连接按当前可用kvcache-envs或用户明确规范；不保存账号密钥。权限拒绝/会话重置不换路绕过，业务结果未知先查状态，不重复发车。
- item内服务/缓存可能复用；不要把后续benchmark称独立冷跑。原始CSV/日志保留，unknown/failed/not_run不猜填或删除，valid不等于答案正确。
- 4B基线归档和配置草案不是可执行适配。当前多benchmark真实验证未完成，别用旧精简包结果替代。
- 不自动commit/push、同步服务器、建立监控或修改settings/hooks。需要时由用户明确授权。

本文件是项目导航和操作边界，不实现自动资源锁或执行保障。现有旧版兼容模式以源码和docs/architecture.md为准。
