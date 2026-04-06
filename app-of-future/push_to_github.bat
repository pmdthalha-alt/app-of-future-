@echo off
echo ========================================
echo   ARIA - Push to GitHub
echo ========================================
echo.

REM Ask for repo URL
echo Enter your GitHub repository URL:
echo (e.g., https://github.com/yourname/aria-ai-agent.git)
echo.
set /p REPO_URL=

if "%REPO_URL%"=="" (
    echo ERROR: Please enter a repository URL
    pause
    exit /b 1
)

REM Initialize git if needed
if not exist .git (
    echo Initializing Git...
    git init
    git branch -M main
)

REM Set remote
echo Setting remote...
git remote set-url origin %REPO_URL%

REM Add files
echo Adding files...
git add .

REM Commit
echo.
echo Enter a commit message:
set /p COMMIT_MSG=

if "%COMMIT_MSG%"=="" (
    set COMMIT_MSG=Initial ARIA AI Agent
)

git commit -m "%COMMIT_MSG%"

REM Push
echo.
echo Pushing to GitHub...
git push -u origin main

echo.
echo ========================================
echo DONE! 
echo ========================================
echo.
echo Next steps:
echo 1. Go to vercel.com
echo 2. Import your GitHub repo
echo 3. Add environment variables
echo 4. Deploy!
echo.
pause