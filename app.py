import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os
import streamlit.components.v1 as components

# --- 0. 設定與連線 ---
SCOPE = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
SHEET_NAME = 'gauge_db'
JSON_FILE = 'service_account.json'


@st.cache_resource
def connect_google_sheet():
    if os.path.exists(JSON_FILE):
        creds = ServiceAccountCredentials.from_json_keyfile_name(JSON_FILE, SCOPE)
    else:
        creds_dict = st.secrets["gcp_service_account"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, SCOPE)

    client = gspread.authorize(creds)
    sheet = client.open(SHEET_NAME)
    return sheet


# 安全氣囊：捕捉超速錯誤
try:
    sh = connect_google_sheet()
    ws_gauges = sh.worksheet('gauges')
    ws_logs = sh.worksheet('logs')
    ws_users = sh.worksheet('users')
except Exception as e:
    if "429" in str(e):
        st.warning("⏳ 點擊速度太快囉！Google 伺服器正在喘氣，請等待 15 秒後再重新整理網頁。")
        st.stop()
    else:
        st.error(f"連線失敗！\n錯誤訊息: {e}")
        st.stop()

# --- i18n 多語言字典 ---
TRANSLATIONS = {
    'zh': {
        'title': "☁️ 雲端量具借出系統",
        'role_select': "請選擇您的身份",
        'role_user': "使用者 (操作)",
        'role_admin': "管理員 (後台)",
        'password': "管理員密碼",
        'login_first': "請先選擇您的姓名",
        'tab_borrow': "我要借出 📥",
        'tab_return': "我要歸還 📤",
        'tab_status': "查詢狀態 🔍",
        'btn_borrow': "借出",
        'btn_long_borrow': "📌 長期借出",
        'btn_return_request': "申請歸還 (待驗收)",
        'btn_confirm_return': "確認入庫 (結案)",
        'btn_not_owner': "非本人",
        'status_avail': "可借出",
        'status_borrowed': "已借出",
        'status_long_term': "長期借出",
        'status_pending': "待確認",
        'status_repair': "待修",
        'category_filter': "📂 篩選分類",
        'status_filter': "🏷️ 篩選狀態",
        'user_filter': "👤 篩選借用人",
        'all_options': "全部顯示",
        'borrow_mode_label': "📋 選擇借出類型",
        'borrow_mode_normal': "一般借出",
        'borrow_mode_long': "長期借出",
        'label_long_term_note': "📍 長期借出去向 / 備註 (必填)",
        'ph_long_term_note': "請輸入去向，例：A區產線機台、外借協力廠、客戶端...",
        'warn_need_note': "⚠️ 請先填寫上方「長期借出去向 / 備註」，即可點擊長期借出。",
        'note_destination': "去向",
        'note_before_return': "借出備註",
        'admin_tab_status': "📊 現況",
        'admin_tab_verify': "✅ 歸還驗收",
        'admin_tab_repair': "🔧 待修回",
        'admin_tab_users': "👥 人員",
        'admin_tab_gauges': "➕ 量具",
        'admin_tab_logs': "📝 紀錄",
        'admin_normal_borrowed': "📥 一般借出中",
        'admin_long_borrowed': "📌 長期借出歸類",
        'msg_no_normal_borrowed': "目前無一般借出項目。",
        'msg_no_long_borrowed': "目前無長期借出項目。",
        'edit_long_note_expander': "✏️ 修改長期借出去向備註",
        'select_long_gauge': "選擇要更新的量具",
        'new_location_note': "新的去向 / 備註",
        'btn_update_note': "更新備註",
        'msg_update_note_ok': "去向備註更新成功！",
        'col_id': "編號", 'col_cat': "分類", 'col_spec': "規格",
        'col_user': "目前持有人", 'col_status': "狀態", 'col_time': "借出時間",
        'col_days': "天數", 'col_note': "備註 / 去向",
        'msg_no_data': "查無資料", 'msg_success_add': "新增成功", 'msg_success_del': "刪除成功",
        'label_name': "輸入姓名", 'label_id': "量具編號", 'label_cat': "分類", 'label_spec': "規格",
        'label_note': "驗收/異常備註", 'ph_note': "若送修或報廢，請填寫原因...",
        'days_unit': "天",
        'font_slider': "🔍 調整字體大小",
        'avail_gauges': "✅ 庫存量具",
        'msg_no_avail': "此分類目前無可借出量具。",
        'pending_takeover': "⏳ 待品保驗收 (若急用可直接接手)",
        'original_borrower': "原借用人",
        'btn_takeover': "急件接手",
        'help_takeover': "直接接手會將此量具轉移到您名下",
        'msg_no_pending': "目前無待驗收項目。",
        'msg_no_borrowed': "目前無借出項目。",
        'btn_in_stock': "✅ 入庫",
        'msg_in_stock': "已入庫！",
        'btn_repair': "🔧 送修",
        'confirm_repair_msg': "確定要將此量具轉為 **待修** 狀態嗎？",
        'btn_confirm_repair': "確認送修",
        'btn_scrap': "🗑️ 報廢",
        'confirm_scrap_msg': "🚨 **非常確定要報廢嗎？**\n\n(這將會從總表中永久移除！)",
        'btn_confirm_scrap': "確認執行報廢",
        'note_before_repair': "送修前備註",
        'label_repair_note': "修復備註",
        'ph_repair_note': "例: 已更換零件...",
        'btn_repair_done': "✅ 修復完成",
        'msg_repair_done': "已恢復為可借出狀態！",
        'msg_no_repair': "目前沒有待修的量具。"
    },
    'en': {
        'title': "☁️ Cloud Gauge System",
        'role_select': "Select Role",
        'role_user': "User (Operation)",
        'role_admin': "Admin (Backend)",
        'password': "Admin Password",
        'login_first': "Please select your name",
        'tab_borrow': "Borrow 📥",
        'tab_return': "Return 📤",
        'tab_status': "Status 🔍",
        'btn_borrow': "Borrow",
        'btn_long_borrow': "📌 Long-term",
        'btn_return_request': "Request Return",
        'btn_confirm_return': "Confirm & Close",
        'btn_not_owner': "Not Owner",
        'status_avail': "Available",
        'status_borrowed': "Borrowed",
        'status_long_term': "Long-term Borrowed",
        'status_pending': "Pending Inspection",
        'status_repair': "Repairing",
        'category_filter': "📂 Filter by Category",
        'status_filter': "🏷️ Filter by Status",
        'user_filter': "👤 Filter by User",
        'all_options': "Show All",
        'borrow_mode_label': "📋 Borrow Type",
        'borrow_mode_normal': "Standard Borrow",
        'borrow_mode_long': "Long-term Borrow",
        'label_long_term_note': "📍 Long-term Location / Note (Required)",
        'ph_long_term_note': "Enter destination, e.g., Line A, Vendor, Customer site...",
        'warn_need_note': "⚠️ Please enter the destination/note above to enable long-term borrow.",
        'note_destination': "Location",
        'note_before_return': "Borrow Note",
        'admin_tab_status': "📊 Dashboard",
        'admin_tab_verify': "✅ Verification",
        'admin_tab_repair': "🔧 Repairing",
        'admin_tab_users': "👥 Users",
        'admin_tab_gauges': "➕ Gauges",
        'admin_tab_logs': "📝 Logs",
        'admin_normal_borrowed': "📥 Standard Borrowed",
        'admin_long_borrowed': "📌 Long-term Borrowed",
        'msg_no_normal_borrowed': "No standard borrowed items.",
        'msg_no_long_borrowed': "No long-term borrowed items.",
        'edit_long_note_expander': "✏️ Edit Long-term Location Note",
        'select_long_gauge': "Select Gauge to Update",
        'new_location_note': "New Location / Note",
        'btn_update_note': "Update Note",
        'msg_update_note_ok': "Location note updated!",
        'col_id': "ID", 'col_cat': "Category", 'col_spec': "Spec",
        'col_user': "Holder", 'col_status': "Status", 'col_time': "Time",
        'col_days': "Days", 'col_note': "Note / Location",
        'msg_no_data': "No Data", 'msg_success_add': "Added Successfully", 'msg_success_del': "Deleted Successfully",
        'label_name': "Enter Name", 'label_id': "Gauge ID", 'label_cat': "Category", 'label_spec': "Spec",
        'label_note': "Inspection Note", 'ph_note': "If repair/scrap, enter reason...",
        'days_unit': "days",
        'font_slider': "🔍 Adjust Font Size",
        'avail_gauges': "✅ Available Gauges",
        'msg_no_avail': "No available gauges in this category.",
        'pending_takeover': "⏳ Pending Inspection (Takeover if urgent)",
        'original_borrower': "Original Borrower",
        'btn_takeover': "Urgent Takeover",
        'help_takeover': "Takeover will transfer this gauge to your name",
        'msg_no_pending': "No pending items.",
        'msg_no_borrowed': "No borrowed items at the moment.",
        'btn_in_stock': "✅ In Stock",
        'msg_in_stock': "Stocked successfully!",
        'btn_repair': "🔧 Repair",
        'confirm_repair_msg': "Are you sure you want to change this to **Repairing** status?",
        'btn_confirm_repair': "Confirm Repair",
        'btn_scrap': "🗑️ Scrap",
        'confirm_scrap_msg': "🚨 **Are you absolutely sure you want to scrap this?**\n\n(It will be permanently removed!)",
        'btn_confirm_scrap': "Confirm Scrap",
        'note_before_repair': "Note before repair",
        'label_repair_note': "Repair Note",
        'ph_repair_note': "e.g., Replaced parts...",
        'btn_repair_done': "✅ Repair Done",
        'msg_repair_done': "Restored to available status!",
        'msg_no_repair': "No repairing items at the moment."
    }
}


