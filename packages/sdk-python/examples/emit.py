"""
3-line emit example (FR-025).
Set TOKENTOLL_API_KEY in env.
"""
import os
from tokentoll import TokenToll

client = TokenToll(api_key=os.environ.get("TOKENTOLL_API_KEY", ""))
print(client.emit("cust_xxx", "token_count", 1500))
