# Lab 2 - Fan-out / fan-in 

## 1. Requisitos
Configura el secreto como indica README. 

## 2. Ejecutar
Ahora trasladamos la coordinación al runtime de GitHub Actions. El integrador espera dos resultados independientes.

1. En Actions selecciona **Multiagent fan-out fan-in**, Run workflow, rama main. 

> Alternativa CLI:

```bash
gh workflow run orchestrate.yml --ref main
gh run list --workflow orchestrate.yml --limit 5
```

El workflow solo lee el repositorio y crea artefactos.

2. Abre el run correspondiente. 

3. Observa que `analysis` y `risk` no tienen dependencias entre ellos, y `merge_plan` tiene `needs: [analysis, risk]`. Pueden coincidir en tiempo si hay runners disponibles. No se garantiza simultaneidad exacta.

## 3. Inspeccionar

1. Abre los logs de cada job. 

2. Al terminar, descarga los artefactos `analysis`, `risk` e `integrated` desde el resumen del run o con `gh run download RUN_ID --dir evidence` (sustituye RUN_ID). 

3. Compara `analista.json`, `riesgos.json` y `plan.json`.

4. Verifica `workflow_run`, `commit`, `task_id` y `hash` del código base. 

5. Inspecciona los eventos y comprueba que los padres (elemento `parent`) del integrador corresponden a los spans de los especialistas. 

6. Comprueba que el plan contiene criterios de aceptación y riesgos. Una salida JSON válida no garantiza un plan correcto: revisa su contenido.