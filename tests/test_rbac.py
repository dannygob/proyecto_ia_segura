from app.security.rbac import ROLES, can_access_resource


def test_role_constants_are_closed() -> None:
    assert ROLES == {"lector", "analista", "administrador"}


def test_owner_isolation_rejects_cross_user_resource() -> None:
    assert can_access_resource("ana-sub", "ana-sub")
    assert not can_access_resource("bruno-sub", "ana-sub")
