# Estado del proyecto

## Sesion actual

- Sesion: 15 - Validación integral, documentación y defensa
- Estado: APROBADA
- Ultima actualizacion: 2026-12-12

## Cierre de Sesion 15

Objetivo: entregar una aplicación completa con trazabilidad y controles.

Estado obligatorio:

- Pruebas funcionales: 50 superadas.
- Prueba final limpia: 50 superadas tras separación runtime/development.
- Manifiestos: `requirements.txt` usa `requirements-runtime.txt` y añade solo pytest.
- Docker Scout final: 0 críticas, 0 altas, 0 medias, 0 bajas.
- HTTPS/proxy: PASS.
- Compose: PASS.
- Test final reservado: PASS, una única ejecución.
- MLP test: MAE 16212.73 EUR; RMSE 20104.05 EUR; R2 0.907813; bias 531.20 EUR.
- Remediacion: PyJWT, cryptography, setuptools, pytest y paquetes build fueron actualizados o retirados del runtime.
- Residuo: Perl-base permanece en Debian slim y Debian no publica parche para CVE-2026-148636; el runtime no incluye setuptools según pip freeze.
- Base final distroless:
  - imagen: gcr.io/distroless/python3-debian13:nonroot;
  - build: Python 3.13 slim como etapa de dependencias;
  - Docker Scout: 0 críticos, 0 altos, 0 medios, 0 bajos; 103 paquetes inspeccionados;
  - live/ready: PASS;
  - importaciones FastAPI/pandas/scikit-learn/psycopg/uvicorn: PASS.
  - worker distroless: iniciado y estable con entrypoint `/usr/bin/python3 worker.py`.
- Mejoras P0/P1:
  - identidad unificada con modo OIDC obligatorio;
  - access token Bearer y sesión opaca con MFA, roles y sub;
  - CSRF doble capa en importación, entrenamiento y predicción;
  - cancelación de trabajos con propiedad y rol analista;
  - interfaz con estado de autenticación y acciones deshabilitadas sin sesión;
  - catálogos ampliados para login/logout y estados de sesión;
  - colección Postman ampliada con auth, CSRF y cancelación.

Pendientes P0:

- Re-ejecutar E2E navegador real en HTTPS con la principal unificada y prueba A/B.
- Ejecutar instalación limpia sin borrar volúmenes existentes.
- Completar una aceptación independiente de Docker Scout; Perl-base requiere una decisión de base/versión.

Pendientes P2:

- CI/CD con SBOM y firma.
- OpenTelemetry y panel mínimo.
- Posible migración futura de Jinja2 a SPA, no implementada.

## Cierre de Sesion 14

Objetivo: desplegar HTTPS, secretos, limites y recuperacion comprobada.

Alcance ejecutado:

- Proxy Nginx HTTPS único en 127.0.0.1:18443.
- Bases, Redis, identidad y worker sin puertos publicados.
- Cabeceras HSTS, nosniff, frame denial, referrer y CSP.
- Limite de peticiones y tamaño 5 MB.
- Usuario no privilegiado y límites de recursos.
- Request_id y CSRF token.
- Copia app/identidad/storage.
- Restauración en contenedores temporales separados.

Evidencia ejecutada:

- `python -m pytest -q`: 46 pruebas superadas.
- HTTPS UI: 200.
- HTTPS discovery OIDC: issuer HTTPS correcto.
- Ready: 200.
- Solo proxy publicado; DB/Redis/Keycloak internos.
- Carga 50 peticiones: 39 respuestas 200 y 11 respuestas 503 por límite.
- Backup app: 10094 bytes.
- Backup identidad: 213825 bytes.
- Backup storage: 81920 bytes.
- Restauración temporal: 1 dataset, 298 tablas de identidad y 81920 bytes de storage.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesión 15.

## Cierre de Sesion 13

Objetivo: exigir segundo factor y verificar permisos sobre cada recurso.

