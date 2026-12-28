// node render.js scene.json out.png [幅 高さ AA]  — 蓮の池を1枚描く（WebGL2・ソフトウェア描画、横じまに分けて描く）
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const [sc,out,W='1080',H='1920',AA='2']=process.argv.slice(2);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:+W,height:+H}});p.setDefaultTimeout(3600000);
 const frag=fs.readFileSync(path.join(__dirname,'pond.frag'),'utf8');const scenes=JSON.parse(fs.readFileSync(sc,'utf8'));const list=Array.isArray(scenes)?scenes:[scenes];
 await p.setContent(`<canvas id=c width=${W} height=${H}></canvas>`);
 const err=await p.evaluate(({frag,AA})=>{const c=document.getElementById('c'),g=c.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false});window.g=g;
  const mk=(t,s)=>{const o=g.createShader(t);g.shaderSource(o,s);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw new Error(g.getShaderInfoLog(o));return o};
  try{const pr=g.createProgram();g.attachShader(pr,mk(g.VERTEX_SHADER,'#version 300 es\nin vec2 a;void main(){gl_Position=vec4(a,0,1);}'));g.attachShader(pr,mk(g.FRAGMENT_SHADER,frag));g.linkProgram(pr);if(!g.getProgramParameter(pr,g.LINK_STATUS))throw new Error(g.getProgramInfoLog(pr));g.useProgram(pr);window.pr=pr;
   const vb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,vb);g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.bindAttribLocation(pr,0,'a');g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
   g.uniform2f(g.getUniformLocation(pr,'uRes'),c.width,c.height);g.uniform1i(g.getUniformLocation(pr,'uAA'),+AA);return ''}catch(e){return String(e.message)}},{frag,AA});
 if(err){console.error(err);process.exit(1)}
 for(let k=0;k<list.length;k++){const S=list[k];const t0=Date.now();
  await p.evaluate(S=>{const g=window.g,pr=window.pr,U=n=>g.getUniformLocation(pr,n),pad=(a,n)=>{const f=new Float32Array(n*4);a.forEach((v,i)=>f.set(v,i*4));return f};
   g.uniform1i(U('uNP'),S.pads.length);g.uniform4fv(U('uPad'),pad(S.pads.map(v=>v.slice(0,4)),32));g.uniform4fv(U('uPad2'),pad(S.pads.map(v=>v.slice(4,8)),32));
   g.uniform1i(U('uNF'),S.frogs.length);g.uniform4fv(U('uFrA'),pad(S.frogs.map(v=>v.slice(0,4)),4));g.uniform4fv(U('uFrB'),pad(S.frogs.map(v=>v.slice(4,8)),4));g.uniform4fv(U('uFrC'),pad(S.cols,4));
   g.uniform4fv(U('uCam'),new Float32Array(S.cam||[0,.25,28,.92]));g.uniform1i(U('uNR'),S.rips.length);g.uniform4fv(U('uRip'),pad(S.rips,32));const D=S.drops||[];g.uniform1i(U('uND'),D.length);g.uniform4fv(U('uDrop'),pad(D,16));},S);
  const Hn=+H,step=48;for(let y=0;y<Hn;y+=step){await p.evaluate(({y,step})=>{const g=window.g;g.enable(g.SCISSOR_TEST);g.scissor(0,y,g.canvas.width,step);g.drawArrays(g.TRIANGLES,0,3);g.readPixels(0,y,1,1,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(4))},{y,step})}
  const d=await p.evaluate(()=>document.getElementById('c').toDataURL('image/png'));const f=list.length>1?out.replace('%d',String(S.n??k).padStart(5,'0')):out;fs.writeFileSync(f,Buffer.from(d.split(',')[1],'base64'));console.log(f,Date.now()-t0,'ms')}
 await b.close()})().catch(e=>{console.error(e);process.exit(1)});
