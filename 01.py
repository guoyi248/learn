#!/usr/bin/env python3
"""
网页视频爬取脚本
支持多种视频源的下载
"""

import os
import re
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

# ============== 配置区域 ==============
# 要爬取的网页URL（修改为你要爬取的页面）
TARGET_URL = "https://www.le.com/ptv/vplay/28834428.html"

# 视频保存目录
OUTPUT_DIR = "F:\\shuaji\\shipin\\001"

# 是否直接下载URL（True=直接下载视频链接，False=解析网页提取视频）
DIRECT_DOWNLOAD = False


# =====================================


class VideoDownloader:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': '',  # 会在请求时动态设置
        })

        # 创建输出目录
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"创建输出目录: {output_dir}")

    def extract_video_urls(self, page_url):
        """从网页中提取视频URL"""
        video_urls = []

        # 设置Referer
        self.session.headers['Referer'] = page_url

        try:
            response = self.session.get(page_url, timeout=30)
            response.raise_for_status()
            response.encoding = response.apparent_encoding  # 自动检测编码
            html_content = response.text
            soup = BeautifulSoup(html_content, 'html.parser')

            # 1. 查找 <video> 标签
            for video in soup.find_all('video'):
                # 直接在video标签的src属性
                src = video.get('src')
                if src and src.strip():
                    video_urls.append(urljoin(page_url, src.strip()))

                # 查找 <source> 子标签
                for source in video.find_all('source'):
                    src = source.get('src')
                    if src and src.strip():
                        video_urls.append(urljoin(page_url, src.strip()))

            # 2. 使用正则表达式查找常见视频格式
            video_patterns = [
                r'["\']?(https?://[^\s<>"\']+\.mp4)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.m3u8)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.webm)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.flv)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.avi)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.mov)(?:[?][^\s<>"\']*)?["\']?',
                r'["\']?(https?://[^\s<>"\']+\.mkv)(?:[?][^\s<>"\']*)?["\']?',
            ]

            for pattern in video_patterns:
                matches = re.findall(pattern, html_content, re.IGNORECASE)
                for match in matches:
                    if match and match.strip():
                        video_urls.append(match.strip())

            # 3. 查找 <iframe> 中的视频（可能是嵌入视频）
            for iframe in soup.find_all('iframe'):
                src = iframe.get('src', '')
                if src and any(keyword in src.lower() for keyword in ['video', 'player', 'embed', 'youtube', 'vimeo']):
                    print(f"[提示] 发现嵌入视频iframe: {src}")
                    print("       嵌入视频需要单独处理，建议使用 yt-dlp 工具")

            # 去重并清理URL
            cleaned_urls = []
            seen = set()
            for url in video_urls:
                # 清理URL中的转义字符
                url = url.replace('\\/', '/').replace('\\u0026', '&')
                if url not in seen and url.startswith('http'):
                    seen.add(url)
                    cleaned_urls.append(url)

            video_urls = cleaned_urls

        except requests.exceptions.Timeout:
            print(f"[错误] 请求超时: {page_url}")
        except requests.exceptions.ConnectionError:
            print(f"[错误] 连接失败: {page_url}")
        except requests.exceptions.RequestException as e:
            print(f"[错误] 请求页面出错: {e}")

        return video_urls

    def get_safe_filename(self, video_url, index=0):
        """生成安全的文件名"""
        parsed = urlparse(video_url)
        filename = os.path.basename(parsed.path)

        # 清理文件名中的非法字符
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)

        # 如果文件名为空或没有扩展名，生成默认名称
        if not filename or '.' not in filename:
            filename = f"video_{index + 1}.mp4"

        # 限制文件名长度
        name, ext = os.path.splitext(filename)
        if len(name) > 100:
            name = name[:100]
        filename = name + ext

        return filename

    def download_video(self, video_url, filename=None, index=0):
        """下载单个视频"""
        if not filename:
            filename = self.get_safe_filename(video_url, index)

        filepath = os.path.join(self.output_dir, filename)

        # 检查文件是否已存在
        if os.path.exists(filepath):
            print(f"[跳过] 文件已存在: {filename}")
            return filepath

        print(f"\n[下载] {video_url[:80]}...")
        print(f"[保存] {filepath}")

        try:
            # 设置Referer防止防盗链
            headers = {'Referer': TARGET_URL}
            response = self.session.get(video_url, stream=True, timeout=120, headers=headers)
            response.raise_for_status()

            # 检查内容类型
            content_type = response.headers.get('content-type', '')
            if 'text/html' in content_type:
                print(f"[警告] 返回的是HTML而非视频，可能需要登录或有防盗链")
                return None

            # 获取文件大小
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=1024 * 1024):  # 1MB chunks
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            size_mb = downloaded / (1024 * 1024)
                            total_mb = total_size / (1024 * 1024)
                            print(f"\r[进度] {progress:.1f}% ({size_mb:.1f}MB / {total_mb:.1f}MB)", end='', flush=True)
                        else:
                            size_mb = downloaded / (1024 * 1024)
                            print(f"\r[进度] 已下载 {size_mb:.1f}MB", end='', flush=True)

            print(f"\n[完成] {filename}")
            return filepath

        except requests.exceptions.Timeout:
            print(f"\n[错误] 下载超时")
        except requests.exceptions.ConnectionError:
            print(f"\n[错误] 连接中断")
        except requests.exceptions.RequestException as e:
            print(f"\n[错误] 下载失败: {e}")

        # 下载失败时删除不完整的文件
        if os.path.exists(filepath):
            os.remove(filepath)
        return None

    def download_from_page(self, page_url):
        """从网页提取并下载所有视频"""
        print(f"{'=' * 50}")
        print(f"正在分析页面: {page_url}")
        print(f"{'=' * 50}")

        video_urls = self.extract_video_urls(page_url)

        if not video_urls:
            print("\n[结果] 未找到视频链接")
            print("\n可能的原因：")
            print("  1. 页面使用JavaScript动态加载视频")
            print("  2. 视频在iframe中嵌入")
            print("  3. 需要登录才能查看")
            print("\n建议：使用 yt-dlp 工具，支持更多网站")
            return []

        print(f"\n找到 {len(video_urls)} 个视频链接:")
        for i, url in enumerate(video_urls, 1):
            print(f"  {i}. {url[:80]}...")

        print(f"\n开始下载...")
        downloaded = []
        for i, url in enumerate(video_urls):
            result = self.download_video(url, index=i)
            if result:
                downloaded.append(result)

        print(f"\n{'=' * 50}")
        print(f"下载完成! 成功: {len(downloaded)}/{len(video_urls)}")
        print(f"保存位置: {os.path.abspath(self.output_dir)}")
        print(f"{'=' * 50}")

        return downloaded


def main():
    print("=" * 50)
    print("       网页视频下载工具")
    print("=" * 50)

    downloader = VideoDownloader(output_dir=OUTPUT_DIR)

    if DIRECT_DOWNLOAD:
        # 直接下载视频链接
        print(f"模式: 直接下载")
        downloader.download_video(TARGET_URL)
    else:
        # 从网页提取并下载
        print(f"模式: 网页解析")
        downloader.download_from_page(TARGET_URL)


if __name__ == '__main__':
    main()