"""Install approved Sessions art and retain the interactive-journal controller and data model."""
from pathlib import Path
from shutil import copyfile
import re

def _replace(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError('Unexpected Interactive Journaling source contract: ' + old.splitlines()[0][:90])
    return text.replace(old,new,1)

def install_sessions_master(root: Path) -> None:
    assets=Path(__file__).with_name('sessions_master')
    dest=root/'sessions_master_visual'
    dest.mkdir(exist_ok=True)
    for f in assets.iterdir():
        if f.suffix in ('.webp','.jpg','.css','.js'):
            copyfile(f,dest/f.name)
    # Keep the native renderer, history controls, and voice implementation. Mount
    # the new visual controls alongside them, using the same existing IDs and handlers.
    html=root/'interactive_journal.html'
    page=html.read_text()
    link='<link rel="stylesheet" href="/interactive-journaling/design/master.css?v=hub-responsive-4">'
    page=_replace(page,'</head>',link+'<script defer src="/interactive-journaling/design/master.js?v=hub-responsive-4"></script>\n</head>')
    page=_replace(page,'>← Core Tools</a>','>Home</a>')
    page=_replace(page,'aria-controls="history-panel">Sessions</button>',
                  'aria-controls="history-panel">Journal History</button>'
                  '<a class="sm-hub-account" href="/my-account">My Account</a>')
    page=_replace(page,'<h2>Saved sessions</h2><div id="history"></div>',
                  '<div class="sm-history-heading"><h2>Saved sessions</h2>'
                  '<button type="button" class="sm-history-close" id="sm-history-close">Close history</button></div>'
                  '<div id="history"></div>')
    page=_replace(page,'</main>',(assets/'controls.html').read_text()+'\n</main>')
    html.write_text(page,encoding='utf-8')
    # Small hook points; all provider, free conversation, audio, and history code stays native.
    js=root/'interactive_journal.js'
    src=js.read_text()
    src=_replace(src,'  updateSessionControls(s);\n}', '  updateSessionControls(s);\n  document.dispatchEvent(new CustomEvent("aneira:journal-render", {detail:s}));\n}')
    src=_replace(src,"  $('notice').textContent='';\n}\nasync function begin", "  $('notice').textContent='';\n  document.dispatchEvent(new Event('aneira:journal-hub'));\n}\nasync function begin")
    src=_replace(src,"    $('history-toggle').setAttribute('aria-expanded',String(show));",
                 "    $('history-toggle').setAttribute('aria-expanded',String(show));\n"
                 "    if(show&&document.body.dataset.sessionsMaster==='hub')showHistoryPanel();")
    js.write_text(src,encoding='utf-8')
    routes=root/'interactive_journal_routes.py'
    api=routes.read_text()
    api=_replace(api,"class Turn(BaseModel):message:str=Field(min_length=1,max_length=12000)","    prompted:bool=False\nclass Turn(BaseModel):message:str=Field(min_length=1,max_length=12000)")
    api=_replace(api,"@router.get('/api/interactive-journaling/topics')",
    """@router.get('/interactive-journaling/design/{asset}')
def sessions_master_asset(asset:str,user:int=Depends(member)):
    if asset not in {
        'hub.jpg','master.css','master.js',
        'free-top.webp','free-paper.webp','free-foot.webp',
        'guided-top.webp','guided-prompt.webp','guided-paper.webp','guided-foot.webp',
        'gratitude-top.webp','gratitude-prompt.webp','gratitude-paper.webp','gratitude-foot.webp',
    }:
        raise HTTPException(404,'Unknown design asset')
    return FileResponse(ROOT/'sessions_master_visual'/asset)
@router.get('/api/interactive-journaling/topics')""")
    api=_replace(api,"@router.post('/api/interactive-journaling/sessions')",(assets/'logic.pyfrag').read_text()+"\n@router.post('/api/interactive-journaling/sessions')")
    api=_replace(api,"    elif mode=='guided':first=opening(topic,checkin)",
    """    elif mode=='guided':
        first=opening(topic,checkin)
        if p.prompted:
            guided_choices, guided_personalized, guided_unavailable = _guided_initial_choices(topic, checkin)
            first=guided_choices[0]""")
    api=_replace(api,"    persist(user,s);return s\n@router.get('/api/interactive-journaling/sessions/{sid}')",
    """    if mode=='guided' and p.prompted:
        s.update(guided_prompt_choices=guided_choices, guided_prompt_unavailable=guided_unavailable,
                 guided_context_opt_in=p.checkin_match, checkin_matched=guided_personalized)
    persist(user,s);return s
@router.get('/api/interactive-journaling/sessions/{sid}')""")
    # Enforce mode on the server as well as in the composer. Older clients
    # must not send prompted journal writing to the conversational provider.
    api=_replace(api,"    origin(request);s=load(user,sid)\n    if s['completed']:raise HTTPException(409,'This session is complete')\n    message=p.message.strip()",
                 "    origin(request);s=load(user,sid)\n"
                 "    if s.get('mode')!='freestyle':raise HTTPException(409,'This journal is prompt-only. Use Finish & Save.')\n"
                 "    if s['completed']:raise HTTPException(409,'This session is complete')\n    message=p.message.strip()")
    api=_replace(api,"""    else:
        try:next_turn=reply(message,candidate_turns,s['topic'],mode=s.get('mode','guided'),initial_prompt=s.get('initial_prompt',''))
        except JournalAIUnavailable as exc:raise HTTPException(503,str(exc))
""","")
    api=_replace(api,"def new_prompt(sid:str,request:Request,user:int=Depends(member)):","def new_prompt(sid:str,request:Request,p:PromptRefresh|None=None,user:int=Depends(member)):")
    api=_replace(api,"    # Preserve the original Guided behavior and valid alternating Gemini history.",
    """    p=p or PromptRefresh()
    checkin=None
    if p.checkin_match:
        rows=storage.list_records(user,'dashboard_checkin')
        if rows:checkin=rows[0].get('data')
    reset=p.reset_choices or bool(s.get('guided_context_opt_in',False)) != p.checkin_match
    previous=[] if reset else list(s.get('guided_prompt_choices') or [t['text'] for t in s['turns'] if t.get('role')=='assistant'])
    try:
        original=opening(s['topic'])
        keep_original=not _guided_checkin_context(checkin) and original not in previous
        questions=_guided_prompt_batch(s['topic'],previous+([original] if keep_original else []),checkin)
        if keep_original:questions=[original]+questions
    except JournalAIUnavailable as exc:
        if not reset:
            raise HTTPException(503,str(exc)) from None
        questions=[opening(s['topic'])]
        unavailable=True
    else:
        unavailable=False
    s['guided_prompt_choices']=previous+questions
    s['guided_prompt_unavailable']=unavailable
    s['guided_context_opt_in']=p.checkin_match
    s['checkin_matched']=bool(_guided_checkin_context(checkin)) and not unavailable
    s['guided_next_prompt']=questions[0]
    s['updated_at']=now
    persist(user,s);return s
    # Preserve the original Guided behavior and valid alternating Gemini history.""")
    legacy_marker="    # Preserve the original Guided behavior and valid alternating Gemini history."
    if api.count(legacy_marker)!=1:
        raise RuntimeError('Unexpected legacy Guided refresh contract')
    start=api.index(legacy_marker)
    end=api.index("class Finish",start)
    api=api[:start]+api[end:]
    api=_replace(api,"class Finish(BaseModel):takeaway:str=Field(default='',max_length=5000)",
    """class Finish(BaseModel):
    takeaway:str=Field(default='',max_length=5000)
    journal_text:str|None=Field(default=None,max_length=12000)
    selected_prompt:str|None=Field(default=None,max_length=4000)""")
    api=_replace(api,"    if not s['completed']:\n        s['completed']=True;s['takeaway']=p.takeaway;s['updated_at']=time.time();persist(user,s)",
    """    if not s['completed']:
        if p.journal_text is not None:
            if s.get('mode','guided') not in ('guided','gratitude'):
                raise HTTPException(409,'Use the Freestyle conversation to write a reply')
            if not p.journal_text.strip():
                raise HTTPException(422,'Write a response before saving.')
            old_openers=[t['text'] for t in s['turns'] if t.get('role')=='assistant' and t.get('text')]
            available={t['text'] for t in s['turns'] if t.get('role')=='assistant' and t.get('angle')=='opening' and t.get('text')}
            if not available and old_openers:
                available.add(old_openers[0])
            if s.get('mode')=='gratitude' and s.get('initial_prompt'):
                available.add(s['initial_prompt'])
            if s.get('mode','guided')=='guided' and 'guided_prompt_choices' in s:
                available=set(s['guided_prompt_choices'])
            if not p.selected_prompt or p.selected_prompt not in available:
                raise HTTPException(422,'Choose a question from this journal.')
            stamp=time.time()
            s['journal_entry']={'prompt':p.selected_prompt,'response':p.journal_text,'saved_at':stamp}
            s['turns'].append({'role':'member','text':p.journal_text,'prompt':p.selected_prompt,'at':stamp})
        s['completed']=True;s['takeaway']=p.takeaway;s['updated_at']=time.time();persist(user,s)""")
    compile(api,str(routes),'exec')
    routes.write_text(api,encoding='utf-8')
