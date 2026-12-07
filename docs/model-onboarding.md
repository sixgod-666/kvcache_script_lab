# 新模型与部署接入

1. 在models/<model>/baselines/<version>保存原始文档source.md；不要修改历史基线。
2. 提取独立角色脚本到scripts，人工审阅命令结构。spark_cookbook适配器仅针对当前六块格式；其他模型需适配或直接提供已审阅.sh，不能强行套用300B提取规则。
3. manifest.json记录source_sha256以及每份脚本path/sha256。
4. deployments中登记模型、基线manifest、角色脚本选择及逻辑实例数。当前catalog明确只接受PD五角色；接入单机需增加相应schema校验和测试，不能只新建JSON就宣称支持。
5. 确认目标脚本形态是否符合shell适配器；若不符合，新增明确适配方式及测试，拒绝猜测。
6. overlays登记按角色env/cli以及兼容部署白名单。环境值以字符串保持大小写/单位；布尔CLI按对应程序语义处理，不能普遍套用裸flag规则。
7. experiments中引用上述文件，mode=preview。默认不填写猜测的节点、DFS路径或包路径。
8. 生成到新的artifacts/previews目录，检查diff、哈希、语法和未决项。对照非L4参数没有漂移。

同模型不同部署复用基线脚本、选择不同角色实例或脚本版本；非等价条件不得仅改名字。模型专属处理只放相应导入适配器，不复制通用生成/结果逻辑。
