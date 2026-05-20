"""
Core processing logic for NotebookLM PPTX → Company Template conversion.
"""

import io
import copy
from typing import Optional

import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.util import Emu

R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ---------------------------------------------------------------------------
# Image extraction
# ---------------------------------------------------------------------------

def extract_slide_image(slide) -> Optional[Image.Image]:
    """Return the largest picture shape image from a slide, or None."""
    best: Optional[Image.Image] = None
    max_area = 0
    for shape in slide.shapes:
        if hasattr(shape, "image"):
            try:
                img = Image.open(io.BytesIO(shape.image.blob)).convert("RGBA")
                area = img.width * img.height
                if area > max_area:
                    max_area = area
                    best = img.copy()
            except Exception:
                pass
    return best


# ---------------------------------------------------------------------------
# Image processing
# ---------------------------------------------------------------------------

def _sample_bg_color(img: Image.Image) -> tuple[int, int, int]:
    """Estimate background color by averaging the four corner regions."""
    w, h = img.size
    s = max(1, min(12, w // 8, h // 8))
    patches = [
        img.crop((0, 0, s, s)),
        img.crop((w - s, 0, w, s)),
        img.crop((0, h - s, s, h)),
        img.crop((w - s, h - s, w, h)),
    ]
    pixels: list[tuple] = []
    for p in patches:
        pixels.extend(list(p.convert("RGB").getdata()))
    n = len(pixels)
    return tuple(int(sum(px[i] for px in pixels) / n) for i in range(3))  # type: ignore[return-value]


def remove_background(
    img: Image.Image,
    threshold: int = 230,
    tolerance: int = 30,
) -> Image.Image:
    """
    Make background pixels transparent.

    Pixels are removed if they are:
    - Similar to the corner-sampled background color (within `tolerance`), OR
    - Near-white (all channels > `threshold`).
    """
    img = img.convert("RGBA")
    data = np.array(img, dtype=np.int32)
    bg = np.array(_sample_bg_color(img), dtype=np.int32)

    diff_from_bg = np.max(np.abs(data[:, :, :3] - bg), axis=2)
    is_bg = diff_from_bg < tolerance
    is_white = np.all(data[:, :, :3] > threshold, axis=2)

    result = np.array(img, dtype=np.uint8)
    result[is_bg | is_white, 3] = 0
    return Image.fromarray(result)


def remove_watermark(
    img: Image.Image,
    x_pct: float = 0.73,
    y_pct: float = 0.87,
) -> Image.Image:
    """Make the bottom-right corner region transparent (NotebookLM branding)."""
    img = img.convert("RGBA")
    w, h = img.size
    data = np.array(img, dtype=np.uint8)
    data[int(h * y_pct) :, int(w * x_pct) :, 3] = 0
    return Image.fromarray(data)


def annotate_watermark_region(
    img: Image.Image,
    x_pct: float = 0.73,
    y_pct: float = 0.87,
) -> Image.Image:
    """Return a copy of img with the watermark region highlighted in red (for preview)."""
    from PIL import ImageDraw

    preview = img.convert("RGBA")
    w, h = preview.size
    draw = ImageDraw.Draw(preview, "RGBA")
    draw.rectangle(
        [int(w * x_pct), int(h * y_pct), w, h],
        fill=(255, 0, 0, 100),
        outline=(255, 0, 0, 255),
        width=2,
    )
    return preview


# ---------------------------------------------------------------------------
# PPTX manipulation
# ---------------------------------------------------------------------------

def remove_notebooklm_shapes(slide) -> None:
    """Delete any text shape whose text contains 'notebooklm' (case-insensitive)."""
    sp_tree = slide.shapes._spTree
    for shape in list(slide.shapes):
        if shape.has_text_frame:
            if "notebooklm" in shape.text_frame.text.lower():
                sp_tree.remove(shape._element)


def _delete_slide(prs: Presentation, idx: int) -> None:
    """Remove slide reference at `idx` from the slide ID list."""
    sld_id_lst = prs.slides._sldIdLst
    if idx < len(sld_id_lst):
        sld_id_lst.remove(sld_id_lst[idx])


def _clone_slide(prs: Presentation, src_idx: int):
    """
    Append a clone of slide[src_idx] to `prs` (same presentation).

    Handles relationship ID remapping for embedded images.
    """
    src_slide = prs.slides[src_idx]

    new_slide = prs.slides.add_slide(src_slide.slide_layout)

    # Remove any placeholder shapes added by the layout
    for ph in list(new_slide.placeholders):
        ph._element.getparent().remove(ph._element)

    # Remap relationship IDs: source rId → new rId
    rid_map: dict[str, str] = {}
    for rel in src_slide.part.rels.values():
        if "notesSlide" in rel.reltype:
            continue
        try:
            new_rId = (
                new_slide.part.target_ref(rel.target_ref)
                if rel.is_external
                else new_slide.part.relate_to(rel.target_part, rel.reltype)
            )
            rid_map[rel.rId] = new_rId
        except Exception:
            pass

    def _remap(elem):
        el = copy.deepcopy(elem)
        for node in el.iter():
            for attr in (
                f"{{{R_NS}}}embed",
                f"{{{R_NS}}}link",
                f"{{{R_NS}}}id",
            ):
                if attr in node.attrib and node.attrib[attr] in rid_map:
                    node.attrib[attr] = rid_map[node.attrib[attr]]
        return el

    # Copy shapes (skip nvGrpSpPr / grpSpPr at positions 0 and 1)
    src_tree = src_slide.shapes._spTree
    new_tree = new_slide.shapes._spTree
    for child in list(src_tree)[2:]:
        new_tree.append(_remap(child))

    # Copy slide background
    src_bg = src_slide.background._element
    if len(src_bg):
        new_bg = new_slide.background._element
        new_bg.clear()
        for child in src_bg:
            new_bg.append(copy.deepcopy(child))

    return new_slide


# ---------------------------------------------------------------------------
# Main processing function
# ---------------------------------------------------------------------------

def process_presentation(
    nb_prs: Presentation,
    tpl_prs: Presentation,
    remove_bg: bool = True,
    bg_threshold: int = 230,
    bg_tolerance: int = 30,
    remove_wm: bool = True,
    wm_x_pct: float = 0.73,
    wm_y_pct: float = 0.87,
    template_slide_idx: int = 0,
    progress_callback=None,
) -> tuple[Presentation, list[Optional[Image.Image]]]:
    """
    Process each slide in `nb_prs` and composite it onto a clone of
    `tpl_prs.slides[template_slide_idx]`.

    Returns (output_presentation, list_of_preview_images).
    """
    # Work on an in-memory copy of the template so the original is untouched
    buf = io.BytesIO()
    tpl_prs.save(buf)
    buf.seek(0)
    working = Presentation(buf)

    n_template_slides = len(working.slides)
    n_nb_slides = len(nb_prs.slides)
    previews: list[Optional[Image.Image]] = []

    for i, nb_slide in enumerate(nb_prs.slides):
        if progress_callback:
            progress_callback(i, n_nb_slides)

        # Remove NotebookLM text shapes if present
        remove_notebooklm_shapes(nb_slide)

        # Extract content image
        content_img = extract_slide_image(nb_slide)

        # Clone the chosen template slide (index stays 0 while originals remain)
        new_slide = _clone_slide(working, template_slide_idx)

        if content_img is not None:
            processed = content_img.copy()
            if remove_bg:
                processed = remove_background(processed, bg_threshold, bg_tolerance)
            if remove_wm:
                processed = remove_watermark(processed, wm_x_pct, wm_y_pct)

            img_buf = io.BytesIO()
            processed.save(img_buf, format="PNG")
            img_buf.seek(0)

            # Add image to slide, then move it BEHIND template shapes so logos
            # and footers remain visible on top.
            pic = new_slide.shapes.add_picture(
                img_buf,
                0,
                0,
                working.slide_width,
                working.slide_height,
            )
            sp_tree = new_slide.shapes._spTree
            pic_elem = pic._element
            sp_tree.remove(pic_elem)
            sp_tree.insert(2, pic_elem)  # position 2 = below all other shapes

            previews.append(processed)
        else:
            previews.append(None)

    # Delete the original template slides (iterate in reverse to preserve indices)
    for idx in range(n_template_slides - 1, -1, -1):
        _delete_slide(working, idx)

    if progress_callback:
        progress_callback(n_nb_slides, n_nb_slides)

    return working, previews


def composite_on_white(img: Image.Image) -> Image.Image:
    """Flatten RGBA image onto white for display purposes."""
    white = Image.new("RGBA", img.size, (255, 255, 255, 255))
    white.paste(img, (0, 0), img)
    return white.convert("RGB")
