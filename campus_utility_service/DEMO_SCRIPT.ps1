# Campus Wrap - Smart Campus Management System Demo Script
# PowerShell Interactive Demonstration

param(
    [switch]$ShowDetails,
    [switch]$RunApp,
    [switch]$CheckDatabase
)

# ANSI Color codes for better presentation
$Green = "`e[92m"
$Blue = "`e[94m"
$Yellow = "`e[93m"
$Red = "`e[91m"
$Cyan = "`e[96m"
$Magenta = "`e[95m"
$White = "`e[97m"
$Reset = "`e[0m"
$Bold = "`e[1m"

function Show-Banner {
    Clear-Host
    Write-Host "$Blue$Bold" -NoNewline
    Write-Host @"
╔══════════════════════════════════════════════════════════════╗
║                  🏫 CAMPUS WRAP DEMO                        ║
║              Smart Campus Management System                  ║
║                     Version 1.0                            ║
╚══════════════════════════════════════════════════════════════╝
"@
    Write-Host "$Reset"
}

function Show-ProjectOverview {
    Write-Host "$Yellow$Bold📋 PROJECT OVERVIEW$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "$Green🎯 Purpose:$Reset Campus Wrap is a comprehensive web-based management system"
    Write-Host "   designed to streamline campus operations and enhance user experience."
    
    Write-Host "`n$Cyan💻 Technology Stack:$Reset"
    Write-Host "   • Backend: Flask (Python)"
    Write-Host "   • Database: SQLite with 13 interconnected tables"
    Write-Host "   • Frontend: HTML5, CSS3 (Glassmorphism design), JavaScript"
    Write-Host "   • Authentication: Session-based with SHA-256 hashing"
    Write-Host "   • UI Framework: Font Awesome icons, responsive design"
    
    Write-Host "`n$Magenta🏗️ Architecture:$Reset"
    Write-Host "   • MVC Pattern with Flask"
    Write-Host "   • Role-based access control (6 user types)"
    Write-Host "   • RESTful API endpoints"
    Write-Host "   • Real-time notifications system"
    Write-Host "   • Advanced camera monitoring integration"
}

function Show-UserRoles {
    Write-Host "`n$Yellow$Bold👥 USER ROLES & PERMISSIONS$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "`n$Green👨‍🎓 Student:$Reset"
    Write-Host "   • View room availability and library status"
    Write-Host "   • Check teacher availability schedules"
    Write-Host "   • Access canteen menu and daily specials"
    Write-Host "   • View bus schedules and real-time updates"
    Write-Host "   • Monitor washroom status"
    Write-Host "   • Report campus issues with priority levels"
    Write-Host "   • View campus events and activities"
    
    Write-Host "`n$Cyan👨‍🏫 Faculty:$Reset"
    Write-Host "   • All student privileges PLUS:"
    Write-Host "   • Manage personal availability schedules"
    Write-Host "   • Book rooms with conflict detection"
    Write-Host "   • Monitor room occupancy via cameras"
    Write-Host "   • Create and manage campus events"
    
    Write-Host "`n$Red👨‍💼 Administrator:$Reset"
    Write-Host "   • Complete system control and management"
    Write-Host "   • User management and role assignments"
    Write-Host "   • Resolve reported issues"
    Write-Host "   • Manage all system components"
    Write-Host "   • Camera system administration"
    Write-Host "   • System-wide notification broadcasting"
    
    Write-Host "`n$Yellow🔧 Specialized Roles:$Reset"
    Write-Host "   👨‍🍳 Chef: Canteen menu management"
    Write-Host "   🚌 Bus Coordinator: Transportation schedules"
    Write-Host "   🔒 Security: Camera monitoring and access logs"
}

function Show-DatabaseSchema {
    Write-Host "`n$Yellow$Bold🗃️ DATABASE ARCHITECTURE$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "`n$Green📊 Core Tables (5):$Reset"
    Write-Host "   1. users              - User accounts with role-based access"
    Write-Host "   2. rooms              - Classroom and facility information"
    Write-Host "   3. room_bookings      - Room reservation system"
    Write-Host "   4. issues             - Campus issue tracking system"
    Write-Host "   5. notifications      - System-wide messaging"
    
    Write-Host "`n$Cyan🔧 Specialized Tables (5):$Reset"
    Write-Host "   6. teacher_availability - Faculty schedule management"
    Write-Host "   7. bus_schedules       - Transportation system"
    Write-Host "   8. canteen_menu        - Food service management"
    Write-Host "   9. washroom_status     - Facility monitoring"
    Write-Host "   10. events             - Campus event management"
    
    Write-Host "`n$Magenta🎥 Advanced Features (3):$Reset"
    Write-Host "   11. room_cameras       - Camera system configuration"
    Write-Host "   12. room_occupancy     - AI-powered occupancy detection"
    Write-Host "   13. camera_access_logs - Security audit trail"
}

