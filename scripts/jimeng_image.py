#!/usr/bin/env python3
"""
即梦 (Jimeng) API 图片生成脚本
通过输入 prompt 和图片位置，调用即梦 API 生成图片

使用方法:
    python jimeng_image.py -p "prompt" [-i input_image] [-o output_path]

参数:
    -p, --prompt: 必填，图片描述 prompt
    -i, --input: 可选，输入图片路径（用于图生图，不填则为文生图）
    -o, --output: 可选，输出图片路径，默认为当前目录下的 result.png
    -s, --size: 可选，图片尺寸，如 "1024x1024" 或 "2048x2048"，默认 "2048x2048"

环境变量:
    VOLCENGINE_AK: 火山引擎 Access Key
    VOLCENGINE_SK: 火山引擎 Secret Key

支持两种方式配置:
1. 环境变量: export VOLCENGINE_AK=xxx VOLCENGINE_SK=xxx
2. .env 文件: 在当前目录创建 .env 文件，内容如下:
    VOLCENGINE_AK=your_access_key
    VOLCENGINE_SK=your_secret_key
"""

import argparse
import os
import sys
import time
from typing import Optional

from dotenv import load_dotenv
from volcengine.visual.VisualService import VisualService

# 尝试加载 .env 文件
load_dotenv()


