"""GH-600: orquestación explícita, evidencias y arbitraje."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parent
ISSUE = 'T-42: al cerrar un ticket debe quedar closed=True. Repetir el cierre debe ser idempotente. No cambiar la firma.'
BASE = 'def close(ticket):\n    ticket["closed"] = False\n    return ticket\n'

GOOD = BASE.replace('= False', '= True')
BAD = BASE.replace('= False', '= not ticket["closed"]')

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def redact(s):
    for key in ('COPILOT_GITHUB_TOKEN', 'GH_TOKEN', 'GITHUB_TOKEN'):
        val = os.environ.get(key)
        
        if val:
            s = s.replace(val, '[REDACTED]')
    
    return s

def event(out, **fields):
    with (out / 'events.jsonl').open('a', encoding='utf-8') as f:
        payload = {
            'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'run_id': out.name,
            'workflow_run': os.getenv('GITHUB_RUN_ID'),
            **fields,
        }

        f.write(json.dumps(payload, ensure_ascii=False) + '\n')

def parse(text):
    text = text.strip()

    if text.startswith('```') and text.endswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    
    obj = json.loads(text)
    
    if not isinstance(obj, dict):
        raise ValueError('Se requiere un objeto JSON')
    
    return obj

def call(out, role, task, parents=()):
    span = uuid.uuid4().hex[:12]
    prompt = f'Tarea común: {ISSUE}\nCódigo base:\n{BASE}\n{task}\nDevuelve únicamente un objeto JSON válido, sin markdown. No ejecutes comandos ni edites archivos.'
    artifact = out / f'{role}-{span}.json'
    record = {'prompt': prompt, 'parents': parents}
    
    save(artifact, record)
    
    event(out, event='start', span=span, role=role, parents=parents)
    
    start = time.monotonic()
    
    cmd = [
        'copilot',
        '--agent',
        role,
        '-p',
        prompt,
        '-s',
        '--no-ask-user',
        '--available-tools=view',
        '--no-auto-update',
        '--model',
        'auto',
    ]

    if os.getenv('COPILOT_MODEL'):
        cmd += ['--model', os.environ['COPILOT_MODEL']]
    try:
        p = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
            encoding='utf-8',
            errors='replace',
        )
        
        raw = redact(p.stdout)
        record.update({'stdout': raw, 'stderr': redact(p.stderr), 'exit_code': p.returncode})
        save(artifact, record)
        
        if p.returncode:
            raise RuntimeError(f'Copilot exit {p.returncode}; consulte {artifact.name}')
        
        obj = parse(raw)
        
        event(out, event='end', span=span, role=role, seconds=round(time.monotonic()-start, 3), status='ok')
        
        return {
            'role': role,
            'span': span,
            'task_id': 'T-42',
            'base_sha256': hashlib.sha256(BASE.encode()).hexdigest(),
            'commit': os.getenv('GITHUB_SHA'),
            'workflow_run': os.getenv('GITHUB_RUN_ID'),
            'result': obj,
        }
    except Exception as e:
        event(out, event='error', span=span, role=role, seconds=round(time.monotonic()-start, 3), error=redact(str(e)))
        
        raise

def require(obj, keys):
    for key in keys:
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            raise ValueError(f'Campo inválido: {key}')
    return obj

def team(out):
    a = call(out, 'analista', 'Identifica criterios de aceptación. JSON: {"requirements":"..."}')
    
    require(a['result'], ['requirements'])
    save(out/'analysis.json', a)

    implementation_task = (
        'Usa este handoff: '
        + json.dumps(a['result'], ensure_ascii=False)
        + '\nPropón código completo de close en JSON {"code":"...","reason":"..."}.'
    )

    b = call(out, 'implementador', implementation_task, [a['span']])
    
    require(b['result'], ['code', 'reason'])
    save(out/'implementation.json', b)

    review_task = (
        'Revisa requisitos y propuesta: '
        + json.dumps([a['result'], b['result']], ensure_ascii=False)
        + '\nJSON {"review":"...","recommendation":"..."}'
    )

    c = call(out, 'revisor', review_task, [a['span'], b['span']])
    
    require(c['result'], ['review', 'recommendation'])
    save(out/'review.json', c)
    
    print('Handoffs:', out, '\n', json.dumps(c, ensure_ascii=False, indent=2))

def specialist(out, role):
    field = 'requirements' if role == 'analista' else 'risks'
    r = call(out, role, f'Analiza tu especialidad y devuelve JSON {{"{field}":"..."}}')
    
    require(r['result'], [field])
    save(out/f'{role}.json', r)

def integrate(out, inputs):
    a, b = [load(p) for p in inputs]
    
    for r, role, field in [
        (a, 'analista', 'requirements'),
        (b, 'riesgos', 'risks'),
    ]:
        if r['role'] != role or r['task_id'] != 'T-42' or r['base_sha256'] != hashlib.sha256(BASE.encode()).hexdigest():
            raise ValueError('Handoff incompatible')
        
        if os.getenv('GITHUB_SHA') and (r['commit'] != os.getenv('GITHUB_SHA') or r['workflow_run'] != os.getenv('GITHUB_RUN_ID')):
            raise ValueError('Artefacto de otra ejecución o commit')
        
        require(r['result'], [field])
    
    integration_task = (
        'Consolida ambos handoffs: '
        + json.dumps([a['result'], b['result']], ensure_ascii=False)
        + '\nJSON {"plan":"...","checks":"..."}'
    )

    r = call(out, 'integrador', integration_task, [a['span'], b['span']])
    
    require(r['result'], ['plan', 'checks'])
    save(out/'plan.json', r)
    
    print(json.dumps(r, ensure_ascii=False, indent=2))

# No ejecutamos código generado arbitrariamente. El árbitro solo acepta dos
# alternativas conocidas y ejecuta pruebas reales sobre esas implementaciones.
def git(cwd, *args, check=True):
    return subprocess.run(
        ['git', *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check,
    )

TEST = '''import unittest
from tickets import close
class Contract(unittest.TestCase):
    def test_close(self):
        self.assertTrue(close({'closed':False})['closed'])
    def test_idempotence(self):
        t = {'closed': False}
        close(t)
        close(t)
        self.assertTrue(t['closed'])
if __name__ == '__main__': 
    unittest.main()
'''

def conflict(out, fixture=False):
    proposals = []
    
    for role, option in [('implementador','set_true'),('alternativo','toggle')]:
        if fixture:
            proposals.append({'role':role,'result':{'choice':option,'reason':'Fixture didáctico; no es IA'}})
        else:
            comparison_task = (
                f'Compara alternativas set_true: {GOOD!r}; toggle: {BAD!r}. '
                f'Examina específicamente {option}, explica sus riesgos. '
                'JSON {{"choice":"set_true o toggle","reason":"..."}}.'
            )

            proposals.append(call(out, role, comparison_task))
    
    save(out/'proposals.json', proposals)
    
    # El conflicto reproducible se construye con ambas alternativas, incluso si
    # los modelos coinciden. No se atribuye el código fijo al modelo.
    
    repo = out/'git-sandbox'
    repo.mkdir()
    
    git(repo, 'init', '-b', 'main')
    git(repo, 'config', 'user.name', 'GH600 Lab')
    git(repo, 'config', 'user.email', 'lab@example.invalid')
    git(repo, 'config', 'commit.gpgsign', 'false')
    
    (repo/'tickets.py').write_text(BASE)
    (repo/'test_contract.py').write_text(TEST)
    
    git(repo, 'add', '.')
    git(repo, 'commit', '-m', 'Base T-42')
    
    base = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    results = {}
    
    for branch, code in [('agent-a', GOOD), ('agent-b', BAD)]:
        git(repo, 'switch', '-c', branch, base)
        (repo/'tickets.py').write_text(code)
        
        git(repo, 'add', 'tickets.py')
        git(repo, 'commit', '-m', branch)
        
        p = subprocess.run(
            [os.sys.executable, '-m', 'unittest', '-v'],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        results[branch] = {
            'passed': p.returncode == 0,
            'output': p.stdout + p.stderr,
            'commit': git(repo, 'rev-parse', 'HEAD').stdout.strip(),
        }
        
        event(out, event='tests', branch=branch, **results[branch])
    git(repo, 'switch', 'agent-a')
    
    merge = git(repo, 'merge', '--no-edit', 'agent-b', check=False)
    status = git(repo, 'status', '--porcelain').stdout
    
    evidence = {
        'base': base,
        'merge_exit': merge.returncode,
        'merge_output': merge.stdout + merge.stderr,
        'status': status,
        'tests': results,
        'source': 'alternativas fijas didácticas',
        'ai_proposals': not fixture,
    }
    
    save(out/'conflict.json', evidence)
    
    if merge.returncode==0 or 'UU tickets.py' not in status:
        raise RuntimeError('No se reprodujo el conflicto previsto')
    
    git(repo,'merge','--abort')
    
    winners = [b for b,v in results.items() if v['passed']]
    
    decision = {
        'decision': 'accept' if len(winners) == 1 else 'escalate',
        'winner': winners[0] if len(winners) == 1 else None,
        'reason': 'Solo se acepta una alternativa que cumple todas las pruebas; no se hace push.',
    }
    
    if decision['winner']:
        git(repo, 'switch', 'main')
        git(repo, 'merge', '--ff-only', decision['winner'])
    
    save(out/'decision.json', decision)
    event(out, event='arbitration', **decision)
    
    print(json.dumps(decision, ensure_ascii=False, indent=2))
    print('Evidencias:', out)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)

    subparsers = parser.add_subparsers(dest='command', required=True)
    subparsers.add_parser('team')

    specialist_parser = subparsers.add_parser('specialist')
    specialist_parser.add_argument(
        'role',
        choices=['analista', 'riesgos'],
    )

    integrate_parser = subparsers.add_parser('integrate')
    integrate_parser.add_argument('analysis', type=Path)
    integrate_parser.add_argument('risks', type=Path)

    conflict_parser = subparsers.add_parser('conflict')
    conflict_parser.add_argument('--fixture', action='store_true')

    args = parser.parse_args()
    
    if args.out:
        out = args.out.resolve()
    else:
        out = ROOT/'runs'/f'{args.command}-{uuid.uuid4().hex[:8]}'
        out = out.resolve()
    
    out.mkdir(parents=True, exist_ok=False)

    print('Run:', out, flush=True)
    
    if args.command == 'team':
        team(out)
    elif args.command == 'specialist':
        specialist(out, args.role)
    elif args.command == 'integrate':
        integrate(out, [args.analysis, args.risks])
    else:
        conflict(out, args.fixture)

if __name__=='__main__': 
    main()
