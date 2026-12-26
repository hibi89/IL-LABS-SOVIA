self.onmessage=({data})=>{
  try {
    if(data.action==="batch"){
      const result=ReviewEngine.batch(data.items);
      self.postMessage({batch:result,ticket:data.ticket});
      return;
    }
    if(data.action==="estimate"){
      const result=ReviewEngine.estimate(...data.args);
      self.postMessage({answer:result,ticket:data.ticket});
      return;
    }
    const [a,b,t]=data.settings;
    if(Boolean(a)!==Boolean(b)) throw new Error("invalid_cuts");
    const cuts=a?[ReviewEngine.time(a),ReviewEngine.time(b)]:null;
    const when=t?ReviewEngine.time(t):data.asOf;
    let report;
    try {report=ReviewEngine.analyze(data.raw,when,cuts,data.receipts);}
    catch (error) {
      if(!["need_240","split_too_small","invalid_cuts"].includes(error.message))throw error;
      self.postMessage({error:error.message,quality:ReviewEngine.readiness(data.raw,when,data.receipts)});
      return;
    }
    self.postMessage({report,options:ReviewEngine.options()});
  } catch (e) {
    self.postMessage({error:e.message,receipts:e.receipts,where:e.where});
  }
};
