"""Publish redirect-only orphan branches without modifying legacy development branches.
Uses existing gh authentication. No vaults, credentials, browser storage or data repos are read.
"""
import argparse,json,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'.legacy-pages-state.json'
OWNER='amordechai-dn'
ALLOWED={'Osh-site','MonPeak-site','HomeStock','Italy'}
def api(route,method='GET',body=None,missing=False,queued_ok=False):
 cmd=['gh','api',route,'--method',method]
 if body is not None:cmd+=['--input','-']
 result=subprocess.run(cmd,input=json.dumps(body) if body is not None else None,text=True,capture_output=True)
 if result.returncode:
  if missing and 'HTTP 404' in result.stderr:return None
  if queued_ok and 'HTTP 409' in result.stderr:return {'alreadyQueued':True}
  raise RuntimeError('GitHub request failed: '+method+' '+route+' '+result.stderr)
 return json.loads(result.stdout) if result.stdout.strip() else {}
def save(state):STATE.write_text(json.dumps(state,indent=2)+'\n')
def deploy(site,branch,state):
 repo=site['repo']
 if repo not in ALLOWED:raise RuntimeError('Legacy repository is not allowlisted')
 route='repos/'+OWNER+'/'+repo
 meta=api(route)
 if meta['private'] is not False:raise RuntimeError('Legacy redirect deployment cannot target a private repository')
 prior=state.setdefault(repo,{'wasArchived':meta['archived'],'originalPages':api(route+'/pages'),'defaultBranch':meta['default_branch'],'originalHead':api(route+'/git/ref/heads/'+meta['default_branch'])['object']['sha']});save(state)
 current=api(route+'/git/ref/heads/'+branch,missing=True)
 if current:
  marker=api(route+'/contents/legacy-migration.json?ref='+branch,missing=True)
  if not marker:raise RuntimeError('Refusing to replace an unrecognized existing branch: '+repo+'/'+branch)
  import base64
  info=json.loads(base64.b64decode(marker['content']))
  if info.get('format')!='apps-legacy-redirect-v1' or info.get('repo')!=repo:raise RuntimeError('Existing redirect branch belongs to another configuration')
 if meta['archived']:api(route,'PATCH',{'archived':False})
 folder=ROOT/'.legacy-pages'/repo
 if not folder.exists():raise RuntimeError('Run npm run build:legacy first')
 entries=[{'path':str(file.relative_to(folder)),'mode':'100644','type':'blob','content':file.read_text()} for file in sorted(folder.rglob('*')) if file.is_file()]
 tree=api(route+'/git/trees','POST',{'tree':entries})['sha']
 old_commit=api(route+'/git/commits/'+current['object']['sha']) if current else None
 if old_commit and old_commit['tree']['sha']==tree:commit=current['object']['sha']
 else:
  commit=api(route+'/git/commits','POST',{'message':'Retire legacy hosting; forward to Apps/'+site['slug'],'tree':tree,'parents':[current['object']['sha']] if current else []})['sha']
  if current:api(route+'/git/refs/heads/'+branch,'PATCH',{'sha':commit,'force':False})
  else:api(route+'/git/refs','POST',{'ref':'refs/heads/'+branch,'sha':commit})
 # Select the orphan redirect branch, leaving main and all original source files intact.
 api(route+'/pages','PUT',{'build_type':'legacy','source':{'branch':branch,'path':'/'}})
 api(route+'/pages/builds','POST',queued_ok=True)
 prior.update(commit=commit,branch=branch,target='/Apps/'+site['slug']+'/',verified=False);save(state)
 print(json.dumps({'repo':repo,'redirectCommit':commit,'target':prior['target'],'restoreArchived':prior['wasArchived']}),flush=True)
def finalize(site,state):
 repo=site['repo'];route='repos/'+OWNER+'/'+repo;entry=state[repo]
 if not entry.get('verified'):
  build=api(route+'/pages/builds/latest')
  if build.get('status')!='built' or build.get('commit')!=entry['commit']:raise RuntimeError('Redirect build is not verified yet: '+repo+' '+json.dumps({k:build.get(k) for k in ['status','commit']}))
 base='https://'+OWNER+'.github.io/'+repo+'/'
 def fetch(name):
  with urlopen(Request(base+name+'?migration='+entry['commit'],headers={'Cache-Control':'no-cache'}),timeout=20) as response:return response.read().decode()
 marker=json.loads(fetch('legacy-migration.json'))
 assert marker['format']=='apps-legacy-redirect-v1' and marker['target']==entry['target']
 assert 'data-legacy-retired="true"' in fetch('index.html')
 assert '9000.0.0' in fetch('sw.js')
 assert api(route+'/pages')['source']=={'branch':entry['branch'],'path':'/'}
 head=api(route+'/git/ref/heads/'+entry['defaultBranch'])['object']['sha']
 if entry['wasArchived'] and not api(route)['archived']:api(route,'PATCH',{'archived':True})
 entry['verified']=True;entry['defaultBranchUnchanged']=head==entry['originalHead'];save(state)
 print(json.dumps({'repo':repo,'redirectVerified':True,'defaultBranchUnchanged':entry['defaultBranchUnchanged'],'archived':api(route)['archived']}),flush=True)
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');parser.add_argument('--finalize',action='store_true');parser.add_argument('--repo',choices=sorted(ALLOWED));args=parser.parse_args()
 config=json.loads((ROOT/'legacy-sites.json').read_text());sites=[s for s in config['sites'] if not args.repo or s['repo']==args.repo]
 if not args.apply and not args.finalize:
  print(json.dumps({'plan':[{**s,'branch':config['branch']} for s in sites]}));raise SystemExit(0)
 state=json.loads(STATE.read_text()) if STATE.exists() else {}
 for site in sites:
  if args.finalize:finalize(site,state)
  else:deploy(site,config['branch'],state)
