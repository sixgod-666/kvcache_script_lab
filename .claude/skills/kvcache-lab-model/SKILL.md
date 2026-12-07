---
name: kvcache-lab-model
description: 在kvcache_script_lab接入新模型或部署方式、导入原始启动脚本为baseline、核验脚本来源和适配能力时使用。适用于300B、4B及新模型的基线归档、参数包模板和拓扑约束评估；不把复制脚本或新增JSON当作已经支持运行。
---

# 模型基线与接入

## 阅读入口

从项目根读取docs/model-onboarding.md、目标models/<model>/README.md、当前manifest和用户指定的原始脚本；涉及配置再读docs/configuration.md。遵循已有CLAUDE规则，先看能力状态，再决定归档、生成适配还是实际验证。

模型名不决定拓扑、容器、IP或缓存路径。用户只要求资产归档时不扩展为框架改造、安装或试跑。远端读取需当前kvcache-envs或用户明确连接规范，先只读身份核验；权限拒绝/会话重置停止，不换路绕过。

## 归档

1. 先完整读将要分发/保存的脚本，确认source/run和用户要求的范围，不执行原脚本提取信息。
2. 新建不重名models/<id>/baselines/<version>/scripts，按原名和字节保存，记录source节点/run、大小和SHA256。保留历史地址、wrapper、nohup/后台、日志写法和参数，不悄悄修正。
3. 逐文件与来源核验hash；bash -n只验证语法。不同CPU/DFS run不混作同一基线；原件无法核验时报告unknown。

## 运行适配评估

- 区分独立副本与分布式rank组，核对TP/DP/EP/CP、卡数及端口。
- 审阅当前deployment.validate和env_package.template支持的明确锚点。4B TP2、单节点2P2D和旧nohup脚本不能直接套300B八卡/双四节点D约束。
- 核对模型/Chat/draft、source脚本、外部库、设备变量、服务命令和运行包；某个文件存在不证明当前容器可运行。
- 原件不改，模板hook与改动diff单独留证。固定赋值、readonly/unset、派生变量和CLI重复处理需明确，禁止任意eval。
- L4参数只在确认兼容角色适用，容量与单位保留。4B不能改用300B DFS目录绕清理白名单；预算、授权和实现支持分别检查。
- 测试先静态、假命令捕获env/argv、CPU fixture，再在明确授权的资源上小负载真实验证。归档/模拟/真实验证分别报告。

## 交付

列出原始来源、两端路径/hash、拓扑与外部依赖、已支持/待适配矩阵、下一步最小改动。引用公共文档，不在skill沉淀当前PID、账号、临时版本或任务授权。不自动提交/推送或创建测试任务；用户指定台账时按其规则新编号，不让框架内置case分级。

测试提示见evals/evals.json，未执行独立agent评测。
