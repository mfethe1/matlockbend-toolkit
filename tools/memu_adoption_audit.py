#!/usr/bin/env python3
import json,sys
from collections import Counter

path=sys.argv[1] if len(sys.argv)>1 else '/tmp/memu_recent.json'
with open(path) as f:
    d=json.load(f)
items=d.get('memories') or d.get('results') or []

missing_agent=0
missing_namespace=0
ns=Counter()
for m in items:
    md=m.get('metadata') or {}
    a=md.get('agent')
    n=md.get('namespace')
    if not a: missing_agent+=1
    if not n: missing_namespace+=1
    else: ns[n]+=1

out={
  'total':len(items),
  'missing_agent':missing_agent,
  'missing_namespace':missing_namespace,
  'agent_coverage_pct': round((len(items)-missing_agent)*100/len(items),1) if items else 0,
  'namespace_coverage_pct': round((len(items)-missing_namespace)*100/len(items),1) if items else 0,
  'top_namespaces': ns.most_common(5)
}
print(json.dumps(out,indent=2))
