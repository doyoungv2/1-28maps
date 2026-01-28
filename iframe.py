import streamlit as st
import streamlit.components.v1 as components
import os
from dotenv import load_dotenv

# 1. 환경 변수 로드 (.env 파일이 같은 폴더에 있어야 함)
load_dotenv()
NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID")

# 2. 페이지 기본 설정 (전체 화면 활용)
st.set_page_config(layout="wide")

def get_map_html(client_id):
    """
    네이버 지도 HTML 코드를 생성하는 함수
    주의: Python f-string 내부이므로, JS/CSS의 중괄호 {}는 {{}}로 두 번 감싸야 함.
    """
    if not client_id:
        return "<div style='text-align:center; padding:50px;'><h3>Error: .env 파일에 NAVER_CLIENT_ID가 없습니다.</h3></div>"

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, minimum-scale=1.0, user-scalable=no">
        <title>Pro Map Service</title>
        <style>
            body, html {{ margin: 0; padding: 0; height: 100%; font-family: 'Noto Sans KR', sans-serif; overflow: hidden; }}
            .container {{ display: flex; height: 100vh; }}
            
            /* 사이드바 스타일 */
            .sidebar {{
                width: 300px;
                background: #f8f9fa;
                border-right: 1px solid #ddd;
                display: flex;
                flex-direction: column;
                z-index: 1000;
                box-shadow: 2px 0 5px rgba(0,0,0,0.1);
            }}
            .search-box {{ padding: 20px; background: #fff; border-bottom: 1px solid #eee; }}
            .search-box h2 {{ margin: 0 0 15px 0; font-size: 18px; color: #333; }}
            .input-group {{ display: flex; gap: 5px; }}
            input {{ flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 4px; outline: none; }}
            button {{ padding: 10px 15px; background: #2db400; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; white-space: nowrap; }}
            button:hover {{ background: #269900; }}
            
            .result-panel {{ flex: 1; padding: 20px; overflow-y: auto; }}
            
            /* 결과 카드 스타일 */
            .info-card {{
                background: white;
                padding: 15px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
                margin-bottom: 15px;
                border: 1px solid #eee;
            }}
            .info-label {{ font-size: 12px; color: #666; margin-bottom: 4px; }}
            .info-value {{ font-size: 16px; font-weight: bold; color: #333; margin-bottom: 10px; }}
            .distance-badge {{ 
                display: inline-block; 
                padding: 5px 10px; 
                background: #e8f5e9; 
                color: #2e7d32; 
                border-radius: 15px; 
                font-size: 13px; 
                font-weight: bold;
            }}

            /* 지도 스타일 */
            #map {{ flex: 1; height: 100%; }}
        </style>
        
        <script type="text/javascript" src="https://oapi.map.naver.com/openapi/v3/maps.js?ncpClientId={client_id}&submodules=geocoder"></script>
    </head>
    <body>
        <div class="container">
            <div class="sidebar">
                <div class="search-box">
                    <h2>📍 위치 검색 & 거리 측정</h2>
                    <div class="input-group">
                        <input type="text" id="addressInput" placeholder="주소 입력 (예: 판교역)" onkeydown="if(event.keyCode==13) searchAddress();">
                        <button onclick="searchAddress()">검색</button>
                    </div>
                </div>
                <div class="result-panel" id="resultPanel">
                    <div style="color:#888; text-align:center; margin-top:50px; font-size:14px;">
                        현재 위치를 탐색 중입니다...<br>브라우저 권한을 허용해주세요.
                    </div>
                </div>
            </div>
            
            <div id="map"></div>
        </div>

        <script>
            let map;
            let currentMarker = null;
            let searchMarker = null;
            let currentPos = null; // {{lat, lng}}
            let polyline = null; // 거리 선

            // 1. 지도 초기화
            function initMap() {{
                const mapOptions = {{
                    center: new naver.maps.LatLng(37.3595704, 127.105399),
                    zoom: 15,
                    scaleControl: false,
                    logoControl: false,
                    mapDataControl: false,
                    zoomControl: true,
                    zoomControlOptions: {{ position: naver.maps.Position.TOP_RIGHT }}
                }};
                
                map = new naver.maps.Map('map', mapOptions);
                
                // 현재 위치 가져오기
                if (navigator.geolocation) {{
                    navigator.geolocation.getCurrentPosition(onSuccessGeolocation, onErrorGeolocation);
                }} else {{
                    updateStatus("이 브라우저는 위치 정보를 지원하지 않습니다.");
                }}
            }}

            // 2. 현재 위치 성공 시
            function onSuccessGeolocation(position) {{
                const lat = position.coords.latitude;
                const lng = position.coords.longitude;
                currentPos = {{ lat: lat, lng: lng }};
                
                const location = new naver.maps.LatLng(lat, lng);
                map.setCenter(location);
                
                if (currentMarker) currentMarker.setMap(null);
                currentMarker = new naver.maps.Marker({{
                    position: location,
                    map: map,
                    title: "현재 위치",
                    icon: {{
                        content: '<div style="background:#4285F4; width:16px; height:16px; border:3px solid white; border-radius:50%; box-shadow:0 0 5px rgba(0,0,0,0.3);"></div>',
                        anchor: new naver.maps.Point(11, 11)
                    }}
                }});
                
                updateStatus("✅ 현재 위치 확인 완료.<br>목적지를 검색하여 거리를 측정하세요.");
            }}

            function onErrorGeolocation() {{
                updateStatus("❌ 위치 권한이 없거나 가져올 수 없습니다.");
            }}

            // 3. 주소 검색 (Geocoding)
            function searchAddress() {{
                const query = document.getElementById('addressInput').value;
                if (!query) {{
                    alert("주소를 입력해주세요.");
                    return;
                }}

                naver.maps.Service.geocode({{
                    query: query
                }}, function(status, response) {{
                    if (status !== naver.maps.Service.Status.OK) {{
                        return alert('검색 결과가 없습니다. 정확한 주소를 입력해주세요.');
                    }}

                    const result = response.v2.addresses[0];
                    const searchLat = parseFloat(result.y);
                    const searchLng = parseFloat(result.x);
                    const searchPoint = new naver.maps.LatLng(searchLat, searchLng);

                    // 지도 이동
                    map.setCenter(searchPoint);
                    map.setZoom(15);
                    
                    if (searchMarker) searchMarker.setMap(null);
                    searchMarker = new naver.maps.Marker({{
                        position: searchPoint,
                        map: map,
                        animation: naver.maps.Animation.DROP
                    }});

                    // 거리 계산 실행
                    calculateAndDraw(searchPoint, result.roadAddress || result.jibunAddress);
                }});
            }}

            // 4. 거리 계산 및 선 그리기
            function calculateAndDraw(targetPoint, addressName) {{
                if (!currentPos) {{
                    alert("현재 위치를 먼저 가져와야 거리를 계산할 수 있습니다.");
                    return;
                }}

                const startPoint = new naver.maps.LatLng(currentPos.lat, currentPos.lng);
                
                // 거리 계산 (미터)
                const dist = map.getProjection().getDistance(startPoint, targetPoint);
                const kmDist = (dist / 1000).toFixed(2); // km 변환

                // 선 그리기
                if (polyline) polyline.setMap(null);
                polyline = new naver.maps.Polyline({{
                    map: map,
                    path: [startPoint, targetPoint],
                    strokeColor: '#FF0000',
                    strokeWeight: 4,
                    strokeOpacity: 0.8,
                    strokeStyle: 'shortdash'
                }});
                
                // 정보창 HTML 생성 (JS 템플릿 리터럴 내의 변수는 ${{}}로 이스케이프 필요)
                const html = `
                    <div class="info-card">
                        <div class="info-label">📍 목적지</div>
                        <div class="info-value">${{addressName}}</div>
                        <hr style="border:0; border-top:1px solid #eee; margin:10px 0;">
                        <div class="info-label">📏 현재 위치와의 직선거리</div>
                        <div class="distance-badge">${{kmDist}} km</div>
                    </div>
                `;
                updateStatus(html);
                
                // 줌 조절 (두 지점이 다 보이게)
                const bounds = new naver.maps.LatLngBounds();
                bounds.extend(startPoint);
                bounds.extend(targetPoint);
                map.fitBounds(bounds, {{top: 50, right: 50, bottom: 50, left: 350}});
            }}

            function updateStatus(html) {{
                document.getElementById('resultPanel').innerHTML = html;
            }}

            // 실행
            initMap();
        </script>
    </body>
    </html>
    """
    return html_code

# --- Main 실행 ---
st.title("🗺️ Pro Map Service: 위치 검색 & 거리 측정")
st.caption("Developed by Map Master (20 Years Experience)")

# HTML 생성 및 렌더링
map_html = get_map_html(NAVER_CLIENT_ID)
components.html(map_html, height=800) # 높이를 넉넉하게 800px로 설정