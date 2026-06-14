from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


class FeishuAuthClient:
    authorize_url = "https://open.feishu.cn/open-apis/authen/v1/index"
    token_url = "https://open.feishu.cn/open-apis/authen/v1/access_token"
    user_info_url = "https://open.feishu.cn/open-apis/authen/v1/user_info"

    def build_authorize_url(self, state: str) -> str:
        query = urlencode(
            {
                "app_id": settings.feishu_app_id,
                "redirect_uri": settings.feishu_redirect_uri,
                "state": state,
            }
        )
        return f"{self.authorize_url}?{query}"

    async def exchange_code(self, code: str) -> str:
        if not settings.feishu_app_id or not settings.feishu_app_secret:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Feishu app credentials are not configured",
            )
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                self.token_url,
                headers={"Content-Type": "application/json; charset=utf-8"},
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "client_id": settings.feishu_app_id,
                    "client_secret": settings.feishu_app_secret,
                },
            )
            response.raise_for_status()
            payload = response.json()
        if payload.get("code") not in (0, None):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=payload.get("msg"))
        data = payload.get("data") or payload
        token = data.get("access_token")
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No Feishu token")
        return token

    async def get_user_info(self, access_token: str) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                self.user_info_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            payload = response.json()
        if payload.get("code") not in (0, None):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=payload.get("msg"))
        return payload.get("data") or payload


feishu_auth_client = FeishuAuthClient()

