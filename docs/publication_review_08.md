# E08 · Revisión previa a la publicación

**E08 PASS · Repositorio privado.** ChatGPT Web aprobó la revisión técnica y documental. El titular eligió MIT para su trabajo. La revisión previa a un cambio de visibilidad cubre también los datos de autoría, el historial y las evidencias que expondría GitHub.

[Portada](../README.md) · [Informe de revisión](portfolio_review_08.md) · [Control de archivos](../tools/check_repository.py)

## Derechos y procedencia

| Material | Evidencia | Tratamiento propuesto |
|---|---|---|
| Datos sintéticos vigentes | [Insurance Sample Database](https://databasesample.com/datasets/insurance-sample-database), v2, 100K. El proveedor declara [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) y describe el servicio en sus [términos](https://databasesample.com/terms-of-service). | Conservar la referencia a la edición y a la huella de entrada. El paquete contiene código, contratos y resultados agregados. La fuente se obtiene por separado. |
| Perfil histórico de E00 | GenerateRealData, [Synthetic Auto Insurance Policies and Claims](https://www.kaggle.com/datasets/generaterealdata/synthetic-auto-insurance-claims), v1. La memoria registró [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) según Kaggle. [Referencia de controles](https://github.com/generaterealdata/synthetic-datasets/blob/67f648cd463541f24914ef8a02857741cae10c37/auto-insurance-claims/checks.sql). | E00 documenta la evaluación preliminar de seis archivos. Se conserva el crédito y la procedencia. El modelo desplegado utiliza la fuente posterior de E01. Si se comparte una adaptación del material previo, revisar la atribución e identificar los cambios. |
| Código, diagramas y documentación propios | [MIT](../LICENSE) · Copyright © 2026 Matías Maher. | Al distribuir copias o partes sustanciales, incluir el aviso de copyright y el permiso de la licencia. |
| Herramientas de CI | [Dependencias fijadas](../requirements-test.txt) y [acciones fijadas por revisión](../.github/workflows/ci.yml). | La copia incluye referencias e instrucciones de instalación. Cada componente mantiene su licencia. Ante una distribución de librerías o ejecutables, revisar los avisos de las versiones distribuidas. |

La licencia [MIT](https://opensource.org/license/mit) se aplica a las contribuciones propias. Los datos, las herramientas y las referencias externas conservan sus términos y atribuciones. El titular figura en el archivo de licencia y en el README. [Guía de licencias de GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)

## Qué se revisó

| Superficie | Método y resultado |
|---|---|
| Rama `main` en `332b019` | Se contrastaron HEAD y la referencia local `origin/main`. Se inspeccionaron seis commits, 53 rutas históricas y 71 contenidos únicos mediante inventario Git, lista de rutas admitidas y búsqueda por patrones. Se revisaron también mensajes, nombres de archivo y metadatos de autoría. |
| Identidad | Las doce entradas de autor y committer usan el correo de privacidad de GitHub aprobado. El nombre de la cuenta y la autoría siguen siendo vinculables al perfil. Los documentos de continuidad contienen decisiones internas y referencias de desarrollo. Esta revisión generaliza las rutas locales de esos documentos. Los commits anteriores conservan menciones de carpetas de trabajo. |
| Contenido | Se buscaron credenciales, correos personales, ubicaciones privadas, identificadores de infraestructura, datos en bruto, archivos de entorno, claves y evidencias operativas. Los candidatos por cifras largas corresponden a pruebas de límites numéricos. Las líneas de cotejo de E06 contienen estados agregados por tarea. Quedaron cero hallazgos sensibles pendientes en el alcance revisado. |
| Metadatos locales | El reflog conserva referencias anteriores a la corrección de autoría que quedan fuera de la historia alcanzable por las referencias revisadas. Conservar en privado los respaldos y el directorio `.git`. La distribución se construye por lista explícita de archivos. |
| GitHub Actions | La ejecución de E07 terminó en éxito. Se inspeccionaron sus pasos y el log disponible. Se observaron referencias normales al repositorio y al runner. La consulta de artefactos de esa ejecución informó cero. Las cifras agregadas se documentan en el [cierre E07](testing_review_07.md). |

**Límites de la auditoría.** El análisis por patrones puede omitir cadenas desconocidas. La historia alcanzable desde la rama revisada, los reflogs privados y la información que almacena GitHub tienen alcances distintos. La revisión de una ejecución de Actions cubre exclusivamente la evidencia accesible de ese run. La ausencia de alertas describe el material inspeccionado.

## Cierre local de E08

El inventario candidato incluye 57 archivos. La excepción nueva se restringe a `LICENSE` en la raíz. El control aplica las mismas reglas de tamaño, codificación, contenido y credenciales al texto MIT. La [prueba de rutas](../tests/test_ci_assets.py) comprueba la ruta admitida y rechaza copias anidadas, extensiones adicionales y el nombre en minúsculas.

La auditoría contrasta las versiones históricas, los metadatos de los commits y el contenido de cada archivo del índice. La referencia de integridad es el ZIP aprobado por ChatGPT Web. Los notebooks, las definiciones de Jobs y los valores de las huellas se comparan también con la revisión de E07. [Resultados del cierre](portfolio_review_08.md#cierre-local)

## Controles antes de cambiar la visibilidad

1. Revisar el nombre de autor visible, las referencias a carpetas antiguas, las instrucciones de continuidad y la conservación de atribuciones. Si se decide retirar información histórica, evaluar por separado cualquier corrección del historial.
2. Revisar las ramas y etiquetas que se expondrían, las conversaciones, los logs y los artefactos retenidos. GitHub indica que la actividad y los logs de Actions se hacen públicos al cambiar la visibilidad. [Consecuencias del cambio](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)
3. Repetir con la revisión candidata los controles siguientes y comparar el inventario contra cada versión anterior. El primer comando revisa el árbol candidato. Los comandos Git enumeran su historia para la inspección complementaria. La [guía E07](testing_review_07.md) describe cómo comprobar la suite y el entorno limpio.

```bash
python -I -B -X utf8 tools/check_repository.py
git status --short --branch
git diff --check
git diff --cached --check
git log --format="%h %s" main
git rev-list --objects main --no-object-names
```

4. Obtener autorización específica antes de publicar. E07 acredita la CI de la revisión indicada y E08 registra la aprobación del portfolio. El cambio de visibilidad sigue pendiente de autorización.
