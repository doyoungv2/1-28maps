import streamlit as st
import pandas as pd
import pydeck as pdk
from openai import OpenAI
import os
from datetime import datetime, timedelta
import math
import time

# --- 0. 페이지 설정 (반드시 최상단) ---
st.set_page_config(
    page_title="DOUGH AI Premium Planner",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://platform.openai.com/account/api-keys',
        'About': "# DOUGH AI 여행 플래너 V2.5\n사용자 API Key를 사용하는 안전한 버전입니다."
    }
)

# --- 1. DataManager: 데이터 및 상수 관리 클래스 ---
class DataManager:
    def __init__(self):
        # 도시 데이터베이스
        self.CITY_DB = {
            "서울/인천 (ICN)": {"coords": [126.45, 37.46], "timezone": 9, "currency": "KRW"},
            "도쿄 (NRT)": {"coords": [140.39, 35.77], "timezone": 9, "currency": "JPY"},
            "오사카 (KIX)": {"coords": [135.23, 34.43], "timezone": 9, "currency": "JPY"},
            "후쿠오카 (FUK)": {"coords": [130.45, 33.58], "timezone": 9, "currency": "JPY"},
            "상하이 (PVG)": {"coords": [121.80, 31.14], "timezone": 8, "currency": "CNY"},
            "홍콩 (HKG)": {"coords": [113.91, 22.30], "timezone": 8, "currency": "HKD"},
            "방콕 (BKK)": {"coords": [100.75, 13.69], "timezone": 7, "currency": "THB"},
            "싱가포르 (SIN)": {"coords": [103.99, 1.36], "timezone": 8, "currency": "SGD"},
            "다낭 (DAD)": {"coords": [108.19, 16.05], "timezone": 7, "currency": "VND"},
            "파리 (CDG)": {"coords": [2.55, 49.00], "timezone": 1, "currency": "EUR"},
            "런던 (LHR)": {"coords": [-0.46, 51.47], "timezone": 0, "currency": "GBP"},
            "로마 (FCO)": {"coords": [12.24, 41.80], "timezone": 1, "currency": "EUR"},
            "바르셀로나 (BCN)": {"coords": [2.08, 41.29], "timezone": 1, "currency": "EUR"},
            "뉴욕 (JFK)": {"coords": [-73.77, 40.64], "timezone": -5, "currency": "USD"},
            "로스앤젤레스 (LAX)": {"coords": [-118.40, 33.94], "timezone": -8, "currency": "USD"},
            "샌프란시스코 (SFO)": {"coords": [-122.37, 37.62], "timezone": -8, "currency": "USD"},
            "하와이 (HNL)": {"coords": [-157.92, 21.31], "timezone": -10, "currency": "USD"},
            "시드니 (SYD)": {"coords": [151.17, -33.94], "timezone": 11, "currency": "AUD"},
            "두바이 (DXB)": {"coords": [55.36, 25.25], "timezone": 4, "currency": "AED"},
            "남아프리카공화국 (CPT)": {"coords": [18.60, -33.97], "timezone": 2, "currency": "ZAR"},
            "칸쿤 (CUN)": {"coords": [-86.85, 21.04], "timezone": -5, "currency": "MXN"},
        }
        self.CITY_LIST = list(self.CITY_DB.keys())

    def get_coords(self, city_name):
        return self.CITY_DB.get(city_name, {}).get("coords", [0, 0])

    def get_currency(self, city_name):
        return self.CITY_DB.get(city_name, {}).get("currency", "USD")

# --- 2. Utils: 계산 및 유틸리티 함수 ---
class Utils:
    @staticmethod
    def haversine(coord1, coord2):
        """두 좌표(위도, 경도) 사이의 대권 거리(km) 계산"""
        R = 6371  # 지구 반지름 (km)
        lon1, lat1 = coord1
        lon2, lat2 = coord2
        
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    @staticmethod
    def estimate_flight_time(distance_km):
        """거리에 따른 대략적인 비행 시간 계산"""
        if distance_km == 0: return "0시간"
        hours = (distance_km / 800) + 0.5
        h = int(hours)
        m = int((hours - h) * 60)
        return f"{h}시간 {m}분"

