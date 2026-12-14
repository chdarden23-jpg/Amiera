/* Read-only member-home view derived from the EXISTING authenticated dashboard state.
   Does not submit, save, redefine, or generate check-in or affirmation data. */
'use strict';
function renderMemberHome(data){
 const streakCount=document.getElementById('am-checkin-streak-count');
 if(streakCount)streakCount.textContent=String(Number.isFinite(Number(data.checkin_metrics?.streak))?Math.max(0,Math.floor(Number(data.checkin_metrics.streak))):0);
 const latest=(data.checkins||[]).find(c=>c.universal_version===1&&c.affirmation);
 const affirmationBox=document.getElementById('am-affirmation');
 if(latest&&affirmationBox)renderDailyAffirmationParts(affirmationBox,latest.affirmation);
 refreshDailyToolboxAffirmation();

 const journalCount=(data.journals||[]).length;
 const savedCount=(data.items||[]).length;
 document.getElementById('am-journals').textContent=String(journalCount);
 document.getElementById('am-saved').textContent=String(savedCount);
 const area=document.getElementById('am-activity');
 area.replaceChildren();
 const recent=(data.items||[]).slice(0,3);
 if(!recent.length){const p=document.createElement('p');p.textContent='No saved activity yet.';area.append(p);}
 for(const entry of recent){
   const row=document.createElement('div');row.className='am-activity-line';
   const title=document.createElement('strong');title.textContent=String(entry.title||entry.type||'Saved entry');
   const time=document.createElement('span');const updated=Number(entry.updated||0);
   time.textContent=updated?new Date(updated*1000).toLocaleDateString():'';
   row.append(title,time);area.append(row);
 }
}
function openMemberRecords(){const panel=document.getElementById('personal-records');panel.open=true;}
document.addEventListener('click',event=>{
 const link=event.target.closest('a[data-open-records]');
 if(link)openMemberRecords();
});
document.addEventListener('DOMContentLoaded',()=>{
 if(location.hash==='#personal-records')openMemberRecords();
});
window.addEventListener('hashchange',()=>{
 if(location.hash==='#personal-records')openMemberRecords();
});

// The original guided journal library is entered through Domestic Violence Hub only.
// Wait for the existing dashboard to finish loading its state, then open its existing dialog.
function openDvGuidedJournaling(){
 if(location.hash!=='#dv-guided-journaling')return;
 const panel=document.getElementById('personal-records');if(panel)panel.open=true;
 const ready=()=>typeof openGuidedJournal==='function' && typeof state!=='undefined' && state!==null;
 if(ready()){openGuidedJournal().catch(console.error);return;}
 const body=document.getElementById('dashboard-body');if(!body)return;
 const observer=new MutationObserver(()=>{if(ready()){observer.disconnect();openGuidedJournal().catch(console.error);}});
 observer.observe(body,{childList:true,subtree:false});
}
window.addEventListener('load',openDvGuidedJournaling);

// The Check-In's existing affirmation remains the source. Other modules only
// supply verified, account-scoped context; nothing here writes member records.
function composeDailyToolboxAffirmation(context){
 // The server returns the saved canonical two-part affirmation verbatim.
 // Never rewrite pronouns, append another message, or regenerate it in the browser.
 const saved=context&&context.checkin&&context.checkin.affirmation;
 return saved||null;
}
let aneiraAffirmationRequest=0;
async function refreshDailyToolboxAffirmation(){
 const target=document.getElementById('am-affirmation');if(!target)return;
 const current=++aneiraAffirmationRequest;
 const d=new Date();const date=[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
 try{
  const response=await fetch('/api/private-dashboard/daily-affirmation-context?local_date='+encodeURIComponent(date),{credentials:'same-origin',cache:'no-store'});
  if(!response.ok)return;
  const context=await response.json();const text=composeDailyToolboxAffirmation(context);
  if(text&&current===aneiraAffirmationRequest)renderDailyAffirmationParts(target,text);
 }catch(error){/* Preserve the existing saved Check-In affirmation if context is unavailable. */}
}
window.addEventListener('focus',refreshDailyToolboxAffirmation);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refreshDailyToolboxAffirmation();});

// View-only: show the existing Python-engine text without generating or changing it.
const ANEIRA_DAILY_GROUNDING_LEADS = ["Ground in this affirmation for the day:", "Carry this with you today:", "Anchor your day with this:", "Your grounding statement today:", "Hold this as your affirmation:", "Make this your statement for today:", "Keep this affirmation in view:", "Affirm this direction:", "Your words to carry today:", "Set this as your daily affirmation:", "Return to this statement:", "Use this as your anchor:", "Take this affirmation into the day:", "This is your grounding statement:"];
function renderDailyAffirmationParts(target, original){
 const full=String(original??'');
 // Historical and unexpected formats remain fully visible and unchanged.
 let found=null;
 for(const lead of ANEIRA_DAILY_GROUNDING_LEADS){
   const at=full.lastIndexOf(lead);
   if(at>0 && (!found || at>found.at))found={at,lead};
 }
 if(!found || !full.slice(found.at+found.lead.length).trim()){target.textContent=full;return;}
 const mirror=full.slice(0,found.at);
 const ground=full.slice(found.at+found.lead.length);
 target.replaceChildren();
 function part(className,heading,text){
   const panel=document.createElement('div');panel.className='am-daily-part '+className;
   const title=document.createElement('div');title.className='am-daily-part-heading';title.textContent=heading;
   const copy=document.createElement('div');copy.className='am-daily-part-text';copy.textContent=text;
   panel.append(title,copy);return panel;
 }
 target.append(part('am-daily-mirror','Your Daily Mirror',mirror));
 const affirmation=part('am-daily-ground','Your Affirmation to Ground',ground);
 const lead=document.createElement('p');lead.className='am-daily-ground-lead';lead.textContent=found.lead;
 // No duplicate affirmation lead.
 target.append(affirmation);
}
