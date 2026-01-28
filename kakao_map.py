import streamlit as st
import streamlit.components.v1 as components
import os
from dotenv import load_dotenv

# 1. 환경 변수 로드
load_dotenv()
kakao_js_key = os.getenv("KAKAO_JS_KEY")

# 페이지 설정
st.set_page_config(layout="wide", page_title="Kakao Map Basic")

st.title("🗺️ 카카오 지도 기본 (검색 기능 제외)")

# 2. API 키 확인
if not kakao_js_key:
    st.error("KAKAO_JS_KEY를 .env 파일에서 찾을 수 없습니다.")
    st.stop()

# 3. HTML/JS 코드 작성
# 검색 기능(libraries=services)을 제거하고 순수 지도만 로드합니다.
# autoload=false를 유지하여 안정적으로 로딩합니다.
html_code = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Kakao Map</title>
    <style>
        #map {{
            width: 100%;
            height: 500px;
        }}
        body {{
            margin: 0;
            padding: 0;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    
    <script type="text/javascript" src="https://dapi.kakao.com/v2/maps/sdk.js?appkey={kakao_js_key}&autoload=false"></script>
    
    <script>
        // 카카오 맵 로드 완료 후 실행
        kakao.maps.load(function() {{
            var container = document.getElementById('map'); // 지도를 담을 영역
            
            var options = {{
                // 중심 좌표 (예: 서울 시청)
                center: new kakao.maps.LatLng(37.5665, 126.9780), 
                level: 3 // 확대 레벨
            }};
            
            // 지도 생성
            var map = new kakao.maps.Map(container, options);

            // (선택사항) 중심에 마커 하나 찍어두기
            var markerPosition  = new kakao.maps.LatLng(37.5665, 126.9780); 
            var marker = new kakao.maps.Marker({{
                position: markerPosition
            }});
            marker.setMap(map);
            
            // 일반 지도와 스카이뷰로 지도 타입을 전환할 수 있는 지도타입 컨트롤 생성
            var mapTypeControl = new kakao.maps.MapTypeControl();
            map.addControl(mapTypeControl, kakao.maps.ControlPosition.TOPRIGHT);

            // 줌 컨트롤 생성
            var zoomControl = new kakao.maps.ZoomControl();
            map.addControl(zoomControl, kakao.maps.ControlPosition.RIGHT);
        }});
    </script>
</body>
</html>
"""

# 4. Streamlit에 HTML 렌더링
components.html(html_code, height=500)
