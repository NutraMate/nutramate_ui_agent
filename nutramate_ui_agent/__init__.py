"""Nutramate UI Agent."""

# pyright: reportImportCycles=none

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from solara.server.fastapi import app as solara_app

from nutramate_ui_agent.api.rpc import ClientHub
from nutramate_ui_agent.utils.constants import NOT_FOUND_URL

__all__ = ["app"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.loop = asyncio.get_running_loop()
    yield


app = FastAPI(lifespan=lifespan)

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

    await hub.remove(client_id, close_client=False)


@router.get("/clients")
async def get_clients() -> list[str]:
    hub = await ClientHub.get_instance()

    return list(await hub.client_ids())


@router.delete("/clients/{client_id}")
async def delete_client(client_id: str) -> Response:
    hub = await ClientHub.get_instance()

    try:
        await hub.remove(client_id)
    except ValueError:
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    return Response(status_code=status.HTTP_200_OK)


@solara_app.exception_handler(status.HTTP_404_NOT_FOUND)
async def _(*_: object) -> Response:
    return RedirectResponse(url=NOT_FOUND_URL)


app.include_router(router, prefix="/api")
app.mount("/", solara_app)
