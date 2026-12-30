"""管理员后台用户与权限管理辅助模块（固定唯一用户名 + 密码机制，直接读写 MongoDB LibreChat.users）。"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import bcrypt
from bson import ObjectId
from pymongo import MongoClient

ALLOWED_ROLES: tuple[str, ...] = ("USER", "ADMIN")
INTERNAL_EMAIL_DOMAIN = "visionkb.local"
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")


def format_display_username(email: str, username: str = "") -> str:
    """提取固定唯一用户名用于前端/后台无歧义展示。"""
    u = (username or "").strip()
    if u:
        return u
    e = (email or "").strip()
    if e.lower().endswith(f"@{INTERNAL_EMAIL_DOMAIN}"):
        return e.split("@", 1)[0]
    return e


def normalize_fixed_account(raw_username: str, raw_email: str = "") -> tuple[str, str, str | None]:
    """将输入统一归一为 (fixed_username, canonical_email, error_message)。"""
    candidate = (raw_username or "").strip()
    if not candidate and raw_email.strip():
        e = raw_email.strip().lower()
        if e.endswith(f"@{INTERNAL_EMAIL_DOMAIN}"):
            candidate = e.split("@", 1)[0]
        elif "@" in e:
            uname = re.sub(r"[^a-zA-Z0-9_.-]", "_", e.split("@", 1)[0])[:32]
            return uname or "user", e, None
        else:
            candidate = e
    if "@" in candidate:
        e = candidate.lower()
        if e.endswith(f"@{INTERNAL_EMAIL_DOMAIN}"):
            candidate = e.split("@", 1)[0]
        else:
            uname = re.sub(r"[^a-zA-Z0-9_.-]", "_", e.split("@", 1)[0])[:32]
            return uname or "user", e, None

    if not USERNAME_RE.match(candidate):
        return "", "", "用户名需为 3～32 位字母、数字、下划线(_)、点(.)或连字符(-)"
    fixed = candidate.lower()
    return fixed, f"{fixed}@{INTERNAL_EMAIL_DOMAIN}", None


def list_users_structured(mongo_uri: str) -> list[dict[str, str]]:
    """查询 LibreChat 用户列表（统一返回固定唯一 username 字段）。"""
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        db = client.get_default_database()
        cursor = db["users"].find(
            {},
            {"email": 1, "name": 1, "username": 1, "role": 1, "createdAt": 1},
        ).sort("createdAt", -1)
        items: list[dict[str, str]] = []
        for doc in cursor:
            email = str(doc.get("email") or "")
            raw_u = str(doc.get("username") or "")
            disp_u = format_display_username(email, raw_u)
            items.append({
                "email": email,
                "username": disp_u,
                "name": disp_u,
                "role": str(doc.get("role") or "USER"),
                "created_at": str(doc.get("createdAt") or "")[:19],
            })
        return items


def list_users(mongo_uri: str) -> list[dict[str, Any]]:
    return [
        {"用户名": u["username"], "内部标识": u["email"], "角色": u["role"], "创建时间": u["created_at"]}
        for u in list_users_structured(mongo_uri)
    ]


def update_user_role(mongo_uri: str, account: str, role: str) -> tuple[bool, str]:
    """按固定用户名或内部邮箱更新角色（USER / ADMIN）。"""
    if role not in ALLOWED_ROLES:
        return False, "角色仅支持 USER 或 ADMIN"
    cleaned = account.strip().lower()
    if not cleaned:
        return False, "请指定目标用户名"
    target_email = cleaned if "@" in cleaned else f"{cleaned}@{INTERNAL_EMAIL_DOMAIN}"
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        db = client.get_default_database()
        res = db["users"].update_one(
            {"$or": [{"email": target_email}, {"username": cleaned}]},
            {"$set": {"role": role}},
        )
    if res.matched_count == 0:
        return False, f"未找到用户 {account}"
    disp = format_display_username(target_email)
    return True, f"已将用户「{disp}」角色更新为 {role}"


def create_user_via_librechat(
    librechat_url: str,
    mongo_uri: str,
    email: str = "",
    name: str = "",
    username: str = "",
    password: str = "",
    role: str = "USER",
) -> tuple[bool, str]:
    """管理员直接创建固定用户名账号（写入 MongoDB $2a$10$ bcrypt 哈希，不受 ALLOW_REGISTRATION=false 限制）。"""
    _ = (librechat_url, name)
    if role not in ALLOWED_ROLES:
        return False, "角色仅支持 USER 或 ADMIN"
    if len(password or "") < 8:
        return False, "初始密码长度至少 8 位"

    fixed_username, canonical_email, err = normalize_fixed_account(username, email)
    if err:
        return False, err

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10, prefix=b"2a")).decode("utf-8")
    now = datetime.now(timezone.utc)

    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        db = client.get_default_database()
        existing = db["users"].find_one(
            {"$or": [{"email": canonical_email}, {"username": fixed_username}]},
            {"_id": 1},
        )
        if existing:
            return False, f"用户名「{fixed_username}」已存在，用户名全局唯一不可重复"

        skill_ids = [
            str(doc["_id"])
            for doc in db["skills"].find({"name": {"$not": {"$regex": "^__deleted__"}}}, {"_id": 1})
        ]
        skill_states = {sid: True for sid in skill_ids}
        email_parts = [p for p in re.split(r"[@.]", canonical_email) if p]

        db["users"].insert_one({
            "name": fixed_username,
            "username": fixed_username,
            "email": canonical_email,
            "emailVerified": True,
            "password": pw_hash,
            "avatar": None,
            "provider": "local",
            "role": role,
            "plugins": [],
            "twoFactorEnabled": False,
            "termsAccepted": True,
            "termsAcceptedAt": now,
            "personalization": {"memories": True, "statefulCodeEnvironment": "user", "_id": ObjectId()},
            "pinnedOrder": [],
            "backupCodes": [],
            "refreshToken": [],
            "favorites": [],
            "skillStates": skill_states,
            "createdAt": now,
            "updatedAt": now,
            "nameTokens": [fixed_username],
            "emailTokens": [canonical_email, *email_parts],
            "usernameTokens": [fixed_username],
            "__v": 0,
        })
    return True, f"已创建固定用户名账号「{fixed_username}」（角色：{role}）"
