# ADR-001: Arquitectura inicial para la aplicacion de IA segura

- Estado: Aceptado
- Fecha: 2026-12-12
- Alcance: Sesion 1

## Contexto

Se necesita una aplicacion formativa de regresion que sea desplegable, reproducible y verificable sin crear microservicios prematuros. Debe separar identidad de datos de negocio, ejecutar modelos fuera de la interfaz y impedir acceso entre propietarios.

## Decision

Adoptar un monolito modular FastAPI/Jinja2 con una API protegida por BFF, proxy HTTPS, Keycloak mediante OIDC, Redis para sesiones y RQ, PostgreSQL para metadatos y un worker RQ independiente. Usar almacenamiento privado persistente para CSV y artefactos.

Las identidades se almacenan y administran separadamente. La propiedad se deriva de `sub` validado en servidor y no de campos enviados por el navegador.

Los idiomas `es`, `en`, `ar` y `ja` se incorporan desde el diseno. Los modelos se implementaran en sesiones posteriores con scikit-learn y validacion contra fuga de datos.

## Justificacion

- FastAPI permite API tipada y validacion.
- Jinja2 mantiene la interfaz dentro del mismo monolito modular.
- El BFF conserva tokens en servidor y entrega una cookie opaca al navegador.
- RQ evita bloquear peticiones HTTP durante el entrenamiento.
- PostgreSQL separa datos de negocio de la base de identidad.
- Docker Compose cumple el entorno docente sin exigir orquestacion externa.

## Alternativas consideradas

1. Microservicios desde el inicio: descartado por sobrecarga operativa y falta de necesidad.
2. JWT en el navegador: descartado por requisitos de BFF y almacenamiento exclusivo en servidor.
3. Entrenamiento sincrono: descartado por bloqueo, agotamiento de recursos y falta de escala controlada.
4. Base unica para identidad y negocio: descartada por riesgo de acoplamiento y separacion insuficiente.

## Consecuencias

### Positivas

- Limites claros entre aplicacion, identidad, datos y worker.
- Preparacion de las pruebas de propiedad y aislamiento desde la Sesion 1.
- Reutilizacion de un pipeline modular para los once estimadores.

### Riesgos

- La complejidad Docker/Keycloak requiere infraestructura preparada.
- Redis debe configurarse con separacion clara de sesiones y cola.
- El monolito puede crecer; se mitigara con modulos y contratos internos.

## Revision

Esta decision se revisara en la Sesion 12 si cambian los requisitos de identidad.

