@echo off
echo Running booking cleanup script at %date% %time%

:: Change to the directory containing the script
cd /d "D:\New folder11"

:: Run the cleanup script
python cleanup_pending_bookings.py

echo Cleanup completed at %date% %time%