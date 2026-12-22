from fastapi import FastAPI
from typing import Literal
from pydantic import BaseModel



app = FastAPI(title='Tijara-Graph API', version='0.1.0')


class HealthResponse(BaseModel):
    status: Literal['ok']

class InfoResponse(BaseModel):
    service : str
    version: str
    stage : str
    principle : str




@app.get("/health", response_model=HealthResponse)

def health() -> HealthResponse:

    return HealthResponse(status="ok")


@app.get('/info', response_model=InfoResponse)

def info() -> InfoResponse:

    return InfoResponse(
        service="tijara-graph",
        version=app.version,
        stage="skeleton",
        principle="AI Explains, Model Decide, A human signs off",
    )