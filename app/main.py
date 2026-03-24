"""FastAPI application exposing the Country Information AI Agent."""

import logging

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Country Information AI Agent",
    description="Ask questions about any country — population, capital, currency, languages, and more.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=600,
        examples=["What is the population of Germany?"],
    )


class AskResponse(BaseModel):
    answer: str
    success: bool


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "answer": "An internal error occurred. Please try again later.",
            "success": False,
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
async def ask(body: AskRequest):
    from app.graph import agent

    initial_state = {
        "user_query": body.query,
        "countries": [],
        "requested_fields": [],
        "is_in_scope": True,
        "api_results": {},
        "api_errors": [],
        "answer": "",
    }

    result = await agent.ainvoke(initial_state)

    answer = result.get("answer", "I wasn't able to process your question.")
    return AskResponse(answer=answer, success=bool(answer))


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
