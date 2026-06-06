"""
3-line emit example (FR-025).
Set METERSTACK_API_KEY in env.
"""
import os
from meterstack import MeterStack

client = MeterStack(api_key=os.environ.get("METERSTACK_API_KEY", ""))
print(client.emit("cust_xxx", "token_count", 1500))
