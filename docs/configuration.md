# 配置规范

实现依据：`src/kvcache_lab/compact.py`的references/package/prepare、configuration.normalize、catalog.load_experiment、overrides.validate/effective和benchmarking/long_doc.build。源码为接口事实；本文件不将未实现功能写成默认能力。

## 1. 文件分层和路径

| 文件 | 维护内容 | 示例 |
|---|---|---|
| 公共service | 模型、基线、overlay、部署、env/CLI覆盖 | configs/service/spark300b_p8.json |
| 公共workload | 顶层仅test，含执行环境/目标/参数 | configs/workload/longdoc_64k_1doc_c12.json |
| batch | policy及items，引用上述配置与输出路径 | configs/batches/026_multi_benchmark_validation.json |

CLI --config相对项目根或绝对路径。service_config/workload_config相对项目根，resolve要求引用最终仍在该根内；overlay、baseline_manifest同样受目录范围检查。item.output_dir、--state-dir按生成时cwd解析，推荐绝对路径。输出必须不存在或为空，彼此和state-dir不能嵌套/重叠。

## 2. 新批次格式

以下是结构示例；/absolute/new_item_output需替换，不是现成执行配置。

```json
{
  "policy": {"on_benchmark_failure": "continue"},
  "items": [{
    "name": "p8_tests",
    "service_config": "configs/service/spark300b_p8.json",
    "cache": "clear",
    "benchmarks": [
      {"name": "c12", "workload_config": "configs/workload/longdoc_64k_1doc_c12.json"},
      {"name": "c24", "workload_config": "configs/workload/longdoc_64k_1doc_c24.json"}
    ],
    "output_dir": "/absolute/new_item_output"
  }]
}
```

| 字段 | 类型/要求 | 语义 |
|---|---|---|
| policy | 必填对象 | 目前on_benchmark_failure=continue（默认）或stop |
| items | 非空数组 | 定义执行顺序，不做笛卡尔积 |
| item.name | 字符串、唯一 | 字母数字开头，后续字母数字/_/-；仅标签，不解析台账编号 |
| service_config | 必填路径 | 一个item共用一套服务 |
| cache | 必填clear/preserve | 该item启动前清一次DFS或不主动清理 |
| benchmarks | 非空数组 | 组内串行，不重启、不清DFS |
| benchmark.name | 安全且item内唯一 | 生成01_name、02_name目录和独立进程记录 |
| workload_config | 必填路径 | 单组标量负载 |
| output_dir | 必填路径 | 该item独立可执行包 |

新item不接受patch或单workload_config；不接受把全局policy.cache与新格式混用。旧格式每item单workload_config＋policy.cache仍兼容；不要在同一批混搭两种语义。

## 3. 公共服务配置

当前统一service主要键：model、baseline、overlay、deployment、defaults，以及兼容overrides/lifecycle/mode/id；service不能有test。4B草案的preparation/cache_reference不是可执行schema。

| 字段 | 作用 |
|---|---|
| model | 模型目录标识，不是请求model名 |
| baseline | 基线版本；未显式manifest时由此推导路径 |
| deployment.baseline_manifest | 若显式填写，它实际决定基线，需与baseline描述一致 |
| overlay | 功能增量JSON，兼容部署白名单必须匹配 |
| defaults.prefill/decode | 角色env/cli默认覆盖 |
| deployment.master/store/router | 必需角色，当前后端单Master/Store/Router |
| deployment.groups | P/D服务组列表 |

### 组和成员

- group.id是稳定选择标识，如p0/d0，不是第几项或IP。
- group.role为prefill/decode；baseline_script选择原始脚本。
- group.members中rank唯一连续，数量符合基线；多个独立组≠一个跨节点rank组。
- member.host是执行主机，service_ip是监听/通信IPv4；不自动把管理网和RDMA网混同。
- device_ids是进程可见非负卡号；device_env需符合已支持可见性变量。不自动映射宿主/容器卡号。
- port、P bootstrap_port、组dist_port使用整数1–65535；同host设备/已登记端口冲突会拒绝。不是自动资源锁，也不保证覆盖所有库的隐式端口。
- 当前deployment.validate仍是300B约束：单节点P、2/4节点D，每成员8卡。不支持4B TP2配置直接执行。

