// R2 headless adapter. Vendor engine is installed separately, never bundled.
const fs=require('fs'), Module=require('module'),path=require('path');
const request=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const base=path.resolve(request.engine_dir);
if(request.package_sha256 !== '2dfed743cfb809ee5ce35add8898065c469a5f3af0dd8cbacd9600e766b40e12') throw Error('Unpinned engine');
let text=fs.readFileSync(base+'/CuraEngine.js','utf8').replace('export default CuraEngine;','module.exports=CuraEngine;');
const m=new Module(base+'/r2-engine.cjs',module);m.filename=base+'/r2-engine.cjs';m.paths=module.paths;m._compile(text,m.filename);
globalThis['cura-wasm-progress-callback']=()=>{};globalThis['cura-wasm-metadata-callback']=()=>{};
(async()=>{const e=await m.exports({noInitialRun:true,print:()=>{},printErr:s=>process.stderr.write(s+'\n')});e.FS.mkdir('/definitions');
for(let f of ['fdmprinter','fdmextruder'])e.FS.writeFile('/definitions/'+f+'.def.json',fs.readFileSync(base+'/definitions/'+f+'.def.json'));
e.FS.writeFile('/Model.stl',fs.readFileSync(request.input));
const settings=request.settings;
const args=['slice','-j','/definitions/fdmprinter.def.json','-o','/Model.gcode'];for(const [k,v] of Object.entries(settings))args.push('-s',k+'='+v);
args.push('-e0','-j','/definitions/fdmextruder.def.json');for(const [k,v] of Object.entries(settings))args.push('-s',k+'='+v);args.push('-l','/Model.stl');e.callMain(args);fs.writeFileSync(request.output,e.FS.readFile('/Model.gcode'));})();
