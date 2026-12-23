// Mobile home controls delegate all grief actions to the existing controller.
const approvedGriefHome=$('gh-approved-home');
const griefHomeTabs=['today','read','exercises','assessments'];
const isGriefWorkspaceUrl=()=>griefHomeTabs.includes(new URLSearchParams(location.search).get('tab'));
let griefHomeTrackPending=false;
function openGriefWorkspace(){
  if(approvedGriefHome.hidden)return;
  approvedGriefHome.hidden=true;
  const url=new URL(location.href);
  url.searchParams.set('tab','today');
  history.pushState(null,'',url);
  changeTab('today');
  const first=$('page').querySelector('h2');
  if(first){first.tabIndex=-1;first.focus({preventScroll:true});}
  (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo(0,0);
}
approvedGriefHome.hidden=isGriefWorkspaceUrl();
addEventListener('popstate',()=>{
  if(!isGriefWorkspaceUrl()){
    closeSheet();
    approvedGriefHome.hidden=false;
    (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo(0,0);
    return;
  }
  approvedGriefHome.hidden=true;
  changeTab(new URLSearchParams(location.search).get('tab'));
});
approvedGriefHome.addEventListener('click',async event=>{
  const control=event.target.closest('button[data-gh-open]');
  if(!control||control.disabled)return;
  const selection=control.dataset.ghOpen;
  if(selection==='wave'){waveDialog();return;}
  const elements=[...approvedGriefHome.querySelectorAll('[data-gh-open="A"],[data-gh-open="B"]')];
  const error=$('gh-home-error');
  elements.forEach(e=>e.disabled=true);
  error.textContent='';
  try{
    if(!state)await refresh();
    if(state.profile.track===selection){openGriefWorkspace();return;}
    if(selection==='B'){
      // A new Track B choice still needs the existing subtype selection.
      trackDialog();
      griefHomeTrackPending=true;
      $('sheet-body').querySelector('[data-track="A"]').hidden=true;
      $('track-subtype').focus();
      return;
    }
    await api('/api/grief/profile','POST',{track:'A',subtype:''});
    await refresh();
    openGriefWorkspace();
  }catch(err){error.textContent=err.message||'Could not open the selected track.'}
  finally{elements.forEach(e=>e.disabled=false);}
});
