import os, tempfile, json
from pathlib import Path
import streamlit as st
from openai import RateLimitError, AuthenticationError, APIConnectionError, APIError
from actionpilot import db
from actionpilot.agent import ActionPilot
from actionpilot.actions import execute_action, DESTRUCTIVE

LABELS = {'create_task':'Task created','create_note':'Note saved','calculate':'Calculation completed','weather':'Weather retrieved','delete_file':'File deleted','delete_task':'Task deleted','complete_task':'Task completed','update_task':'Task updated','list_tasks':'Tasks retrieved','list_files':'Files retrieved','read_file':'File opened'}
ICONS = {'weather':'🌤️','calculate':'🧮','create_note':'📝','create_task':'✓','delete_file':'✓','delete_task':'✓'}

def show_result(item):
    name, args, result, ok = item['name'], item['args'], item['result'], item['ok']
    with st.container(border=True):
        st.markdown('**'+(ICONS.get(name,'✓') if ok else '⚠️')+'  '+(LABELS.get(name,name) if ok else 'Action failed')+'**')
        if not ok:
            st.error(result); return
        if name == 'weather':
            try:
                raw, units = result.removeprefix('Open-Meteo current weather: ').split(' Units: ',1)
                data, units = json.loads(raw), json.loads(units)
                st.caption(f"Coordinates: {args['latitude']:.2f}, {args['longitude']:.2f} · Open-Meteo")
                a,b=st.columns(2)
                a.metric('Temperature',f"{data['temperature_2m']} {units.get('temperature_2m','')}")
                b.metric('Wind speed',f"{data['wind_speed_10m']} {units.get('wind_speed_10m','')}")
                st.caption('Observation: '+str(data.get('time','Unavailable')))
            except (ValueError, KeyError, TypeError): st.text(result)
        elif name == 'calculate':
            st.metric('Result',result.rsplit(' = ',1)[-1]); st.caption(args['expression'])
        elif name == 'create_task':
            st.text(args['title']); st.caption('Priority: '+args.get('priority','medium').title())
        elif name == 'create_note':
            st.text(result); st.text(args['content'])
        elif name == 'list_tasks':
            try:
                rows=json.loads(result)
                if rows: st.dataframe(rows,hide_index=True)
                else: st.caption('No tasks yet.')
            except ValueError: st.text(result)
        else: st.text(result)
        with st.expander('Technical details'):
            st.json({'action':name,'arguments':args,'result':result})

st.set_page_config(page_title='ActionPilot V2 | Operations', page_icon='⚡', layout='wide')
if 'storage' not in st.session_state:
    st.session_state.storage = tempfile.TemporaryDirectory(prefix='actionpilot-v2-')
root = Path(st.session_state.storage.name)
db.SESSION_DB.set(root/'agent.db'); db.init_db()
workspace = root/'workspace'
for name, value in [('pending', None), ('history', []), ('request', '')]:
    if name not in st.session_state: st.session_state[name] = value
st.markdown('''<style>
.block-container {max-width: 880px; padding-top: 3.2rem; padding-bottom: 5rem;}
[data-testid="stHeader"] {background:#faf8f4;}
[data-testid="stSidebar"] {border-right:1px solid #e8e4da;}
.ap-intro {text-align:center; padding:28px 0 20px;}
.ap-intro svg {display:block; margin:0 auto 16px;}
.ap-intro h1 {font-family:Georgia,serif; font-size:clamp(30px,5vw,46px); font-weight:400; letter-spacing:-1.6px; color:#343c32; padding:0;}
.ap-intro p {color:#64685e; max-width:480px; margin:12px auto; font-size:16px; line-height:1.65;}
.ap-brand {font-size:12px; letter-spacing:1.6px; color:#64685e;}
.ap-section {font-size:12px; color:#63725c; letter-spacing:1px; margin-top:18px;}
.stButton button,[data-testid="stFormSubmitButton"] button,.stDownloadButton button {border-radius:22px; min-height:44px;}
[data-testid="stForm"] {border:1px solid #e4e0d6; border-radius:24px; padding:22px; background:#fffefa;}
[data-testid="stTextArea"] textarea {line-height:1.65; font-size:16px;}
.stTabs [data-baseweb="tab-list"] {gap:24px;}
.stTabs [data-baseweb="tab"] {height:48px;}
.ap-empty {padding:12px 0 20px; color:#64685e; line-height:1.6;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:18px;}
</style><div class="ap-intro"><svg width="64" height="64" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="30" fill="#e8eddf"/><path d="M32 48V24 M32 35C14 35 13 18 13 18C29 18 32 28 32 35 M32 28C32 15 48 12 51 13C50 26 41 30 32 28" fill="none" stroke="#657b59" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg><div class="ap-brand">ACTIONPILOT V2 · YOUR PERSONAL WORKSPACE</div><h1>What can we take off your plate?</h1><p>Tell me what you need to get done. I'll put together a plan, and you decide when to run it.</p></div>''', unsafe_allow_html=True)
with st.sidebar:
    st.markdown('### ActionPilot / Settings')
    key=os.getenv('OPENAI_API_KEY','')
    try: key=st.secrets.get('OPENAI_API_KEY',key)
    except Exception: pass
    api_key=key
    model=st.selectbox('Planning model',['gpt-4o-mini','gpt-4.1-mini'])
    st.caption('AI service ready' if api_key else 'AI service not configured')
    st.divider()
    st.markdown('**Execution policy**')
    st.markdown('✓ Validated commands only\n\n✓ Human approval for every plan\n\n✓ Extra authorization for deletion\n\n✓ Session-isolated workspace')
    st.caption('Files, tasks and audit records are temporary.')

