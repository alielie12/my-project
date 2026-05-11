import json
import os
import time
import uuid
import requests
from config import DASHSCOPE_API_KEY, DEEPSEEK_API_KEY, DRAFTS_DIR
from kb_manager import get_all_content

PROVIDERS = {
    "dashscope": {
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "model": "qwen-plus",
        "api_key_attr": "DASHSCOPE_API_KEY",
    },
    "deepseek": {
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
        "api_key_attr": "DEEPSEEK_API_KEY",
    },
}

STYLE_PROMPTS = {
    "tutorial": "你是一个小红书博主，擅长写教程类笔记。请用「干货分享」的口吻，分步骤清晰地讲解，段落短小、多用emoji标记要点。",
    "recommend": "你是一个小红书博主，擅长写好物种草笔记。请用真实体验的口吻，描述使用感受和效果，有亲和力，适当使用emoji。",
    "vlog": "你是一个小红书博主，擅长写Vlog分享类笔记。请用轻松日常的口吻，像和朋友聊天一样自然地叙述，带上生活气息。",
    "list": "你是一个小红书博主，擅长写清单/合集类笔记。请用清晰有条理的方式列出要点，每个要点用emoji开头，简洁有力。",
}


def generate(query, style="tutorial", word_count=300, custom_requirements="", provider="dashscope"):
    p = PROVIDERS.get(provider, PROVIDERS["dashscope"])
    api_key = DASHSCOPE_API_KEY if provider == "dashscope" else DEEPSEEK_API_KEY

    kb_content = get_all_content()
    has_kb = bool(kb_content.strip())

    system_prompt = STYLE_PROMPTS.get(style, STYLE_PROMPTS["tutorial"])
    system_prompt += (
        "\n\n核心规则：你必须严格基于用户提供的知识库资料来撰写文案。"
        "知识库中的具体信息、数据、案例必须直接引用到文案中。"
        "不要编造知识库中没有的内容。"
        "\n\n输出要求：\n"
        "1. 标题要吸引眼球，用emoji点缀\n"
        "2. 正文分段清晰，每段2-4句话\n"
        "3. 结尾加上3-5个相关话题标签 #标签\n"
        "4. 整体文案适合发布到小红书平台\n"
        f"5. 正文字数控制在约{word_count}字左右"
    )

    # KB content goes into the USER message so the model treats it as the primary reference
    if has_kb:
        user_prompt = (
            "【以下是你必须参考的知识库资料，请严格基于这些内容撰写文案，直接引用其中的信息和数据：】\n\n"
            f"{kb_content}\n\n"
            "---\n"
            f"请基于以上知识库内容，撰写一篇关于「{query}」的小红书文案。"
        )
    else:
        user_prompt = (
            "⚠️ 当前知识库为空，请基于你的通用知识撰写。\n"
            f"请撰写一篇关于「{query}」的小红书文案。"
        )

    if custom_requirements:
        user_prompt += f"\n额外要求：{custom_requirements}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": p["model"],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.85,
        "max_tokens": 2048,
    }
    resp = requests.post(p["url"], headers=headers, json=payload, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"AI 调用失败 ({resp.status_code}): {resp.text[:200]}")

    data = resp.json()
    content = data["choices"][0]["message"]["content"]

    draft_id = uuid.uuid4().hex[:12]
    draft = {
        "id": draft_id,
        "query": query,
        "style": style,
        "provider": provider,
        "word_count": word_count,
        "custom_requirements": custom_requirements,
        "content": content,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _save_draft(draft)
    return draft


def _save_draft(draft):
    path = os.path.join(DRAFTS_DIR, f"{draft['id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(draft, f, ensure_ascii=False, indent=2)


def load_draft(draft_id):
    path = os.path.join(DRAFTS_DIR, f"{draft_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_draft(draft_id, content):
    draft = load_draft(draft_id)
    if not draft:
        raise FileNotFoundError(f"草稿 {draft_id} 不存在")
    draft["content"] = content
    draft["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save_draft(draft)
    return draft


def list_drafts():
    drafts = []
    if not os.path.exists(DRAFTS_DIR):
        return drafts
    for filename in sorted(os.listdir(DRAFTS_DIR), reverse=True):
        if filename.endswith(".json"):
            with open(os.path.join(DRAFTS_DIR, filename), "r", encoding="utf-8") as f:
                d = json.load(f)
                drafts.append(
                    {
                        "id": d["id"],
                        "query": d["query"],
                        "style": d["style"],
                        "created_at": d["created_at"],
                        "updated_at": d.get("updated_at", d["created_at"]),
                        "preview": d["content"][:80] + "...",
                    }
                )
    return drafts


def delete_draft(draft_id):
    path = os.path.join(DRAFTS_DIR, f"{draft_id}.json")
    if os.path.exists(path):
        os.remove(path)
