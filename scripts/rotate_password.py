#!/usr/bin/env python3
"""每周密码轮换：生成随机密码，写入 web/data/password.json，可选推送到 IM webhook。"""
import json
import os
import random
import string
import sys
from datetime import datetime, timedelta
from urllib import request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(PROJECT_DIR, "config.json")
PASSWORD_PATH = os.path.join(PROJECT_DIR, "web", "data", "password.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_password(length=8):
    chars = string.ascii_letters + string.digits
    # 去掉容易混淆的字符: 0OoIl1
    safe = "".join(c for c in chars if c not in "0OoIl1")
    return "".join(random.choices(safe, k=length))


def save_password(password: str):
    now = datetime.now()
    expires = now + timedelta(days=7)
    data = {
        "password": password,
        "generated_at": now.strftime("%Y-%m-%d %H:%M"),
        "expires_at": expires.strftime("%Y-%m-%d %H:%M"),
        "hint": "密码每周一自动更新，有效至下周一",
    }
    os.makedirs(os.path.dirname(PASSWORD_PATH), exist_ok=True)
    with open(PASSWORD_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def send_webhook(webhook_url: str, password: str, expires: str):
    import json as _json

    payload = _json.dumps({
        "msgtype": "text",
        "text": {
            "content": (
                f"🔐 ZH Art Asset Manager 本周密码已更新\n"
                f"密码: {password}\n"
                f"有效期至: {expires}\n"
                f"访问: file://{PROJECT_DIR}/web/index.html"
            )
        }
    }).encode("utf-8")

    req = request.Request(webhook_url, data=payload, headers={
        "Content-Type": "application/json"
    })
    with request.urlopen(req, timeout=10) as resp:
        return resp.read().decode("utf-8")


def main():
    print("🔄 正在生成新密码...")
    password = generate_password()
    data = save_password(password)

    print(f"✅ 新密码: {data['password']}")
    print(f"📅 有效期: {data['generated_at']} → {data['expires_at']}")

    config = load_config()
    auth = config.get("auth", {})
    webhook_url = auth.get("webhook_url", "")

    if webhook_url and "placeholder" not in webhook_url.lower() and webhook_url.startswith("http"):
        try:
            result = send_webhook(webhook_url, data["password"], data["expires_at"])
            print(f"📤 Webhook 推送成功: {result}")
        except Exception as e:
            print(f"⚠️  Webhook 推送失败: {e}", file=sys.stderr)
    else:
        print("⏭️  跳过 Webhook（未配置或为占位符）")

    return 0


if __name__ == "__main__":
    sys.exit(main())
