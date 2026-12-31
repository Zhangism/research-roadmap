# Research Roadmap

[English](README.md) | 简体中文

[![测试](https://github.com/Zhangism/research-roadmap/actions/workflows/test.yml/badge.svg)](https://github.com/Zhangism/research-roadmap/actions/workflows/test.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3059cf)](#安装)
[![许可证 MIT](https://img.shields.io/badge/license-MIT-3059cf)](LICENSE)

用于管理科研项目进展的 agent skill。它记录当前用的是哪一版方法、试过哪些改动，以及采用或放弃的理由。数字从实验结果文件里读取，整个过程画在一页路线图上。隔一阵再回来，或者换一个 agent，都能接着做。记录是文本文件，放在项目自己的仓库里。

[演进路线](#演进路线) · [结果](#结果) · [记录](#记录) · [示例项目](examples/terrain/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/route-dark.zh-CN.webp">
  <img src="docs/assets/route-light.zh-CN.webp" alt="示例项目的演进路线，从左到右展开。粗线从起点通向在用版本，两条路线并行推进，最后合成一个版本。不采用、有效未采用和计划中的尝试从当时所在的版本分出，已有结果的版本标有误差。">
</picture>

## 安装

| 使用环境 | 安装方式 |
| --- | --- |
| Claude Code | `/plugin install research-roadmap --marketplace Zhangism/research-roadmap` |
| Codex、Cursor 等其他 agent | `npx skills add Zhangism/research-roadmap` |
| 手动安装 | 把 `skills/research-roadmap/` 复制到 agent 的 skill 目录，例如 `~/.agents/skills/` |

需要 Python 3.11 或更高版本，不依赖其他包。装好后 agent 没有识别到的话，新开一个会话即可。

然后打开你的科研项目，把下面这段话发给 agent。如果还没安装，它会先装好。

```text
给这个项目建立科研路线图。
如果没有 research-roadmap 这个 skill，先从这里安装：
https://github.com/Zhangism/research-roadmap
```

agent 会先看 README、笔记和实验结果目录，再问缺少的信息，例如基线是哪一版、主要看哪些指标。已有的笔记和结果表可以直接整理成记录。页面有中文和英文两种界面。

想先看看页面，可以克隆仓库，用浏览器打开 `examples/terrain/research/roadmap.html`。示例内容是英文。

## 常用请求

| 你的请求 | agent 做什么 |
| --- | --- |
| “现在进展到哪了？过拟合试过哪些办法？” | 根据记录回答，不改动任何内容 |
| “换了损失函数的那组实验跑完了。” | 读取数字，对照事先定好的标准，记下是否采用和理由 |
| “下一步试什么？” | 建议一个实验，并写明结果达到什么程度就采用 |
| “验证集划分有问题。” | 把受影响的结果标为作废，复查依据它们得出的结论 |
| “今晚接着跑。” | 在你授权的范围内工作，留下总结 |
| “这个结论站得住吗？” | 另找一个 agent，设法推翻它 |

skill 里有五份简短的规则：[建立项目](skills/research-roadmap/references/setup.md)、[记录](skills/research-roadmap/references/records.md)、[实验](skills/research-roadmap/references/experiments.md)、[无人值守](skills/research-roadmap/references/unattended.md)和[审查](skills/research-roadmap/references/review.md)，agent 只读当前请求需要的部分。规则原文是英文，可以按项目的习惯改，“建立项目”里写了[哪些适合调整](skills/research-roadmap/references/setup.md#what-can-be-adapted)。

## 演进路线

上图来自[示例项目](examples/terrain/)，任务是用少量高度采样重建地形。框里的数字是平均误差，单位是米，越低越好。

- **方法版本。** 图上每一步是对方法的一处改动。在页面上点开，可以看到想法、采用标准、发现和各项数字。
- **并行路线。** 同时推进的几条路线各占一行，合成一个版本时连到一起。排版自动完成。
- **判断理由。** agent 先写下采用标准，再看结果。采用或放弃一个版本却没写理由，脚本会报错。
- **没采用的尝试。** 不采用的版本留在图上并附理由，免得以后重复试。有效但暂时没用上的单独标出，以后可以再试。

## 结果

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/compare-dark.zh-CN.webp">
  <img src="docs/assets/compare-light.zh-CN.webp" alt="效果图，两个版本并排对比。起点版本重建的地形碎成小块，在用版本的地形平滑，崖线清晰。下方是两个版本在丘陵和断崖上的误差以及变化。">
</picture>

- **数字来源。** 只需告诉 agent 一次结果文件存在哪里。脚本读取 JSON、JSONL、CSV、TSV，以及 `.txt` 和 `.log` 里一行一个的 `名称: 数值`。读过的数字在删掉实验目录后仍然保留，重跑后换成新的。
- **确认差异。** 做了重复实验时，重复之间一致的差异才算数，随机种子相同的两两比较。也可以自己设一个波动范围，超出的才算。
- **分数据集检查。** 只要在某个数据集上明确变差，图上就会标出三角，平均值变好也一样。
- **版本对比。** 任选两个版本，连同图片或视频并排看。还可以看方法的每个部分贡献多大，以及结果怎样随某个参数变化。

## 记录

![实验写出结果文件，agent 维护三个文本文件，记录版本、问题和决定。脚本读取两边的内容，核对记录并比较重复实验，生成 digest.md 和 roadmap.html。agent 下次开工先读 digest.md，你在页面上看进展、做决定，你的决定再由 agent 写回文本文件。](docs/assets/records.zh-CN.svg)

- **文本文件。** agent 维护 `roadmap.toml`、`issues.toml` 和 `record.toml`，你也可以直接改。写法可以参考[示例项目](examples/terrain/research/)。
- **生成的文件。** 脚本生成 `digest.md`、`roadmap.html` 和 `readings.json`。它们也要提交到仓库，因为 `readings.json` 存着已删除实验的数字。
- **交接。** `digest.md` 用几页写明当前状态，换一个会话或换一个 agent，读完就能接着做。
- **更正。** 作废的结果会划掉，不再参与比较。依据它们判断的版本会列出来，逐个复查完为止。新决定写明取代哪一条旧决定。
- **由你决定。** 需要你决定的研究问题列在页面靠前的位置，附带建议。日常记录由 agent 维护。

## 与其他工具配合

训练脚本和实验跟踪工具照常使用。这个 skill 根据它们写出的结果文件工作，你要求时 agent 才会启动实验。

论文、笔记和研究问题可以用 [Research Desk](https://github.com/Zhangism/research-desk) 管理。两个 skill 都能单独使用。

## 参与贡献

欢迎在 [issues](https://github.com/Zhangism/research-roadmap/issues) 里反馈问题和想法。想改代码的人和 agent 可以先读 [AGENTS.md](AGENTS.md)。测试用 `python -m unittest discover tests` 运行，各版本的变化见[更新记录](CHANGELOG.md)。

## 免责声明

这个 skill 只把重复实验证实的差异算作进步。按这个标准，它自己有没有用还不好说。样本只有作者一个人，没有对照组，也没法换个随机种子把科研生涯重来一遍。

如果路线图最后通向一个漂亮的结果，功劳归你。如果一路都是“不采用”，至少排得很整齐。

## 许可证

[MIT](LICENSE)。个人使用和商用均免费。
