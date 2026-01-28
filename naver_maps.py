import streamlit as st
import folium
from streamlit_folium import st_folium
import math
from streamlit_geolocation import streamlit_geolocation
from geopy.geocoders import Nominatim
import streamlit.components.v1 as components
from dotenv import load_dotenv
import os

# ---------------------------------------------------------
# 0. 환경 변수 로드 (.env)
# ---------------------------------------------------------
load_dotenv()

# .env에서 키 가져오기 (공백 제거 기능 추가)
NAVER_CLIENT_ID = os.getenv("NAVE_CLIENT_ID", "").strip()
NAVER_CLIENT_SECRET = os.getenv("NAVE_CLIENT_SECRET", "").strip()

# 페이지 설정
st.set_page_config(page_title="Map Master: Hybrid Map", layout="wide")

# ---------------------------------------------------------
# 1. 거리 계산 함수 (하버사인)
# ---------------------------------------------------------
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) * math.sin(d_lat / 2) +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(d_lon / 2) * math.sin(d_lon / 2))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# ---------------------------------------------------------
# 2. 지오코딩 (주소 -> 좌표)
# ---------------------------------------------------------
def get_coordinates(address):
    geolocator = Nominatim(user_agent="map_master_final_v1")
    try:
        location = geolocator.geocode(address)
        if location:
            return location.latitude, location.longitude, location.address
        else:
            return None, None, None
    except Exception:
        return None, None, None

# ---------------------------------------------------------
# 3. 네이버 지도 HTML 생성 (Iframe용)
# ---------------------------------------------------------
def generate_naver_map_html(lat, lon, client_id):
    # API 키가 없을 경우 에러 메시지 표시
    if not client_id or client_id == "None":
        return f"""
        <div style='text-align:center; padding:20px; color:red; background:#ffe6e6; border:1px solid red;'>
            <h3>⚠️ API 설정 오류</h3>
            <p>.env 파일에서 <b>NAVE_CLIENT_ID</b>를 찾을 수 없습니다.</p>
        </div>
        """
    
    # 네이버 지도 스크립트
    html_code = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, minimum-scale=1.0, user-scalable=no">
        <script type="text/javascript" src="https://oapi.map.naver.com/openapi/v3/maps.js?ncpKeyId={client_id}"></script>
        <style>
            body, html {{ margin: 0; padding: 0; height: 100%; width: 100%; overflow: hidden; }}
            #map {{ width: 100%; height: 100%; }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        <script>
            var mapOptions = {{
                center: new naver.maps.LatLng({lat}, {lon}),
                zoom: 15,
                scaleControl: false,
                logoControl: false,
                zoomControl: true,
                minZoom: 1
            }};
            
            try {{
                var map = new naver.maps.Map('map', mapOptions);
                var marker = new naver.maps.Marker({{
                    position: new naver.maps.LatLng({lat}, {lon}),
                    map: map
                }});
            }} catch (e) {{
                document.getElementById('map').innerHTML = "<div style='padding:20px; color:red;'>지도 로드 실패: 인증 오류가 발생했습니다.<br>콘솔의 Web 서비스 URL 설정을 확인하세요.</div>";
            }}
        </script>
    </body>
    </html>
    """
    return html_code

# ---------------------------------------------------------
# 4. 앱 UI 시작
# ---------------------------------------------------------
st.title("🗺️ Map Master: 듀얼 맵 시스템")

# [디버깅용] API 키 상태 확인 (사이드바)
with st.sidebar:
    st.header("🔑 시스템 상태")
    if NAVER_CLIENT_ID:
        # 보안을 위해 앞 4자리만 보여줌
        masked_id = NAVER_CLIENT_ID[:4] + "*" * (len(NAVER_CLIENT_ID)-4)
        st.success(f"Client ID 로드됨: `{masked_id}`")
    else:
        st.error("❌ Client ID 로드 실패! .env 파일을 확인하세요.")

    st.markdown("---")
    st.header("🔍 목적지 검색")
    
    # Session State 초기화
    if 'target_lat' not in st.session_state:
        st.session_state['target_lat'] = 37.5666805
        st.session_state['target_lon'] = 126.9784147
        st.session_state['target_name'] = "서울시청"

    search_query = st.text_input("장소 입력", key="search_input")
    if st.button("검색 실행"):
        if search_query:
            lat, lon, addr = get_coordinates(search_query)
            if lat and lon:
                st.session_state['target_lat'] = lat
                st.session_state['target_lon'] = lon
                st.session_state['target_name'] = search_query
                st.success(f"확인: {addr}")
            else:
                st.error("장소를 찾을 수 없습니다.")

# 메인 화면 구성
st.info(f"📍 현재 타겟: **{st.session_state['target_name']}**")

# 1. GPS 섹션
st.subheader("1. 📡 내 위치 정보")
location = streamlit_geolocation()

target_lat = st.session_state['target_lat']
target_lon = st.session_state['target_lon']
user_lat, user_lon = 37.5665, 126.9780 # 기본값
has_gps = False

if location and location['latitude'] is not None:
    user_lat = location['latitude']
    user_lon = location['longitude']
    has_gps = True
    dist = calculate_distance(user_lat, user_lon, target_lat, target_lon)
    st.write(f"내 위치에서 {st.session_state['target_name']}까지 거리: **{dist:.2f} km**")
else:
    st.warning("위치 권한 버튼(Get Location)을 눌러주세요. (GPS 미수신 시 서울 중심 기준)")

# 2. 지도 섹션 (5:5 분할)
st.subheader("2. 🗺️ 듀얼 맵 (Folium vs Naver)")
col1, col2 = st.columns(2)

# 왼쪽: Folium
with col1:
    st.markdown("### 🌐 Global Map (Folium)")
    m = folium.Map(location=[target_lat, target_lon], zoom_start=14)
    if has_gps:
        folium.Marker([user_lat, user_lon], icon=folium.Icon(color='blue', icon='user')).add_to(m)
        folium.PolyLine([[user_lat, user_lon], [target_lat, target_lon]], color="red", weight=2.5).add_to(m)
    folium.Marker([target_lat, target_lon], icon=folium.Icon(color='red', icon='star')).add_to(m)
    st_folium(m, height=400, use_container_width=True)

# 오른쪽: 네이버 지도
with col2:
    st.markdown("### 🇰🇷 Korea Map (Naver)")
    if NAVER_CLIENT_ID:
        naver_html = generate_naver_map_html(target_lat, target_lon, NAVER_CLIENT_ID)
        components.html(naver_html, height=400)
    else:
        st.error("API 키가 없어 네이버 지도를 표시할 수 없습니다.")