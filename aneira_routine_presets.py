"""Optional ANEIRA routine templates. Additive only; existing custom routine code untouched."""
from pathlib import Path

PRESET_JSON = r'''[["Daily Hydration",["Set today's personal fluid goal and fill your water bottle","Record fluid intake after waking","Record fluids during meals and planned breaks","Check your total intake against your personal goal","Prepare water for the next day"]],["No Contact",["Confirm today's personal contact boundary","Do not deliberately monitor the person's social profiles or status","When an urge appears, open ANEIRA's Disengagement Chamber before acting","Redirect the urge into one chosen practical activity","Review boundaries and any necessary logistical exceptions tonight"]],["Self-Care Essentials",["Brush teeth or complete an accessible oral-care alternative","Wash up or shower","Change into clean or comfortable clothing","Eat a meal or prepare accessible food","Prepare one essential item for tomorrow"]],["Full Personal Care",["Complete morning hygiene","Complete chosen skin-care and grooming steps","Manage hair care according to your personal schedule","Prepare clean clothes and daily essentials","Complete evening hygiene and personal care"]],["Sleep Reset",["Set a realistic sleep and wake window for your schedule","Prepare a dark, comfortable sleep environment","Reduce selected sources of stimulation before sleep","Use ANEIRA Sleep & Soundscapes or breathing if helpful","Record actual bedtime, wake time, and sleep quality"]],["Focus & Productivity",["Select one primary outcome for today","Choose up to three actionable priorities","Break the first priority into a small starting step","Complete one timed focus interval and take a break","Review what was completed and save the next action"]],["Daily Movement",["Choose an accessible movement activity","Set a personal activity target in minutes or repetitions","Complete the selected movement activity or a planned rest day","Record the activity duration or completion","Review weekly movement consistency"]],["Meal Consistency",["Identify today's planned meals or eating opportunities","Prepare or locate an accessible meal","Take a planned meal or snack break","Prepare food or ingredients for tomorrow","Review missed eating opportunities without judgment"]],["Home Reset",["Clear one frequently used surface","Complete dishes or a short kitchen reset","Tidy one selected room for five to fifteen minutes","Complete today's chosen rotating household task","Prepare one living space for tomorrow"]],["Digital Boundaries",["Choose an app-free interval that fits today's obligations","Reduce selected nonessential notifications","Complete a chosen phone-free or social-media-free period","Replace one scrolling urge with an intentional activity","Review boundaries and exceptions"]],["Financial Reset",["Review available spending funds without sharing banking credentials","Record or review today's purchases","Check bills or financial obligations coming due","Review one selected spending or savings goal","Prepare one practical financial action for tomorrow"]],["Emotional Regulation",["Identify your current emotional state","Rate stress intensity on your personal scale","Choose a grounding, breathing, or reset activity","Complete the selected ANEIRA exercise","Rate intensity again and identify the next practical action"]],["Weekly Self-Care Reset",["On your chosen reset day, complete selected laundry or bedding","Review and replenish personal-care essentials","Complete a scheduled grooming or hygiene task","Review upcoming appointments and obligations","Prepare clothing, supplies, or meals for the week"]],["Morning Routine",["Complete selected morning hygiene","Prepare water or breakfast according to your needs","Complete ANEIRA Daily Check-In","Review today's appointments and main priority","Pack or prepare essentials before starting the day"]],["Social Connection",["Choose a person or group you want to connect with","Send a message, call, or plan a suitable interaction","Complete a scheduled social interaction when due","Review personal relationship boundaries","Record whether your planned connection occurred"]],["Workday Recovery",["Complete a short work-to-home transition","Change clothes or complete preferred hygiene","Eat or prepare a meal if needed","Start a selected ANEIRA soundscape, breathing, or quiet activity","Prepare for rest based on your actual shift schedule"]],["Weekly Planning",["Review this week's upcoming commitments","Select three meaningful weekly priorities","Divide priorities into actionable steps","Schedule important actions on your preferred days","Review and reschedule incomplete actions"]],["Grief Daily Maintenance",["Check food, hydration, hygiene, and rest needs","Complete one manageable essential-care task","Choose one practical daily responsibility","Optionally use the ANEIRA Grief Hub or Sessions","Prepare one practical need for the next day"]],["Medication & Supplement Schedule",["Review your own prescribed or label-directed medication schedule","Confirm each dose only after it is actually taken","Record delayed or missed doses without guessing replacement doses","Check upcoming refill needs","Review unclear dose instructions with your pharmacist or prescriber"]],["Evening Wind-Down",["Review tomorrow's essential commitments","Prepare clothing or other morning essentials","Begin a chosen screen-boundary window","Complete evening hygiene","Use an ANEIRA soundscape, breathing, or reflection activity"]]]'''

