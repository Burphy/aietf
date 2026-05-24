"""
Streamlit Cloud 入口點
此檔案放在 repo 根目錄，Streamlit Community Cloud 以此為主程式。
不含邏輯，只轉交給 src/dashboard/app.py。
"""
# 確保 src/ 在 sys.path（Streamlit Cloud 需要）
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

# 執行 dashboard
import src.dashboard.app  # noqa: F401, E402