Alcance ejecutado:

- Política TOTP HmacSHA1, seis dígitos, treinta segundos.
- Accion obligatoria CONFIGURE_TOTP en Keycloak.
- Rol analista asignado al usuario de prueba.
- Matriz lector/analista/administrador.
- Filtro owner_sub en consultas y predicciones.
- Auditoría de operaciones sin secretos.

Evidencia ejecutada:

- `python -m pytest -q`: 44 pruebas superadas.
- Keycloak mostró Mobile Authenticator Setup.
- Enrolamiento TOTP completado con código válido.
- Usuario requerido dejó requiredActions vacío después de enrolar.
- Rol live: analista.
- Prueba Ana/Bruno: acceso propio true y ajeno false.
- Ruta `/auth/me` sin sesión: 401.
- Tabla audit_events: presente.
- `/health/ready`: 200.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesión 14.

## Cierre de Sesion 12

Objetivo: sustituir identidad simulada por login real, sesion BFF y JWT validado.

Alcance ejecutado:

- Keycloak persistente con base de identidad separada.
- Realm ia-safe, cliente ia-web e audience ia-api.
- Authorization Code con PKCE S256.
- State y nonce almacenados por tiempo limitado en Redis.
- Exchange de código en backend.
- Cookie opaca HttpOnly con tokens en Redis.
- Validación JWKS de access/ID token por firma, issuer, audience y expiración.
- Ruta privada `/auth/me`.
- Pruebas negativas JWT.

Evidencia ejecutada:

- `python -m pytest -q`: 42 pruebas superadas.
- Discovery OIDC: issuer, authorization, token y JWKS válidos.
- Login real con usuario ficticio: PASS.
- Callback con código real: redirigió a `/ui/`.
- `/auth/me`: `authenticated=true` y sub válido.
- `/auth/me` sin sesión: 401.
- `/health/ready`: 200.
- MFA/TOTP completo permanece para Sesión 13.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesión 13.

## Cierre de Sesion 11

Objetivo: integrar una interfaz Python usable que explique resultados y estados.

Alcance ejecutado:

- Plantillas Jinja2 con HTML accesible.
- Formularios de importación, entrenamiento y predicción.
- Evitar doble envío mediante estado aria-busy.
- Tabla textual de métricas con unidades.
- CSS con foco visible y contraste.
- Catálogos es, en, ar y ja.
- Persistencia de idioma mediante cookie y dirección RTL para árabe.

Evidencia ejecutada:

- `python -m pytest -q`: 37 pruebas superadas.
- `/ui/`: HTML servido con tabla y formularios.
- Español LTR: PASS.
- Árabe RTL y cookie: PASS.
- Japonés: PASS.
- `/health/ready`: 200.
- Docker web/worker reconstruidos con Jinja2.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesión 12.

## Cierre de Sesion 10

Objetivo: exponer inferencia JSON/CSV sin romper el esquema de entrenamiento.

Alcance ejecutado:

- POST individual `/api/models/{id}/predict`.
- POST por lotes `/api/models/{id}/predict-csv`.
- Resolucion exclusiva de model_id server-owned.
- Validacion de columnas, tipos y lote atomico.
- Limites de bytes y filas.
- Respuesta con row_id, prediccion, unidades y version.
- OpenAPI con rutas de trabajo y prediccion.
- Coleccion y entorno Postman sin secretos.

Evidencia ejecutada:

- `python -m pytest -q`: 34 pruebas superadas.
- Prediccion JSON real: resultado 231908.98 EUR.
- Lote CSV real: dos filas, mismas posiciones y resultados.
- Columna ausente: HTTP 422.
- OpenAPI: rutas predict, predict-csv, training y jobs presentes.
- Postman collection/environment: JSON valido.
- `/health/ready`: 200.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 11.

## Cierre de Sesion 9

Objetivo: entrenar sin bloquear la web y conservar modelos de procedencia conocida.

