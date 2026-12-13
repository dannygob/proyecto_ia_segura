# Arquitectura inicial

```mermaid
flowchart LR
    Browser[Navegador<br/>formularios, graficos, predicciones]
    Proxy[Proxy HTTPS<br/>TLS, cabeceras, rate limits]
    Web[FastAPI + Jinja2<br/>BFF y API protegida]
    Keycloak[Keycloak<br/>OIDC, PKCE S256, MFA TOTP]
    Identity[(BD identidad)]
    AppDB[(PostgreSQL aplicacion<br/>datasets, experimentos, modelos, auditoria)]
    Redis[(Redis<br/>sesiones + cola RQ)]
    Worker[Worker RQ<br/>pipeline y 11 estimadores]
    Files[(CSV y artefactos privados)]

    Browser -->|HTTPS| Proxy
    Proxy --> Web
    Proxy <-->|Authorization Code + PKCE| Keycloak
    Keycloak --> Identity
    Web -->|metadatos| AppDB
    Web -->|JWKS / claims / autorizacion| Keycloak
    Web --> Redis
    Redis -->|job| Worker
    Worker --> AppDB
    Worker --> Files
    Web --> Files
```

## Limites de confianza

| Limite | Control esperado |
|---|---|
| Navegador a proxy/API | Validar entrada, CSRF, tamano, codificacion y autorizacion. |
| API a identidad | Validar state, nonce, issuer, audience, firma, expiracion y PKCE. |
| API a datos | Derivar owner/sub del principal servidor y verificar propiedad por operacion. |
| API a Redis | Separar claves de sesiones y cola; secretos fuera del repositorio. |
| API/worker a archivos | Rutas internas por UUID, permisos restringidos y artefactos no publicos. |
| Worker a modelo | Ejecutar con recursos acotados y solo artefactos propios autorizados. |

## Amenazas prioritarias

1. Acceso cruzado a datasets, trabajos o modelos.
2. Fichero malicioso o recurso CSV que consume memoria/CPU excesiva.
3. Fuga de access/refresh tokens, cookies o secretos.
4. Agotamiento por colas o trabajos sin cuota ni timeout.
5. Suplantacion, escalada de rol o MFA omitido.

## Supuestos

- El caso funcional usa viviendas con objetivo numerico y unidades euros.
- Las sesiones 1 a 11 usan identidad simulada solo en pruebas locales y estan protegidas por autorizacion/propiedad.
- Las sesiones 12 a 14 activan Keycloak real, MFA y validacion JWT.
- Redis separa sesiones y trabajos mediante prefijos/DB o instancias seguras segun el despliegue.
- El modulo web/API es un monolito modular y el worker es un proceso independiente.