### 容器和共享路径

default_container→group.container→member.container；组件可独立指定。缺省继承，null表示宿主机，空字符串拒绝。**配置表达能力不等于执行支持**：compact Backend实际要求服务同名容器，由控制宿主机docker exec及root SSH到成员主机执行；不支持任意容器组合或任意远端链路。

所有执行节点/容器必须看到相同包绝对路径；output_mount只表达容器路径，不创建挂载。目前Backend共享路径使用真实路径，不能仅填不同output_mount就认为已支持路径翻译。

## 4. 参数覆盖

优先级：原始基线→公共L4→部署字段→角色defaults/roles→组overrides→成员overrides。普通env/cli逐键合并；用户在公共service里修改，不在batch item改。

```json
{
  "overrides": {
    "env": {"MOONCAKE_DFS_BATCH_READ_THREADS": "16"},
    "cli": {"max-running-requests": "24", "enable-cache-report": true}
  }
}
```

此块示例放在对应group或member。旧顶层overrides.roles/groups/instances可用，但与内联同选择器重复会拒绝。

| 值 | env | cli |
|---|---|---|
| 字符串 | 字面量安全引用，不展开$或命令 | 单值 |
| 非空字符串列表 | 不支持 | 多值 |
| true | 不支持 | 裸flag |
| null | 不支持 | 删除该CLI |
| false | 不支持 | 拒绝；明确字面false使用字符串 |

IP/端口、rank、NNODES、设备、部分TP/DP/EP和日志路径由部署管理，普通覆盖拒绝。变量重复、unset、readonly或不支持Shell结构可能拒绝；不要依靠追加重复flag的“最后值获胜”。env包会在初始化与数组前加载实例值，CLI通过NUL argv hook修改，不eval。用户不修改生成env/params；重生成到新目录。

## 5. 负载配置

顶层仅`test`；type目前仅long_doc_qa。

| 部分 | 字段与要求 |
|---|---|
| execution | host/python/tool_path为非空字符串；container为空模式不允许空字符串；真实执行工具SHA256需匹配tool_sha256 |
| execution.output_mount | 容器模式必须绝对POSIX路径，无..；不自动挂载或保证共享 |
| target | base_url或endpoint_from=router二选一；显式model为服务暴露名，不从目录名猜 |
| target.base_url | http/https，无账号密码、query、fragment；OpenAI接口一般包含/v1 |
| timeout_seconds | 有限正数，默认7200秒；Backend就绪期限不等于此值 |

parameters必需：document_length、num_documents、output_len、max_inflight_requests、repeat_count、repeat_mode、page_size、text_source。正整数项按源码检查；random文本需明确tokenizer。

其他已支持：hit_miss_ratio、token_id_pattern、thinking_param、token_seed/shuffle_seed（整数）、vocab_size；flush_after_warmup、completions、ignore_eos为布尔。repeat_mode=random/tile/interleave，text_source=random/hi；其余工具选项的合法值和包版本需另外核对，适配器并非完整CLI schema。

- full目标省略hit_miss_ratio，不写1.0冒充满前缀模式。
- "0.99"部分前缀与"99:1"请求比例不同。
- num_documents是篇数，max_inflight_requests是压测并发，与P服务max-running-requests不同。
- K3的skip-warmup/tail-seed/prefix-count等不能直接填入当前适配器，未登记项报错。

## 6. 验证边界

未知字段在已实现schema中有检查，但并非每个嵌套deployment字段都已严格校验，不能承诺所有拼写错误必被检测。建议生成后核对最终env/CLI摘要、snapshot和argv。配置校验不是运行包兼容性、资源空闲、容量预算或执行授权证明。保存原始大小写、GB/GiB和显式0/false/unset语义。
