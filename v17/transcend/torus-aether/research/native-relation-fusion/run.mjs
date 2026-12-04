import fs from 'node:fs';
import zlib from 'node:zlib';
import {patch} from './geometry_patch.mjs';
const original=fs.readFileSync(new URL('../../concepts.mjs',import.meta.url),'utf8');
const G=(await import('data:text/javascript;base64,'+Buffer.from(original.replace('  regroup() {',patch+'  regroup() {')).toString('base64'))).Geometry;
const data=JSON.parse(zlib.gunzipSync(fs.readFileSync(process.argv[2])));
function run(G,data0){
function rng(seed){let z=seed>>>0;return ()=>{z^=z<<13;z^=z>>>17;z^=z<<5;return(z>>>0)/4294967296}}
function shuffle(a,r){for(let i=a.length-1;i>0;i--){let j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
const dict=new Map();for(const [x,y] of data0.dictionary){if(!dict.has(y))dict.set(y,new Set());dict.get(y).add(x)}
const eligible=[...dict].filter(([w,c])=>c.size>=3&&c.size<=16).map(([w])=>w).sort();const words=shuffle(eligible,rng(20261204)).slice(0,384).sort(),set=new Set(words);const split=shuffle(words.slice(),rng(981)),held=new Set(split.slice(0,96));
const groups={};for(const role of ["letters","forms","grammar"]){const m=new Map();for(const [x,y] of data0[role]){if(!set.has(y))continue;if(!m.has(y))m.set(y,new Map());const z=m.get(y);z.set(x,(z.get(x)||0)+1)}groups[role]=[...m].map(([y,z])=>({y,ctx:[...z].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).slice(0,12).map(([x])=>[role,x])}));}
groups.dictionary=words.filter(y=>!held.has(y)).map(y=>({y,ctx:[...dict.get(y)].map(x=>["dictionary",x])}));
const test=words.filter(y=>held.has(y)).map(y=>({y,ctx:[...dict.get(y)].map(x=>["dictionary",x])}));
function evaluate(g,rows){let n=0,one=0,ten=0,rank=0,coverage=0;for(const {y,ctx} of rows){const place=g.relationPlace(ctx);if(!place.groups.size||!g.U.has(y))continue;coverage++;const ranked=words.map(w=>[w,g.relationScore(place,w)??-Infinity]).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));const k=ranked.findIndex(r=>r[0]===y)+1;n++;one+=k===1;ten+=k<=10;rank+=k}return {n:rows.length,coverage,top1:one,top10:ten,meanRank:n?rank/n:null}}
const results=[];
for(const arm of ["meaningful","scrambled","dictionary-only"]){
 const g=new G({D:32,lr:.12,neg:12,seed:77,every:1e9});for(const w of words){g.U.set(w,g.vec());g.V.set(w,g.vec());g.B.set(w,0)}
 const r=rng(90),scr=rng(78);let train=0;
 const stageRows=Object.fromEntries(Object.entries(groups).map(([role,rows])=>[role,rows.map(q=>({...q}))]));
 if(arm==="scrambled")for(const role of ["letters","forms","grammar"]){const rows=stageRows[role],labels=shuffle(rows.map(x=>x.y),scr);rows.forEach((q,i)=>q.y=labels[i])}
 for(let epoch=0;epoch<30;epoch++){
  const roles=arm==="dictionary-only"?["dictionary"]:["letters","forms","grammar","dictionary"];
  const rows=shuffle(roles.flatMap(role=>stageRows[role]),r);for(const q of rows){g.learnRelation(q.ctx,q.y,{negatives:words});train++}
 }
 results.push({D:32,arm,train,places:g.U.size,trainDictionary:evaluate(g,groups.dictionary),heldDictionary:evaluate(g,test),relationObservations:g.relationObservations})
}
return {eligible:eligible.length,candidates:words.length,held:test.length,counts:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.length])),results};
}
console.log(JSON.stringify(run(G,data),null,2));
