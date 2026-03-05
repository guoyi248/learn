#!/usr/bin/env python3
"""
乐视视频下载脚本
使用Selenium获取动态加载的视频地址
"""

import os
import re
import time
import requests
from urllib.parse import urlparse

# ============== 配置区域 ==============格式转换：ffmpeg -i original_video.mp4 -c:v libx264 -profile:v baseline -level 3.0 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart converted_video.mp4
# 乐视视频页面URL
TARGET_URL = "https://www.le.com/ptv/vplay/28834428.html"

# 视频保存目录
OUTPUT_DIR = "F:\\shuaji\\shipin\\001"

# Chrome驱动路径（留空则自动查找）
CHROME_DRIVER_PATH = ""


# =====================================


def install_dependencies():
    """检查并提示安装依赖"""
    print("检查依赖...")

    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        print("✓ selenium 已安装")
    except ImportError:
        print("✗ 缺少 selenium，请运行: pip install selenium")
        return False

    try:
        from webdriver_manager.chrome import ChromeDriverManager
        print("✓ webdriver-manager 已安装")
    except ImportError:
        print("✗ 缺少 webdriver-manager，请运行: pip install webdriver-manager")
        return False

    return True


def get_video_urls_with_selenium(page_url):
    """使用Selenium获取视频URL"""
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager

    print(f"\n正在启动浏览器...")

    # 配置Chrome选项
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # 无头模式
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--mute-audio')  # 静音
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_argument(
        'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

    # 自动下载并使用ChromeDriver
    try:
        if CHROME_DRIVER_PATH:
            service = Service(CHROME_DRIVER_PATH)
        else:
            service = Service(ChromeDriverManager().install())

        driver = webdriver.Chrome(service=service, options=chrome_options)
    except Exception as e:
        print(f"[错误] 无法启动Chrome浏览器: {e}")
        print("\n请确保已安装Chrome浏览器")
        return []

    video_urls = []

    try:
        print(f"正在加载页面: {page_url}")
        driver.get(page_url)

        # 等待页面加载
        time.sleep(5)

        # 尝试点击播放按钮（如果存在）
        try:
            play_btn = driver.find_element(By.CSS_SELECTOR, '.play-btn, .j-play, [class*="play"]')
            play_btn.click()
            print("点击了播放按钮")
            time.sleep(3)
        except:
            pass

        # 获取页面源码
        page_source = driver.page_source

        # 获取网络请求中的视频URL（通过执行JavaScript）
        try:
            # 获取所有video元素
            videos = driver.find_elements(By.TAG_NAME, 'video')
            for video in videos:
                src = video.get_attribute('src')
                if src and src.startswith('http'):
                    video_urls.append(src)
                    print(f"找到video标签: {src[:80]}...")
        except:
            pass

        # 从页面源码中提取视频URL
        patterns = [
            r'"url"\s*:\s*"(https?://[^"]+\.m3u8[^"]*)"',
            r'"url"\s*:\s*"(https?://[^"]+\.mp4[^"]*)"',
            r'"playurl"\s*:\s*"(https?://[^"]+)"',
            r'"stream_url"\s*:\s*"(https?://[^"]+)"',
            r'"video_url"\s*:\s*"(https?://[^"]+)"',
            r'(https?://[^\s<>"\']+\.m3u8[^\s<>"\']*)',
            r'(https?://[^\s<>"\']+letv[^\s<>"\']*\.mp4[^\s<>"\']*)',
            r'(https?://[^\s<>"\']+\.flv[^\s<>"\']*)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, page_source, re.IGNORECASE)
            for match in matches:
                # 清理URL
                url = match.replace('\\/', '/').replace('\\u0026', '&')
                if url.startswith('http') and url not in video_urls:
                    video_urls.append(url)
                    print(f"正则匹配到: {url[:80]}...")

        # 尝试获取网络日志中的视频请求
        try:
            # 执行JavaScript获取performance entries
            entries = driver.execute_script("""
                return performance.getEntriesByType('resource')
                    .filter(e => e.name.includes('.mp4') || e.name.includes('.m3u8') || e.name.includes('.flv'))
                    .map(e => e.name);
            """)
            for url in entries:
                if url not in video_urls:
                    video_urls.append(url)
                    print(f"网络请求中发现: {url[:80]}...")
        except:
            pass

    except Exception as e:
        print(f"[错误] 页面分析出错: {e}")
    finally:
        driver.quit()
        print("浏览器已关闭")

    # 去重
    video_urls = list(set(video_urls))
    return video_urls


def download_with_ffmpeg(m3u8_url, output_path):
    """使用ffmpeg下载m3u8视频"""
    import subprocess

    print(f"\n[下载] 使用ffmpeg下载m3u8流...")
    print(f"[URL] {m3u8_url[:80]}...")
    print(f"[保存] {output_path}")

    cmd = [
        'ffmpeg',
        '-i', m3u8_url,
        '-c', 'copy',
        '-bsf:a', 'aac_adtstoasc',
        '-y',  # 覆盖已存在的文件
        output_path
    ]

    try:
        process = subprocess.run(cmd, capture_output=True, text=True)
        if process.returncode == 0:
            print(f"[完成] 下载成功: {output_path}")
            return True
        else:
            print(f"[错误] ffmpeg错误: {process.stderr[:200]}")
            return False
    except FileNotFoundError:
        print("[错误] 未找到ffmpeg，请先安装ffmpeg")
        print("下载地址: https://ffmpeg.org/download.html")
        print("或使用命令: winget install ffmpeg")
        return False


def download_video(video_url, output_dir, index=0):
    """下载视频"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 生成文件名
    if '.m3u8' in video_url:
        filename = f"video_{index + 1}.mp4"
        filepath = os.path.join(output_dir, filename)
        return download_with_ffmpeg(video_url, filepath)
    else:
        # 直接下载mp4/flv
        parsed = urlparse(video_url)
        filename = os.path.basename(parsed.path)
        if not filename or '.' not in filename:
            filename = f"video_{index + 1}.mp4"

        # 清理文件名
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filepath = os.path.join(output_dir, filename)

        if os.path.exists(filepath):
            print(f"[跳过] 文件已存在: {filename}")
            return True

        print(f"\n[下载] {video_url[:80]}...")
        print(f"[保存] {filepath}")

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': TARGET_URL
            }
            response = requests.get(video_url, stream=True, timeout=120, headers=headers)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            size_mb = downloaded / (1024 * 1024)
                            print(f"\r[进度] {progress:.1f}% ({size_mb:.1f}MB)", end='', flush=True)

            print(f"\n[完成] {filename}")
            return True

        except Exception as e:
            print(f"\n[错误] 下载失败: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return False


def main():
    print("=" * 55)
    print("       乐视视频下载工具")
    print("=" * 55)
    print(f"目标: {TARGET_URL}")
    print(f"保存: {os.path.abspath(OUTPUT_DIR)}")
    print("=" * 55)

    # 检查依赖
    if not install_dependencies():
        print("\n请先安装缺少的依赖后重试")
        return

    # 获取视频URL
    video_urls = get_video_urls_with_selenium(TARGET_URL)

    if not video_urls:
        print("\n" + "=" * 55)
        print("[结果] 未能获取视频地址")
        print("\n可能的解决方案：")
        print("  1. 该视频可能需要VIP会员")
        print("  2. 尝试使用 yt-dlp 工具:")
        print(f"     yt-dlp {TARGET_URL}")
        print("  3. 安装yt-dlp: pip install yt-dlp")
        print("=" * 55)
        return

    print("\n" + "=" * 55)
    print(f"找到 {len(video_urls)} 个视频链接:")
    for i, url in enumerate(video_urls, 1):
        print(f"  {i}. {url[:70]}...")
    print("=" * 55)

    # 选择最佳质量的视频下载
    # 优先下载m3u8，其次mp4
    m3u8_urls = [u for u in video_urls if '.m3u8' in u]
    mp4_urls = [u for u in video_urls if '.mp4' in u]

    if m3u8_urls:
        print("\n选择m3u8流进行下载...")
        download_video(m3u8_urls[0], OUTPUT_DIR, 0)
    elif mp4_urls:
        print("\n选择mp4文件进行下载...")
        download_video(mp4_urls[0], OUTPUT_DIR, 0)
    else:
        print("\n尝试下载第一个视频...")
        download_video(video_urls[0], OUTPUT_DIR, 0)

    print("\n" + "=" * 55)
    print("下载任务完成!")
    print("=" * 55)


if __name__ == '__main__':
    main()