# --- 1. 資料庫操作函數 ---

@st.cache_data(ttl=30)
def get_gauges():
    data = ws_gauges.get_all_records()
    cols = ['id', 'category', 'spec', 'status', 'current_user', 'borrow_time', 'note']
    if not data:
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(data)
    return df.fillna("").astype(str)


@st.cache_data(ttl=600)
def get_users():
    data = ws_users.get_all_records()
    if not data: return pd.DataFrame(columns=['name'])
    df = pd.DataFrame(data)
    return df.fillna("").astype(str)


@st.cache_data(ttl=30)
def get_logs():
    data = ws_logs.get_all_records()
    if not data: return pd.DataFrame(columns=['gauge_id', 'action', 'user', 'timestamp'])

    df = pd.DataFrame(data).fillna("").astype(str)
    return df


def add_user(name):
    try:
        cell = ws_users.find(name)
        if cell: return False
    except:
        pass
    ws_users.append_row([name])
    st.cache_data.clear()
    return True


def delete_user(name):
    try:
        cell = ws_users.find(name)
        ws_users.delete_rows(cell.row)
        st.cache_data.clear()
        return True
    except:
        return False


def add_gauge(gauge_id, category, spec):
    try:
        cell = ws_gauges.find(gauge_id)
        if cell: return False
    except:
        pass
    ws_gauges.append_row([gauge_id, category, spec, '可借出', '', '', ''])
    st.cache_data.clear()
    return True