Alcance ejecutado:

- Cola RQ con timeout de cinco minutos.
- Estados pendiente, ejecutando, completado, fallido y cancelado.
- Idempotencia por clave y propietario.
- Cuota maxima de tres trabajos activos.
- Registro interno de modelos y manifiesto.
- Guardado atomico de pipeline y hash SHA-256.
- Sin ruta de carga libre de joblib.

Evidencia ejecutada:

- `python -m pytest -q`: 31 pruebas superadas.
- Migracion 003 aplicada sin borrar datos.
- POST real produjo job pendiente y se completó.
- Repeticion con la misma clave devolvio el mismo UUID.
- Estado durable completado con tiempos.
- Fila del modelo registrada como completada.
- SHA-256 del artefacto coincide con el manifiesto.
- Búsqueda de `joblib.load`/`pickle.load` no encontró rutas.
- `/health/ready`: 200.

Correccion de vulnerabilidades posterior al cierre:

- Imagen base migrada a Python 3.13 slim.
- Paquetes OS actualizados en build.
- FastAPI 0.168.0 y Starlette 1.10.0.
- python-multipart 0.0.34, urllib3 2.8.0, setuptools 78.1.1 y msgpack 1.2.3.
- Pruebas: 31 superadas.
- Trabajo RQ posterior a upgrade: completado.
- Docker Scout: críticos 0; quedan altos pendientes, incluido Perl sin parche disponible y resultados que necesitan reindexado para confirmar paquetes corregidos.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 10.

## Cierre de Sesion 8

Objetivo: comparar modelos honestamente mediante validacion y diagnosticos.

Alcance ejecutado:

- Motor central MAE, MSE, RMSE, R2, Pearson y bias.
- Avisos para series constantes y muestra unica.
- Residuo definido como observado menos predicho.
- Histograma, Q-Q y puntos observado-predicho.
- Curva de aprendizaje.
- Busqueda aleatoria Ridge con 6 candidatos, 5 folds y semilla 42.
- Test final reservado; no consultado en busqueda ni seleccion.

Evidencia ejecutada:

- `python -m pytest -q`: 28 pruebas superadas.
- `python scripts/run_session8.py`: PASS.
- Mejor alpha: 0.042070539502879395.
- MAE validacion: 14602.66 EUR.
- RMSE: 18321.76 EUR.
- R2: 0.9181748971.
- Pearson: 0.9582144539.
- Bias: -11.57 EUR.
- Test reservado: 400 filas.
- Reconstruccion Docker: PASS.
- `/health/ready`: 200.

## Cierre de Sesion 7

Objetivo: incorporar familias sensibles al escalado y explicar sus diferencias.

Alcance ejecutado:

- KNeighborsRegressor con vecinos y pesos validados.
- SVR RBF con C, epsilon y gamma validados.
- MLPRegressor con arquitectura acotada y early stopping.
- Escalado del objetivo para SVR y MLP para evitar unidades euros en la optimización.
- Registro seguro de parámetros y convergencia.

Evidencia ejecutada:

- `python -m pytest -q`: 25 pruebas superadas.
- `python scripts/run_session7.py`: PASS.
- KNN RMSE 21617.82 EUR; R2 0.88609.
- SVR RMSE 20890.93 EUR; R2 0.89362.
- MLP RMSE 18846.72 EUR; R2 0.91342.
- Sin avisos de convergencia.
- Reconstrucción Docker: PASS.
- `/health/ready`: 200.

Incidencias corregidas:

- MLP entrenaba con objetivo sin escala y produjo R2 negativo.
- Se añadió StandardScaler al objetivo para SVR y MLP.
- Epsilon pasó de 1000 EUR a 0.1 en objetivo escalado.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 8.

## Cierre de Sesion 6

Objetivo: añadir modelos no lineales y observar sobreajuste y generalizacion.

