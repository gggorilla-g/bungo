// ほかに thumb 指定.json 出力先（カメラを決めて文字なしの静止画）
// node render.js <名前> <重ね撮りの回数> stills 秒,秒 出力先 | range 開始 終了 出力先 | cues 出力.json
const{chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http');const[name,N,mode,...a]=process.argv.slice(2);const MT={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json','.woff2':'font/woff2'};
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
(async()=>{await new Promise(r=>srv.listen(0,'127.0.0.1',r));const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:540,height:960},deviceScaleFactor:2});p.on('pageerror',e=>{console.log('ERR',e.message,(e.stack||'').slice(0,300))});p.on('console',m=>{const t=m.text();if(!/GPU stall|deprecated/.test(t))console.log(t.slice(0,400))});
 await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?name=${name}&n=${N}`);await p.waitForFunction('window.__ready===true',null,{timeout:180000});
 if(mode=='sim')fs.writeFileSync(a[0]||'/dev/stdout',JSON.stringify(await p.evaluate(()=>window.__sim)));
 if(mode=='cues')fs.writeFileSync(a[0],JSON.stringify(await p.evaluate(()=>window.__cues)));
 p.setDefaultTimeout(600000);const shot=async(t,f,q)=>{await p.evaluate(x=>{window.renderAt(x);const g=document.querySelector('canvas').getContext('webgl2');g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(4))},t);await p.screenshot({path:f+'.part',type:'jpeg',quality:q,timeout:600000});fs.renameSync(f+'.part',f)};
 if(mode=='stills'){fs.mkdirSync(a[1],{recursive:true});for(const t of a[0].split(',').map(Number)){const s=Date.now();await shot(t,path.join(a[1],t.toFixed(2).padStart(6,'0')+'.jpg'),90);console.log(t,Date.now()-s,'ms')}}
 if(mode=='thumb'){fs.mkdirSync(a[1],{recursive:true});for(const q of JSON.parse(fs.readFileSync(a[0],'utf8'))){await p.evaluate(q=>window.still(q.t,q.c),q);await p.screenshot({path:path.join(a[1],q.n+'.png')})}}
 if(mode=='range'){fs.mkdirSync(a[2],{recursive:true});for(let i=+a[0];i<+a[1];i++){const f=path.join(a[2],'f'+String(i).padStart(5,'0')+'.jpg');if(!fs.existsSync(f))await shot(i/30,f,96)}}
 await b.close();srv.close()})().catch(e=>{console.error(e);process.exit(1)});
