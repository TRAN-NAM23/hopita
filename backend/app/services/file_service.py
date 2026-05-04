import os
import re
import unicodedata
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
import openai
import docx2txt
from pypdf import PdfReader
from docx import Document as DocxDocument


def _find_candidate_columns(columns, keywords):
    """Return the first column name that matches any keyword after unicode normalization.

    Normalization removes diacritics and lowercases both column names and keywords so
    that Vietnamese names like "Thành phố" match keywords like "thanh pho".
    """

    def _norm(s: str) -> str:
        s = str(s)
        s = unicodedata.normalize("NFKD", s)
        s = s.encode("ascii", "ignore").decode("ascii")
        return s.lower()

    lc = [_norm(c) for c in columns]
    for k in keywords:
        nk = _norm(k)
        for i, name in enumerate(lc):
            if nk in name:
                return columns[i]
    return None


async def process_uploaded_file(file_path: str, instruction: str, uploader_role: str = "user") -> dict:
    """
    Basic processor for CSV/XLSX files with a few simple natural-language filters.

    Supported filters (Vietnamese-friendly):
      - "sinh nhật trong tháng 5"
      - "đã từng mua sản phẩm X"
      - "ở Hà Nội" / "tỉnh Bình Dương"
      - email domain like "@gmail.com"

    Returns dict with processed_path, rows, message.
    """
    try:
        import pandas as pd
    except Exception as e:
        return {"processed_path": None, "rows": None, "message": f"Pandas not installed: {e}"}

    fp = Path(file_path)
    if not fp.exists():
        return {"processed_path": None, "rows": None, "message": "File not found"}

    try:
        if fp.suffix.lower() in (".xls", ".xlsx"):
            df = pd.read_excel(fp)
        elif fp.suffix.lower() == ".csv":
            df = pd.read_csv(fp)
        else:
            return {"processed_path": None, "rows": None, "message": "Unsupported file type"}
    except Exception as e:
        return {"processed_path": None, "rows": None, "message": f"Failed to read file: {e}"}

    df_filtered = df

    # 1) sinh nhật trong tháng N
    m = re.search(r"sinh\s*nhật.*tháng\s*(\d{1,2})", instruction, flags=re.IGNORECASE | re.UNICODE)
    if m:
        try:
            month = int(m.group(1))
            date_col = _find_candidate_columns(df.columns, ["ngày sinh", "sinh", "birthday", "dob"])
            if date_col:
                df_filtered = df_filtered[pd.to_datetime(df_filtered[date_col], errors="coerce").dt.month == month]
        except Exception:
            pass

    # 2) mua sản phẩm X / đã từng mua X
    m2 = re.search(r"mua(?:\s+sản\s+sản phẩm|\s+sản phẩm)?\s+([^\n\.;,]+)", instruction, flags=re.IGNORECASE | re.UNICODE)
    if m2:
        product_expr = m2.group(1).strip()
        # split by comma, ampersand or the word 'và' / 'va'
        prods = re.split(r",|&|\bva\b|\bvà\b", product_expr, flags=re.IGNORECASE)
        prods = [p.strip() for p in prods if p.strip()]
        prod_col = _find_candidate_columns(df.columns, ["product", "sản phẩm", "item", "order", "purchase", "products"])
        if prod_col and prods:
            try:
                mask = False
                for p in prods:
                    mask = mask | df_filtered[prod_col].astype(str).str.casefold().str.contains(p.casefold(), na=False)
                df_filtered = df_filtered[mask]
            except Exception:
                pass

    # 3) địa chỉ / tỉnh / thành phố
    m3 = re.search(r"(?:ở|thành phố|tỉnh)\s+([^\n\.;,]+)", instruction, flags=re.IGNORECASE | re.UNICODE)
    if m3:
        place = m3.group(1).strip()
        place_col = _find_candidate_columns(df.columns, ["city", "thành phố", "tỉnh", "address", "địa chỉ"])
        if place_col:
            try:
                df_filtered = df_filtered[df_filtered[place_col].astype(str).str.casefold().str.contains(place.casefold(), na=False)]
            except Exception:
                pass

    # 4) email domain filter (e.g., '@gmail.com')
    m4 = re.search(r"@([\w\.-]+)", instruction)
    if m4:
        domain = m4.group(1)
        email_col = _find_candidate_columns(df.columns, ["email", "e-mail", "mail"])
        if email_col:
            try:
                df_filtered = df_filtered[df_filtered[email_col].astype(str).str.casefold().str.contains(domain.casefold(), na=False)]
            except Exception:
                pass

    # 5) mã sinh viên / numeric id filter (e.g., 'Mã sinh viên 2255010054')
    m5 = re.search(r"m(?:ã|a)\s*sinh\s*viên[:\s]*([0-9\,\.eE\+\-]+)", instruction, flags=re.IGNORECASE)
    if m5:
        val = m5.group(1).strip()
        id_col = _find_candidate_columns(df.columns, ["mã sinh viên", "mã", "msv", "id", "student id"])
        if id_col:
            try:
                import pandas as _pd

                val_num = None
                try:
                    val_num = float(val.replace(',', ''))
                except Exception:
                    val_num = None

                if val_num is not None:
                    ser = _pd.to_numeric(df_filtered[id_col], errors='coerce')
                    if ser.notnull().any():
                        mask = ser == val_num
                    else:
                        mask = df_filtered[id_col].astype(str).str.contains(val, case=False, na=False)
                else:
                    mask = df_filtered[id_col].astype(str).str.contains(val, case=False, na=False)

                df_filtered = df_filtered[mask]
            except Exception:
                pass

    # 6) Nhóm filter (e.g., 'Nhóm 1')
    m6 = re.search(r"\bnh(?:o|ó)m\b[:\s]*([0-9A-Za-z\-]+)", instruction, flags=re.IGNORECASE | re.UNICODE)
    if m6:
        grp = m6.group(1).strip()
        grp_col = _find_candidate_columns(df.columns, ["nhóm", "group"])
        if grp_col:
            try:
                df_filtered = df_filtered[df_filtered[grp_col].astype(str).str.casefold().str.contains(grp.casefold(), na=False)]
            except Exception:
                pass

    # 7) generic pattern: look for "<column> <value>" where <column> matches column names
    try:
        for col in df.columns:
            # skip columns already handled
            col_norm = str(col).lower()
            if any(k in col_norm for k in ['ngày sinh', 'sinh', 'email', 'product', 'nhóm', 'mã', 'id']):
                continue
            pat = re.compile(re.escape(str(col)) + r"[:\s]+([^\n\.;,]+)", flags=re.IGNORECASE)
            mcol = pat.search(instruction)
            if mcol:
                val = mcol.group(1).strip()
                try:
                    df_filtered = df_filtered[df_filtered[col].astype(str).str.casefold().str.contains(val.casefold(), na=False)]
                except Exception:
                    pass
                break
    except Exception:
        pass

    # save output
    out_path = str(fp.with_name(fp.stem + "_filtered.xlsx"))
    try:
        df_filtered.to_excel(out_path, index=False)
    except Exception as e:
        return {"processed_path": None, "rows": None, "message": f"Failed to write output: {e}"}

    return {"processed_path": out_path, "rows": len(df_filtered), "message": "OK"}


