"""Local profiles separate ranking histories within one Windows account."""

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from ..services import feedback_service

router = APIRouter(tags=["profiles"])


def current_profile(x_profile_id: str = Header("default")) -> str:
    return feedback_service.require_profile(x_profile_id)


class NewProfile(BaseModel):
    name: str


@router.get("/profiles")
def list_profiles():
    return feedback_service.list_profiles()


@router.post("/profiles")
def create_profile(payload: NewProfile):
    return feedback_service.create_profile(payload.name)


@router.post("/profiles/{profile_id}/activate")
def activate_profile(profile_id: str):
    feedback_service.activate(profile_id)
    return {"success": True}


@router.get("/preferences")
def get_preferences(profile_id: str = Depends(current_profile)):
    return feedback_service.summarize(profile_id)


@router.delete("/preferences")
def reset_preferences(profile_id: str = Depends(current_profile)):
    feedback_service.clear(profile_id)
    return {"success": True}
