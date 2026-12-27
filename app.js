"use strict";
const el=id=>document.getElementById(id);
const token=document.querySelector('meta[name="vault-token"]').content;
let selected=null,editing=null,offset=0,sequence=0,detailSequence=0,timer;
const page=30;
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
async function api(path,data){
 const r=await fetch(path,{method:data?"POST":"GET",headers:{"X-Vault-Token":token,...(data?{"Content-Type":"application/json"}:{})},...(data?{body:JSON.stringify(data)}:{})});
 const value=await r.json();if(!r.ok)throw Error(value.error||"Request failed");return value;
}
function notice(message){el("notice").textContent=message;}
async function search(append=false){
 const current=++sequence;
 if(!append){offset=0;el("results").replaceChildren();}
 const params=new URLSearchParams({q:el("query").value,kind:el("kind").value,status:el("status").value,limit:page,offset});
 try{
  const rows=await api("/api/search?"+params);if(current!==sequence)return;
  for(const row of rows){
   const b=node("button",undefined,"result");b.type="button";b.dataset.id=row.id;
   b.setAttribute("aria-pressed",String(row.id===selected));
   b.append(node("strong",row.title),node("small",row.kind+" · "+row.status+" · v"+row.version));
   b.addEventListener("click",()=>detail(row.id));el("results").append(b);
  }
  offset+=rows.length;el("more").hidden=rows.length<page;
  el("count").textContent=offset?offset+" records shown":"No matching records.";
 }catch(e){if(current===sequence)el("count").textContent=e.message;}
}
function block(title){const n=node("div",undefined,"detail-block");n.append(node("h3",title));return n;}
async function detail(id,version){
 const current=++detailSequence;
 try{
  const p=new URLSearchParams({id,...(version?{version}:{})});
  const r=await api("/api/record?"+p);if(current!==detailSequence)return;
  selected=id;document.querySelectorAll(".result").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.id===id)));
  const root=el("record");root.className="";root.replaceChildren();
  root.append(node("span",r.status,"badge "+r.status),node("span",r.kind,"badge"),node("span","v"+r.version,"badge"));
  root.append(node("h3",r.title),node("p",r.body,"record-body"));
  if(r.summary){const b=block("Plain-language summary");b.append(node("p",r.summary,"record-body"));root.append(b);}
  if(r.tags.length){const b=block("Topics");for(const t of r.tags)b.append(node("span",t,"badge"));root.append(b);}
  if(r.sources.length){const b=block("Sources");for(const url of r.sources){
   const p=node("p"),a=node("a",url);a.href=url;a.target="_blank";a.rel="noopener noreferrer";p.append(a);b.append(p);
  }root.append(b);}
  if(r.limitations){const b=block("Limitations");b.append(node("p",r.limitations,"record-body"));root.append(b);}
  const history=block("Version history");
  for(const v of r.versions){const b=node("button","Version "+v);b.type="button";b.disabled=v===r.version;b.addEventListener("click",()=>detail(id,v));history.append(b," ");}
  root.append(history);
  if(r.reviews.length){const b=block("Review history");for(const v of r.reviews)b.append(node("p",v.decision+" · "+v.created+(v.note?" · "+v.note:"")));root.append(b);}
  if(r.external_sources.length){const b=block("External source");
   for(const source of r.external_sources)b.append(node("p","Local folder import · SHA-256 "+source.fingerprint,"record-body"));
   root.append(b);
  }
  if(r.feedback.length){const b=block("Observed outcomes");for(const v of r.feedback)b.append(node("p",v.outcome+" · "+v.note));root.append(b);}
  const actions=node("div",undefined,"actions");
  const revise=node("button","Create revision");revise.addEventListener("click",()=>openEditor(r));actions.append(revise);
  for(const decision of ["approved","rejected"]){
   const b=node("button",decision==="approved"?"Approve version":"Reject version");
   b.addEventListener("click",async()=>{
    if(!confirm("Record this version as "+decision+"?"))return;
    try{await api("/api/review",{record_id:id,version:r.version,decision});notice("Review saved.");await detail(id,r.version);await search();}
    catch(e){notice(e.message);}
   });actions.append(b);
  }
  root.append(actions);
  const feedback=block("Record an observed outcome");
  const form=node("form"),label=node("label","Outcome"),select=node("select");
  for(const value of ["helpful","mixed","unhelpful","inconclusive"]){const option=node("option",value);option.value=value;select.append(option);}
  label.append(select);const noteLabel=node("label","What happened?"),note=node("textarea");note.required=true;note.maxLength=10000;note.rows=3;noteLabel.append(note);
  const save=node("button","Save outcome");save.type="submit";
  form.append(label,noteLabel,save);form.addEventListener("submit",async e=>{
   e.preventDefault();try{await api("/api/feedback",{record_id:id,version:r.version,outcome:select.value,note:note.value});notice("Outcome recorded.");await detail(id,r.version);}
   catch(err){notice(err.message);}
  });feedback.append(form);root.append(feedback);
 }catch(e){notice(e.message);}
}
function openEditor(r=null){
 editing=r?r.id:null;el("form").reset();el("edit-error").textContent="";
 el("editor-title").textContent=r?"Create revision":"Add record";
 if(r){el("title").value=r.title;el("edit-kind").value=r.kind;el("body").value=r.body;
  el("summary").value=r.summary;el("sources").value=r.sources.join("\n");el("tags").value=r.tags.join(", ");el("limitations").value=r.limitations;}
 el("editor").showModal();el("title").focus();
}
el("new-record").addEventListener("click",()=>openEditor());
for(const id of ["cancel","cancel-bottom"])el(id).addEventListener("click",()=>el("editor").close());
el("form").addEventListener("submit",async e=>{
 e.preventDefault();
 const data={title:el("title").value,kind:el("edit-kind").value,body:el("body").value,
  summary:el("summary").value,limitations:el("limitations").value,
  sources:el("sources").value.split("\n").map(s=>s.trim()).filter(Boolean),
  tags:el("tags").value.split(",").map(s=>s.trim()).filter(Boolean)};
 if(editing)data.record_id=editing;
 try{const r=await api("/api/add",data);el("editor").close();notice("Saved for review.");await search();await detail(r.id,r.version);}
 catch(err){el("edit-error").textContent=err.message;}
});
el("query").addEventListener("input",()=>{clearTimeout(timer);timer=setTimeout(()=>search(),180);});
for(const id of ["kind","status"])el(id).addEventListener("change",()=>search());
el("more").addEventListener("click",()=>search(true));
search();

