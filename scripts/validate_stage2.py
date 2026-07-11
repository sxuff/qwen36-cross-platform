#!/usr/bin/env python3
"""Deterministic Stage 2 scorer. Input is JSONL with case_id/output_text or harness prompt_text/output_text."""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def load(suite):
 p=ROOT/f"tasks/{suite}/cases.json"; return json.loads(p.read_text())["cases"]
def unwrap(text):
 m=re.fullmatch(r"\s*```(?:json|python)?\s*(.*?)\s*```\s*",text,re.S); return m.group(1) if m else text.strip()
def rows(path,cases,tools=None):
 by_prompt={c.get("prompt",prompt(c,tools)):c["id"] for c in cases}
 for line in Path(path).read_text().splitlines():
  r=json.loads(line); cid=r.get("case_id") or by_prompt.get(r.get("prompt_text")); yield cid,r.get("output_text","")
def prompt(c,tools=None):
 if "messages" in c:
  return "TOOLS\n"+json.dumps(tools,sort_keys=True,separators=(",",":"))+"\nMESSAGES\n"+json.dumps(c["messages"],sort_keys=True,separators=(",",":"))+"\nReturn JSON only with the exact OpenAI-style tool_calls envelope. Function arguments must be a JSON string."
 if "documents" in c: return "DOCUMENTS\n"+"\n".join(f'[{d["id"]}] {d["text"]}' for d in c["documents"])+"\nQUESTION\n"+c["question"]+'\nReturn JSON only with exactly this shape: {"answer":"...","citations":["document-id"]}. If the answer is not present, return exactly {"answer":"UNKNOWN","citations":[]}.'
 return c["prompt"]
def schema(v,s,path="arguments"):
 if s.get("type")=="object":
  if not isinstance(v,dict): raise ValueError(path+" must be object")
  if set(s.get("required",[]))-set(v): raise ValueError(path+" missing required")
  if s.get("additionalProperties") is False and set(v)-set(s["properties"]): raise ValueError(path+" extra property")
  for k,x in v.items(): schema(x,s["properties"][k],path+"."+k)
 elif s.get("type")=="array":
  if not isinstance(v,list): raise ValueError(path+" must be array")
  for x in v: schema(x,s["items"],path)
 elif s.get("type")=="string":
  if not isinstance(v,str): raise ValueError(path+" must be string")
  if "enum" in s and v not in s["enum"]: raise ValueError(path+" enum")
  if "pattern" in s and not re.fullmatch(s["pattern"],v): raise ValueError(path+" pattern")
 elif s.get("type")=="integer":
  if not isinstance(v,int) or isinstance(v,bool) or v<s.get("minimum",v): raise ValueError(path+" integer")
def score(suite,c,text,tools=None):
 try:
  if suite=="coding":
   code=unwrap(text)
   with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"check.py"; p.write_text(code+"\n"+c["tests"]+"\n")
    x=subprocess.run([sys.executable,"-I",str(p)],capture_output=True,text=True,timeout=5)
   return x.returncode==0,(x.stderr or x.stdout)[-1000:]
  obj=json.loads(unwrap(text))
  if suite=="retrieval":
   if set(obj)!={"answer","citations"}: raise ValueError("exact answer/citations keys required")
   return obj==c["expected"],"mismatch" if obj!=c["expected"] else ""
  if set(obj)!={"tool_calls"} or not isinstance(obj["tool_calls"],list): raise ValueError("tool_calls array required")
  got=[]
  for call in obj["tool_calls"]:
   if set(call)!={"id","type","function"} or call["type"]!="function" or not isinstance(call["id"],str): raise ValueError("invalid call envelope")
   fn=call["function"]
   if set(fn)!={"name","arguments"} or fn["name"] not in tools or not isinstance(fn["arguments"],str): raise ValueError("invalid function")
   args=json.loads(fn["arguments"]); schema(args,tools[fn["name"]]); got.append({"name":fn["name"],"arguments":args})
  return got==c["expected"],"mismatch" if got!=c["expected"] else ""
 except Exception as e: return False,f"{type(e).__name__}: {e}"
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("suite",choices=["coding","tools","retrieval"]); ap.add_argument("results"); ap.add_argument("--emit-prompts",action="store_true"); a=ap.parse_args()
 data=json.loads((ROOT/f"tasks/{a.suite}/cases.json").read_text()); cases=data["cases"]
 if a.emit_prompts:
  for c in cases:
   print(json.dumps({"case_id":c["id"],"prompt":prompt(c,data.get("tools"))}))
  return
 lookup={c["id"]:c for c in cases}; reports=[]
 for cid,text in rows(a.results,cases,data.get("tools")):
  if cid not in lookup: reports.append({"case_id":cid,"passed":False,"detail":"unknown case"}); continue
  ok,detail=score(a.suite,lookup[cid],text,data.get("tools")); reports.append({"case_id":cid,"passed":ok,"detail":detail})
 print(json.dumps({"suite":a.suite,"passed":sum(x["passed"] for x in reports),"total":len(reports),"cases":reports},indent=2)); sys.exit(0 if reports and all(x["passed"] for x in reports) else 1)
if __name__=="__main__": main()
