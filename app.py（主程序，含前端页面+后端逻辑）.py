from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import requests
import os
from datetime import datetime, timedelta

app = FastAPI()

AMAP_KEY = os.getenv("AMAP_KEY", "")

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>出行方案对比</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#f0f2f5;color:#1a1a1a;padding:16px}
.container{max-width:560px;margin:0 auto}
h1{font-size:22px;text-align:center;margin:20px 0 4px}
.subtitle{text-align:center;color:#666;font-size:14px;margin-bottom:24px}
.card{background:#fff;border-radius:12px;padding:20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.form-group{margin-bottom:14px}
label{display:block;font-size:14px;font-weight:600;margin-bottom:6px;color:#333}
input{width:100%;padding:12px;border:1px solid #d9d9d9;border-radius:8px;font-size:16px;outline:none}
input:focus{border-color:#2563eb}
.btn{width:100%;padding:14px;background:#2563eb;color:#fff;border:none;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer}
.btn:active{background:#1d4ed8}
.btn:disabled{background:#93c5fd}
.distance-bar{text-align:center;font-size:14px;color:#666;margin-bottom:16px}
.option{border:1px solid #e5e7eb;border-radius:10px;padding:16px;margin-bottom:12px}
.option.best-time{border-color:#2563eb;background:#eff6ff}
.option.best-cost{border-color:#16a34a;background:#f0fdf4}
.option-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.option-name{font-size:17px;font-weight:700}
.tags{display:flex;gap:6px}
.tag{font-size:11px;padding:2px 8px;border-radius:10px;font-weight:600}
.tag-time{background:#2563eb;color:#fff}
.tag-cost{background:#16a34a;color:#fff}
.option-row{display:flex;justify-content:space-between;font-size:14px;margin-bottom:4px}
.option-row .label{color:#666}
.option-row .value{font-weight:600}
.detail{font-size:12px;color:#888;margin-top:8px;line-height:1.5}
.recommend{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:#fff;border-radius:12px;padding:20px;margin-bottom:16px}
.recommend h3{font-size:15px;margin-bottom:12px;opacity:.9}
.rec-item{font-size:15px;margin-bottom:8px}
.rec-item strong{font-size:18px}
.disclaimer{font-size:12px;color:#999;text-align:center;margin-top:12px;line-height:1.6}
.loading{text-align:center;padding:30px;color:#666}
.error{color:#dc2626;text-align:center;padding:20px}
</style>
</head>
<body>
<div class="container">
  <h1>出行方案对比</h1>
  <p class="subtitle">自驾 / 高铁 / 飞机 一键对比时间与成本</p>
  <div class="card">
    <div class="form-group"><label>出发地</label><input type="text" id="start" placeholder="例如：温州" value="温州"></div>
    <div class="form-group"><label>目的地</label><input type="text" id="end" placeholder="例如：成都"></div>
    <div class="form-group"><label>酒店差标（元/晚）</label><input type="number" id="hotel" value="300"></div>
    <button class="btn" id="submitBtn" onclick="generate()">生成最优方案</button>
  </div>
  <div id="resultArea"></div>
</div>
<script>
async function generate(){
  const start=document.getElementById('start').value.trim();
  const end=document.getElementById('end').value.trim();
  const hotel=document.getElementById('hotel').value;
  const btn=document.getElementById('submitBtn');
  const area=document.getElementById('resultArea');
  if(!start||!end){alert('请填写出发地和目的地');return;}
  btn.disabled=true;btn.textContent='正在计算...';
  area.innerHTML='<div class="card loading">正在获取路线数据并计算，请稍候...</div>';
  try{
    const res=await fetch('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({start,end,hotel_budget:hotel})});
    const data=await res.json();
    if(data.error){area.innerHTML='<div class="card error">'+data.error+'</div>';return;}
    renderResult(data);
  }catch(e){area.innerHTML='<div class="card error">网络错误，请重试</div>';}
  finally{btn.disabled=false;btn.textContent='生成最优方案';}
}
function renderResult(data){
  const area=document.getElementById('resultArea');
  const fo=data.options.find(o=>o.name===data.fastest);
  const co=data.options.find(o=>o.name===data.cheapest);
  let html='<div class="recommend"><h3>推荐方案</h3>';
  html+='<div class="rec-item">时间最短：<strong>'+data.fastest+'</strong>（'+fo.time+'小时，¥'+fo.cost+'）</div>';
  html+='<div class="rec-item">成本最低：<strong>'+data.cheapest+'</strong>（'+co.time+'小时，¥'+co.cost+'）</div></div>';
  html+='<div class="card"><div class="distance-bar">'+data.start+' → '+data.end+' 约 '+data.distance+' 公里</div>';
  data.options.forEach(o=>{
    const isTime=o.name===data.fastest,isCost=o.name===data.cheapest;
    let cls='option';if(isTime)cls+=' best-time';if(isCost)cls+=' best-cost';
    html+='<div class="'+cls+'"><div class="option-header"><span class="option-name">'+o.name+'</span><div class="tags">';
    if(isTime)html+='<span class="tag tag-time">最快</span>';
    if(isCost)html+='<span class="tag tag-cost">最省</span>';
    html+='</div></div>';
    html+='<div class="option-row"><span class="label">总耗时</span><span class="value">'+o.time+' 小时</span></div>';
    html+='<div class="option-row"><span class="label">总费用</span><span class="value">¥'+o.cost+'</span></div>';
    html+='<div class="option-row"><span class="label">预计到达</span><span class="value">'+o.arrive+'</span></div>';
    if(o.hotel)html+='<div class="option-row"><span class="label">住宿</span><span class="value">需1晚（¥'+data.hotel_budget+'）</span></div>';
    html+='<div class="detail">'+o.detail+'</div></div>';
  });
  html+='</div><div class="disclaimer">高铁/飞机票价及耗时为估算值，仅供参考。自驾数据来自高德地图。</div>';
  area.innerHTML=html;
}
</script>
</body>
</html>"""


def geocode(city):
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": AMAP_KEY, "address": city}
    resp = requests.get(url, params=params, timeout=10)
    data = resp.json()
    if data.get("geocodes") and len(data["geocodes"]) > 0:
        return data["geocodes"][0]["location"]
    raise Exception(f"找不到城市：{city}")


def get_driving(origin, destination):
    url = "https://restapi.amap.com/v5/direction/driving"
    params = {
        "key": AMAP_KEY,
        "origin": origin,
        "destination": destination,
        "show_fields": "toll_cost",
    }
    resp = requests.get(url, params=params, timeout=15)
    data = resp.json()
    if data.get("paths") and len(data["paths"]) > 0:
        p = data["paths"][0]
        return {
            "distance_km": float(p["distance"]) / 1000,
            "duration_h": float(p["duration"]) / 3600,
            "toll": float(p.get("toll_cost", 0) or 0),
        }
    raise Exception("路线获取失败，请检查城市名称")


@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_PAGE


@app.post("/api/plan")
async def plan(request: Request):
    body = await request.json()
    start = (body.get("start") or "").strip()
    end = (body.get("end") or "").strip()
    hotel = int(body.get("hotel_budget") or 300)

    if not AMAP_KEY:
        return {"error": "未配置高德API Key(AMAP_KEY)，请在环境变量中设置"}
    if not start or not end:
        return {"error": "请填写出发地和目的地"}

    try:
        o = geocode(start)
        d = geocode(end)
        drv = get_driving(o, d)
    except Exception as e:
        return {"error": str(e)}

    dist = drv["distance_km"]

    # 自驾：油费0.6元/km + 过路费
    fuel = dist * 0.6
    drive_cost = drv["toll"] + fuel
    drive_time = drv["duration_h"]

    # 高铁二等座：票价0.40元/km，耗时=里程/250+1.5h（候车+市内交通）
    rail_fare = dist * 0.40
    rail_cost = rail_fare
    rail_time = dist / 250 + 1.5

    # 经济舱：票价0.70元/km + 机建燃油100元，耗时=里程/750+3h（值机安检+交通）
    air_fare = dist * 0.70
    air_cost = air_fare + 100
    air_time = dist / 750 + 3

    # 住宿判断：8:00出发，22:00后到达需加1晚酒店
    base = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    cutoff = base.replace(hour=22, minute=0, second=0, microsecond=0)

    def check_hotel(hours):
        arrive = base + timedelta(hours=hours)
        return arrive > cutoff, arrive

    d_hotel, d_arr = check_hotel(drive_time)
    r_hotel, r_arr = check_hotel(rail_time)
    a_hotel, a_arr = check_hotel(air_time)

    if d_hotel:
        drive_cost += hotel
    if r_hotel:
        rail_cost += hotel
    if a_hotel:
        air_cost += hotel

    def arrive_str(arr):
        days = (arr.date() - base.date()).days
        s = arr.strftime("%H:%M")
        if days > 0:
            s += f"(+{days}天)"
        return s

    options = [
        {
            "name": "自驾",
            "time": round(drive_time, 1),
            "cost": round(drive_cost),
            "arrive": arrive_str(d_arr),
            "hotel": d_hotel,
            "detail": f"里程{round(dist)}km，油费约¥{round(fuel)}，过路费¥{round(drv['toll'])}",
        },
        {
            "name": "高铁二等座",
            "time": round(rail_time, 1),
            "cost": round(rail_cost),
            "arrive": arrive_str(r_arr),
            "hotel": r_hotel,
            "detail": f"二等座约¥{round(rail_fare)}，含候车及市内交通约1.5小时",
        },
        {
            "name": "经济舱飞机",
            "time": round(air_time, 1),
            "cost": round(air_cost),
            "arrive": arrive_str(a_arr),
            "hotel": a_hotel,
            "detail": f"票价约¥{round(air_fare)}+机建燃油¥100，含值机安检及交通约3小时",
        },
    ]

    fastest = min(options, key=lambda x: x["time"])["name"]
    cheapest = min(options, key=lambda x: x["cost"])["name"]

    return {
        "start": start,
        "end": end,
        "distance": round(dist),
        "hotel_budget": hotel,
        "options": options,
        "fastest": fastest,
        "cheapest": cheapest,
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
