import os
import sys
from datetime import datetime
import pandas as pd
import requests
import streamlit as st
import folium
from streamlit_folium import st_folium

# ==========================================
# 自動載入 .env 檔案
# ==========================================
if os.path.exists(".env"):
    try:
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip()
    except Exception:
        pass

# ==========================================
# 全域常數設定
# ==========================================
CWA_API_KEY = os.environ.get("CWA_API_KEY", "")
DATA_ID = "F-C0032-005"  # 一般天氣預報-一週縣市天氣預報

# 台灣 22 縣市之經緯度座標定義
TAIWAN_COUNTIES = {
    "臺北市": [25.0330, 121.5654], "新北市": [25.0117, 121.4659],
    "桃園市": [24.9936, 121.3010], "臺中市": [24.1477, 120.6736],
    "臺南市": [22.9997, 120.2270], "高雄市": [22.6273, 120.3014],
    "基隆市": [25.1283, 121.7419], "新竹市": [24.8138, 120.9675],
    "新竹縣": [24.8383, 121.0177], "苗栗縣": [24.5649, 120.8207],
    "彰化縣": [24.0517, 120.5161], "南投縣": [23.9155, 120.6871],
    "雲林縣": [23.7092, 120.4313], "嘉義市": [23.4755, 120.4473],
    "嘉義縣": [23.4518, 120.2554], "屏東縣": [22.6761, 120.4885],
    "宜蘭縣": [24.7021, 121.7377], "花蓮縣": [23.9769, 121.6044],
    "臺東縣": [22.7972, 121.1159], "澎湖縣": [23.5711, 119.5793],
    "金門縣": [24.4497, 118.3768], "連江縣": [26.1519, 119.9300]
}

COUNTY_EN = {
    "臺北市": "Taipei City", "新北市": "New Taipei City", "桃園市": "Taoyuan City",
    "臺中市": "Taichung City", "臺南市": "Tainan City", "高雄市": "Kaohsiung City",
    "基隆市": "Keelung City", "新竹市": "Hsinchu City", "新竹縣": "Hsinchu County",
    "苗栗縣": "Miaoli County", "彰化縣": "Changhua County", "南投縣": "Nantou County",
    "雲林縣": "Yunlin County", "嘉義市": "Chiayi City", "嘉義縣": "Chiayi County",
    "屏東縣": "Pingtung County", "宜蘭縣": "Yilan County", "花蓮縣": "Hualien County",
    "臺東縣": "Taitung County", "澎湖縣": "Penghu County", "金門縣": "Kinmen County",
    "連江縣": "Lienchiang County"
}

