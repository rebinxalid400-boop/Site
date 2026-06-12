import random
import time
import os
from flask import Flask, jsonify
import requests

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False

# 🌐 Telegram Bot Credentials
TELEGRAM_BOT_TOKEN = "8872078866:AAG0o_lCm1UfH3VGwqrM09ZiKPmKfIZUyEs"
TELEGRAM_CHAT_ID = "1150866732"

def fetch_proxies_from_scrape():
    """Fetches SOCKS5 proxies directly from ProxyScrape API without restrictions"""
    url = "https://api.proxyscrape.com/v4/free-proxy-list?proxy_format=ipport&format=json&protocol=socks5&timeout=3000"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            proxies = [p['proxy'] for p in data.get('proxies', [])]
            return proxies
    except Exception as e:
        print(f"ProxyScrape Fetch Error: {e}")
    return []

def check_proxy_speed(proxy_ip_port):
    """Checks the proxy status against Google and measures speed"""
    proxy_url = f"socks5://{proxy_ip_port}"
    proxies = {"http": proxy_url, "https": proxy_url}
    start_time = time.time()
    try:
        response = requests.get("https://www.google.com", proxies=proxies, timeout=3.0)
        if response.status_code == 200:
            return round(time.time() - start_time, 2)
    except:
        return None
    return None

def send_to_telegram(message):
    """Sends the verified live proxy to Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message})
    except Exception as e:
        print(f"Telegram Error: {e}")

@app.route('/')
def home():
    return jsonify({
        "status": "online",
        "message": "Render Proxy Scraper is fully functional! Go to /generate endpoint."
    })

@app.route('/generate')
def generate_proxy():
    proxy_list = fetch_proxies_from_scrape()
    
    if not proxy_list:
        return jsonify({
            "status": "Error",
            "message": "Could not fetch proxies from ProxyScrape."
        }), 500

    random.shuffle(proxy_list)

    # Test up to 15 proxies to find a live one
    for proxy in proxy_list[:15]:
        speed = check_proxy_speed(proxy)
        if speed is not None:
            ip, port = proxy.split(':')
            success_msg = f"✅ Live Proxy Found!\n\n🔗 Type: SOCKS5\n🌐 IP: {ip}\n🔌 Port: {port}\n🔀 Full: socks5://{proxy}\n⚡ Speed: {speed}s"
            send_to_telegram(success_msg)
            
            return jsonify({
                "status": "Alive",
                "ip": ip,
                "port": port,
                "full_proxy": f"socks5://{proxy}",
                "speed": f"{speed}s",
                "telegram_status": "Sent"
            })

    # Fallback to a raw proxy if testing takes too long
    raw_proxy = random.choice(proxy_list)
    rand_ip, rand_port = raw_proxy.split(':')
    return jsonify({
        "status": "Unverified",
        "ip": rand_ip,
        "port": rand_port,
        "full_proxy": f"socks5://{raw_proxy}",
        "message": "All tested proxies were slow. Try refreshing the page."
    })

if __name__ == '__main__':
    # Render requires binding to 0.0.0.0 and reading the PORT environment variable
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
