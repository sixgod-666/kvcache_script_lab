# 统一配置与迁移入口

本页保留旧链接，现行规范已合并至：

- [配置规范](configuration.md)
- [快速开始](quickstart.md)
- [执行与缓存](execution-and-cache.md)
- [输出与结果](output-and-results.md)

推荐公共service/workload＋compact-batch item列表，每item显式cache及多个benchmarks。旧统一单文件`configs/examples/spark300b_long_doc.json`仍供generate/run/bench兼容路径；旧compact单workload_config＋policy.cache也兼容，但不能把旧字段与新格式混用。

旧README已收进[历史记录](history.md)，其中“尚未实现”“未上传”“旧日志路径”仅是当时事实，不作为当前能力说明。不要为了兼容旧文档修改已完成输出包或自动恢复旧测试。
