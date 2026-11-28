"""Auditable reconciliation; no sample-specific identifiers or amounts."""
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import re, json, unicodedata
import pdfplumber
from rapidfuzz.fuzz import ratio
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill
BASE=Path(__file__).resolve().parent

def config(): return json.loads((BASE/'matching_rules.json').read_text())
def norm(s): return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',str(s or '')).casefold()))
def identifier(v,length):
    if isinstance(v,float) and v.is_integer(): v=int(v)
    s=str(v or '').strip()
    if re.fullmatch(r'\d+\.0+',s): s=s.split('.')[0]
    return s if re.fullmatch(r'\d{'+str(length)+r'}',s) else None

def money(v):
    try:
        d=Decimal(str(v).replace(',','').strip())
        if not d.is_finite() or d<0: raise ValueError('Invalid non-negative contribution')
        return d
    except (InvalidOperation,TypeError): raise ValueError('Invalid contribution amount')

def compare_names(a,b,cfg):
    a,b=norm(a),norm(b)
    if not a or not b:return 'Review required',0
    aa,bb=sorted(a.split()),sorted(b.split())
    if aa==bb:return 'Matched',100
    score=ratio(' '.join(aa),' '.join(bb))
    # Require same number of tokens and only one minor typo; never accept initials/subsets.
    if len(aa)==len(bb) and score>=cfg['auto_match_score']:
        scores=[ratio(x,y) for x,y in zip(aa,bb)]
        if sum(x!=y for x,y in zip(aa,bb))==1 and min(scores)>=cfg['min_token_score'] and min(map(len,aa+bb))>=3:
            return 'Matched',score
    if score>=cfg['review_score']:return 'Review required',score
    return 'Name mismatch',score

def parse_wage(path):
    wb=load_workbook(path,read_only=True,data_only=True)
    required=['name','uan','ip number','agency','state','esic 0 75','pf 12']
    for ws in wb:
        headers=None
        for idx,row in enumerate(ws.values,1):
            cells=[norm(v) for v in row]
            if headers is None:
                if all(x in cells for x in required):headers={x:cells.index(x) for x in required}; records=[]
                elif idx>=30:break
                continue
            if not any(v is not None for v in row):continue
            if norm(row[headers['name']]) in ('total','grand total'):continue
            def get(k):return row[headers[k]]
            records.append({'Name':str(get('name') or ''),'UAN':str(get('uan') or ''),'IP Number':str(get('ip number') or ''),'Agency':str(get('agency') or ''),'State':str(get('state') or ''),'PF':get('pf 12'),'ESIC':get('esic 0 75'),'Wage row':idx})
        if headers is not None:
            wb.close()
            if not records:raise ValueError('Wagesheet has no employees')
            return records
    wb.close();raise ValueError('Wagesheet required headers not found')

NUM=r'\d[\d,]*(?:\.\d+)?'
PF=re.compile(r'^\s*\d+\s+(\d{12})\s+(.+?)\s+('+NUM+r')\s+('+NUM+r')\s+('+NUM+r')\s+('+NUM+r')\s+('+NUM+r')\s+('+NUM+r')\s+('+NUM+r')\s+\d+\s*$')
ESIC=re.compile(r'^\s*\d+\s+(?:\S+\s+)?(\d{10})\s+(.+?)\s+\d+\s+('+NUM+r')\s+('+NUM+r')(?:\s+.*)?$')

