"""
Akosotto — Document Text Extractor
CSY2088 Group Project (AI) | 2025-26
Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath · Mohammed Badru Zhaman · Muhammad Huzaifa Shafique

Supports: PDF, DOCX, PPTX, TXT
Returns plain text for storage and RAG injection into GPT prompts.
"""
import os, re

MAX_CHARS = 40_000   # cap stored text per document


def extract_text(filepath: str, filename: str) -> str:
    """
    Extract plain text from a file.
    filepath = absolute path to the uploaded temp file
    filename = original filename (used to detect extension)
    Returns extracted text string (up to MAX_CHARS chars).
    """
    ext = os.path.splitext(filename)[1].lower()
    try:
        if ext == ".pdf":
            return _from_pdf(filepath)
        elif ext in (".docx", ".doc"):
            return _from_docx(filepath)
        elif ext in (".pptx", ".ppt"):
            return _from_pptx(filepath)
        elif ext == ".txt":
            return _from_txt(filepath)
        else:
            return ""
    except Exception as e:
        return f"[Text extraction failed: {e}]"


# ──────────────────────────────────────────────────────────
#  PDF  (pdfplumber)
# ──────────────────────────────────────────────────────────
def _from_pdf(path: str) -> str:
    # Try pdfplumber first (best layout-aware extraction)
    try:
        import pdfplumber
        pages = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages[:60]:
                text = page.extract_text()
                if text:
                    pages.append(text.strip())
        result = _clean("\n\n".join(pages))
        if result and len(result.split()) > 10:
            return result
        # Fewer than 10 words extracted → likely a scanned PDF; fall through
    except ImportError:
        pass
    except Exception:
        pass

    # Fallback: pypdf (lighter, handles more edge cases)
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        pages = []
        for page in reader.pages[:60]:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text.strip())
        result = _clean("\n\n".join(pages))
        if result and len(result.split()) > 5:
            return result
    except ImportError:
        pass
    except Exception:
        pass

    return ("[Could not extract text from this PDF. It may be a scanned/image-only PDF. "
            "Try converting it to text-based PDF first, or paste the content into a .txt file.]")


# ──────────────────────────────────────────────────────────
#  DOCX  (python-docx)
# ──────────────────────────────────────────────────────────
def _from_docx(path: str) -> str:
    try:
        from docx import Document
        doc = Document(path)
        paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        # Also grab table cells
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    t = cell.text.strip()
                    if t and t not in paras:
                        paras.append(t)
        return _clean("\n".join(paras))
    except ImportError:
        return "[DOCX extraction requires python-docx: pip install python-docx]"


# ──────────────────────────────────────────────────────────
#  PPTX  (python-pptx)
# ──────────────────────────────────────────────────────────
def _from_pptx(path: str) -> str:
    try:
        from pptx import Presentation
        prs = Presentation(path)
        slides = []
        for i, slide in enumerate(prs.slides, 1):
            lines = [f"[Slide {i}]"]
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    lines.append(shape.text.strip())
            if len(lines) > 1:
                slides.append("\n".join(lines))
        return _clean("\n\n".join(slides))
    except ImportError:
        return "[PPTX extraction requires python-pptx: pip install python-pptx]"


# ──────────────────────────────────────────────────────────
#  TXT
# ──────────────────────────────────────────────────────────
def _from_txt(path: str) -> str:
    # Try UTF-8 first; fall back to latin-1 for Windows-created files
    for enc in ("utf-8", "latin-1"):
        try:
            with open(path, "r", encoding=enc, errors="replace") as fh:
                return _clean(fh.read())
        except UnicodeDecodeError:
            continue
    # Last resort: binary read decoded as ASCII
    with open(path, "rb") as fh:
        return _clean(fh.read().decode("ascii", errors="replace"))


