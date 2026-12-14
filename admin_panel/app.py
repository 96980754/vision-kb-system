"""机器视觉知识库管理员看板（Streamlit）。

功能：审计日志筛选查看、商业 API 分析高频缺参/未收录记录、管理员审核反哺 LightRAG。
仅通过 PostgreSQL 与 LightRAG HTTP API 交互，不导入 mcp_server 模块。
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
import pandas as pd
import streamlit as st
from openai import OpenAI
from sqlalchemy import Engine, create_engine, text

st.set_page_config(page_title=os.getenv("ADMIN_PANEL_TITLE", "管理员看板"), layout="wide")


def get_engine() -> Engine:
    database_url = os.environ["DATABASE_URL"]
    return create_engine(database_url, pool_pre_ping=True)


def load_logs(
    engine: Engine,
    tool_filter: str | None = None,
    review_filter: str | None = None,
    keyword: str | None = None,
) -> pd.DataFrame:
    clauses = ["1 = 1"]
    params: dict[str, Any] = {}
    if tool_filter:
        clauses.append("tool_name = :tool_name")
        params["tool_name"] = tool_filter
    if review_filter:
        clauses.append("review_status = :review_status")
        params["review_status"] = review_filter
    if keyword:
        clauses.append("(COALESCE(question, '') ILIKE :keyword OR COALESCE(solution_json::text, '') ILIKE :keyword)")
        params["keyword"] = f"%{keyword}%"
    sql = (
        "SELECT id, created_at, question, tool_name, tool_args, missing_fields, result_summary, "
        "solution_json, review_status, error_message FROM audit_logs WHERE "
        + " AND ".join(clauses)
        + " ORDER BY id DESC LIMIT 200"
    )
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return pd.DataFrame([dict(row) for row in rows])


def collect_missing_records(engine: Engine) -> list[dict[str, Any]]:
    sql = text(
        "SELECT question, tool_name, missing_fields, result_summary FROM audit_logs "
        "WHERE review_status = 'pending' AND ("
        "jsonb_array_length(missing_fields) > 0 OR result_summary LIKE '%参数库未收录%' "
        "OR result_summary LIKE '%缺失%' OR error_message IS NOT NULL) "
        "ORDER BY created_at DESC LIMIT 100"
    )
    with engine.connect() as conn:
        rows = conn.execute(sql).mappings().all()
    return [dict(row) for row in rows]


def request_optimization_advice(records: list[dict[str, Any]]) -> str:
    base_url = os.environ["LLM_BASE_URL"]
    api_key = os.environ["LLM_API_KEY"]
    model = os.environ["LLM_MODEL"]
    summary = json.dumps(records, ensure_ascii=False, default=str)[:12000]
    prompt = (
        "你是机器视觉选型系统架构师。以下是管理员日志中高频出现的“参数库未收录/缺参”记录：\n"
        f"{summary}\n请归纳高频缺失字段与未补录品类，并输出 3~5 条可执行的系统优化建议（不要编造参数）。"
    )
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=60)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "只输出中文、结构化、可执行的优化建议。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def push_to_lightrag(record: dict[str, Any]) -> tuple[bool, str]:
    base_url = (os.environ["LIGHTRAG_BASE_URL"]).rstrip("/")
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("LIGHTRAG_API_KEY")
    if api_key:
        headers["X-API-Key"] = api_key
    record_id = record.get("id")
    file_source = f"audit-log-{record_id}.txt" if record_id is not None else "admin-feedback-manual.txt"
    text_content = (
        f"问题：{record.get('question') or '未记录'}\n"
        f"工具：{record.get('tool_name')}\n"
        f"方案/结果：{record.get('solution_json') or record.get('result_summary') or ''}"
    )
    timeout = float(os.getenv("LIGHTRAG_TIMEOUT_SECONDS") or "60")
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(
                f"{base_url}/documents/text",
                json={"text": text_content, "file_source": file_source},
                headers=headers,
            )
        if response.status_code == 409:
            return True, "该记录已存在于 LightRAG 知识库队列中"
        response.raise_for_status()
        return True, "已推送到 LightRAG 入库队列"
    except httpx.TimeoutException:
        return False, "LightRAG 推送超时，请稍后重试"
    except httpx.HTTPStatusError as exc:
        return False, f"LightRAG 返回异常状态码 {exc.response.status_code}"
    except httpx.RequestError:
        return False, "LightRAG 服务暂不可用，请检查容器状态"


def update_review_status(engine: Engine, log_id: int, status: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE audit_logs SET review_status = :status WHERE id = :log_id"),
            {"status": status, "log_id": log_id},
        )


def main() -> None:
    st.title(os.getenv("ADMIN_PANEL_TITLE", "机器视觉知识库管理员看板"))
    try:
        engine = get_engine()
    except KeyError:
        st.error("缺少 DATABASE_URL 环境变量，无法连接审计数据库")
        return

    tab_logs, tab_advice, tab_feedback = st.tabs(["审计日志", "AI 优化建议", "审核反哺 LightRAG"])

    with tab_logs:
        col1, col2, col3 = st.columns(3)
        tool = col1.text_input("按工具名筛选（留空全部）")
        review = col2.selectbox("审核状态", ["", "pending", "approved", "rejected"])
        keyword = col3.text_input("关键词（问题/方案）")
        try:
            frame = load_logs(engine, tool or None, review or None, keyword or None)
        except Exception as exc:  # noqa: BLE001
            st.error(f"读取审计日志失败：{type(exc).__name__}")
            frame = pd.DataFrame()
        st.caption(f"共 {len(frame)} 条记录（最多展示最新 200 条）")
        st.dataframe(frame, use_container_width=True, hide_index=True)

    with tab_advice:
        if st.button("分析高频“未收录/缺参”记录并生成优化建议"):
            try:
                records = collect_missing_records(engine)
                if not records:
                    st.info("暂无未收录或缺参记录")
                else:
                    with st.spinner("正在调用商业大模型分析..."):
                        advice = request_optimization_advice(records)
                    st.markdown(advice)
            except Exception as exc:  # noqa: BLE001
                st.error(f"AI 分析失败：{type(exc).__name__}，请检查 LLM 环境变量配置")

    with tab_feedback:
        try:
            pending = load_logs(engine, review_filter="pending")
        except Exception as exc:  # noqa: BLE001
            st.error(f"读取待审核记录失败：{type(exc).__name__}")
            pending = pd.DataFrame()
        if pending.empty:
            st.info("暂无待审核记录")
        else:
            options = {
                int(row["id"]): f"#{row['id']} [{row['tool_name']}] {(row['question'] or '')[:60]}"
                for _, row in pending.iterrows()
            }
            selected_id = st.selectbox("选择要审核的记录", list(options.keys()), format_func=lambda key: options[key])
            selected_row = pending[pending["id"] == selected_id].iloc[0].to_dict()
            st.json({key: str(value) for key, value in selected_row.items()})
            col_approve, col_reject = st.columns(2)
            if col_approve.button("审核通过并反哺 LightRAG"):
                ok, message = push_to_lightrag(selected_row)
                if ok:
                    update_review_status(engine, int(selected_id), "approved")
                    st.success(message)
                else:
                    st.error(message)
            if col_reject.button("标记为驳回"):
                update_review_status(engine, int(selected_id), "rejected")
                st.warning("已标记为 rejected")


if __name__ == "__main__":
    main()
