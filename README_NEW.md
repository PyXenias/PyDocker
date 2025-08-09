# PyDocker - Professional Docker Management Interface

[🇩🇪 Deutsch](#deutsch) | [🇺🇸 English](#english)

---

## Deutsch

### 🚀 **Über PyDocker**

PyDocker ist eine professionelle webbasierte Benutzeroberfläche für die Docker-Verwaltung. Mit einer modernen Bootstrap 5.3.0-Oberfläche bietet PyDocker eine intuitive und leistungsstarke Lösung für die Container-Verwaltung.

### ✨ **Features**

- **🎨 Modernes UI**: Bootstrap 5.3.0 mit responsivem Design
- **🐳 Docker Management**: Vollständige Container-, Image-, Volume- und Netzwerk-Verwaltung
- **🌐 Mehrsprachig**: Deutsch und Englisch verfügbar
- **📋 Template-System**: Vorgefertigte Container-Templates für beliebte Anwendungen
- **🔐 Sicherheit**: Passwort-basierte Authentifizierung
- **📊 Dashboard**: Echtzeit-Übersicht über Docker-Statistiken
- **🐛 Bug Tracking**: Integrierter Bug-Tracker mit Systeminformationen
- **⚡ Schnellaktionen**: Einfache Container-Verwaltung mit einem Klick

### 🎯 **Template-Bibliothek**

PyDocker bietet vorgefertigte Templates für:
- **NGINX** - Webserver und Reverse Proxy
- **MySQL/PostgreSQL** - Datenbank-Server
- **Redis** - In-Memory-Datenbank
- **Grafana** - Monitoring und Visualisierung
- **Portainer** - Docker-Management
- **Nextcloud** - Cloud-Storage-Lösung
- **WordPress** - Content Management System

### 🛠️ **Installation**

#### **Windows (PowerShell)**
```powershell
# Als Administrator ausführen
.\install_complete.ps1

# Starten
.\start_simple.bat
```

#### **Linux/macOS**
```bash
# Installieren
chmod +x install_complete.sh
./install_complete.sh

# Starten
./start_pydocker.sh
```

### 📋 **Systemanforderungen**

- **Python**: 3.8 oder höher
- **Docker**: Docker Desktop oder Docker Engine
- **Betriebssystem**: Windows 10+, macOS 10.14+, Ubuntu 18.04+
- **RAM**: Mindestens 2GB verfügbar
- **Browser**: Chrome, Firefox, Safari, Edge (moderne Versionen)

### 🌐 **Zugriff**

Nach der Installation ist PyDocker verfügbar unter:
- **URL**: http://localhost:5000
- **Standard-Login**: admin / admin123

**⚠️ Wichtig**: Ändern Sie das Standard-Passwort nach der ersten Anmeldung!

### 🔧 **Konfiguration**

#### **Sprache ändern**
1. Anmelden bei PyDocker
2. Klick auf Benutzername → Einstellungen
3. Gewünschte Sprache auswählen

#### **Service Installation (Windows)**
```powershell
# Als Administrator
.\service_manager.ps1 -Action install
.\service_manager.ps1 -Action start
```

#### **Systemd Service (Linux)**
```bash
sudo cp pydocker.service /etc/systemd/system/
sudo systemctl enable pydocker
sudo systemctl start pydocker
```

### 🐛 **Bug Reports**

Gefundene Fehler können über das integrierte Bug-Tracking-System gemeldet werden:
- **Intern**: PyDocker → Support → Bug Report (mit Systeminfo)
- **Extern**: [PyEngine Bug Tracker](https://bug.pyengine.de/program/4/submit_bug)

Das interne System sammelt automatisch relevante Systeminformationen für effektive Bug-Reports.

### 📞 **Support & Spenden**

- **Entwickler**: PyEngine
- **Website**: [https://pyengine.de](https://pyengine.de)
- **Bug Tracker**: [https://bug.pyengine.de/program/4/submit_bug](https://bug.pyengine.de/program/4/submit_bug)
- **Spenden**: me@robin-lucas.live

### 📄 **API Dokumentation**

PyDocker bietet eine RESTful API für die Container-Verwaltung:

```http
GET    /api/containers          # Container auflisten
POST   /api/containers/{id}/start    # Container starten
POST   /api/containers/{id}/stop     # Container stoppen
DELETE /api/containers/{id}          # Container löschen
```

### 🚦 **Troubleshooting**

#### **Docker nicht verfügbar**
```bash
# Windows
# Docker Desktop starten

# Linux
sudo systemctl start docker
sudo usermod -aG docker $USER
```

#### **Port bereits in Verwendung**
```bash
# Port 5000 prüfen
netstat -an | findstr :5000
```

#### **Logging aktivieren**
```python
# In app_simple.py
logging.basicConfig(level=logging.DEBUG)
```

---

## English

### 🚀 **About PyDocker**

PyDocker is a professional web-based user interface for Docker management. With a modern Bootstrap 5.3.0 interface, PyDocker provides an intuitive and powerful solution for container management.

### ✨ **Features**

- **🎨 Modern UI**: Bootstrap 5.3.0 with responsive design
- **🐳 Docker Management**: Complete container, image, volume, and network management
- **🌐 Multi-language**: German and English available
- **📋 Template System**: Pre-built container templates for popular applications
- **🔐 Security**: Password-based authentication
- **📊 Dashboard**: Real-time overview of Docker statistics
- **🐛 Bug Tracking**: Integrated bug tracker with system information
- **⚡ Quick Actions**: Easy container management with one click

### 🎯 **Template Library**

PyDocker provides pre-built templates for:
- **NGINX** - Web server and reverse proxy
- **MySQL/PostgreSQL** - Database servers
- **Redis** - In-memory database
- **Grafana** - Monitoring and visualization
- **Portainer** - Docker management
- **Nextcloud** - Cloud storage solution
- **WordPress** - Content management system

### 🛠️ **Installation**

#### **Windows (PowerShell)**
```powershell
# Run as Administrator
.\install_complete.ps1

# Start
.\start_simple.bat
```

#### **Linux/macOS**
```bash
# Install
chmod +x install_complete.sh
./install_complete.sh

# Start
./start_pydocker.sh
```

### 📋 **System Requirements**

- **Python**: 3.8 or higher
- **Docker**: Docker Desktop or Docker Engine
- **Operating System**: Windows 10+, macOS 10.14+, Ubuntu 18.04+
- **RAM**: At least 2GB available
- **Browser**: Chrome, Firefox, Safari, Edge (modern versions)

### 🌐 **Access**

After installation, PyDocker is available at:
- **URL**: http://localhost:5000
- **Default Login**: admin / admin123

**⚠️ Important**: Change the default password after first login!

### 🔧 **Configuration**

#### **Change Language**
1. Login to PyDocker
2. Click username → Settings
3. Select preferred language

#### **Service Installation (Windows)**
```powershell
# As Administrator
.\service_manager.ps1 -Action install
.\service_manager.ps1 -Action start
```

#### **Systemd Service (Linux)**
```bash
sudo cp pydocker.service /etc/systemd/system/
sudo systemctl enable pydocker
sudo systemctl start pydocker
```

### 🐛 **Bug Reports**

Found bugs can be reported through the integrated bug tracking system:
- **Internal**: PyDocker → Support → Bug Report (with system info)
- **External**: [PyEngine Bug Tracker](https://bug.pyengine.de/program/4/submit_bug)

The internal system automatically collects relevant system information for effective bug reports.

### 📞 **Support & Donations**

- **Developer**: PyEngine
- **Website**: [https://pyengine.de](https://pyengine.de)
- **Bug Tracker**: [https://bug.pyengine.de/program/4/submit_bug](https://bug.pyengine.de/program/4/submit_bug)
- **Donations**: me@robin-lucas.live

### 📄 **API Documentation**

PyDocker provides a RESTful API for container management:

```http
GET    /api/containers          # List containers
POST   /api/containers/{id}/start    # Start container
POST   /api/containers/{id}/stop     # Stop container
DELETE /api/containers/{id}          # Delete container
```

### 🚦 **Troubleshooting**

#### **Docker not available**
```bash
# Windows
# Start Docker Desktop

# Linux
sudo systemctl start docker
sudo usermod -aG docker $USER
```

#### **Port already in use**
```bash
# Check port 5000
netstat -an | grep :5000
```

#### **Enable logging**
```python
# In app_simple.py
logging.basicConfig(level=logging.DEBUG)
```

---

### 📊 **Development Stats**

- **Lines of Code**: 2000+
- **Templates**: 8 professional Docker templates
- **Languages**: 2 (German, English)
- **Framework**: Flask + Bootstrap 5.3.0
- **Features**: 15+ core features

### 🏆 **Project Status**

- ✅ **Stable**: Production-ready
- ✅ **Tested**: Windows 10/11, Ubuntu 20.04+, macOS 12+
- ✅ **Documented**: Complete installation and usage guides
- ✅ **Multilingual**: German and English support
- ✅ **Bug Tracking**: Integrated system for issue reporting

**PyDocker - Professional Docker Management Made Simple** 🐳
