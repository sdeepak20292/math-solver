from fastapi import APIRouter
from pydantic import BaseModel

from app.services.router.router import route_question

router = APIRouter()

class QuestionRequest(BaseModel):
    question: str

@router.post("/solve")
def solve(req: QuestionRequest):
    return route_question(req.question)