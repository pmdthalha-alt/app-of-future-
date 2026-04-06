@echo off
echo ========================================
echo ARIA - Push to GitHub
echo ========================================
echo.

REM Check if git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed
    echo Download from: https://git-scm.com
    pause
    exit /b 1
)

REM Check for remote
git remote -v >nul 2>&1
if errorlevel 1 (
    echo Setting up GitHub remote...
    echo Enter your GitHub repository URL (e.g., https://github.com/yourname/aria-ai-agent.git)
    set /p REPO_URL=
    git remote add origin %REPO_URL%
)

REM Check git status
echo Checking changes...
git status --short

REM Add all files
echo.
echo Adding files to git...
git add .

REM Commit
echo.
echo Enter commit message:
set /p COMMIT_MSG=
git commit -m "%COMMIT_MSG%"

REM Push
echo.
echo Pushing to GitHub...
git push -u origin main

echo.
echo ========================================
echo DONE! Your code is on GitHub.
echo ========================================
echo.
echo Next steps:
echo 1. Go to railway.app
echo 2. Create new project from GitHub
echo 3. Add environment variables
echo 4. Deploy!
echo.
pause