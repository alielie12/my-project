import json
import os
import uuid
import time
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
from config import KB_DIR, INDEX_FILE, ALLOWED_EXTENSIONS


def _load_index():
    if not os.path.exists(INDEX_FILE):
        return []
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_index(entries):
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def get_all_entries():
    return _load_index()


def add_file(file_storage):
    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"不支持的文件类型: .{ext}，仅支持 {', '.join(ALLOWED_EXTENSIONS)}")

    file_id = uuid.uuid4().hex[:12]
    save_path = os.path.join(KB_DIR, f"{file_id}_{filename}")
    file_storage.save(save_path)

    if ext == "pdf":
        reader = PdfReader(save_path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        with open(save_path, "r", encoding="utf-8") as f:
            text = f.read()

    entries = _load_index()
    entry = {
        "id": file_id,
        "type": "file",
        "name": filename,
        "path": save_path,
        "content": text,
        "size": len(text),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    entries.append(entry)
    _save_index(entries)
    return entry


def add_paste(title, text):
    paste_id = uuid.uuid4().hex[:12]
    entries = _load_index()
    entry = {
        "id": paste_id,
        "type": "paste",
        "name": title,
        "content": text,
        "size": len(text),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    entries.append(entry)
    _save_index(entries)
    return entry


def delete_entry(entry_id):
    entries = _load_index()
    entry = next((e for e in entries if e["id"] == entry_id), None)
    if entry and entry["type"] == "file" and os.path.exists(entry["path"]):
        os.remove(entry["path"])
    entries = [e for e in entries if e["id"] != entry_id]
    _save_index(entries)


def get_all_content():
    entries = _load_index()
    parts = []
    for e in entries:
        parts.append(f"【{e['name']}】\n{e['content']}")
    return "\n\n---\n\n".join(parts)
