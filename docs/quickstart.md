# 快速开始

## 1. 准备环境

离线生成：Python 3.10+标准库，不需安装框架包。目标执行：Linux控制宿主机、Docker、可用的节点间SSH、Bash支持`mapfile -d`、容器内Python3、模型服务栈和已安装长文档工具依赖。框架不创建容器、不挂载目录、不安装运行包。

当前后端仅在特定300B P/D环境验证。不同节点需能以同一绝对路径看到整个输出包；容器名在配置中虽可继承，试验分布式后端实际要求所有服务目标使用明确的同名容器。不要把旧本机run/bench后端的限制与compact后端混为一谈。

## 2. 配三种文件

- 服务：从`configs/service/spark300b_p8.json`复制，修改模型基线、部署、节点/容器/设备/端口及覆盖项。
- 负载：从`configs/workload/longdoc_64k_1doc_c12.json`复制，修改工具/模型路径、哈希、长度/篇数/并发等。
- 批次：参考`configs/batches/026_multi_benchmark_validation.json`，每item引用服务配置、独立cache策略和benchmark列表。

具体字段见[配置规范](configuration.md)。修改共享文件会影响以后引用它的新包；已有包读取快照，不受影响。希望保留不同服务条件时新建公共服务配置，不把CLI覆盖写进item。

## 3. 仅生成

在自己的批次文件中把output_dir改为新的绝对路径，避免碰已有测试目录。然后执行：

```bash
python -I src/kvcache_lab/cli.py compact-batch --config configs/batches/026_multi_benchmark_validation.json --state-dir log/my_new_batch_state
```

以上为入口示例，不意味着原示例路径可直接重用。`--config`相对项目根，state-dir相对当前工作目录；item.output_dir相对生成时工作目录，推荐绝对路径。state-dir与item目录不得相同、嵌套或重叠。

检查每项config.json、env/中实例ID/IP/卡号/CLI摘要、.internal/package.json中的全部负载计划，确认没有未替换占位符。输出Shell可用`bash -n`检查；语法通过不能证明依赖或服务可运行。

## 4. 手动执行生成包

**以下命令会真实启动/测试/停止，不是dry-run。只能在已核验的控制宿主机上执行。**

```bash
OUT=/absolute/new_item_output
bash "$OUT/start_all.sh"
# 启动成功且资源/就绪符合要求后
bash "$OUT/benchmark.sh"
# 无论压测是否失败，都需要核对并处理本包所属服务
bash "$OUT/stop_all.sh"
```

三个脚本不依赖cwd，但依赖配置的运行环境和共享目录；不能复制到任意节点运行。不要用简单`&&`导致benchmark失败后跳过stop。start不清DFS，benchmark不重启；需要冷跑时使用已授权批量清理步骤，不临时拼通用rm命令。没有公开clear_cache.sh。

每个生成包只允许一次启动、多benchmark入口也只允许提交一次；重复试跑生成新目录，不删除ownership来绕过。

## 5. 批量实际执行

准备好新的配置和空输出目录后，使用同一compact-batch命令追加`--execute`：它会先准备新包再执行，**不能用于恢复已经准备过或启动过的目录**。已准备批次暂没有独立安全resume CLI，需审阅状态后由维护者决定；不要重放。

顺序为每item的clear/preserve→start_all→benchmark.sh串行全部负载→stop_all→下一item。只有第一项安全停止才继续第二项。完整有序清单、缓存范围、版本、终点及失败策略应在发车前展示，见[执行与缓存](execution-and-cache.md)。

## 6. 看结果和恢复

看批次state-dir/execution.json、每项log/controller.log与.internal/actions.jsonl，再看benchmark/逐负载原件和00_all_result.csv。网络断开先只读查这些文件及所属进程，不把exit99当case失败，不重发启动。详见[输出与结果](output-and-results.md)。

上述所有示例均不提供资源占用、停服或DFS授权。4B配置草案不能走当前300B生成器直接运行。
