"""Calibrate fuzzy name thresholds from labeled pairs; never changes identifier or amount rules."""
import argparse,csv,json
from itertools import product
from engine import compare_names,config,BASE

def main():
    p=argparse.ArgumentParser();p.add_argument('pairs',help='CSV: wagesheet_name,ecr_name,match (0/1)');p.add_argument('--apply',action='store_true');a=p.parse_args()
    with open(a.pairs,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    if not rows or set(r['match'] for r in rows)!={'0','1'}:raise SystemExit('Provide positive and negative labeled examples')
    base=config();best=None
    for high,token,review in product([90,93,95,97,99,100],[75,80,85,90,95],[70,75,80,85]):
        cfg={**base,'auto_match_score':high,'min_token_score':token,'review_score':review};fp=tp=fn=0
        for r in rows:
            s,_=compare_names(r['wagesheet_name'],r['ecr_name'],cfg);actual=r['match']=='1';pred=s=='Matched';fp+=pred and not actual;tp+=pred and actual;fn+=actual and not pred
        rank=(fp,fn,-high,-token)
        if best is None or rank<best[0]:best=(rank,cfg,{'false_accepts':fp,'true_accepts':tp,'unaccepted_true_matches':fn})
    print(json.dumps({'recommended':best[1],'calibration_metrics':best[2]},indent=2))
    if a.apply:(BASE/'matching_rules.json').write_text(json.dumps(best[1],indent=2)+'\n')
if __name__=='__main__':main()
