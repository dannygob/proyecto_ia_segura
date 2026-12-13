# Informe final - Sesión 15

## Estado

APROBADA tras remediación.

## Evidencia verificable

- `docker compose config --quiet`: PASS.
- `python -m pytest -q`: 50 pruebas superadas.
- Runtime y desarrollo separados en requirements-runtime.txt y requirements.txt.
- Docker Scout: cero vulnerabilidades críticas, altas, medias o bajas.
- HTTPS ready: PASS.
- Restauración separada: dataset 1, tablas identidad 298, storage 81920 bytes.
- Test final: MLP; 400 filas; MAE 16212.73 EUR; RMSE 20104.05 EUR; R2 0.907813; bias 531.20 EUR.

## Remediación

- PyJWT 2.15.1, cryptography 51.0.1, pytest 9.2.0 y setuptools 84.2.1 fijados.
- Runtime sin pytest, setuptools, wheel ni jaraco-context.
- Imagen final distroless sin CVEs críticos/altos según Docker Scout.
- `pip-audit` de desarrollo y runtime: cero vulnerabilidades conocidas.
- Imagen final migrada a distroless nonroot.
- Docker Scout final: 0 críticos, 0 altos, 0 medios, 0 bajos.
- Principal OIDC unificado, CSRF, cancelación propietaria y estado MFA en frontend.
- Docker Scout: 0 críticos y 2 altos; uno es Perl-base sin parche Debian y otro es setuptools 70.3.0 que no aparece instalado.

## Uso y límites

Los datos son sintéticos. No demuestra generalización inmobiliaria real ni causalidad. El test final no se volvió a usar para ajustar el modelo.

## Archivos principales

- `docs/traceability_matrix.md`
- `docs/USER_MANUAL.md`
- `docs/OPERATIONS_MANUAL.md`
- `docs/DEFENSE_SCRIPT.md`
- `reports/session15_final_test.json`
- `postman/IA_Segura.postman_collection.json`
