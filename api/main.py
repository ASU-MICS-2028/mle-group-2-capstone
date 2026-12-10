"""PriceWise Ghana API: one cached JSON payload for the web app, plus the built app itself.

    uvicorn api.main:app --reload            (make api)

The payload is built ONCE at startup (~3 s, fits LightGBM) and served from memory with a strong
ETag, so a phone on a weak network re-checks with a tiny 304. If `web/dist` exists it is served
at `/` too, so one service hosts app + API and no CORS is needed.

Env: ALLOWED_ORIGINS  comma-separated CORS origins; unset/empty = no CORS (same-origin only).
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # before lightgbm: small containers thrash otherwise

import hashlib
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse

from api import payload

DIST = payload.ROOT / "web" / "dist"
API_CACHE = "no-cache"  # always revalidate: the ETag makes an unchanged check a tiny 304
IMMUTABLE = "public, max-age=31536000, immutable"


def make_payload() -> dict:
    return payload.build(*payload.load_data())


@asynccontextmanager
async def lifespan(app: FastAPI):
    data = make_payload()
    body = json.dumps(data, separators=(",", ":")).encode()
    app.state.body = body
    app.state.etag = f'"{hashlib.sha256(body).hexdigest()}"'
    app.state.data_as_of = data.get("data_as_of")
    yield


app = FastAPI(title="PriceWise Ghana", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=500)
origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET"],
                       allow_headers=["If-None-Match"], expose_headers=["ETag"])


@app.get("/healthz")
def healthz(request: Request) -> dict:
    return {"ok": True, "data_as_of": request.app.state.data_as_of}


@app.get("/v1/bootstrap")
def bootstrap(request: Request) -> Response:
    etag = request.app.state.etag
    headers = {"ETag": etag, "Cache-Control": API_CACHE}
    sent = [t.strip().removeprefix("W/") for t in request.headers.get("if-none-match", "").split(",")]
    if etag in sent or "*" in sent:
        return Response(status_code=304, headers=headers)
    return Response(request.app.state.body, media_type="application/json", headers=headers)


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str) -> FileResponse:
    """Built web app with SPA fallback; unknown /v1 paths stay a JSON 404, never index.html."""
    root = DIST.resolve()
    if path == "v1" or path.startswith("v1/") or not (root / "index.html").is_file():
        raise HTTPException(404)
    f = (root / path).resolve()
    if not f.is_file() or not f.is_relative_to(root):  # also blocks ../ traversal
        f = root / "index.html"
    rel = f.relative_to(root).parts
    if rel[-1] in ("index.html", "sw.js"):
        cache = "no-cache"
    elif rel[0] == "assets":  # Vite content-hashed names
        cache = IMMUTABLE
    else:
        cache = "public, max-age=3600"
    return FileResponse(f, headers={"Cache-Control": cache})