PICKER = '''
<div id="aneira-preset-picker" class="aneira-preset-picker">
  <label for="aneira-preset-select">Routine Templates</label>
  <select id="aneira-preset-select" aria-label="Choose an optional routine template">
    <option value="">Browse 20 optional routine templates</option>
  </select>
</div>
'''

DIALOG = '''
<dialog id="aneira-preset-dialog" aria-labelledby="aneira-preset-heading">
  <form id="aneira-preset-form">
    <h2 id="aneira-preset-heading">Customize Routine Template</h2>
    <p>Adjust the name and every action before adding this routine. Your existing routines are unchanged.</p>
    <label for="aneira-preset-name">Routine name</label>
    <input id="aneira-preset-name" type="text" maxlength="120" required>
    <div class="aneira-preset-steps-heading"><span>Routine actions</span><button type="button" id="aneira-preset-add">+ Add Action</button></div>
    <div id="aneira-preset-steps"></div>
    <p id="aneira-preset-status" role="status" aria-live="polite"></p>
    <div class="aneira-preset-actions">
      <button type="button" id="aneira-preset-cancel">Cancel</button>
      <button type="submit" id="aneira-preset-save">Save My Routine</button>
    </div>
  </form>
</dialog>
'''

CSS = r'''
<style id="aneira-preset-style">
.aneira-preset-picker{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 14px;font:600 14px system-ui,-apple-system,sans-serif;color:var(--plum,#36233b)}
.aneira-preset-picker select{flex:1;min-width:170px;max-width:360px;min-height:43px;border:1px solid #b99a5d;border-radius:11px;background:#fffaf3;color:#38243e;padding:9px 12px;font:14px system-ui,-apple-system,sans-serif}
#aneira-preset-dialog{width:min(94vw,610px);max-height:88dvh;overflow:auto;padding:22px;border:1px solid #bea16d;border-radius:18px;background:linear-gradient(145deg,#37223e,#241829);color:#f4e9d9;box-shadow:0 18px 50px #12091399}
#aneira-preset-dialog::backdrop{background:#0c0712b8}
#aneira-preset-dialog form{display:grid;gap:13px}
#aneira-preset-dialog h2{margin:0;color:#dec28a;font:normal 27px/1.15 Georgia,serif}
#aneira-preset-dialog p{margin:0;color:#e8daca;font:13px/1.4 system-ui,sans-serif}
#aneira-preset-dialog label{font:600 14px system-ui,sans-serif;color:#f5eada}
#aneira-preset-dialog input,#aneira-preset-dialog textarea{box-sizing:border-box;width:100%;min-width:0;padding:10px;border:1px solid #bb9d67;border-radius:9px;background:#2c1b34;color:#fff3e5;font:15px/1.4 system-ui,sans-serif}
#aneira-preset-dialog textarea{resize:vertical;min-height:55px}
#aneira-preset-dialog button{border:1px solid #bea16d;border-radius:10px;background:#33213a;color:#f6e8d4;padding:10px 12px;cursor:pointer;font:600 13px system-ui,sans-serif}
#aneira-preset-dialog button:focus-visible,.aneira-preset-picker select:focus-visible{outline:2px solid #efd49b;outline-offset:3px}
.aneira-preset-steps-heading,.aneira-preset-actions{display:flex;justify-content:space-between;align-items:center;gap:10px}
.aneira-preset-step{display:flex;align-items:flex-start;gap:9px;margin-bottom:8px}
.aneira-preset-step textarea{flex:1}
#aneira-preset-dialog .aneira-preset-step button{flex:none}
#aneira-preset-dialog #aneira-preset-save{background:linear-gradient(135deg,#e1c68f,#bb975d);color:#2e1933}
#aneira-preset-status[data-error="1"]{color:#ffcfcd}
@media(max-width:420px){#aneira-preset-dialog{padding:15px}.aneira-preset-picker{display:grid;gap:7px}.aneira-preset-picker select{max-width:100%;width:100%}}
</style>
'''

