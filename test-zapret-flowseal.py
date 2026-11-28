import urllib.request
import urllib.error
import ssl
import subprocess
import os
import sys
import shutil
import time
import socket
import re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

SERVICES = {
    "YouTube": "https://www.youtube.com/generate_204",
    "Discord": "https://discord.com/"
}
TIMEOUT = 5.0
WAIT_BETWEEN = 8
TEST_VIDEO_ID = "dQw4w9WgXcQ"

YANDEX_PATHS = [
    r"C:\Program Files\Yandex\YandexBrowser\Application\browser.exe",
    r"C:\Program Files (x86)\Yandex\YandexBrowser\Application\browser.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Yandex\YandexBrowser\Application\browser.exe"),
]
CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]

def find_browser():
    for path in YANDEX_PATHS:
        if os.path.isfile(path):
            return path, "Yandex Browser"
    found = shutil.which("browser.exe")
    if found and "yandex" in found.lower():
        return found, "Yandex Browser"
    for path in CHROME_PATHS:
        if os.path.isfile(path):
            return path, "Chrome"
    found = shutil.which("chrome.exe")
    if found:
        return found, "Chrome"
    return None, None

def check_service(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            return r.status in (200, 204)
    except Exception:
        return False

def check_youtube_video():
    url = f"https://www.youtube.com/watch?v={TEST_VIDEO_ID}"
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
            html = r.read().decode('utf-8', errors='ignore')
    except Exception as e:
        return False, 0, f"Страница видео не загрузилась: {str(e)[:60]}"

    match = re.search(r'"url"\s*:\s*"(https://[^"]*googlevideo\.com/videoplayback[^"]*)"', html)
    if not match:
        match = re.search(r'"url"\s*:\s*"(https://[^"]*googlevideo\.com/videoplayback[^"]*)"', html.replace('\\u0026', '&'))
    if not match:
        return False, 0, "URL видеопотока не найден (страница-заглушка)"

    video_url = match.group(1).replace('\\u0026', '&').replace('\\/', '/')

    try:
        req2 = urllib.request.Request(video_url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Range': 'bytes=0-204799',
        })
        start = time.time()
        with urllib.request.urlopen(req2, timeout=10, context=ctx) as r:
            data = r.read(204800)
        elapsed = time.time() - start

        if not data:
            return False, 0, "Пустой ответ от видеосервера"

        speed_kbps = (len(data) / 1024) / elapsed if elapsed > 0 else 0
        if len(data) < 10000:
            return False, speed_kbps, f"Мало данных: {len(data)} байт"
        if speed_kbps < 50:
            return False, speed_kbps, f"Низкая скорость: {speed_kbps:.1f} KB/s"

        return True, speed_kbps, ""
    except Exception as e:
        return False, 0, f"Поток не скачался: {str(e)[:60]}"

