import os
import sys
import csv
import sqlite3
from datetime import datetime
import requests

# 嘗試載入同目錄下的 .env 檔案（自動載入環境變數）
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
# 參數化設計 (可依需求修改)
# ==========================================
# 優先自環境變數取得 API Key (變數名：CWA_API_KEY)，若無則從執行環境取得
API_KEY = os.environ.get("CWA_API_KEY")
TARGET_LOCATION = "臺中市"
DATA_ID = "F-C0032-005"  # 一般天氣預報-一週縣市天氣預報
CSV_FILENAME = "weather_forecast.csv"
DB_FILENAME = "weather.db"

def format_time_slot(start_str, end_str):
    """
    將 API 回傳的 startTime 與 endTime 格式化為易讀的日期與時段（例如：「2026-07-02 白天」）
    """
    try:
        # 移除非必要的時區標記（如 +08:00），以利統一格式解析
        t_str = start_str.split('+')[0]
        
        # 支援 ISO 8601 (T 分隔) 與標準空格分隔的日期時間格式
        if 'T' in t_str:
            start_dt = datetime.strptime(t_str, "%Y-%m-%dT%H:%M:%S")
        else:
            start_dt = datetime.strptime(t_str, "%Y-%m-%d %H:%M:%S")
            
        date_str = start_dt.strftime("%Y-%m-%d")
        
        # 依據起始小時判斷是白天還是晚上
        # 通常預報的 12 小時區間為：06:00:00~18:00:00 (白天) 與 18:00:00~隔日06:00:00 (晚上)
        hour = start_dt.hour
        if 6 <= hour < 18:
            period = "白天"
        else:
            period = "晚上"
            
        return f"{date_str} {period}"
    except Exception:
        # 若時間格式解析異常，則返回原始區間
        return f"{start_str} 至 {end_str}"

def get_all_locations_weather(api_key):
    """
    串接中央氣象署一週天氣預報 API，並解析取得所有縣市的預報資料
    """
    # 針對 F-C0032-005 這類一週預報，開放資料平臺主要透過檔案形式 (fileapi) 提供服務
    url = f"https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/{DATA_ID}"
    
    # 設定 GET 請求參數
    params = {
        "Authorization": api_key,
        "format": "JSON"
    }
    
    print("正在向中央氣象署請求一週天氣預報資料...")
    
    try:
        # 發送 GET 請求，設定逾時時間 (Timeout) 為 10 秒
        try:
            response = requests.get(url, params=params, timeout=10)
        except requests.exceptions.SSLError:
            # 針對特定 SSL 驗證問題進行容錯處理（例如部分環境下政府網站憑證缺失 Subject Key Identifier）
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            response = requests.get(url, params=params, timeout=10, verify=False)
            
        # 檢查 HTTP 狀態碼是否為 200，若非 200 會引發 HTTPError 異常
        response.raise_for_status()
        
        # 解析 JSON 資料
        data = response.json()
        
        # 取得 cwaopendata 節點
        cwaopendata = data.get("cwaopendata", {})
        dataset = cwaopendata.get("dataset", {})
        locations = dataset.get("location", [])
        
        all_records = []
        
        for loc in locations:
            location_name = loc.get("locationName")
            weather_elements = loc.get("weatherElement", [])
            
            # 整理各預報因子 (Wx, MaxT, MinT) 的時間資料
            # 以 (startTime, endTime) 作為 key，將三個因子對齊合併
            forecast_dict = {}
            
            for element in weather_elements:
                elem_name = element.get("elementName")
                # 我們只擷取三個核心欄位：Wx (天氣現象)、MaxT (最高溫度)、MinT (最低溫度)
                if elem_name not in ["Wx", "MaxT", "MinT"]:
                    continue
                    
                for time_block in element.get("time", []):
                    start = time_block.get("startTime")
                    end = time_block.get("endTime")
                    parameter = time_block.get("parameter", {})
                    # 取得參數的數值或名稱描述
                    value = parameter.get("parameterName", "N/A")
                    
                    key = (start, end)
                    if key not in forecast_dict:
                        forecast_dict[key] = {}
                    forecast_dict[key][elem_name] = value
                    
            # 將整理好的字典轉換成結構化串列並加入總表
            for (start, end), elements in sorted(forecast_dict.items()):
                formatted_time = format_time_slot(start, end)
                all_records.append({
                    "縣市": location_name,
                    "時間區間": formatted_time,
                    "天氣現象 (Wx)": elements.get("Wx", "N/A"),
                    "最低溫度 (MinT)": f"{elements.get('MinT', 'N/A')}°C" if "MinT" in elements else "N/A",
                    "最高溫度 (MaxT)": f"{elements.get('MaxT', 'N/A')}°C" if "MaxT" in elements else "N/A",
                    "開始時間": start,
                    "結束時間": end
                })
                
        return all_records

    except requests.exceptions.Timeout:
        print("錯誤：連線逾時！請檢查您的網路連線或 API 伺服器狀態。", file=sys.stderr)
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP 錯誤：{http_err}", file=sys.stderr)
        if response.status_code in [401, 403]:
            print("提示：請確認您的 API 授權碼 (API Key) 是否填寫正確或已過期。", file=sys.stderr)
    except requests.exceptions.RequestException as req_err:
        print(f"網路請求錯誤：{req_err}", file=sys.stderr)
    except ValueError as val_err:
        print(f"資料解析錯誤：{val_err}", file=sys.stderr)
    except Exception as e:
        print(f"未預期的錯誤：{e}", file=sys.stderr)
        
    return None

