#!/usr/bin/env python3
"""Regenerate final long-context SVG figures directly from append-only raw JSONL."""
from __future__ import annotations
import argparse, glob, json, statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

TARGETS={
 'GX10 NVFP4 + MTP': ('apple-m2-max-64gb-NO',),
}

def configs(root=ROOT):
 out=[]
 for p in glob.glob(str(root/'raw-results/run-*'/'config.resolved.json')):
  c=json.load(open(p)); n=c.get('name','')
  if ('gx10-nvfp4-mtp-on-retrieval' not in n and 'm2max-mlx4-retrieval' not in n): continue
  if not any(x in n for x in ('32k','128k','256k')): continue
  rp=Path(p).with_name('results.jsonl'); rows=[json.loads(x) for x in open(rp)] if rp.exists() else []
  out.append((c,rows))
 return out

def selected(root=ROOT):
 # For duplicate retries, prefer no-warmup configs, then greatest timeout.
 cs=configs(root); best={}
 for c,rows in cs:
  n=c['name']; score=(int(c.get('workload',{}).get('warmup_repetitions',0)==0),float(c['endpoint']['timeout_seconds']))
  if score>best.get(n,((-1,-1),None))[0]: best[n]=(score,(c,rows))
 return [x[1] for x in best.values()]

def aggregate(root=ROOT):
 groups={}
 for c,rows in selected(root):
  n=c['name']; platform='GX10 NVFP4 + MTP' if 'gx10' in n else 'M2 Max MLX 4-bit'
  ctx=next(int(k[:-1]) for k in ('32k','128k','256k') if k in n)
  g=groups.setdefault((platform,ctx),{'rows':[],'expected':0})
  g['expected']+=len(c['workload']['prompts'])
  g['rows'] += [r for r in rows if not r.get('error') and r.get('ttft_seconds') is not None]
 out={}
 for key,g in groups.items():
  # Deduplicate by deterministic sample ID across accidental reruns.
  rows={r['sample_id']:r for r in g['rows']}.values()
  rows=list(rows)
  if rows:
   out[key]={'ttft':statistics.median(r['ttft_seconds'] for r in rows),
             'decode':statistics.median(r['decode_tokens_per_second'] for r in rows),
             'completed':len(rows),'expected':g['expected']}
 return out

