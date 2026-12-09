@echo off
setlocal
pushd "%~dp0" || exit /b 1

if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. Follow the first-time setup in README.md.
  popd
  exit /b 1
)

set "DATABASE_URL="
set "FLASK_SKIP_DOTENV=1"
set "ACIP_DATABASE_DIR=%CD%\database"
".venv\Scripts\python.exe" -m flask --app backend/wsgi.py run %*
set "backend_exit=%ERRORLEVEL%"
popd
exit /b %backend_exit%
