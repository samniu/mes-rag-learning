# mes-rag-learning

[English](README.md) | **中文**

一个面向工厂文档（SOP、设备手册、故障代码表）的小型 RAG 问答助手。
提一个问题，它只根据文档回答，并注明答案来自哪个文件、哪一节。
技术栈：Python 3.11 · LangChain · ChromaDB · OpenAI。

这份 README 按"开发日志"来写：一步一步做了什么、为什么这样做。

> **关于开发方式**：这个项目是我和 AI 结对编程（Claude）完成的。大部分代码由 AI 起草，
> 我负责定目标、运行验证，并写下这份笔记，把每一部分弄懂。

---

## 快速开始

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows 用：copy .env.example .env，然后在 .env 里填你的 OpenAI key
python ingest.py
python ask.py "注塑机 E-102 报警怎么处理？"
```

预期输出（措辞每次会略有不同）：

```
1. 停机，挂"维修中"牌子。
2. 检查冷却水进水温度是否在 20-25 °C……
3. 设定温度 80 °C；偏差超过 5 °C 通知维修……

Sources:
  - sop-e102.md § 2. Immediate action: stop the machine
  - sop-e102.md § 3. Check the cooling water
  - sop-e102.md § 4. Check the temperature controller
```

---

## 要解决的问题

车间里"E-102 报警了怎么办"的答案，一定写在某份 SOP 里。
通用聊天机器人也会回答，但它可能**编造**温度或步骤。在受监管的工厂里，给错一个数字比不回答更糟。

所以这个项目的规则是：**只根据我们自己的文档回答，并且每次都说明答案出自哪里。** 这正是 RAG 做的事。

## RAG 是什么（大白话）

RAG = Retrieval-Augmented Generation，检索增强生成。

1. **检索**：在文档里找出和问题最相关的几段。
2. **生成**：只把这几段交给大模型，告诉它"只能根据这些回答"。

就像开卷考试：不许凭记忆答，只能照着我们递过去的那几页答。

---

## 第 1 步：准备一份示例文档

`docs/sop-e102.md` 是一份简短的 SOP，主题是"E-102 报警：模具温度过高"，分 6 节：
报警含义、停机、检查冷却水（20-25 °C）、检查温控器（设定 80 °C，偏差超过 5 °C 通知维修）、
复位并空跑 3 个循环、记录。

文档特意用 `##` 二级标题分节，这些标题后面会变成答案里的"出处"。

## 第 2 步：把文档切成小段（`ingest.py`）

大模型处理小而集中的段落，比处理整本手册效果好。我分两轮切：

1. **按标题切**（`MarkdownHeaderTextSplitter`）：每个 `##` 小节变成一段，并记住自己的标题。
2. **按长度切**（`RecursiveCharacterTextSplitter`，每段 800 字符，重叠 100）：
   只有小节太长时才会用到。重叠是为了避免一句话被拦腰切成两半。

每一段都带两个标签：`source`（文件名）和 `section`（标题）。这份 SOP 会被切成 7 段（文档标题 + 6 节）。

## 第 3 步：把文字变成数字（向量 / embedding）

要找"相关"的段落，电脑得比较意思，而不是比较字面。
**embedding（向量化）** 把一段文字变成一长串数字，意思相近的文字，数字也相近。
比如"模具太烫"和"模具温度过高"，字不一样，但会落在很近的位置。

这里用的是 OpenAI 的 `text-embedding-3-small` 模型。

## 第 4 步：存进向量数据库（ChromaDB）

**ChromaDB** 把每一段连同它的数字和标签存在本地文件夹 `chroma_db/` 里。给它一个问题，它能很快找出最接近的几段。

`ingest.py` 每次入库前会先清空，所以重复运行不会产生重复数据。
如果不先清空，每运行一次就会多存一份，同一个章节会在出处里重复出现。

## 第 5 步：提问（`ask.py`）

1. 用同一个 embedding 模型把问题也变成数字。
2. 让 ChromaDB 找出最接近的 3 段（`RAG_TOP_K`，默认 3）。
3. 拼一段提示词：这 3 段内容，每段都标明文件和章节，再加上严格的要求：
   - **只能**根据这些内容回答
   - 如果内容里没有答案，就直接说没有
   - 步骤和数字必须照原文写
   - 用提问的语言回答
4. 发给聊天模型（默认 `gpt-4o-mini`），temperature 设为 0，也就是不发挥创意。
5. 先打印答案，再打印出处列表。

问一个文档里没有的问题（比如"E-305 报警"），它应该回答"文档里找不到"，而不是编一个答案。

## 第 6 步：别把 key 提交到 GitHub

OpenAI 的 key 放在 `.env` 文件里，这个文件已经写进 `.gitignore`，不会被提交。
`.env.example` 用一个假 key 展示格式。`rag_config.py` 负责读取它；没填 key 时，会给出清楚的提示并停止。

## 第 7 步：不需要 key 也能跑的测试（`tests/test_pipeline.py`）

在测试里调用 OpenAI 既花钱又需要联网，所以测试换成了 LangChain 自带的**假向量模型**和**假聊天模型**。测试检查三件事：

- SOP 切段后，每段的文件名和章节都正确
- 入库两次，段数不变（没有重复）
- 提问能返回（假的）答案，并且出处指向 `sop-e102.md`

运行 `pytest -q`，看到 `2 passed`，全程不需要 key。

---

## 目录结构

```
ingest.py        读取 docs/，按章节切段，存进 ChromaDB
ask.py           检索、调用模型、打印答案和出处
rag_config.py    路径、模型名，读取 .env
docs/sop-e102.md 示例 SOP
tests/           离线测试
.env.example     key 模板（复制成 .env 使用）
```

可以在 `.env` 里修改：`OPENAI_EMBED_MODEL`、`OPENAI_CHAT_MODEL`、`RAG_TOP_K`。

## 已知限制

- 需要 OpenAI API key，按量计费。
- 目前只有一份示例文档，检索效果还没有经过真正的考验。
- 测试用的是假模型，真实回答的质量要人工检查。
- 只有命令行，还没有网页界面。

## 路线图

1. ✅ 能跑起来的骨架
2. ✅ 入库 ChromaDB、带出处的问答、离线测试
3. 加入故障代码表和设备保养手册；准备一组固定的测试问题
4. 简单的网页问答界面；收尾打磨