function Show-KeyFeatures {
    Write-Host "`n$Yellow$Bold✨ KEY FEATURES$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "`n$Green🏠 Smart Room Management:$Reset"
    Write-Host "   • Intelligent booking with conflict detection"
    Write-Host "   • Real-time availability tracking"
    Write-Host "   • Camera-based occupancy monitoring"
    Write-Host "   • AI-powered people counting with confidence scoring"
    
    Write-Host "`n$Cyan🎥 Advanced Camera System:$Reset"
    Write-Host "   • Live video feeds for authorized users"
    Write-Host "   • Real-time occupancy detection"
    Write-Host "   • Complete access audit logging"
    Write-Host "   • Role-based camera access permissions"
    
    Write-Host "`n$Blue📱 Smart Notifications:$Reset"
    Write-Host "   • Role-based message broadcasting"
    Write-Host "   • Real-time alerts and updates"
    Write-Host "   • Automated issue routing"
    Write-Host "   • Priority-based notification system"
    
    Write-Host "`n$Yellow🚌 Transportation Management:$Reset"
    Write-Host "   • Dynamic bus schedule updates"
    Write-Host "   • Comprehensive route information"
    Write-Host "   • Real-time timing modifications"
    
    Write-Host "`n$Red🍽️ Canteen Management:$Reset"
    Write-Host "   • Dynamic daily menu updates"
    Write-Host "   • Real-time price and availability control"
    Write-Host "   • Category-based food organization"
}

function Show-FileStructure {
    Write-Host "`n$Yellow$Bold📁 PROJECT STRUCTURE$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "`n$Green📂 Root Directory:$Reset"
    if (Test-Path "app.py") {
        Write-Host "   ✅ app.py                 - Main Flask application (1,100+ lines)"
    } else {
        Write-Host "   ❌ app.py                 - Missing main application file"
    }
    
    if (Test-Path "campus_db.sqlite") {
        $dbSize = (Get-Item "campus_db.sqlite").Length
        Write-Host "   ✅ campus_db.sqlite       - Main database ($([math]::Round($dbSize/1KB, 2)) KB)"
    } else {
        Write-Host "   ❌ campus_db.sqlite       - Database not found"
    }
    
    Write-Host "`n$Cyan📂 Database Directory:$Reset"
    if (Test-Path "db") {
        Write-Host "   ✅ db/schema.sql          - Database schema definition"
        Write-Host "   ✅ db/campus.db           - Alternative database file"
    } else {
        Write-Host "   ❌ db/                    - Database directory not found"
    }
    
    Write-Host "`n$Blue📂 Templates (20+ HTML files):$Reset"
    if (Test-Path "templates") {
        $templateCount = (Get-ChildItem "templates" -Filter "*.html").Count
        Write-Host "   ✅ templates/             - $templateCount HTML templates found"
        Write-Host "   📄 index.html             - Modern landing page"
        Write-Host "   📄 dashboard.html         - Role-based dashboard"
        Write-Host "   📄 room_monitor.html      - Camera monitoring interface"
        Write-Host "   📄 manage_*.html          - Administrative interfaces"
    } else {
        Write-Host "   ❌ templates/             - Templates directory not found"
    }
    
    Write-Host "`n$Magenta📂 Static Assets:$Reset"
    if (Test-Path "static/style.css") {
        $cssSize = (Get-Item "static/style.css").Length
        Write-Host "   ✅ static/style.css       - Modern UI styling ($([math]::Round($cssSize/1KB, 2)) KB)"
        Write-Host "       • Glassmorphism effects"
        Write-Host "       • Responsive design"
        Write-Host "       • Gradient backgrounds"
    } else {
        Write-Host "   ❌ static/style.css       - CSS file not found"
    }
}

function Show-Statistics {
    Write-Host "`n$Yellow$Bold📈 PROJECT STATISTICS$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    # Count lines in Python files
    $pythonLines = 0
    if (Test-Path "app.py") {
        $pythonLines = (Get-Content "app.py").Count
    }
    
    # Count HTML templates
    $templateCount = 0
    if (Test-Path "templates") {
        $templateCount = (Get-ChildItem "templates" -Filter "*.html").Count
    }
    
    # Count CSS lines
    $cssLines = 0
    if (Test-Path "static/style.css") {
        $cssLines = (Get-Content "static/style.css").Count
    }
    
    Write-Host "`n$Green📊 Code Metrics:$Reset"
    Write-Host "   • Python Backend: $pythonLines lines of code"
    Write-Host "   • CSS Styling: $cssLines lines of styling"
    Write-Host "   • HTML Templates: $templateCount responsive pages"
    Write-Host "   • Database Tables: 13 interconnected tables"
    Write-Host "   • User Roles: 6 distinct permission levels"
    Write-Host "   • API Endpoints: 30+ RESTful routes"
    Write-Host "   • Major Features: 15+ functionalities"
    
    Write-Host "`n$Cyan🔧 Technical Features:$Reset"
    Write-Host "   • Authentication: Session-based with SHA-256"
    Write-Host "   • Database: SQLite with foreign key constraints"
    Write-Host "   • UI Design: Modern glassmorphism effects"
    Write-Host "   • Security: Role-based access control"
    Write-Host "   • Integration: Camera and IoT ready"
}