Alcance ejecutado:

- DecisionTreeRegressor con profundidad y hoja limitadas.
- RandomForestRegressor con bagging y parametros acotados.
- GradientBoostingRegressor con learning rate y etapas acotadas.
- Registro seguro de parametros y rechazo de claves desconocidas.
- Comparacion con los mismos cinco folds de desarrollo.

Evidencia ejecutada:

- `python -m pytest -q`: 21 pruebas superadas.
- `python scripts/run_session6.py`: PASS.
- DecisionTree RMSE 26644.73 EUR; R2 0.82695.
- RandomForest RMSE 21144.20 EUR; R2 0.89102.
- GradientBoosting RMSE 19396.06 EUR; R2 0.90830.
- Reconstruccion Docker web/worker: PASS.
- `/health/ready`: 200.

Interpretacion:

- GradientBoosting supera a bosque y árbol individual en validacion.
- No se declara ganador final: falta test final y otros modelos.
- Los hiperparametros deben ajustarse, no asumir resultados universales.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 7.

## Cierre de Sesion 5

Objetivo: obtener una referencia y comparar modelos lineales regularizados.

Alcance ejecutado:

- Registro seguro de cinco estimadores.
- Validación con MAE, MSE, RMSE, R2 y bias firmado.
- Predicciones fuera de fold preservadas en el cálculo.
- Coeficientes y avisos de convergencia registrados.
- Parametros desconocidos, alpha y l1_ratio validados.

Evidencia ejecutada:

- `python -m pytest -q`: 17 pruebas superadas.
- `python scripts/run_session5.py`: PASS.
- Dummy RMSE: 64061.69 EUR; R2 -0.00034.
- Linear RMSE: 18321.76 EUR; R2 0.91817.
- Ridge RMSE: 18322.02 EUR; R2 0.91817.
- Lasso RMSE: 18954.94 EUR; R2 0.91242.
- ElasticNet RMSE: 63956.29 EUR; R2 0.00295.
- Convergencia: sin avisos en los cinco.

Interpretacion:

- Linear y Ridge empatan cerca del mejor resultado de validacion.
- Lasso conserva variables con coeficiente cero.
- ElasticNet con alpha=1000 queda excesivamente contraido.
- No se declara ganador final ni interpretación causal.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 6.

## Cierre de Sesion 4

Objetivo: construir una evaluacion sin fuga y una preparacion reproducible.

Alcance ejecutado:

- Informe EDA en JSON con distribuciones, ausentes y correlaciones.
- Separacion reproducible 1600 desarrollo y 400 test, semilla 42.
- Cinco folds KFold sobre desarrollo.
- Contrato de particion persistente.
- ColumnTransformer con imputacion, escalado y codificacion.
- Categorias desconocidas gestionadas por OneHotEncoder.
- Identificador `house_id` excluido de features.
- Pipeline encadenado y ajustado solo sobre desarrollo.

Evidencia ejecutada:

- `python -m pytest -q`: 12 pruebas superadas.
- `python scripts/run_session4.py`: PASS.
- Filas desarrollo: 1600.
- Filas test final: 400.
- Folds: 5.
- Matriz transformada: 400 x 8.
- Rebuild Docker web/worker: PASS.
- `/health/ready`: 200.

Incidencias corregidas:

- Script movido a la carpeta correcta.
- Prueba corregida para comparar `house_id` en vez de indices reseteados.
- Ejecucion corregida para incluir la raiz del proyecto en `sys.path`.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 5.

## Cierre de Sesion 3

Objetivo: importar tablas con validacion de estructura, limites y trazabilidad.

Alcance ejecutado:

- CSV sintético reproducible de 2000 viviendas.
- Diccionario de variables y unidades.
- Importador CSV con separador y decimal configurables.
- Limites de tamaño, filas y columnas.
- Validación de UTF-8, encabezados, objetivo y reglas semánticas.
- Hash SHA-256 y propietario server-owned.
- UUID interno y ruta privada.
- Exclusion por defecto de `house_id` de las features.
- Migracion 002 para metadatos de dataset.
- Respuestas Pydantic de importación y consulta.

