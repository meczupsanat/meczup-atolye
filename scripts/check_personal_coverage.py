#!/usr/bin/env python3
"""Verify durable personal requirement traceability; never infer completion."""
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tablet/sunucu'))
import development_register
record=json.loads((root/'docs/gelistirmeler/GEL-022-kapsam.json').read_text())
errors=[]
registered={row['id'] for row in record['registered_items']}
if registered!={row[0] for row in development_register.ITEMS}:errors.append('Registered requirement IDs changed without coverage update')
for group in record['groups']:
    for name in ('sources','code','tests'):
        for path in group[name]:
            if not (root/path).is_file():errors.append(group['id']+': missing '+path)
if not any(row['disposition']=='commercial_excluded' and row['id']=='TICARI' for row in record['registered_items']):errors.append('Commercial exclusion missing')
for error in errors:print('ERROR: '+error,file=sys.stderr)
print(f"{'FAIL' if errors else 'PASS'}: {len(record['groups'])} personal groups, {len(registered)} registered items, {len(record['historical_statements'])} historical statements; acceptance remains separate")
sys.exit(bool(errors))
