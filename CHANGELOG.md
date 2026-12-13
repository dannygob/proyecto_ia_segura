# Changelog

## [Sesion 1] - 2026-12-12

### Added

- README inicial del producto y alcance.
- Backlog con cinco funciones y tres roles.
- Historias Given/When/Then con propiedad y errores.
- Arquitectura Mermaid inicial.
- ADR-001 para FastAPI, Jinja2, Docker, PostgreSQL, Redis/RQ y Keycloak.
- Estado documental inicial y registro de decisiones.

## [Sesion 2] - 2026-12-12

### Added

- Esqueleto FastAPI con health live y ready.
- Compose con web, worker, PostgreSQL y Redis.
- Migracion inicial para datasets, experimentos y modelos.
- .env.example, .gitignore y dependencias fijadas.
- Pruebas unitarias de health checks.

## [Sesion 3] - 2026-12-12

### Added

- Importador CSV reutilizable con pandas.
- CSV sintético de 2000 viviendas y diccionario.
- Validación sintáctica y semántica, límites y hash.
- API POST/GET `/datasets`.
- Migracion 002 para hash, diccionario y esquema.
- Exclusión server-side de identificadores de negocio.
- Pruebas válidas e inválidas de CSV.

## [Sesion 4] - 2026-12-12

### Added

- Modulo de particion y preprocesado con scikit-learn.
- Separacion 1600/400 y cinco folds KFold reproducibles.
- Pipeline numerico con imputacion y escalado.
- Pipeline categorico con imputacion y OneHotEncoder desconocido.
- Informes EDA, contrato de particion y resumen transformado.
- Pruebas de aislamiento del test y ajuste fuera de fuga.

## [Sesion 5] - 2026-12-12

### Added

- Registro seguro de Dummy, Linear, Ridge, Lasso y ElasticNet.
- Validación por cinco folds y métricas MAE/MSE/RMSE/R2/bias.
- Registro de coeficientes y convergencia.
- Validación de parámetros desconocidos y rangos.
- Pruebas del registro y métricas.

## [Sesion 6] - 2026-12-12

### Added

- Decision Tree, Random Forest y Gradient Boosting.
- Registro seguro de hiperparametros para los tres árboles.
- Comparación cruzada con MAE/MSE/RMSE/R2/bias.
- Pruebas de parámetros válidos e inválidos.

## [Sesion 7] - 2026-12-12

### Added

- KNN, SVR y MLP con registro seguro.
- Escalado del objetivo para SVR y MLP.
- Registro de convergencia y métricas.
- Pruebas de parámetros, epsilon y vecinos.

## [Sesion 12] - 2026-12-12

### Added

- Keycloak separado de PostgreSQL de negocio.
- OIDC Authorization Code + PKCE S256.
- Sesión opaca en Redis y validación JWKS.
- Ruta privada `/auth/me` y pruebas JWT negativas.

## [Sesion 10] - 2026-12-12

### Added

- API JSON y CSV de predicción.
- Resolución segura de modelos internos y propiedad.
- Validación atomic and batch order.
- Colección y entorno Postman.

## [Sesion 11] - 2026-12-12

### Added

- Interfaz Jinja2 para importar, entrenar y predecir.
- Estados de formulario aria-busy y salida accesible.
- Catálogos es/en/ar/ja y RTL para árabe.
- Tabla textual de métricas y CSS con foco visible.

## [Sesion 9] - 2026-12-12

### Added

- Cola RQ de entrenamiento con estados y timeout.
- Idempotencia por clave y propietario.
- Cuota activa y registro durable de trabajos.
- Artefacto joblib interno, manifiesto y SHA-256.
- Sin carga libre de artefactos externos.

### Security hardening

- Docker base upgraded from Python 3.12 slim to Python 3.13 slim.
- OS packages upgraded during image build.
- FastAPI, Starlette, python-multipart, urllib3, setuptools and msgpack pinned to corrected releases.

## [Sesion 8] - 2026-12-12

### Added

- Motor central de métricas y casos límite.
- Residuales, histograma, Q-Q y curva de aprendizaje.
- Busqueda aleatoria limitada sin acceso al test final.

## [Sesion 13] - 2026-12-12

### Added

- TOTP obligatorio en Keycloak.
- Roles lector, analista y administrador.
- Filtro owner_sub y auditoría sin secretos.
- Pruebas de aislamiento A/B.

## [Sesion 14] - 2026-12-12

### Added

- Proxy HTTPS, headers y redes interna/frontend.
- Límites de recursos y peticiones.
- Backup/restauración separados.

## [Sesion 15] - 2026-12-12

### Final validation

- 46 pruebas superadas.
- Test final MLP ejecutado una vez.
- Matriz de trazabilidad y manuales creados.
- Estado final bloqueado por vulnerabilidades altas abiertas.

### CVE remediation

- PyJWT 2.15.1, cryptography 51.0.1, pytest 9.2.0 y setuptools 84.2.1.
- Runtime separado sin herramientas de test/build.
- pip-audit: cero vulnerabilidades conocidas en runtime y desarrollo.
- Docker Scout: cero críticos; residuo de Perl-base sin parche y falso positivo legado de setuptools 70.3.0.

### Security and frontend improvements

- OIDC obligatorio sin modo simulado.
- Principal único con sub, roles y MFA.
- CSRF aplicado a operaciones mutables.
- Cancelación asíncrona por propietario.
- Estado de autenticación visible en Jinja2.

## Imagen distroless

- Runtime final: `gcr.io/distroless/python3-debian13:nonroot`.
- Build-stage: Python 3.13 slim solo para dependencias.
- Docker Scout final: cero vulnerabilidades críticas o altas.

## [Sesion 14] - 2026-12-12

### Added

- Proxy Nginx HTTPS y cabeceras de seguridad.
- Redes interna y frontend, límites de recursos y peticiones.
- Request-id, CSRF token y scripts de backup/restauración.
- Restauración verificada en entorno temporal separado.


