"""Nutramate UI Agent."""

from http import HTTPStatus

from fastapi import APIRouter, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from solara.server.fastapi import app as solara_app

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
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    while True:
        try:
            data = await websocket.receive_text()
        except WebSocketDisconnect:
            break

        await websocket.send_text(f"Message text was: {data}")


@solara_app.exception_handler(HTTPStatus.NOT_FOUND)
async def _(*_: object) -> Response:
    return RedirectResponse(url=NOT_FOUND_URL)


app.include_router(router, prefix="/api")
app.mount("/", solara_app)
