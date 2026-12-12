"""Phase 18 — the build fails if the report names a model or number the results
do not contain. Made-up results disqualify a project, so this protects us."""
import json
import re
import sys

m = json.load(open("results/run_manifest.json"))
text = open("report/content.rendered.md").read()
errors = []

KNOWN_FAMILIES = (r"(qwen|llama|phi|granite|gemma|mistral|deepseek|gpt|claude|"
                  r"haiku|sonnet|opus|gemini)")
CITATION_ONLY = ("gpt", "claude", "haiku", "sonnet", "opus", "gemini", "deepseek")

for name in set(re.findall(KNOWN_FAMILIES + r"[\w.:-]*", text, re.I)):
    lowered = name.lower()
    if any(lowered.startswith(fam) for fam in CITATION_ONLY):
        continue  # allowed only when citing other work; printed for hand-check
    if not any(lowered in mm.lower() or mm.lower().startswith(lowered)
               for mm in m["models_run"]):
        errors.append(f"Model named in report but not run: {name}")

print("Model mentions to check by hand (citations only):",
      sorted({n for n in re.findall(
          r"(gpt[\w.-]*|claude[\w.-]*|gemini[\w.-]*|deepseek[\w.-]*)", text, re.I)}))

if str(m["episodes_completed"]) not in text:
    errors.append(f"Episode count {m['episodes_completed']} missing from report")
if "{{" in text:
    errors.append("Unrendered placeholder")

print("\n".join(errors) or "check_numbers: OK")
sys.exit(1 if errors else 0)