def submit_task(service: VisualService, prompt: str, image_urls: list = None,
                width: int = 2048, height: int = 2048, force_single: bool = True) -> Optional[str]:
    """
    提交图片生成任务
    """
    # 构建请求体
    req_data = {
        "req_key": "jimeng_t2i_v40",
        "prompt": prompt,
        "width": width,
        "height": height,
        "force_single": force_single,
    }

    if image_urls:
        req_data["image_urls"] = image_urls

    try:
        result = service.cv_process(req_data)

        # 打印完整返回便于调试
        print(f"API 返回: {result}")

        code = result.get("code")
        if code == 10000:
            data = result.get("data", {})
            if data:
                # 检查是否有 binary_data_base64（同步返回）
                if data.get("binary_data_base64"):
                    print("✓ 图片生成成功（同步返回）")
                    return data
                # 检查是否有 task_id（异步任务）
                task_id = data.get("task_id")
                if task_id:
                    print(f"✓ 任务已提交，等待生成... task_id: {task_id}")
                    return task_id
                else:
                    print("警告: 返回数据中无图片也无 task_id")
                    return data
            else:
                print("提交任务成功，但无返回数据")
                return None
        else:
            message = result.get("message", "未知错误")
            print(f"提交任务失败: {message} (code: {code})")
            return None
    except Exception as e:
        print(f"请求失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def query_task(service: VisualService, task_id: str, return_url: bool = True) -> Optional[dict]:
    """
    查询任务结果
    """
    req_data = {
        "req_key": "jimeng_t2i_v40",
        "task_id": task_id,
        "req_json": '{"return_url": true}',
    }

    try:
        result = service.cv_process(req_data)
        return result
    except Exception as e:
        print(f"查询失败: {e}")
        return None


def wait_for_result(service: VisualService, task_id: str, max_wait: int = 180,
                    interval: float = 2.0) -> Optional[dict]:
    """
    轮询等待任务完成
    """
    print(f"等待图片生成中...")
    start_time = time.time()

    while time.time() - start_time < max_wait:
        result = query_task(service, task_id)

        if not result:
            time.sleep(interval)
            continue

        status = result.get("data", {}).get("status", "")

        if status == "done":
            if result.get("code") == 10000:
                print("图片生成成功!")
                return result
            else:
                print(f"生成失败: {result.get('message')}")
                return None
        elif status in ["in_queue", "generating"]:
            elapsed = int(time.time() - start_time)
            print(f"\r状态: {status}, 已等待 {elapsed}s...", end="", flush=True)
            time.sleep(interval)
        elif status in ["not_found", "expired"]:
            print(f"\n任务状态: {status}")
            return None
        else:
            print(f"\n未知状态: {status}")
            return None

    print("\n等待超时!")
    return None


def save_image(data: dict, output_path: str) -> bool:
    """
    保存生成的图片
    data: API 返回的 data 部分
    """
    import base64
    import requests

    # 优先使用 URL
    image_urls = data.get("image_urls", [])
    if image_urls:
        image_url = image_urls[0]
        print(f"图片 URL: {image_url}")

        try:
            response = requests.get(image_url, timeout=60)
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                print(f"图片已保存到: {output_path}")
                return True
            else:
                print(f"下载失败: HTTP {response.status_code}")
                return False
        except Exception as e:
            print(f"下载图片失败: {e}")
            return False

    # 备选: 使用 base64 数据
    binary_data = data.get("binary_data_base64", [])
    if binary_data:
        try:
            img_data = base64.b64decode(binary_data[0])
            with open(output_path, "wb") as f:
                f.write(img_data)
            print(f"图片已保存到: {output_path}")
            return True
        except Exception as e:
            print(f"保存 base64 图片失败: {e}")
            return False

    print("未找到图片数据")
    return False


def parse_size(size_str: str) -> tuple:
    """
    解析尺寸字符串，如 "1024x1024" -> (1024, 1024)
    """
    if "x" in size_str.lower():
        parts = size_str.lower().split("x")
        if len(parts) == 2:
            try:
                return int(parts[0]), int(parts[1])
            except ValueError:
                pass

    # 默认尺寸
    return 2048, 2048


def main():
    parser = argparse.ArgumentParser(
        description="即梦 API 图片生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument("-p", "--prompt", required=True,
                        help="图片描述 prompt (必填)")
    parser.add_argument("-i", "--input",
                        help="输入图片路径 (可选，用于图生图)")
    parser.add_argument("-o", "--output", default="result.png",
                        help="输出图片路径 (默认: result.png)")
    parser.add_argument("-s", "--size", default="2048x2048",
                        help="图片尺寸，如 1024x1024, 2048x2048 (默认: 2048x2048)")

    args = parser.parse_args()

    # 获取 AK/SK
    ak = os.environ.get("VOLCENGINE_AK")
    sk = os.environ.get("VOLCENGINE_SK")

    if not ak or not sk:
        print("Error: 请设置火山引擎 AK/SK")
        print("")
        print("设置方法 (二选一):")
        print("  1. 环境变量:")
        print("     Linux/Mac: export VOLCENGINE_AK=your_ak VOLCENGINE_SK=your_sk")
        print("     Windows:   set VOLCENGINE_AK=your_ak && set VOLCENGINE_SK=your_sk")
        print("")
        print("  2. .env 文件: 在当前目录创建 .env 文件，内容如下:")
        print("     VOLCENGINE_AK=your_access_key")
        print("     VOLCENGINE_SK=your_secret_key")
        sys.exit(1)

    # 初始化 VisualService
    service = VisualService()
    service.set_ak(ak)
    service.set_sk(sk)

    # 解析尺寸
    width, height = parse_size(args.size)

    # 处理输入图片 (图生图需要提供可访问的 URL)
    image_urls = None
    if args.input:
        print("注意: 图生图功能需要先将图片上传到可访问的 URL")
        print("当前仅支持文生图模式")

    # 提交任务
    result_or_task_id = submit_task(service, args.prompt, image_urls, width, height)

    if not result_or_task_id:
        sys.exit(1)

    # 判断是同步返回结果还是异步任务ID
    if isinstance(result_or_task_id, dict):
        # 同步返回结果，result_or_task_id 就是 data
        data = result_or_task_id
    else:
        # 异步任务，需要轮询
        task_id = result_or_task_id
        result = wait_for_result(service, task_id)
        if not result:
            sys.exit(1)
        data = result.get("data", {})

    if data:
        # 保存图片
        if save_image(data, args.output):
            sys.exit(0)

    sys.exit(1)


if __name__ == "__main__":
    main()
