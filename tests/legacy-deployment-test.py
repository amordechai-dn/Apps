"""No-network tests of redirect deployment, preservation and archive restoration."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('legacy_deploy',Path(__file__).parents[1]/'tools/deploy-legacy.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class DeploymentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.meta={'private':False,'archived':True,'default_branch':'main'};self.pages={'build_type':'workflow','source':{'branch':'main','path':'/'}};self.heads={'main':'original-main'};self.calls=[];self.foreign=False
  folder=self.root/'.legacy-pages/Osh-site';folder.mkdir(parents=True);(folder/'index.html').write_text('<body data-legacy-retired="true">Moved</body>');(folder/'sw.js').write_text("const version='9000.0.0'")
  for name,value in [('ROOT',self.root),('STATE',self.root/'state.json'),('api',self.api)]:
   p=patch.object(m,name,value);p.start();self.addCleanup(p.stop)
 def api(self,path,method='GET',body=None,missing=False,queued_ok=False):
  self.calls.append((path,method,body))
  suffix=path.removeprefix('repos/amordechai-dn/Osh-site')
  if suffix=='':
   if method=='PATCH':self.meta.update(body)
   return self.meta.copy()
  if suffix=='/pages':
   if method=='PUT':self.pages=body
   return self.pages
  if suffix.startswith('/git/ref/heads/'):
   name=suffix.split('/heads/')[1];return {'object':{'sha':self.heads[name]}} if name in self.heads else None
  if suffix.startswith('/contents/legacy-migration.json'):return None
  if suffix=='/git/trees':self.assertNotIn('base_tree',body);return {'sha':'redirect-tree'}
  if suffix=='/git/commits':self.assertEqual(body['parents'],[]);return {'sha':'redirect-commit'}
  if suffix=='/git/refs':self.heads[body['ref'].removeprefix('refs/heads/')]=body['sha'];return {}
  if suffix=='/pages/builds':return {}
  if suffix=='/pages/builds/latest':return {'status':'built','commit':'redirect-commit'}
  raise AssertionError((path,method,body))
 def test_publishes_orphan_branch_and_preserves_default_branch(self):
  state={};m.deploy({'repo':'Osh-site','slug':'osh'},'apps-redirect',state)
  self.assertEqual(self.heads['main'],'original-main');self.assertEqual(self.heads['apps-redirect'],'redirect-commit');self.assertEqual(self.pages['source']['branch'],'apps-redirect');self.assertTrue(state['Osh-site']['wasArchived'])
  writes=[c for c in self.calls if c[1]!='GET'];self.assertFalse(any('/git/refs/heads/main' in c[0] or '/contents/' in c[0] for c in writes))
 def test_private_repository_is_rejected_before_remote_mutations(self):
  self.meta['private']=True
  with self.assertRaises(RuntimeError):m.deploy({'repo':'Osh-site','slug':'osh'},'apps-redirect',{})
  self.assertFalse(any(method!='GET' for _,method,_ in self.calls))
 def test_unknown_existing_branch_is_rejected_before_unarchiving(self):
  self.heads['apps-redirect']='foreign-branch'
  with self.assertRaises(RuntimeError):m.deploy({'repo':'Osh-site','slug':'osh'},'apps-redirect',{})
  self.assertTrue(self.meta['archived']);self.assertFalse(any(method!='GET' for _,method,_ in self.calls))
 def test_finalize_restores_archive_only_after_published_gateway_verification(self):
  state={};site={'repo':'Osh-site','slug':'osh'};m.deploy(site,'apps-redirect',state)
  class Response:
   def __init__(self,body):self.body=body
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self):return self.body.encode()
  def fetch(request,timeout):
   url=request.full_url
   if 'legacy-migration.json' in url:return Response(json.dumps({'format':'apps-legacy-redirect-v1','target':'/Apps/osh/'}))
   if 'index.html' in url:return Response('<body data-legacy-retired="true">')
   return Response('9000.0.0')
  with patch.object(m,'urlopen',fetch):
   m.finalize(site,state);before=len(self.calls);m.finalize(site,state)
   self.assertFalse(any('/pages/builds/' in path for path,method,body in self.calls[before:]))
  self.assertTrue(self.meta['archived']);self.assertTrue(state['Osh-site']['defaultBranchUnchanged']);self.assertTrue(state['Osh-site']['verified'])
if __name__=='__main__':unittest.main()
