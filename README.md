# Proyecto de IA segura (IFCD107)

Aplicación formativa de regresión supervisada con interfaz web (FastAPI + Jinja2), cola asíncrona de entrenamiento (Redis + RQ), registro interno de modelos, autenticación OIDC + MFA (Keycloak) y proxy HTTPS (Nginx).

> **Aviso de alcance:** Los datos son sintéticos (`data/viviendas.csv`). El sistema no valida uso inmobiliario real ni sustituye una auditoría de seguridad profesional.

---

## Arquitectura y límites de confianza

- **Proxy HTTPS (`proxy/nginx.conf`)**: punto de entrada público único en `https://127.0.0.1:18443`, TLS, cabeceras de seguridad (`HSTS`, `nosniff`, `X-Frame-Options`, `Referrer-Policy`, `CSP 'self'`) y límites de petición.
- **Web Python (`app/`)**: FastAPI + plantillas Jinja2 (patrón BFF con sesión opaca en Redis y cookie `HttpOnly`), API protegida con validación JWT (RS256/JWKS), CSRF doble capa y aislamiento por `owner_sub`.
- **Worker RQ (`worker.py` + `app/jobs/training.py`)**: entrena los **11 algoritmos obligatorios y 5 ampliaciones** en red interna sin bloquear la web y publica artefactos de forma atómica.
- **PostgreSQL (`db`) e Identidad (`identity-db`)**: metadatos de negocio separados de credenciales e identidad en Keycloak.
- **Redis (`redis`)**: almacenamiento de sesiones BFF y cola RQ en red interna sin exposición pública.

### Algoritmos obligatorios (11 regresores)

1. `DummyRegressor` (referencia)
2. `LinearRegression`
3. `Ridge`
4. `Lasso`
5. `ElasticNet`
6. `DecisionTreeRegressor`
7. `RandomForestRegressor`
8. `GradientBoostingRegressor`
9. `KNeighborsRegressor`
10. `SVR`
11. `MLPRegressor`

### Ampliaciones disponibles (5)

- `Polynomial + Ridge`: añade términos polinómicos e interacciones; el grado se puede configurar entre 2 y 4.
- `Log-Target Ridge`: transforma el objetivo con `log1p` y revierte las predicciones con `expm1`; no transforma las variables predictoras.
- `SplineTransformer + Ridge`: captura relaciones curvas mediante splines.
- `HuberRegressor`: reduce la influencia de errores extremos.
- `HistGradientBoostingRegressor`: boosting por histogramas para relaciones no lineales.

En la interfaz, el catálogo se organiza en pestañas por familia. Para comparar, utiliza validación cruzada sobre desarrollo y no el test final reservado.

### Idiomas, accesibilidad y conversiones

La interfaz está disponible en español, inglés, árabe (con dirección RTL) y japonés. Incluye tema claro, oscuro o del sistema, además de una paleta apta para daltonismo; las preferencias visuales se guardan en el navegador.

La pestaña de conversiones cubre longitud, superficie, volumen, masa, temperatura, velocidad, fuerza, presión, energía, potencia y tiempo. Las cotizaciones monetarias se obtienen de ExchangeRate-API, muestran su fecha y fuente y se almacenan en caché durante una hora; también se admite una tasa manual. En la importación, las conversiones se eligen por columna. El CSV original se conserva y el entrenamiento utiliza una copia normalizada, con unidades y conversiones anotadas en los metadatos del dataset y del modelo. Las entradas de predicción deben usar las unidades declaradas por el modelo.

### Roles y aislamiento

| Operación | Lector | Analista | Administrador |
|---|---|---|---|
| Consultar recursos propios | Sí | Sí | Según permiso explícito |
| Predecir con modelo propio autorizado | Sí | Sí | Según permiso explícito |
| Importar CSV y entrenar | No | Sí | No por defecto |
| Cancelar trabajo propio | No | Sí | Según permiso explícito |
| Gestionar roles y recuperación MFA | No | No | Sí |
| Leer datos privados ajenos automáticamente | No | No | No |

---

## Guía rápida (PowerShell)

```powershell
Copy-Item .env.example .env
docker compose config --quiet
docker compose up --build -d
```

Accesos locales:

- Interfaz web: `https://127.0.0.1:18443/ui/`
- Health live / ready: `https://127.0.0.1:18443/health/live` y `https://127.0.0.1:18443/health/ready`
- Login OIDC + MFA: `https://127.0.0.1:18443/auth/login`

Comprobar localmente con Python / pytest:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
docker compose config --quiet
```

Detener sin borrar datos / borrando volúmenes explícitamente:

```powershell
docker compose down
# Solo si deseas destruir los datos persistentes:
docker compose down -v
```

---

## Flujo de experimentos y scripts

- Generar datos sintéticos (2000 viviendas): `python .\scripts\generate_synthetic_housing.py`
- Sesión 4 (EDA, partición 1600/400 y pipeline): `python .\scripts\run_session4.py`
- Sesión 5 (referencia y lineales): `python .\scripts\run_session5.py`
- Sesión 6 (árboles y conjuntos): `python .\scripts\run_session6.py`
- Sesión 7 (KNN, SVR, MLP): `python .\scripts\run_session7.py`
- Sesión 8 (búsqueda aleatoria, métricas, residuos, curva de aprendizaje): `python .\scripts\run_session8.py`
- Sesión 15 (evaluación única del test final reservado): `python .\scripts\run_session15.py`

Los informes generados se guardan en `reports/`. El test final reservado (`400` filas) permanece apartado durante todo el desarrollo y ajuste.

---

## Contratos API principales

- `GET /health/live` · `GET /health/ready`
- `GET /api/algorithms`
- `GET /api/datasets` · `POST /api/datasets` (también `/datasets`) · `GET /api/datasets/{id}`
- `POST /api/experiments` (también `/training`)
- `GET /api/jobs` · `GET /api/jobs/{id}` · `POST /api/jobs/{id}/cancel`
- `GET /api/models`
- `POST /api/models/{id}/predict` · `POST /api/models/{id}/predict-csv`
- `GET /auth/login` · `GET /auth/callback` · `POST /auth/logout` · `GET /auth/me` · `GET /auth/csrf`

---

## Documentación adicional

- Arquitectura: [`docs/architecture.md`](docs/architecture.md)
- Backlog: [`docs/BACKLOG.md`](docs/BACKLOG.md)
- ADR-001: [`docs/adr/ADR-001-arquitectura-inicial.md`](docs/adr/ADR-001-arquitectura-inicial.md)
- Manual de usuario: [`docs/USER_MANUAL.md`](docs/USER_MANUAL.md)
- Manual de operación: [`docs/OPERATIONS_MANUAL.md`](docs/OPERATIONS_MANUAL.md)
- Guion de defensa: [`docs/DEFENSE_SCRIPT.md`](docs/DEFENSE_SCRIPT.md)
- Matriz requisito-prueba-evidencia: [`docs/traceability_matrix.md`](docs/traceability_matrix.md)
- Colección Postman: [`postman/IA_Segura.postman_collection.json`](postman/IA_Segura.postman_collection.json)
