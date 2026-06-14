from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Role, User


DEFAULT_ROLES = {
    "user": "Normal check-in user",
    "admin": "System administrator",
    "super_admin": "Initial super administrator",
}


def ensure_roles(db: Session) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for name, description in DEFAULT_ROLES.items():
        role = db.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name, description=description)
            db.add(role)
            db.flush()
        roles[name] = role
    return roles


def upsert_user_from_feishu(
    db: Session,
    *,
    open_id: str,
    user_id: str | None,
    name: str,
    avatar_url: str | None = None,
    email: str | None = None,
    mobile: str | None = None,
) -> User:
    roles = ensure_roles(db)
    user = db.scalar(select(User).where(User.feishu_open_id == open_id))
    if user is None:
        user = User(
            feishu_open_id=open_id,
            feishu_user_id=user_id,
            name=name,
            avatar_url=avatar_url,
            email=email,
            mobile=mobile,
            roles=[roles["user"]],
        )
        if open_id and open_id == settings.initial_admin_feishu_open_id:
            user.roles = [roles["user"], roles["admin"], roles["super_admin"]]
        db.add(user)
    else:
        user.feishu_user_id = user_id or user.feishu_user_id
        user.name = name or user.name
        user.avatar_url = avatar_url or user.avatar_url
        user.email = email or user.email
        user.mobile = mobile or user.mobile
    db.flush()
    return user


def ensure_initial_mock_admin(db: Session) -> User:
    roles = ensure_roles(db)
    open_id = settings.initial_admin_feishu_open_id or "mock-admin-open-id"
    user = upsert_user_from_feishu(
        db,
        open_id=open_id,
        user_id="mock-admin-user-id",
        name="Mock Admin",
        email="admin@example.com",
    )
    user.roles = [roles["user"], roles["admin"], roles["super_admin"]]
    db.flush()
    return user

