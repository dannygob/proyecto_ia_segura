from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]


def read(relative_path: str) -> str:
    path = ROOT / relative_path
    if not path.is_file():
        raise AssertionError(f"Falta el archivo: {relative_path}")
    return path.read_text(encoding="utf-8")


checks: list[tuple[str, bool]] = []

readme = read("README.md")
backlog = read("docs/BACKLOG.md")
architecture = read("docs/architecture.md")
adr = read("docs/adr/ADR-001-arquitectura-inicial.md")
status = read("PROJECT_STATUS.md")

function_names = [
    "Importar y validar CSV",
    "Preparar y entrenar",
    "Comparar experimentos",
    "Registrar modelos y mostrar",
    "predecir individualmente y por lotes",
]
checks.append(
    (
        "Backlog contiene las cinco funciones",
        all(name.lower() in backlog.lower() for name in function_names),
    )
)

for role in ("Lector", "Analista", "Administrador"):
    checks.append((f"Rol documentado: {role}", role.lower() in backlog.lower()))

component_names = (
    "Navegador",
    "Proxy HTTPS",
    "FastAPI",
    "Keycloak",
    "PostgreSQL",
    "Redis",
    "Worker RQ",
)
checks.append(
    (
        "Diagrama distingue componentes principales",
        all(name.lower() in architecture.lower() for name in component_names),
    )
)

story_ids = ("US-01", "US-02", "US-03", "US-04", "US-05")
checks.append(
    (
        "Cinco historias con identificador",
        all(story_id in backlog for story_id in story_ids),
    )
)

checks.append(
    (
        "Historias Given/When/Then",
        backlog.count("Dado ") >= 10
        and backlog.count("cuando ") >= 10
        and backlog.count("entonces ") >= 10,
    )
)

checks.append(
    (
        "Propiedad derivada del servidor",
        "identidad validada" in readme.lower()
        and "propietario" in backlog.lower()
        and "owner/sub" in architecture.lower(),
    )
)

for language in ("es", "en", "ar", "ja"):
    checks.append(
        (
            f"Idioma catalogado: {language}",
            language in readme,
        )
    )

checks.append(("ADR-001 existe y esta aceptado", "Estado: Aceptado" in adr))
checks.append(("Estado de Sesion 1 existe", "Sesion: 1" in status))

secret_patterns = (
    r"(?i)(password|client_secret|totp_secret)\s*[:=]\s*\S+",
    r"(?i)(eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})",
)
for relative_path in (
    "README.md",
    "PROJECT_STATUS.md",
    "docs/BACKLOG.md",
    "docs/architecture.md",
    "docs/adr/ADR-001-arquitectura-inicial.md",
):
    content = read(relative_path)
    checks.append(
        (
            f"Sin secretos visibles: {relative_path}",
            not any(re.search(pattern, content) for pattern in secret_patterns),
        )
    )

failed = [(name, ok) for name, ok in checks if not ok]

for name, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'}: {name}")

print(f"\nResultado: {len(checks) - len(failed)} de {len(checks)} comprobaciones superadas")
sys.exit(1 if failed else 0)