function Test-Database {
    Write-Host "`n$Yellow$Bold🔍 DATABASE INSPECTION$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    if (Test-Path "check_db.py") {
        Write-Host "`n$Green🔍 Running database inspection...$Reset"
        try {
            python check_db.py
        } catch {
            Write-Host "$Red❌ Error running database inspection: $_$Reset"
        }
    } else {
        Write-Host "$Red❌ Database inspection script not found$Reset"
    }
}

function Start-Application {
    Write-Host "`n$Yellow$Bold🚀 STARTING APPLICATION$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    if (Test-Path "app.py") {
        Write-Host "`n$Green🌐 Starting Flask application...$Reset"
        Write-Host "$Cyan📍 URL: http://localhost:5000$Reset"
        Write-Host "$Yellow🔑 Default Login: admin / admin123$Reset"
        Write-Host "$Magenta⏹️  Press Ctrl+C to stop the server$Reset"
        Write-Host ""
        
        try {
            python app.py
        } catch {
            Write-Host "$Red❌ Error starting application: $_$Reset"
        }
    } else {
        Write-Host "$Red❌ Application file (app.py) not found$Reset"
    }
}

function Show-Setup {
    Write-Host "`n$Yellow$Bold⚡ QUICK SETUP GUIDE$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    
    Write-Host "`n$Green📋 Prerequisites:$Reset"
    Write-Host "   • Python 3.7+ installed"
    Write-Host "   • Flask framework"
    Write-Host "   • Modern web browser"
    Write-Host "   • SQLite3 (included with Python)"
    
    Write-Host "`n$Cyan🚀 Installation Steps:$Reset"
    Write-Host "   1. Open PowerShell/Command Prompt"
    Write-Host "   2. Navigate to project directory:"
    Write-Host "      $Yellow cd C:\Users\ruchi\Documents\campus_wrap$Reset"
    Write-Host "   3. Install Flask:"
    Write-Host "      $Yellow pip install flask$Reset"
    Write-Host "   4. Run the application:"
    Write-Host "      $Yellow python app.py$Reset"
    Write-Host "   5. Open browser and go to:"
    Write-Host "      $Yellow http://localhost:5000$Reset"
    
    Write-Host "`n$Magenta🔑 Default Credentials:$Reset"
    Write-Host "   Username: $Green admin$Reset"
    Write-Host "   Password: $Green admin123$Reset"
    Write-Host "   Role: $Green Administrator$Reset"
}

function Show-Menu {
    Write-Host "`n$Yellow$Bold🎮 INTERACTIVE MENU$Reset"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
    Write-Host "   $Green[1]$Reset 📋 Project Overview"
    Write-Host "   $Green[2]$Reset 👥 User Roles & Permissions"
    Write-Host "   $Green[3]$Reset 🗃️  Database Architecture"
    Write-Host "   $Green[4]$Reset ✨ Key Features"
    Write-Host "   $Green[5]$Reset 📁 Project Structure"
    Write-Host "   $Green[6]$Reset 📈 Project Statistics"
    Write-Host "   $Green[7]$Reset 🔍 Inspect Database"
    Write-Host "   $Green[8]$Reset 🚀 Start Application"
    Write-Host "   $Green[9]$Reset ⚡ Setup Guide"
    Write-Host "   $Green[0]$Reset 🚪 Exit"
    Write-Host "$White━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$Reset"
}

# Main execution
if ($ShowDetails) {
    Show-Banner
    Show-ProjectOverview
    Show-UserRoles
    Show-DatabaseSchema
    Show-KeyFeatures
    Show-FileStructure
    Show-Statistics
    Show-Setup
    return
}

if ($RunApp) {
    Show-Banner
    Start-Application
    return
}

if ($CheckDatabase) {
    Show-Banner
    Test-Database
    return
}

# Interactive menu
Show-Banner
Show-ProjectOverview

do {
    Show-Menu
    $choice = Read-Host "`n$Cyan🎯 Select an option (0-9)$Reset"
    
    switch ($choice) {
        "1" { Show-ProjectOverview }
        "2" { Show-UserRoles }
        "3" { Show-DatabaseSchema }
        "4" { Show-KeyFeatures }
        "5" { Show-FileStructure }
        "6" { Show-Statistics }
        "7" { Test-Database }
        "8" { Start-Application }
        "9" { Show-Setup }
        "0" { 
            Write-Host "`n$Green✅ Thank you for exploring Campus Wrap!$Reset"
            Write-Host "$Yellow📚 Check PROJECT_EXPLANATION.md for detailed documentation$Reset"
            break 
        }
        default { 
            Write-Host "$Red❌ Invalid option. Please select 0-9.$Reset" 
        }
    }
    
    if ($choice -ne "0" -and $choice -ne "8") {
        Write-Host "`n$White$Bold" -NoNewline
        Read-Host "Press Enter to continue..."
        Show-Banner
    }
} while ($choice -ne "0")
