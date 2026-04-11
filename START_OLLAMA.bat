@echo off
echo Starting Ollama AI Server...
echo.
echo This will start Ollama in the background.
echo Once started, ARIA will use it for AI responses.
echo.
echo Starting now...

start "" "C:\Users\pmdth\AppData\Local\Programs\ollama\ollama.exe" serve

echo.
echo Ollama should be starting...
echo Wait a few seconds then check with: ollama list
echo.
pause
