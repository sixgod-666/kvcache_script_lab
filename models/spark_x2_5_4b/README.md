# Spark-X2.5-4B模型资产

**状态：原件已归档，运行适配尚未完成。** 不能只改model名后执行300B生成器。

## 原始来源

baselines/run_20261128_020507/scripts保留用户指定015历史run的12份脚本：4P、4D、2Client、Master、Router，原始文件名/字节/hash不变。四P四D是独立TP2副本，各用两卡，不是四节点分布式rank组。两个Client各180GB，此run是CPU条件，不当作C044的L4配置。

原件保留历史10.113.46.*地址、nohup/&、日志路径、noTHP/NUMA包装、source脚本和外部库依赖；只做归档和bash -n，没有执行或修改它们。

## C044单节点2P2D草案

configs/service/spark4b_C044_single_node_2p2d.json及相邻README记录015/C044实际run132135的DFS条件，与020507原件分开。目标用户选择24/small_model；容器在当时运行列表未检出，不自动创建。P0卡0/1，P1卡2/3，D0卡4/5，D1卡6/7，均TP2；文档65536×200/out1，满前缀省略ratio，并发48，P上限12。

此草案含preparation/cache_reference等说明键，**不是当前可执行schema**。4B的多独立单节点副本、端口、脚本后台语义及L4接入未适配，现有300B八卡/双四节点校验不适用。4B DFS目录不在执行后端支持的清理白名单，不得替换成300B路径绕过。

正式执行前还需核验工具版本/默认项、served-model-name与历史请求model大小写差异、source脚本、模型/模板及缓存容量。不得把“配置草案已写”当“能跑”。接入步骤见[模型接入](../../docs/model-onboarding.md)。不修改原015/C044，不自动发车。
