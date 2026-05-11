from flask import Flask, render_template, request, redirect, url_for, jsonify
from config import DASHSCOPE_API_KEY, DEEPSEEK_API_KEY, DEFAULT_PROVIDER
from kb_manager import get_all_entries, add_file, add_paste, delete_entry
from ai_writer import generate, load_draft, save_draft, list_drafts, delete_draft

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB

PROVIDER_INFO = {
    "dashscope": {"name": "通义千问 (DashScope)", "key_ok": bool(DASHSCOPE_API_KEY)},
    "deepseek": {"name": "DeepSeek", "key_ok": bool(DEEPSEEK_API_KEY)},
}


@app.route("/")
def index():
    entries = get_all_entries()
    drafts = list_drafts()
    return render_template(
        "index.html",
        entries=entries,
        drafts=drafts,
        providers=PROVIDER_INFO,
        default_provider=DEFAULT_PROVIDER,
    )


@app.route("/kb/upload", methods=["POST"])
def kb_upload():
    files = request.files.getlist("files")
    if not files or files[0].filename == "":
        return jsonify({"error": "请选择文件"}), 400
    uploaded = []
    errors = []
    for f in files:
        if f.filename:
            try:
                entry = add_file(f)
                uploaded.append(entry)
            except ValueError as e:
                errors.append(str(e))
    return jsonify({"uploaded": uploaded, "errors": errors})


@app.route("/kb/paste", methods=["POST"])
def kb_paste():
    data = request.get_json()
    title = (data.get("title") or "").strip()
    text = (data.get("text") or "").strip()
    if not title:
        title = text[:30] + "..." if len(text) > 30 else text
    if not text:
        return jsonify({"error": "内容不能为空"}), 400
    entry = add_paste(title, text)
    return jsonify(entry)


@app.route("/kb/delete/<entry_id>", methods=["POST"])
def kb_delete(entry_id):
    delete_entry(entry_id)
    return jsonify({"ok": True})


@app.route("/generate", methods=["POST"])
def do_generate():
    data = request.get_json()
    provider = data.get("provider", DEFAULT_PROVIDER)
    if provider not in PROVIDER_INFO:
        return jsonify({"error": f"不支持的 AI 提供商: {provider}"}), 400
    if not PROVIDER_INFO[provider]["key_ok"]:
        name = PROVIDER_INFO[provider]["name"]
        return jsonify({"error": f"请先在 .env 中配置 {name} 的 API Key"}), 400

    query = (data.get("query") or "").strip()
    style = data.get("style", "tutorial")
    word_count = int(data.get("word_count", 300))
    custom = (data.get("custom_requirements") or "").strip()
    if not query:
        return jsonify({"error": "请输入文案主题"}), 400
    try:
        draft = generate(query, style, word_count, custom, provider=provider)
        return jsonify(draft)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500


@app.route("/projects")
def projects():
    drafts = list_drafts()
    return render_template("projects.html", drafts=drafts, providers=PROVIDER_INFO)


@app.route("/review/<draft_id>")
def review(draft_id):
    draft = load_draft(draft_id)
    if not draft:
        return "草稿不存在", 404
    return render_template("review.html", draft=draft, providers=PROVIDER_INFO)


@app.route("/review/<draft_id>/save", methods=["POST"])
def review_save(draft_id):
    data = request.get_json()
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "内容不能为空"}), 400
    draft = save_draft(draft_id, content)
    return jsonify({"ok": True, "updated_at": draft["updated_at"]})


@app.route("/draft/<draft_id>/delete", methods=["POST"])
def draft_delete(draft_id):
    delete_draft(draft_id)
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("=" * 50)
    print("  小红书文案生成器  Xiaohongshu Writer")
    print(f"  通义千问: {'已配置' if DASHSCOPE_API_KEY else '未配置'}")
    print(f"  DeepSeek: {'已配置' if DEEPSEEK_API_KEY else '未配置'}")
    print("  打开 http://localhost:5000 开始使用")
    print("=" * 50)
    app.run(debug=True, host="0.0.0.0", port=5000)
