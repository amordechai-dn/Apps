import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {registry,readAsset,digest,filesBelow,releaseName,escapeHTML} from './assets.mjs';
export function buildSite(root=process.cwd()){
 const apps=registry(root),output=path.join(root,'.site');fs.rmSync(output,{recursive:true,force:true});fs.mkdirSync(output);
 const published=[];
 for(const app of apps){
  const folder=path.join(root,app.slug);if(!fs.existsSync(folder))continue;
  if(fs.lstatSync(folder).isSymbolicLink())throw Error('App folder must not be a symlink');
  if(filesBelow(folder).every(f=>f==='.gitkeep'))continue;
  const release=JSON.parse(fs.readFileSync(path.join(folder,releaseName),'utf8'));
  if(release.schema!==1||release.app!==app.slug||typeof release.version!=='string'||!release.files||!Object.hasOwn(release.files,'index.html'))throw Error('Invalid app release: '+app.slug);
  const expected=new Set([...Object.keys(release.files),releaseName]);for(const name of filesBelow(folder))if(name!=='.dev'&&!name.startsWith('.dev/')&&!expected.has(name))throw Error('Unlisted file in public app folder: '+app.slug+'/'+name);
  for(const [name,hash] of Object.entries(release.files)){const bytes=readAsset(folder,name);if(digest(bytes)!==hash)throw Error('Asset checksum mismatch: '+app.slug+'/'+name);const dest=path.join(output,app.slug,name);fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,bytes)}
  fs.copyFileSync(path.join(folder,releaseName),path.join(output,app.slug,releaseName));published.push({...app,version:release.version});
 }
 const rows=apps.map(a=>{const active=published.find(p=>p.slug===a.slug);return `<li>${active?`<a href="./${a.slug}/">${escapeHTML(a.name)}</a><small>${escapeHTML(active.version)}</small>`:`<span>${escapeHTML(a.name)}</span><small>Not published here yet</small>`}</li>`}).join('');
 fs.writeFileSync(path.join(output,'index.html'),`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Apps</title><style>body{max-width:520px;margin:12vh auto;padding:24px;font:16px system-ui,sans-serif;color:#242424;background:#fafaf8}h1{font-weight:550}ul{list-style:none;padding:0}li{display:flex;justify-content:space-between;gap:24px;align-items:center;padding:20px 0;border-bottom:1px solid #ddd}a{color:inherit;font-weight:600}small{color:#777;text-align:right}</style><h1>Apps</h1><ul>${rows}</ul></html>`);
 fs.writeFileSync(path.join(output,'.nojekyll'),'');return published;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href){try{const apps=buildSite();console.log('Built shared site with '+apps.length+' published app(s)')}catch(error){console.error(error.message);process.exitCode=1}}
