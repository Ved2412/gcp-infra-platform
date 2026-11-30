#!/usr/bin/env python3
"""Return the next fixture response and reject unexpected gcloud arguments."""

import json
import os
from pathlib import Path
import sys


directory = Path(os.environ["BOOTSTRAP_STUB_DIR"])
calls_path = directory / "calls.json"
calls = json.loads(calls_path.read_text())
responses = json.loads((directory / "responses.json").read_text())
index = len(calls)
args = sys.argv[1:]
calls_path.write_text(json.dumps([*calls, args]))
if index >= len(responses) or args != responses[index]["args"]:
    sys.exit(f"Unexpected stubbed gcloud call: {args!r}")

response = responses[index]
print(response.get("stdout", ""))
print(response.get("stderr", ""), file=sys.stderr)
sys.exit(response.get("exit", 0))
