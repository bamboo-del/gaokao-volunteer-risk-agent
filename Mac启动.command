#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "云端 API 请在网页右上角「API设置」里填写。"
if ! command -v python3 >/dev/null 2>&1; then
  echo
  echo "未检测到 python3，Mac 需要先安装 Python 3。"
  echo "下载地址：https://www.python.org/downloads/macos/"
  echo
  read -r -p "按回车键退出..."
  exit 1
fi
python3 server.py
