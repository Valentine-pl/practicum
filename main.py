import json
from pathlib import Path

from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, SystemMessage

from system_prompt import SYSTEM_PROMPT

BASE_DIR = Path(__file__).parent

with open(BASE_DIR / "config.json") as f:
    config = json.load(f)

model_key = "sonnet"
model_config = config[model_key]

llm = ChatBedrock(
    model_id=model_config["model_id"],
    region_name="us-east-1",
    model_kwargs={"temperature": 0.3, "max_tokens": 1024},
)

messages = [
    SystemMessage(content=SYSTEM_PROMPT),
    HumanMessage(content="Explain vector databases in two sentences."),
]

response = llm.invoke(messages)

print(response.content)

usage = response.usage_metadata or {}
input_tokens = usage.get("input_tokens", 0)
output_tokens = usage.get("output_tokens", 0)

input_cost = input_tokens / 1_000_000 * model_config["price_per_1m_input_usd"]
output_cost = output_tokens / 1_000_000 * model_config["price_per_1m_output_usd"]
total_cost = input_cost + output_cost

print()
print(f"Model: {model_config['model_id']}")
print(f"Input tokens:  {input_tokens}  (${input_cost:.6f})")
print(f"Output tokens: {output_tokens}  (${output_cost:.6f})")
print(f"Total cost:    ${total_cost:.6f}")
