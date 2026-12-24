"""D1 冒烟脚本：本地加载 Embedding 模型，编码中文问句 + 英文代码并记录耗时/维度。"""

import os
import time

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

model_name = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

t0 = time.perf_counter()
model = SentenceTransformer(model_name, device="cpu")
t1 = time.perf_counter()

texts = [
    "parse_url 做了什么？它收到了哪些参数？",
    'def parse_url(url: str) -> ParseResult:\n    """Parse a URL."""\n    ...',
]
vecs = model.encode(texts, normalize_embeddings=True)
t2 = time.perf_counter()

print("model:", model_name)
print("shape:", vecs.shape)  # 期望 (2, 384)
print("load_s:", round(t1 - t0, 2))
print("encode_s:", round(t2 - t1, 3))
