import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {randomUUID} from 'node:crypto';
import {registry,readAsset,digest,releaseName,filesBelow} from './assets.mjs';
export function prepareApp({root=process.cwd(),app,assetsDir,allowlist,version,sourceCommit}){
 if(!registry(root).some(a=>a.slug===app))throw Error('App is not registered');
 if(typeof version!=='string'||!version.trim())throw Error('Version is required');
 if(sourceCommit&&!/^[a-f0-9]{40}$/.test(sourceCommit))throw Error('Source commit must be a full Git SHA');
 const names=JSON.parse(fs.readFileSync(allowlist,'utf8'));
 if(!Array.isArray(names)||!names.includes('index.html')||new Set(names).size!==names.length)throw Error('Allowlist must contain unique asset paths including index.html');
 // Validate every file before changing any existing public app files.
 const assets=names.map(name=>({name,bytes:readAsset(assetsDir,name)}));
 const stage=path.join(root,'.publish-'+app+'-'+randomUUID()),backup=stage+'-previous',destination=path.join(root,app);
 fs.mkdirSync(stage);
 try{
  const dev=path.join(destination,'.dev');if(fs.existsSync(dev)){if(fs.lstatSync(dev).isSymbolicLink())throw Error('Development folder cannot be a symlink');for(const name of filesBelow(dev))readAsset(dev,name);fs.cpSync(dev,path.join(stage,'.dev'),{recursive:true})}
  const release={schema:1,app,version,sourceCommit:sourceCommit||null,files:{}};
  for(const {name,bytes} of assets){const file=path.join(stage,name);fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,bytes);release.files[name]=digest(bytes)}
  fs.writeFileSync(path.join(stage,releaseName),JSON.stringify(release,null,2)+'\n');
  const hadPrevious=fs.existsSync(destination);if(hadPrevious)fs.renameSync(destination,backup);
  try{fs.renameSync(stage,destination)}catch(error){if(hadPrevious)fs.renameSync(backup,destination);throw error}
  fs.rmSync(backup,{recursive:true,force:true});return release;
 }finally{fs.rmSync(stage,{recursive:true,force:true})}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href){
 try{
  const options={};for(let i=2;i<process.argv.length;i+=2){if(!process.argv[i].startsWith('--')||process.argv[i+1]===undefined)throw Error('Use --app SLUG --assets-dir DIR --allowlist FILE --version VERSION [--source-commit SHA]');options[process.argv[i].slice(2)]=process.argv[i+1]}
  const release=prepareApp({app:options.app,assetsDir:options['assets-dir'],allowlist:options.allowlist,version:options.version,sourceCommit:options['source-commit']});console.log('Prepared '+release.app+' '+release.version+'; inspect and commit only '+release.app+'/');
 }catch(error){console.error(error.message);process.exitCode=1}
}
