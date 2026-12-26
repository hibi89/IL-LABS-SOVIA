/* Offline counterpart to sovia_ml.studio. No storage, network or dependencies. */
const ReviewEngine = (() => {
"use strict";
const DAY = 86400, LIMIT = 1048576, MAX = 4102444800;
const headers = "org policy source group at kind lines exceptions outcome available_at".split(" ");
const korean = "조직 정책 출처 사건번호 접수일시 업무유형 항목수 예외수 처리분 결과시각".split(" ");
const names = ["fixed5", "by_kind", "lad", "forest"];
const refs = names.slice(0,2);
const requireThat = (ok,code) => { if (!ok) throw new Error(code); };
const sum = a => a.reduce((x,y)=>x+y,0);
const mean = a => a.length ? sum(a)/a.length : null;
const byNumber = (x,y) => x-y;
function median(a) {
  const b = [...a].sort(byNumber), j = b.length>>1;
  return b.length%2 ? b[j] : (b[j-1]+b[j])/2;
}
function grouped(rows,key) {
  const groups = new Map();
  for (const r of rows) {
    const k=key(r);
    if (!groups.has(k)) groups.set(k,[]);
    groups.get(k).push(r);
  }
  return groups;
}
function time(s) {
  let t;
  if (/^\d{1,10}$/.test(s)) t=Number(s);
  else {
    const match=/^(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d)(?::(\d\d))?(Z|[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00)?$/.exec(s);
    requireThat(match,"invalid_time");
    const [,Y,M,D,h,m,sec="00",zone="+09:00"]=match;
    const instant=new Date(Date.UTC(+Y,+M-1,+D,+h,+m,+sec));
    requireThat(instant.getUTCFullYear()===+Y && instant.getUTCMonth()===M-1 &&
                instant.getUTCDate()===+D && instant.getUTCHours()===+h &&
                instant.getUTCMinutes()===+m && instant.getUTCSeconds()===+sec,"invalid_time");
    const offset=zone==="Z" ? 0 : (zone[0]==="-"?-1:1)*(60*Number(zone.slice(1,3))+Number(zone.slice(4)));
    t=instant.getTime()/1000-offset*60;
  }
  requireThat(Number.isInteger(t) && t>=1 && t<=MAX,"invalid_integer");
  return t;
}
function number(s) {
  if (!s) return null;
  requireThat(/^\d{1,7}$/.test(s),"invalid_count");
  requireThat(+s<=1000000,"invalid_integer");
  return +s;
}
function read(raw,receipt=false) {
  requireThat(raw.byteLength && raw.byteLength<=LIMIT,"csv_size");
  let text;
  try { text=new TextDecoder("utf-8",{fatal:true}).decode(raw); }
  catch {
    try { text=new TextDecoder("euc-kr",{fatal:true}).decode(raw); }
    catch { throw new Error("csv_encoding"); }
  }
  requireThat(!text.includes("\0"),"invalid_csv");
  const rows=[], used=new Set(), kinds=new Map(), locations=new Map();
  let header=null,declared=false,scope=null;
  function accept(cells,line) {
    if (!header) {
      header=cells.map(c=>korean.includes(c)?headers[korean.indexOf(c)]:c);
      declared=header.includes("org");
      const allowed=receipt?headers.slice(0,8):declared?headers:headers.slice(3);
      requireThat(allowed.length===header.length && allowed.every(k=>header.includes(k)),receipt?"receipt_headers":"csv_headers");
      return;
    }
    requireThat(rows.length<4096,"csv_too_many");
    try {
      requireThat(cells.length===header.length,"csv_width");
      const r=Object.fromEntries(header.map((k,j)=>[k,cells[j]]));
      const source=declared?(r.source==="모의"?"synthetic":r.source==="실측"?"observed":r.source):"synthetic";
      requireThat(["observed","synthetic"].includes(source),"invalid_source");
      const alias=s=>/^[a-zA-Z0-9_-]{1,64}$/.test(s);
      requireThat(!declared || alias(r.org)&&alias(r.policy),"invalid_label");
      if (!scope) scope={org:r.org,policy:r.policy,source};
      requireThat(r.org===scope.org && r.policy===scope.policy && source===scope.source,"scope_mismatch");
      requireThat(alias(r.group),"invalid_label");
      requireThat(!used.has(r.group),"repeated_group");
      used.add(r.group);
      locations.set(r.group,line);
      requireThat(/^[A-Za-z0-9가-힣_-]{1,32}$/.test(r.kind),"invalid_kind");
      const at=time(r.at), actual=number(r.outcome), available=r.available_at?time(r.available_at):null;
      requireThat((actual===null)===(available===null),"unpaired_truth");
      requireThat(available===null || available>=at,"early_truth");
      rows.push({at,actual,available,group:r.group,kind:r.kind,lines:number(r.lines),exceptions:number(r.exceptions)});
    } catch(err) {throw new Error(err.message+":"+line);}
  }
  let cells=[],field="",state="start",line=1;
  for (let i=0;i<=text.length;i++) {
    const c=i===text.length?"\n":text[i];
    if (state==="quoted") {
      if (c==='"') state="closed";
      else {field+=c; if (c==="\n") line++;}
      continue;
    }
    if (c==="\r" || c==="\n" || c===",") {
      if (state!=="start" || cells.length || c===",") cells.push(field.trim());
      requireThat(cells.length<=10,header?"csv_width:"+line:"csv_headers");
      field="";state="start";
      if (c!==",") {
        if (c==="\r" && text[i+1]==="\n") i++;
        if (cells.length || !header && i<text.length) accept(cells,line);
        cells=[];line++;
      }
    } else if (c==='"' && (state==="start" || state==="closed")) {
      if (state==="closed") field+='"';
      state="quoted";
    } else {
      requireThat(state!=="closed","invalid_csv");
      field+=c;state="plain";
    }
  }
  requireThat(state!=="quoted","invalid_csv");
  requireThat(header,"csv_headers");
  requireThat(rows.length,"no_cases");
  rows.sort((a,b)=>a.at-b.at || (a.group<b.group?-1:1));
  for (const r of rows) {
    if (!kinds.has(r.kind)) kinds.set(r.kind,"k"+String(kinds.size+1).padStart(3,"0"));
    r.kind=kinds.get(r.kind);
  }
  return {rows,scope,locations,source:declared?scope.source:"unspecified",aliases:Object.fromEntries([...kinds].map(([k,v])=>[v,k]))};
}

function verified(raw,as_of,receipts){
  const data=read(raw);
  if(receipts==null)return data;
  requireThat(Number.isInteger(as_of)&&as_of>=1&&as_of<=MAX,"invalid_integer");
  requireThat(data.source!=="unspecified","receipt_scope_required");
  let expected;
  try {expected=read(receipts,true);}
  catch(error){throw new Error("ledger/"+error.message);}
  requireThat(["org","policy","source"].every(k=>data.scope[k]===expected.scope[k]),"receipt_scope");
  const index=src=>new Map(src.rows.filter(r=>r.at<as_of).map(r=>[r.group,r]));
  const a=index(expected),b=index(data);
  requireThat(a.size||b.size,"receipt_empty");
  let matched=0,changed=0;
  const where={missing:[],extra:[],changed:[]};
  for(const [key,x] of a) {
    const y=b.get(key);
    if(!y){where.missing.push(expected.locations.get(key));continue;}
    if(expected.aliases[x.kind]!==data.aliases[y.kind] ||
       x.at!==y.at || x.lines!==y.lines || x.exceptions!==y.exceptions){
      changed++;
      where.changed.push(expected.locations.get(key));
    }
    else matched++;
  }
  const missing=a.size-matched-changed,extra=b.size-matched-changed;
  const summary={status:missing+extra+changed?"mismatch":"matched",as_of,expected:a.size,
    received:b.size,matched,missing,extra,changed};
  if(summary.status!=="matched"){
    const error=new Error("receipt_mismatch");
    error.receipts=summary;
    for(const key of b.keys()) if(!a.has(key))where.extra.push(data.locations.get(key));
    for(const k of Object.keys(where))where[k]=where[k].sort(byNumber).slice(0,5);
    error.where=where;
    throw error;
  }
  data.match=summary;
  return data;
}

// Fixed simulation streams match the Python build's sampling draws.
class Stream {
  constructor(seed) {this.v=Uint32Array.from(REVIEW_SEEDS[seed]);this.pos=624;}
  word() {
    const s=this.v;
    if (this.pos===624) {
      for (let j=0;j<624;j++) {
        const merged=(s[j]&0x80000000)|(s[(j+1)%624]&0x7fffffff);
        s[j]=s[(j+397)%624]^(merged>>>1)^((merged&1)?0x9908b0df:0);
      }
      this.pos=0;
    }
    let x=s[this.pos++];
    x^=x>>>11;
    x^=(x<<7)&0x9d2c5680;
    x^=(x<<15)&0xefc60000;
    return (x^(x>>>18))>>>0;
  }
  next() {return ((this.word()>>>5)*67108864+(this.word()>>>6))/9007199254740992;}
  pick(n) {let k;do {k=this.word()>>>Math.clz32(n);} while(k>=n);return k;}
  sample(n) {
    const pool=Array.from({length:n},(_,i)=>i), output=[];
    for (let i=n;i>n-Math.floor(n*.9);i--) {
      const j=this.pick(i);
      output.push(pool[j]);pool[j]=pool[i-1];
    }
    return output;
  }
}
function interval(a,b=null) {
  const rng=new Stream(9281);
  function sampler(v) {
    const n=v.length, width=Math.min(n,5), count=Math.floor(n/width), tail=n%width;
    const wrap=v.concat(v);
    const blocks=v.map((_,i)=>sum(wrap.slice(i,i+width)));
    const ends=tail?v.map((_,i)=>sum(wrap.slice(i,i+tail))):null;
    return () => {
      let total=0;
      for(let i=0;i<count;i++) total+=blocks[Math.floor(rng.next()*n)];
      return (total+(tail?ends[rng.pick(n)]:0))/n;
    };
  }
  const x=sampler(a),y=b?sampler(b):()=>0;
  const draws=Array.from({length:1000},()=>x()-y()).sort(byNumber);
  return [draws[24],draws[974]];
}
function lad(x,y) {
  const n=x.length;
  const center=x[0].map((_,j)=>mean(x.map(row=>row[j])));
  const scale=center.map((c,j)=>{
    const col=x.map(row=>row[j]);
    return Math.sqrt(Math.max(0,(n*sum(col.map(v=>v*v))-sum(col)**2)/(n*n))) || 1;
  });
  const transform=row=>[1,...row.map((v,j)=>(v-center[j])/scale[j])];
  const design=x.map(transform);
  const w=[median(y),...center.map(()=>0)];
  const residual=y.map(v=>v-w[0]);
  for(let iter=0;iter<40;iter++) {
    let largest=0;
    for(let j=0;j<w.length;j++) {
      const pairs=[];
      let total=0;
      for(let i=0;i<n;i++) {
        const v=design[i][j];
        if (Math.abs(v)>1e-9) {pairs.push([residual[i]/v,Math.abs(v)]);total+=Math.abs(v);}
      }
      pairs.sort((a,b)=>a[0]-b[0] || a[1]-b[1]);
      let acc=0,d=0;
      for(const p of pairs) {acc+=p[1];if(acc>=total/2){d=p[0];break;}}
      largest=Math.max(largest,Math.abs(d));
      w[j]+=d;
      for(let i=0;i<n;i++) residual[i]-=d*design[i][j];
    }
    if(largest<1e-6) break;
  }
  return row=>Math.max(0,sum(transform(row).map((v,j)=>v*w[j])));
}
function forest(x,y) {
  const rng=new Stream(349);
  function grow(ids,depth) {
    const n=ids.length,leaf=median(ids.map(i=>y[i]));
    if(!depth || n<12) return leaf;
    const total=sum(ids.map(i=>y[i]));
    let best=0,split=null;
    for(let f=0;f<x[0].length;f++) {
      const cuts=new Set();
      for(let t=0;t<4;t++) cuts.add(x[ids[Math.floor(rng.next()*n)]][f]);
      for(const c of [...cuts].sort(byNumber)) {
        const left=ids.filter(i=>x[i][f]<=c),a=left.length;
        if(Math.min(a,n-a)<5) continue;
        const sub=sum(left.map(i=>y[i]));
        const gain=sub**2/a+(total-sub)**2/(n-a)-total**2/n;
        if(gain>best+1e-8){best=gain;split={f,c,left};}
      }
    }
    if(!split) return leaf;
    const {f,c,left}=split;
    return [f,c,grow(left,depth-1),grow(ids.filter(i=>x[i][f]>c),depth-1)];
  }
  const trees=Array.from({length:12},()=>grow(rng.sample(x.length),7));
  return row=>mean(trees.map(t=>{
    while(Array.isArray(t)) t=row[t[0]]<=t[1]?t[2]:t[3];
    return t;
  }));
}
const known = (p,cut)=>p.available!==null && p.available<cut;
function build(train,cut) {
  const ready=train.filter(r=>known(r,cut));
  const baselines=new Map();
  for (const [k,g] of grouped(ready,r=>r.kind)) if(g.length>=5) baselines.set(k,median(g.map(r=>r.actual)));
  const full=ready.filter(r=>r.lines!==null && r.exceptions!==null);
  const kinds=[...grouped(full,r=>r.kind)].filter(([,g])=>g.length>=5).map(([k])=>k).sort();
  const fit=full.filter(r=>kinds.includes(r.kind));
  const reason=fit.length<40 || kinds.length>12?"insufficient_history":null;
  const vector=r=>[r.lines,r.exceptions,...kinds.slice(1).map(k=>Number(k===r.kind))];
  const x=fit.map(vector), y=fit.map(r=>r.actual);
  const lo=[0,1].map(j=>Math.min(...x.map(v=>v[j])));
  const hi=[0,1].map(j=>Math.max(...x.map(v=>v[j])));
  const functions=reason?{}:{lad:lad(x,y),forest:forest(x,y)};
  function predict({kind,lines,exceptions}) {
    const base=baselines.get(kind)??5;
    let why=reason;
    if(lines===null || exceptions===null) why="missing_feature";
    else if(!reason && !kinds.includes(kind)) why="new_kind";
    else if(!reason && [lines,exceptions].some((v,j)=>v<lo[j]||v>hi[j])) why="outside_training_range";
    const estimates={fixed5:[5,null],by_kind:[base,null]};
    for (const k of ["lad","forest"]) {
      if(why){estimates[k]=[base,why];continue;}
      const value=functions[k](vector({kind,lines,exceptions}));
      estimates[k]=Number.isFinite(value)&&value>=0&&value<=1e6?[Number(value.toFixed(6)),null]:[base,"model_failure"];
    }
    return estimates;
  }
  function score(rows) {
    const result=Object.fromEntries(names.map(k=>[k,[]]));
    for (const r of rows) {
      const predicted=predict(r);
      for(const k of names) {
        const [estimate,reason]=predicted[k];
        result[k].push({at:r.at,available:r.available,actual:r.actual,estimate,reason,
                        kind:r.kind,baseline:predicted.by_kind[0]});
      }
    }
    return result;
  }
  return {score,predict,train:{total:train.length,completed:ready.length,fit:x.length,reason}};
}
function metrics(points,cut) {
  const complete=points.filter(p=>known(p,cut)),errors=complete.map(p=>p.actual-p.estimate);
  const under=errors.filter(x=>x>5).length;
  return {total:points.length,completed:complete.length,pending:points.length-complete.length,
          mae:mean(errors.map(Math.abs)),bias:mean(errors),mean_estimate:mean(complete.map(p=>p.estimate)),
          mean_actual:mean(complete.map(p=>p.actual)),under,under_rate:complete.length?under/complete.length:null,
          fallback:points.filter(p=>p.reason).length};
}
function ratings(batch,cut) {
  const out={};
  for (const k of names) {
    const reasons={};
    for(const p of batch[k]) if(p.reason) reasons[p.reason]=(reasons[p.reason]||0)+1;
    out[k]={...metrics(batch[k],cut),reasons};
  }
  return out;
}
function monitor(ref,recent,boundary,now) {
  function window(points,cutoff) {
    const mature=points.filter(p=>p.at<=cutoff-DAY), latest=mature.slice(-60);
    const errors=latest.filter(p=>known(p,cutoff)).map(p=>p.actual-p.estimate);
    const a=errors.map(Math.abs),u=errors.map(d=>Number(d>5));
    return [{cases:latest.length,complete:a.length,pending:latest.length-a.length,
      immature:points.length-mature.length,fallback:latest.filter(p=>p.reason).length,
      from_at:latest[0]?.at??null,to_at:latest.at(-1)?.at??null,
      mae:mean(a),under:sum(u),under_rate:mean(u),bias:mean(errors)},a,u];
  }
  const [reference,a,u]=window(ref,boundary), [current,b,v]=window(recent,now);
  const w=[reference,current];
  const result={reference,recent:current,status:"insufficient",reasons:[],delta_mae:null,
    delta_under_rate:null,mae_interval:null,under_interval:null,advisory_only:true,deployment:"hold"};
  if(w.some(m=>m.cases<40)) return {...result,reasons:["too_few_mature"]};
  if(w.some(m=>m.pending*5>m.cases)) return {...result,status:"incomplete",reasons:["late_or_missing_truth"]};
  if(Math.min(a.length,b.length)<32) return {...result,reasons:["too_few_confirmed"]};
  const delta=mean(b)-mean(a), rate=mean(v)-mean(u), ci=interval(b,a),ri=interval(v,u);
  if(delta>=1.5 && ci[0]>0) result.reasons.push("higher_error");
  if(rate+1e-12>=.15 && ri[0]>0) result.reasons.push("more_underestimates");
  if(w.some(m=>m.fallback*5>m.cases)) result.reasons.push("fallback_excess");
  return {...result,status:result.reasons.length?"review":"no_alert",delta_mae:delta,
    delta_under_rate:rate,mae_interval:ci,under_interval:ri};
}
function usable(m) {return m.completed>=32 && Math.max(m.pending,m.fallback)*5<=m.total;}
function choose(d) {
  const eligible=names.slice(2).filter(k=>usable(d[k]) &&
    refs.every(r=>d[r].mae-d[k].mae>=.5) && d[k].under_rate<=d.by_kind.under_rate+.05);
  return eligible.sort((a,b)=>d[a].mae-d[b].mae)[0]||"by_kind";
}
function timeline(points,cutoff) {
  const n=points.length;
  return Array.from({length:12},(_,i)=>{
    const bucket=points.slice(Math.floor(n*i/12),Math.floor(n*(i+1)/12));
    const {completed,pending,under,mae}=metrics(bucket,cutoff);
    const baseline=mean(bucket.filter(p=>known(p,cutoff)).map(p=>Math.abs(p.actual-p.baseline)));
    return {start:bucket[0].at,end:bucket.at(-1).at,completed,pending,under,mae,baseline};
  });
}
function segments(points,cutoff) {
  const out=[];
  for (const [kind,ps] of grouped(points,p=>p.kind)) {
    const m=metrics(ps,cutoff);
    const baseline=mean(ps.filter(p=>known(p,cutoff)).map(p=>Math.abs(p.actual-p.baseline)));
    out.push({kind,baseline,worse:m.completed>=30 && m.mae>baseline+1,...m});
  }
  return out.sort((a,b)=>Number(b.worse)-Number(a.worse) || b.total-a.total ||
                  (a.kind<b.kind?-1:1));
}
function tail(points) {
  return points.length>=12 ? points.filter(p=>p.at>=points.at(-12).at) : points;
}
function percentile(v,q) {return v.sort(byNumber)[Math.ceil(q*v.length)-1];}
function selectiveMissing(points,now) {
  const ranked=points.filter(p=>p.at<=now-DAY&&!p.reason).sort((a,b)=>a.estimate-b.estimate);
  const result={eligible:ranked.length,groups:[],flag:false};
  if (ranked.length<80)return result;
  const width=Math.ceil(ranked.length/4);
  for(const tail of ["low","high"]){
    const group=tail==="low"?ranked.filter(p=>p.estimate<=ranked[width-1].estimate):
      ranked.filter(p=>p.estimate>=ranked.at(-width).estimate);
    const n=group.length,others=ranked.length-n;
    if (others<40)continue;
    const a=group.filter(p=>!known(p,now)).length;
    const b=ranked.filter(p=>!known(p,now)).length-a;
    const flag=a>=8 && 10*a>=3*n && 5*(a*others-b*n)>=n*others;
    result.groups.push({tail,n,pending:a,others,other_pending:b,flag});
    if(flag)result.flag=true;
  }
  return result;
}
function safeguards(reference,points,test,now,types) {
  const reasons=[], previous=reference.filter(p=>known(p,test));
  const grace=previous.length ? Math.max(3600,percentile(previous.map(p=>p.available-p.at),.95)) : null;
  const limit=previous.length ? Math.max(5,percentile(previous.map(p=>Math.abs(p.actual-p.estimate)),.9)) : null;
  const due=grace ? tail(points.filter(p=>p.at<=now-grace)) : [];
  const overdue=due.filter(p=>!known(p,now)).length;
  if (due.length>=12 && overdue*5>due.length*2) reasons.push("recent_unresolved");
  const latest=tail(points),complete=latest.filter(p=>known(p,now));
  const large=limit===null?null:complete.filter(p=>Math.abs(p.actual-p.estimate)>limit).length;
  if(large!==null && complete.length>=8 && 4*large>=3*complete.length) reasons.push("recent_spike");
  const affected=types.filter(t=>t.total>=30&&(4*t.pending>t.total||5*t.fallback>t.total)).map(t=>t.kind);
  if (affected.length) reasons.push("type_incomplete");
  const selection=selectiveMissing(points,now);
  if(selection.flag) reasons.push("selective_missing");
  return {selection,grace_seconds:grace,expected:due.length,overdue,recent:latest.length,confirmed:complete.length,
          large,error_threshold:limit,affected,reasons};
}
let activePlan=null;
function planner(r,model,train,final,points,aliases,study) {
  const profiles=new Map(), method=r.chosen, allowed=r.display==="preview";
  if(allowed) for(const stats of r.segments) {
    if(stats.completed<30||stats.total<30) continue;
    const k=stats.kind;
    const support=train.filter(row=>row.kind===k&&known(row,r.cuts[0])&&row.lines!==null&&row.exceptions!==null)
      .map(row=>[row.lines,row.exceptions]);
    const ready=points.filter(p=>p.kind===k&&known(p,r.as_of));
    const loss=ready.filter(p=>!p.reason).map(p=>Math.abs(p.actual-p.estimate)).sort(byNumber);
    const harms=ready.filter(p=>p.actual-p.baseline>5).length;
    if(support.length<40 || loss.length<30 || stats.pending*5>stats.total ||
       stats.fallback*5>stats.total || stats.baseline-stats.mae<.5 ||
       stats.under_rate>harms/stats.completed+.05) continue;
    const bounds=[0,1].map(j=>[Math.min(...support.map(a=>a[j])),Math.max(...support.map(a=>a[j]))]);
    const q=loss[Math.ceil(.9*(loss.length+1))-1];
    const mid=[0,1].map(j=>median(support.map(row=>row[j])));
    const norm=bounds.map(([a,b])=>Math.max(1,b-a));
    const distance=x=>Math.abs(x[0]-mid[0])/norm[0]+Math.abs(x[1]-mid[1])/norm[1];
    const typical=support.reduce((x,y)=>distance(y)<distance(x)?y:x);
    profiles.set(k,{support,bounds,q,n:loss.length,typical});
  }
  const options=[...profiles].sort(([a],[b])=>Number(a.slice(1))-Number(b.slice(1))).map(([kind,p])=>({kind,bounds:p.bounds,typical:p.typical,label:aliases[kind]}));
  function estimate(kind,lines,exceptions,quantity=1) {
    const valid=(v,min,max)=>Number.isInteger(v)&&v>=min&&v<=max;
    requireThat(valid(lines,0,1e6)&&valid(exceptions,0,1e6)&&valid(quantity,1,1000),"invalid_count");
    const out={status:"abstained",reason:null,kind,quantity,method,estimate:null,baseline:null,total:null,
      single_span:null,support:null,calibration:null,unit:"minutes",advisory_only:true,deployment:"hold"};
    if(!allowed||!profiles.has(kind)) return {...out,reason:allowed?"type_unverified":"analysis_hold"};
    const {support,bounds,q,n}=profiles.get(kind), target=[lines,exceptions];
    if(bounds.some(([a,b],j)=>target[j]<a||target[j]>b)) return {...out,reason:"outside_type_range"};
    const widths=bounds.map(([a,b])=>a===b?0:Math.max(1,Math.floor((b-a)*15/100)));
    const nearby=support.filter(row=>row.every((v,j)=>Math.abs(v-target[j])<=widths[j])).length;
    if(nearby<5) return {...out,reason:"sparse_combination",support:nearby};
    const values=model.predict({kind,lines,exceptions});
    const [value,reason]=values[method];
    if(reason) return {...out,reason:"model_unavailable"};
    return {...out,status:"preview",estimate:value,baseline:values.by_kind[0],
      total:Number((value*quantity).toFixed(6)),support:nearby,calibration:n,single_span:[Math.max(0,value-q),value+q]};
  }
  function batch(items) {
    requireThat(Array.isArray(items) && items.length>=1 && items.length<=100,"invalid_batch");
    const blocked={}, plans=[];
    let quantity=0;
    for(let i=0;i<items.length;i++){
      const row=items[i];
      requireThat(row && typeof row==="object" &&
        Object.keys(row).sort().join(",")==="exceptions,kind,lines,quantity","invalid_batch");
      requireThat(/^k[0-9]{3,4}$/.test(row.kind),"invalid_type");
      const plan=estimate(row.kind,row.lines,row.exceptions,row.quantity);
      quantity+=plan.quantity;
      requireThat(quantity<=1000,"invalid_quantity");
      if(plan.status!=="preview") blocked[String(i+1)]=plan.reason;
      plans.push(plan);
    }
    const fail=Object.keys(blocked).length>0;
    return {status:fail?"abstained":"preview",blocked,quantity,rows:plans.length,method,unit:"minutes",
      total:fail?null:Number(sum(plans.map(p=>p.total)).toFixed(6)),
      baseline_total:fail?null:sum(plans.map(p=>p.baseline*p.quantity)),advisory_only:true,deployment:"hold"};
  }
  function compare(items) {
    if (!study || r.source!=="synthetic" || !allowed) return null;
    const ordinary=batch(items);
    if(ordinary.status!=="abstained" || Object.values(ordinary.blocked).some(x=>x!=="sparse_combination"))return null;
    const details=[];
    let simulated=0,base=0,affected=0;
    for(const [index,{kind,lines,exceptions,quantity}] of items.entries()){
      const official=estimate(kind,lines,exceptions,quantity);
      let minutes=official.estimate, baseline=official.baseline;
      if(official.status!=="preview"){
        if(official.reason!=="sparse_combination" || ![3,4].includes(official.support))return null;
        const [dx,dy]=profiles.get(kind).bounds.map(([a,b])=>a===b?0:Math.max(1,Math.floor((b-a)*15/100)));
        const observed=[];
        for(const [i,p] of study.predictions.entries()){
          const row=study.rows[i];
          if(row.kind!==kind || p.reason || !known(p,r.cuts[1]) || row.lines===null || row.exceptions===null)continue;
          if(Math.abs(row.lines-lines)>dx || Math.abs(row.exceptions-exceptions)>dy)continue;
          const error=Math.abs(p.actual-p.estimate);
          observed.push([error,Math.abs(p.actual-p.baseline)-error]);
        }
        if(observed.length<2)return null;
        const peak=Math.max(...observed.map(p=>p[0])), gain=mean(observed.map(p=>p[1]));
        if(peak>5 || gain<.5)return null;
        const values=model.predict({kind,lines,exceptions});
        if(values[method][1])return null;
        minutes=values[method][0];
        baseline=values.by_kind[0];
        details.push({row:index+1,quantity,train:official.support,selection:observed.length,
          largest_error:peak,mean_gain:gain,minutes,baseline});
        affected+=quantity;
      }
      simulated+=quantity*minutes;
      base+=quantity*baseline;
    }
    return {status:"example_only",rows:items.length,quantity:ordinary.quantity,
      simulated_minutes:Number(simulated.toFixed(6)),type_reference_minutes:base,
      affected,extra_if_eight_minutes_later:8*affected,details,advisory_only:true,deployment:"hold"};
  }
  return {estimate,options,batch,compare};
}
function readiness(raw,as_of,receipts=null) {
  const {rows,source,match}=verified(raw,as_of,receipts);
  const seen=rows.filter(r=>r.at<as_of);
  const completed=seen.filter(r=>known(r,as_of)).length;
  return {...(match?{receipts:match}:{}),schema:"il.readiness/1",as_of,source,rows:seen.length,excluded_future:rows.length-seen.length,
    completed,pending:seen.length-completed,
    missing_inputs:seen.filter(r=>r.lines===null||r.exceptions===null).length,
    types:new Set(seen.map(r=>r.kind)).size,distinct_times:new Set(seen.map(r=>r.at)).size,
    needed:Math.max(0,240-seen.length),deployment:"hold"};
}
function analyze(raw,as_of,cuts=null,receipts=null,experiment=false) {
  activePlan=null;
  const {rows,source,aliases,match}=verified(raw,as_of,receipts);
  const valid=t=>Number.isInteger(t)&&t>0&&t<=MAX;
  requireThat(valid(as_of),"invalid_integer");
  const visible=rows.filter(r=>r.at<as_of), n=visible.length;
  requireThat(n>=240,"need_240");
  if(cuts===null) cuts=[visible[Math.floor(n/2)].at,visible[Math.floor(n*7/10)].at];
  requireThat(Array.isArray(cuts)&&cuts.length===2&&cuts.every(valid),"invalid_cuts");
  const [start,test]=cuts;
  requireThat(start<test && test<as_of,"invalid_cuts");
  const train=visible.filter(r=>r.at<start);
  const dev=visible.filter(r=>r.at>=start && r.at<test);
  const final=visible.filter(r=>r.at>=test);
  requireThat(train.length>=80&&Math.min(dev.length,final.length)>=40,"split_too_small");
  const model=build(train,start);
  const d=model.score(dev), development=ratings(d,test),chosen=choose(development);
  const f=model.score(final), evaluation=ratings(f,as_of);
  const points=f[chosen], m=evaluation[chosen];
  const feedback=monitor(d[chosen],points,test,as_of);
  const comparisons={};
  for(const ref of refs) {
    const g=[];
    points.forEach((p,i)=>{
      if(known(p,as_of)) g.push(Math.abs(p.actual-f[ref][i].estimate)-Math.abs(p.actual-p.estimate));
    });
    comparisons[ref]={gain:mean(g),interval:g.length>=32?interval(g):null};
  }
  const kinds=segments(points,as_of), guards=safeguards(d[chosen],points,test,as_of,kinds);
  const issues=[...guards.reasons];
  if(model.train.reason||model.train.fit<40) issues.push("fit_unavailable");
  if((train.length-model.train.completed)*5>train.length) issues.push("train_incomplete");
  if(!usable(development.by_kind)) issues.push("dev_incomplete");
  if(refs.includes(chosen)) issues.push("retain_baseline");
  if(!usable(m)) issues.push("evaluation_incomplete");
  if(feedback.status!=="no_alert") issues.push(...feedback.reasons);
  if(!refs.includes(chosen)){
    if(Object.values(comparisons).some(g=>!g.interval||g.gain<.5||g.interval[0]<=0)) issues.push("unproven_gain");
    if(m.completed && refs.some(k=>m.under_rate>evaluation[k].under_rate+.05)) issues.push("under_risk");
    if(kinds.some(r=>r.worse)) issues.push("subgroup_loss");
  }
  const actuals=visible.filter(row=>known(row,as_of)).map(row=>row.actual);
  const history={complete:actuals.length,mean:mean(actuals)};
  const report={history,schema:"il.review/1",version:"1.3.0",source,as_of,start:train[0].at,last:final.at(-1).at,
    cuts,rows:n,excluded_future:rows.length-n,train:model.train,development,evaluation,chosen,
    comparisons,feedback,safeguards:guards,issues,display:issues.length?"hold":"preview",timeline:timeline(points,as_of),
    segments:kinds,advisory_only:true,deployment:"hold",independent_review:"NOT_RUN",net_benefit:null};
  if(match) report.receipts=match;
  const study=experiment&&source==="synthetic"?{rows:dev,predictions:d[chosen]}:null;
  activePlan=planner(report,model,train,final,points,aliases,study);
  return report;
}
return {analyze,time,readiness,options:()=>activePlan.options,estimate:(...args)=>activePlan.estimate(...args),batch:items=>activePlan.batch(items),compare:items=>activePlan.compare(items)};
})();
