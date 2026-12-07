# Spark 300B模型资产

## 基线

- baselines/cookbook_20261121：原始最佳实践文档及六个角色脚本；P为单节点TP8/CP8/EP8，D有双节点TP16/DP16/EP16和四节点TP32/DP16/EP32两套选项。不是同时启用两套D。
- baselines/025_reference_20261206：为指定环境验证派生的版本，模型路径按历史实际run调整，manifest保留来源和脚本哈希。不能把它当任意机器的最新最佳实践。

公共示例configs/service/spark300b_p8.json与p24.json、configs/workload下长文档配置；历史来源含具体集群IP/模型/库路径，仅作示例，使用前核验，不默认空闲/可清理。

## 能力范围

env参数包、公共配置引用和精简顶层入口已有特定P24/D25/26同名容器环境、64K×1小规模验证记录。每itemcache＋多benchmark最新版本仅完成本地测试，未完成该新功能真实验证。单节点P、2/4节点D和每成员八卡是当前校验约束，不自动缩并行参数。

依赖包括真实模型/Chat/draft路径、网络设备、容器可见卡号、外部库、Bash与Python、SGLang/Mooncake的具体版本和共享目录。原脚本历史默认IP不是本次配置；存储参数来自已锁定overlay，不默认升级到公共最新版。

## 接入/运行边界

见[模型接入](../../docs/model-onboarding.md)和[配置](../../docs/configuration.md)。基线不可直接改后保留旧manifest；条件变化新建公共配置或基线。DFS白名单仅为当前实现限制，不授权其他使用者清理。原始测试事实留在外部台账，本文件不维护当前PID或节点空闲表。