SCRIPT = r"""
'use strict';
(() => {
const PRESETS = [["Daily Hydration",["Set today's personal fluid goal and fill your water bottle","Record fluid intake after waking","Record fluids during meals and planned breaks","Check your total intake against your personal goal","Prepare water for the next day"]],["No Contact",["Confirm today's personal contact boundary","Do not deliberately monitor the person's social profiles or status","When an urge appears, open ANEIRA's Disengagement Chamber before acting","Redirect the urge into one chosen practical activity","Review boundaries and any necessary logistical exceptions tonight"]],["Self-Care Essentials",["Brush teeth or complete an accessible oral-care alternative","Wash up or shower","Change into clean or comfortable clothing","Eat a meal or prepare accessible food","Prepare one essential item for tomorrow"]],["Full Personal Care",["Complete morning hygiene","Complete chosen skin-care and grooming steps","Manage hair care according to your personal schedule","Prepare clean clothes and daily essentials","Complete evening hygiene and personal care"]],["Sleep Reset",["Set a realistic sleep and wake window for your schedule","Prepare a dark, comfortable sleep environment","Reduce selected sources of stimulation before sleep","Use ANEIRA Sleep & Soundscapes or breathing if helpful","Record actual bedtime, wake time, and sleep quality"]],["Focus & Productivity",["Select one primary outcome for today","Choose up to three actionable priorities","Break the first priority into a small starting step","Complete one timed focus interval and take a break","Review what was completed and save the next action"]],["Daily Movement",["Choose an accessible movement activity","Set a personal activity target in minutes or repetitions","Complete the selected movement activity or a planned rest day","Record the activity duration or completion","Review weekly movement consistency"]],["Meal Consistency",["Identify today's planned meals or eating opportunities","Prepare or locate an accessible meal","Take a planned meal or snack break","Prepare food or ingredients for tomorrow","Review missed eating opportunities without judgment"]],["Home Reset",["Clear one frequently used surface","Complete dishes or a short kitchen reset","Tidy one selected room for five to fifteen minutes","Complete today's chosen rotating household task","Prepare one living space for tomorrow"]],["Digital Boundaries",["Choose an app-free interval that fits today's obligations","Reduce selected nonessential notifications","Complete a chosen phone-free or social-media-free period","Replace one scrolling urge with an intentional activity","Review boundaries and exceptions"]],["Financial Reset",["Review available spending funds without sharing banking credentials","Record or review today's purchases","Check bills or financial obligations coming due","Review one selected spending or savings goal","Prepare one practical financial action for tomorrow"]],["Emotional Regulation",["Identify your current emotional state","Rate stress intensity on your personal scale","Choose a grounding, breathing, or reset activity","Complete the selected ANEIRA exercise","Rate intensity again and identify the next practical action"]],["Weekly Self-Care Reset",["On your chosen reset day, complete selected laundry or bedding","Review and replenish personal-care essentials","Complete a scheduled grooming or hygiene task","Review upcoming appointments and obligations","Prepare clothing, supplies, or meals for the week"]],["Morning Routine",["Complete selected morning hygiene","Prepare water or breakfast according to your needs","Complete ANEIRA Daily Check-In","Review today's appointments and main priority","Pack or prepare essentials before starting the day"]],["Social Connection",["Choose a person or group you want to connect with","Send a message, call, or plan a suitable interaction","Complete a scheduled social interaction when due","Review personal relationship boundaries","Record whether your planned connection occurred"]],["Workday Recovery",["Complete a short work-to-home transition","Change clothes or complete preferred hygiene","Eat or prepare a meal if needed","Start a selected ANEIRA soundscape, breathing, or quiet activity","Prepare for rest based on your actual shift schedule"]],["Weekly Planning",["Review this week's upcoming commitments","Select three meaningful weekly priorities","Divide priorities into actionable steps","Schedule important actions on your preferred days","Review and reschedule incomplete actions"]],["Grief Daily Maintenance",["Check food, hydration, hygiene, and rest needs","Complete one manageable essential-care task","Choose one practical daily responsibility","Optionally use the ANEIRA Grief Hub or Sessions","Prepare one practical need for the next day"]],["Medication & Supplement Schedule",["Review your own prescribed or label-directed medication schedule","Confirm each dose only after it is actually taken","Record delayed or missed doses without guessing replacement doses","Check upcoming refill needs","Review unclear dose instructions with your pharmacist or prescriber"]],["Evening Wind-Down",["Review tomorrow's essential commitments","Prepare clothing or other morning essentials","Begin a chosen screen-boundary window","Complete evening hygiene","Use an ANEIRA soundscape, breathing, or reflection activity"]]];
const select = document.getElementById('aneira-preset-select');
const dialog = document.getElementById('aneira-preset-dialog');
const form = document.getElementById('aneira-preset-form');
if(!select || !dialog || !form) return;
const nameField = document.getElementById('aneira-preset-name');
const list = document.getElementById('aneira-preset-steps');
const status = document.getElementById('aneira-preset-status');
const save = document.getElementById('aneira-preset-save');
function addStep(value='') {
  if(list.children.length >= 60) return;
  const row=document.createElement('div');row.className='aneira-preset-step';
  const area=document.createElement('textarea');area.maxLength=240;area.required=true;
  area.setAttribute('aria-label','Routine action '+(list.children.length+1));
  area.value=value;
  const del=document.createElement('button');del.type='button';del.textContent='Remove';del.setAttribute('aria-label','Remove this action');
  del.addEventListener('click',()=>{if(list.children.length>1)row.remove()});
  row.append(area,del);list.appendChild(row);
}
PRESETS.forEach(([title],i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=title;select.appendChild(option)});
select.addEventListener('change',()=>{
 const idx=Number(select.value);
 if(select.value==='' || !PRESETS[idx]) return;
 const [name,steps]=PRESETS[idx];
 form.reset();status.textContent='';status.dataset.error='0';nameField.value=name;list.replaceChildren();
 steps.forEach(s=>addStep(s));
 dialog.showModal();
});
document.getElementById('aneira-preset-add').addEventListener('click',()=>addStep(''));
document.getElementById('aneira-preset-cancel').addEventListener('click',()=>dialog.close());
dialog.addEventListener('close',()=>{select.value='';});
form.addEventListener('submit',async event=>{
 event.preventDefault();
 const name=nameField.value.trim();
 const steps=[...list.querySelectorAll('textarea')].map(el=>el.value.trim());
 if(!name || steps.length===0 || steps.some(s=>!s || s.length>240)){status.textContent='Enter a name and valid actions before saving.';status.dataset.error='1';return;}
 save.disabled=true;status.textContent='Saving…';status.dataset.error='0';
 try{
  const response=await fetch('/api/private-dashboard/routines',{
   method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,steps})
  });
  if(!response.ok){
   let message='Unable to save the routine.';
   try{const j=await response.json();if(typeof j.detail==='string')message=j.detail}catch(_){}
   throw new Error(message);
  }
  const result=await response.json();
  if(!result.saved)throw new Error('The save was not confirmed.');
  window.location.reload();
 }catch(err){status.textContent=err.message||'Unable to save.';status.dataset.error='1';save.disabled=false;}
});
})();
"""