const views={
 library:["Library","Research workspace","Collect evidence, preserve ideas and review reusable methods."],
 review:["Review queue","Review queue","Inspect unreviewed records before approving or rejecting a version."],
 coverage:["Research coverage","Research coverage","Find topics and records that need more supporting information."],
 activity:["Activity","Vault activity","Follow changes, reviews and observed outcomes."],
 storage:["External storage","External storage","Preview and import notes from an explicitly selected local folder."],
 assistant:["Research assistant","Research assistant","Retrieve approved evidence and optionally chat with a local model."],
 agents:["Agent access","Agent access","Connect a local coding or research agent to your vault."]
};
let config={};
async function selectView(name){
 if(!views[name])return;
 document.querySelectorAll("[data-view]").forEach(n=>n.hidden=n.dataset.view!==(name==="review"?"library":name));
 document.querySelectorAll("[data-panel]").forEach(n=>{
  if(n.dataset.panel===name)n.setAttribute("aria-current","page");else n.removeAttribute("aria-current");
 });
 const [crumb,title,description]=views[name];el("crumb").textContent=crumb;
 el("page-title").textContent=title;el("page-description").textContent=description;
 el("new-record").hidden=!["library","review"].includes(name);
 if(name==="library"||name==="review"){
  el("status").value=name==="review"?"unreviewed":"all";await search();
 }else if(name==="coverage"||name==="activity"){
  try{
   const o=await api("/api/overview");
   if(name==="coverage"){
    const root=el("coverage-content");root.replaceChildren();
    const stats=node("div",undefined,"stat-grid");
    for(const [label,n] of [["Records",o.total],["Approved",o.statuses.approved],["Unreviewed",o.statuses.unreviewed],["Metadata gaps",o.gap_count]]){
     const card=node("div",undefined,"stat");card.append(node("small",label),node("strong",n));stats.append(card);
    }root.append(stats,node("h3","Topics"));
    if(!o.topics.length)root.append(node("p","No topics yet. Add tags to records to organize the library."));
    for(const [tag,n] of o.topics){const b=node("button",tag+" · "+n,"topic");b.addEventListener("click",async()=>{el("query").value=tag;await selectView("library");});root.append(b," ");}
    root.append(node("h3","Records to improve"));
    for(const r of o.gaps){const b=node("button",r.title+" · Missing "+r.missing.join(", "),"result");b.addEventListener("click",async()=>{await selectView("library");await detail(r.id,r.version);});root.append(b);}
    if(!o.gaps.length)root.append(node("p","No metadata gaps found."));
   }else{
    const root=el("activity-content");root.replaceChildren();
    for(const a of o.activity){const b=node("button",a.title+" · "+a.event+" · "+a.created,"result");
     b.addEventListener("click",async()=>{await selectView("library");await detail(a.record_id,a.version);});root.append(b);}
    if(!o.activity.length)root.append(node("p","No activity yet."));
   }
  }catch(e){notice(e.message);}
 }else if(name==="storage"){
  try{await loadFolders();}catch(e){notice(e.message);}
 }else if(name==="agents"){
  try{config=await api("/api/connection");renderConfig();}catch(e){notice(e.message);}
 }
}
function renderConfig(){
 if(!config.command)return;
 el("config-text").textContent=el("config-format").value==="codex"
  ?"[mcp_servers.research_vault]\ncommand = "+JSON.stringify(config.command)+"\nargs = "+JSON.stringify(config.args)
  :JSON.stringify({mcpServers:{research_vault:config}},null,2);
}
document.querySelectorAll("[data-panel]").forEach(b=>b.addEventListener("click",()=>selectView(b.dataset.panel)));
el("config-format").addEventListener("change",renderConfig);
el("copy-config").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText(el("config-text").textContent);notice("Configuration copied.");}
 catch(_){notice("Select the configuration text and copy it manually.");}
});

