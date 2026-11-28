from pathlib import Path
import sqlite3, json, uuid, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from engine import run
BASE=Path(__file__).resolve().parent
DATA=BASE/'runtime'; DATA.mkdir(exist_ok=True)
DB=DATA/'jobs.sqlite'
POOL=ThreadPoolExecutor(max_workers=1)
LOCK=threading.Lock()
def connect():
    c=sqlite3.connect(DB,timeout=30); c.row_factory=sqlite3.Row; return c
def init():
    with connect() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, status TEXT, progress INTEGER, message TEXT, params TEXT, created REAL)')
def update(j,status,progress,message):
    with connect() as c: c.execute('UPDATE jobs SET status=?,progress=?,message=? WHERE id=?',(status,progress,message,j))
def worker(j,params):
    update(j,'running',5,'Validating input')
    try:
        run(DATA/j,params,lambda p,m:update(j,'running',p,m))
        update(j,'completed',100,'Report ready')
    except Exception as e:
        update(j,'failed',100,str(e)[:500])
@asynccontextmanager
async def lifespan(app):
    init()
    with connect() as c:
        jobs=c.execute("SELECT id,params FROM jobs WHERE status IN ('queued','running')").fetchall()
    for j in jobs: POOL.submit(worker,j['id'],json.loads(j['params']))
    yield
app=FastAPI(lifespan=lifespan)
templates=Jinja2Templates(directory=str(BASE/'templates'))
@app.get('/',response_class=HTMLResponse)
def home(request:Request):
    with connect() as c: jobs=[dict(x) for x in c.execute('SELECT id,status,progress,message FROM jobs ORDER BY created DESC')]
    return templates.TemplateResponse(request=request,name='index.html',context={'jobs':jobs})
@app.get('/api/jobs/{j}')
def job(j:str):
    with connect() as c: row=c.execute('SELECT id,status,progress,message FROM jobs WHERE id=?',(j,)).fetchone()
    if not row: raise HTTPException(404,'Job not found')
    result=dict(row); p=DATA/j/'result.json'
    if result['status']=='completed' and p.exists(): result['result']=json.loads(p.read_text(encoding='utf-8'))
    return result
@app.get('/download/{j}')
def download(j:str):
    info=job(j)
    p=DATA/j/'report.xlsx'
    if info['status']!='completed' or not p.exists(): raise HTTPException(404,'Report not ready')
    return FileResponse(p,filename='report.xlsx')
async def submit(files,params):
    j=uuid.uuid4().hex; folder=DATA/j; folder.mkdir()
    try:
        for upload,name,allowed in files:
            suffix=Path(upload.filename or '').suffix.lower()
            if suffix not in allowed: raise ValueError(f'{name}: unsupported extension')
            total=0
            with (folder/(name+suffix)).open('wb') as f:
                while chunk:=await upload.read(1024*1024):
                    total+=len(chunk)
                    if total>50*1024*1024: raise ValueError('File exceeds 50 MB')
                    f.write(chunk)
            if not total: raise ValueError(f'{name}: empty file')
            params[name]=name+suffix
    except Exception as e:
        import shutil; shutil.rmtree(folder,ignore_errors=True); raise HTTPException(400,str(e))
    with connect() as c: c.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?)',(j,'queued',0,'Waiting for worker',json.dumps(params),time.time()))
    POOL.submit(worker,j,params)
    return RedirectResponse('/?job='+j,status_code=303)
@app.post('/upload')
async def upload(wage:UploadFile=File(...),pf:UploadFile=File(...),esic:UploadFile=File(...)):
    return await submit([(wage,'wage',{'.xlsx'}),(pf,'pf',{'.pdf'}),(esic,'esic',{'.pdf'})],{})

if __name__=='__main__':
    import uvicorn; uvicorn.run(app,host='127.0.0.1',port=8002)
