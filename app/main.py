"""
ISCD — Internal Service Control Dashboard
Main FastAPI application.
"""

import os
from dataclasses import asdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_config
from app.logger import setup_logging, get_logger
from app.auth import (
    authenticate_user,
    create_session_token,
    get_current_user,
    validate_session_token,
    SESSION_COOKIE_NAME,
)
from app.services import get_all_services, stop_service
from app.audit import read_audit_log


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger = setup_logging()
    cfg = get_config()
    logger.info("=" * 60)
    logger.info("Red-Button — Internal Service Control Dashboard starting")
    logger.info(f"Listening on {cfg.app.host}:{cfg.app.port}")
    logger.info(f"Loaded {len(cfg.services)} services, {len(cfg.users)} users")
    logger.info("=" * 60)
    yield
    logger.info("Red-Button shutting down")


app = FastAPI(
    title="Red-Button",
    description="Internal Service Control Dashboard",
    docs_url=None,    # Disable Swagger in production
    redoc_url=None,
    lifespan=lifespan,
)

# Mount static files
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(BASE_DIR, "static")),
    name="static",
)

# Templates
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


# ---------------------------------------------------------------------------
# Helper: check if user is logged in (non-throwing)
# ---------------------------------------------------------------------------

def _get_user_or_none(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    return validate_session_token(token)


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Redirect to dashboard or login."""
    user = _get_user_or_none(request)
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return RedirectResponse(url="/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Render the login page."""
    user = _get_user_or_none(request)
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    """Handle login form submission."""
    logger = get_logger()

    if authenticate_user(username, password):
        logger.info(f"Successful login: {username}")
        token = create_session_token(username)
        response = RedirectResponse(url="/dashboard", status_code=302)
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=token,
            httponly=True,
            samesite="lax",
            max_age=get_config().app.session_timeout_minutes * 60,
        )
        return response
    else:
        logger.warning(f"Failed login attempt: {username}")
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid username or password"},
            status_code=401,
        )


@app.post("/logout")
async def logout():
    """Clear session and redirect to login."""
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    """Render the main dashboard."""
    user = _get_user_or_none(request)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.get("/api/services")
async def api_list_services(request: Request):
    """Return JSON list of all services with status."""
    user = _get_user_or_none(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    services = get_all_services()
    return [asdict(s) for s in services]


@app.post("/api/services/{name}/stop")
async def api_stop_service(name: str, request: Request):
    """Stop a service by name."""
    user = _get_user_or_none(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    result = await stop_service(name, user)
    if result["success"]:
        return result
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))


@app.get("/api/audit")
async def api_audit_log(request: Request, limit: int = 50):
    """Return recent audit log entries."""
    user = _get_user_or_none(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return read_audit_log(limit=limit)


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@app.exception_handler(500)
async def server_error_handler(request: Request, exc):
    get_logger().error(f"Internal server error: {exc}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
