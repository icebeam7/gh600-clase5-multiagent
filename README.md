# GH-600 - Clase 5 — Coordinación y orquestación multiagente

Repositorio independiente para una clase de dos horas. Escenario: T-42, cerrar un ticket debe ser idempotente. 

## Requisitos 

1. Python 3.11+, Git 2.28+, Node.js 24 y npm, VS Code, cuenta de GitHub con acceso a Copilot CLI y Actions. GitHub CLI `gh` para publicar y descargar artefactos.

2. Clona el repositorio, abre una terminal en `gh600-clase5` y ejecuta:

```bash
npm install -g @github/copilot
copilot --version
python -m venv .venv
```

3. Activar un entorno virtual: `source .venv/bin/activate` (Linux/macOS) o `.venv\Scripts\Activate.ps1` (PowerShell). 

4. En una sesión `copilot`, usa `/login` y verifica la autenticación. Desde la raíz, acepta la confianza del directorio. Sal de la sesión y ejecuta:

```bash
copilot --agent analista -p "Responde solamente OK" -s --no-ask-user --model auto
python -m unittest discover -s tests -v
```

5. Opcional: fija `COPILOT_MODEL` a un modelo disponible en tu cuenta. 

## Publicar en GitHub

1. Desde la raíz, inicia un repositorio nuevo:

```bash
git init -b main
git add .
git commit -m "GH600 clase 5"
gh auth login
gh repo create gh600-clase5 --private --source=. --remote=origin --push
```

2. Tal como lo has hecho en sesiones anteriores, crea `COPILOT_GITHUB_TOKEN` y asígnale un PAT fine-grained que tenga el permiso de cuenta Copilot Requests. 

3. Opcionalmente define la variable de repositorio `COPILOT_MODEL`. 

- El workflow solo se dispara manualmente y los jobs tienen permiso `contents: read`

- GitHub Actions y Copilot pueden consumir cuotas.

## Laboratorios
| Guía | Ejecución principal |
|---|---|---|
| [Lab 1](labs/01-delegacion.md) | `python demo.py team` |
| [Lab 2](labs/02-workflows.md) | Actions > Multiagent fan-out fan-in |
| [Lab 3](labs/03-conflictos.md) | `python demo.py conflict` |

## Arquitectura y alcance

- Los perfiles `.github/agents/*.agent.md` especializan instancias de Copilot. La delegación nativa es dinámica, no se garantiza.

- El script `team` usa llamadas explícitas y handoffs JSON. El agente implementador propone código, pero no se ejecuta código arbitrario generado por IA. 

- El lab 2 distribuye analista y riesgos en runners independientes y reúne sus informes. 

- El lab 3 recoge propuestas generadas por IA y reproduce por separado un conflicto Git determinista con dos alternativas conocidas. `--fixture` ejecuta únicamente ese mecanismo local, sin IA.

- La carpeta `runs/` conserva los prompts, stdout/stderr, eventos JSONL, identificadores de spans y padres, handoffs y decisiones. Son eventos de aplicación correlacionables, no OpenTelemetry ni trazas internas del modelo. 

- Los jobs comparten GITHUB_RUN_ID y commit

- El integrador rechaza artefactos incompatibles. Los resultados pueden variar. 

## Limpieza

- Revoca el PAT de laboratorio, elimina el secreto de Actions, elimina artefactos si ya no se necesitan y borra los directorios runs locales cuando hayas conservado las evidencias necesarias. 

- No publiques los sandboxes Git ni sus logs.

## Preguntas: 

- ¿Cuándo elegir secuencial en vez de paralelo? 

- ¿Qué garantiza `needs` en GitHub Actions? 

- ¿Por qué una rama no evita conflictos semánticos? 

- ¿Qué identifica la versión de un handoff? 

- ¿Cuándo escalar a una persona?

## Referencias
- https://learn.microsoft.com/es-mx/training/modules/multi-agent-systems-orchestration/
- https://github.com/skills/agent-orchestration-build-your-ai-dream-team
- https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/invoke-custom-agents
- https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli
- https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference
- https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/automate-with-actions
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs

