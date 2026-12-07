---
name: kvcache-lab-config
description: 为kvcache_script_lab准备、解释或修改公共服务配置、负载配置、item独立cache和多benchmark列表，离线生成并检查精简执行包。用户询问改文档数、并发、某个P/D参数、容器卡号、配置引用或输出目录时使用；不要把配置准备当成执行授权。
---

# 配置与离线生成

## 先读事实

从本skill目录向上三级是项目根（从SKILL.md文件的parents[3]定位）。读取当前README能力矩阵、docs/configuration.md和docs/quickstart.md；只按需求继续读取相关配置与代码，不一次加载所有历史输出。命令字段以src/kvcache_lab/compact.py、configuration.py、overrides.py及benchmarking/long_doc.py为准。

若用户只查配置或要改文件，默认不连接服务器、不启动、不清DFS、不commit/push。若明确要求运行，交由kvcache-lab-run指引；本skill不代替权限。

## 配置分层

1. service_config保存模型/基线/overlay、节点/容器、IP/设备/端口/rank和角色/组/成员覆盖。
2. workload_config顶层只有test，包含执行环境、target、标量负载和超时。
3. batch item只引用service、显式cache、benchmarks列表及自定义output_dir，不把max-running-requests patch写入item。
4. 一个item启动一次服务，多benchmark串行；更改需要重启的服务条件时引用另一份service并使用另一个item。保持框架与外部任务/case/run编号解耦。

## 修改过程

- 先读最新版目标和git状态，保留用户改动、原注释与显式0/false/unset含义。问清真正缺失或冲突项，不重复问用户已经指定条件。
- 用组id定位P/D，展示id→host/service_ip→卡号/rank/容器，不能按数组次序或IP猜目标。修改篇数与压测并发在workload，P请求上限在service，二者不混同。
- 公共配置条件变化新建独立文件或明确告知影响所有未来引用；不修改已生成包来代替输入变更。基线脚本不直接覆盖，hash必须匹配。
- env是字面字符串，cli string/list/true/null按规范；false、保留部署字段、未知选择器/不支持结构报告错误。不猜复杂Shell。
- 新格式每itemcache必填；clear在启动前一次，不是每个benchmark。full省略ratio，部分前缀与请求数量比例分清。
- config引用相对项目根，output_dir/state-dir按cwd；推荐绝对新目录，拒绝输出重叠。不保证任意模型已支持；4B草案不得直接发车。

## 验证与报告

如获准离线生成，使用当前CLI compact-batch且不带--execute；先核对所有输出都是用户预期新目录。检查快照/env/CLI/argv、原基线哈希和bash -n，说明静态通过不等于运行有效。

输出：修改/新增文件、具体作用实例、前后差异、每item缓存与负载顺序、生成路径、已做检查、未决项和“未执行”边界。不编造包兼容/容量/命中结果。

测试提示见evals/evals.json；当前仅用作人工/静态检查集，不宣称独立with/without skill对照测试通过。
