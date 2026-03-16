from __future__ import annotations

import asyncio
import uuid
from typing import List

import markdown
from fastapi import APIRouter, BackgroundTasks, Form, Request, UploadFile
from fastapi.params import File
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.services.app_state import processing_client, state_manager

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def _run_processing(
    request_id: str,
    applicant_name: str,
    work_address: str,
    property_address: str,
    file_data: List[dict],
) -> None:
    state = state_manager.get(request_id)
    if not state:
        return

    try:
        # Run async processing in sync context
        async def _process():
            async for stage in processing_client.stream_results(
                applicant_name, work_address, property_address, file_data
            ):
                state.add_stage(stage)
            state.set_complete()
        
        asyncio.run(_process())
    except Exception as exc:  # noqa: BLE001 - surface error to UI
        state.set_error(str(exc))


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "request_id": None,
        },
    )


@router.post("/submit", response_class=HTMLResponse)
async def submit(
    request: Request,
    background_tasks: BackgroundTasks,
    applicant_name: str | None = Form(None),
    work_address: str | None = Form(None),
    property_address: str | None = Form(None),
    supporting_docs: UploadFile | List[UploadFile] | None = File(None),
) -> HTMLResponse:
    if not applicant_name or not work_address or not property_address:
        return templates.TemplateResponse(
            "components/results/error.html",
            {
                "request": request,
                "message": "Please complete all required fields before submitting.",
            },
            status_code=400,
        )

    if supporting_docs is None:
        uploaded_files: List[UploadFile] = []
    elif isinstance(supporting_docs, list):
        uploaded_files = supporting_docs
    else:
        uploaded_files = [supporting_docs]

    # Read file contents immediately (files will be closed after request)
    file_data = []
    for file in uploaded_files:
        content = await file.read()
        file_data.append({"filename": file.filename, "content": content})

    request_id = uuid.uuid4().hex
    state_manager.create(request_id)
    
    # Start background task without awaiting
    background_tasks.add_task(
        _run_processing, request_id, applicant_name, work_address, property_address, file_data
    )

    return templates.TemplateResponse(
        "components/results/loading.html",
        {
            "request": request,
            "request_id": request_id,
        },
    )


@router.get("/results/{request_id}", response_class=HTMLResponse)
async def results(request: Request, request_id: str) -> HTMLResponse:
    state = state_manager.get(request_id)
    if not state:
        return templates.TemplateResponse(
            "components/results/error.html",
            {
                "request": request,
                "message": "Request expired. Please submit again.",
            },
        )

    if state.status == "error":
        return templates.TemplateResponse(
            "components/results/error.html",
            {
                "request": request,
                "message": state.error_message or "Processing failed.",
            },
        )

    if state.status == "complete":
        sections = [
            {
                "stage": stage.stage,
                "title": stage.title,
                "html": stage.markdown if stage.markdown.startswith("<") else markdown.markdown(stage.markdown),
            }
            for stage in state.stages
        ]
        summary = next((item for item in sections if item["stage"] == "summary"), None)
        return templates.TemplateResponse(
            "components/results/report.html",
            {
                "request": request,
                "summary": summary,
                "sections": sections,
            },
        )

    sections = [
        {
            "stage": stage.stage,
            "title": stage.title,
            "html": stage.markdown if stage.markdown.startswith("<") else markdown.markdown(stage.markdown),
        }
        for stage in state.stages
    ]
    return templates.TemplateResponse(
        "components/results/partial.html",
        {
            "request": request,
            "sections": sections,
            "progress": state.stages[-1].progress if state.stages else 10,
        },
    )