Evidencia ejecutada:

- `python -m pytest -q`: 9 pruebas superadas.
- `docker compose up --build -d web worker`: PASS.
- Importación HTTP real: 2000 filas, 6 columnas y 46 ausentes en edad.
- Diccionario conservado y hash calculado.
- Consulta por UUID: PASS.
- `house_id` excluido de `feature_columns`.
- CSV negativo: HTTP 422 y sin aumento de metadatos.
- `/health/ready`: 200 con PostgreSQL y Redis disponibles.

Incidencias corregidas:

- Permisos del volumen privado: corregidos en Dockerfile con usuario uid 10001 y almacenamiento propio.
- Ausentes permitidos en edad: corregidos sin aceptar valores negativos.
- La primera importacion 500 obligó a revisar permisos y se corrigió antes del cierre.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 4.

## Cierre de Sesion 2

Objetivo: arrancar una aplicacion minima reproducible con configuracion separada del codigo.

Alcance ejecutado:

- Esqueleto FastAPI con endpoints live y ready.
- Worker RQ independiente.
- PostgreSQL, Redis y volumenes persistentes.
- Migracion inicial para datasets, experimentos y modelos.
- Dependencias fijadas, `.env.example`, `.gitignore` y Dockerfile.
- Prueba automatizada de health, degradacion y recuperacion.

Evidencia ejecutada:

- `docker compose config --quiet`: PASS.
- `python -m pytest -q`: 3 pruebas superadas.
- `docker compose up --build -d`: PASS.
- `/health/live`: 200 y `{"status":"alive"}`.
- `/health/ready`: 200 con PostgreSQL y Redis disponibles.
- Sin Redis: readiness 503; al restaurar Redis: readiness 200.
- Recreacion de web: fila persistente conservada en PostgreSQL.
- Migracion: tablas `datasets`, `experiments` y `models` presentes.
- Worker: contenedor iniciado y unido a Redis.

Incidencias:

- Docker Desktop no estaba iniciado al primer intento; el daemon pudo iniciarse y el arranque posterior fue valido.
- No hay repositorio Git en el workspace, por lo que no pudo ejecutarse un commit.

Pendiente:

- Solicitar aprobacion explicita antes de iniciar la Sesion 3.
 
## Cierre de Sesion 1

Objetivo: definir un producto realizable y convertir requisitos en contratos y criterios de aceptacion.

Alcance ejecutado:

- Analisis de requisitos obligatorios y ampliaciones fuera del alcance.
- Definicion de actores, permisos e historias.
- Identificacion de limites de confianza y amenazas.
- Diseno de arquitectura inicial.
- Propuesta de estructura modular.
- Creacion de ADR-001.

## Entregables

- README inicial
- Backlog con cinco funciones y tres roles
- Diagrama de arquitectura
- ADR-001
- Estado y changelog

## Pendiente para Sesiones futuras

- Implementacion Docker en Sesion 2.
- CSV y datos en Sesion 3.
- ML y evaluacion en sesiones 4 a 8.
- RQ y registro en sesiones 9 a 10.
- UI en Sesion 11.
- OIDC/MFA/JWT en sesiones 12 a 13.
- Endurecimiento y validacion final en sesiones 14 y 15.

## Supuesto de fuente

- No existe en el workspace el archivo nominal `README_proyecto_ia_segura.md`.
- Como fuente detallada disponible se ha utilizado `proyecto_latex_15_sesiones_ia_segura.md` y el diagrama adjunto `proyecto_latex_15_sesiones_ia_segura.png`.
- Esta decision debe confirmarse antes de continuar a la Sesion 2 si el archivo solicitado contiene requisitos diferentes.

