from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from supplymind.api.routes.workflows import router as workflow_router

from supplymind.api.routes.approvals import router as approvals_router

# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(

    title="SupplyMind AI API",

    description=(
        "Autonomous Supply Chain Intelligence "
        "and Risk Management Platform"
    ),

    version="1.0.0"

)


# ============================================================
# CORS
# ============================================================

app.add_middleware(

    CORSMiddleware,

    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],

)


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def root():

    return {

        "application": "SupplyMind AI",

        "status": "running",

        "message": "SupplyMind backend is operational."

    }


@app.get("/api/health")
def health_check():

    return {

        "status": "healthy",

        "service": "SupplyMind API",

        "version": "1.0.0"

    }


# ============================================================
# ROUTERS
# ============================================================

app.include_router(
    workflow_router
)

app.include_router(
    approvals_router
)


# ============================================================
# STARTUP MESSAGE
# ============================================================

@app.on_event("startup")
def startup_event():

    print("\n======================================")

    print("SUPPLYMIND AI BACKEND STARTED")

    print("======================================")

    print("FastAPI is ready.")

    print("LangGraph integration enabled.")

    print("======================================")