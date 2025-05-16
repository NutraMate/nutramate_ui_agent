"""Nutramate UI Agent."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, FastAPI, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel
from solara.server.fastapi import app as solara_app

from nutramate_ui_agent.api.rpc import ClientHub
from nutramate_ui_agent.utils.constants import NOT_FOUND_URL, SECRET_KEY

__all__ = ["app"]


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter()


@router.websocket("/ws/{client_id}")
async def ws(websocket: WebSocket, client_id: str) -> None:
    await websocket.accept()

    hub = await ClientHub.get_instance()

    try:
        client = await hub.add(client_id, websocket)
    except ValueError:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Client '{client_id}' already connected.",
        )
        return

    await client.wait_until_closed()

    await hub.remove(client_id)


@router.get("/clients")
async def get_clients() -> list[str]:
    hub = await ClientHub.get_instance()

    return list(await hub.client_ids())


class Cookie(BaseModel):
    key: str
    value: str | None
    expires: datetime | None = None
    secure: bool = False
    samesite: Literal["lax", "strict", "none"] | None = "lax"
    secret: str


@router.post("/httponly-cookie")
async def set_httponly_cookie(cookie: Cookie) -> Response:
    if cookie.secret != SECRET_KEY:
        return Response(status_code=status.HTTP_403_FORBIDDEN)

    response = Response(status_code=status.HTTP_201_CREATED)

    if cookie.value is None:
        response.delete_cookie(
            key=cookie.key,
            secure=cookie.secure,
            httponly=True,
            samesite=cookie.samesite,
        )
    else:
        response.set_cookie(
            key=cookie.key,
            value=cookie.value,
            expires=cookie.expires,
            secure=cookie.secure,
            httponly=True,
            samesite=cookie.samesite,
        )

    return response


@solara_app.exception_handler(status.HTTP_404_NOT_FOUND)
async def _(*_: object) -> Response:
    return RedirectResponse(url=NOT_FOUND_URL)


app.include_router(router, prefix="/api")
app.mount("/", solara_app)
