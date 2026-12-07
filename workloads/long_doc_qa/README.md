# 长文档工具适配

人读规范：[配置](../../docs/configuration.md)、[缓存与执行](../../docs/execution-and-cache.md)、[结果口径](../../docs/output-and-results.md)。

当前compact多benchmark将每组放到独立benchmark/01_<name>等目录，原始CSV不覆盖；item内共享服务和可能已有缓存，不默认等价独立冷跑。新多benchmark编排完成本地测试，真实验证状态见外部台账，不从本README猜运行进度。

适配器仅接收benchmarking/long_doc.py已登记选项。K3工具包的skip-warmup/tail-seed/prefix-count/模板探测/存储带宽等不能直接视为当前已支持；该包不同请求构造与统计口径须独立审阅后适配。满前缀省略ratio，0.99部分前缀和99:1数量比例不能混称。

当前采用显式tool_path引用已安装工具，不复制旧框架、不安装依赖、不改请求算法。

核对来源：D:/projects/01_kvcache_test/kvcache_auto_test/kvcache_auto_test_small_new/kvcache_auto_test/tools/lmcache_benchmarks/long_doc_qa/long_doc_qa.py

SHA256：9a7844bade54774886adc5da27d3ede53b2d3bd8d6af2ae37ab741bbdb25a089

原工具依赖openai、pandas及适用tokenizer依赖；本框架只使用标准库，不能因此声称benchmark无需依赖。执行环境由使用者准备，tool_sha256必须匹配实际工具。

已核对：--base-url直接传入OpenAI client，Router入口使用/v1；--json-output将summary写为stdout JSON行；原始请求CSV在cwd写warmup_round.csv和query_round.csv。工具JSON没有warmup平均TTFT，因此框架仅从warmup_round.csv的success_text/ttft求平均，不能用warmup_round_time_per_prompt冒充TTFT。E2E真实键是query_mean_e2e_s。

supported参数映射见src/kvcache_lab/benchmarking/long_doc.py。CLI不自动生成矩阵；不允许任意未登记参数直接拼接命令。重用指定版本不意味着已与旧历史run完全等价，仍须核对seed、tokenizer、repeat、flush、部分前缀语义和服务版本。

测试fixture使用临时CPU HTTP服务和明确fixture_only的合成summary，只证明编排/解析，不是真实性能结果，未在项目日志目录留下合成性能CSV。