def delete_gauge(gauge_id):
    try:
        cell = ws_gauges.find(gauge_id)
        ws_gauges.delete_rows(cell.row)
        st.cache_data.clear()
        return True
    except:
        return False


def update_status(gauge_id, action, user, note=""):
    now_str = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")

    df = get_gauges()
    try:
        idx = df[df['id'] == gauge_id].index[0]
        row_idx = int(idx) + 2
    except:
        return

    if action == 'borrow':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['已借出', user, now_str, '']])
        log_action = "借出"
    elif action == 'long_term_borrow':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['長期借出', user, now_str, note]])
        log_action = f"長期借出 ({note})" if note else "長期借出"
    elif action == 'update_note':
        ws_gauges.update(range_name=f'G{row_idx}', values=[[note]])
        log_action = f"更新長期備註 ({note})"
    elif action == 'return_request':
        ws_gauges.update(range_name=f'D{row_idx}', values=[['待確認']])
        log_action = "申請歸還"
    elif action == 'confirm_return':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['可借出', '', '', note]])
        log_action = f"歸還驗收 ({note})" if note else "歸還驗收"
    elif action == 'takeover':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['已借出', user, now_str, '']])
        log_action = f"急件接手 (原持有人: {note})"
    elif action == 'repair':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['待修', '', '', note]])
        log_action = f"轉交送修 ({note})" if note else "轉交送修"
    elif action == 'scrap':
        ws_gauges.delete_rows(row_idx)
        log_action = f"報廢移除 ({note})" if note else "報廢移除"
    elif action == 'repair_done':
        ws_gauges.update(range_name=f'D{row_idx}:G{row_idx}', values=[['可借出', '', '', '']])
        log_action = f"修復完成 ({note})" if note else "修復完成"

    try:
        ws_logs.insert_row([gauge_id, log_action, user, now_str], index=2)
    except Exception as e:
        st.error(f"寫入 Logs 紀錄時發生錯誤：{e}")

    st.cache_data.clear()


