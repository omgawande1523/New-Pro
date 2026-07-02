@echo off
cd /d "%~dp0"
echo Starting Instagram AI post automation at %date% %time% >> run_log.txt

:: Ensure venv exists and is populated (in case the folder is moved or reset)
if not exist .venv (
    echo Creating virtual environment... >> run_log.txt
    py -m venv .venv
    .venv\Scripts\pip install -r requirements.txt >> run_log.txt 2>&1
)

:: Run script in dry-run mode first if debugging, but here we run it for real
.venv\Scripts\python post_daily.py >> run_log.txt 2>&1

echo Completed at %date% %time% >> run_log.txt
echo ------------------------------------------ >> run_log.txt
