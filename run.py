#!/usr/bin/env python3
"""
医保审核天气报告 - 启动脚本
"""
import os
import sys

# 添加 src 目录到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.app import app


def main():
    """启动 Flask 应用"""
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'

    print("=" * 60)
    print("🌤️  医保审核天气报告系统启动中...")
    print("=" * 60)
    print(f"📍 访问地址: http://localhost:{port}")
    print(f"🔧 调试模式: {'开启' if debug else '关闭'}")
    print("=" * 60)
    print("按 Ctrl+C 停止服务")
    print("=" * 60)

    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    main()