# --- 3. StyleManager: CSS 및 UI 디자인 ---
class StyleManager:
    @staticmethod
    def apply_styles():
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;700;900&display=swap');
        
        html, body, [class*="css"] {
            font-family: 'Noto Sans KR', sans-serif;
            color: #1A1A1A;
        }
        .stApp { background-color: #F8F9FA; }
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E0E0E0;
        }

        /* 1. 화려한 타이틀 */
        .title-container {
            background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
            background-size: 400% 400%;
            animation: gradient 15s ease infinite;
            border-radius: 20px;
            padding: 40px 20px;
            text-align: center;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 40px;
            position: relative;
        }
        @keyframes gradient {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        .title-text {
            color: white;
            font-size: 3rem;
            font-weight: 900;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .title-sub {
            color: rgba(255,255,255,0.9);
            font-size: 1.2rem;
            margin-top: 10px;
        }
        
        /* 피자 아이콘 애니메이션 */
        .floating-pizza {
            position: absolute;
            top: 10px; right: 20px;
            font-size: 3rem;
            animation: float 3s ease-in-out infinite;
        }
        @keyframes float {
            0% { transform: translateY(0px) rotate(0deg); }
            50% { transform: translateY(-10px) rotate(10deg); }
            100% { transform: translateY(0px) rotate(0deg); }
        }

        /* 2. 대시보드 카드 */
        .dashboard-card {
            background: rgba(255, 255, 255, 0.7);
            backdrop-filter: blur(10px);
            border-radius: 16px;
            border: 1px solid rgba(255, 255, 255, 0.3);
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.1);
            padding: 20px;
            text-align: center;
        }
        .metric-value { font-size: 1.8rem; font-weight: bold; color: #333; }
        .metric-label { font-size: 0.9rem; color: #666; text-transform: uppercase; }

        /* 3. 계획표 스타일 */
        .plan-container {
            background-color: white;
            padding: 40px;
            border-radius: 15px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.05);
            line-height: 1.8;
            border-left: 5px solid #e73c7e;
        }
        
        .stButton>button {
            border-radius: 50px;
            font-weight: bold;
            border: none;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            transition: all 0.3s;
        }
        .stButton>button:hover { transform: scale(1.05); }
        </style>
        """, unsafe_allow_html=True)

# --- 4. LogicManager: 핵심 비즈니스 로직 ---
class LogicManager:
    def __init__(self, data_manager):
        self.dm = data_manager

    # [중요 변경] api_key를 인자로 받아서 매번 새로운 클라이언트를 생성
    def generate_plan(self, inputs, api_key):
        """OpenAI API를 사용하여 여행 계획 생성"""
        try:
            client = OpenAI(api_key=api_key)
        except Exception as e:
            raise Exception("API Key가 올바르지 않습니다.")

        system_prompt = """
        당신은 20년 경력의 전설적인 여행 플래너 '캡틴 도우(Dough)'입니다.
        
        [행동 지침]
        1. **소설 같은 몰입감:** 장소의 공기, 냄새, 소리까지 묘사하세요.
        2. **초상세 일정:** 아침부터 밤까지 시간 흐름을 명확히 하고, 날짜별 1500자 이상 작성하세요.
        3. **실전 꿀팁 포함:** 현지인 맛집, 주의사항을 포함하세요.
        4. **Markdown 포맷:** 가독성을 위해 볼드체, 리스트 등을 적극 활용하세요.
        """

        user_prompt = f"""
        # 여행 요청서
        - **여행 이름:** {inputs['name']}
        - **경로:** {inputs['start']} ✈️ {inputs['mid']} (경유) ✈️ {inputs['end']}
        - **기간:** {inputs['s_date']} ~ {inputs['e_date']} ({inputs['days']}일간)
        
        위 정보를 바탕으로, 읽는 순간 당장 떠나고 싶어지는 환상적인 여행 계획서를 꽉 채워서 작성해줘.
        """

        response = client.chat.completions.create(
            model="gpt-4o", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.75
        )
        return response.choices[0].message.content

    def generate_checklist(self, destination):
        base_items = ["여권", "지갑(현금/카드)", "충전기 & 보조배터리", "비상약", "세면도구"]
        special_items = []
        if "미국" in destination or "하와이" in destination:
            special_items = ["ESTA 비자 출력물", "110V 돼지코", "팁용 1달러"]
        elif "유럽" in destination or "파리" in destination:
            special_items = ["소매치기 방지 스트랩", "편한 운동화", "멀티 어댑터"]
        elif "동남아" in destination:
            special_items = ["휴대용 선풍기", "모기 기피제", "수영복"]
        else:
            special_items = ["여행자 보험 증서", "카메라"]
        return base_items + special_items

# --- 5. Main Application ---

def main():
    dm = DataManager()
    logic = LogicManager(dm)
    StyleManager.apply_styles()

    if 'plan_data' not in st.session_state: st.session_state.plan_data = None
    if 'page' not in st.session_state: st.session_state.page = "Plan"

    # --- Header Area ---
    st.markdown("""
        <div class="title-container">
            <div class="floating-pizza">🍕</div>
            <div class="title-text">DOUGH AI WORLD PLANNER</div>
            <div class="title-sub">Secure & Premium Travel Planning Service</div>
        </div>
    """, unsafe_allow_html=True)

    # --- Sidebar (Input Area) ---
    with st.sidebar:
        st.header("🔑 Authentication")
        
        # [핵심] API 키 입력창 추가
        api_key_input = st.text_input(
            "OpenAI API Key",
            type="password",
            placeholder="sk-..."
        )
        st.caption("🔒 입력하신 키는 저장되지 않고 휘발됩니다.")
        st.markdown("---")

        st.header("✈️ Trip Configuration")
        trip_name = st.text_input("여행 테마 (Title)", "나를 찾는 모험, 파리")
        
        st.subheader("📍 Route")
        start_city = st.selectbox("출발지 (Origin)", dm.CITY_LIST, index=0)
        mid_city = st.selectbox("경유지 (Stopover)", ["선택 안함 (Direct)"] + dm.CITY_LIST, index=0)
        end_city = st.selectbox("도착지 (Destination)", dm.CITY_LIST, index=9)
        
        st.subheader("📅 Schedule")
        col1, col2 = st.columns(2)
        start_date = col1.date_input("가는 날", datetime.today() + timedelta(days=30))
        end_date = col2.date_input("오는 날", start_date + timedelta(days=7))
        
        # 거리 및 시간 계산 (미리보기)
        start_coords = dm.get_coords(start_city)
        end_coords = dm.get_coords(end_city)
        mid_coords = None
        
        if mid_city != "선택 안함 (Direct)":
            mid_coords = dm.get_coords(mid_city)
            dist1 = Utils.haversine(start_coords, mid_coords)
            dist2 = Utils.haversine(mid_coords, end_coords)
            total_dist = dist1 + dist2
        else:
            total_dist = Utils.haversine(start_coords, end_coords)
        
        flight_time_est = Utils.estimate_flight_time(total_dist)

        st.markdown("---")
        
        # Action Button
        if st.button("🚀 Generate Itinerary", use_container_width=True):
            if not api_key_input:
                st.error("🚨 API Key를 먼저 입력해주세요!")
            elif not api_key_input.startswith("sk-"):
                st.error("🚨 올바른 OpenAI API Key 형식이 아닙니다.")
            else:
                with st.spinner("AI가 전 세계 데이터를 분석하고 최적의 경로를 시뮬레이션 중입니다..."):
                    inputs = {
                        "name": trip_name,
                        "start": start_city,
                        "mid": mid_city if mid_city != "선택 안함 (Direct)" else "직항",
                        "end": end_city,
                        "s_date": start_date,
                        "e_date": end_date,
                        "days": (end_date - start_date).days + 1
                    }
                    try:
                        # [핵심] 사용자가 입력한 키를 전달
                        plan_text = logic.generate_plan(inputs, api_key_input)
                        
                        st.session_state.plan_data = {
                            "text": plan_text,
                            "stats": {
                                "dist": int(total_dist),
                                "time": flight_time_est,
                                "currency": dm.get_currency(end_city)
                            },
                            "route": {
                                "start": start_city, "mid": mid_city, "end": end_city,
                                "s_coord": start_coords, "m_coord": mid_coords, "e_coord": end_coords
                            }
                        }
                        st.success("Planning Completed!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"오류 발생: {e}")

    # --- Main Content Area ---
    tab1, tab2, tab3 = st.tabs(["🗺️ Dashboard & Map", "📝 Detailed Itinerary", "🎒 Checklist"])
    
    # [Tab 1] 대시보드 및 지도
    with tab1:
        if st.session_state.plan_data:
            stats = st.session_state.plan_data["stats"]
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(f"""<div class="dashboard-card"><div class="metric-value">{stats['dist']:,} km</div><div class="metric-label">총 이동 거리</div></div>""", unsafe_allow_html=True)
            with c2:
                st.markdown(f"""<div class="dashboard-card"><div class="metric-value">{stats['time']}</div><div class="metric-label">예상 비행 시간</div></div>""", unsafe_allow_html=True)
            with c3:
                st.markdown(f"""<div class="dashboard-card"><div class="metric-value">{stats['currency']}</div><div class="metric-label">현지 통화</div></div>""", unsafe_allow_html=True)
            with c4:
                d_day = (start_date - datetime.today().date()).days
                d_text = f"D-{d_day}" if d_day > 0 else "Today!"
                st.markdown(f"""<div class="dashboard-card"><div class="metric-value" style="color:#e73c7e">{d_text}</div><div class="metric-label">출발까지</div></div>""", unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

        st.subheader("🌍 Real-time Flight Path")
        route_data = st.session_state.plan_data["route"] if st.session_state.plan_data else None
        layers = []
        view_state = pdk.ViewState(latitude=30, longitude=120, zoom=1.5, pitch=30)

        if route_data:
            s_c = route_data["s_coord"]
            e_c = route_data["e_coord"]
            m_c = route_data["m_coord"]
            
            arcs = []
            if m_c:
                arcs.append({"source": s_c, "target": m_c, "color": [255, 0, 128]})
                arcs.append({"source": m_c, "target": e_c, "color": [0, 128, 255]})
            else:
                arcs.append({"source": s_c, "target": e_c, "color": [255, 0, 128]})

            layers.append(pdk.Layer(
                "ArcLayer", data=pd.DataFrame(arcs),
                get_source_position="source", get_target_position="target",
                get_source_color="color", get_target_color="color",
                get_width=5, get_tilt=15, pickable=True
            ))
            
            points = [{"pos": s_c, "name": route_data["start"]}, {"pos": e_c, "name": route_data["end"]}]
            if m_c: points.append({"pos": m_c, "name": route_data["mid"]})
            layers.append(pdk.Layer(
                "ScatterplotLayer", data=pd.DataFrame(points),
                get_position="pos", get_color=[0, 0, 0, 200], get_radius=200000,
                pickable=True, filled=True
            ))
            
            mid_lat = (s_c[1] + e_c[1]) / 2
            mid_lon = (s_c[0] + e_c[0]) / 2
            view_state = pdk.ViewState(latitude=mid_lat, longitude=mid_lon, zoom=1.5, pitch=40)

        st.pydeck_chart(pdk.Deck(
            map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
            initial_view_state=view_state,
            layers=layers,
            tooltip={"html": "<b>Location:</b> {name}"}
        ))

    # [Tab 2] 상세 일정표
    with tab2:
        if st.session_state.plan_data:
            st.markdown("### 📝 AI Generated Itinerary")
            st.download_button(
                label="📥 일정표 다운로드 (.txt)",
                data=st.session_state.plan_data["text"],
                file_name=f"DOUGH_Trip_{datetime.today().strftime('%Y%m%d')}.txt",
            )
            st.markdown(f"""<div class="plan-container">{st.session_state.plan_data["text"]}</div>""", unsafe_allow_html=True)
        else:
            st.info("👈 사이드바에 API Key를 입력하고 여행 정보를 설정해주세요.")

    # [Tab 3] 체크리스트
    with tab3:
        st.subheader("🎒 Smart Packing List")
        if st.session_state.plan_data:
            items = logic.generate_checklist(st.session_state.plan_data["route"]["end"])
            col_a, col_b = st.columns(2)
            for i, item in enumerate(items):
                (col_a if i % 2 == 0 else col_b).checkbox(item, key=f"check_{i}")
            st.markdown("---")
            if new_item := st.text_input("추가할 물품"):
                st.checkbox(new_item, value=True)
        else:
            st.warning("여행 계획을 먼저 생성해주세요.")

if __name__ == "__main__":
    main()