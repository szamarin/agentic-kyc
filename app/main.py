import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routes import application, events

# Load environment variables from .env file in project root
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

app = FastAPI()

app.mount("/static", StaticFiles(directory="app/assets/static"), name="static")

app.include_router(application.router)
app.include_router(events.router)
