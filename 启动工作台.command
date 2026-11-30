#!/bin/zsh
set -e
cd "${0:A:h}"
[[ -x .venv/bin/python ]] || python3 -m venv .venv
.venv/bin/python -c 'import fastapi,uvicorn,sqlalchemy' 2>/dev/null || .venv/bin/pip install -r requirements.txt
[[ -d node_modules ]] || npm ci
[[ -f dist/index.html ]] || npm run build
echo '打开 http://127.0.0.1:8765 使用工作台，按 Ctrl+C 关闭。'
exec .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765
