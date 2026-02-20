from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import validate, generator
import uvicorn

app = FastAPI(
    title="Architecture Validation Model (AVM)",
    description="AI-powered software architecture validation engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(validate.router, prefix="/api")
app.include_router(generator.router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Architecture Validation Model API is running", "version": "1.0.0"}

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
