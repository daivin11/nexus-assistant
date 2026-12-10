from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

router = APIRouter(prefix="/api/activities")


class StartActivity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    context: str = Field(default="", max_length=500)

    @field_validator("name")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Informe o nome da atividade.")
        return value.strip()


class Marker(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=160)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Informe o marcador.")
        return value.strip()


@router.get("")
def state(request: Request):
    return request.app.state.activities.state()


@router.post("")
def start(body: StartActivity, request: Request):
    try:
        return request.app.state.activities.start(body.name, body.context)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None


@router.post("/{key}/markers")
def marker(key: str, body: Marker, request: Request):
    try:
        return request.app.state.activities.marker(key, body.text)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None


@router.post("/{key}/finish")
def finish(key: str, request: Request):
    try:
        request.app.state.activities.capture()
        return request.app.state.activities.finish(key)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
