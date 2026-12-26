/* Developer-only runner for JSON lines, no user uploads used by tests. */
const {createInterface}=require("node:readline");
const fs=require("node:fs");
const vm=require("node:vm");
const sandbox={TextDecoder};
vm.createContext(sandbox);
const src=fs.readFileSync(__dirname+"/engine.js","utf8");
vm.runInContext(src+"\nglobalThis.run=ReviewEngine.analyze;globalThis.plan=ReviewEngine.estimate;globalThis.many=ReviewEngine.batch;",sandbox);
createInterface({input:process.stdin}).on("line",line=>{
  const [seeds,encoded,now,cuts,plans,receipts]=JSON.parse(line);
  if(seeds) sandbox.REVIEW_SEEDS=seeds;
  try {
    const result=sandbox.run(Buffer.from(encoded,"base64"),now,cuts,receipts==null?null:Buffer.from(receipts,"base64"));
    if(plans) {
      result.probes=plans.map(args=>sandbox.plan(...args));
      const items=plans.map(([kind,lines,exceptions,quantity])=>({kind,lines,exceptions,quantity}));
      result.batches=[sandbox.many([items[2],items[7]]),sandbox.many(items)];
    }
    console.log(JSON.stringify(result));
  }
  catch(err){console.log(JSON.stringify({error:err.message,receipts:err.receipts}));}
});
