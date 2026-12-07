# 015/C044条件迁移：单节点2P2D配置草案

仅配置准备，不是当前生成器可直接运行的完整schema。不可直接compact-batch发车。未适配4B启动模板/TP2校验、多副本同节点实例、4B缓存清理白名单；small_model不在24节点当前运行容器列表，用户明确仍保留此目标，不自动创建。

配置：spark4b_C044_single_node_2p2d.json；负载：../workload/spark4b_C044_64k200_full_c48.json。

来源C044实际run20261128_132135，65536×200/out1/repeat1/tile/c48，满前缀是省略hit-miss-ratio，不填写1.0。沿用单client50GB、桶4GiB/master768、prefetch1/12、poll400、batch merge1/threads32；ready未显式不能猜填。原归档020507为双180GB CPU配置，不能直接宣称其已有本DFS参数。

拓扑改为24节点small_model：p0卡0/1端口30000/bootstrap31820，p1卡2/3端口20001/bootstrap31821；d0卡4/5端口30001，d1卡6/7端口30002；四个独立TP2副本各rank0，不是多节点rank组。Master50156/metadata8095/metrics9014，client50052/http9300，Router30320。与现有300B端口可能冲突，只配置不占用。

模型路径/Chat模板及依赖source脚本仍继承历史，目标容器中尚未验证。bench model历史是Spark-X2.5-4B，服务served-model-name为spark-x2.5-4b，大小写不一致先原样记录，正式执行前需确定请求名，不能无提示改写。历史命令未显式text-source/page-size/seed/ignore-eos，故负载仅保存明确参数，不补今天默认值；当前工具需要的缺失项和tool_sha256须运行适配前补核。

尚未提供可执行batch列表，也没有开启DFS清理。未同步远端、未启动或停止任何服务、不修改原015/C044；后续实际实验应在相应台账新编case。