def split_pf_names(s):
    words=s.split()
    if len(words)%2==0 and words[:len(words)//2]==words[len(words)//2:]:return ' '.join(words[:len(words)//2]),' '.join(words[len(words)//2:])
    # Without column geometry, unequal name columns are ambiguous, not guessed.
    return s,''

def parse_ecr(path,kind):
    records=[]; errors=[]; expected=None
    with pdfplumber.open(path) as pdf:
        for page_no,page in enumerate(pdf.pages,1):
            text=page.extract_text() or ''
            if not text.strip():errors.append(f'Page {page_no}: no text; scanned PDF requires OCR/review');continue
            m=re.search(r'Total Members\s+(\d+)',text,re.I)
            if m and kind=='PF':expected=int(m.group(1))
            found=[]
            # Prefer geometry-aware tables when column headers are recognized.
            for table in page.extract_tables() or []:
                mapping=None
                for row in table:
                    cells=[norm(v) for v in row]
                    if kind=='PF' and 'uan' in cells and 'ee' in cells and 'name as per ecr' in cells:
                        mapping=(cells.index('uan'),cells.index('name as per ecr'),cells.index('ee'));continue
                    if kind=='ESIC' and 'ip number' in cells and 'ip name' in cells and 'ip contribution' in cells:
                        mapping=(cells.index('ip number'),cells.index('ip name'),cells.index('ip contribution'));continue
                    if mapping:
                        i,n,a=mapping; ident=identifier(row[i],12 if kind=='PF' else 10)
                        if ident:
                            try:found.append({'id':ident,'name':str(row[n] or ''),'amount':money(row[a]),'page':page_no,'raw':' | '.join(str(v or '') for v in row),'ambiguous':False})
                            except ValueError:errors.append(f'Page {page_no}: invalid amount')
            # Fallback to anchored text patterns; join wrapped lines until next row.
            lines=text.splitlines(); rowstart=re.compile(r'^\s*\d+\s+'+(r'\d{12}\b' if kind=='PF' else r'(?:\S+\s+)?\d{10}\b'))
            starts=[i for i,l in enumerate(lines) if rowstart.match(l)]
            seen=Counter(r['id'] for r in found)
            for i in starts:
                match=None; raw=lines[i]
                for k in range(i,min(i+5,len(lines))):
                    if k>i:
                        if rowstart.match(lines[k]):break
                        raw+=' '+lines[k].strip()
                    match=(PF if kind=='PF' else ESIC).match(raw)
                    if match:break
                if not match:errors.append(f'Page {page_no}: unparsed member row');continue
                g=match.groups(); ident=g[0]
                if seen[ident]:seen[ident]-=1;continue
                name,repo=split_pf_names(g[1]) if kind=='PF' else (g[1],'')
                found.append({'id':ident,'name':name,'amount':money(g[6] if kind=='PF' else g[3]),'page':page_no,'raw':raw,'ambiguous':kind=='PF' and not repo})
            records.extend(found)
            if not found and not re.search(r'\b(?:total|summary|challan)\b',text,re.I):errors.append(f'Page {page_no}: no recognizable member rows')
    if expected is not None and len(records)!=expected:errors.append(f'PF declared {expected} members; parsed {len(records)}')
    if not records:raise ValueError(f'{kind}: no member records extracted. Check PDF type or use a searchable/OCR-converted PDF.')
    return records,errors

def reconcile(wages,records,errors,kind,cfg):
    key='UAN' if kind=='PF' else 'IP Number'; length=12 if kind=='PF' else 10
    idx=defaultdict(list)
    for r in records:idx[r['id']].append(r)
    duplicates=Counter(identifier(w[key],length) for w in wages)
    out=[]
    for w in wages:
        ident=identifier(w[key],length); matches=idx.get(ident,[]); rec=matches[0] if len(matches)==1 else None
        score=None; amount=None; actual=rec['amount'] if rec else None; diff=None
        try:amount=money(w[kind])
        except ValueError:pass
        if actual is not None and amount is not None:diff=actual-amount
        if not ident or amount is None or not norm(w['Name']):status,reason='Review required','Invalid wagesheet identifier, name or amount'
        elif duplicates[ident]>1 or len(matches)>1:status,reason='Review required','Duplicate identifier; resolve before matching'
        elif not rec:status,reason=('Review required','ECR extraction incomplete; cannot confirm missing') if errors else ('Missing','Identifier not present in ECR')
        elif rec['ambiguous']:status,reason='Review required','PF name columns could not be separated reliably'
        else:
            status,score=compare_names(w['Name'],rec['name'],cfg)
            if status=='Matched':
                if abs(diff)>Decimal(str(cfg['amount_tolerance'])):status,reason='Amount mismatch','Submitted amount differs from deduction'
                else:reason='Identifier, name and amount match'
            else:reason='Name differs or similarity requires review'
        out.append({f'{kind} status':status,f'{kind} reason':reason,f'{kind} wagesheet':float(amount) if amount is not None else None,f'{kind} ECR':float(actual) if actual is not None else None,f'{kind} difference (ECR - wage)':float(diff) if diff is not None else None,f'{kind} ECR name':rec['name'] if rec else '',f'{kind} name score':round(score,2) if score is not None else None,f'{kind} source page':rec['page'] if rec else None})
    return out

def export(path,tables):
    wb=Workbook();wb.remove(wb.active)
    for title,rows in tables.items():
        ws=wb.create_sheet(title[:31]);
        if rows:
            keys=list(rows[0]);ws.append(keys)
            for row in rows:
                ws.append([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in (row.get(k) for k in keys)])
            for c in ws[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='244E91')
            ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
            for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(65,max(14,max(len(str(c.value or '')) for c in col)+2))
    wb.save(path)

def run(folder,params,progress=lambda p,m:None):
    cfg=config(); wages=parse_wage(folder/params['wage']);progress(20,'Reading PF ECR')
    pf,pe=parse_ecr(folder/params['pf'],'PF');progress(45,'Reading ESIC ECR')
    es,ee=parse_ecr(folder/params['esic'],'ESIC');progress(70,'Reconciling employees')
    p=reconcile(wages,pf,pe,'PF',cfg);e=reconcile(wages,es,ee,'ESIC',cfg)
    rows=[{**{k:v for k,v in w.items() if k not in ('PF','ESIC')},**a,**b} for w,a,b in zip(wages,p,e)]
    statuses=['Matched','Name mismatch','Amount mismatch','Missing','Review required']
    summary=[{'Status':s,'PF':sum(r['PF status']==s for r in rows),'ESIC':sum(r['ESIC status']==s for r in rows)} for s in statuses]
    evidence=[{'Type':kind,'ID':r['id'],'Name':r['name'],'Amount':float(r['amount']),'Page':r['page'],'Raw':r['raw']} for kind,rr in [('PF',pf),('ESIC',es)] for r in rr]
    issues=[{'Type':k,'Issue':v} for k,errs in [('PF',pe),('ESIC',ee)] for v in errs]
    for k,rr,field in [('PF',pf,'UAN'),('ESIC',es,'IP Number')]:
        ids={identifier(w[field],12 if k=='PF' else 10) for w in wages}
        issues.extend({'Type':k,'Issue':f"Unlinked ECR identifier: {r['id']}"} for r in rr if r['id'] not in ids)
    tables={'Summary':summary,'Employee verification':rows,'Exceptions':[r for r in rows if r['PF status']!='Matched' or r['ESIC status']!='Matched'],'Source evidence':evidence,'Validation':issues}
    export(folder/'report.xlsx',tables);(folder/'result.json').write_text(json.dumps(tables,ensure_ascii=False,default=str),encoding='utf-8');return tables
