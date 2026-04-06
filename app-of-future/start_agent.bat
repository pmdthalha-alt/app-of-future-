ot a @echo off
echo ╔═══════════════════════════════════════════════════════════════╗
echo ║                                                               ║
echo ║   █████╗ ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗ ██████╗███████╗  ║
echo ║  ██╔══██╗██╔══██╗██║   ██║██╔══██╗████╗  ██║██╔════╝██╔════╝  ║
echo ║  ███████║██║  ██║██║   ██║███████║██╔██╗ ██║██║     ███████╗  ║
echo ║  ██╔══██║██║  ██║╚██╗ ██╔╝██╔══██║██║╚██╗██║██║     ╚════██║  ║
echo ║  ██║  ██║██████╔╝ ╚████╔╝ ██║  ██║██║ ╚████║╚██████╗███████║  ║
echo ║  ╚═╝  ╚═╝╚═════╝   ╚═══╝  ╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝╚══════╝  ║
echo ║                                                               ║
echo ║            Autonomous AI Phone Agent v2.0                     ║
echo ║                                                               ║
echo ╚═══════════════════════════════════════════════════════════════╝
echo.
echo 🚀 Starting ARIA AI Agent...
echo.
echo 📊 Dashboard: http://localhost:5000
echo 📱 iPhone View: http://localhost:5000/iphone
echo.
echo ⏹️  Press Ctrl+C to stop the agent
echo.

echo Starting all services...
timeout /t 3
start http://localhost:5000
echo 🎉 ARIA Agent System Running!
echo 📱 iPhone: http://localhost:5000/iphone
echo.
pause
