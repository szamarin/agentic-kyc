from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

import markdown
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services.app_state import state_manager


router = APIRouter()


def _format_sse(event: str, data: str) -> str:
    payload = data.replace("\n", "\\n")
    return f"event: {event}\ndata: {payload}\n\n"


async def _event_stream(request_id: str) -> AsyncIterator[str]:
    last_stage_count = 0
    while True:
        state = state_manager.get(request_id)
        if not state:
            yield _format_sse("error", "Request expired. Please submit again.")
            break

        if state.status == "error":
            yield _format_sse("error", state.error_message or "Processing failed.")
            break

        if len(state.stages) > last_stage_count:
            new_stages = state.stages[last_stage_count:]
            last_stage_count = len(state.stages)
            for stage in new_stages:
                # Check if markdown field contains HTML or actual markdown
                html = stage.markdown if stage.markdown.startswith("<") else markdown.markdown(stage.markdown)
                payload = json.dumps(
                    {
                        "stage": stage.stage,
                        "title": stage.title,
                        "html": html,
                        "progress": stage.progress,
                    }
                )
                yield _format_sse("partial", payload)

        if state.status == "complete":
            yield _format_sse("complete", "done")
            break

        await asyncio.sleep(1.0)


@router.get("/stream/{request_id}")
async def stream(request_id: str) -> StreamingResponse:
    return StreamingResponse(
        _event_stream(request_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
