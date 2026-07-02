# L'Air de Taiwan | 氣象與風場探索 🌬️

👉 **[點此觀看 Live Demo (即時互動版)](https://Frank40281-stack.github.io/hw10-Weekly-weather-forecast/)**
L'Air de Taiwan 是一個結合「台灣中央氣象署 (CWA) 開放資料」與「全球 Windy 風場動態圖」的精美天氣儀表板。它打破了傳統天氣網站生硬的介面，以日系雜誌排版的視覺美學，為使用者提供一週天氣預報與直覺的空間資訊互動。

## ✨ 核心特色

- **純前端無縫連動 (HTML/CSS/JS)**: 毋須任何後端伺服器，直接透過瀏覽器原生的 Fetch API 串接氣象署 JSON 格式資料。
- **Windy 動態風場整合**: 完美無邊框嵌入 Windy iframe，並支援連動座標。當您切換不同縣市時，地圖會自動平滑移動並定位到該縣市中心。
- **優美圖表與視覺化**: 
  - 捨棄繁雜的網格線，採用 `Chart.js` 繪製柔和的氣溫漫步曲線圖。
  - 設計獨家「天氣文青風短語」卡片，隨機生成符合天氣情境的詩意描述。
- **響應式佈局**: 左側寬版呈現動態地圖，右側提供優雅的橫向與直向滾動列表，整體色調採用溫暖的米白與莫蘭迪色系 (霧藍、暮粉)。

## 🚀 專案結構

- `index.html`: 主力純前端版本，包含所有的 HTML、CSS 樣式以及 JS 互動邏輯，為使用者直接瀏覽的入口。
- `app.py`: 基於 Streamlit 與 `streamlit-folium` 的 Python 版本儀表板，提供地圖點擊互動功能。
- `weather_forecast.py`: 命令列 (CLI) 版本，負責將氣象資料下載為 CSV 並轉存為 SQLite 資料庫 (`weather.db`)。
- `.gitignore`: 用來忽略您的私鑰與快取檔案，以確保安全。

## 🛠️ 如何執行

### 1. 純網頁版本 (推薦)
最快的體驗方式，完全免安裝！
1. Clone 或是下載這個專案。
2. 點擊開啟 `index.html`，即可在瀏覽器 (Chrome, Edge, Safari) 中欣賞互動式的氣象儀表板。

### 2. Streamlit 互動地圖版本 (Python)
如果您想體驗具有 Folium 地圖點擊互動的 Python 版本：
1. 確認已經安裝 Python (>=3.8)。
2. 安裝必要的依賴套件：
   ```bash
   pip install streamlit pandas requests folium streamlit-folium altair
   ```
3. 在根目錄建立 `.env` 檔案並填入您的 API Key：
   ```env
   CWA_API_KEY=您的API金鑰
   ```
4. 執行應用程式：
   ```bash
   streamlit run app.py
   ```

## 📜 資料來源
- [交通部中央氣象署開放資料平臺 (CWA)](https://opendata.cwa.gov.tw/)
- [Windy.com API](https://www.windy.com/)

---
*Designed with Passion. Enjoy the breeze of Taiwan!*
