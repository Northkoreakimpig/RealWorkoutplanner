import base64
from datetime import datetime, timezone, timedelta
import calendar
import json
import os
import pandas as pd
import streamlit as st
import random

# ==========================================
# ⏰ 한국 시간(KST, UTC+9) 유틸리티 함수
# ==========================================
KST = timezone(timedelta(hours=9))

def get_kst_now():
    return datetime.now(KST)

def get_kst_date():
    return get_kst_now().date()

# ==========================================
# 📱 1. 모바일 앱 스타일 기본 설정 & CSS
# ==========================================
st.set_page_config(page_title="나만의 운동 앱", page_icon="💪", layout="centered")

st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 0px;
        justify-content: space-between;
        border-bottom: 2px solid #f0f2f6;
        padding-bottom: 5px;
    }
    .stTabs [data-baseweb="tab"] {
        flex-grow: 1;
        text-align: center;
        font-weight: 600;
        font-size: 16px;
    }
    .stButton>button {
        border-radius: 10px;
        font-weight: bold;
        height: 2.5em;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 💾 2. 기본 데이터베이스 설정
# ==========================================
EXERCISE_DB_FILE = "exercise_db.json"
LOG_FILE = "workout_logs.json"
MEMO_FILE = "workout_memos.json"

DEFAULT_EXERCISES = [
    {"name": "바벨 벤치프레스", "category": "가슴", "icon": "🏋️‍♂️", "tip": "견갑을 후하영 고정하고 바를 가슴 중앙으로 내립니다.", "type": "weight"},
    {"name": "덤벨 벤치프레스", "category": "가슴", "icon": "🏋️", "tip": "가동범위를 넓게 쓰고, 모아줄 때 가슴 수축에 집중하세요.", "type": "weight"},
    {"name": "인클라인 벤치프레스", "category": "가슴", "icon": "📈", "tip": "윗가슴 집중 동작! 벤치 각도는 30~45도가 적당합니다.", "type": "weight"},
    {"name": "푸쉬업", "category": "가슴", "icon": "🤸", "tip": "코어를 조이고 몸 전체를 일직선으로 유지하세요.", "type": "weight"},
    {"name": "컨벤셔널 데드리프트", "category": "등", "icon": "🦾", "tip": "정강이에 바벨을 밀착하고, 힙힌지를 활용해 끌어올립니다.", "type": "weight"},
    {"name": "랫 풀 다운", "category": "등", "icon": "⬇️", "tip": "상체를 살짝 뒤로 젖히고 쇄골 방향으로 바를 내립니다.", "type": "weight"},
    {"name": "풀업 (턱걸이)", "category": "등", "icon": "🧗‍♂️", "tip": "가슴을 바 쪽으로 상향 수축하며 광배근을 쥐어짜세요.", "type": "weight"},
    {"name": "바벨 로우", "category": "등", "icon": "🚣‍♂️", "tip": "상체 각도를 고정하고 명치 쪽으로 당깁니다.", "type": "weight"},
    {"name": "바벨 백스쿼트", "category": "하체", "icon": "🦵", "tip": "발바닥 전체로 지면을 밀어내며 무릎 방향을 일치시킵니다.", "type": "weight"},
    {"name": "레그 프레스", "category": "하체", "icon": "🦿", "tip": "무릎이 완전히 펴지지 않게 주의하며 밀어냅니다.", "type": "weight"},
    {"name": "덤벨 런지", "category": "하체", "icon": "🚶‍♂️", "tip": "무릎이 발끝을 넘지 않도록 아래로 묵직하게 내려갑니다.", "type": "weight"},
    {"name": "오버헤드 프레스 (OHP)", "category": "어깨", "icon": "🙋‍♂️", "tip": "코어를 단단히 잡고 바벨을 수직 궤적으로 밀어 올립니다.", "type": "weight"},
    {"name": "사이드 레이터럴 레이즈", "category": "어깨", "icon": "🦅", "tip": "측면 어깨로 주전자를 따듯 손목을 살짝 틀어 올립니다.", "type": "weight"},
    {"name": "바벨 컬", "category": "팔", "icon": "💪", "tip": "팔꿈치를 몸통에 고정하고 이두근으로 올려줍니다.", "type": "weight"},
    {"name": "트라이셉스 푸쉬다운", "category": "팔", "icon": "🔽", "tip": "케이블을 이용해 삼두근을 아래로 쥐어짜듯 폅니다.", "type": "weight"},
    {"name": "플랭크", "category": "복근/코어", "icon": "🧱", "tip": "머리부터 발끝까지 일직선을 유지하고 버팁니다.", "type": "time"},
    {"name": "행잉 레그레이즈", "category": "복근/코어", "icon": "🧗", "tip": "반동을 최소화하고 골반을 말아 올려 하복부를 자극합니다.", "type": "weight"},
    {"name": "크런치", "category": "복근/코어", "icon": "🍫", "tip": "상복부를 둥글게 말아 올려줍니다.", "type": "weight"},
    {"name": "러닝 (실외/런닝머신)", "category": "유산소/HIIT", "icon": "🏃‍♂️", "tip": "시선은 전방을 향하고 호흡을 일정하게 유지하세요.", "type": "running"},
    {"name": "버피", "category": "유산소/HIIT", "icon": "⚡", "tip": "전신 체지방 타격! 초 단위로 수행 시간을 기록하세요.", "type": "time"},
    {"name": "천국의 계단 (스탭밀)", "category": "유산소/HIIT", "icon": "🪜", "tip": "발바닥 전체로 계단을 밉니다.", "type": "time"}
]

def load_json(file_path, default_data):
    if not os.path.exists(file_path):
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(default_data, f, ensure_ascii=False, indent=4)
        return default_data
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data
    except:
        return default_data

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

exercises_db = load_json(EXERCISE_DB_FILE, DEFAULT_EXERCISES)
workout_logs = load_json(LOG_FILE, [])

if "selected_calendar_date" not in st.session_state:
    st.session_state["selected_calendar_date"] = get_kst_now().strftime("%Y-%m-%d")

# ==========================================
# 🛠️ 사이드바: 데이터 백업 및 복구 센터
# ==========================================
with st.sidebar:
    st.subheader("⚙️ 데이터 백업 & 복구")
    st.caption("클라우드 초기화 대비용 기능입니다.")
    
    # 1. 백업 (다운로드)
    logs_json_str = json.dumps(workout_logs, ensure_ascii=False, indent=4)
    st.download_button(
        label="📥 운동 기록 백업하기 (JSON)",
        data=logs_json_str,
        file_name=f"workout_backup_{get_kst_now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True
    )
    
    st.markdown("---")
    
    # 2. 복구 (업로드)
    st.markdown("**📂 백업 파일로 복구하기**")
    uploaded_file = st.file_uploader("백업했던 JSON 파일을 선택하세요", type=["json"])
    if uploaded_file is not None:
        if st.button("🔄 데이터 덮어쓰기 복구", type="primary", use_container_width=True):
            try:
                restored_data = json.load(uploaded_file)
                save_json(LOG_FILE, restored_data)
                st.success("데이터가 성공적으로 복구되었습니다!")
                st.rerun()
            except Exception as e:
                st.error(f"파일 형식 오류: {e}")

# ==========================================
# 🚀 3. 메인 앱 레이아웃
# ==========================================
st.title("🔥 Workout Pro")
tab_workout, tab_calendar, tab_stats, tab_strength, tab_timer = st.tabs(["💪 운동하기", "📅 캘린더", "📊 통계", "🏋️‍♂️ 스트렝스", "⏱️ 타이머"])

# ----------------------------------------------------
# 탭 1: 💪 운동하기
# ----------------------------------------------------
with tab_workout:
    st.subheader("📅 날짜 및 종목 선택")
    selected_target_date = st.date_input("운동 날짜", value=get_kst_date(), key="workout_plan_date")
    target_date_str = selected_target_date.strftime("%Y-%m-%d")
    
    with st.container(border=True):
        search_query = st.text_input("🔍 운동 검색", placeholder="예: 벤치프레스, 러닝...")
        
        if search_query.strip():
            matched_exs = [ex for ex in exercises_db if search_query.lower() in ex["name"].lower()]
            if matched_exs:
                chosen_exercise_name = st.selectbox("검색 결과", [ex["name"] for ex in matched_exs])
            else:
                st.warning("검색 결과가 없습니다.")
                chosen_exercise_name = exercises_db[0]["name"]
        else:
            col1, col2 = st.columns(2)
            categories = sorted(list(set([ex["category"] for ex in exercises_db])))
            with col1:
                selected_cat = st.selectbox("부위", categories)
            with col2:
                filtered_ex = [ex for ex in exercises_db if ex["category"] == selected_cat]
                chosen_exercise_name = st.selectbox("종목", [ex["name"] for ex in filtered_ex])
        
        ex_info = next((ex for ex in exercises_db if ex["name"] == chosen_exercise_name), None)
        ex_type = ex_info.get("type", "weight") if ex_info else "weight"
        
        if ex_info:
            st.caption(f"{ex_info['icon']} **Tip:** {ex_info['tip']}")

    with st.container(border=True):
        st.subheader("➕ 세트 추가")
        if ex_type == "running":
            c1, c2, c3 = st.columns([1, 1, 1])
            with c1: run_km = st.number_input("거리(km)", min_value=0.1, step=0.5, value=3.0)
            with c2: run_min = st.number_input("시간(분)", min_value=1, step=1, value=20)
            with c3:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("추가", use_container_width=True, type="primary"):
                    workout_logs.append({
                        "id": get_kst_now().strftime("%Y%m%d%H%M%S%f") + "_" + str(os.urandom(2).hex()),
                        "date": target_date_str, "category": ex_info["category"] if ex_info else "유산소",
                        "exercise": chosen_exercise_name, "weight": run_km, "value": run_min,
                        "type": "running", "completed": False, "memo": ""
                    })
                    save_json(LOG_FILE, workout_logs)
                    st.rerun()
        elif ex_type == "time":
            c1, c2, c3 = st.columns([1, 1, 1])
            with c1: weight = st.number_input("중량(kg)", min_value=0.0, step=2.5, value=0.0)
            with c2: seconds = st.number_input("시간(초)", min_value=1, step=5, value=30)
            with c3:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("추가", use_container_width=True, type="primary"):
                    workout_logs.append({
                        "id": get_kst_now().strftime("%Y%m%d%H%M%S%f") + "_" + str(os.urandom(2).hex()),
                        "date": target_date_str, "category": ex_info["category"] if ex_info else "코어",
                        "exercise": chosen_exercise_name, "weight": weight, "value": seconds,
                        "type": "time", "completed": False, "memo": ""
                    })
                    save_json(LOG_FILE, workout_logs)
                    st.rerun()
        else:
            c1, c2, c3 = st.columns([1, 1, 1])
            with c1: weight = st.number_input("중량(kg)", min_value=0.0, step=2.5, value=40.0)
            with c2: reps = st.number_input("횟수(회)", min_value=1, step=1, value=10)
            with c3:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("추가", use_container_width=True, type="primary"):
                    workout_logs.append({
                        "id": get_kst_now().strftime("%Y%m%d%H%M%S%f") + "_" + str(os.urandom(2).hex()),
                        "date": target_date_str, "category": ex_info["category"] if ex_info else "기타",
                        "exercise": chosen_exercise_name, "weight": weight, "value": reps,
                        "type": "weight", "completed": False, "memo": ""
                    })
                    save_json(LOG_FILE, workout_logs)
                    st.rerun()

    st.subheader(f"📋 [{target_date_str}] 운동 목록")
    target_logs = [log for log in workout_logs if log["date"] == target_date_str]
    
    if not target_logs:
        st.info("기록된 운동이 없습니다.")
    else:
        grouped_logs = {}
        for log in target_logs:
            grouped_logs.setdefault(log["exercise"], []).append(log)
        
        for ex_name, logs in grouped_logs.items():
            with st.container(border=True):
                col_title, col_all_del = st.columns([4, 1])
                with col_title:
                    total_sets = len(logs)
                    st.markdown(f"🏋️ **{ex_name}** <span style='font-size:13px; color:gray;'>({total_sets} 세트)</span>", unsafe_allow_html=True)
                with col_all_del:
                    if st.button("🗑️ 삭제", key=f"del_all_{ex_name}_{target_date_str}"):
                        workout_logs = [item for item in workout_logs if not (item["date"] == target_date_str and item["exercise"] == ex_name)]
                        save_json(LOG_FILE, workout_logs)
                        st.rerun()
                
                st.markdown("<hr style='margin:5px 0 10px 0;'>", unsafe_allow_html=True)
                
                for idx, log in enumerate(logs):
                    log_id = log.get('id', f"fallback_{ex_name}_{idx}")
                    l_type = log.get("type", "weight")
                    
                    c_set, c_val1, c_val2, c_chk, c_del = st.columns([1.2, 2, 2, 1, 1])
                    
                    with c_set:
                        st.markdown(f"<div style='padding-top:8px; font-weight:bold; font-size:14px;'>{idx+1}세트</div>", unsafe_allow_html=True)
                    with c_val1:
                        w_val = log.get('weight', 0)
                        unit_str = "km" if l_type == "running" else "kg"
                        st.markdown(f"<div style='padding-top:8px; font-size:14px;'>{w_val:g}{unit_str}</div>", unsafe_allow_html=True)
                    with c_val2:
                        v_val = log.get('value', 0)
                        unit_v = "분" if l_type == "running" else ("초" if l_type == "time" else "회")
                        st.markdown(f"<div style='padding-top:8px; font-size:14px;'>{v_val}{unit_v}</div>", unsafe_allow_html=True)
                    with c_chk:
                        is_checked = st.checkbox("완료", value=log.get("completed", False), key=f"chk_{log_id}", label_visibility="collapsed")
                        if is_checked != log.get("completed", False):
                            log["completed"] = is_checked
                            save_json(LOG_FILE, workout_logs)
                            st.rerun()
                    with c_del:
                        if st.button("❌", key=f"del_one_{log_id}"):
                            workout_logs = [item for item in workout_logs if item.get('id') != log.get('id')]
                            save_json(LOG_FILE, workout_logs)
                            st.rerun()

# ----------------------------------------------------
# 탭 2: 📅 캘린더 및 루틴 복사
# ----------------------------------------------------
with tab_calendar:
    st.subheader("📅 캘린더 및 루틴 관리")
    
    kst_now = get_kst_now()
    col_y, col_m = st.columns(2)
    with col_y: selected_year = st.selectbox("연도", [kst_now.year - 1, kst_now.year, kst_now.year + 1], index=1, key="cal_year")
    with col_m: selected_month = st.selectbox("월", list(range(1, 13)), index=kst_now.month - 1, key="cal_month")

    completed_dates = set([log["date"] for log in workout_logs if log.get("completed", False)])
    cal = calendar.Calendar(firstweekday=0)
    month_days = cal.monthdayscalendar(selected_year, selected_month)
    
    week_cols = st.columns(7)
    for i, w_name in enumerate(["월", "화", "수", "목", "금", "토", "일"]):
        with week_cols[i]: st.markdown(f"<div style='text-align: center; font-weight: bold;'>{w_name}</div>", unsafe_allow_html=True)

    for week in month_days:
        cols = st.columns(7)
        for i, day in enumerate(week):
            with cols[i]:
                if day != 0:
                    date_str = f"{selected_year}-{selected_month:02d}-{day:02d}"
                    is_done = date_str in completed_dates
                    if st.button(f"✨ {day}" if is_done else f"{day}", key=f"m_cal_{date_str}", use_container_width=True):
                        st.session_state["selected_calendar_date"] = date_str

    st.markdown("---")
    selected_date = st.session_state["selected_calendar_date"]
    
    recorded_dates = sorted(list(set([log["date"] for log in workout_logs])), reverse=True)
    with st.container(border=True):
        st.markdown("#### 📋 루틴 복사하기")
        if recorded_dates:
            c_from, c_to, c_btn = st.columns([2, 2, 1])
            with c_from: source_date = st.selectbox("원본 날짜", recorded_dates, key="copy_source")
            with c_to: target_date_obj = st.date_input("대상 날짜", value=get_kst_date(), key="copy_target")
            with c_btn:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("복사", use_container_width=True, type="primary"):
                    target_str = target_date_obj.strftime("%Y-%m-%d")
                    for slog in [l for l in workout_logs if l["date"] == source_date]:
                        new_item = slog.copy()
                        new_item["id"] = get_kst_now().strftime("%Y%m%d%H%M%S%f") + "_" + str(os.urandom(2).hex())
                        new_item["date"] = target_str
                        new_item["completed"] = False
                        workout_logs.append(new_item)
                    save_json(LOG_FILE, workout_logs)
                    st.success("복사 완료!")
                    st.rerun()

    st.subheader(f"🏋️ [{selected_date}] 상세 기록")
    selected_date_logs = [log for log in workout_logs if log["date"] == selected_date]
    
    if not selected_date_logs:
        st.info("기록이 없습니다.")
    else:
        grouped_cal_logs = {}
        for log in selected_date_logs:
            grouped_cal_logs.setdefault(log["exercise"], []).append(log)
            
        for ex_name, logs in grouped_cal_logs.items():
            with st.container(border=True):
                col_t1, col_t2 = st.columns([4, 1])
                with col_t1: st.markdown(f"**{ex_name}**")
                with col_t2:
                    if st.button("🗑️ 삭제", key=f"cal_del_all_{ex_name}_{selected_date}"):
                        workout_logs = [item for item in workout_logs if not (item["date"] == selected_date and item["exercise"] == ex_name)]
                        save_json(LOG_FILE, workout_logs)
                        st.rerun()
                
                st.markdown("<hr style='margin:5px 0 10px 0;'>", unsafe_allow_html=True)
                
                for idx, log in enumerate(logs):
                    log_id = log.get('id', f"cal_item_{ex_name}_{idx}")
                    l_type = log.get("type", "weight")
                    
                    c_num, c_w, c_v, c_stat, c_del = st.columns([1, 2, 2, 1, 1])
                    with c_num: st.markdown(f"<div style='padding-top:8px;'>{idx+1}세트</div>", unsafe_allow_html=True)
                    with c_w: new_w = st.number_input("중량", value=float(log.get("weight", 0)), step=2.5, key=f"cal_w_{log_id}", label_visibility="collapsed")
                    with c_v: new_v = st.number_input("횟수", value=int(log.get("value", 0)), step=1, key=f"cal_v_{log_id}", label_visibility="collapsed")
                    with c_stat: is_done = st.checkbox("완료", value=log.get("completed", False), key=f"cal_chk_{log_id}", label_visibility="collapsed")
                    with c_del:
                        if st.button("❌", key=f"cal_del_one_{log_id}"):
                            workout_logs = [item for item in workout_logs if item.get('id') != log.get('id')]
                            save_json(LOG_FILE, workout_logs)
                            st.rerun()
                            
                    if new_w != log.get("weight", 0) or new_v != log.get("value", 0) or is_done != log.get("completed", False):
                        log["weight"] = new_w
                        log["value"] = new_v
                        log["completed"] = is_done
                        save_json(LOG_FILE, workout_logs)

    st.markdown("---")
    memos_db = load_json(MEMO_FILE, {})
    user_memo = st.text_area("📝 메모", value=memos_db.get(selected_date, ""), key=f"memo_{selected_date}")
    if st.button("메모 저장"):
        memos_db[selected_date] = user_memo
        save_json(MEMO_FILE, memos_db)
        st.success("저장 완료!")

# ----------------------------------------------------
# 탭 3: 📊 통계
# ----------------------------------------------------
with tab_stats:
    st.subheader("📊 볼륨 및 성장 분석")
    done_logs = [log for log in workout_logs if log.get("completed", False)]
    if not done_logs:
        st.info("완료된 운동 데이터가 없습니다.")
    else:
        df = pd.DataFrame(done_logs)
        df["date"] = pd.to_datetime(df["date"])
        df["year_month"] = df["date"].dt.strftime("%Y-%m")
        weight_df = df[df["type"] != "running"].copy()
        weight_df["volume"] = weight_df.get("weight", 0) * weight_df.get("value", 10)
        
        kst_now_ym = get_kst_now()
        current_ym = kst_now_ym.strftime("%Y-%m")
        last_ym = (kst_now_ym.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        monthly_vol = weight_df.groupby("year_month")["volume"].sum().to_dict()
        
        c1, c2 = st.columns(2)
        c1.metric("이번 달 볼륨", f"{monthly_vol.get(current_ym, 0):,.0f} kg")
        c2.metric("지난달 볼륨", f"{monthly_vol.get(last_ym, 0):,.0f} kg")

        st.markdown("---")
        ex_list = weight_df["exercise"].unique()
        if len(ex_list) > 0:
            target_ex = st.selectbox("종목 선택", ex_list)
            daily_max = weight_df[weight_df["exercise"] == target_ex].groupby("date")["weight"].max().reset_index().set_index("date")
            st.line_chart(daily_max, y="weight", color="#e74c3c")

    st.markdown("---")
    st.subheader("🧮 1RM 추정기")
    c1, c2 = st.columns(2)
    with c1: w_in = st.number_input("중량(kg)", value=60.0, step=2.5)
    with c2: r_in = st.number_input("횟수", value=8, step=1)
    st.info(f"💪 추정 1RM: **{w_in * (1 + r_in / 30.0):.1f} kg**")

# ----------------------------------------------------
# 탭 4: 🏋️‍♂️ 스트렝스 프로그램
# ----------------------------------------------------
with tab_strength:
    st.subheader("🏋️‍♂️ 스트렝스 프로그램 자동 생성")
    with st.container(border=True):
        prog_type = st.selectbox("프로그램", ["스타팅 스트렝스 (5x5)", "웬들러 5/3/1"])
        prog_target_date = st.date_input("적용 날짜", value=get_kst_date(), key="prog_date")
        base_weight = st.number_input("기준 중량(kg)", value=80.0, step=2.5)
        
        if st.button("자동 생성", type="primary", use_container_width=True):
            target_str = prog_target_date.strftime("%Y-%m-%d")
            for i in range(5 if "스타팅" in prog_type else 3):
                workout_logs.append({
                    "id": get_kst_now().strftime("%Y%m%d%H%M%S%f") + "_" + str(os.urandom(2).hex()),
                    "date": target_str, "category": "가슴", "exercise": "바벨 벤치프레스",
                    "weight": base_weight * 0.8, "value": 5, "type": "weight", "completed": False, "memo": "프로그램"
                })
            save_json(LOG_FILE, workout_logs)
            st.success("생성 완료!")

# ----------------------------------------------------
# 탭 5: ⏱️ 타이머
# ----------------------------------------------------
with tab_timer:
    st.subheader("⏱️ 인터벌 타이머")
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1: w_t = st.number_input("운동(초)", value=40, step=5)
        with c2: r_t = st.number_input("휴식(초)", value=20, step=5)
        sets = st.number_input("세트", value=5, step=1)

    timer_html = f"""
    <div style="text-align: center; font-family: sans-serif; padding: 25px; background: #2c3e50; border-radius: 16px; color: white;">
        <h3 id="status" style="margin-bottom: 5px; color: #ecf0f1;">대기 중</h3>
        <h1 id="timer" style="font-size: 75px; margin: 0; color: #f1c40f;">00</h1>
        <p id="round" style="font-size: 16px; color: #bdc3c7;">세트: 1 / {sets}</p>
        <div style="display: flex; justify-content: center; gap: 10px; margin-top: 15px;">
            <button onclick="startTimer()" style="background-color: #2ecc71; color: white; border: none; padding: 10px 15px; border-radius: 8px; cursor: pointer;">▶️ 시작</button>
            <button onclick="pauseTimer()" style="background-color: #f39c12; color: white; border: none; padding: 10px 15px; border-radius: 8px; cursor: pointer;">⏸️ 정지</button>
            <button onclick="stopTimer()" style="background-color: #e74c3c; color: white; border: none; padding: 10px 15px; border-radius: 8px; cursor: pointer;">⏹️ 리셋</button>
        </div>
    </div>
    <script>
        let w = {w_t}, r = {r_t}, s = {sets};
        let t = w, isW = true, c = 1, timerInterval = null, isRunning = false;
        function updateUI() {{
            document.getElementById("timer").innerText = t < 10 ? "0" + t : t;
            document.getElementById("round").innerText = "세트: " + c + " / " + s;
        }}
        function startTimer() {{
            if (isRunning) return;
            isRunning = true;
            document.getElementById("status").innerText = isW ? "🔥 운동 중!" : "☕ 휴식 중!";
            timerInterval = setInterval(() => {{
                if (t > 0) {{ t--; updateUI(); }} 
                else {{
                    isW = !isW; t = isW ? w : r;
                    if (!isW && c >= s) {{ clearInterval(timerInterval); isRunning = false; document.getElementById("status").innerText = "🎉 완료!"; return; }}
                    else if (isW) {{ c++; }}
                    document.getElementById("status").innerText = isW ? "🔥 운동 중!" : "☕ 휴식 중!";
                    updateUI();
                }}
            }}, 1000);
        }}
        function pauseTimer() {{ clearInterval(timerInterval); isRunning = false; document.getElementById("status").innerText = "⏸️ 일시정지"; }}
        function stopTimer() {{ clearInterval(timerInterval); isRunning = false; t = w; isW = true; c = 1; document.getElementById("status").innerText = "대기 중"; updateUI(); }}
    </script>
    """
    st.components.v1.html(timer_html, height=320)