# ──────────────────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────────────────
def _clean(text: str) -> str:
    """Remove excessive whitespace and cap length."""
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {3,}', ' ', text)
    return text.strip()[:MAX_CHARS]


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    Split text into overlapping chunks for RAG injection.
    Returns list of chunk strings.
    """
    if not text:
        return []
    words = text.split()
    chunks = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk:
            chunks.append(chunk)
        if i + chunk_size >= len(words):
            break
    return chunks


def summarise_document(content_text: str, filename: str) -> str:
    """
    Use GPT to produce a compact ~300-word bullet-point summary of a document.
    Called ONCE at upload time. Returns summary string, or "" on failure.

    Token cost: ~(content_tokens_sampled + 400 output) — one-time per upload.
    """
    if not content_text or len(content_text) < 100:
        return ""
    try:
        from config import get_api_key, get_model
        api_key = get_api_key()
        if not api_key:
            return ""
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        # Sample up to 6000 chars of the document (≈1500 tokens) for summarisation
        sample = content_text[:6000]
        if len(content_text) > 6000:
            # Also grab the last 1000 chars — often has conclusions/references
            sample += "\n...\n" + content_text[-1000:]

        prompt = (
            f"You are summarising a university course document called '{filename}' for a student assistant chatbot.\n\n"
            "Create a concise summary in bullet points covering:\n"
            "• Main topic / module it relates to\n"
            "• Key concepts, theories, or methods covered\n"
            "• Important dates, deadlines, or requirements (if any)\n"
            "• Key terms and definitions (if any)\n"
            "• Any assessment or submission details\n\n"
            "Keep the total summary under 300 words. Use plain text bullet points (•). "
            "Do NOT include preamble like 'Here is a summary'. Start directly with bullets.\n\n"
            f"DOCUMENT CONTENT:\n{sample}"
        )

        resp = client.chat.completions.create(
            model=get_model(),
            messages=[{"role": "user", "content": prompt}],
            max_tokens=450,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()

    except Exception as e:
        # Never crash the upload over summarisation failure
        return ""


def extract_info_from_doc(content_text: str, filename: str) -> list:
    """
    Use GPT to extract structured information from a document:
    deadlines, module code, module leader name/email.

    Returns a list of dicts, each with keys:
        title        – e.g. "Coursework 1 submission"
        due_date     – ISO-like string e.g. "2025-03-14" or "" if unknown
        description  – brief detail (weight, submission method, etc.)
        module_code  – e.g. "CSY2088" or ""
        leader_name  – full name or ""
        leader_email – email address or ""

    Returns [] on failure (never raises).
    """
    if not content_text or len(content_text) < 50:
        return []
    try:
        from config import get_api_key, get_model
        api_key = get_api_key()
        if not api_key:
            return []
        from openai import OpenAI
        import json as _json
        client = OpenAI(api_key=api_key)

        sample = content_text[:8000]
        if len(content_text) > 8000:
            sample += "\n...\n" + content_text[-2000:]

        prompt = (
            f"Extract structured information from this university document called '{filename}'.\n\n"
            "Return a JSON array. Each element should be one of:\n"
            "  - A deadline/assessment: {\"type\": \"deadline\", \"title\": \"...\", \"due_date\": \"YYYY-MM-DD or empty\", \"description\": \"weight, submission method, etc.\", \"module_code\": \"e.g. CSY2088 or empty\"}\n"
            "  - Module leader info:    {\"type\": \"leader\", \"leader_name\": \"Full Name\", \"leader_email\": \"email or empty\", \"module_code\": \"e.g. CSY2088 or empty\"}\n\n"
            "Rules:\n"
            "- Only include items clearly stated in the document\n"
            "- For dates, convert to YYYY-MM-DD format; use empty string if unclear\n"
            "- If no relevant items found, return []\n"
            "- Return ONLY the JSON array, no explanation\n\n"
            f"DOCUMENT:\n{sample}"
        )

        resp = client.chat.completions.create(
            model=get_model(),
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800,
            temperature=0.1,
            response_format={"type": "json_object"} if "gpt-4" in get_model() else None,
        )

        raw = resp.choices[0].message.content.strip()

        # Extract JSON array — GPT sometimes wraps it in {"items": [...]}
        if raw.startswith("{"):
            parsed = _json.loads(raw)
            # Try common wrapper keys
            for key in ("items", "data", "results", "deadlines", "entries"):
                if key in parsed and isinstance(parsed[key], list):
                    raw_list = parsed[key]
                    break
            else:
                # Use all list values if any
                raw_list = next((v for v in parsed.values() if isinstance(v, list)), [])
        else:
            raw_list = _json.loads(raw)

        results = []
        leader_item = None
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "leader":
                leader_item = {
                    "title":        "",
                    "due_date":     "",
                    "description":  "",
                    "module_code":  item.get("module_code", ""),
                    "leader_name":  item.get("leader_name", ""),
                    "leader_email": item.get("leader_email", ""),
                }
            else:
                results.append({
                    "title":        item.get("title", "Deadline"),
                    "due_date":     item.get("due_date", ""),
                    "description":  item.get("description", ""),
                    "module_code":  item.get("module_code", ""),
                    "leader_name":  item.get("leader_name", ""),
                    "leader_email": item.get("leader_email", ""),
                })

        # Merge leader info into each deadline item if the item lacks it
        if leader_item:
            for r in results:
                if not r["leader_name"]:
                    r["leader_name"]  = leader_item["leader_name"]
                    r["leader_email"] = leader_item["leader_email"]
                if not r["module_code"]:
                    r["module_code"] = leader_item["module_code"]
            # Also store the leader row itself so we can update module leader
            results.append(leader_item)

        return results

    except Exception:
        return []


def find_relevant_chunks(query: str, text: str, top_k: int = 3) -> list[str]:
    """
    Simple keyword-based relevance: score chunks by how many query words they contain.
    Returns the top_k most relevant chunks.
    """
    if not text:
        return []
    chunks = chunk_text(text)
    if not chunks:
        return []

    query_words = set(re.sub(r'[^\w\s]', '', query.lower()).split())
    scored = []
    for c in chunks:
        c_lower = c.lower()
        score = sum(1 for w in query_words if w in c_lower and len(w) > 2)
        scored.append((score, c))

    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:top_k] if scored[0][0] > 0]
