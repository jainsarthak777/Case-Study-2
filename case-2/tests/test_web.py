from pathlib import Path
import time
from fastapi.testclient import TestClient
import app as module
BASE=Path(__file__).resolve().parents[1]
def test_web(tmp_path,monkeypatch):
    monkeypatch.setattr(module,'DATA',tmp_path);monkeypatch.setattr(module,'DB',tmp_path/'jobs.sqlite')
    if BASE.name=='case-3':
        import engine;monkeypatch.setattr(engine,'RUNTIME',tmp_path)
        files={'data':('input.csv',(BASE/'sample_data/daily_sample.csv').read_bytes(),'text/csv')}
    else:
        files={k:(n,(BASE/'sample_data'/n).read_bytes(),'application/octet-stream') for k,n in {'wage':'Sample_Wagesheet_Aug25.xlsx','pf':'PF_ECR_AUG25_reconstructed.pdf','esic':'ESIC_ECR_AUG25_reconstructed.pdf'}.items()}
    with TestClient(module.app) as client:
        assert client.get('/').status_code==200
        r=client.post('/upload',files=files,follow_redirects=False);assert r.status_code==303
        j=r.headers['location'].split('=')[1]
        for _ in range(100):
            status=client.get('/api/jobs/'+j).json()
            if status['status'] in ('completed','failed'):break
            time.sleep(.05)
        assert status['status']=='completed',status
        assert client.get('/download/'+j).status_code==200
        assert client.get('/?job='+j).status_code==200
