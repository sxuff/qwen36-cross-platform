#!/usr/bin/env python3
import copy,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from validate_puzzle import prompt
cases=json.load(open(ROOT/'tasks/puzzle/cases.json'))['cases'];prompts=[prompt(c) for c in cases]
targets={
 'gx10':ROOT/'configs/stage2/gx10-nvfp4-mtp-on-coding-4k-seed11.json',
 'm2max':ROOT/'configs/stage2/m2max-mlx4-coding-4k-seed11.json'}
for machine,path in targets.items():
 base=json.load(open(path))
 for seed in range(5):
  c=copy.deepcopy(base);c['name']=f'final-{machine}-puzzle-seed{seed}';c['generation'].update({'max_tokens':256,'temperature':1.0,'top_p':0.95,'seed':seed});c['workload'].update({'prompts':prompts,'repetitions':1,'warmup_repetitions':0,'cache_state':'cold_prompt'});c['tags'].update({'suite':'preserved-puzzle-quality-v1','quality_task':'puzzle-v1','stage':'final','seed':str(seed)});out=ROOT/f'configs/final/{machine}-puzzle-seed{seed}.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(c,indent=2)+'\n')
