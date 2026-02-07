from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Hybrid Vector + Graph Retrieval System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.api.routes import router

app.include_router(router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Hybrid Vector + Graph Retrieval System API is running"}
