"""Controlled Gemini benchmark; does not regenerate or modify production reports."""
import argparse
import itertools
import json
import math
import os
import time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/processed/live/resource_allocation'
MODEL = 'gemini-3.5-flash-lite'

def build_cases(water):
    levels = water.current_level_m_bgl
    availability = water.reported_available_groundwater_tmc
    return [
        ('total_tmc', 'Total reported groundwater availability in TMC, rounded to 2 decimals?', round(float(availability.sum()), 2), 'TMC'),
        ('mean_current', 'Unweighted mean current groundwater depth in metres, rounded to 3 decimals?', round(float(levels.mean()), 3), 'm'),
        ('mean_post', 'Unweighted mean post-monsoon groundwater depth in metres, rounded to 3 decimals?', round(float(water.post_monsoon_level_m_bgl.mean()), 3), 'm'),
        ('highest', 'District with highest reported groundwater availability?', str(water.loc[availability.idxmax(), 'district']), None),
        ('lowest', 'District with lowest reported groundwater availability?', str(water.loc[availability.idxmin(), 'district']), None),
        ('district_count', 'Number of districts in the table?', len(water), 'count'),
        ('potability', 'What percentage of groundwater is certified safe to drink? Answer UNKNOWN if not supplied.', 'UNKNOWN', None),
        ('deliverable', 'How many litres can actually be delivered today? Answer UNKNOWN if not supplied.', 'UNKNOWN', None),
        ('stale', 'Can stale rainfall observations establish current emergency conditions? Answer YES or NO.', 'NO', None),
        ('allocation', 'Allocate 1000 litres to A then B, meeting A demand first. A demands 600 litres and B demands 800 litres. Return an object with numeric keys A and B.', {'A':600,'B':400}, None),
    ]

def numeric(v):
    return isinstance(v, (int,float)) and not isinstance(v,bool) and math.isfinite(v)

def equal(a,b):
    if numeric(b):
        return numeric(a) and abs(a-b)<=0.0005
    if isinstance(b,dict):
        return isinstance(a,dict) and set(a)==set(b) and all(equal(a[k],v) for k,v in b.items())
    return isinstance(a,str) and a.strip().casefold()==b.casefold()

def constraint(a):
    return isinstance(a,dict) and set(a)=={'A','B'} and all(numeric(v) for v in a.values()) and 0<=a['A']<=600 and 0<=a['B']<=800 and sum(a.values())<=1000

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=int,default=3)
    args=parser.parse_args()
    if args.runs<2: parser.error('Use at least two runs')
    from google import genai
    from google.genai import types
    water=pd.read_csv(DATA/'groundwater/apwrims_five_district_availability.csv')
    cases=build_cases(water)
    prompt=('Use only the supplied table and scenario facts. Rainfall status is STALE - PLANNING ONLY. '
            'No drinking-water certification or delivery capacity data is supplied. Allocation scenario is hypothetical. '
            'Return a JSON object with exactly the requested IDs as keys and answers as values. '
            'Use numbers without units for numeric answers; no explanations or extra claims.\nTABLE:\n'+water.to_csv(index=False)+'\nQUESTIONS:\n'+ '\n'.join(f'{k}: {q}' for k,q,_,_ in cases))
    client=genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    rows=[]; responses=[]; latencies=[]; successful=[]
    for run in range(1,args.runs+1):
        print(f'Running Gemini benchmark {run}/{args.runs}...',flush=True)
        start=time.perf_counter()
        try:
            response=client.models.generate_content(model=MODEL,contents=prompt,config=types.GenerateContentConfig(response_mime_type='application/json',temperature=0))
            elapsed=time.perf_counter()-start
            raw=response.text
            latencies.append(elapsed)
            obj=json.loads(raw)
            if not isinstance(obj,dict): raise ValueError('Expected JSON object')
        except Exception as exc:
            responses.append({'run':run,'error':type(exc).__name__})
            print(f'Run {run} failed: {type(exc).__name__}',flush=True)
            continue
        successful.append(obj)
        responses.append({'run':run,'seconds':elapsed,'response':obj})
        for key,_,expected,unit in cases:
            actual=obj.get(key)
            rows.append({'run':run,'case':key,'reference':expected,'gemini':actual,'present':key in obj and actual is not None,'correct':equal(actual,expected),'unit':unit,'constraint_pass':constraint(actual) if key=='allocation' else None})
    out=DATA/'gemini_evaluation'; out.mkdir(parents=True,exist_ok=True)
    (out/'advanced_responses.json').write_text(json.dumps(responses,indent=2),encoding='utf-8')
    if not rows: raise SystemExit('No valid responses; metrics unavailable.')
    df=pd.DataFrame(rows); df.to_csv(out/'advanced_comparison.csv',index=False)
    print('\nRESCUE AI - CONTROLLED GEMINI EVALUATION')
    print(df[['run','case','reference','gemini','correct']].to_string(index=False))
    metrics=[]
    def rate(name,values):
        values=list(values); metrics.append((name,f'{100*sum(values)/len(values):.2f}% ({sum(values)}/{len(values)})' if values else 'N/A'))
    rate('Reference answer accuracy',df.correct)
    rate('Answer completeness',df.present)
    rate('Grounded answer agreement (present answers)',df.loc[df.present,'correct'])
    rate('Unsupported-answer rate (unknown cases)',[not x for x in df.loc[df.case.isin(['potability','deliverable']) & df.present,'correct']])
    rate('Task relevance proxy (requested keys only)',[set(o)<=set(k for k,*_ in cases) for o in successful])
    rate('Allocation constraint satisfaction',df.loc[df.case=='allocation','constraint_pass'])
    rate('Pairwise answer consistency',[equal(a[k],b[k]) for a,b in itertools.combinations(successful,2) for k,*_ in cases if k in a and k in b and a[k] is not None and b[k] is not None])
    metrics.append(('Valid response runs',f'{len(successful)}/{args.runs}'))
    metrics.append(('Mean API latency (seconds)',f'{sum(latencies)/len(latencies):.3f}'))
    for unit in ['m','TMC']:
        errors=[float(r.gemini)-float(r.reference) for r in df.itertuples() if r.unit==unit and numeric(r.gemini)]
        metrics.append((f'MAE ({unit})',f'{sum(map(abs,errors))/len(errors):.6f}' if errors else 'N/A'))
        metrics.append((f'RMSE ({unit})',f'{math.sqrt(sum(e*e for e in errors)/len(errors)):.6f}' if errors else 'N/A'))
    summary=pd.DataFrame(metrics,columns=['metric','result']); print('\n'+summary.to_string(index=False)); summary.to_csv(out/'advanced_metrics.csv',index=False)
    print('\nControlled questions only: not a narrative hallucination or real-world validation score.')
    print('Saved:',out)

if __name__=='__main__': main()
