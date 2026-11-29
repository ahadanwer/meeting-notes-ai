"""HTTP API (FastAPI). Run: ``meeting-notes serve`` or ``uvicorn meeting_notes.api:create_app --factory``."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, Request

from meeting_notes import __version__
from meeting_notes.config import Settings, get_settings
from meeting_notes.core import configure_logging
from meeting_notes.core.api import install_common, require_api_key
from meeting_notes.schemas import (
    CompareRequest,
    CompareResponse,
    EmailRequest,
    EmailResponse,
    SummarizeRequest,
    SummarizeResponse,
)
from meeting_notes.service import MeetingNotesService


def get_service(request: Request) -> MeetingNotesService:
    service: MeetingNotesService = request.app.state.service
    return service


def create_app(settings: Settings | None = None, service: MeetingNotesService | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.service = service or MeetingNotesService.from_settings(settings)
        yield

    app = FastAPI(
        title="Meeting Notes AI",
        version=__version__,
        description="Turn raw meeting notes into a structured recap, action items and a follow-up email.",
        lifespan=lifespan,
    )
    install_common(app, settings, version=__version__)

    v1 = APIRouter(prefix="/v1", tags=["meeting-notes"], dependencies=[Depends(require_api_key(settings))])

    @v1.post("/summaries", response_model=SummarizeResponse, summary="Summarise meeting notes")
    async def summarize(body: SummarizeRequest, svc: MeetingNotesService = Depends(get_service)) -> SummarizeResponse:
        return await svc.summarize(body.notes, body.model)

    @v1.post("/emails", response_model=EmailResponse, summary="Draft a follow-up email from a recap")
    async def email(body: EmailRequest, svc: MeetingNotesService = Depends(get_service)) -> EmailResponse:
        return await svc.draft_email(body.recap, body.model)

    @v1.post("/comparisons", response_model=CompareResponse, summary="Run the same notes on several models")
    async def compare(body: CompareRequest, svc: MeetingNotesService = Depends(get_service)) -> CompareResponse:
        return await svc.compare(body.notes, body.models)

    app.include_router(v1)
    return app
