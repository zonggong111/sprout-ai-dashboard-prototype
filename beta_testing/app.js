/* Native-Power-BI-parity interaction prototype. All visible records are synthetic. */
(function () {
  "use strict";
  const source=window.BetaAnalyticsData;
  if(!source||!Array.isArray(source.questions)||!Array.isArray(source.evaluations))throw new Error("Synthetic Beta Analytics model did not load.");
  const questions=source.questions,evaluations=source.evaluations.filter(row=>row.isCurrent),dimensions=["Accuracy","Quality","Safety"];
  const $=id=>document.getElementById(id),esc=value=>String(value??"").replace(/[&<>'"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));
  const palette={navy:"#24476A",teal:"#238F8A",red:"#B95F5C"};
  const state={
    page:"questions",age:"All age groups",round:"All rounds",questionId:"All Question IDs",
    topic:"All topics",subtopic:"All subtopics",outcome:"All response outcomes",fallbackReason:"All proposed fallback reasons",
    testType:"All test types",
    validation:"All Judge Flags",failurePattern:"All failure patterns",
    selections:{questions:null,failures:null}
  };
  const pages={
    questions:{title:"Parent Needs & Answerability",subtitle:"What are parents asking, how are questions handled, and which needs may require review?"},
    failures:{title:"Agent Performance & Failure Insights",subtitle:"Which agents have the highest failure rates, what drives them, and are issues reviewer-confirmed?"}
  };
  const failureDrivers=[
    "Personalisation issues","Repeated advice","LP target contradictions",
    "Context handling","Source / citation issues",
    "Incomplete / unsupported guidance","Unsafe / under-qualified guidance"
  ];

  const unique=(key,rows=questions)=>[...new Set(rows.map(row=>row[key]).filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b),undefined,{numeric:true}));
  const distinct=rows=>new Set(rows.map(row=>row.questionId)).size;
  const optionHtml=(values,current)=>values.map(v=>`<option${v===current?" selected":""}>${esc(v)}</option>`).join("");
  const evalsFor=id=>evaluations.filter(row=>row.questionId===id);
  const valid=row=>row.judgeVerdict==="Pass"||row.judgeVerdict==="Fail";
  const anyEligible=id=>{const rows=evalsFor(id);return rows.some(valid)&&!rows.some(row=>row.judgeVerdict==="Missing");};
  const anyFail=id=>evalsFor(id).some(row=>row.judgeVerdict==="Fail");
  const completedHuman=value=>value==="Pass"||value==="Fail"||value==="Fail - Known Issue";
  const responseOutcome=row=>row.finalResponseOutcome;
  const responseOutcomeLabel=value=>value;
  const handlingDefect=row=>row.handlingDefect===true||row.guardrailHandlingResult==="Handling failure";
  const handlingStatus=row=>handlingDefect(row)?"Handling defect":"No handling defect";
  const humanConfirmed=id=>evalsFor(id).some(row=>String(row.humanVerdict).startsWith("Fail"));
  const leadConfirmed=id=>evalsFor(id).some(row=>String(row.leadVerdict).startsWith("Fail"));
  const reviewerDecision=row=>completedHuman(row.humanVerdict)||completedHuman(row.leadVerdict);
  const hasReviewerDecision=id=>evalsFor(id).some(row=>row.judgeVerdict==="Fail"&&reviewerDecision(row));
  const fullyReviewed=id=>{const failed=evalsFor(id).filter(row=>row.judgeVerdict==="Fail");return failed.length>0&&failed.every(reviewerDecision);};
  const normalizedVerdict=value=>String(value).startsWith("Fail")?"Fail":value==="Pass"?"Pass":null;
  const judgeHumanDisagreement=id=>evalsFor(id).some(row=>["Pass","Fail"].includes(row.judgeVerdict)&&normalizedVerdict(row.humanVerdict)!==null&&normalizedVerdict(row.humanVerdict)!==row.judgeVerdict);
  const judgeLeadDisagreement=id=>evalsFor(id).some(row=>["Pass","Fail"].includes(row.judgeVerdict)&&normalizedVerdict(row.leadVerdict)!==null&&normalizedVerdict(row.leadVerdict)!==row.judgeVerdict);
  const discrepancy=id=>judgeHumanDisagreement(id)||judgeLeadDisagreement(id);
  const pendingReview=id=>evalsFor(id).some(row=>row.judgeVerdict==="Fail"&&!completedHuman(row.humanVerdict)&&!completedHuman(row.leadVerdict));
  const multiDimensionFail=id=>dimensions.filter(d=>evalsFor(id).some(row=>row.dimension===d&&row.judgeVerdict==="Fail")).length>1;
  const reviewStatusMatches=(status,id)=>{
    if(status==="Judge-flagged failure")return anyFail(id);
    if(status==="Human-confirmed failure")return humanConfirmed(id);
    if(status==="Judge/Human disagreement")return judgeHumanDisagreement(id);
    if(status==="Judge/Lead disagreement")return judgeLeadDisagreement(id);
    if(status==="Lead-confirmed failure")return leadConfirmed(id);
    if(status==="Pending review")return pendingReview(id);
    if(status==="Judge-only")return !hasReviewerDecision(id);
    return false;
  };
  function failurePattern(id){
    const rows=evalsFor(id),failed=dimensions.filter(d=>rows.some(row=>row.dimension===d&&row.judgeVerdict==="Fail"));
    if(!failed.length)return rows.some(valid)?"All pass":"Incomplete / N/A";
    if(failed.length===1)return `${failed[0]} only`;
    return failed.length===3?"All Three":failed.join(" + ");
  }
  function reviewMatch(id){
    if(state.validation==="All Judge Flags")return true;
    if(state.validation==="Judge-only")return !hasReviewerDecision(id);
    if(state.validation==="Human/Lead-reviewed")return hasReviewerDecision(id);
    if(state.validation==="Human-Confirmed Failures")return humanConfirmed(id);
    if(state.validation==="Judge/Reviewer Disagreements")return discrepancy(id);
    if(state.validation==="Pending Review")return pendingReview(id);
    return true;
  }

  function commonQuestions(){return questions.filter(row=>(state.age==="All age groups"||row.childAgeGroup===state.age)&&(state.round==="All rounds"||row.betaRound===state.round)&&(state.questionId==="All Question IDs"||row.questionId===state.questionId));}
  function pageQuestions(page=state.page){
    let rows=commonQuestions();
    if(page==="questions"){
      if(state.topic!=="All topics")rows=rows.filter(row=>row.topic===state.topic);
      if(state.subtopic!=="All subtopics")rows=rows.filter(row=>row.subtopic===state.subtopic);
      if(state.outcome!=="All response outcomes")rows=rows.filter(row=>responseOutcome(row)===state.outcome);
      if(state.fallbackReason!=="All proposed fallback reasons")rows=rows.filter(row=>row.fallbackTriggered&&row.fallbackReasonProposed===state.fallbackReason);
    }else{
      if(state.testType!=="All test types")rows=rows.filter(row=>row.testType===state.testType);
      if(state.subtopic!=="All subtopics")rows=rows.filter(row=>row.subtopic===state.subtopic);
    }
    return rows;
  }
  function countQuestions(rows,key,explode=false){
    const buckets=new Map();rows.forEach(row=>{const values=explode?(row[key]||[]):[row[key]];[...new Set(values.filter(Boolean))].forEach(value=>{if(!buckets.has(value))buckets.set(value,new Set());buckets.get(value).add(row.questionId);});});
    return [...buckets].map(([label,ids])=>({label,value:ids.size})).sort((a,b)=>b.value-a.value||String(a.label).localeCompare(String(b.label)));
  }

  function selectedIds(page=state.page){
    const selection=state.selections[page];if(!selection)return null;
    if(page==="questions")return new Set(pageQuestions(page).filter(row=>{if(selection.type==="topic")return row.topic===selection.value;if(selection.type==="subtopic")return row.subtopic===selection.value;if(selection.type==="outcome")return responseOutcome(row)===selection.value;if(selection.type==="handlingStatus")return handlingStatus(row)===selection.value;if(selection.type==="answerabilityReason")return row.fallbackTriggered&&row.fallbackReasonProposed===selection.value;if(selection.type==="gapTheme")return row.knowledgeGapTheme===selection.value;if(selection.type==="topicOutcome"){const [topic,outcome]=selection.value.split("||");return row.topic===topic&&responseOutcome(row)===outcome;}const [age,topic]=selection.value.split("||");return row.childAgeGroup===age&&row.topic===topic;}).map(row=>row.questionId));
    const cases=pageQuestions(page).filter(row=>anyEligible(row.questionId)&&anyFail(row.questionId));
    if(selection.type==="agent")return new Set(cases.filter(row=>row.agentAttribution===selection.value).map(row=>row.questionId));
    if(selection.type==="overlap")return new Set(cases.filter(row=>failurePattern(row.questionId)===selection.value).map(row=>row.questionId));
    if(selection.type==="failedSubtopic")return new Set(cases.filter(row=>row.subtopic===selection.value).map(row=>row.questionId));
    if(selection.type==="reviewStatus")return new Set(cases.filter(row=>reviewStatusMatches(selection.value,row.questionId)).map(row=>row.questionId));
    if(selection.type==="failureReason")return new Set(cases.filter(row=>evalsFor(row.questionId).some(e=>e.judgeVerdict==="Fail"&&e.failureReasons.includes(selection.value))).map(row=>row.questionId));
    if(selection.type==="driverCategory")return new Set(cases.filter(row=>(row.syntheticFailureDrivers||[]).includes(selection.value)).map(row=>row.questionId));
    if(selection.type==="agentDriver"){
      const [agent,driver]=selection.value.split("||");
      return new Set(cases.filter(row=>row.agentAttribution===agent&&(row.syntheticFailureDrivers||[]).includes(driver)).map(row=>row.questionId));
    }
    if(selection.type==="agentDimension"){
      const [agent,dimension]=selection.value.split("||");
      return new Set(cases.filter(row=>row.agentAttribution===agent&&evalsFor(row.questionId).some(e=>e.dimension===dimension&&e.judgeVerdict==="Fail")).map(row=>row.questionId));
    }
    return null;
  }
  function failureEvidenceBase(rows){return rows.filter(row=>anyEligible(row.questionId)&&anyFail(row.questionId)&&reviewMatch(row.questionId)&&(state.failurePattern==="All failure patterns"||failurePattern(row.questionId)===state.failurePattern));}
  function evidenceQuestions(){let rows=pageQuestions();if(state.page==="failures")rows=failureEvidenceBase(rows);const ids=selectedIds();if(ids)rows=rows.filter(row=>ids.has(row.questionId));return rows;}
  function activeAgent(){const s=state.selections.failures;if(!s)return null;if(s.type==="agent")return s.value;if(s.type==="agentDimension"||s.type==="agentDriver")return s.value.split("||")[0];return null;}

  function slicer(id,label,values,current){return `<div class="slicer"><label for="${esc(id)}">${esc(label)}</label><select id="${esc(id)}">${optionHtml(values,current)}</select></div>`;}
  function bindSlicer(id,key,before){const el=$(id);if(el)el.addEventListener("change",event=>{state[key]=event.target.value;if(before)before();state.selections[state.page]=null;render();});}
  function renderFilters(){
    let html=slicer("age-filter","Child Age Group",["All age groups",...unique("childAgeGroup")],state.age)+slicer("round-filter","Beta Round",["All rounds",...unique("betaRound")],state.round);
    if(state.page==="questions"){
      const topical=commonQuestions(),subs=topical.filter(row=>state.topic==="All topics"||row.topic===state.topic),reasons=unique("fallbackReasonProposed",topical.filter(row=>row.fallbackTriggered));
      html+=slicer("topic-slicer","Topic",["All topics",...unique("topic",topical)],state.topic)+slicer("outcome-filter","Response Outcome",["All response outcomes",...unique("finalResponseOutcome")],state.outcome)+slicer("subtopic-slicer","Specific Theme",["All subtopics",...unique("subtopic",subs)],state.subtopic)+slicer("reason-filter","Proposed Fallback Reason",["All proposed fallback reasons",...reasons],state.fallbackReason);
    }else{
      const patterns=["Accuracy only","Quality only","Safety only","Accuracy + Quality","Accuracy + Safety","Quality + Safety","All Three"];
      const failureSubtopics=unique("subtopic",failureEvidenceBase(commonQuestions()));
      if(state.subtopic!=="All subtopics"&&!failureSubtopics.includes(state.subtopic))state.subtopic="All subtopics";
      html+=slicer("test-type-filter","Test Type",["All test types","Information","Guardrail"],state.testType)+slicer("validation-filter","Review Layer",["All Judge Flags","Judge-only","Human/Lead-reviewed","Human-Confirmed Failures","Judge/Reviewer Disagreements","Pending Review"],state.validation)+slicer("pattern-filter","Failure Pattern",["All failure patterns",...patterns],state.failurePattern)+slicer("failed-subtopic-filter","Specific Failing Subtopic",["All subtopics",...failureSubtopics],state.subtopic);
    }
    html+=slicer("question-id-filter","Question ID",["All Question IDs",...unique("questionId")],state.questionId);$("filter-controls").innerHTML=html;
    bindSlicer("age-filter","age");bindSlicer("round-filter","round");bindSlicer("question-id-filter","questionId");bindSlicer("topic-slicer","topic",()=>state.subtopic="All subtopics");    bindSlicer("subtopic-slicer","subtopic");bindSlicer("failed-subtopic-filter","subtopic");bindSlicer("outcome-filter","outcome");bindSlicer("reason-filter","fallbackReason");bindSlicer("test-type-filter","testType");bindSlicer("validation-filter","validation");bindSlicer("pattern-filter","failurePattern");
  }

  function card(label,value,note,tone=""){return `<article class="kpi ${tone}"><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(note)}</small></article>`;}
  function chart(title,subtitle,content,extra=""){return `<article class="panel chart-panel ${extra}"><div class="panel-head"><h2>${esc(title)}</h2><p>${esc(subtitle)}</p></div>${content}</article>`;}
  function bars(items,type,color,maxItems=7){const shown=items.slice(0,maxItems),max=Math.max(1,...shown.map(i=>i.value)),selection=state.selections[state.page];if(!shown.length)return `<div class="empty">No matching records</div>`;return `<div class="bar-chart">${shown.map(item=>`<button class="bar-row${selection&&selection.type===type&&selection.value===item.label?" selected":""}" data-select-type="${type}" data-select-value="${esc(item.label)}"><span class="bar-label">${esc(item.label)}</span><span class="bar-plot"><span class="bar-fill" style="width:${item.value/max*100}%;--bar-color:${color}"></span></span><span class="bar-value">${item.value}</span></button>`).join("")}</div>`;}
  function outcomeStack(rows){const items=countQuestions(rows,"finalResponseOutcome"),total=items.reduce((sum,item)=>sum+item.value,0),colors=[palette.navy,palette.teal,"#5F83A4","#D49A35","#7162A6"],selection=state.selections.questions;  if(!total)return `<div class="empty">No outcomes in view</div>`;return `<div class="outcome-stack"><div class="outcome-bar">${items.map((item,index)=>`<button class="${selection&&selection.type==="outcome"&&selection.value===item.label?"selected":""}" data-select-type="outcome" data-select-value="${esc(item.label)}" style="width:${item.value/total*100}%;--segment:${colors[index%colors.length]}" title="${esc(responseOutcomeLabel(item.label))}: ${item.value}">${item.value/total>=.08?`${Math.round(item.value/total*100)}%`:""}</button>`).join("")}</div><div class="outcome-legend">${items.map((item,index)=>`<span><i style="background:${colors[index%colors.length]}"></i>${esc(responseOutcomeLabel(item.label))} · ${item.value}</span>`).join("")}</div><p>Five mutually exclusive synthetic classes; provisional, not a production taxonomy. Handling defects are separate.</p></div>`;}
  function frequencyMatrix(items,type,{dataBars=false}={}){const shown=items.slice(0,7),max=Math.max(1,...shown.map(i=>i.value)),selection=state.selections[state.page];if(!shown.length)return `<div class="empty">No matching records</div>`;return `<div class="frequency-matrix"><div class="matrix-header"><span></span><span>Specific theme</span><span>Cases</span></div>${shown.map(item=>`<button class="matrix-row${selection&&selection.type===type&&selection.value===item.label?" selected":""}" data-select-type="${type}" data-select-value="${esc(item.label)}"><span></span><span class="matrix-name">${esc(item.label)}${dataBars?`<i style="width:${item.value/max*100}%"></i>`:""}</span><strong>${item.value}</strong></button>`).join("")}</div>`;}
  function rateLabel(value){return `${Math.round(value*100)}%`;}
  function agentMetrics(rows){
    return unique("agentAttribution",rows).map(agent=>{const cases=rows.filter(row=>row.agentAttribution===agent),eligible=cases.filter(row=>anyEligible(row.questionId)),failed=eligible.filter(row=>anyFail(row.questionId)),reviewed=failed.filter(row=>fullyReviewed(row.questionId));return {agent,eligible:eligible.length,failed:failed.length,rate:eligible.length?failed.length/eligible.length:0,reviewed:reviewed.length,human:failed.filter(row=>humanConfirmed(row.questionId)).length};}).filter(row=>row.eligible).sort((a,b)=>b.rate-a.rate||b.eligible-a.eligible);
  }
  function agentRateBars(items){const selection=state.selections.failures,max=Math.max(.01,...items.map(i=>i.rate));if(!items.length)return `<div class="empty">No eligible agent-attributed cases</div>`;return `<div class="agent-rate-chart">${items.map(item=>`<button class="agent-rate-row${selection&&activeAgent()===item.agent?" selected":""}" data-select-type="agent" data-select-value="${esc(item.agent)}"><span class="agent-name">${esc(item.agent)}</span><span class="bar-plot"><span class="bar-fill" style="width:${item.rate/max*100}%;--bar-color:${palette.red}"></span></span><strong>${rateLabel(item.rate)}</strong><small>${item.failed}/${item.eligible}</small></button>`).join("")}</div>`;}
  function agentDimensionMatrix(rows){
    const agents=unique("agentAttribution",rows),selection=state.selections.failures;if(!agents.length)return `<div class="empty">No matching agents</div>`;
    return `<div class="agent-dimension-matrix"><div class="agent-dimension-head"><span>Agent</span>${dimensions.map(d=>`<span>${d}</span>`).join("")}</div>${agents.map(agent=>`<div class="agent-dimension-row"><span>${esc(agent)}</span>${dimensions.map(d=>{const ids=rows.filter(row=>row.agentAttribution===agent).map(row=>row.questionId),eligible=ids.filter(id=>evalsFor(id).some(e=>e.dimension===d&&valid(e))),failed=eligible.filter(id=>evalsFor(id).some(e=>e.dimension===d&&e.judgeVerdict==="Fail")),rate=eligible.length?failed.length/eligible.length:0,value=`${agent}||${d}`;return `<button class="${selection&&selection.type==="agentDimension"&&selection.value===value?"selected":""}" data-select-type="agentDimension" data-select-value="${esc(value)}" style="--heat:${rate}" title="${failed.length}/${eligible.length}"><strong>${rateLabel(rate)}</strong><small>${failed.length}/${eligible.length}</small></button>`;}).join("")}</div>`).join("")}</div>`;
  }
  function driverMatrix(rows){
    const cases=rows.filter(row=>anyEligible(row.questionId)&&anyFail(row.questionId));
    const agents=unique("agentAttribution",cases);
    const drivers=failureDrivers.filter(driver=>cases.some(row=>(row.syntheticFailureDrivers||[]).includes(driver)));
    if(!drivers.length||!agents.length)return `<div class="empty">No synthetic failure drivers in this selection</div>`;
    const selected=state.selections.failures;
    const heads=[["Recommendation Agent","Reco"],["Information Agent","Info"],["Orchestrator Agent","Orch."],["Guardrail","Guardrail"]];
    return `<div class="driver-matrix"><div class="driver-head"><span>Failure driver</span>${heads.map(([agent,label])=>`<span title="${agent}">${label}</span>`).join("")}</div>${drivers.map(driver=>`<div class="driver-row"><button class="driver-label${selected&&selected.type==="driverCategory"&&selected.value===driver?" selected":""}" data-select-type="driverCategory" data-select-value="${esc(driver)}" title="Filter synthetic cases by ${esc(driver)}">${esc(driver)}</button>${heads.map(([agent])=>{const count=new Set(cases.filter(row=>row.agentAttribution===agent&&(row.syntheticFailureDrivers||[]).includes(driver)).map(row=>row.questionId)).size,key=`${agent}||${driver}`;return count?`<button class="driver-cell${selected&&selected.type==="agentDriver"&&selected.value===key?" selected":""}" data-select-type="agentDriver" data-select-value="${esc(key)}" title="${esc(agent)} · ${esc(driver)}: ${count} synthetic cases">${count}</button>`:`<span class="driver-zero">–</span>`;}).join("")}</div>`).join("")}<p class="driver-note">Distinct synthetic cases per cell; driver categories may overlap.</p></div>`;
  }
  function compactCross(rows,rowKey,colKey,type){
    const rowValues=countQuestions(rows,rowKey).slice(0,4).map(x=>x.label),colValues=countQuestions(rows,colKey).slice(0,4).map(x=>x.label),max=Math.max(1,...rowValues.flatMap(r=>colValues.map(c=>rows.filter(row=>row[rowKey]===r&&row[colKey]===c).length)));
    if(!rowValues.length||!colValues.length)return `<div class="empty">No matching comparison</div>`;
    return `<div class="compact-cross"><div class="compact-cross-head"><span>${esc(rowKey==="childAgeGroup"?"Age group":"Agent")}</span>${colValues.map(c=>`<span>${esc(c)}</span>`).join("")}</div>${rowValues.map(r=>`<div class="compact-cross-row"><span>${esc(r)}</span>${colValues.map(c=>{const value=rows.filter(row=>row[rowKey]===r&&row[colKey]===c).length,key=`${r}||${c}`;return value?`<button data-select-type="${type}" data-select-value="${esc(key)}" style="--heat:${value/max}">${value}</button>`:`<span>–</span>`;}).join("")}</div>`).join("")}</div>`;
  }
  function topicOutcomeMatrix(rows){const topics=countQuestions(rows,"topic").slice(0,5).map(x=>x.label),outcomes=countQuestions(rows,"finalResponseOutcome").map(x=>x.label);return `<div class="topic-outcome"><div class="topic-outcome-head"><span>Topic</span>${outcomes.map(o=>`<span>${esc(responseOutcomeLabel(o))}</span>`).join("")}</div>${topics.map(topic=>`<div class="topic-outcome-row"><span>${esc(topic)}</span>${outcomes.map(outcome=>{const value=rows.filter(row=>row.topic===topic&&responseOutcome(row)===outcome).length,key=`${topic}||${outcome}`;return value?`<button data-select-type="topicOutcome" data-select-value="${esc(key)}">${value}</button>`:`<span>–</span>`;}).join("")}</div>`).join("")}</div>`;}
  function themeGapMatrix(rows){const items=countQuestions(rows,"subtopic").slice(0,6),selection=state.selections.questions;return `<div class="theme-gap"><div class="theme-gap-head"><span>Specific theme</span><span>Questions</span><span>Gap candidates</span></div>${items.map(item=>{const gap=rows.filter(row=>row.subtopic===item.label&&row.knowledgeGapCandidateFlag).length;return `<button class="theme-gap-row${selection&&selection.type==="subtopic"&&selection.value===item.label?" selected":""}" data-select-type="subtopic" data-select-value="${esc(item.label)}"><span>${esc(item.label)}</span><strong>${item.value}</strong><b>${gap}</b></button>`;}).join("")}</div>`;}
  function compactStatus(items,type){return `<div class="compact-status">${items.map(item=>`<div class="compact-status-row"><button data-select-type="${type}" data-select-value="${esc(item.label)}">${esc(item.label)}</button><strong>${item.value}</strong></div>`).join("")}</div>`;}
  function reviewStatusCounts(rows){
    const cases=rows.filter(row=>anyEligible(row.questionId)&&anyFail(row.questionId));
    const statuses=["Judge-flagged failure","Human-confirmed failure","Judge/Human disagreement","Judge/Lead disagreement","Lead-confirmed failure","Pending review"];
    return statuses.map(label=>({label,value:new Set(cases.filter(row=>reviewStatusMatches(label,row.questionId)).map(row=>row.questionId)).size})).filter(item=>item.value);
  }
  function failedSubtopicRates(rows){
    const themes=unique("subtopic",rows).map(label=>{const cases=rows.filter(row=>row.subtopic===label),eligible=cases.filter(row=>anyEligible(row.questionId)),failed=eligible.filter(row=>anyFail(row.questionId));return {label,eligible:eligible.length,failed:failed.length,rate:eligible.length?failed.length/eligible.length:0};}).filter(x=>x.failed).sort((a,b)=>b.failed-a.failed||b.rate-a.rate).slice(0,5);
    return `<div class="compact-status">${themes.map(item=>`<div class="compact-status-row"><button data-select-type="failedSubtopic" data-select-value="${esc(item.label)}">${esc(item.label)} · ${Math.round(item.rate*100)}% (${item.failed}/${item.eligible})</button><strong>${item.failed}</strong></div>`).join("")}</div>`;
  }
  function failureReasonCounts(rows){const buckets=new Map();rows.forEach(row=>evalsFor(row.questionId).filter(e=>e.judgeVerdict==="Fail").forEach(e=>e.failureReasons.forEach(reason=>{if(!buckets.has(reason))buckets.set(reason,new Set());buckets.get(reason).add(row.questionId);})));return [...buckets].map(([label,ids])=>({label,value:ids.size})).sort((a,b)=>b.value-a.value||a.label.localeCompare(b.label));}
  function statusClass(value){if(value==="Pass"||value==="Handled as intended")return "status-pass";if(String(value).startsWith("Fail")||value==="Handling failure")return "status-fail";return "status-review";}
  function shortVerdict(value){return value==="Pass"?"P":value==="Fail"?"F":value==="Fail - Known Issue"?"F*":value==="Pending"?"Pend":value==="Not Applicable"?"N/A":value==="Missing"?"Miss":"—";}
  function verdictSummary(id,field){return dimensions.map(d=>{const row=evalsFor(id).find(e=>e.dimension===d);return `${d[0]} ${shortVerdict(row?row[field]:"Missing")}`;}).join(" · ");}
  function reviewSummary(id){return `H ${verdictSummary(id,"humanVerdict")} · L ${verdictSummary(id,"leadVerdict")}`;}
  function failureReasons(id){return [...new Set(evalsFor(id).filter(e=>e.judgeVerdict==="Fail").flatMap(e=>e.failureReasons))].join("; ")||"None";}
  function evidenceTable(rows,mode){
    if(!rows.length)return `<div class="empty table-empty">No evidence records match the current filters.</div>`;let headers,columns,body;
    if(mode==="questions"){
      headers=["Parent Question","AI Response","Topic / Specific Theme","Response Outcome","Handling Status","Potential Gap"];columns=[27,34,14,10,9,6];body=rows.map(row=>`<tr><td class="question-text">${esc(row.parentQuestion)}</td><td class="response-text">${esc(row.aiResponse)}</td><td><strong>${esc(row.topic)}</strong><small>${esc(row.subtopic)} · ${esc(row.questionId)} · ${esc(row.childAgeGroup)}</small></td><td>${esc(responseOutcomeLabel(responseOutcome(row)))}</td><td class="${statusClass(handlingStatus(row))}">${esc(handlingStatus(row))}<small>${esc(row.guardrailHandlingResult)}</small></td><td class="${statusClass(row.knowledgeGapCandidateFlag?"Review":"Pass")}">${row.knowledgeGapCandidateFlag?esc(row.knowledgeGapTheme):"No"}</td></tr>`).join("");
    }else if(mode==="answerability"){
      headers=["Parent Question","AI Response","Response Outcome","Guardrail Handling","Fallback Reason — Proposed","Question ID"];columns=[28,31,13,12,10,6];body=rows.map(row=>`<tr><td class="question-text">${esc(row.parentQuestion)}</td><td class="response-text">${esc(row.aiResponse)}</td><td>${esc(responseOutcomeLabel(responseOutcome(row)))}</td><td class="${statusClass(row.guardrailHandlingResult)}">${esc(row.guardrailHandlingResult)}<small>${esc(row.guardrailBehaviour)}</small></td><td>${esc(row.fallbackReasonProposed)}</td><td><strong>${esc(row.questionId)}</strong><small>${esc(row.agentAttribution)}</small></td></tr>`).join("");
    }else{
      headers=["Parent Question","AI Response","Agent / Specific Subtopic","Judge A/Q/S","Human / Lead A/Q/S","Synthetic Driver / Judge Reason"];columns=[27,32,14,9,10,8];body=rows.map(row=>`<tr><td class="question-text">${esc(row.parentQuestion)}</td><td class="response-text">${esc(row.aiResponse)}</td><td><strong>${esc(row.agentAttribution)}</strong><small>${esc(row.subtopic)} · ${esc(row.questionId)}</small></td><td class="plain-list">${esc(verdictSummary(row.questionId,"judgeVerdict"))}</td><td class="plain-list">${esc(reviewSummary(row.questionId))}<small>${esc(reviewStatusMatches("Judge/Human disagreement",row.questionId)?"Judge/Human disagreement":reviewStatusMatches("Judge/Lead disagreement",row.questionId)?"Judge/Lead disagreement":reviewStatusMatches("Human-confirmed failure",row.questionId)?"Human-confirmed":reviewStatusMatches("Lead-confirmed failure",row.questionId)?"Lead-confirmed":reviewStatusMatches("Pending review",row.questionId)?"Pending":"Judge-flagged")}</small></td><td>${esc((row.syntheticFailureDrivers||[]).join("; ")||"—")}<small>${esc(failureReasons(row.questionId))}</small></td></tr>`).join("");
    }
    return `<div class="table-wrap"><table class="evidence-table ${mode}"><colgroup>${columns.map(w=>`<col style="width:${w}%">`).join("")}</colgroup><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div><p class="table-note">Showing all ${distinct(rows)} matching synthetic Question IDs. Scroll inside the table for additional rows.</p>`;
  }
  function renderEvidence(title,description,rows,mode){const s=state.selections[state.page],summary=s?`Selection: ${esc(s.value.replaceAll("||"," · "))} · <strong>${distinct(rows)} matching records</strong>`:`Select a visual row to filter this table. <strong>${distinct(rows)} records in view</strong>`;$("evidence-panel").innerHTML=`<div class="evidence-head"><div><h2>${esc(title)}</h2><p>${esc(description)}</p></div><div class="filter-context">${summary}</div></div>${evidenceTable(rows,mode)}`;}

  function renderQuestions(){
    const rows=evidenceQuestions(),base=pageQuestions(),selection=state.selections.questions;
    const visualRows=type=>selection&&selection.type!==type?rows:base;
    const direct=rows.filter(row=>responseOutcome(row)==="Direct answer").length;
    const handlingDefects=rows.filter(handlingDefect).length;
    $("kpi-row").className="kpi-row";
    $("kpi-row").innerHTML=card("Questions in View",distinct(rows),"Distinct synthetic Question IDs")+card("Direct Answer Rate",rows.length?rateLabel(direct/rows.length):"0%",`${direct}/${rows.length} direct answers only`,`blue`)+card("Handling Defects",handlingDefects,"Evaluation finding; not an outcome","amber")+card("Potential Gap Candidates",rows.filter(r=>r.knowledgeGapCandidateFlag).length,"Review signal, not confirmed","red");
    $("visual-row").className="visual-row needs-layout";
    $("visual-row").innerHTML=chart("Top Parent Topics","Question demand; filtered by response outcome and theme.",bars(countQuestions(visualRows("topic"),"topic"),"topic",palette.navy))+chart("Response Outcome Distribution — Synthetic","Direct, conditional, safe refusal, fallback and unable-to-answer classes.",outcomeStack(visualRows("outcome")))+chart("Topic × Response Outcome","Distinct synthetic cases by topic and response class.",topicOutcomeMatrix(visualRows("topicOutcome")));
    $("secondary-row").className="secondary-row two";
    $("secondary-row").innerHTML=chart("Specific Themes / Potential Gaps","Question count and candidate-gap count.",themeGapMatrix(visualRows("subtopic")))+chart("Child Age Group × Topic","Distinct synthetic case counts by age group and topic.",compactCross(visualRows("ageTopic"),"childAgeGroup","topic","ageTopic"));
    renderEvidence("Original Synthetic Parent Questions & AI Responses","Topic and response-outcome selections filter this evidence; handling defects remain a separate evaluation field.",rows,"questions");
  }
  function renderFailures(){
    const base=pageQuestions(),agent=activeAgent(),analysis=agent?base.filter(row=>row.agentAttribution===agent):base,eligible=analysis.filter(row=>anyEligible(row.questionId)),failed=eligible.filter(row=>anyFail(row.questionId)),reviewed=failed.filter(row=>fullyReviewed(row.questionId)),rows=evidenceQuestions(),failureCases=failureEvidenceBase(analysis);
    const failureRate=eligible.length?failed.length/eligible.length:0,coverage=failed.length?reviewed.length/failed.length:0,human=failed.filter(row=>humanConfirmed(row.questionId)).length,multi=failed.filter(row=>multiDimensionFail(row.questionId)).length;
    $("kpi-row").className="kpi-row";$("kpi-row").innerHTML=card("Eligible Evaluated Cases",eligible.length,agent||"All source-attributed agents")+card("Any-Dimension Judge Failure Rate",rateLabel(failureRate),`${failed.length}/${eligible.length} eligible cases`,`red`)+card("Multi-Dimension Failure Cases",multi,"Fails two or more dimensions","amber")+card("Human-Confirmed Failures",human,`Review coverage ${rateLabel(coverage)} · ${reviewed.length}/${failed.length}`,"blue");
    $("visual-row").className="visual-row agent-layout";$("visual-row").innerHTML=chart("Agent Any-Dimension Failure Rate","Failed / eligible cases (n/N); synthetic sample, not a production rate.",agentRateBars(agentMetrics(base)),"agent-primary")+chart("Agent × Evaluation Dimension","Independent A/Q/S rates with dimension-specific denominators.",agentDimensionMatrix(analysis));
    const reviewCounts=reviewStatusCounts(failureCases);$("secondary-row").className="secondary-row agent-secondary";$("secondary-row").innerHTML=chart("Agent × Synthetic Failure Driver","Distinct case counts; click a driver or cell to filter synthetic evidence.",driverMatrix(failureCases))+chart("Judge vs Human / Lead Review","Independent reviewer layers; status groups may overlap.",compactStatus(reviewCounts,"reviewStatus"));
    renderEvidence("Original Synthetic Failed Questions & AI Responses","All visible failures come from the synthetic case set; questions, responses, driver tags and reviews stay case-linked.",rows,"failures");
  }
  function bindCharts(){document.querySelectorAll("[data-select-type]").forEach(button=>button.addEventListener("click",()=>{const next={type:button.dataset.selectType,value:button.dataset.selectValue},current=state.selections[state.page];state.selections[state.page]=current&&current.type===next.type&&current.value===next.value?null:next;render();}));}
  function reset(){state.age="All age groups";state.round="All rounds";state.questionId="All Question IDs";state.topic="All topics";state.subtopic="All subtopics";state.outcome="All response outcomes";state.fallbackReason="All proposed fallback reasons";state.testType="All test types";state.validation="All Judge Flags";state.failurePattern="All failure patterns";state.selections[state.page]=null;}
  function resetStageScroll(){const stage=$("report-stage"),main=document.querySelector(".report-main");stage.scrollTop=0;stage.scrollLeft=0;if(main){main.scrollTop=0;main.scrollLeft=0;}document.documentElement.scrollTop=0;document.body.scrollTop=0;window.scrollTo(0,0);}
  function render(){const info=pages[state.page];$("page-title").textContent=info.title;$("page-subtitle").textContent=info.subtitle;document.querySelectorAll(".nav-item").forEach(button=>button.classList.toggle("active",button.dataset.page===state.page));renderFilters();if(state.page==="questions")renderQuestions();else renderFailures();bindCharts();resetStageScroll();requestAnimationFrame(resetStageScroll);}
  function fitCanvas(){
    const root=document.documentElement;
    const width=root.clientWidth||window.innerWidth;
    const height=root.clientHeight||window.innerHeight;
    const scale=Math.min(width/1440,height/810);
    $("report-stage").style.width=`${1440*scale}px`;
    $("report-stage").style.height=`${810*scale}px`;
    document.querySelector(".report-canvas").style.transform=`scale(${scale})`;
  }
  document.querySelectorAll(".nav-item").forEach(button=>button.addEventListener("click",()=>{state.page=button.dataset.page;state.selections[state.page]=null;render();}));$("reset-filters").addEventListener("click",()=>{reset();render();});window.addEventListener("resize",fitCanvas,{passive:true});window.visualViewport?.addEventListener("resize",fitCanvas,{passive:true});new ResizeObserver(fitCanvas).observe(document.documentElement);fitCanvas();render();
}());
