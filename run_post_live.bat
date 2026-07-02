@echo off
cd /d "%~dp0"
echo Running Live Instagram Post Upload...
D:\daily-linkedin-posts-pipeline\daily-linkedin-posts-pipeline\.venv_instagram\Scripts\python post_live_now.py
pause
