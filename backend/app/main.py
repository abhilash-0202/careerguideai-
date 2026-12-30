from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routes.health import router as health_router
from app.routes.chat import router as chat_router
from app.routes.resume import router as resume_router
from app.routes.auth import router as auth_router
from app.routes.careers import careers_router
from app.routes.roadmap import roadmap_router
from app.routes.skills import router as skills_router
from app.routes.profile import profile_router

init_db()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="CareerGuide AI Backend Application"
)

# Configure CORS for all local development ports and configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routers
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(resume_router)
app.include_router(auth_router)
app.include_router(careers_router)
app.include_router(roadmap_router)
app.include_router(skills_router)
app.include_router(profile_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
