# sentence-transformers 本地模型加载与下载

> 领域/分类：`llm / 03-engineering` ｜ 来源问题：2026-12-18 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：无

## 1. 我当时的问题

- 原问题：本地跑 Embedding 模型，需要先单独下载模型文件，还是代码里调用时发现缺失会自动下载？
- 为什么问它：D1 要验证本机 CPU 能加载 `paraphrase-multilingual-MiniLM-L12-v2` 并输出 384 维向量。

## 2. 一句话结论

不用提前手动下载。`SentenceTransformer("模型名")` 首次调用时会检查本地缓存，缺失则自动从 HuggingFace 下载并缓存
（默认 `~/.cache/huggingface/hub`）；之后离线即可加载。也可以提前用 `huggingface-cli download` 预下载。

## 3. 原理展开

- 加载流程：构造 `SentenceTransformer(model_name_or_path)` → 查本地缓存 → 未命中则下载权重/配置/tokenizer → 加载到内存（CPU 推理）。
- 模型名对应的仓库：`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`，输出 384 维。
- 编码 API：
  ```python
  from sentence_transformers import SentenceTransformer

  model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", device="cpu")
  vecs = model.encode(["parse_url 做了什么？", "def parse_url(url): ..."], normalize_embeddings=True)
  print(vecs.shape)  # (2, 384)
  ```
- 常用环境变量：
  - `HF_HOME`：改缓存根目录；`HF_HUB_OFFLINE=1` 强制离线（缓存缺失会报错）。
  - `HF_ENDPOINT=https://hf-mirror.com`：国内网络下载 HuggingFace 失败时的镜像（仅首次下载有用）。
- 计时注意：首次 `encode` 包含模型加载 + 首次推理初始化，应把冷启动与热身后的耗时分开记录。
- 本机约束：只有核显/CPU，`device="cpu"` 即可；模型权重约几百 MB，加载后内存占用需留意（本机 3.8Gi）。

## 4. 与本项目的关系

- README 指定 `EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`、`EMBEDDING_DIM=384`。
- D1 需记录：下载/加载耗时、编码一句中文与一段英文代码的耗时、输出维度 384。
- D9 建 Qdrant collection 时维度必须等于这里的 384。
- 若内存吃紧，降级方案 `fastembed + BAAI/bge-small-zh-v1.5`（512 维，ONNX），需记录在 `decisions.md`。

## 4.1 补充：CPU / GPU 设备怎么选（2026-12-19 实测）

- WSL 能不能用 GPU：看 `nvidia-smi` 和 `/dev/dxg` 是否存在；Windows 驱动装好后 WSL 会透传 GPU 驱动库
  （`/usr/lib/wsl/lib/libcuda.so`），但 **PyTorch 还必须是 CUDA 版本**才能用。
  `torch.version.cuda is None` 或 `torch.cuda.is_available() == False` 说明装的是 CPU wheel。
- 本机实测：GPU 为 MX450（2048MiB 显存），当前 torch 为 `2.16.0+cpu`；
  CPU 上 MiniLM 模型（384 维，缓存约 458MB）encode 吞吐约 **89–105 条短文本/秒**（batch_size=32）。
- 为什么小模型不必急着上 GPU：2GB 显存需分给 CUDA 上下文 + 模型权重 + batch 激活，易 OOM；
  CUDA wheel 体积大、更换 torch 源麻烦；短 query 场景 CUDA 初始化开销也会吃掉收益。
- 选型原则：**先看模型规模和指标收益，再看硬件**。387 维小模型 CPU 够用时，把时间花在召回指标与分块策略上
  比换 GPU 更划算；大模型（bge-m3 等）在 2GB 显存上本来也放不下。

## 5. 跨领域关联

- 主知识点：本篇
- 相关：`../../python/03-engineering/01-env-file-and-secrets.md`（配置项读取）

## 6. 自测题

1. 首次调用 `SentenceTransformer(...)` 时模型从哪里来？缓存目录默认在哪？
2. 为什么冷启动耗时要与热身后的编码耗时分开记录？
3. 换了 Embedding 模型后，为什么 Qdrant collection 维度会出问题？项目怎么规避？

## 7. 常见误区 / 面试追问

- 误区：以为必须先在代码外手动下载模型才能用。
- 误区：以为 `encode` 返回 Python list；实际是 numpy 数组（可 `.tolist()`）。
- 追问：`normalize_embeddings=True` 的作用是什么？对余弦相似度有什么影响？
