import requests


def get_weather(city: str) -> str:
    """查询城市的实时天气信息"""
    url = f"https://wttr.in/{city}?format=j1"
    print(f"   🌐 调用天气API: {city}")

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        # 提取当前天气
        current = data["current_condition"][0]
        weather_desc = current["weatherDesc"][0]["value"]
        temp_c = current["temp_C"]

        result = f"{city}当前天气: {weather_desc}，气温 {temp_c}°C"
        print(f"   ✓ 查询成功")
        return result

    except requests.exceptions.RequestException as e:
        return f"错误: 查询天气时遇到网络问题 - {e}"
    except (KeyError, IndexError) as e:
        return f"错误: 解析天气数据失败，可能是城市名称无效 - {e}"
