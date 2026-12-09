# Lab 1 - Especialización y delegación

## 1. Inspección

1. Abre `.github/agents`. 

2. Compara `analista`, `implementador`, `revisor` y `orquestador`. 

¿Qué entregable produce cada uno? 

Los tres especialistas tienen herramientas de lectura, el orquestador conserva la capacidad de delegar. No le concedas aprobación global de herramientas.

Cada especialista recibe un objetivo y entrega evidencia. 

Veamos primero delegación dinámica (vía Copilot Chat y Copilot CLI) y después una secuencia impuesta (sólo Python).

## 2. Delegación en Copilot Chat

1. Abre el archivo `tickets.py`.

2. Inicia una nueva conversación en GitHub Copilot Chat.

3. Agrega el archivo abierto como contexto.

4. Selecciona el agente `orquestador`.

5. Pega el siguiente prompt

```text
Para T-42, cerrar un ticket debe establecer closed=True y ser idempotente. No edites archivos ni ejecutes comandos. Presenta qué agente realizó cada tarea. 
```

6. Da clic en Enviar.

7. Revisa la ejecución y comprueba que el agente orquestador ha delegado la tarea a 3 subagentes. No basta con revisar el resumen, despliega los detalles, da clic en la conversación del subagente para comprobar la delegación.

## 2. Delegación nativa

1. Desde la raíz ejecuta `copilot --model auto`.

2. Selecciona `/agent` y elige orquestador 

    > Alternativa: Desde el inicio tambien puedes usar el comando `copilot --model auto --agent orquestador`). 

3. Escribe `@tickets.py` para agregar el archivo como contexto 

4. A continuación, escribe este prompt y presiona Enter para enviarlo:

```text
Para T-42, cerrar un ticket debe establecer closed=True y ser idempotente. No edites archivos ni ejecutes comandos. Presenta qué agente realizó cada tarea. 
```

5. Observa las invocaciones a subagentes, no solo el resumen (necesitarás dar clic en el mensaje que menciona a los subagentes para ver el detalle). 

6. Sal de CLI con `quit`.

## 3. Orquestación explícita

```bash
python demo.py team
```

- El script llama a tres perfiles en secuencia, con `--agent`, y pasa el resultado JSON de cada agente al siguiente. 

- El trabajo realizado genera artefactos de salida, `analysis.json`, `implementation.json`, `review.json`, los prompts y `events.jsonl`. 

- Comprueba que cada registro se refiere a T-42 (Ticket 42). 

- Abre el prompt del revisor y verifica que contiene los requisitos y el código propuesto. Observa los identificadores de padres. 

- No se aplica el código generado. 

- Revisa si la recomendación cumple la idempotencia.

- Si una llamada falla, examina el archivo único `<rol>-<span>.json` y el evento error. 

- Cada reintento crea un directorio nuevo.

## 4. Preguntas

<details>
<summary>¿Qué diferencia existe entre la delegación nativa y la secuencia explícita?</summary> 

La primera depende de la decisión del modelo, mientras que la segunda impone las dependencias desde el runtime. 
</details>

