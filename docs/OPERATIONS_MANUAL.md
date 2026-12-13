# Manual de operación

## Inicio

```powershell
docker compose config --quiet
docker compose up --build -d
```

## Salud

```powershell
curl.exe -k https://127.0.0.1:18443/health/ready
docker compose ps
docker compose logs --tail=100 web
```

## Copia y restauración

Ejecutar:

```powershell
.\scripts\backup_session14.ps1
.\scripts\restore_session14.ps1 -ConfirmRestore
```

La restauración usa contenedores temporales y no reemplaza volúmenes existentes.

## Incidentes

- Keycloak o JWKS fuera de servicio: denegar acceso, no habilitar anónimo.
- Redis indisponible: sesiones y cola degradan.
- PostgreSQL indisponible: no se aceptan operaciones nuevas.
- Artefacto ausente: marcar modelo no disponible y no ejecutar joblib arbitrario.
