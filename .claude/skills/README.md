# 项目skills导航

人读规范从[项目README](../../README.md)进入。四个skill按工作类型读取相同docs和代码，不单独保存一套参数表、账号、动态节点、PID或历史授权。

| Skill | 用途 | 默认边界 |
|---|---|---|
| [kvcache-lab-config](kvcache-lab-config/SKILL.md) | 配置解释/修改、离线生成 | 不连接、不启动、不清理 |
| [kvcache-lab-model](kvcache-lab-model/SKILL.md) | 原脚本归档与新模型适配 | 归档不等于可运行 |
| [kvcache-lab-run](kvcache-lab-run/SKILL.md) | 明确获准的执行、启停与恢复检查 | 资源/归属/清理门槛，不扩大授权 |
| [kvcache-lab-results](kvcache-lab-results/SKILL.md) | 进度、原始指标及有效性 | 不自动补跑或发布 |

## 发现与使用

这是标准项目目录`.claude/skills/<name>/SKILL.md`。从本项目启动新的支持项目skills的会话后，检查会话技能清单是否出现对应名称；已有会话可能需要刷新/重启。文件已生成并不等于当前会话已注册，不凭空调用尚未列出的Skill工具名称。

从registry启动、只附加本框架目录的会话不保证自动加载本目录skill；未发现时可明确让助手读取目标SKILL.md，或从框架根启动新会话。不要为此擅自改全局settings、安装、创建hooks或复制凭据。

## 验证状态

每skill附evals/evals.json，含2–3个真实场景提示与期望；本轮只做静态格式/链接/场景审查，不启动多agent，不做with-skill/without-skill对照或触发准确率优化，也没有生成评测得分/浏览器viewer。后续独立评测需用户另行选择执行范围，不能把静态检查称为模型行为评测通过。

skill不替代工具权限、项目规则、外部台账及当前kvcache-envs。发现规范与代码不符先报告并修正文档，不为了符合文字偷偷改变执行逻辑。没有任何skill自动授予SSH、停服、清DFS、安装或Git发布权限。
