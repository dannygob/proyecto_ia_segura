from fastapi import HTTPException, Request


ROLES = {"lector", "analista", "administrador"}


def current_roles(request: Request) -> frozenset[str]:
    from app.security.principal import get_authenticated_principal

    principal = get_authenticated_principal(request)
    return principal.roles


def require_role(request: Request, role: str) -> None:
    if role not in ROLES:
        raise HTTPException(status_code=500, detail="Rol no reconocido.")
    roles = current_roles(request)
    if role not in roles:
        raise HTTPException(status_code=403, detail="Permiso insuficiente.")


def require_any_role(request: Request, allowed_roles: set[str] | frozenset[str]) -> None:
    if not allowed_roles or not allowed_roles.issubset(ROLES):
        raise HTTPException(status_code=500, detail="Rol no reconocido.")
    roles = current_roles(request)
    if not (roles & set(allowed_roles)):
        raise HTTPException(status_code=403, detail="Permiso insuficiente.")


def can_access_resource(actor_sub: str, owner_sub: str) -> bool:
    return bool(actor_sub) and actor_sub == owner_sub
