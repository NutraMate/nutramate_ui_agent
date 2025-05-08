"""Nutramate UI Agent."""

# pyright: reportImportCycles=none

from fastapi import APIRouter, FastAPI, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from solara.server.fastapi import app as solara_app

from nutramate_ui_agent.api.agent import AgentHub
from nutramate_ui_agent.utils.constants import NOT_FOUND_URL

__all__ = ["app"]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter()


@router.websocket("/ws")
async def ws(websocket: WebSocket, client_id: str) -> None:
    await websocket.accept()

    hub = await AgentHub.get_instance()

    try:
        await hub.add(client_id, websocket)
    except ValueError:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Client '{client_id}' already connected.",
        )


@solara_app.exception_handler(status.HTTP_404_NOT_FOUND)
async def _(*_: object) -> Response:
    return RedirectResponse(url=NOT_FOUND_URL)


app.include_router(router, prefix="/api")
app.mount("/", solara_app)