def save_to_csv(records, filename):
    """
    將解析後的預報資料儲存為 CSV 檔案
    """
    if not records:
        print("警告：沒有資料可以寫入 CSV 檔案。")
        return
    try:
        keys = records[0].keys()
        # 使用 utf-8-sig 編碼以防在 Windows Excel 中開啟時中文呈現亂碼
        with open(filename, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(records)
        print(f"成功儲存 CSV 檔案至：{filename}")
    except Exception as e:
        print(f"儲存 CSV 檔案時出錯：{e}", file=sys.stderr)

def save_to_sqlite(records, db_name):
    """
    將解析後的預報資料儲存至 SQLite 資料庫中的 weekly_forecast 表格
    """
    if not records:
        print("警告：沒有資料可以寫入 SQLite 資料庫。")
        return
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        
        # 建立資料表 (如果不存在的話)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weekly_forecast (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location TEXT,
                time_slot TEXT,
                wx TEXT,
                min_temp TEXT,
                max_temp TEXT,
                start_time TEXT,
                end_time TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 每次寫入前先清空資料表，確保資料庫中只保留最新抓取的一週預報
        cursor.execute("DELETE FROM weekly_forecast")
        
        # 準備插入資料
        insert_sql = """
            INSERT INTO weekly_forecast (location, time_slot, wx, min_temp, max_temp, start_time, end_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        data_to_insert = [
            (
                r["縣市"],
                r["時間區間"],
                r["天氣現象 (Wx)"],
                r["最低溫度 (MinT)"],
                r["最高溫度 (MaxT)"],
                r["開始時間"],
                r["結束時間"]
            )
            for r in records
        ]
        
        cursor.executemany(insert_sql, data_to_insert)
        conn.commit()
        
        print(f"成功儲存至 SQLite 資料庫：{db_name} (資料表: weekly_forecast，共寫入 {cursor.rowcount} 筆)")
        conn.close()
    except Exception as e:
        print(f"寫入 SQLite 資料庫時出錯：{e}", file=sys.stderr)

if __name__ == "__main__":
    # 若環境變數未設定 API Key，則在執行時動態輸入，確保安全不留痕跡
    api_key = API_KEY
    if not api_key:
        print("提示：未偵測到 CWA_API_KEY 環境變數。")
        api_key = input("請輸入您的中央氣象署 API 授權碼 (API Key): ").strip()
        if not api_key:
            print("錯誤：未提供 API 金鑰，程式終止。", file=sys.stderr)
            sys.exit(1)
            
    # 執行爬取與解析所有縣市資料
    all_weather_data = get_all_locations_weather(api_key)
    
    if all_weather_data:
        # 1. 儲存為 CSV
        save_to_csv(all_weather_data, CSV_FILENAME)
        
        # 2. 儲存至 SQLite 資料庫
        save_to_sqlite(all_weather_data, DB_FILENAME)
        
        # 3. 篩選出目標縣市並在終端機印出，作為易讀的視覺回饋
        target_data = [
            {
                "時間區間": r["時間區間"],
                "天氣現象 (Wx)": r["天氣現象 (Wx)"],
                "最低溫度 (MinT)": r["最低溫度 (MinT)"],
                "最高溫度 (MaxT)": r["最高溫度 (MaxT)"]
            }
            for r in all_weather_data if r["縣市"] == TARGET_LOCATION
        ]
        
        if target_data:
            print(f"\n===== {TARGET_LOCATION} 一週天氣預報 (終端機預覽) =====")
            try:
                import pandas as pd
                # 設定 pandas 顯示選項以利終端機排版對齊
                pd.set_option('display.max_columns', None)
                pd.set_option('display.width', 1000)
                pd.set_option('display.unicode.east_asian_width', True) # 解決中文字對齊問題
                
                df = pd.DataFrame(target_data)
                print(df.to_string(index=False))
                
            except ImportError:
                # 若無安裝 pandas，則使用 formatted string 進行排版輸出
                print(f"{'時間區間':<18} | {'天氣現象 (Wx)':<15} | {'最低溫':<6} | {'最高溫':<6}")
                print("-" * 65)
                for row in target_data:
                    time_slot = row["時間區間"]
                    wx = row["天氣現象 (Wx)"]
                    mint = row["最低溫度 (MinT)"]
                    maxt = row["最高溫度 (MaxT)"]
                    print(f"{time_slot:<18} | {wx:<15} | {mint:<6} | {maxt:<6}")
        else:
            print(f"\n找不到目標縣市 [{TARGET_LOCATION}] 的預報預覽。")
    else:
        print("\n無法取得天氣預報資料，請檢查上方錯誤訊息。")
