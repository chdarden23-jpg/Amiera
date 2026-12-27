const $ = id => document.getElementById(id);
let historyKey = localStorage.getItem("aneira_emotion_logic_history_key");
if(!historyKey){
  historyKey=Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,"0")).join("");
  localStorage.setItem("aneira_emotion_logic_history_key",historyKey);
}
const headers={"Content-Type":"application/json","X-History-Key":historyKey};
const scope="aneira_el_active_"+historyKey;
const labels={attachment_pull:"Emotional pull",cognitive_trap:"Thought pattern",objective_reality:"What the evidence shows",logic_anchor:"Reality anchor"};
let active=[],saved=[],sending=false;
const conversation=$("el-conversation");
try{active=JSON.parse(sessionStorage.getItem(scope)||"[]").filter(x=>Number.isSafeInteger(x)).slice(-80);}catch(_){active=[];}
function remember(){try{sessionStorage.setItem(scope,JSON.stringify(active));}catch(_){}}
function status(s){$("el-status").textContent=s;}
function element(tag,cls,content){
  const node=document.createElement(tag);if(cls)node.className=cls;if(content!==undefined)node.textContent=content;return node;
}
function turnNode(message,result){
  const turn=element("article","el-turn");
  const member=element("div","el-message member");member.append(element("span","el-speaker","You"),element("p","",message));turn.append(member);
  if(result){
    const reply=element("div","el-message assistant");reply.append(element("span","el-speaker","ANEIRA"));
    if(result.conversational_reply)reply.append(element("p","",result.conversational_reply));
    for(const [key,label] of Object.entries(labels)){
      if(result.engine==="recovered_reality_check" || result.response===result[key] && result.response===result.conversational_reply)continue;
      if(!result[key])continue;
      const part=element("section","el-section");part.append(element("h2","",label),element("p","",result[key]));reply.append(part);
    }
    turn.append(reply);
  }
  return turn;
}
function moveTo(node){
  if(!node)return;
  const top=node.getBoundingClientRect().top-conversation.getBoundingClientRect().top+conversation.scrollTop;
  conversation.scrollTop=Math.max(0,top-8);
}
function renderThread(){
  conversation.replaceChildren();
  for(const id of active){const item=saved.find(t=>t.id===id);if(item)conversation.append(turnNode(item.message,item.result));}
  if(!conversation.childElementCount)conversation.append(element("p","el-welcome","What thought do you need a reality check on right now?"));
  else conversation.scrollTop=conversation.scrollHeight;
}
function renderHistory(){
  const list=$("el-history");list.replaceChildren();
  if(!saved.length){list.append(element("li","","No saved entries yet."));return;}
  for(const turn of saved){
    const li=element("li");li.append(element("time","",turn.created_at),element("p","",turn.message),element("p","",turn.result.conversational_reply||""));
    const actions=element("div","el-history-actions");
    const resume=element("button","","Continue");resume.type="button";
    resume.addEventListener("click",()=>{if(sending)return;active=[turn.id];remember();renderThread();$("el-history-dialog").close();$("el-message").focus();});
    const remove=element("button","","Delete");remove.type="button";
    remove.addEventListener("click",async()=>{
      try{const r=await fetch("/rumination-hub/emotion-logic/api/history/"+turn.id,{method:"DELETE",headers});if(!r.ok)throw Error();saved=saved.filter(t=>t.id!==turn.id);active=active.filter(id=>id!==turn.id);remember();renderHistory();renderThread();}
      catch(_){status("Unable to delete this entry.");}
    });
    actions.append(resume,remove);li.append(actions);list.append(li);
  }
}
async function loadHistory(){
  const response=await fetch("/rumination-hub/emotion-logic/api/history",{headers});
  if(!response.ok)throw Error("Unable to load history");
  const data=await response.json();saved=Array.isArray(data.turns)?data.turns:[];
  active=active.filter(id=>saved.some(t=>t.id===id));remember();
  renderThread();renderHistory();
}
$("el-history-open").onclick=()=>{renderHistory();$("el-history-dialog").showModal();};
$("el-history-close").onclick=()=>$("el-history-dialog").close();
$("el-new").onclick=()=>{if(sending)return;active=[];remember();renderThread();$("el-message").value="";status("");$("el-message").focus();};
$("el-form").addEventListener("submit",async event=>{
  event.preventDefault();
  const message=$("el-message").value.trim();if(!message||sending)return;
  sending=true;$("el-submit").disabled=true;$("el-new").disabled=true;
  const prior=active.map(id=>saved.find(t=>t.id===id)).filter(Boolean).slice(-12);
  // Only current-conversation member statements are analyzed as evidence.
  const context=prior.map(t=>t.message).join("\n\n").slice(-32000);
  const previous_reply=String(prior.at(-1)?.result?.conversational_reply||"").slice(0,4000);
  if(conversation.querySelector(".el-welcome"))conversation.replaceChildren();
  const pending=turnNode(message);conversation.append(pending);moveTo(pending);status("Thinking…");
  try{
    const r=await fetch("/rumination-hub/emotion-logic/api/analyze",{method:"POST",headers,body:JSON.stringify({message,context,previous_reply,local_time:new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})})});
    if(!r.ok)throw Error("Unable to analyze");
    const result=await r.json();
    const savedTurn={id:result.id,message,result,created_at:new Date().toISOString().slice(0,19).replace("T"," ")};
    saved.unshift(savedTurn);active.push(result.id);remember();
    const rendered=turnNode(message,result);pending.replaceWith(rendered);
    $("el-message").value="";status("");moveTo(rendered);
  }catch(_){pending.remove();if(!conversation.childElementCount)renderThread();status("Unable to complete the request. Please try again.");}
  finally{sending=false;$("el-submit").disabled=false;$("el-new").disabled=false;}
});
function fitViewport(){
  const viewport=window.visualViewport;
  if(viewport&&Math.abs(viewport.scale-1)<.05)$("emotion-logic-tool").style.setProperty("--el-viewport",Math.round(viewport.height)+"px");
}
window.visualViewport?.addEventListener("resize",fitViewport);window.addEventListener("resize",fitViewport);fitViewport();
loadHistory().catch(()=>status("Unable to load history."));