def esc(s): return s.replace('&','&amp;').replace('<','&lt;')
def line_chart(data,metric,title,ylabel,path):
 W,H=1000,620; L,R,T,B=100,50,70,90; colors={'GX10 NVFP4 + MTP':'#22c55e','M2 Max MLX 4-bit':'#60a5fa'}
 vals=[v[metric] for v in data.values()]; ymax=max(vals)*1.12
 def x(ctx): return L+(ctx-32)/(256-32)*(W-L-R)
 def y(v): return T+(1-v/ymax)*(H-T-B)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
 '<rect width="100%" height="100%" fill="#0b1220"/>',f'<text x="{L}" y="38" fill="white" font-size="26" font-family="sans-serif" font-weight="700">{esc(title)}</text>']
 for i in range(6):
  val=ymax*i/5; yy=y(val);s+= [f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#334155"/>',f'<text x="{L-12}" y="{yy+5:.1f}" text-anchor="end" fill="#94a3b8" font-size="14" font-family="sans-serif">{val:.0f}</text>']
 for ctx in (32,128,256): s += [f'<text x="{x(ctx):.1f}" y="{H-B+32}" text-anchor="middle" fill="#cbd5e1" font-size="16" font-family="sans-serif">{ctx}K</text>']
 for platform in colors:
  pts=sorted((ctx,v[metric]) for (p,ctx),v in data.items() if p==platform)
  if not pts: continue
  poly=' '.join(f'{x(c):.1f},{y(v):.1f}' for c,v in pts);s.append(f'<polyline points="{poly}" fill="none" stroke="{colors[platform]}" stroke-width="4"/>')
  for c,v in pts:s += [f'<circle cx="{x(c):.1f}" cy="{y(v):.1f}" r="7" fill="{colors[platform]}"/>',f'<text x="{x(c):.1f}" y="{y(v)-14:.1f}" text-anchor="middle" fill="white" font-size="14" font-family="sans-serif">{v:.1f}</text>']
 for i,p in enumerate(colors): s += [f'<rect x="{L+i*260}" y="{H-34}" width="18" height="18" fill="{colors[p]}"/>',f'<text x="{L+26+i*260}" y="{H-19}" fill="#e2e8f0" font-size="15" font-family="sans-serif">{esc(p)}</text>']
 s += [f'<text transform="translate(24 {H/2}) rotate(-90)" text-anchor="middle" fill="#cbd5e1" font-size="16" font-family="sans-serif">{esc(ylabel)}</text>','</svg>']
 path.write_text('\n'.join(s))

def completion_chart(data,path):
 W,H=1000,560; L,R,T,B=100,50,70,100; entries=sorted(data.items(),key=lambda x:(x[0][1],x[0][0])); barw=(W-L-R)/len(entries)*.62; step=(W-L-R)/len(entries)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="100%" height="100%" fill="#0b1220"/>',f'<text x="{L}" y="38" fill="white" font-size="26" font-family="sans-serif" font-weight="700">Long-context request completion</text>']
 for i in range(5):
  pct=i*25;yy=T+(1-pct/100)*(H-T-B);s += [f'<line x1="{L}" y1="{yy}" x2="{W-R}" y2="{yy}" stroke="#334155"/>',f'<text x="{L-12}" y="{yy+5}" text-anchor="end" fill="#94a3b8" font-size="14" font-family="sans-serif">{pct}%</text>']
 for i,((p,ctx),v) in enumerate(entries):
  pct=100*v['completed']/v['expected'];x=L+i*step+(step-barw)/2;y=T+(1-pct/100)*(H-T-B);h=H-B-y;color='#22c55e' if p.startswith('GX10') else '#60a5fa'
  s += [f'<rect x="{x:.1f}" y="{y:.1f}" width="{barw:.1f}" height="{h:.1f}" fill="{color}"/>',f'<text x="{x+barw/2:.1f}" y="{y-10:.1f}" text-anchor="middle" fill="white" font-size="14" font-family="sans-serif">{v["completed"]}/{v["expected"]}</text>',f'<text transform="translate({x+barw/2:.1f} {H-B+12}) rotate(35)" fill="#cbd5e1" font-size="12" font-family="sans-serif">{esc(p)} {ctx}K</text>']
 s.append('</svg>');path.write_text('\n'.join(s))

def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--data-root',type=Path,default=ROOT)
 parser.add_argument('--output',type=Path,default=ROOT/'figures')
 args=parser.parse_args()
 out=args.output; out.mkdir(parents=True,exist_ok=True)
 data=aggregate(args.data_root)
 if not data: raise SystemExit(f'No retained long-context rows found under {args.data_root / "raw-results"}')
 line_chart(data,'ttft','TTFT versus context','Median TTFT, seconds',out/'ttft-vs-context.svg')
 line_chart(data,'decode','Decode throughput versus context','Median decode, tokens/s',out/'decode-vs-context.svg')
 completion_chart(data,out/'request-completion-vs-context.svg')
 try:
  from importlib import import_module
  cairosvg=import_module('cairosvg')
  for name in ('ttft-vs-context','decode-vs-context','request-completion-vs-context'):
   cairosvg.svg2png(url=str(out/f'{name}.svg'),write_to=str(out/f'{name}.png'),output_width=1600)
 except ImportError:
  pass
 (out/'README.md').write_text('# Figures\n\nGenerated by `python scripts/generate_final_figures.py --data-root data --output figures`.\n\n- `ttft-vs-context.svg`\n- `decode-vs-context.svg`\n- `request-completion-vs-context.svg`\n\nPower, energy, peak-memory, and concurrency charts are intentionally absent because the final dataset does not contain defensible comparable measurements for those axes.\n')
 print(json.dumps({f'{p} {c}K':v for (p,c),v in data.items()},indent=2))
if __name__=='__main__':main()