# ==========================================
# 頁面基本配置與 CSS 注入
# ==========================================
st.set_page_config(
    page_title="L'Air de Taiwan | 一週氣象",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 日系時尚雜誌風格 CSS
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,600;1,400&family=Noto+Serif+TC:wght@300;400;600&family=Inter:wght@300;400&display=swap" rel="stylesheet">
    <style>
        /* 全域背景與基礎字型設定 */
        .stApp {
            background-color: #FBFBF9 !important;
            color: #2C2C2C !important;
            font-family: 'Inter', 'Noto Serif TC', serif;
        }
        
        /* 隱藏頂部預設線條 */
        header { visibility: hidden; }
        
        /* 隱藏 Folium 地圖下方預設的白邊與陰影 */
        iframe {
            border-radius: 16px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.04);
            border: none;
        }
        
        /* 縣市標題大字 */
        .county-header {
            padding: 10px 0 30px 0;
            border-bottom: 1px solid rgba(0,0,0,0.05);
            margin-bottom: 30px;
        }
        .county-header h2 {
            font-family: 'Noto Serif TC', serif;
            font-size: 3.2rem;
            font-weight: 600;
            color: #2C2C2C;
            margin: 0 0 5px 0;
            letter-spacing: 2px;
        }
        .county-header p {
            font-family: 'Cormorant Garamond', serif;
            font-size: 1.5rem;
            font-style: italic;
            color: #8C8C8C;
            margin: 0;
            letter-spacing: 1px;
        }

        /* 預報卡片列表容器 */
        .forecast-list {
            display: flex;
            flex-direction: column;
            gap: 20px;
            padding-bottom: 40px;
            height: 650px;
            overflow-y: auto;
            padding-right: 15px;
            scrollbar-width: thin;
            scrollbar-color: #D2C4B7 transparent;
        }
        .forecast-list::-webkit-scrollbar {
            width: 6px;
        }
        .forecast-list::-webkit-scrollbar-thumb {
            background-color: #D2C4B7;
            border-radius: 10px;
        }
        
        /* 單張美學氣象卡片 */
        .weather-card {
            background: #FFFFFF;
            border-radius: 16px;
            padding: 24px 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.02);
            border: 1px solid rgba(0,0,0,0.01);
            transition: transform 0.4s cubic-bezier(0.165, 0.84, 0.44, 1), box-shadow 0.4s cubic-bezier(0.165, 0.84, 0.44, 1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .weather-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 35px rgba(0,0,0,0.06);
        }
        
        /* 卡片內部排版：左側時段與文青短語 */
        .card-left {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        .card-time {
            font-family: 'Inter', sans-serif;
            font-size: 0.85rem;
            color: #A0A0A0;
            letter-spacing: 2px;
            text-transform: uppercase;
        }
        .card-wx {
            font-family: 'Noto Serif TC', serif;
            font-size: 1.3rem;
            color: #2C2C2C;
            font-weight: 600;
        }
        .card-desc {
            font-family: 'Noto Serif TC', serif;
            font-size: 0.95rem;
            color: #8C8C8C;
            font-weight: 300;
        }
        
        /* 卡片內部排版：右側大字級氣溫 */
        .card-right {
            text-align: right;
        }
        .card-temp {
            font-family: 'Cormorant Garamond', serif;
            font-size: 2.8rem;
            font-weight: 300;
            color: #2C2C2C;
            line-height: 1;
        }
        
    </style>
""", unsafe_allow_html=True)


# ==========================================
# 輔助函數與 API 快取邏輯
# ==========================================
def parse_time(start_str):
    t_str = start_str.split('+')[0]
    if 'T' in t_str:
        return datetime.strptime(t_str, "%Y-%m-%dT%H:%M:%S")
    return datetime.strptime(t_str, "%Y-%m-%d %H:%M:%S")

def get_poetic_desc(wx):
    if "晴" in wx and "雲" not in wx and "雨" not in wx:
        return "陽光傾瀉，萬物明朗"
    elif "多雲" in wx and "晴" in wx and "雨" not in wx:
        return "雲影交錯，日光微透"
    elif "多雲" in wx and "雨" not in wx:
        return "天色柔和，微風徐徐"
    elif "陰" in wx and "雨" not in wx:
        return "靜謐沈穩，適合沈思"
    elif "雨" in wx and "雷" not in wx:
        return "雨絲如詩，洗滌塵埃"
    elif "雷" in wx:
        return "雷聲隱隱，雨水傾盆"
    elif "雪" in wx:
        return "雪花紛飛，銀裝素裹"
    else:
        return "氣象萬千，感受自然"

@st.cache_data(ttl=3600)
def fetch_weather_data(api_key):
    url = f"https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/{DATA_ID}"
    params = {"Authorization": api_key, "format": "JSON"}
    
    try:
        try:
            response = requests.get(url, params=params, timeout=10)
        except requests.exceptions.SSLError:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            response = requests.get(url, params=params, timeout=10, verify=False)
            
        response.raise_for_status()
        data = response.json()
        locations = data.get("cwaopendata", {}).get("dataset", {}).get("location", [])
        
        all_records = []
        for loc in locations:
            location_name = loc.get("locationName")
            weather_elements = loc.get("weatherElement", [])
            
            forecast_dict = {}
            for element in weather_elements:
                elem_name = element.get("elementName")
                if elem_name not in ["Wx", "MaxT", "MinT"]:
                    continue
                for time_block in element.get("time", []):
                    start = time_block.get("startTime")
                    end = time_block.get("endTime")
                    value = time_block.get("parameter", {}).get("parameterName", "")
                    
                    key = (start, end)
                    if key not in forecast_dict:
                        forecast_dict[key] = {}
                    forecast_dict[key][elem_name] = value
                    
            for (start, end), elements in sorted(forecast_dict.items()):
                start_dt = parse_time(start)
                date_str = start_dt.strftime("%m/%d")
                
                # 計算相對天數以提供更口語的描述
                today = datetime.now().date()
                delta_days = (start_dt.date() - today).days
                
                if delta_days == 0:
                    day_prefix = "今日"
                elif delta_days == 1:
                    day_prefix = "明日"
                elif delta_days == 2:
                    day_prefix = "後天"
                else:
                    day_prefix = date_str
                    
                period_name = "白天" if 6 <= start_dt.hour < 18 else "夜晚"
                time_label = f"{day_prefix} {period_name}"
                
                all_records.append({
                    "縣市": location_name,
                    "時間標籤": time_label,
                    "完整時間": start_dt,
                    "天氣現象": elements.get("Wx", ""),
                    "最低溫": int(elements.get("MinT", 0)),
                    "最高溫": int(elements.get("MaxT", 0))
                })
        return all_records
    except Exception as e:
        raise RuntimeError(f"API 請求失敗: {e}")

# ==========================================
# 狀態初始化與主程式
# ==========================================
if "selected_county" not in st.session_state:
    st.session_state.selected_county = "臺中市"

if not CWA_API_KEY:
    st.error("請在 .env 檔案中設定您的 CWA_API_KEY。")
    st.stop()

with st.spinner("載入氣象資料中..."):
    try:
        weather_records = fetch_weather_data(CWA_API_KEY)
    except Exception as err:
        st.error("無法取得資料。")
        st.warning(str(err))
        st.stop()

# ==========================================
# 介面佈局 (55% 地圖 : 45% 儀表板)
# ==========================================
col_map, col_dash = st.columns([5.5, 4.5], gap="large")

with col_map:
    # 建立乾淨底圖的 Folium Map (CartoDB positron)
    m = folium.Map(
        location=[23.8, 120.95],
        zoom_start=7.5,
        tiles="cartodbpositron",
        zoom_control=False,
        scrollWheelZoom=False
    )
    
    # 加上 22 縣市的簡約圓點與 Marker
    for county, coords in TAIWAN_COUNTIES.items():
        is_selected = (county == st.session_state.selected_county)
        
        # 外圍光暈/背景圓點
        folium.CircleMarker(
            location=coords,
            radius=9 if is_selected else 5,
            color="#2C2C2C" if is_selected else "#A0A0A0",
            fill=True,
            fill_color="#2C2C2C" if is_selected else "#FFFFFF",
            fill_opacity=1 if is_selected else 0.6,
            weight=2
        ).add_to(m)
        
        # 隱形點擊熱區，帶有 popup 方便擷取點擊事件
        folium.Marker(
            location=coords,
            popup=county,
            tooltip=county,
            icon=folium.DivIcon(html=f"<div style='width:30px; height:30px; margin-left:-15px; margin-top:-15px; cursor:pointer;'></div>")
        ).add_to(m)

    # 渲染地圖並捕獲事件
    map_data = st_folium(
        m,
        use_container_width=True,
        height=750,
        key="taiwan_map"
    )
    
    # 地圖點擊切換邏輯
    clicked = map_data.get("last_object_clicked")
    if clicked:
        clicked_lat = clicked.get("lat")
        clicked_lng = clicked.get("lng")
        
        closest_county = None
        min_dist = float("inf")
        for county, coords in TAIWAN_COUNTIES.items():
            dist = (coords[0] - clicked_lat) ** 2 + (coords[1] - clicked_lng) ** 2
            if dist < min_dist:
                min_dist = dist
                closest_county = county
        
        # 若距離極小則判定為點擊該縣市
        if min_dist < 0.05 and closest_county != st.session_state.selected_county:
            st.session_state.selected_county = closest_county
            st.rerun()


with col_dash:
    selected_county = st.session_state.selected_county
    en_name = COUNTY_EN.get(selected_county, "Taiwan")
    
    # 頂部：縣市美學標題
    st.markdown(f"""
        <div class="county-header">
            <h2>{selected_county}</h2>
            <p>{en_name}</p>
        </div>
    """, unsafe_allow_html=True)
    
    # 篩選資料
    county_data = [r for r in weather_records if r["縣市"] == selected_county]
    
    if county_data:
        # 下段：直立滾動的高級感卡片群
        cards_html = "<div class='forecast-list'>"
        for row in county_data:
            time_label = row['時間標籤']
            temp_range = f"{row['最低溫']}° - {row['最高溫']}°"
            wx = row['天氣現象']
            desc = get_poetic_desc(wx)
            
            cards_html += f"""
            <div class="weather-card">
                <div class="card-left">
                    <span class="card-time">{time_label}</span>
                    <span class="card-wx">{wx}</span>
                    <span class="card-desc">{desc}</span>
                </div>
                <div class="card-right">
                    <span class="card-temp">{temp_range}</span>
                </div>
            </div>
            """
        cards_html += "</div>"
        
        st.markdown(cards_html, unsafe_allow_html=True)
    else:
        st.warning("查無該縣市的天氣資料。")
