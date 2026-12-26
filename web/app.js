"use strict";
const $=id=>document.getElementById(id);
const icon=name=>'<svg class="ico" aria-hidden="true"><use href="#i-'+name+'"/></svg>';
const fmt=(v,d=2)=>v===null||!Number.isFinite(v)?"—":v.toLocaleString("ko-KR",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=v=>v===null?"—":fmt(v*100,1)+"%";
const date=(t,year=true)=>new Date((t+32400)*1000).toISOString().slice(year?0:5,10).replaceAll("-",".");
const localDate=t=>new Date((t+32400)*1000).toISOString().slice(0,19);
const stamp=t=>localDate(t).replace("T"," ");
const names={by_kind:"유형별 중앙값",fixed5:"건당 5분",lad:"회귀 모델",forest:"트리 모델"};
const labels={synthetic:"모의 데이터",observed:"실측 표기 · 미검증",unspecified:"출처 미지정"};
const reasons={
  selective_missing:"예측 시간이 긴 업무나 짧은 업무에 미결이 집중돼 평균이 치우칠 수 있어요.",
  recent_spike:"가장 최근에 완료된 사건에서 큰 예측 오차가 집중됐어요.",
  recent_unresolved:"평소 결과가 도착할 시간이 지나도 최근 기록의 40% 넘게 미결이에요.",
  type_incomplete:"일부 업무 유형에서 미결 또는 기준 복귀 비율이 높아요.",
  too_few_mature:"접수 후 24시간이 지난 기록이 각 구간에 40건씩 필요해요.",
  too_few_confirmed:"각 구간에 결과가 확인된 사건이 최소 32건 필요해요.",
  higher_error:"최근에 예측 오차가 커졌어요.",
  more_underestimates:"실제보다 5분 넘게 짧게 예측한 비율이 늘었어요.",
  late_or_missing_truth:"최근 또는 비교 구간의 미결 비율이 20%를 넘었어요.",
  fallback_excess:"최근 또는 비교 구간에 모델을 쓸 수 없는 사례가 20%를 넘었어요.",
  fit_unavailable:"학습할 수 있는 완료 기록이 부족하거나 업무 유형이 너무 많아요.",
  train_incomplete:"학습 시점에 결과가 없던 사건이 20%를 넘었어요.",
  dev_incomplete:"모델을 고를 구간에서 확인된 결과가 부족해요.",
  evaluation_incomplete:"최근 평가에서 완료 건수가 부족하거나 미결·기준 복귀 비율이 높아요.",
  retain_baseline:"두 기준에 비해 오차를 충분히 줄이면서 큰 과소 예측을 억제한 모델이 없어요.",
  unproven_gain:"별도 평가에서 두 기준을 모두 안정적으로 앞서지 못했어요.",
  under_risk:"큰 과소 예측 비율이 비교 기준보다 5%p 넘게 높아요.",
  subgroup_loss:"일부 업무 유형의 오차가 기존 기준보다 커졌어요."
};
const errors={
  receipt_headers:"접수 목록은 검토 기록에서 처리분과 결과시각을 뺀 8개 열만 씁니다.",
  receipt_scope_required:"대조하려면 검토 기록에도 조직·정책·출처를 포함한 10개 열이 필요해요.",
  receipt_scope:"두 파일의 조직·정책·출처가 달라요. 같은 업무 범위를 선택하세요.",
  receipt_empty:"조회 기준보다 먼저 접수된 업무가 두 파일 모두에 없어요.",
  receipt_mismatch:"두 파일의 기간과 접수 내용을 확인하세요. 빠진 업무는 검토 기록에 복원하고, 결과를 모르면 처리분과 결과시각만 비워 두세요.",
  csv_size:"빈 파일이거나 1 MiB를 넘었어요. 1,048,576바이트 이하의 CSV를 선택하세요.",
  csv_encoding:"UTF-8 또는 CP949로 저장한 CSV가 필요해요.",
  csv_headers:"열 이름이 양식과 달라요. 양식의 10개 열만 사용하거나 조직·정책·출처를 모두 뺀 7개 열을 사용하세요.",
  csv_width:"열 개수가 첫 줄과 달라요. 값 안에 쉼표가 있으면 따옴표로 감싸세요.",
  csv_too_many:"파일 하나에 최대 4,096건까지 읽을 수 있어요.",
  invalid_csv:"CSV 따옴표와 파일 형식을 확인하세요. 엑셀에서는 CSV UTF-8로 저장하세요.",
  no_cases:"열 이름 아래에 검토 기록을 넣어 주세요.",
  invalid_source:"출처에는 모의 또는 실측을 입력하세요.",
  invalid_label:"조직·정책·사건번호는 영문, 숫자, 밑줄, 붙임표로 만든 1~64자 별칭만 받습니다.",
  invalid_kind:"업무유형은 한글, 영문, 숫자, 밑줄, 붙임표로 만든 1~32자 별칭을 사용하세요.",
  scope_mismatch:"여러 조직, 정책 또는 출처가 섞였어요. 하나씩 분리해서 분석하세요.",
  repeated_group:"사건번호가 중복됐어요. 재시도는 같은 업무의 최초 기록 한 건으로 정리하세요.",
  unpaired_truth:"처리분과 결과시각은 둘 다 채우거나 미결이면 둘 다 비워 주세요.",
  early_truth:"결과시각이 접수일시보다 빨라요.",
  invalid_time:"날짜와 시간을 확인하세요. 예시는 2026-01-02 14:30입니다.",
  invalid_integer:"시간이나 숫자가 입력 범위를 벗어났어요.",
  invalid_count:"항목수, 예외수, 처리분은 0~1,000,000의 정수로 입력하세요.",
  need_240:"기준 시각보다 앞선 사건이 240건 이상 필요해요.",
  invalid_cuts:"두 경계 시각을 모두 채우거나 모두 비우세요. 학습 종료, 평가 시작, 조회 기준 순이어야 해요.",
  split_too_small:"같은 시각의 사건은 나누지 않아요. 학습 80건, 선택과 평가에 각각 40건 이상이 들어가도록 기간을 바꿔 보세요.",
  timeout:"분석이 오래 걸려 중지했어요. 다른 앱을 닫거나 시간 구간을 줄여 다시 시도하세요.",
  read:"파일을 읽지 못했어요. 로컬에 저장한 CSV로 다시 시도하세요.",
  worker:"브라우저에서 로컬 분석을 시작하지 못했어요. 최신 Chrome 또는 Edge에서 HTML 파일을 직접 열어 주세요."
};
let current=null, worker=null, runId=0, timer=null;
const art=$("art");
art.innerHTML=Array.from({length:21},(_,i)=>'<path d="M 170 '+(340+i*6)+' C 310 '+(150+i*8)+', 400 '+(288-i*12)+', 495 '+(32+i*10)+'" fill="none" stroke="#9dd9ff" stroke-width="1" opacity="'+(.08+i*.007)+'"/>').join("");
function status(r) {
  const has=k=>r.issues.includes(k);
  if(r.display==="preview") return ["참고 가능","예상 작업 시간"];
  if(has("selective_missing")) return ["결과 대기","미결이 한쪽에 몰렸어요","특정 업무의 완료 기록이 빠졌는지 확인하세요. 기록이 고르게 들어온 뒤 다시 비교하세요."];
  if(has("recent_spike")) return ["예측 보류","최근에 큰 오차가 몰렸어요","최근 업무의 난이도나 처리 절차가 바뀌었는지 확인하고 새 결과를 더 모아 주세요."];
  if(has("recent_unresolved")) return ["결과 대기","최근 결과가 늦어져요","결과 입력이 밀렸는지 확인하세요. 미결을 0분으로 처리하지 마세요."];
  if(has("higher_error")||has("more_underestimates")) return ["예측 보류","최근 오차가 커졌어요","같은 업무에 시간이 더 걸리는지 확인하고, 최근 완료 기록을 보강해 다시 검증하세요."];
  if(has("late_or_missing_truth")||has("train_incomplete")||has("dev_incomplete")) return ["결과 대기","완료 기록이 부족해요","미결 업무의 처리분과 결과시각을 확인하세요. 모르는 값을 0분으로 채우지 마세요."];
  if(has("type_incomplete")) return ["예측 보류","유형별 확인이 필요해요","데이터 점검에서 미결 또는 기준 복귀가 집중된 유형을 확인하세요."];
  if(has("fallback_excess")) return ["예측 보류","낯선 입력이 많아요","업무 유형과 항목 수 범위가 바뀌었는지 확인하고 같은 조건의 이력을 모으세요."];
  if(has("fit_unavailable")||has("too_few_mature")||has("too_few_confirmed")||has("evaluation_incomplete"))
    return ["판단 보류","검증 자료가 부족해요","접수 후 하루 이상 지난 완료 업무와 학습 입력을 더 확보한 뒤 다시 확인하세요."];
  if(has("retain_baseline")) return ["기준 유지","기존 방식을 유지하세요","업무 난이도를 설명할 수 있는 기록이 더 쌓일 때까지 기존 기준을 유지하세요."];
  return ["예측 보류","개선 근거가 부족해요","모델 비교와 업무 유형별 오차를 확인하고 다음 기간에서 다시 검증하세요."];
}
function message(html,warn=false) {
  return '<div class="callout'+(warn?" warn":"")+'">'+icon(warn?"alert":"info")+'<div>'+html+'</div></div>';
}
function tab(id) {
  for (const button of $("tabs").children) {
    const active=button.id===id;
    button.setAttribute("aria-selected",String(active));
    button.tabIndex=active?0:-1;
    $(button.getAttribute("aria-controls")).hidden=!active;
  }
}
for (const b of $("tabs").children) b.onclick=()=>tab(b.id);
$("tabs").onkeydown=e=>{
  const keys=["ArrowLeft","ArrowRight","Home","End"];
  if(!keys.includes(e.key)) return;
  const buttons=Array.from($("tabs").children),i=buttons.indexOf(e.target);
  e.preventDefault();
  const next=buttons[e.key==="Home"?0:e.key==="End"?2:(i+(e.key==="ArrowRight"?1:2))%3];
  tab(next.id);next.focus();
};
let planOptions=[], ticket=0, proposal=null, applied=null;
function mixDialog() {
  if(!current || current.display!=="preview" || $("scenario").value!=="sparse")return;
  proposal=null;
  openDialog("드문 업무가 섞이면?",'<p>100건 중 드문 업무가 몇 건인지 바꿔 보세요. 예제에서만 다른 기간의 기록을 더해 비교합니다.</p>'+
    '<div class="mixCard"><div class="mixNumbers"><span>일반 업무 <b id="commonN">80건</b></span>'+
    '<label for="rareCount">드문 업무 <b id="rareN">20건</b></label></div>'+
    '<input type="range" id="rareCount" min="1" max="99" step="1" value="20" aria-label="100건 중 드문 업무 건수">'+
    '<div class="mixLimits"><span>드문 업무 1건</span><span>99건</span></div></div>'+
    '<div id="planAnswer" role="status" aria-live="polite"></div>'+
    '<div class="row line"><button id="manualMix">조건 직접 입력</button><button class="primary" id="finishMix">닫기</button></div>');
  const redraw=()=>{
    const n=$("rareCount").valueAsNumber;
    $("rareN").textContent=n+"건";
    $("commonN").textContent=(100-n)+"건";
    $("rareCount").setAttribute("aria-valuetext","드문 업무 "+n+"건, 일반 업무 "+(100-n)+"건");
    $("rareCount").style.setProperty("--pct",(n-1)/98*100+"%");
    $("planAnswer").setAttribute("aria-busy","true");
    worker.postMessage({action:"batch",ticket:++ticket,items:[
      {kind:"k001",lines:15,exceptions:2,quantity:100-n},
      {kind:"k002",lines:1,exceptions:0,quantity:n}
    ]});
  };
  $("manualMix").onclick=()=>batchDialog(true);
  $("finishMix").onclick=()=>$("dialog").close();
  $("rareCount").oninput=redraw;
  $("rareCount").focus({preventScroll:true});
  redraw();
}
function batchDialog(manual=false) {
  if(manual!==true && $("scenario").value==="sparse" && !applied?.batch)return mixDialog();
  const rare=$("rareCount")?.valueAsNumber||20;
  if(!current || current.display!=="preview" || !planOptions.length)return;
  proposal=null;
  openDialog("여러 업무 합산",'<p>현재 파일의 유형 번호를 사용하세요. 엑셀에서 아래 네 열의 숫자만 복사하거나 쉼표로 구분해 입력하세요.</p>'+
    '<p class="tiny" id="availableKinds"></p>'+
    '<label class="batchLabel" for="orders">유형 번호, 항목 수, 예외 수, 건수</label>'+
    '<textarea id="orders" rows="4" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off" aria-describedby="orderHelp"></textarea>'+
    '<p class="tiny" id="orderHelp">최대 100줄 · 합계 1,000건. 첫 값은 현재 분석의 유형 번호입니다.</p>'+
    '<div id="planAnswer" role="status"></div>'+
    '<p class="tiny">처음에는 예시 조건이 채워집니다. 한 줄이라도 보류되면 전체 합계를 내지 않습니다. 과거와 다른 업무 구성에서는 오차가 커질 수 있습니다.</p>'+
    '<div class="row line"><button id="onePlan">단일 조건</button><button id="applyBatch" class="primary" disabled>합계 적용</button></div>');
  $("availableKinds").textContent=planOptions.map(p=>Number(p.kind.slice(1))+"번 "+p.label+
    " (항목 "+p.bounds[0].join("~")+" · 예외 "+p.bounds[1].join("~")+")").join(" / ");
  const defaults=planOptions.slice(0,2).map((p,j)=>[Number(p.kind.slice(1)),...p.typical,j===0?40:60].join(", "));
  const special=$("scenario").value==="sparse";
  if(special)$("dialogTitle").textContent="드문 조합 비교 · 합성 예제";
  $("orders").value=applied?.batch?applied.text:special?("1, 15, 2, "+(100-rare)+"\n2, 1, 0, "+rare):defaults.join("\n");
  $("orders").oninput=askBatch;
  $("onePlan").onclick=()=>{ticket++;openSingle();};
  $("applyBatch").onclick=()=>{
    if(!proposal?.batch)return;
    applied=proposal;
    displayBasis();updateCount(applied.result.quantity);
    $("dialog").close();
    $("live").textContent=$("meaning").textContent;
  };
  askBatch();
}
function askBatch() {
  ticket++;proposal=null;$("applyBatch").disabled=true;
  const input=$("orders").value.trim();
  const warn=t=>{$("planAnswer").textContent=t;};
  if(!input||input.length>12000) return warn("숫자 네 열을 입력하세요. 한 번에 최대 100줄입니다.");
  const lines=input.split(/\r?\n/);
  if(lines.length>100) return warn("최대 100줄까지 계산합니다.");
  const items=[];
  let n=0;
  for(const [i,s] of lines.entries()) {
    const cells=s.split(/,|\t/).map(v=>v.trim());
    if(cells.length!==4 || cells.some(v=>!/^\d{1,7}$/.test(v)))
      return warn((i+1)+"줄 · 쉼표나 탭으로 구분한 정수 4개를 입력하세요.");
    const [id,lines,exceptions,quantity]=cells.map(Number);
    const kind="k"+String(id).padStart(3,"0");
    if(!planOptions.some(p=>p.kind===kind))return warn((i+1)+"줄 · 위 목록에서 유형 번호를 확인하세요.");
    if(lines>1e6||exceptions>1e6||quantity<1) return warn((i+1)+"줄 · 항목과 예외는 0~100만, 건수는 1 이상이어야 합니다.");
    n+=quantity;
    if(n>1000) return warn("모든 줄의 건수를 더해 1,000건 이하로 조정하세요.");
    items.push({kind,lines,exceptions,quantity});
  }
  warn("계산 중입니다.");
  worker.postMessage({action:"batch",ticket,items});
}
function demoComparison(study){
  if(!study || study.status!=="example_only" || $("scenario").value!=="sparse")return false;
  const duration=minutes=>{
    const t=Math.round(minutes);
    return (t>=60?fmt(Math.floor(t/60),0)+"시간 ":"")+t%60+"분";
  };
  const first=study.details[0];
  const more=study.details.length>1?" 외 "+(study.details.length-1)+"줄":"";
  const label=$("rareCount")?"드문 업무":$("orders")?first.row+"줄"+more:"이 조건";
  const n=fmt(study.affected,0), amount=fmt(study.quantity,0);
  const delay=study.extra_if_eight_minutes_later;
  $("planAnswer").innerHTML='<div id="trial"><b>기본 계산은 보류했어요.</b>'+
    '<p>'+label+' · 비슷한 학습 사례가 '+first.train+'건으로 5건보다 적어요.</p>'+
    '<div class="sample-compare"><span>합성 실험 · '+amount+'건</span><strong>'+duration(study.simulated_minutes)+'</strong>'+
    '<span>유형별 기준</span><b>'+duration(study.type_reference_minutes)+'</b></div>'+
    '<p>모델 선택 기간에 비슷한 사례 '+first.selection+'건이 더 있었어요. 가장 큰 오차는 '+fmt(first.largest_error,2)+'분이었어요.</p>'+
    '<p class="trial-caution">드문 업무 '+n+'건이 각각 8분 더 걸리면 <b>'+duration(delay)+' 추가</b><br>그때의 합계는 '+duration(study.simulated_minutes+delay)+'입니다.</p>'+
    '<p class="trial-limit">가정에 따른 예제입니다. 이 값은 실제 업무와 저장 보고서에 반영되지 않아요.</p></div>';
  return true;
}
function answerBatch(data) {
  if(data.ticket!==ticket || !$("dialog").open)return;
  if($("rareCount")){
    if(!demoComparison(data.study))$("planAnswer").textContent="이 조합은 비교할 수 없어요.";
    $("planAnswer").removeAttribute("aria-busy");
    return;
  }
  if(!$("orders"))return;
  const v=data.batch;
  if(v.status!=="preview"){
    if(demoComparison(data.study))return;
    const bad=Object.keys(v.blocked);
    const first=v.blocked[bad[0]]==="outside_type_range"?"학습 범위를 벗어났어요.":"가까운 학습 기록이 부족해요.";
    $("planAnswer").textContent=bad[0]+"줄 · "+first+" 전체 "+bad.length+"줄을 확인해야 합계를 계산할 수 있어요.";
    return;
  }
  const minutes=Math.round(v.total);
  $("planAnswer").innerHTML='<strong>'+v.quantity+'건 · '+fmt(Math.floor(minutes/60),0)+'시간 '+minutes%60+'분</strong><p>유형별 기준 '+fmt(v.baseline_total/60,1)+'시간 · '+v.rows+'개 조건을 모두 확인했어요.</p>';
  proposal={batch:true,result:v,text:$("orders").value};
  $("applyBatch").disabled=false;
}

$("manyPlan").onclick=batchDialog;
function displayBasis() {
  if(!current || current.display!=="preview")return;
  $("planner").hidden=!!applied?.batch;
  if(applied?.batch) {
    const v=applied.result;
    $("meaning").textContent=v.rows+"개 조건 · "+fmt(v.quantity,0)+"건 · 조건별 예측 합계";
    $("changePlan").textContent="단일 조건 설정";
    $("outTitle").textContent="여러 업무 합계";
    $("activePlan").hidden=false;
    $("activePlan").textContent="동일 업무의 유형별 기준 합계 "+fmt(v.baseline_total/60,1)+"시간";
    return;
  }
  const per=applied?applied.result.estimate:current.history.mean;
  const context=applied?("유형 "+Number(applied.result.kind.slice(1))+" · 항목 "+applied.lines+"개 · 예외 "+applied.exceptions+"개"):
    "완료 "+fmt(current.history.complete,0)+"건의 관측 평균";
  $("meaning").textContent="건당 약 "+fmt(per,1)+"분 · "+context;
  $("changePlan").textContent=applied?"조건 다시 설정":"업무 조건 설정";
  $("outTitle").textContent=applied?"조건별 작업 시간":"평균 기준 작업 시간";
  $("activePlan").hidden=!applied;
  $("activePlan").textContent=applied?"단건 과거 오차 반영 "+applied.result.single_span.map(v=>fmt(v,1)).join("~")+"분":"";
}
function askPlan() {
  ticket++;
  if(!$("planKind") || !worker) return;
  proposal=null;
  $("applyPlan").disabled=true;
  const lines=$("planLines").valueAsNumber,exceptions=$("planExceptions").valueAsNumber;
  const valid=n=>Number.isInteger(n)&&n>=0&&n<=1e6;
  if(!valid(lines)||!valid(exceptions)) {
    $("planAnswer").textContent="항목 수와 예외 수를 0 이상의 정수로 입력하세요.";
    return;
  }
  $("planAnswer").textContent="비슷한 업무 기록을 확인하고 있어요.";
  worker.postMessage({action:"estimate",ticket,args:[$("planKind").value,lines,exceptions,1]});
}
function answerPlan(data) {
  if(!$("planKind") || data.ticket!==ticket) return;
  const v=data.answer;
  if(v.status!=="preview") {
    if(demoComparison(data.study))return;
    const why={outside_type_range:"이 유형의 학습 범위를 벗어났어요. 위에 표시된 범위 안에서 다시 입력하세요.",
      sparse_combination:"비슷한 이력이 "+v.support+"건뿐이에요. 5건 미만인 조합은 예측을 보류합니다."};
    $("planAnswer").textContent=why[v.reason]||"이 조건으로는 예측을 검증할 수 없어요.";
    return;
  }
  proposal={result:v,lines:$("planLines").valueAsNumber,exceptions:$("planExceptions").valueAsNumber};
  $("planAnswer").innerHTML="<strong>건당 "+fmt(v.estimate,1)+"분</strong> · 기존 기준 "+fmt(v.baseline,1)+"분"+
    '<p>비슷한 학습 기록 '+v.support+'건 · 오차 확인 '+v.calibration+'건</p>'+
    '<p>과거 오차를 적용한 단건 범위 <b>'+v.single_span.map(t=>fmt(t,1)).join(" ~ ")+'분</b></p>';
  $("applyPlan").disabled=false;
}
function planDefaults() {
  const p=planOptions.find(opt=>opt.kind===$("planKind").value);
  const seed=$("scenario").value==="sparse"&&p.kind==="k002"?[1,0]:p.typical;
  const v=applied&&!applied.batch&&applied.result.kind===p.kind?[applied.lines,applied.exceptions]:seed;
  ["planLines","planExceptions"].forEach((k,j)=>{
    $(k).value=v[j];$(k+"Bounds").textContent="학습 범위 "+p.bounds[j].join("~")+"개";
  });
  askPlan();
}
function openSingle(){
  if(!current || current.display!=="preview" || !planOptions.length) return;
  openDialog("업무 조건 설정",'<p>같은 조건으로 반복할 업무의 시간을 계산합니다. 충분한 이력이 있는 유형만 선택할 수 있어요.</p>'+
    '<div class="planform"><label>업무 유형<select id="planKind"></select></label>'+
    '<div><label>항목 수<input type="number" min="0" max="1000000" step="1" id="planLines"><small id="planLinesBounds"></small></label>'+
    '<label>예외 수<input type="number" min="0" max="1000000" step="1" id="planExceptions"><small id="planExceptionsBounds"></small></label></div></div>'+
    '<div id="planAnswer" role="status"></div><p class="tiny">해당 유형에서 확인한 오차의 약 90%를 반영했습니다. 다음 건의 처리 시간을 보장하지 않아요. 그래프는 전체 평가 기록 기준입니다.</p>'+
    '<div class="row line"><button id="clearPlan">평균으로 복귀</button><button class="primary" id="applyPlan" disabled>이 조건 적용</button></div>');
  for(const p of planOptions) {
    const option=document.createElement("option");option.value=p.kind;
    option.textContent=p.label+" · 유형 "+Number(p.kind.slice(1));$("planKind").appendChild(option);
  }
  if(applied&&!applied.batch) $("planKind").value=applied.result.kind;
  $("planKind").onchange=planDefaults;
  $("planLines").oninput=askPlan;$("planExceptions").oninput=askPlan;
  function apply(next) {
    applied=next;
    displayBasis();updateCount(Number($("count").value));
    $("dialog").close();
    $("live").textContent=$("meaning").textContent;
  }
  $("applyPlan").onclick=()=>{if(proposal)apply(proposal);};
  $("clearPlan").onclick=()=>apply(null);
  planDefaults();
};
$("changePlan").onclick=openSingle;
function exportData() {
  if(!applied) return current.display==="preview" ? {...current,workload:{basis:"historical_mean",quantity:Number($("count").value),total:current.history.mean*Number($("count").value)}} : current;
  if(applied.batch)return {...current,scenario:applied.result};
  const quantity=Number($("count").value);
  const scenario={...applied.result,quantity,lines:applied.lines,exceptions:applied.exceptions,
    total:Number((applied.result.estimate*quantity).toFixed(6))};
  return {...current,scenario};
}
function updateCount(value) {
  if(!current||current.display!=="preview") return;
  if(!Number.isInteger(value)||value<1||value>1000){
    $("save").disabled=true;
    $("estimate").innerHTML="<strong>1~1,000건을 입력하세요</strong>";
    $("count").setAttribute("aria-invalid","true");return;
  }
  $("save").disabled=false;
  $("count").removeAttribute("aria-invalid");
  $("range").value=value;
  $("range").style.setProperty("--pct",(value-1)/999*100+"%");
  $("count").value=value;
  const minutes=Math.round(applied?.batch?applied.result.total:(applied?applied.result.estimate:current.history.mean)*value);
  $("estimate").innerHTML=(minutes>=60?"<b>"+fmt(Math.floor(minutes/60),0)+"</b>시간 ":"")+"<b>"+(minutes%60)+"</b>분";
}
$("range").oninput=e=>updateCount(Number(e.target.value));
$("count").oninput=e=>updateCount(Number(e.target.value));
$("count").onchange=()=>updateCount(Math.max(1,Math.min(1000,Math.round(Number($("count").value)||1))));
function chart(r) {
  const t=r.timeline;
  const top=Math.max(1,...t.flatMap(p=>[p.mae,p.baseline]).filter(v=>v!==null));
  const small=window.innerWidth<=600, h=small?220:166, left=small?55:40,right=615,bottom=h-(small?40:27);
  const ceiling=Math.max(3,Math.ceil(top/3)*3);
  const x=i=>left+(right-left)*i/11, y=v=>bottom-(bottom-13)*v/ceiling;
  const svg=$("chart");
  svg.setAttribute("viewBox","0 0 640 "+h);
  let body='<defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#517efa" stop-opacity=".20"/><stop offset="1" stop-color="#517efa" stop-opacity=".015"/></linearGradient></defs>';
  for(let i=0;i<=3;i++) {
    const v=ceiling*i/3;
    body+='<path d="M'+left+' '+y(v)+'H'+right+'" stroke="#dce4f0" stroke-dasharray="'+(i?"4 5":"none")+'"/><text x="'+(left-9)+'" y="'+(y(v)+5)+'" text-anchor="end">'+(v>=1000?fmt(v/1000,0)+"k":v)+'</text>';
  }
  for(const i of [0,4,8,11]) {
    const anchor=i===0?"start":i===11?"end":"middle";
    const label=t[0].start===t.at(-1).end?(i+1)+"구간":date(t[i].start,false);
    body+='<text x="'+x(i)+'" y="'+(h-4)+'" text-anchor="'+anchor+'">'+label+'</text>';
  }
  function path(key,color,active) {
    let start=null,points="";
    const flush=i=>{
      if(start===null) return;
      if(active) body+='<path d="M'+x(start)+' '+bottom+' L'+points+' L'+x(i)+' '+bottom+'Z" fill="url(#wash)"/>';
      body+='<polyline points="'+points+'" stroke="'+color+'" stroke-width="'+(active?3:2.5)+'" stroke-linejoin="round" fill="none" stroke-dasharray="'+(active?"none":"6 5")+'"/>';
      start=null;points="";
    };
    t.forEach((p,i)=>{
      if(p[key]===null){flush(i-1);return;}
      if(start===null) start=i;
      points+=x(i)+","+y(p[key])+" ";
    });
    flush(t.length-1);
    t.forEach((p,i)=>{
      if(p[key]!==null) body+='<circle cx="'+x(i)+'" cy="'+y(p[key])+'" r="'+(active?4:3)+'" fill="white" stroke="'+color+'" stroke-width="2"/>';
    });
  }
  path("baseline","#8999b3",false);
  if(r.chosen!=="by_kind") path("mae","#2759d8",true);
  for(let i=0;i<t.length;i++) body+='<rect class="hit" data-i="'+i+'" x="'+(x(i)-22)+'" y="0" width="44" height="'+bottom+'" />';
  svg.innerHTML=body;
  $("tip").hidden=true;
  for(const el of svg.querySelectorAll(".hit")) {
    const i=Number(el.dataset.i),p=t[i];
    const show=()=>{
      const tip=$("tip");
      tip.innerHTML="<b>"+(i+1)+"구간 · "+date(p.start,false)+" ~ "+date(p.end,false)+"</b>기준 "+fmt(p.baseline)+"분"+
        (r.chosen==="by_kind"?"":" / 후보 "+fmt(p.mae)+"분")+"<br>완료 "+p.completed+"건 · 미결 "+p.pending+"건";
      tip.hidden=false;
      tip.style.left=Math.min(svg.clientWidth-tip.offsetWidth,Math.max(0,x(i)*svg.clientWidth/640-tip.offsetWidth/2))+"px";
    };
    el.onpointerenter=show;el.onclick=show;
    el.onpointerleave=()=>{$("tip").hidden=true;};
  }
  $("chartCaption").textContent=t.every(p=>p.completed===0)?"평가 구간에 확인된 결과가 없어 그래프가 비어 있습니다.":"접수 순서대로 12구간 · 낮을수록 정확해요. 단위는 분입니다.";
}
function key(iconName,title,number,detail) {
  return '<div class="key"><dt>'+icon(iconName)+title+'</dt><dd>'+number+'</dd><p>'+detail+'</p></div>';
}
function table(heads,rows) {
  return '<div class="scroll" tabindex="0"><table><thead><tr>'+heads.map(t=>"<th scope=col>"+t+"</th>").join("")+
    "</tr></thead><tbody>"+rows.map(([active,...cells])=>'<tr class="'+(active?"active":"")+'">'+cells.map(s=>"<td>"+s+"</td>").join("")+"</tr>").join("")+"</tbody></table></div>";
}
function explain(r) {
  const m=r.evaluation[r.chosen], f=r.feedback, ref=f.reference, rec=f.recent;
  const positive=r.display==="preview", test=r.chosen!=="by_kind";
  const diff=r.comparisons.by_kind;
  const delta=f.delta_mae===null?"비교 대기":(f.delta_mae>0?"+":"")+fmt(f.delta_mae)+"분";
  const selection=positive?"새 기간에서도 두 기준보다 정확했어요.":r.issues.slice(0,2).map(i=>reasons[i]).join(" ")+(r.issues.length>2?" 아래에서 전체 사유를 확인하세요.":"");
  let reason=positive?'<b>'+selection+'</b> 모델의 오차는 유형별 기준보다 건당 '+fmt(diff.gain)+"분 작았습니다. 오차 감소는 실제 작업 시간 절감과 다릅니다.":selection;
  const check=r.safeguards;
  const recent=ref.mae!==null && rec.mae!==null && f.delta_mae!==null ? "이전 "+fmt(ref.mae)+"분 → 최근 "+fmt(rec.mae)+"분":"최근 확인 "+rec.complete+"건 · 미결 "+rec.pending+"건";
  $("p-summary").innerHTML='<dl class="key-grid">'+
    key("file","평가 완료",fmt(m.completed,0)+'건 <small>/ '+fmt(m.total,0)+"건</small>","미결 "+m.pending+"건은 정답에서 제외했어요.")+
    key("clock","5분 초과 과소 예측",m.under+'건 <small>· '+pct(m.under_rate)+"</small>","실제보다 5분 넘게 짧게 예상한 건수예요.")+
    key("pulse","최근 오차 변화",delta,recent)+"</dl>"+message(reason,!positive)+
    (r.issues.length>2?'<details><summary>전체 보류 사유 '+r.issues.length+'개</summary><ul>'+r.issues.map(k=>"<li>"+reasons[k]+"</li>").join("")+"</ul></details>":"")+
    '<details><summary>최근 변화와 구간별 오차 자세히 보기</summary><p class="subnote">선택·평가 기간마다 당시 접수 후 24시간이 지난 최근 60건까지 비교합니다. 아래 표는 전체 평가 기간을 12등분한 값입니다. ‘—’는 확인할 결과가 없음을 뜻합니다.</p>'+
    table(["기간","성숙 건수","완료","미결","평균 오차"],[["선택",ref],["평가",rec]].map(([l,w])=>[false,l,w.cases,w.complete,w.pending,fmt(w.mae)+"분"]))+
    table(["평가 구간","완료","미결","유형별 오차",test?"후보 오차":"기준 오차"],r.timeline.map((p,i)=>[false,(i+1)+" · "+date(p.start,false)+" ~ "+date(p.end,false),p.completed,p.pending,fmt(p.baseline),fmt(p.mae)]))+"</details>";
  $("p-models").innerHTML=table(["계산 방식","선택 구간 오차","평가 구간 오차","5분 초과 과소 예측","기준 복귀"],
    Object.keys(names).map(k=>{
      const v=r.evaluation[k];
      return [k===r.chosen,names[k]+(k===r.chosen?(test?" · 선택 후보":" · 기준 유지"):""),fmt(r.development[k].mae)+"분",fmt(v.mae)+"분",v.under+"건",v.fallback+"건"];
    }))+'<p class="subnote">학습 뒤 선택 구간에서만 후보를 고릅니다. 이후의 평가 결과로 다시 고르지 않습니다. 미산출 시에는 유형별 중앙값을 적용하며, 유형별 이력이 5건 미만이면 5분을 적용합니다.</p>'+
    (test?'<details><summary>오차 개선 폭과 불확실성</summary>'+
     table(["비교 기준","평균 오차 감소","95% 재표집 구간"],Object.entries(r.comparisons).map(([k,v])=>[false,names[k],fmt(v.gain)+"분",v.interval?v.interval.map(x=>fmt(x)).join(" ~ ")+"분":"자료 부족"]))+
     '<p class="subnote">같은 사건의 절대오차 차이를 연속 5건 단위로 1,000회 재표집한 구간입니다. 두 기준 모두 평균 0.5분 이상 개선되고 하한이 양수여야 합니다. 동일 조직의 연속 관측이므로 독립 검증은 별도로 필요합니다.</p></details>':"")+
    message("평균 오차는 예측 시간과 실제 시간의 차이를 양수로 바꿔 평균한 값입니다. 큰 과소 예측 비율, 미결과 최근 변화도 따로 확인합니다.");
  const distribution=check.selection.groups;
  const bias=distribution.length?'<details><summary>미결이 한쪽에 몰려 있나요?</summary><p class="subnote">접수 후 하루가 지난 모델 예측 '+check.selection.eligible+'건 중 예측 시간이 긴 쪽과 짧은 쪽을 각각 나머지와 비교합니다. 같은 값이 걸리면 함께 포함합니다.</p>'+
    table(["예측 시간","대상","미결","미결률","나머지 미결률"],distribution.map(g=>[g.flag,(g.tail==="high"?"긴 쪽":"짧은 쪽")+(g.flag?" · 주의":""),g.n,g.pending,pct(g.pending/g.n),pct(g.other_pending/g.others)]))+"</details>":"";
  const sensitivity=m.pending&&m.completed?'<p class="subnote">미결 '+m.pending+'건이 완료 건보다 평균 10분 더 걸렸다고 가정하면 전체 평가 평균은 '+fmt(10*m.pending/m.total)+'분 늘어납니다. 실제 미결 시간은 확인되지 않았습니다.</p>':"";
  const paired=r.receipts?"접수 목록과 "+fmt(r.receipts.matched,0)+"건 일치 · 두 파일에서 함께 빠진 업무는 확인할 수 없어요.":"접수 목록 미대조 · 검토 기록에서 통째로 빠진 업무는 확인할 수 없어요.";
  $("p-quality").innerHTML='<p class="subnote">'+paired+'</p>'+table(["사용 구간","접수일 (한국 시간)","전체","완료","미결"],[
    [false,"학습",date(r.start,false)+" ~ "+date(r.cuts[0]-1,false),r.train.total,r.train.completed,r.train.total-r.train.completed],
    [false,"선택",date(r.cuts[0],false)+" ~ "+date(r.cuts[1]-1,false),r.development.by_kind.total,r.development.by_kind.completed,r.development.by_kind.pending],
    [false,"평가",date(r.cuts[1],false)+" ~ "+date(r.last,false),m.total,m.completed,m.pending]
  ])+'<p class="subnote">모델 학습에 사용 가능한 기록 '+r.train.fit+'건 · 조회 기준 이후 제외 '+r.excluded_future+'건. 각 구간이 끝나기 전에 들어온 결과만 씁니다.</p>'+
  '<details><summary>정확한 기준 시각과 업무 유형별 결과</summary><p class="subnote">선택 시작 '+stamp(r.cuts[0])+' · 평가 시작 '+stamp(r.cuts[1])+' · 조회 기준 '+stamp(r.as_of)+' (한국 시간). 유형은 접수 순서로 부여한 별칭입니다.</p>'+
  table(["유형","완료","미결","기준 복귀","평균 오차","기존 오차","과소 예측"],r.segments.map(s=>[s.worse||check.affected.includes(s.kind),"유형 "+Number(s.kind.slice(1))+(s.worse||check.affected.includes(s.kind)?" · 주의":""),s.completed,s.pending,s.fallback,fmt(s.mae),fmt(s.baseline),s.under]))+
  '</details><p class="subnote">가장 최근 '+check.recent+'건 중 결과 확인 '+check.confirmed+'건 · 큰 오차 '+(check.large??"—")+'건. 추정 도착 시간을 지난 최근 '+check.expected+'건 중 미결 '+check.overdue+'건입니다.</p>'+sensitivity+bias+message("조직·정책·업무 종류가 다른 데이터는 파일을 나눠 분석하세요. 결과시각이 비어 있는 사건은 완료로 계산하지 않습니다.");
}
function decisionDetail(r) {
  const g=r.safeguards, f=r.feedback;
  if(g.selection.flag){
    const part=g.selection.groups.find(t=>t.flag);
    return "예측 시간이 "+(part.tail==="high"?"긴":"짧은")+" 업무의 미결 "+pct(part.pending/part.n)+" · 나머지 "+pct(part.other_pending/part.others);
  }
  if (g.reasons.includes("recent_spike")) return "최근 완료 "+g.confirmed+"건 중 "+g.large+"건의 오차가 "+fmt(g.error_threshold,1)+"분을 넘었어요.";
  if (g.reasons.includes("recent_unresolved")) return "평소 도착 시간을 지난 최근 "+g.expected+"건 중 "+g.overdue+"건의 결과를 기다리고 있어요.";
  if (f.status==="incomplete") return "이전 미결 "+f.reference.pending+"/"+f.reference.cases+"건 · 최근 미결 "+f.recent.pending+"/"+f.recent.cases+"건";
  if (f.status==="review" && f.delta_mae>0) return "이전 "+fmt(f.reference.mae)+"분에서 최근 "+fmt(f.recent.mae)+"분으로 늘었어요.";
  if (g.affected.length) return "총 "+g.affected.length+"개 유형의 기록이 부족하거나 입력이 낯설어요.";
  return reasons[r.issues[0]];
}
function render(r,sample) {
  current=r;
  const [tag,title,next]=status(r), pass=r.display==="preview";
  $("context").innerHTML='<span class="tag">'+(sample?"합성 예제":labels[r.source])+"</span>"+date(r.start)+" ~ "+date(r.last)+'<span class="sep"></span>'+fmt(r.rows,0)+"건";
  if(r.receipts)$("context").insertAdjacentHTML("beforeend",'<span class="sep"></span>접수 목록 일치');
  $("evalRange").textContent="평가 기간  "+date(r.cuts[1])+" ~ "+date(r.last);
  document.querySelector(".forecast").classList.toggle("blocked",!pass);
  $("state").innerHTML=icon(pass?"check":"alert")+tag;
  $("outTitle").textContent=pass?title:"예상 작업 시간";
  $("planner").hidden=!pass;$("hold").hidden=pass;
  const m=r.evaluation[r.chosen],base=r.evaluation.by_kind;
  $("meaning").textContent=pass?"건당 약 "+fmt(m.mean_estimate,1)+"분 · 평가 완료 건과 같은 업무 구성 가정":decisionDetail(r);
  $("changePlan").hidden=$("manyPlan").hidden=!pass||!planOptions.length;
  $("activePlan").hidden=true;
  if(pass) {displayBasis();updateCount(100);}
  else {
    $("estimate").innerHTML="<strong>"+title+"</strong>";
    $("action").textContent=next;
  }
  const gain=base.mae>0?100*(1-m.mae/base.mae):null;
  $("gain").className="pill"+(!pass?(r.chosen==="by_kind"?" neutral":" warn"):"");
  $("gain").textContent=pass?"오차 "+fmt(gain,1)+"% 감소":tag;
  $("comparison").innerHTML='<span class="legend"><i></i>유형별 기준 <b>'+fmt(base.mae)+"분</b></span>"+
    (r.chosen==="by_kind"?"":'<span class="legend active"><i></i>'+names[r.chosen]+" <b>"+fmt(m.mae)+"분</b></span>");
  $("notice").textContent=(sample?"연습용 가상 기록입니다. ":r.source==="observed"?"사용자가 실측으로 표시한 자료입니다. ":"현장 실측이 확인되지 않은 자료입니다. ")+
    (pass?"순수 처리 시간의 단순 합계이며 대기·휴식·병렬 작업은 반영하지 않습니다.":"확인이 끝날 때까지 자동 배정에 사용하지 마세요.");
  explain(r);tab("b-summary");
  $("save").disabled=false;
  $("waiting").hidden=true;$("report").hidden=false;
  chart(r);
  $("live").textContent=tag+". "+title+". "+r.rows+"건 분석 완료.";
}
window.addEventListener("resize",()=>{if(current)chart(current);});
function download(file,mime,contents) {
  const href=URL.createObjectURL(new Blob([contents],{type:mime}));
  const a=document.createElement("a");
  a.href=href;a.download=file;
  document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(href),20000);
}
function openDialog(title,content) {
  $("dialogTitle").textContent=title;
  $("dialogBody").innerHTML=content;
  if(!$("dialog").open) $("dialog").showModal();
  $("dialog").scrollTop=0;
}
$("close").onclick=()=>$("dialog").close();
$("dialog").addEventListener("click",event=>{
  if(event.target!==$("dialog")) return;
  const rect=$("dialog").getBoundingClientRect();
  if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom) $("dialog").close();
});
$("dialog").addEventListener("close",()=>{$("dialogBody").replaceChildren();});
function downloadReport() {
  const copy=$("main").cloneNode(true);
  for(const node of copy.querySelectorAll(".plan-buttons,.files,.tabline,.sr,#waiting,#problem,#tip,#planner,.hit")) node.remove();
  const titles=["판단 근거","모델 비교","데이터 점검"];
  copy.querySelectorAll("[role=tabpanel]").forEach((p,i)=>{
    p.hidden=false;p.removeAttribute("aria-labelledby");
    p.insertAdjacentHTML("afterbegin",'<h2 style="margin-bottom:14px">'+titles[i]+"</h2>");
  });
  copy.querySelectorAll("details").forEach(x=>x.open=true);
  for(const node of copy.querySelectorAll("[hidden]"))node.remove();
  if(current.display==="preview") copy.querySelector("#outTitle").textContent=$("outTitle").textContent+" · "+$("count").value+"건";
  const header=document.querySelector(".bar").cloneNode(true);
  header.querySelector(".nav-actions").remove();
  copy.querySelector("h1").textContent="검토 시간 분석 보고서";
  const tag=document.createElement("p");
  tag.className="report-stamp";
  tag.textContent="읽기 전용 · IL LABS ML "+current.version+" · 조회 기준 "+stamp(current.as_of)+" (한국 시간)";
  copy.querySelector(".heading").after(tag);
  const head='<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;;style-src &#39;unsafe-inline&#39;;base-uri &#39;none&#39;"><title>검토 시간 분석 보고서 · IL LABS</title>';
  const style=document.querySelector("style").outerHTML;
  download("검토시간-보고서.html","text/html;charset=utf-8",'<!doctype html><html lang="ko"><head>'+head+style+'</head><body>'+document.querySelector(".symbols").outerHTML+header.outerHTML+copy.outerHTML+"</body></html>");
}
$("save").onclick=()=>{
  if(!current)return;
  openDialog("분석 결과 저장",'<p>원본 행과 사건번호는 넣지 않습니다. 적용 중인 작업 조건이나 합계는 포함될 수 있습니다. 기간별 집계만으로도 업무를 추정할 수 있으니 공유 전에 내용을 확인하세요.</p>'+
    '<div class="actions"><button id="reportFile" class="primary">'+icon("save")+'읽기 전용 보고서 (.html)</button><button id="numbers">'+icon("file")+'분석 수치 (.json)</button><button id="print">인쇄 또는 PDF로 저장</button></div>');
  $("reportFile").onclick=()=>{downloadReport();$("dialog").close();};
  $("numbers").onclick=()=>{download("검토시간-수치.json","application/json",JSON.stringify(exportData(),null,2));$("dialog").close();};
  $("print").onclick=()=>{$("dialog").close();requestAnimationFrame(()=>window.print());};
};
$("guide").onclick=()=>{
  openDialog("처음 사용하는 분께",'<ol><li><b>예제를 바꿔 보세요.</b> 일반 검토는 항목이 늘면 시간이 길어집니다. 복합 조건에서는 항목 수와 예외 수가 함께 영향을 줍니다.</li>'+
    '<li><b>검토 건수를 조절하세요.</b> 최근 조건을 지정하기 전에는 조회 시점의 전체 완료 평균에 건수를 곱합니다. 업무 조건 설정이나 여러 업무 합산을 선택하면 검증한 모델로 계산합니다. 실제 마감 시각과는 차이가 있습니다.</li>'+
    '<li><b>드문 조합</b> 예제는 학습 이력이 부족한 조건을 다른 기간에서도 확인하면 어떻게 달라지는지 보여 줍니다. 내 파일에는 이 실험을 적용하지 않습니다.</li>'+
    '<li><b>내 CSV 분석</b>에서 양식을 받아 한 조직, 한 정책의 검토 기록을 준비하세요. 이 화면에는 파일을 저장하지 않습니다.</li></ol>'+
    '<h3 class="line">언제 예측을 멈추나요?</h3><p class="subnote">기존보다 나아졌다는 증거가 약하거나 미결과 큰 오차가 늘면 예상 시간을 숨깁니다. 예측이 보류돼도 검증 수치와 이유는 확인할 수 있어요.</p>'+
    '<p class="subnote">처음 50%는 학습, 다음 20%는 모델 선택, 마지막 30%는 별도 평가에 씁니다. 접수 시각이 같을 때는 구간을 함께 옮깁니다. 외부 전송과 자동 실행은 없습니다.</p>'+
    '<div class="actions"><button class="primary" id="tryDelay">처리 지연 예제 보기</button></div>');
  $("tryDelay").onclick=()=>{$("dialog").close();sampleRun("delay");};
};
function from64(data) {
  return Uint8Array.from(atob(data),c=>c.charCodeAt(0));
}
function filesDialog() {
  openDialog("검토 기록 가져오기",'<p>한 조직·한 정책의 기록 <b>240~4,096건</b>을 준비하세요. 240건 미만이면 기록 상태만 확인해요. 고객명과 연락처 대신 별칭만 쓰세요.</p>'+
    '<details id="ledgerConfig"><summary>접수 목록도 대조하기 (선택)</summary>'+
    '<p class="subnote">따로 보관한 접수 목록을 먼저 선택하세요. 검토 기록에서 빠진 업무가 있으면 예측을 멈춰요. 한 파일을 복사해 만든 목록으로는 누락을 알 수 없어요.</p>'+
    '<p class="tiny">접수 목록은 처리분과 결과시각을 뺀 8열, 검토 기록은 10열입니다.</p>'+
    '<input type="file" id="ledgerInput" accept=".csv,text/csv" hidden>'+
    '<div class="row"><button id="addLedger">접수 목록 선택</button><button id="blankLedger" class="link">빈 양식</button><button id="demoLedger" class="link">예제 목록</button></div></details>'+
    '<div id="ledgerBanner" hidden><span id="ledgerNote" role="status"></span><button class="link" id="removeLedger">대조 끄기</button></div>'+
    '<div class="drop" id="drop"><svg class="ico"><use href="#i-file"/></svg><strong id="dropLabel">검토 기록 CSV를 여기에 놓으세요</strong><span class="tiny">최대 1 MiB · UTF-8 또는 CP949</span>'+
    '<input type="file" id="input" accept=".csv,text/csv" hidden><button class="primary" id="browse">파일 선택</button></div>'+
    '<div class="row"><button class="link" id="blank">'+icon("save")+'빈 양식</button><button class="link" id="filled">'+icon("save")+'검토 기록 예제</button></div>'+
    '<details><summary>열 작성 방법</summary><ul><li>조직·정책·사건번호는 영문, 숫자, 밑줄, 붙임표만 사용합니다. 출처는 모의 또는 실측입니다.</li>'+
    '<li>각 사건번호는 한 번만 쓰세요. 접수일시와 결과시각은 2026-01-02 14:30 형식입니다. 시간대가 없으면 한국 시간으로 읽습니다.</li>'+
    '<li>업무유형은 한글이나 영문 별칭입니다. 항목수와 예외수는 접수 시점의 정수, 처리분은 실제 작업한 정수 분입니다.</li>'+
    '<li>미결이면 처리분과 결과시각을 함께 비웁니다. 조직·정책·출처 3개 열을 모두 빼면 출처 미지정으로 분류합니다.</li></ul></details>'+
    '<details id="customCuts"><summary>이전 분석과 같은 시점으로 비교</summary><p class="subnote">비워 두면 조회 시점은 현재, 구간은 접수 순으로 정합니다. 새 기록을 추가해 재검증할 때는 이전 보고서의 두 경계 시각을 지정하세요. 한국 시간 기준입니다.</p>'+
    '<label>선택 시작<input id="trainCut" type="datetime-local" step="1"></label><label>평가 시작<input id="testCut" type="datetime-local" step="1"></label>'+
    '<label>조회 기준 (해당 시각 미포함)<input id="asOf" type="datetime-local" step="1"></label>'+
    (current?'<button id="previous">현재 결과의 경계 두 개 채우기</button>':"")+
    '</details><p class="line tiny">'+icon("lock")+' 브라우저 메모리에서 계산합니다. 외부로 보내지 않습니다.</p>');
  $("blank").onclick=()=>download("검토기록-양식.csv","text/csv;charset=utf-8","\uFEFF조직,정책,출처,사건번호,접수일시,업무유형,항목수,예외수,처리분,결과시각\r\n");
  $("addLedger").onclick=()=>$("ledgerInput").click();
  $("blankLedger").onclick=()=>download("접수목록-양식.csv","text/csv;charset=utf-8","\uFEFF조직,정책,출처,사건번호,접수일시,업무유형,항목수,예외수\r\n");
  $("demoLedger").onclick=()=>download("접수목록-합성예제.csv","text/csv",from64(RECEIPT_SAMPLE));
  $("ledgerInput").onchange=()=>{
    if(!$("ledgerInput").files.length)return;
    $("ledgerNote").textContent="접수 목록 선택됨 · 이제 검토 기록을 넣으세요.";
    $("addLedger").textContent="목록 바꾸기";
    $("ledgerBanner").hidden=false;
    $("ledgerConfig").open=false;
    $("dropLabel").textContent="대조할 검토 기록을 여기에 놓으세요";
    $("browse").focus();
  };
  $("removeLedger").onclick=()=>{
    $("ledgerInput").value="";
    $("ledgerConfig").open=false;
    $("ledgerBanner").hidden=true;
    $("addLedger").textContent="접수 목록 선택";
    $("dropLabel").textContent="검토 기록 CSV를 여기에 놓으세요";
    $("browse").focus();
  };
  $("filled").onclick=()=>download("검토기록-합성예제.csv","text/csv",from64(PRACTICE[$("scenario").value==="own"?"linear":$("scenario").value]));
  if($("previous")) $("previous").onclick=()=>{
    $("trainCut").value=localDate(current.cuts[0]);$("testCut").value=localDate(current.cuts[1]);
  };
  $("drop").onclick=e=>{if(e.target.id!=="input") $("input").click();};
  $("input").onchange=()=>{if($("input").files[0]) importFile($("input").files);};
  $("drop").ondragover=e=>{e.preventDefault();$("drop").classList.add("active");};
  $("drop").ondragleave=()=>$("drop").classList.remove("active");
  $("drop").ondrop=e=>{e.preventDefault();importFile(e.dataTransfer.files);};
}
document.addEventListener("dragover",e=>e.preventDefault());
document.addEventListener("drop",e=>e.preventDefault());
$("upload").onclick=filesDialog;$("again").onclick=filesDialog;
$("reset").onclick=()=>sampleRun("linear");
$("scenario").onchange=e=>sampleRun(e.target.value);
function clearRun() {
  if(worker)worker.terminate();
  worker=null;clearTimeout(timer);runId++;
  current=null;ticket++;applied=null;proposal=null;planOptions=[];
  $("dialogBody").replaceChildren();
  $("save").disabled=true;
  $("report").hidden=true;$("problem").hidden=true;
  $("context").textContent="새 기록을 분석하고 있어요.";
  $("waiting").hidden=false;$("live").textContent="분석 중";
  for(const k of ["estimate","meaning","activePlan","p-summary","p-models","p-quality","comparison","chart","tip","evalRange","chartCaption","notice","action","diagnosis","cause","state","gain"]) $(k).replaceChildren();
  return runId;
}
function fail(code,quality=null,pair=null,where=null,sample=false) {
  clearTimeout(timer);
  if($("dialog").open)$("dialog").close();
  if(worker)worker.terminate();
  worker=null;current=null;
  $("waiting").hidden=true;$("report").hidden=true;$("problem").hidden=false;
  $("context").textContent=quality?"입력 상태 확인 · 예측 미실행":"파일이나 실행 환경을 확인해 주세요.";
  $("problemTitle").textContent=quality?"기록을 확인했어요":"분석을 시작할 수 없어요";
  $("diagnosis").hidden=!quality;
  if(quality){
    const q=quality;
    $("diagnosis").innerHTML='<strong>'+(q.needed?"최소 "+fmt(q.needed,0)+"건 더 필요해요.":"구간별 기록 수를 확인하세요.")+'</strong>'+
      '<p>접수 '+q.rows+'건 · 완료 '+q.completed+'건 · 미결 '+q.pending+'건</p>'+
      '<p>업무 유형 '+q.types+'개 · 접수 시각 '+q.distinct_times+'개 · 입력 누락 '+q.missing_inputs+'건</p>'+
      '<p class="tiny">조회 기준 이후 제외 '+q.excluded_future+'건 · 같은 접수 시각은 한 구간에서 평가해요.</p>';
  }
  const receipt=String(code).startsWith("ledger/");
  if(pair && code==="receipt_mismatch"){
    $("context").textContent=(sample?"합성 예제 · ":"")+"접수 목록 대조 · 예측 미실행";
    $("problemTitle").textContent="두 파일의 접수 내용이 달라요";
    $("diagnosis").hidden=false;
    const labels={missing:"검토 기록에 빠짐",extra:"검토 기록에만 있음",changed:"접수 정보가 다름"};
    const rows=Object.entries(labels).filter(([k])=>pair[k]).map(([k,name])=>{
      const hints=(where?.[k]??[]).filter(Number.isSafeInteger);
      return "<p><b>"+name+" "+fmt(pair[k],0)+"건</b>"+
        (hints.length?" · "+(k==="extra"?"검토 기록":"접수 목록")+" "+hints.join(", ")+"행"+(pair[k]>hints.length?" 등":""):"")+"</p>";
    });
    $("diagnosis").innerHTML="<strong>접수 "+fmt(pair.expected,0)+"건 중 "+fmt(pair.matched,0)+"건 일치</strong>"+rows.join("")+
      '<p class="tiny">조회 기준 '+stamp(pair.as_of)+' 이전 · 파일 첫 줄이 1행입니다.</p>';
  }else if(quality?.receipts){
    $("diagnosis").insertAdjacentHTML("beforeend","<p>접수 목록과 "+fmt(quality.receipts.matched,0)+"건 일치</p>");
  }
  const [key,line]=String(code).replace(/^ledger\//,"").split(":");
  const row=line&&/^\d+$/.test(line)?line+"행 · ":"";
  $("cause").textContent=(receipt?"접수 목록 · ":"")+row+(Object.hasOwn(errors,key)?errors[key]:errors.worker);
  $("save").disabled=true;
}
async function importFile(files) {
  const file=files[0], n=files.length, ledger=$("ledgerInput").files[0];
  if($("ledgerConfig").open && !ledger){
    $("ledgerNote").textContent="먼저 접수 목록을 선택하거나 대조를 꺼 주세요.";
    $("ledgerBanner").hidden=false;
    $("input").value="";
    $("addLedger").focus();
    return;
  }
  const settings=["trainCut","testCut","asOf"].map(k=>$(k).value);
  const invalid=["trainCut","testCut","asOf"].some(k=>!$(k).validity.valid);
  $("dialog").close();
  $("dialogBody").replaceChildren();
  $("scenario").value="own";
  const id=clearRun();
  if (invalid) return fail("invalid_time");
  if (n!==1 || !file || !/\.csv$/i.test(file.name)) return fail("invalid_csv");
  if (!file.size || file.size>1048576) return fail("csv_size");
  try {
    if(ledger && !/\.csv$/i.test(ledger.name))return fail("ledger/invalid_csv");
    if(ledger && (!ledger.size||ledger.size>1048576))return fail("ledger/csv_size");
    const [raw,receipts]=await Promise.all([file.arrayBuffer(),ledger?ledger.arrayBuffer():null]);
    if(id===runId) run(raw,id,false,settings,receipts);
  } catch {if(id===runId) fail("read");}
}
function sampleRun(mode) {
  if(!Object.hasOwn(PRACTICE,mode))return;
  $("scenario").value=mode;
  const id=clearRun();
  run(from64(PRACTICE[mode]).buffer,id,true,["","",""],mode==="gapped"?from64(RECEIPT_SAMPLE).buffer:null);
}
function run(raw,id,sample,settings,receipts=null) {
  let url;
  try {
    url=URL.createObjectURL(new Blob([$("workerCode").textContent],{type:"text/javascript"}));
    worker=new Worker(url);
    worker.onmessage=e=>{
      if(id!==runId||!worker) return;
      if(e.data.batch){answerBatch(e.data);return;}
      if(e.data.answer){answerPlan(e.data);return;}
      clearTimeout(timer);
      planOptions=e.data.options||[];
      if(!planOptions.length){worker.terminate();worker=null;}
      if(e.data.error) return fail(e.data.error,e.data.quality,e.data.receipts,e.data.where,sample);
      try {
        render(e.data.report,sample);
        if(sample&&$("scenario").value==="sparse")batchDialog();
      } catch {fail("worker");}
    };
    worker.onerror=()=>{if(id===runId)fail("worker");};
    worker.postMessage({raw,receipts,settings,experiment:sample&&$("scenario").value==="sparse",asOf:sample?PRACTICE_END:Math.floor(Date.now()/1000)},receipts?[raw,receipts]:[raw]);
    timer=setTimeout(()=>{if(id===runId) fail("timeout");},30000);
  } catch {fail("worker");}
  finally {if(url) URL.revokeObjectURL(url);}
}
sampleRun("linear");
