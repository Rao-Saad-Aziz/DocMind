"""Milestone 1: read PDF/Word/Excel/PowerPoint/images/text files, clean them, split into tagged chunks."""
import os, re, json, collections, io
import pymupdf, docx
from PIL import Image
try:
    import pytesseract
    if os.name == "nt":                       # Windows: common install locations
        for _tess in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                      r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                      os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")):
            if os.path.exists(_tess):
                pytesseract.pytesseract.tesseract_cmd = _tess
                break
except ImportError:
    pytesseract = None
from src.config import ACCESS, CHUNK_SIZE, OVERLAP, DOCS_DIR

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
TEXT_EXTS = {".txt", ".md", ".csv", ".log", ".json", ".html", ".htm"}
OFFICE_EXTS = {".pdf", ".docx", ".xlsx", ".pptx"}
SUPPORTED_EXTS = IMAGE_EXTS | TEXT_EXTS | OFFICE_EXTS


def load_meta(folder=DOCS_DIR):
    """metadata.json maps file name -> {"department": ..., "access": ...}."""
    path = os.path.join(folder, "metadata.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def _split_text(text, size=3000):
    """Text ko 3000-character 'pages' mein todta hai (Word/text files ke liye)."""
    text = text.replace("\x00", " ")
    if not text.strip():
        return [(1, "")]
    return [(i + 1, text[j:j + size]) for i, j in enumerate(range(0, len(text), size))]


def _read_text_file(path):
    """Read a text-like file, trying the usual encodings."""
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            with open(path, "r", encoding=enc) as fh:
                return fh.read()
        except (UnicodeError, LookupError):
            continue
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _ocr_image(path):
    """Image (PNG/JPG/JFIF/WEBP...) ka text Tesseract se nikalta hai."""
    if pytesseract is None:
        raise RuntimeError("OCR is not installed (pip install pytesseract + tesseract-ocr).")
    img = Image.open(path)
    if getattr(img, "is_animated", False):
        img.seek(0)                                  # GIF: pehla frame
    img = img.convert("RGB")
    if img.width < 900:
        img = img.resize((img.width * 2, img.height * 2))
    return pytesseract.image_to_string(img)


def read_pages(path):
    """Return [(page_number, text)] for PDF, Word, Excel, PowerPoint, images and text files."""
    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        out = []
        for i, page in enumerate(pymupdf.open(path), 1):
            text = page.get_text()
            if len(text.strip()) < 20 and pytesseract:      # scanned page -> OCR
                try:
                    pix = page.get_pixmap(dpi=200)
                    text = pytesseract.image_to_string(Image.open(io.BytesIO(pix.tobytes("png"))))
                except Exception as e:
                    print(f"OCR failed on page {i}: {e}")
            out.append((i, text))
        return out

    if ext in IMAGE_EXTS:
        try:
            return [(1, _ocr_image(path))]
        except Exception as e:
            print(f"OCR failed for {path}: {e}")
            return [(1, "")]

    if ext == ".docx":
        document = docx.Document(path)
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:                    # tables bhi parh lo
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return _split_text("\n".join(parts))

    if ext == ".xlsx":
        import openpyxl
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        pages = []
        for i, sheet in enumerate(workbook.worksheets, 1):
            lines = []
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) for c in row if c not in (None, "")]
                if cells:
                    lines.append(" | ".join(cells))
            pages.append((i, f"Sheet: {sheet.title}\n" + "\n".join(lines)))
        workbook.close()
        return pages

    if ext == ".pptx":
        from pptx import Presentation
        slides = []
        for i, slide in enumerate(Presentation(path).slides, 1):
            parts = []
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False):
                    parts.append(shape.text_frame.text)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        parts.append(" | ".join(cell.text for cell in row.cells))
            slides.append((i, "\n".join(parts)))
        return slides

    if ext in TEXT_EXTS:
        text = _read_text_file(path)
        if ext in (".html", ".htm"):
            text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
            text = re.sub(r"(?s)<[^>]+>", " ", text)
            import html as htmllib
            text = htmllib.unescape(text)
            text = re.sub(r"[ \t]+", " ", text)
        return _split_text(text)

    raise RuntimeError(f"Unsupported file type: {ext or 'no extension'}")


def strip_repeated(pages):
    """Remove headers/footers: short lines (page numbers ignored) that appear on over half the pages."""
    if len(pages) < 3:
        return pages
    norm = lambda line: re.sub(r"\d+", "#", line.strip())
    seen = collections.Counter(n for _, t in pages for n in {norm(l) for l in t.splitlines() if l.strip()})
    common = {n for n, c in seen.items() if c > len(pages) / 2}
    keep = lambda l: not (l.strip() and len(l) < 80 and norm(l) in common)
    return [(n, "\n".join(l for l in t.splitlines() if keep(l))) for n, t in pages]


def is_heading(line):
    """'1.2 Leave Policy' or 'LEAVE POLICY' -> True."""
    line = line.strip()
    return 0 < len(line) < 80 and bool(re.match(r"^(\d+(\.\d+)*[.)]?\s+[A-Z]|[A-Z][A-Z0-9 &/,-]{3,}$)", line))


def chunk(pages, size=CHUNK_SIZE, overlap=OVERLAP):
    """Split by headings; also cut every `size` words, repeating `overlap` words so context is not lost."""
    chunks, buf, fresh = [], [], 0          # buf holds (word, page); fresh = new words since last cut

    def flush(keep_overlap):
        nonlocal buf, fresh
        if fresh:
            new = buf[-fresh:]
            chunks.append({"page": new[0][1], "pages": sorted({p for _, p in new}),
                           "text": " ".join(w for w, _ in buf)})
        buf, fresh = (buf[-overlap:] if keep_overlap else []), 0

    for page, text in pages:
        for line in text.splitlines():
            if is_heading(line):
                flush(False)
            for w in line.split():
                buf.append((w, page))
                fresh += 1
                if len(buf) >= size:
                    flush(True)
    flush(False)
    return chunks


def ingest_file(path, department="general", access="internal", size=CHUNK_SIZE, overlap=OVERLAP):
    """Return (chunks tagged with doc/page/access, list of pages with no text)."""
    pages = strip_repeated(read_pages(path))
    empty = [n for n, t in pages if len(t.strip()) < 20]     # scanned page: no text layer
    name = os.path.basename(path)
    chunks = chunk(pages, size, overlap)
    for c in chunks:
        c.update(doc=name, department=department, access=access, allowed_roles=ACCESS[access])
    return chunks, empty


def load_all(folder=DOCS_DIR, size=CHUNK_SIZE, overlap=OVERLAP):
    meta, out = load_meta(folder), []
    for f in sorted(os.listdir(folder)):
        if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS and f.lower() != "metadata.json":
            m = meta.get(f, {})
            chunks, empty = ingest_file(os.path.join(folder, f), m.get("department", "general"),
                                        m.get("access", "internal"), size, overlap)
            if empty:
                print(f"WARNING {f}: pages {empty} have no text (scanned? needs OCR)")
            out += chunks
    return out


if __name__ == "__main__":      # python -m src.ingest   -> shows what was read, no database needed
    chunks = load_all()
    print(f"{len(chunks)} chunks from {len({c['doc'] for c in chunks})} documents")
    for c in chunks[:5]:
        print(f"- {c['doc']} p.{c['page']} [{c['access']}] {c['text'][:80]}...")
