import os
import time
import traceback
from typing import Literal
from pydantic import SecretStr

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

load_dotenv()

llm = ChatOpenAI(
    model=os.environ["LLM_MODEL"],
    base_url=os.environ["LLM_BASE_URL"],
    api_key=SecretStr(os.environ["LLM_API_KEY"]),
    temperature=0,
    timeout=60,
    default_headers={"x-opencode-session": "codebase-agent-d1"},
)

# 普通对话
t = time.perf_counter()
resp = llm.invoke("用一句话解释什么是API")
print("[chat]", resp.content)
print("[chat_ms]", round((time.perf_counter() - t) * 1000))

# 结构化输出
class Route(BaseModel):
    route: Literal["content", "relation"]

try:
    t = time.perf_counter()
    out = llm.with_structured_output(Route).invoke("谁调用了parse_url")
    print("[structured]", out)
    print("[structured_ms]", round((time.perf_counter() - t) * 1000))
except Exception as e:
    print("[structured FAIL]", repr(e))
    traceback.print_exc()
