"""
NotebookLM スライド最適化ツール – FastAPI backend
"""

import base64
import io

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pptx import Presentation

from processor import composite_on_white, process_presentation

app = FastAPI(title="NotebookLM スライド最適化 API", docs_url=None, redoc_url=None)


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@app.post("/api/process")
async def api_process(
    nb_file: UploadFile = File(...),
    tpl_file: UploadFile = File(...),
    remove_bg: str = Form("true"),
    bg_threshold: int = Form(230),
    bg_tolerance: int = Form(30),
    remove_wm: str = Form("true"),
    wm_x_pct: float = Form(0.73),
    wm_y_pct: float = Form(0.87),
    template_slide_idx: int = Form(0),
):
    try:
        nb_bytes = await nb_file.read()
        tpl_bytes = await tpl_file.read()

        nb_prs = Presentation(io.BytesIO(nb_bytes))
        tpl_prs = Presentation(io.BytesIO(tpl_bytes))

        out_prs, previews = process_presentation(
            nb_prs,
            tpl_prs,
            remove_bg=remove_bg.lower() == "true",
            bg_threshold=bg_threshold,
            bg_tolerance=bg_tolerance,
            remove_wm=remove_wm.lower() == "true",
            wm_x_pct=wm_x_pct,
            wm_y_pct=wm_y_pct,
            template_slide_idx=template_slide_idx,
        )

        out_buf = io.BytesIO()
        out_prs.save(out_buf)
        pptx_b64 = base64.b64encode(out_buf.getvalue()).decode()

        preview_b64s = []
        for img in previews:
            if img is not None:
                flat = composite_on_white(img)
                buf = io.BytesIO()
                flat.save(buf, format="PNG", optimize=True)
                preview_b64s.append(base64.b64encode(buf.getvalue()).decode())

        return JSONResponse({"pptx_b64": pptx_b64, "previews": preview_b64s})

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ---------------------------------------------------------------------------
# Static files (serves index.html at /)
# ---------------------------------------------------------------------------

app.mount("/", StaticFiles(directory="static", html=True), name="static")
