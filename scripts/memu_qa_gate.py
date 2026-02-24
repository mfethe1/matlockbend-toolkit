#!/usr/bin/env python3
import json, os, sys, urllib.request
from datetime import datetime, timezone

BASE='https://api-production-86f5.up.railway.app/api/v1/memu'
KEY=os.getenv('MEMU_API_KEY','')

def _headers(extra=None):
    h={'content-type':'application/json'}
    if KEY:
        h['X-MemU-Key']=KEY
    if extra:
        h.update(extra)
    return h

def get(path):
    req=urllib.request.Request(BASE+path, headers=_headers())
    with urllib.request.urlopen(req, timeout=20) as r:
        body=r.read().decode('utf-8','ignore')
        return r.status, body

def post(path,payload):
    data=json.dumps(payload).encode()
    req=urllib.request.Request(BASE+path,data=data,headers=_headers(),method='POST')
    with urllib.request.urlopen(req, timeout=20) as r:
        body=r.read().decode('utf-8','ignore')
        return r.status, body

def main():
    out={'ts':datetime.now(timezone.utc).isoformat(),'checks':[],'ok':True,'key_loaded':bool(KEY)}
    for p in ['/health']:
      try:
        c,b=get(p); ok=(c==200 and '"ok":true' in b.lower()); out['checks'].append({'name':p,'code':c,'ok':ok})
        out['ok']=out['ok'] and ok
      except Exception as e:
        out['checks'].append({'name':p,'ok':False,'error':str(e)}); out['ok']=False
    try:
      c,b=post('/search-text',{'query':'memu health check','limit':1}); ok=(c==200)
      out['checks'].append({'name':'/search-text','code':c,'ok':ok,'snippet':b[:180]})
      out['ok']=out['ok'] and ok
    except Exception as e:
      out['checks'].append({'name':'/search-text','ok':False,'error':str(e)}); out['ok']=False
    print(json.dumps(out,indent=2))
    sys.exit(0 if out['ok'] else 2)

if __name__=='__main__':
    main()
