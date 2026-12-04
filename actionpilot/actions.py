import ast, operator, math, json, urllib.request, urllib.parse
from pathlib import Path
from . import db

WORKSPACE = Path(__file__).resolve().parent.parent / 'workspace'
SCHEMA = {
 'create_task':({'title':str},{'description':str,'priority':str}), 'list_tasks':({},{}),
 'complete_task':({'task_id':int},{}), 'update_task':({'task_id':int},{'title':str,'description':str,'priority':str}),
 'delete_task':({'task_id':int},{}), 'create_note':({'filename':str,'content':str},{}),
 'read_file':({'filename':str},{}), 'delete_file':({'filename':str},{}), 'list_files':({},{}),
 'calculate':({'expression':str},{}), 'weather':({'latitude':float,'longitude':float},{})}
DESTRUCTIVE={'delete_task','delete_file'}

def safe_path(filename, workspace=WORKSPACE):
    if not filename or filename in {'.','..'} or '/' in filename or '\\' in filename or len(filename)>120 or filename.startswith('.'):
        raise ValueError('Use a simple, non-hidden filename.')
    path=workspace / filename
    if path.is_symlink() or path.resolve().parent != workspace.resolve(): raise ValueError('Unsafe file path.')
    return path

def validate(name,args):
    if name not in SCHEMA or not isinstance(args,dict): raise ValueError('Unsupported action or invalid arguments.')
    required, optional=SCHEMA[name]; fields=required|optional
    if not required.keys() <= args.keys() or not args.keys() <= fields.keys(): raise ValueError('Missing or unexpected arguments.')
    for k,v in args.items():
        t=fields[k]
        if not (type(v) is t or (t is float and type(v) is int)): raise ValueError(f'Invalid type for {k}.')
        if isinstance(v,str) and len(v)>20000: raise ValueError('Text too long.')
    if 'priority' in args and args['priority'] not in {'low','medium','high'}: raise ValueError('Invalid priority.')
    if 'task_id' in args and not 0<args['task_id']<2**63: raise ValueError('Invalid task ID.')
    if 'title' in args and not args['title'].strip(): raise ValueError('Title required.')
    if 'filename' in args: safe_path(args['filename'])
    if name=='weather' and not (-90<=args['latitude']<=90 and -180<=args['longitude']<=180): raise ValueError('Invalid coordinates.')

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow}
def calculate(expression):
    if len(expression)>200: raise ValueError('Expression too long.')
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float): result=n.value
        elif isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub): result=visit(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
        elif isinstance(n,ast.BinOp) and type(n.op) in OPS:
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Pow) and abs(b)>12: raise ValueError('Exponent too large.')
            result=OPS[type(n.op)](a,b)
        else: raise ValueError('Only arithmetic is supported.')
        if type(result) not in (int,float) or abs(result)>1e100 or not math.isfinite(result): raise ValueError('Result out of range.')
        return result
    return visit(ast.parse(expression,mode='eval').body)

def execute_action(name,args,*,confirmed=False,workspace=WORKSPACE):
    try:
        validate(name,args)
        if name in DESTRUCTIVE and not confirmed: raise ValueError('Explicit confirmation required.')
        result=_execute(name,args,workspace)
        db.log(name,'SUCCESS: '+result[:250]); return result
    except Exception as exc:
        db.log(str(name),'FAILED: '+str(exc)[:250]); raise

def _execute(name,a,workspace):
    if name=='create_task': return f"Created task #{db.create_task(a['title'],a.get('description',''),a.get('priority','medium'))}: {a['title']}"
    if name=='list_tasks': return json.dumps(db.get_tasks(),indent=2)
    if name in {'complete_task','update_task','delete_task'}:
        i=a['task_id']
        if name=='delete_task': ok=db.delete_task(i)
        elif name=='complete_task': ok=db.update_task(i,status='completed')
        else: ok=db.update_task(i,**{k:v for k,v in a.items() if k!='task_id'})
        if not ok: raise ValueError('Task not found.')
        return f'{name}: task #{i} succeeded.'
    if name=='calculate': return f"{a['expression']} = {calculate(a['expression'])}"
    if name=='weather':
        url='https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode({'latitude':a['latitude'],'longitude':a['longitude'],'current':'temperature_2m,wind_speed_10m','temperature_unit':'fahrenheit','wind_speed_unit':'mph'})
        with urllib.request.urlopen(url,timeout=10) as response: data=json.loads(response.read(100000))
        return 'Open-Meteo current weather: '+json.dumps(data['current'])+' Units: '+json.dumps(data['current_units'])
    workspace.mkdir(parents=True,exist_ok=True)
    if name=='list_files': return '\n'.join(sorted(p.name for p in workspace.iterdir() if p.is_file() and not p.is_symlink())) or 'No files.'
    filename=a['filename']
    if name=='create_note' and not filename.endswith('.md'): filename+='.md'
    p=safe_path(filename,workspace)
    if name=='create_note':
        with p.open('x',encoding='utf-8') as f: f.write(a['content'])
        return f'Saved {p.name}'
    if not p.is_file(): raise ValueError('File not found.')
    if name=='delete_file': p.unlink(); return f'Deleted {p.name}'
    if p.stat().st_size>100000: raise ValueError('File too large.')
    return p.read_text(encoding='utf-8')