tasks=db.get_tasks()
files=[p for p in sorted(workspace.iterdir()) if p.is_file() and not p.is_symlink()] if workspace.exists() else []
console, assets, audit = st.tabs(['Home','Your workspace','Activity'])
with console:
    with st.container():
        st.caption('Start with an idea, or try one of these examples.')
        examples={'Task + note + math':'Create a high priority task called Study, save a note called review with content Exam Friday, and calculate 25*4.', 'Weather lookup':'Get current weather at latitude 34.05 and longitude -118.24.', 'List files':'List my workspace files.'}
        def choose_example():
            if st.session_state.example in examples: st.session_state.request=examples[st.session_state.example]
        st.selectbox('Quick-start workflows',['Choose an example',*examples],key='example',on_change=choose_example,disabled=bool(st.session_state.pending))
        with st.form('mission'):
            prompt=st.text_area('Describe your workflow',key='request',height=150,max_chars=4000,disabled=bool(st.session_state.pending))
            submit=st.form_submit_button('Prepare my plan',type='primary',use_container_width=True,disabled=bool(st.session_state.pending))
        if submit and prompt.strip():
            st.session_state.history.append(('user',prompt))
            try:
                if not api_key: raise ValueError('AI service is not configured. Contact the app administrator.')
                with st.spinner('Planning actions…'): plan=ActionPilot(api_key,model).plan(prompt)
                st.session_state.history.append(('assistant',plan['message']))
                db.log('plan','Validated '+str(len(plan['actions']))+' actions')
                if plan['actions']:
                    st.session_state.pop('delete_approval',None)
                    st.session_state.pending=plan['actions']
            except RateLimitError: st.session_state.history.append(('assistant','Rate limit or quota reached after retries. Check billing or try again later.')); db.log('plan','FAILED: rate limit')
            except AuthenticationError: st.session_state.history.append(('assistant','AI service authentication failed. Contact the app administrator.')); db.log('plan','FAILED: authentication')
            except (APIConnectionError,APIError): st.session_state.history.append(('assistant','API unavailable. Try again later.')); db.log('plan','FAILED: API')
            except Exception as e: st.session_state.history.append(('assistant','Planning failed: '+str(e)[:200])); db.log('plan','FAILED: validation or setup')
            st.rerun()
    with st.container():
        st.markdown('<div class="ap-section">02 · Review together</div>',unsafe_allow_html=True)
        st.subheader('Ready when you are')
        actions=st.session_state.pending
        if not actions:
            st.markdown('<div class="ap-empty">Once you send a request, you can review each step here before anything runs.</div>',unsafe_allow_html=True)
        else:
            st.caption(f'{len(actions)} validated operations awaiting approval')
            for i,a in enumerate(actions,1):
                with st.expander(f'{i:02d}  /  {a["name"].replace("_"," ").title()}',expanded=True):
                    for field,value in a['arguments'].items():
                        st.caption(field.replace('_',' ').title())
                        st.text(str(value))
            with st.expander('Raw JSON plan'): st.json(actions)
            destructive=any(a['name'] in DESTRUCTIVE for a in actions)
            approved=st.checkbox('I explicitly authorize the listed deletions',key='delete_approval') if destructive else True
            c,d=st.columns(2)
            if c.button('Execute plan',type='primary',disabled=not approved,use_container_width=True):
                st.session_state.pending=None
                results=[]
                for i,a in enumerate(actions,1):
                    try:
                        result=execute_action(a['name'],a['arguments'],confirmed=approved,workspace=workspace)
                        results.append(dict(name=a['name'],args=a['arguments'],result=result,ok=True))
                    except Exception as e:
                        results.append(dict(name=a['name'],args=a['arguments'],result=str(e),ok=False)); db.log('plan','Stopped after failure'); break
                st.session_state.history.append(('results',{'items':results,'total':len(actions)})); st.rerun()
            if d.button('Cancel plan',use_container_width=True):
                st.session_state.pending=None; db.log('plan','Cancelled by user'); st.rerun()
    st.divider()
    st.markdown('<div class="ap-section">03 · What happened</div>',unsafe_allow_html=True)
    st.subheader('Your recent activity')
    if not st.session_state.history: st.caption('Planning messages and execution results will appear here.')
    for role,content in reversed(st.session_state.history):
        if role == 'results':
            count=sum(item['ok'] for item in content['items'])
            st.markdown('**Workflow completed**' if count==content['total'] else '**Workflow stopped**')
            st.caption(f"{count} of {content['total']} actions completed successfully")
            for item in content['items']: show_result(item)
            continue
        with st.container(border=True):
            st.caption('YOUR REQUEST' if role=='user' else 'AGENT OUTPUT')
            st.text(content)
with assets:
    st.caption(f"{sum(t['status']=='open' for t in tasks)} open tasks · {sum(t['status']=='completed' for t in tasks)} completed · {len(files)} files")
    st.subheader('Task database')
    if tasks: st.dataframe([{k:t[k] for k in ('id','title','priority','status')} for t in tasks],hide_index=True,use_container_width=True)
    else: st.info('No tasks yet.')
    st.subheader('Workspace files')
    if not files: st.caption('No files yet.')
    for p in files: st.download_button(p.name,p.read_bytes(),file_name=p.name,key='file_'+p.name)
with audit:
    st.subheader('Execution audit trail')
    st.caption('Most recent 30 activity records · UTC · Current session')
    st.dataframe(db.get_recent_activity(30),hide_index=True,use_container_width=True)
