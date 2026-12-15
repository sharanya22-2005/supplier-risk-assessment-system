from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from database.seed import seed_database
from backend.auth.routes import router as auth_router
from backend.suppliers.routes import router as suppliers_router
from backend.workflow.routes import router as workflow_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database(210)
    yield


app = FastAPI(
    title="Intelligent Supplier Due Diligence & Risk Assessment System",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(suppliers_router)
app.include_router(workflow_router)

app.mount("/static", StaticFiles(directory="frontend/static"), name="static")


@app.get("/")
def serve_spa():
    return FileResponse("frontend/static/index.html")
