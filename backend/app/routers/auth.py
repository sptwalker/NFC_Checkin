import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import clear_auth_cookie, create_access_token, set_auth_cookie
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import MeRead
from app.services.auth import ensure_initial_mock_admin, upsert_user_from_feishu
from app.services.feishu import feishu_auth_client

router = APIRouter(prefix="/api/auth", tags=["auth"])


def issue_login_response(user: User, redirect_to: str | None = None) -> Response:
    token = create_access_token(str(user.id), {"roles": user.role_names})
    if redirect_to:
        response: Response = RedirectResponse(redirect_to)
    else:
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
    set_auth_cookie(response, token)
    return response


@router.get("/feishu/login")
def feishu_login(target: str = Query(default="mobile")) -> RedirectResponse:
    state = f"{target}:{secrets.token_urlsafe(12)}"
    return RedirectResponse(feishu_auth_client.build_authorize_url(state))


@router.get("/feishu/callback")
async def feishu_callback(
    code: str,
    state: str = "mobile",
    db: Session = Depends(get_db),
) -> Response:
    token = await feishu_auth_client.exchange_code(code)
    profile = await feishu_auth_client.get_user_info(token)
    user = upsert_user_from_feishu(
        db,
        open_id=profile.get("open_id") or profile.get("openid") or "",
        user_id=profile.get("user_id"),
        name=profile.get("name") or profile.get("en_name") or "Feishu User",
        avatar_url=profile.get("avatar_url") or profile.get("avatar_big"),
        email=profile.get("email"),
        mobile=profile.get("mobile"),
    )
    db.commit()
    redirect_target = str(settings.admin_web_url) if state.startswith("admin") else str(settings.mobile_web_url)
    return issue_login_response(user, redirect_target)


@router.post("/mock-login")
def mock_login(db: Session = Depends(get_db)) -> Response:
    if not settings.allow_mock_auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock login is disabled")
    user = ensure_initial_mock_admin(db)
    db.commit()
    return issue_login_response(user)


@router.get("/me", response_model=MeRead)
def read_me(current_user: User = Depends(get_current_user)) -> MeRead:
    data = MeRead.model_validate(current_user)
    data.is_admin = current_user.is_admin
    return data


@router.post("/logout")
def logout() -> Response:
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookie(response)
    return response

