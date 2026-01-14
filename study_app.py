import streamlit as st
import sqlite3
from datetime import date
import pandas as pd
import altair as alt

# =========================
# データベース接続
# =========================
conn = sqlite3.connect("study.db", check_same_thread=False)
cur = conn.cursor()

# =========================
# テーブル作成
# =========================
cur.execute("""
CREATE TABLE IF NOT EXISTS study_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    study_date TEXT,
    subject TEXT,
    study_time INTEGER,
    memo TEXT
)
""")
conn.commit()

# =========================
# DB操作関数
# =========================
def add_log(study_date, subject, study_time, memo):
    cur.execute("""
        INSERT INTO study_logs (study_date, subject, study_time, memo)
        VALUES (?, ?, ?, ?)
    """, (study_date, subject, study_time, memo))
    conn.commit()

def get_logs():
    return pd.read_sql_query(
        "SELECT * FROM study_logs ORDER BY study_date DESC",
        conn
    )

def delete_logs(ids):
    cur.executemany(
        "DELETE FROM study_logs WHERE id = ?",
        [(i,) for i in ids]
    )
    conn.commit()

def summary_by_subject():
    return pd.read_sql_query("""
        SELECT subject, SUM(study_time) AS total_time
        FROM study_logs
        GROUP BY subject
    """, conn)

def summary_by_date():
    return pd.read_sql_query("""
        SELECT study_date, SUM(study_time) AS total_time
        FROM study_logs
        GROUP BY study_date
        ORDER BY study_date
    """, conn)

# =========================
# Streamlit画面
# =========================
st.title("📘 学習記録・成長可視化アプリ")

# ---------- 入力フォーム ----------
st.subheader("✏️ 学習記録の登録")
with st.form("input_form"):
    study_date = st.date_input("学習日", date.today())
    subject = st.text_input("科目")
    study_time = st.number_input("学習時間（分）", min_value=0)
    memo = st.text_area("メモ")
    submitted = st.form_submit_button("登録")

if submitted:
    if subject == "":
        st.warning("科目を入力してください")
    else:
        add_log(str(study_date), subject, study_time, memo)
        st.success("学習記録を登録しました")
        st.rerun()

# ---------- 一覧・削除 ----------
st.subheader("📄 学習記録一覧")
df_logs = get_logs()

if df_logs.empty:
    st.info("学習記録がありません")
else:
    # ★ 合計学習時間（全期間）
    st.metric("⏱ 合計学習時間（分）", int(df_logs["study_time"].sum()))

    df_logs["削除"] = False
    edited_df = st.data_editor(
        df_logs,
        use_container_width=True,
        disabled=["id", "study_date", "subject", "study_time", "memo"]
    )

    delete_ids = edited_df[edited_df["削除"]]["id"].tolist()

    if st.button("🗑 選択したデータを削除"):
        if delete_ids:
            delete_logs(delete_ids)
            st.success("選択したデータを削除しました")
            st.rerun()
        else:
            st.warning("削除するデータを選択してください")

# ---------- 科目別学習時間 ----------
st.subheader("📊 科目別学習時間")

df_subject = summary_by_subject()

if not df_subject.empty:
    chart_subject = (
        alt.Chart(df_subject)
        .mark_bar()
        .encode(
            x=alt.X("subject:N", title="科目", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("total_time:Q", title="学習時間（分）"),
            color=alt.Color("subject:N", title="科目"),
            tooltip=["subject", "total_time"]
        )
    )
    st.altair_chart(chart_subject, use_container_width=True)
else:
    st.info("グラフを表示するデータがありません")

# ---------- 日別学習時間 ----------
st.subheader("📅 日別学習時間")

df_date = summary_by_date()

if not df_date.empty:
    chart_date = (
        alt.Chart(df_date)
        .mark_line(point=True)
        .encode(
            x=alt.X("study_date:N", title="日付", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("total_time:Q", title="学習時間（分）"),
            tooltip=["study_date", "total_time"]
        )
    )
    st.altair_chart(chart_date, use_container_width=True)
else:
    st.info("グラフを表示するデータがありません")
