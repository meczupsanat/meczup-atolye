"""Run every local Chromium acceptance script and retain individual logs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--logs',type=Path,required=True)
args=parser.parse_args();args.logs.mkdir(parents=True,exist_ok=True)
results=[]
for script in sorted(Path(__file__).parent.glob('*browser.cjs')):
    try:
        run=subprocess.run(['node',str(script.resolve())],cwd=script.parent.parent,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120,env=os.environ.copy())
        code,output=run.returncode,run.stdout
    except subprocess.TimeoutExpired as error:code,output=124,str(error)
    (args.logs/(script.stem+'.log')).write_text(output,encoding='utf-8')
    results.append({'script':script.name,'exit_code':code})
    print(('PASS' if code==0 else 'FAIL')+' '+script.name,flush=True)
    if code:print(output,flush=True)
(args.logs/'results.json').write_text(json.dumps(results,indent=2)+'\n')
sys.exit(any(result['exit_code'] for result in results))
