"""Phase 18 — fill report placeholders from numbers.json."""
import json
import re
import sys

N = json.load(open("report/numbers.json"))
src = open("report/content.md").read()
missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", src)) - N.keys())
if missing:
    sys.exit(f"Unfilled placeholders: {missing}")
open("report/content.rendered.md", "w").write(
    re.sub(r"\{\{(\w+)\}\}", lambda m: str(N[m.group(1)]), src))
print(f"rendered {len(N)} values into report/content.rendered.md")
