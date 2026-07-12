#!/usr/bin/env python3
"""Validate outputs against the preserved Puzzle scoring logic."""
import ast,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def answer_text(x): return x.split('</think>',1)[-1].strip()
def first_json(x):
 x=answer_text(x)
 for m in re.finditer(r'\{',x):
  try:return json.JSONDecoder().raw_decode(x[m.start():])[0]
  except json.JSONDecodeError:pass
 return None
def fibonacci(x):
 text=answer_text(x);m=re.search(r'```(?:python)?\s*(.*?)```',text,re.S|re.I);code=m.group(1).strip() if m else text[text.find('def '):].strip() if 'def ' in text else text
 try:tree=ast.parse(code)
 except SyntaxError:return False
 if any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree)):return False
 if any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr!='append' for n in ast.walk(tree)):return False
 ns={'__builtins__':{'int':int,'len':len,'list':list,'range':range}}
 try:
  exec(compile(tree,'<generated>','exec'),ns);f=[v for v in ns.values() if callable(v)][-1]
  return f(0)==[] and f(1)==[0] and f(7)==[0,1,1,2,3,5,8]
 except Exception:return False
def score(case,out):
 if case['validator']=='final':return bool(re.search(rf'\bFINAL\s*:\s*{re.escape(case["expected"])}\b',answer_text(out),re.I))
 if case['validator']=='json_exact':return first_json(out)==case['expected']
 if case['validator']=='fibonacci':return fibonacci(out)
 return False
def prompt(case):
 if 'prompt' in case:return case['prompt']
 r=case['generated_records'];records=[r['template'].format(index=i) for i in range(r['count'])];records[r['override_index']]=r['override'];return case['prompt_prefix']+'\n'.join(records)
def main():
 cases=json.load(open(ROOT/'tasks/puzzle/cases.json'))['cases'];by={prompt(c):c for c in cases};rows=[]
 for p in sys.argv[1:]:
  for r in map(json.loads,open(p)):
   c=by.get(r.get('prompt_text'));ok=False if not c or r.get('error') else score(c,r.get('output_text',''));rows.append((r,c,ok))
 out={'rows':len(rows),'passed':sum(x[2] for x in rows),'failed':[{'sample_id':r['sample_id'],'case':c['id'] if c else 'unknown','seed':r['seed']} for r,c,ok in rows if not ok]}
 print(json.dumps(out,indent=2));return int(out['passed']!=out['rows'])
if __name__=='__main__':raise SystemExit(main())