def install_routine_presets(root: Path) -> None:
    """Only add the picker to the verified original Daily Routines page."""
    target = root / "dashboard" / "toolbox_routines.html"
    if not target.is_file():
        raise RuntimeError("Routine templates: existing Daily Routines page missing.")
    html = target.read_text(encoding="utf-8")
    if "id=\"aneira-preset-picker\"" in html:
        return
    marker = '</div><label class="routine-choose"'
    required = ('id="new-routine"', 'id="edit-routine"', 'id="delete-routine"',
                'id="routine-editor"', 'name="name"', 'id="routine-list"')
    if html.count(marker) != 1 or any(item not in html for item in required):
        raise RuntimeError("Routine templates: existing routine editor changed; no files modified.")
    if '</head>' not in html or '</body>' not in html:
        raise RuntimeError("Routine templates: page structure changed; no files modified.")
    script = SCRIPT.replace('[["Daily Hydration",["Set today's personal fluid goal and fill your water bottle","Record fluid intake after waking","Record fluids during meals and planned breaks","Check your total intake against your personal goal","Prepare water for the next day"]],["No Contact",["Confirm today's personal contact boundary","Do not deliberately monitor the person's social profiles or status","When an urge appears, open ANEIRA's Disengagement Chamber before acting","Redirect the urge into one chosen practical activity","Review boundaries and any necessary logistical exceptions tonight"]],["Self-Care Essentials",["Brush teeth or complete an accessible oral-care alternative","Wash up or shower","Change into clean or comfortable clothing","Eat a meal or prepare accessible food","Prepare one essential item for tomorrow"]],["Full Personal Care",["Complete morning hygiene","Complete chosen skin-care and grooming steps","Manage hair care according to your personal schedule","Prepare clean clothes and daily essentials","Complete evening hygiene and personal care"]],["Sleep Reset",["Set a realistic sleep and wake window for your schedule","Prepare a dark, comfortable sleep environment","Reduce selected sources of stimulation before sleep","Use ANEIRA Sleep & Soundscapes or breathing if helpful","Record actual bedtime, wake time, and sleep quality"]],["Focus & Productivity",["Select one primary outcome for today","Choose up to three actionable priorities","Break the first priority into a small starting step","Complete one timed focus interval and take a break","Review what was completed and save the next action"]],["Daily Movement",["Choose an accessible movement activity","Set a personal activity target in minutes or repetitions","Complete the selected movement activity or a planned rest day","Record the activity duration or completion","Review weekly movement consistency"]],["Meal Consistency",["Identify today's planned meals or eating opportunities","Prepare or locate an accessible meal","Take a planned meal or snack break","Prepare food or ingredients for tomorrow","Review missed eating opportunities without judgment"]],["Home Reset",["Clear one frequently used surface","Complete dishes or a short kitchen reset","Tidy one selected room for five to fifteen minutes","Complete today's chosen rotating household task","Prepare one living space for tomorrow"]],["Digital Boundaries",["Choose an app-free interval that fits today's obligations","Reduce selected nonessential notifications","Complete a chosen phone-free or social-media-free period","Replace one scrolling urge with an intentional activity","Review boundaries and exceptions"]],["Financial Reset",["Review available spending funds without sharing banking credentials","Record or review today's purchases","Check bills or financial obligations coming due","Review one selected spending or savings goal","Prepare one practical financial action for tomorrow"]],["Emotional Regulation",["Identify your current emotional state","Rate stress intensity on your personal scale","Choose a grounding, breathing, or reset activity","Complete the selected ANEIRA exercise","Rate intensity again and identify the next practical action"]],["Weekly Self-Care Reset",["On your chosen reset day, complete selected laundry or bedding","Review and replenish personal-care essentials","Complete a scheduled grooming or hygiene task","Review upcoming appointments and obligations","Prepare clothing, supplies, or meals for the week"]],["Morning Routine",["Complete selected morning hygiene","Prepare water or breakfast according to your needs","Complete ANEIRA Daily Check-In","Review today's appointments and main priority","Pack or prepare essentials before starting the day"]],["Social Connection",["Choose a person or group you want to connect with","Send a message, call, or plan a suitable interaction","Complete a scheduled social interaction when due","Review personal relationship boundaries","Record whether your planned connection occurred"]],["Workday Recovery",["Complete a short work-to-home transition","Change clothes or complete preferred hygiene","Eat or prepare a meal if needed","Start a selected ANEIRA soundscape, breathing, or quiet activity","Prepare for rest based on your actual shift schedule"]],["Weekly Planning",["Review this week's upcoming commitments","Select three meaningful weekly priorities","Divide priorities into actionable steps","Schedule important actions on your preferred days","Review and reschedule incomplete actions"]],["Grief Daily Maintenance",["Check food, hydration, hygiene, and rest needs","Complete one manageable essential-care task","Choose one practical daily responsibility","Optionally use the ANEIRA Grief Hub or Sessions","Prepare one practical need for the next day"]],["Medication & Supplement Schedule",["Review your own prescribed or label-directed medication schedule","Confirm each dose only after it is actually taken","Record delayed or missed doses without guessing replacement doses","Check upcoming refill needs","Review unclear dose instructions with your pharmacist or prescriber"]],["Evening Wind-Down",["Review tomorrow's essential commitments","Prepare clothing or other morning essentials","Begin a chosen screen-boundary window","Complete evening hygiene","Use an ANEIRA soundscape, breathing, or reflection activity"]]]', PRESET_JSON)
    if script.count('Daily Hydration') != 1:
        raise RuntimeError("Routine templates: catalog validation failed.")
    amended = html.replace(marker, '</div>' + PICKER + '<label class="routine-choose"', 1)
    amended = amended.replace('</head>',
       '<script src="/dashboard/aneira_routine_presets.js" defer></script>' + CSS + '</head>', 1)
    amended = amended.replace('</body>', DIALOG + '</body>', 1)
    js_path = root / "dashboard" / "aneira_routine_presets.js"
    js_path.write_text(script, encoding="utf-8")
    target.write_text(amended, encoding="utf-8")
