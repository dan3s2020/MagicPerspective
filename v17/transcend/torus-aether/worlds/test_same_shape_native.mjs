// Reproduce with node v17/transcend/torus-aether/worlds/test_same_shape_native.mjs from this branch.
import {execFileSync} from 'node:child_process';
import * as L from './labyrinth.mjs';
import * as N from './exercise.mjs';
const original=execFileSync('git',['show','162584b465a0af934eab6a36fe33b7f80b6a8c43:v17/transcend/torus-aether/worlds/exercise.mjs'],{encoding:'utf8'}).replace('"./labyrinth.mjs"',JSON.stringify(new URL('./labyrinth.mjs',import.meta.url).href));
const O=await import('data:text/javascript;base64,'+Buffer.from(original).toString('base64'));
function run(O,N,L){
 const check=(a,b,msg)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(msg)};
 const report={training:0,frozenMaze:0,graphParity:0,graphTemperatureParity:0,solvedOriginal:0,solvedModified:0,nonzeroTemp:0,untrainedNoPlan:0};
 const {makeMaze,nextCell,RNG}=L;
 function copy(v){if(v===null||typeof v!=="object")return v;if(v instanceof Map)return new Map([...v].map(([k,x])=>[k,copy(x)]));if(v instanceof Set)return new Set([...v].map(copy));if(Array.isArray(v))return v.map(copy);if(ArrayBuffer.isView(v))return new v.constructor(v);return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,copy(x)]));}
 function clone(D,C){const x=Object.assign(Object.create(C.prototype),copy(D));x.r=Object.assign(Object.create(RNG.prototype),x.r);return x}
 for(const seed of [11,23,37]){
  const a=new O.Discoverer(seed),b=new N.Discoverer(seed);
  for(let i=0;i<32;i++){const w=makeMaze(1000003+i*7919,[7,9,11][i%3]);a.temp=b.temp=[0,.2,1][i%3];a.noise=b.noise=.03;let p=O.playExercise(w,a),q=N.playExercise(w,b);check(p,q,"train trace "+seed+"/"+i);check(a.r.s,b.r.s,"train rng");report.training++}
  for(let i=0;i<64;i++){
   const w=makeMaze(3000017+i*7919,[7,9,11][i%3]);const ret=Array.from(w.wall,x=>x?1:0);ret[w.goal]=2;ret[w.start]=3;
   const edges=ret.map((_,j)=>[0,1,2,3].map(action=>({to:nextCell(w,j,action),action})).filter(e=>e.to>=0));
   for(const temp of [0,.2,1]){
    const x=clone(a,O.Discoverer),y=clone(b,N.Discoverer);x.temp=y.temp=temp;
    const p=x.shape(ret,w.n,w.start),q=y.shape(ret,w.n,w.start);check(p,q,"frozen shape "+seed+"/"+i+"/"+temp);check(x.r.s,y.r.s,"frozen rng");report.frozenMaze++;if(temp)report.nonzeroTemp++;
    const g=clone(b,N.Discoverer);g.temp=temp;const gp=g.shapeGraph(ret,edges,w.start);check(q,gp,"shared representation");check(y.r.s,g.r.s,"shared RNG");report.graphTemperatureParity++;
    if(temp===0){const u=clone(a,O.Discoverer),v=clone(b,N.Discoverer);u.temp=v.temp=0;check(u.shapeGraph(ret,edges,w.start,{details:true}),v.shapeGraph(ret,edges,w.start,{details:true}),"existing graph deterministic parity");report.graphParity++}
   }
   const x=clone(a,O.Discoverer),y=clone(b,N.Discoverer);x.temp=y.temp=.2;const p=O.playExercise(w,x),q=N.playExercise(w,y);check(p,q,"full unseen exercise");report.solvedOriginal+=+p.solved;report.solvedModified+=+q.solved;
  }
 }
 const z=new N.Discoverer(1);check(z.shape([3,0,0,2],2,0),null,"untrained attraction");report.untrainedNoPlan++;
 let rejects=false;try{z.shapeGraph([3,2],[[{to:2}],[]],0)}catch(e){rejects=true}if(!rejects)throw Error("invalid graph admitted");
 return report;
}
console.log(JSON.stringify(run(O,N,L),null,2));
