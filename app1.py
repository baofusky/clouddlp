import streamlit as st
import base64
import requests
import json

# ページ設定
st.set_page_config(page_title="Symantec Cloud DLP API テスター", layout="wide")
st.title("🛡️ Symantec Cloud DLP API テスター")

# --- セッション状態の初期化 ---
if 'generated_token' not in st.session_state:
    st.session_state.generated_token = None
if 'log_history' not in st.session_state:
    st.session_state.log_history = ""
if 'last_query' not in st.session_state:
    st.session_state.last_query = None

def add_log(message):
    st.session_state.log_history += f"{message}\n\n"

# --- サイドバー：認証設定 ---
with st.sidebar:
    st.header("認証設定")
    uploaded_file = st.file_uploader("JSON設定ファイルを読み込む", type=['json'])
    config_data = json.load(uploaded_file) if uploaded_file else {}

    tenant = st.text_input("テナント名 (Tenant)", value=config_data.get("tenant", ""))
    key_id = st.text_input("キーID (Key ID)", value=config_data.get("key_id", ""))
    key_secret = st.text_input("キーシークレット (Key Secret)", value=config_data.get("key_secret", ""), type="password")

    if st.button("トークンを生成", use_container_width=True):
        if not all([tenant, key_id, key_secret]):
            st.error("認証情報を入力してください")
        else:
            # key_id:key_secret を Base64 エンコード
            auth_str = f"{key_id}:{key_secret}"
            st.session_state.generated_token = base64.b64encode(auth_str.encode('utf-8')).decode('utf-8')
            st.success("トークン（Base64）を作成しました")

# --- メインエリア：API実行 ---
st.header("API 実行")

col1, col2 = st.columns([1, 4])
with col1:
    method = st.selectbox("メソッド", ["GET", "POST", "DELETE", "PUT"])
with col2:
    # デフォルトURLを https://app.elastica.net/ に設定
    url = st.text_input(
        "リクエストURL", 
        value="https://app.elastica.net/",
        placeholder="https://app.elastica.net/..."
    )

# 実際に実行されたQueryの表示欄
if st.session_state.last_query:
    with st.expander("🔍 実行されたリクエスト詳細を確認", expanded=False):
        st.code(st.session_state.last_query, language="http")

exec_col1, exec_col2 = st.columns(2)
with exec_col1:
    st.subheader("リクエストボディ (JSON)")
    body_text = st.text_area("ここにJSONを入力してください", height=250)

with exec_col2:
    st.subheader("実行ログ ＆ レスポンス")
    # 常に最新のログが見えるように height を調整
    st.text_area("ログ表示", value=st.session_state.log_history, height=250)

# --- API実行ロジック ---
if st.button("🚀 APIを実行する", use_container_width=True):
    if not url or url == "https://app.elastica.net/":
        st.warning("詳細なエンドポイントURLを入力してください。")
    elif not st.session_state.generated_token:
        st.warning("先に「トークンを生成」ボタンを押してください。")
    else:
        headers = {
            'authorization': f'Basic {st.session_state.generated_token}',
            'tenant': tenant,
            'x-elastica-dbname-resolved': 'True',
        }
        
        body_data = None
        if method in ["POST", "PUT"] and body_text.strip():
            headers['content-type'] = 'application/json'
            try:
                body_data = json.loads(body_text)
            except:
                body_data = body_text

        # 実行前のQuery情報を保存（デバッグ用）
        query_info = f"{method} {url}\n"
        query_info += "\n".join([f"{k}: {v}" for k, v in headers.items()])
        if body_data:
            query_info += f"\n\nBody: {json.dumps(body_data, indent=2, ensure_ascii=False)}"
        st.session_state.last_query = query_info

        try:
            add_log(f"--- リクエスト開始 ---")
            response = requests.request(
                method=method, 
                url=url, 
                headers=headers,
                json=body_data if isinstance(body_data, dict) else None,
                data=body_data if not isinstance(body_data, dict) else None,
                timeout=20
            )
            add_log(f"ステータスコード: {response.status_code}")
            
            try:
                # レスポンスがJSONなら整形
                res_content = json.dumps(response.json(), indent=2, ensure_ascii=False)
            except:
                # JSONでなければテキストとして表示
                res_content = response.text
            add_log(f"レスポンス:\n{res_content}")
            
            st.rerun()
        except Exception as e:
            add_log(f"エラー発生: {str(e)}")
            st.rerun()

# ログクリアボタン
if st.button("ログをクリア"):
    st.session_state.log_history = ""
    st.session_state.last_query = None
    st.rerun()