el("product-assessment").addEventListener("click",()=>{
 openEditor();
 el("edit-kind").value="research";
 el("title").value="Product assessment";
 el("body").value="Customer and problem\n\nEvidence of demand and alternatives\n\nProposed value and differentiation\n\nPricing and cost assumptions\n\nRights, safety and regulatory checks\n\nSmallest test and success criteria\n\nResults and next decision";
 el("tags").value="product research";
 el("limitations").value="Assessment requires evidence and real customer validation. Revenue is not guaranteed.";
 el("title").focus();
});

let preview=null;
async function loadFolders(){
 const rows=await api("/api/folders"),root=el("folder-list");root.replaceChildren();
 for(const row of rows){
  const b=node("button",row.root+" · "+row.files+" files","result");
  b.addEventListener("click",()=>{el("folder-path").value=row.root;preview=null;el("folder-preview").replaceChildren();});
  root.append(b);
 }
 if(!rows.length)root.append(node("p","No folders imported yet.","muted"));
}
el("folder-path").addEventListener("input",()=>{preview=null;el("folder-preview").replaceChildren();});
el("folder-form").addEventListener("submit",async e=>{
 e.preventDefault();preview=null;const root=el("folder-preview");root.replaceChildren();
 el("folder-status").textContent="Reading selected folder…";
 try{
  preview=await api("/api/folder/preview",{folder:el("folder-path").value});
  el("folder-status").textContent=preview.files.length+" text files · "+preview.skipped+" unreadable or oversized files skipped.";
  for(const file of preview.files)root.append(node("p",file.relative+" · "+file.state));
  if(!preview.files.length)return;
  const b=node("button","Import reviewed folder");b.className="primary";
  b.addEventListener("click",async()=>{
   if(!preview||!confirm("Import these text files as unreviewed research?"))return;
   b.disabled=true;
   try{
    const result=await api("/api/folder/import",{folder:preview.root,fingerprint:preview.fingerprint});
    el("folder-status").textContent=result.imported+" imported, "+result.unchanged+" unchanged.";
    root.replaceChildren();preview=null;await loadFolders();
   }catch(err){el("folder-status").textContent=err.message;b.disabled=false;}
  });root.append(b);
 }catch(err){el("folder-status").textContent=err.message;}
});

let assistantHistory=[];
el("assistant-form").addEventListener("submit",async event=>{
 event.preventDefault();
 const query=el("assistant-question").value.trim(),model=el("assistant-model").value.trim();
 if(!query)return;
 const button=event.currentTarget.querySelector("button"),log=el("assistant-chat");
 button.disabled=true;log.append(node("p","You: "+query,"chat-message"));
 const pending=node("p","Searching approved records…","muted");log.append(pending);
 try{
  const usePublic=el("use-public").checked;
  const public_query=usePublic?el("public-query").value.trim():"";
  if(usePublic&&!public_query)throw Error("Enter public search terms first.");
  const result=await api("/api/assistant/chat",{query,model,public_query,history:model?assistantHistory.slice(-6):[]});
  el("use-public").checked=false;
  pending.remove();
  const card=node("div",undefined,"chat-message");
  card.append(node("strong",result.answer?"Assistant":"Vault matches"));
  if(result.answer){
   card.append(node("p",result.answer,"record-body"));
   assistantHistory.push({role:"user",content:query.slice(0,4000)},{role:"assistant",content:result.answer.slice(0,4000)});
   assistantHistory=assistantHistory.slice(-6);
  }
  if(!result.records.length)card.append(node("p","No approved matches found."));
  result.records.forEach((r,i)=>{
   const b=node("button","["+(i+1)+"] "+r.title+" · v"+r.version,"result");
   b.addEventListener("click",async()=>{await selectView("library");await detail(r.id,r.version);});
   card.append(b);
  });
  (result.public||[]).forEach((r,i)=>{
   const p=node("p"),a=node("a","[W"+(i+1)+"] "+r.title+" · Wikipedia");
   a.href=r.url;a.target="_blank";a.rel="noopener noreferrer";p.append(a);card.append(p);
  });
  log.append(card);el("assistant-question").value="";
 }catch(error){pending.textContent=error.message+" Check the local model setup if one was selected.";}
 finally{button.disabled=false;}
});
el("public-search-form").addEventListener("submit",async event=>{
 event.preventDefault();
 const root=el("public-results");root.textContent="Searching Wikipedia…";
 try{
  const rows=await api("/api/assistant/search",{query:el("public-query").value.trim()});
  root.replaceChildren();
  if(!rows.length)root.append(node("p","No Wikipedia matches."));
  for(const row of rows){
   const p=node("p"),a=node("a",row.title+" · Wikipedia");a.href=row.url;a.target="_blank";a.rel="noopener noreferrer";
   p.append(a,node("span"," — "+row.snippet));root.append(p);
  }
  if(rows.length)root.append(node("small","Search excerpts from Wikipedia contributors. See each article for attribution and licensing.","muted"));
 }catch(error){root.textContent=error.message;}
});
