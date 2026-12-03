import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
export const releaseName='.app-release.json';
export const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
export function registry(root){const data=JSON.parse(fs.readFileSync(path.join(root,'apps.json'),'utf8'));if(data.schema!==1||!Array.isArray(data.apps))throw Error('Invalid app registry');const names=new Set();for(const app of data.apps){if(!/^[a-z][a-z0-9-]*$/.test(app.slug)||names.has(app.slug))throw Error('Invalid or duplicate app slug');names.add(app.slug)}return data.apps}
export function assetPath(name){
 if(typeof name!=='string'||!name||name.includes('\\')||name.startsWith('/')||name.split('/').some(p=>!p||p==='.'||p==='..')||name===releaseName)throw Error('Invalid asset path');
 if(name.split('/').some(p=>p==='.git'||p==='.github'||p==='.dev'||p.startsWith('.env'))||/(^|\/)(osh-vault|household|credentials|recovery-key)\.(json|txt)$/i.test(name)||/\.(pem|key|p12|pfx|map|tar|gz|zip)$/i.test(name))throw Error('Private or development file is forbidden: '+name);
 return name;
}
export function readAsset(root,name){
 assetPath(name);const base=fs.realpathSync(root),full=fs.realpathSync(path.join(base,name));
 if(!full.startsWith(base+path.sep)||!fs.statSync(full).isFile())throw Error('Asset escapes the build directory: '+name);
 const bytes=fs.readFileSync(full);
 if(bytes.length>50*1024*1024)throw Error('Asset exceeds 50 MB: '+name);
 if(/\.(js|css|json|html|txt|svg|webmanifest)$/i.test(name)&&/(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)/.test(bytes.toString('utf8')))throw Error('Credential-like content detected: '+name);
 return bytes;
}
export function filesBelow(root,prefix=''){return fs.readdirSync(root,{withFileTypes:true}).flatMap(e=>{const name=prefix+e.name;if(e.isSymbolicLink())throw Error('Published app folders cannot contain symlinks');return e.isDirectory()?filesBelow(path.join(root,e.name),name+'/'):[name]})}
export const escapeHTML=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