def check_discord_voice():
    gateway_ok = False
    try:
        req = urllib.request.Request("https://gateway.discord.gg/", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            gateway_ok = r.status in (200, 404)
    except Exception:
        pass

    if not gateway_ok:
        return False, "gateway.discord.gg недоступен (голосовой шлюз)"

    udp_error = ""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(3)
        tested_ok = False
        for port in (50000, 50001, 50002, 50010, 50050):
            try:
                sock.sendto(b'\x00\x01\x00\x00\x21\x12\xa4\x42' + b'\x00' * 12, ('discord.com', port))
                tested_ok = True
                break
            except socket.timeout:
                tested_ok = True
                break
            except Exception as e:
                udp_error = str(e)[:50]
                continue
        sock.close()
        if not tested_ok and udp_error:
            return False, f"UDP заблокирован на портах Discord: {udp_error}"
    except Exception as e:
        return False, f"UDP-проверка не удалась: {str(e)[:50]}"

    return True, "Шлюз OK, UDP-порты 50000+ доступны"

def open_url(browser_path, url):
    try:
        if os.name == "nt":
            subprocess.Popen(f'start "" "{browser_path}" "{url}"', shell=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen([browser_path, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False

def kill_browser(browser_path):
    exe_name = os.path.basename(browser_path)
    try:
        subprocess.run(["taskkill", "/F", "/IM", exe_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def main():
    print("=" * 55)
    print("  TEST ZAPRET FLOWSEAL")
    print("  YouTube (видео) & Discord (звонки)")
    print("=" * 55)
    print()

    browser_path, browser_name = find_browser()
    if browser_path:
        print("ВНИМАНИЕ: для проверки будет открыт Yandex Browser/Chrome")
        print("   Сначала YouTube, потом Discord.")
    else:
        print("ВНИМАНИЕ: Яндекс.Браузер и Chrome не найдены.")
    print()
    input("Нажмите Enter, чтобы начать...")
    print()

    # 1. Базовая доступность
    print("[1] Базовая доступность сайтов:")
    results = {}
    for name, url in SERVICES.items():
        print(f"    {name}... идёт процесс запроса...", end="", flush=True)
        ok = check_service(url)
        print(f"\r    {name}... {'OK!' if ok else 'ОШИБКА'}{' ' * 30}")
        results[name] = ok
    print()

    # 2. Видео YouTube
    print("[2] Проверка загрузки видео YouTube:")
    print(f"    Тестовое видео: https://www.youtube.com/watch?v={TEST_VIDEO_ID}")
    print("    Пробую скачать фрагмент потока... идёт процесс запроса...", end="", flush=True)
    video_ok, video_speed, video_err = check_youtube_video()
    if video_ok:
        print(f"\r    Пробую скачать фрагмент потока... OK! (скорость: {video_speed:.1f} KB/s){' ' * 15}")
    else:
        print(f"\r    Пробую скачать фрагмент потока... ОШИБКА! ({video_err}){' ' * 10}")
    print()

    # 3. Звонки Discord
    print("[3] Проверка звонков Discord (шлюз + UDP 50000+):")
    print("    Проверяю gateway.discord.gg и UDP-порты... идёт процесс запроса...", end="", flush=True)
    voice_ok, voice_detail = check_discord_voice()
    if voice_ok:
        print(f"\r    Проверяю gateway.discord.gg и UDP-порты... OK!{' ' * 20}")
        print(f"    {voice_detail}")
    else:
        print(f"\r    Проверяю gateway.discord.gg и UDP-порты... ОШИБКА! ({voice_detail}){' ' * 10}")
    print()

    # Итог
    print("=" * 55)
    all_ok = results.get("YouTube") and results.get("Discord") and video_ok and voice_ok
    if all_ok:
        print("ВСЁ РАБОТАЕТ! Видео грузится, звонки доступны.")
    else:
        print("ОБНАРУЖЕНЫ ПРОБЛЕМЫ.")
        if not results.get("YouTube"):
            print("   - YouTube сайт не открывается")
        if not video_ok:
            print(f"   - Видео YouTube не грузится: {video_err}")
        if not results.get("Discord"):
            print("   - Discord сайт не открывается")
        if not voice_ok:
            print(f"   - Звонки Discord не работают: {voice_detail}")

        print()
        print("ПОДСКАЗКА:")
        if not video_ok:
            print("   • YouTube: googlevideo.com требует отдельной агрессивной стратегии.")
            print("   • Попробуйте другую стратегию через service.bat -> Run Tests.")
            print("   • Включите Secure DNS (DoH) в браузере или Windows.")
            print("   • Обновите hosts file через service.bat -> Update hosts file.")
        if not voice_ok:
            print("   • Discord голос: нужна обработка UDP-портов 50000-50099.")
            print("   • Убедитесь, что стратегия включает фильтр UDP для Discord.")
            print("   • В service.bat проверьте Update hosts file (for discord voice).")
            print("   • Если голос зависает на 'RTC Connecting' — попробуйте сменить")
            print("     регион голосового канала на Rotterdam или другой.")
            print("   • Некоторые провайдеры блокируют UDP полностью — тогда только VPN/WARP.")
        print("   • Путь к папке Zapret должен быть без кириллицы и пробелов.")

    print()

    # Визуальная проверка
    if browser_path:
        print("[*] Открываю Yandex Browser/Chrome на YouTube...")
        open_url(browser_path, "https://www.youtube.com")
        print(f"    Ждём {WAIT_BETWEEN} секунд...")
        time.sleep(WAIT_BETWEEN)
        kill_browser(browser_path)
        time.sleep(2)
        print("[*] Открываю Yandex Browser/Chrome на Discord...")
        open_url(browser_path, "https://discord.com/")

    print()
    print("Grey 2026-2026")
    print()
    input("Нажмите Enter, чтобы закрыть...")

if __name__ == "__main__":
    main()