def calculate_days(borrow_time_str):
    if not borrow_time_str or borrow_time_str == "nan": return 0
    try:
        borrow_date = datetime.strptime(borrow_time_str, "%Y-%m-%d %H:%M:%S")
        tw_now = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=8)
        delta = tw_now - borrow_date
        return delta.days
    except:
        return 0


# --- 2. 應用程式介面 (UI) ---

def main():
    st.set_page_config(page_title="Cloud Gauge System", page_icon="☁️", layout="wide")

    if 'lang' not in st.session_state: st.session_state.lang = 'zh'

    lang_opt = st.sidebar.radio("Language / 語言", ['中文', 'English'])
    st.session_state.lang = 'zh' if lang_opt == '中文' else 'en'
    t = TRANSLATIONS[st.session_state.lang]

    st.sidebar.markdown("---")
    font_size = st.sidebar.slider(t['font_slider'], min_value=14, max_value=32, value=20, step=2)

    st.markdown(f"""
        <style>
        p, div, span, label {{ font-size: {font_size}px !important; }}
        .stButton > button {{ font-size: {font_size}px !important; font-weight: bold !important; }}
        div[data-baseweb="select"] *, input[type="text"], input[type="password"] {{ font-size: {font_size}px !important; }}
        .stTabs [data-baseweb="tab-list"] button {{ font-size: {font_size + 2}px !important; font-weight: bold !important; }}
        [data-testid="stDataFrame"] * {{ font-size: {font_size - 2}px !important; }}
        </style>
    """, unsafe_allow_html=True)

    st.title(t['title'])
    role = st.sidebar.selectbox(t['role_select'], [t['role_user'], t['role_admin']])

    # --- 使用者介面 ---
    if role == t['role_user']:
        df_users = get_users()
        if df_users.empty:
            st.warning(t['msg_no_data'])
        else:
            user_list = df_users['name'].tolist()
            current_user_name = st.selectbox(t['login_first'], user_list)

            tab_borrow, tab_return, tab_status = st.tabs([t['tab_borrow'], t['tab_return'], t['tab_status']])
            df_gauges = get_gauges()

            with tab_borrow:
                # 借出類型切換：預設一般借出，切換至長期借出時顯示去向備註欄
                borrow_mode = st.radio(
                    t['borrow_mode_label'],
                    [t['borrow_mode_normal'], t['borrow_mode_long']],
                    horizontal=True
                )
                is_long_term = (borrow_mode == t['borrow_mode_long'])
                long_term_note = ""

                if is_long_term:
                    long_term_note = st.text_input(
                        t['label_long_term_note'],
                        placeholder=t['ph_long_term_note'],
                        key="long_term_note_input"
                    )
                    if not long_term_note.strip():
                        st.warning(t['warn_need_note'])

                if not df_gauges.empty:
                    categories = [t['all_options']] + list(df_gauges['category'].unique())
                    selected_cat = st.selectbox(t['category_filter'], categories)

                    available = df_gauges[df_gauges['status'] == '可借出']
                    pending = df_gauges[df_gauges['status'] == '待確認']

                    if selected_cat != t['all_options']:
                        available = available[available['category'] == selected_cat]
                        pending = pending[pending['category'] == selected_cat]
                else:
                    available = pd.DataFrame()
                    pending = pd.DataFrame()

                st.markdown(f"#### {t['avail_gauges']}")
                if not available.empty:
                    for index, row in available.iterrows():
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.info(f"📍 **{row['id']}** | {row['category']} | 📏 {row['spec']}")
                        with col2:
                            if is_long_term:
                                btn_disabled = not bool(long_term_note.strip())
                                if st.button(
                                    t['btn_long_borrow'],
                                    key=f"long_borrow_{row['id']}",
                                    disabled=btn_disabled,
                                    type="primary",
                                    width="stretch"
                                ):
                                    update_status(
                                        row['id'],
                                        'long_term_borrow',
                                        current_user_name,
                                        note=long_term_note.strip()
                                    )
                                    st.rerun()
                            else:
                                if st.button(t['btn_borrow'], key=f"borrow_{row['id']}", width="stretch"):
                                    update_status(row['id'], 'borrow', current_user_name)
                                    st.rerun()
                else:
                    st.write(t['msg_no_avail'])

                st.divider()

                st.markdown(f"#### {t['pending_takeover']}")
                if not pending.empty:
                    for index, row in pending.iterrows():
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.warning(
                                f"📍 **{row['id']}** | {row['category']} | 📏 {row['spec']} ({t['original_borrower']}: {row['current_user']})")
                        with col2:
                            if st.button(t['btn_takeover'], key=f"takeover_{row['id']}", help=t['help_takeover'],
                                         width="stretch"):
                                update_status(row['id'], 'takeover', current_user_name, note=row['current_user'])
                                st.rerun()
                else:
                    st.write(t['msg_no_pending'])

            with tab_return:
                df_gauges = get_gauges()
                active_statuses = ['已借出', '長期借出', '待確認']
                borrowers = [t['all_options']] + list(
                    df_gauges[df_gauges['status'].isin(active_statuses)]['current_user'].unique())
                borrowers = [x for x in borrowers if x]

                col_filter1, col_filter2 = st.columns(2)
                with col_filter1:
                    selected_user_filter = st.selectbox(t['user_filter'], borrowers)

                borrowed = df_gauges[df_gauges['status'].isin(active_statuses)]
                if selected_user_filter != t['all_options']:
                    borrowed = borrowed[borrowed['current_user'] == selected_user_filter]

                if not borrowed.empty:
                    for index, row in borrowed.iterrows():
                        days = calculate_days(row['borrow_time'])
                        is_owner = (str(row['current_user']) == str(current_user_name))

                        col1, col2 = st.columns([4, 1])
                        with col1:
                            prefix = f"📌 [{t['status_long_term']}] " if row['status'] == '長期借出' else ""
                            status_text = f" ({t['status_pending']})" if row['status'] == '待確認' else ""
                            note_text = f" | 📝 {t['note_destination']}: {row['note']}" if row['note'] else ""
                            info_text = f"{prefix}📍 {row['id']} | {row['category']} [{row['spec']}] - 👤 {row['current_user']} ({days} {t['days_unit']}){status_text}{note_text}"

                            if row['status'] == '待確認':
                                st.warning(info_text + " ⏳")
                            elif is_owner:
                                st.success(info_text)
                            else:
                                st.error(info_text)

                        with col2:
                            if row['status'] == '待確認':
                                st.write("⏳ Wait Admin")
                            elif is_owner:
                                if st.button(t['btn_return_request'], key=f"ret_req_{row['id']}", width="stretch"):
                                    update_status(row['id'], 'return_request', current_user_name)
                                    st.rerun()
                            else:
                                st.button(t['btn_not_owner'], key=f"dis_{row['id']}", disabled=True, width="stretch")
                else:
                    st.info(t['msg_no_data'])

            with tab_status:
                st.subheader(t['tab_status'])
                if not df_gauges.empty:
                    status_map = {
                        t['all_options']: None,
                        t['status_avail']: '可借出',
                        t['status_borrowed']: '已借出',
                        t['status_long_term']: '長期借出',
                        t['status_pending']: '待確認',
                        t['status_repair']: '待修',
                    }
                    selected_status_label = st.selectbox(t['status_filter'], list(status_map.keys()))
                    filtered_df = df_gauges.copy()
                    if status_map[selected_status_label]:
                        filtered_df = filtered_df[filtered_df['status'] == status_map[selected_status_label]]

                    if not filtered_df.empty:
                        view_df = filtered_df[
                            ['id', 'category', 'spec', 'status', 'current_user', 'borrow_time', 'note']].copy()
                        view_df.columns = [t['col_id'], t['col_cat'], t['col_spec'], t['col_status'], t['col_user'],
                                           t['col_time'], t['col_note']]
                        st.dataframe(view_df, width="stretch")
                    else:
                        st.info(t['msg_no_data'])
                else:
                    st.info(t['msg_no_data'])

    # --- 管理員介面 ---
    elif role == t['role_admin']:
        st.header("Backend")
        password = st.sidebar.text_input(t['password'], type="password")
        if password == "0000":
            tab1, tab_verify, tab_repair, tab2, tab3, tab4 = st.tabs(
                [t['admin_tab_status'], t['admin_tab_verify'], t['admin_tab_repair'], t['admin_tab_users'],
                 t['admin_tab_gauges'], t['admin_tab_logs']])

            with tab1:
                df_gauges = get_gauges()

                # 1. 一般借出中
                st.markdown(f"#### {t['admin_normal_borrowed']}")
                normal_borrowed = df_gauges[df_gauges['status'] == '已借出'].copy()
                if not normal_borrowed.empty:
                    normal_borrowed['Days'] = normal_borrowed['borrow_time'].apply(calculate_days)
                    display_normal = normal_borrowed[['id', 'category', 'spec', 'current_user', 'borrow_time', 'Days']].copy()
                    display_normal.columns = [t['col_id'], t['col_cat'], t['col_spec'], t['col_user'], t['col_time'], t['col_days']]
                    st.dataframe(display_normal, width="stretch")
                else:
                    st.success(t['msg_no_normal_borrowed'])

                st.divider()

                # 2. 長期借出歸類 (含去向備註與即時修改功能)
                st.markdown(f"#### {t['admin_long_borrowed']}")
                long_borrowed = df_gauges[df_gauges['status'] == '長期借出'].copy()
                if not long_borrowed.empty:
                    long_borrowed['Days'] = long_borrowed['borrow_time'].apply(calculate_days)
                    display_long = long_borrowed[['id', 'category', 'spec', 'current_user', 'borrow_time', 'Days', 'note']].copy()
                    display_long.columns = [t['col_id'], t['col_cat'], t['col_spec'], t['col_user'], t['col_time'], t['col_days'], t['col_note']]
                    st.dataframe(display_long, width="stretch")

                    with st.expander(t['edit_long_note_expander']):
                        long_options = [f"{r['id']} | {r['category']} ({r['current_user']})" for _, r in long_borrowed.iterrows()]
                        selected_long = st.selectbox(t['select_long_gauge'], long_options, key="admin_edit_long_sel")
                        target_id = selected_long.split(" | ")[0]
                        current_note_val = long_borrowed[long_borrowed['id'] == target_id]['note'].values[0]

                        updated_note = st.text_input(
                            t['new_location_note'],
                            value=current_note_val,
                            key=f"admin_edit_note_{target_id}"
                        )
                        if st.button(t['btn_update_note'], key="admin_btn_update_note"):
                            update_status(target_id, 'update_note', t['role_admin'], note=updated_note.strip())
                            st.success(t['msg_update_note_ok'])
                            st.rerun()
                else:
                    st.info(t['msg_no_long_borrowed'])

            with tab_verify:
                st.subheader(t['admin_tab_verify'])
                df_gauges = get_gauges()
                pending_items = df_gauges[df_gauges['status'] == '待確認']

                if not pending_items.empty:
                    for index, row in pending_items.iterrows():
                        with st.container():
                            st.markdown(f"### 📦 {row['id']} - {row['category']}")
                            c1, c2, c3 = st.columns([2, 2, 3])
                            with c1:
                                st.write(f"**{t['col_spec']}:** {row['spec']}")
                                st.write(f"**{t['original_borrower']}:** {row['current_user']}")
                                if row['note']:
                                    st.write(f"**{t['note_before_return']}:** {row['note']}")
                            with c2:
                                note = st.text_input(t['label_note'], placeholder=t['ph_note'], key=f"note_{row['id']}")
                            with c3:
                                st.write("")
                                btn_c1, btn_c2, btn_c3 = st.columns(3)

                                with btn_c1:
                                    if st.button(t['btn_in_stock'], key=f"ok_{row['id']}", width="stretch"):
                                        update_status(row['id'], 'confirm_return', row['current_user'], note)
                                        st.success(t['msg_in_stock'])
                                        st.rerun()
                                with btn_c2:
                                    with st.popover(t['btn_repair']):
                                        st.write(t['confirm_repair_msg'])
                                        if st.button(t['btn_confirm_repair'], key=f"conf_rep_{row['id']}",
                                                     type="primary", width="stretch"):
                                            update_status(row['id'], 'repair', row['current_user'], note)
                                            st.rerun()
                                with btn_c3:
                                    with st.popover(t['btn_scrap']):
                                        st.markdown(t['confirm_scrap_msg'])
                                        if st.button(t['btn_confirm_scrap'], key=f"conf_scr_{row['id']}",
                                                     type="primary", width="stretch"):
                                            update_status(row['id'], 'scrap', row['current_user'], note)
                                            st.rerun()
                            st.divider()
                else:
                    st.info(t['msg_no_pending'])

            with tab_repair:
                st.subheader(t['admin_tab_repair'])
                df_gauges = get_gauges()
                repair_items = df_gauges[df_gauges['status'] == '待修']

                if not repair_items.empty:
                    for index, row in repair_items.iterrows():
                        with st.container():
                            st.markdown(f"### 📦 {row['id']} - {row['category']}")
                            c1, c2, c3 = st.columns([2, 2, 2])
                            with c1:
                                st.write(f"**{t['col_spec']}:** {row['spec']}")
                                st.write(f"**{t['note_before_repair']}:** {row['note']}")
                            with c2:
                                repair_note = st.text_input(t['label_repair_note'], placeholder=t['ph_repair_note'],
                                                            key=f"rep_note_{row['id']}")
                            with c3:
                                st.write("")
                                if st.button(t['btn_repair_done'], key=f"repdn_{row['id']}", width="stretch"):
                                    update_status(row['id'], 'repair_done', t['role_admin'], repair_note)
                                    st.success(t['msg_repair_done'])
                                    st.rerun()
                            st.divider()
                else:
                    st.info(t['msg_no_repair'])

            with tab2:
                col_u1, col_u2 = st.columns(2)
                with col_u1:
                    new_user = st.text_input(t['label_name'])
                    if st.button("Add"):
                        if new_user and add_user(new_user): st.success(t['msg_success_add']); st.rerun()
                with col_u2:
                    df_users = get_users()
                    if not df_users.empty:
                        del_user = st.selectbox("Delete", df_users['name'].tolist())
                        if st.button("Delete"): delete_user(del_user); st.success(t['msg_success_del']); st.rerun()

            with tab3:
                col_add, col_del = st.columns(2)
                with col_add:
                    st.markdown("#### Add")
                    new_id = st.text_input(t['label_id'])
                    new_cat = st.text_input(t['label_cat'])
                    new_spec = st.text_input(t['label_spec'])
                    if st.button("Add Gauge"):
                        if new_id and new_cat:
                            if add_gauge(new_id, new_cat, new_spec):
                                st.success(t['msg_success_add'])
                                st.rerun()
                            else:
                                st.error("ID Exists")
                with col_del:
                    st.markdown("#### Delete")
                    df_all = get_gauges()
                    if not df_all.empty:
                        options = [f"{row['id']} ({row['spec']})" for i, row in df_all.iterrows()]
                        selection = st.selectbox("Select ID", options)
                        real_id = selection.split(" ")[0]
                        if st.button("Confirm Delete"): delete_gauge(real_id); st.success(
                            t['msg_success_del']); st.rerun()

            with tab4:
                st.dataframe(get_logs(), width="stretch")

    # 封鎖手機下拉選單跳出鍵盤
    st.html(
        """
        <script>
        const observer = new MutationObserver(() => {
            const inputs = window.parent.document.querySelectorAll('div[data-baseweb="select"] input');
            inputs.forEach(input => {
                input.setAttribute('inputmode', 'none'); 
                input.setAttribute('readonly', 'true');   
            });
        });
        observer.observe(window.parent.document.body, { childList: true, subtree: true });
        </script>
        """
    )


if __name__ == "__main__":
    main()