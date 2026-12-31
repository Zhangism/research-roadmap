# Research Roadmap

[English](README.md) | 简体中文

一个 agent skill，在科研项目自己的仓库里管理研究进展。它记录当前用的是哪一版方法，途中试过什么，为什么采用或放弃。数字从实验结果文件里读取，最后汇总成一个页面。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/route-dark.png">
  <img src="docs/assets/route-light.png" alt="示例项目的演进图，从左到右展开。粗线从起点通向在用版本，两条路线并行推进后在一个版本处交汇，不采用、有效未采用和计划中的尝试从当时所在的版本分出，每个版本标有误差。">
</picture>

图中是[示例项目](examples/terrain/)。克隆仓库后，用浏览器打开 `examples/terrain/research/roadmap.html` 就能试用页面。

## 安装

| 使用环境 | 安装方式 |
| --- | --- |
| Claude Code | `/plugin install research-roadmap --marketplace Zhangism/research-roadmap` |
| Codex 和其他读取 `.agents/skills` 的 agent | 把 `skills/research-roadmap/` 复制到 `~/.agents/skills/`，只给一个项目用就复制到项目里的 `.agents/skills/` |

脚本需要 Python 3.11 或更高版本，不依赖其他包。

安装后打开你的科研项目，告诉 agent：

```text
给这个项目建立 research roadmap。先看 README、笔记和实验结果目录，
再问我还缺什么。
```

## 工作方式

你和 agent 对话，agent 维护三个文本文件，其余内容由脚本根据它们和你的结果文件生成。

| `research/` 里的文件 | 内容 | 由谁写 |
| --- | --- | --- |
| `roadmap.toml` | 方法的各个版本、指标和条件 | agent 或你 |
| `issues.toml` | 问题的现象、猜测、下一步和解决办法 | agent 或你 |
| `record.toml` | 决定、发现和长期授权 | agent 或你 |
| `readings.json` | 全部数字，以及各自读自哪个文件 | 脚本 |
| `digest.md` | 几 KB 的简报，agent 在新会话里先读它 | 脚本 |
| `roadmap.html` | 页面 | 脚本 |

记录一个版本只要几行：

```toml
[[versions]]
id = "combined"
from = ["gp-two-scales", "split-jumps"]
adds = ["按跳变分块"]
status = "adopted"
idea = "把两条路线合在一起。分块以后，学习尺度在断崖上变差的原因就不存在了。"
criterion = "丘陵保住分开尺度的收益，断崖保住分块的收益，就采用。"
finding = "比两条路线单独用都好。"
```

- **数字靠读取，不靠手填。** 只需说明一次结果文件在哪里，支持 JSON、JSONL、CSV 和一行一个 `名称: 数值` 的文本。删掉运行目录后数字仍然保留，结果文件变了会提示。
- **偶然不算进步。** 差异经得起重复实验的检验才算数，种子相同时逐个种子比较。也可以自己设定噪声大小，超过它才算。
- **下判断要写理由。** 采用或放弃一个版本却没写发现，脚本会报错。它还会列出跑完了却没人判断的结果，以及没有明确收益或让某项变差却被采用的改动。
- **错误不会被抹掉。** 新决定写明取代哪一条旧决定。作废的结果划掉并退出全部比较，依据它作出的判断会重新列出来。
- **由你决定。** 需要你拿主意的研究问题排在页面最上方，附带建议。记录上的琐事由 agent 自己处理。

## 页面

`roadmap.html` 是单个文件，不需要服务器，也不加载外部资源。手机、深色和浅色模式都能用，界面有中文和英文。

- **结果。** 在用版本处在基线和参照（例如理论上限）之间的什么位置。
- **演进路线。** 从起点到在用版本的横向演进图。每条路线各占一条轨道，几条路线合成一个版本时在它那里交汇，自动排版。
- **全部版本。** 带发现和读数的表格，可以筛选和排名。
- **并排对比。** 任选两个版本，连同它们的图片或视频。
- **各部分的贡献与参数扫描。** 每个部分带来多少，结果随某个量怎样变化。
- **问题、决定与发现。** 没解决的排在前面。

没有数据的部分不显示。

## 给 agent 的规则

skill 里另有几份简短的规则，agent 只在请求需要时读取。

| 规则 | 内容 |
| --- | --- |
| [建立项目](skills/research-roadmap/references/setup.md) | 新建项目，或接手已有的笔记 |
| [记录](skills/research-roadmap/references/records.md) | 什么时候写什么，以及全部字段 |
| [实验](skills/research-roadmap/references/experiments.md) | 判据、公平比较和结论的分寸 |
| [无人值守](skills/research-roadmap/references/unattended.md) | 授权、限额、续接和交接 |
| [审查](skills/research-roadmap/references/review.md) | 另找审阅者，设法推翻结论 |

规则可以在你自己的副本里改。哪些适合调整，见[建立项目](skills/research-roadmap/references/setup.md#what-can-be-adapted)。

## 适用范围

- 它不启动实验，也不记录训练过程。训练脚本和实验跟踪工具照常使用。
- 它判断不了结果对不对。数字能追溯到文件，数据集本身仍可能有错。
- 它面向单个项目和小团队，没有账号，多人协作只靠 Git。

跨项目的论文、笔记和研究问题，可以用 [Research Desk](https://github.com/Zhangism/research-desk)。

## 开发

```bash
python -m unittest discover tests
```

代码结构见 [AGENTS.md](AGENTS.md)，各版本的变化见[更新记录](CHANGELOG.md)。

## 许可证

[MIT](LICENSE)
