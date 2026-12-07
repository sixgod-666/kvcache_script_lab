# 新模型与部署接入

**归档原始脚本≠模型已可执行。** 不通过更改model名或取消拓扑校验，把任意脚本伪装成已支持模型。

## 1. 归档原始证据

将明确指定的来源文档/脚本按字节保存到models/<model>/baselines/<version>/，保留原名、注释、大小写、命令包装、日志和历史IP，manifest记录源节点/run、path、SHA256和适配状态。不source或执行未知脚本来提取参数，不把原checkout当成已安装包源码。

读取整个目标文件后再改；已有资产不覆盖，修改发新版本。只导入脚本时不顺带清理、安装、启停服务或为历史任务补跑。必要时静态bash -n，语法通过不等于运行依赖齐全。

## 2. 定义模型能力与依赖

- 角色：单机、P、D、Master、Store、Router哪些存在。
- 独立副本与跨节点分布式成员、每副本TP/DP/EP/CP、设备数和rank约束。
- 模型/Chat模板/draft路径，source脚本、外部库与wrapper，所需服务版本。
- 运行命令是sglang serve还是python -m，是否nohup/&后台启动；新supervisor要求能监督实际服务，不能启动launcher就误判成功。
- 端口、metrics、bootstrap、IPC和RDMA参数；Router注册入口/健康接口版本。
- 缓存接入路径及容量单位，功能参数与可选观测项分开，环境0/false/unset语义保持。

当前deployment.validate是300B特定约束，env_package.template依赖明确cd/数组/exec锚点。单机、TP2、四个独立副本不能只新增JSON便执行，需新增适配和测试。

## 3. 最小脚本适配

原件保留，适配模板加明确hook：初始化后加载实例env，使rank和派生地址读取本次值；SERVER_ARGS前再加载以覆盖固定赋值。readonly/unset或重复赋值冲突拒绝，不盲目追加export。

P/D在数组构造完成后由argv_patch.py应用CLI增量，以NUL分隔，不eval、不依赖重复flag最后获胜。模型/网络的固定参数无需全部改成配置。Master/Store多行命令需匹配已审阅结构；Router是按拓扑生成的适配产物，不伪装成原件。

## 4. 公共配置接入

创建configs/service/<model>_<variant>.json，选择新基线、实际部署和已确认兼容overlay。公共L4参数不等于任何模型都可用；不得把300B路径/卡数/预取值当4B默认。

创建workload引用实际tool_path及hash、tokenizer、served model，核对大小写/上下文上限、模板开销与page_size。批次只引用公共文件，每itemcache明确；不把未支持字段悄悄丢弃。

## 5. 验证门槛

1. 原基线hash不变，适配diff只包含已说明的改动。
2. config校验、资产路径和全部Shell语法通过。
3. 用假可执行文件捕获环境/argv，测试多实例隔离、readonly/unset拒绝、hook失败不启动。
4. CPU fixture验证所属进程和超时/停止屏障，不把mock通过称真实模型通过。
5. 获准后单独小规模真实试跑，保存版本、实际argv/env、就绪/请求和原始结果；1文档只能证明流程。

新测试条件在外部任务台账登记，框架不要求task/case/run层级；具体授权不写入模型公共README。运行成功后在模型说明中更新“已验证范围”，不要泛化为任意集群支持。

当前资产见[300B说明](../models/spark_300b/README.md)和[4B说明](../models/spark_x2_5_4b/README.md)。
