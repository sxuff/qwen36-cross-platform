import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("stage2",ROOT/"scripts/validate_stage2.py")
stage2=importlib.util.module_from_spec(spec); spec.loader.exec_module(stage2)

def fixture(suite):
 return json.loads((ROOT/f"tasks/{suite}/cases.json").read_text())

def test_retrieval_keys_are_exact_and_not_present_is_strict():
 cases=fixture("retrieval")["cases"]
 for c in cases:
  ok,_=stage2.score("retrieval",c,json.dumps(c["expected"])); assert ok
 c=next(x for x in cases if x["id"]=="not-present")
 assert not stage2.score("retrieval",c,'{"answer":"not found","citations":[]}')[0]
 assert not stage2.score("retrieval",c,'{"answer":"UNKNOWN","citations":[],"note":"x"}')[0]

def test_tool_schema_and_openai_envelope():
 data=fixture("tools"); c=data["cases"][0]
 good={"tool_calls":[{"id":"any","type":"function","function":{"name":"weather","arguments":"{\"city\":\"Oslo\",\"unit\":\"C\"}"}}]}
 assert stage2.score("tools",c,json.dumps(good),data["tools"])[0]
 good["tool_calls"][0]["function"]["arguments"]={"city":"Oslo","unit":"C"}
 assert not stage2.score("tools",c,json.dumps(good),data["tools"])[0]

def test_all_retrieval_prompts_are_roughly_4k_context():
 for c in fixture("retrieval")["cases"]:
  size=len(stage2.prompt(c))
  assert 12000 <= size <= 30000

def test_coding_hidden_assertions_execute():
 c=fixture("coding")["cases"][0]
 ok,detail=stage2.score("coding",c,"def dedupe(items):\n return list(dict.fromkeys(items))")
 assert ok,detail
 assert not stage2.score("coding",c,"def dedupe(items): return items")[0]