async def save_uploaded_file(upload_file: UploadFile) -> str:
    upload_dir = Path(__file__).resolve().parent.parent.parent / "uploaded_files"
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / upload_file.filename
    with file_path.open("wb") as buffer:
        content = await upload_file.read()
        buffer.write(content)

    return str(file_path)


async def summarize_document(file_path: str, max_lines: int = 20) -> dict:
    """
    Extract text from a .txt/.docx/.pdf file, ask the LLM to summarize it into
    up to `max_lines` lines, and optionally write a Word document with the summary.

    Returns: dict with keys `summary` (str) and `docx_path` (str or None) and `error` if any.
    """
    fp = Path(file_path)
    if not fp.exists():
        return {"summary": None, "docx_path": None, "error": "File not found"}

    # Extract text
    try:
        suffix = fp.suffix.lower()
        if suffix == ".txt":
            with fp.open("r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        elif suffix == ".docx":
            content = docx2txt.process(str(fp)) or ""
        elif suffix == ".pdf":
            reader = PdfReader(str(fp))
            parts = []
            for page in reader.pages:
                try:
                    parts.append(page.extract_text() or "")
                except Exception:
                    parts.append("")
            content = "\n".join(parts)
        else:
            return {"summary": None, "docx_path": None, "error": "Unsupported file type"}
    except Exception as e:
        return {"summary": None, "docx_path": None, "error": f"Failed to extract text: {e}"}

    # Safety: trim content if extremely long to avoid token limits
    max_chars = 20000
    if len(content) > max_chars:
        content = content[:max_chars] + "\n\n...[truncated]..."

    # Build prompt in Vietnamese per user's instruction
    prompt = (
        "Đây là nội dung file:\n\n" + content + "\n\n"
        + f"Người dùng muốn tóm tắt thành {max_lines} dòng. Hãy viết tóm tắt ngắn gọn, rõ ràng, và đánh số các dòng nếu cần."
    )

    # Call OpenAI (uses OPENAI_API_KEY in env). Model can be overridden via OPENAI_MODEL.
    try:
        openai.api_key = os.getenv("OPENAI_API_KEY")
        model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

        resp = openai.ChatCompletion.create(
            model=model,
            messages=[
                {"role": "system", "content": "Bạn là một trợ lý hữu ích, tóm tắt nội dung văn bản bằng tiếng Việt."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1500,
        )
        summary = resp["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return {"summary": None, "docx_path": None, "error": f"LLM call failed: {e}"}

    # Optionally write a .docx with the summary so user can download
    try:
        out_dir = Path(__file__).resolve().parent.parent.parent / "uploaded_files"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / (fp.stem + "_tomtat.docx")
        doc = DocxDocument()
        for line in summary.splitlines():
            doc.add_paragraph(line)
        doc.save(str(out_path))
        docx_path = str(out_path)
    except Exception:
        docx_path = None

    return {"summary": summary, "docx_path": docx_path, "error": None}