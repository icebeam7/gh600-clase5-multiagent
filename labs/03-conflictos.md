# Lab 3 - Conflictos, arbitraje y trazabilidad 

Dos cambios pueden ser incompatibles textual o funcionalmente. Las pruebas y la política de arbitraje deciden si podemos continuar

## 1. Propuestas de especialistas

1. Ejecuta el siguiente script. Se solicitan dos propuestas a Copilot: asignar true o invertir el valor.

```bash
python demo.py conflict
```

2. Abre `proposals.json` y compara los argumentos. 

Los agentes pueden coincidir. No se forza una discrepancia real del modelo. 

Para reproducir el conflicto Git, el script utiliza dos alternativas de código fijas y conocidas, separadas de las respuestas IA. 

## 2. Evidencias

1. Abre `conflict.json`. 

2. Comprueba `merge_exit` distinto de cero, `UU tickets.py` y resultados de pruebas. 

    - `agent-a` establece true y supera ambos tests
    - `agent-b` invierte el valor y falla idempotencia. 
    - El script aborta el merge conflictivo y aplica `fast-forward` a main solo si existe un único candidato válido. 
    - Todo ocurre en un repositorio Git aislado dentro de runs. No modifica tu repositorio de clase ni publica cambios.

3. Entra al directorio `git-sandbox` indicado por el script:

```bash
git log --all --graph --oneline
git diff agent-a agent-b -- tickets.py
python -m unittest -v
```

## 3. Reproducir visualmente

1. En ese sandbox, sobre main, ejecuta `git merge agent-b`. 

2. Inspecciona `git status` y `tickets.py` con sus marcadores de conflicto. 

3. Ejecuta `git merge --abort`. 

4. Verifica que `git status` queda limpio salvo posibles archivos de caché Python.

## 4. Arbitraje y trazabilidad 

1. Abre `decision.json` y `events.jsonl`. 

2. Relaciona el identificador de ejecución, los commits y las pruebas. 

Pregunta: ¿qué ocurre si ambas alternativas pasan o ambas fallan? 

La política del script es escalar, sin elegir arbitrariamente. 

En una aplicación real la decisión también debe considerar reglas del repositorio y aprobación humana. 

No confundas logs correlacionados con trazas distribuidas automáticas.
