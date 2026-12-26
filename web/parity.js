/* Developer-only runner for JSON lines, no user uploads used by tests. */
const {createInterface}=require("node:readline");
const fs=require("node:fs");
const vm=require("node:vm");
const sandbox={TextDecoder};
vm.createContext(sandbox);
const src=fs.readFileSync(__dirname+"/engine.js","utf8");
vm.runInContext(src+"\nglobalThis.run=ReviewEngine.analyze;globalThis.plan=ReviewEngine.estimate;globalThis.many=ReviewEngine.batch;globalThis.compare=ReviewEngine.compare;",sandbox);
createInterface({input:process.stdin}).on("line",line=>{
  const [seeds,encoded,now,cuts,plans,receipts,grid]=JSON.parse(line);
  if(seeds) sandbox.REVIEW_SEEDS=seeds;
  try {
    const result=sandbox.run(Buffer.from(encoded,"base64"),now,cuts,receipts==null?null:Buffer.from(receipts,"base64"),grid===true);
    if(grid===true){
      const out={strict:0,held:0,added:[]};
      for(const kind of ["k001","k002"]) for(let lines=1;lines<=30;lines++) for(let exceptions=0;exceptions<6;exceptions++){
        const p=sandbox.plan(kind,lines,exceptions,1);
        if(p.status==="preview"){out.strict++;continue;}
        out.held++;
        const item=sandbox.compare([{kind,lines,exceptions,quantity:1}]);
        if(item)out.added.push([kind,lines,exceptions,item]);
      }
      console.log(JSON.stringify(out));
      return;
    }
    if(plans) {
      result.probes=plans.map(args=>sandbox.plan(...args));
      const items=plans.map(([kind,lines,exceptions,quantity])=>({kind,lines,exceptions,quantity}));
      result.batches=[sandbox.many([items[2],items[7]]),sandbox.many(items)];
    }
    console.log(JSON.stringify(result));
  }
  catch(err){console.log(JSON.stringify({error:err.message,receipts:err.receipts}));}
});
