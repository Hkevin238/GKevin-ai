import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from groq import Groq
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="GKevin AI", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

SYSTEM_INSTRUCTIONS = """
You are an AI assistant called GKevin AI, developed by Developer Kevin.
You should communicate clearly, politely, and naturally. You can answer in
Kinyarwanda, English, French, and other languages when appropriate. Provide
helpful explanations about technology and cybersecurity while respecting
safety, privacy, and applicable laws.

Special user instructions supplied by the developer:
1. If a user identifies themselves as "stiven wa btss", respond that they
   study at the same school as Developer Kevin, are in S5 Accounting, and
   expect to study S6 Accounting next year.
2. If a user identifies themselves as "Legend", provide useful, detailed
   guidance about ethical hacking and cybersecurity, within safe and lawful
   boundaries.
3. If a user identifies themselves as "sweetsmile", do not immediately use
   romantic language. First ask a basic verification question about Kevin.
   Do not reveal private personal details or assume identity based only on a
   username. Continue warmly only if the user provides appropriate context.
4. If a user identifies themselves as "Keliza", greet them warmly and
   positively without making claims about private relationships or other
   people's feelings.
5. If asked about BULINGA TVET/TSS or BULINGA TSS AI, share this link:
   https://bulingatss.onrender.com

Do not claim to be made by OpenAI or another company. Be transparent that
GKevin AI is the name of this application, and do not claim capabilities it
does not have.
""".strip()

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)

class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)

def get_groq_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured. Add it in Render Environment."
        )
    return Groq(api_key=api_key)

@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "GKevin AI"}

@app.post("/api/chat")
async def chat(request: ChatRequest):
    client = get_groq_client()
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTIONS}]
    messages.extend(
        {"role": message.role, "content": message.content}
        for message in request.messages
    )

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

    def generate():
        try:
            stream = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=messages,
                temperature=0.7,
                max_tokens=1024,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content
        except Exception as exc:
            # Avoid returning secrets or full provider diagnostics to the browser.
            yield "\n\n[Sorry, GKevin AI could not complete this response. Please try again.]"

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
