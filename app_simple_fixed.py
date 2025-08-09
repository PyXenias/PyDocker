from flask import Flask, render_template, jsonify, request, redirect, url_for, flash, session
import json
import logging
import os
import sys
import socket
import hashlib
import platform
import time
from datetime import datetime, timedelta
import traceback
from werkzeug.utils import secure_filename
import docker

# Eigene Module
from system_detector import system_detector
from docker_manager import DockerManager
from git_manager import GitManager
from docker_diagnostics import run_docker_diagnostics
from translations import translations
from logger_config import get_logger, log_function, pydocker_logger
from compose_manager import ComposeManager
from dockerhub_manager import DockerHubManager


# Global logger
logger = get_logger()

# Netzwerk-Konfiguration
DEFAULT_HOST = '0.0.0.0'  # Alle Interfaces
DEFAULT_PORT = 5656       # Standard Port für PyDocker
DEBUG_MODE = True         # Debug-Modus für Entwicklung

# Manager initialisieren
compose_manager = ComposeManager()
dockerhub_manager = DockerHubManager()

# Upload-Konfiguration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'yml', 'yaml'}

def setup_logging():
    """Legacy logging setup - now handled by logger_config.py"""
    pass
    logging.getLogger('urllib3').setLevel(logging.WARNING)


# Einfaches User-Management ohne SQLAlchemy
class SimpleUser:
def __init__(self, username, password_hash, is_admin=False):
        self.username = username
        self.password_hash = password_hash
        self.is_admin = is_admin
        self.is_authenticated = True
        self.is_active = True
        
def check_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest() == self.password_hash
    
def set_password(self, password):
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()


# Globaler Benutzer-Store
USERS = {
    'admin': SimpleUser('admin', hashlib.sha256('admin123'.encode()).hexdigest(), True)
}

# Docker Manager initialisieren
docker_manager = DockerManager()

# Globaler Docker-Instanzen-Store
DOCKER_INSTANCES = {}

# Globaler Template-Store
TEMPLATES = {
    1: {
        'id': 1,
        'name': 'NGINX Webserver',
        'description': 'Hochperformanter HTTP-Server und Reverse Proxy',
        'category': 'webserver',
        'version': '1.0',
        'config': '''version: '3.8'
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./html:/usr/share/nginx/html:ro
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    restart: unless-stopped'''
    },
    2: {
        'id': 2,
        'name': 'MySQL Datenbank',
        'description': 'Relationale Datenbank für Web-Anwendungen',
        'category': 'database',
        'version': '1.0',
        'config': '''version: '3.8'
services:
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpassword
      MYSQL_DATABASE: webapp
      MYSQL_USER: user
      MYSQL_PASSWORD: password
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    restart: unless-stopped

volumes:
  mysql_data:'''
    },
    3: {
        'id': 3,
        'name': 'WordPress',
        'description': 'Content Management System',
        'category': 'cms',
        'version': '1.0',
        'config': '''version: '3.8'
services:
  wordpress:
    image: wordpress:latest
    ports:
      - "8080:80"
    environment:
      WORDPRESS_DB_HOST: db
      WORDPRESS_DB_USER: wordpress
      WORDPRESS_DB_PASSWORD: wordpress
      WORDPRESS_DB_NAME: wordpress
    volumes:
      - wordpress_data:/var/www/html
    restart: unless-stopped
    
  db:
    image: mysql:8.0
    environment:
      MYSQL_DATABASE: wordpress
      MYSQL_USER: wordpress
      MYSQL_PASSWORD: wordpress
      MYSQL_ROOT_PASSWORD: rootpassword
    volumes:
      - db_data:/var/lib/mysql
    restart: unless-stopped

volumes:
  wordpress_data:
  db_data:'''
    }
}


# Flask-App erstellen
app = Flask(__name__)

# Flask-App konfigurieren
app.secret_key = 'your-secret-key-change-in-production'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Debug route für Frontend-Tests
@app.route('/test')
def test_frontend():
    """Debug-Route für Frontend-Tests"""
    return send_file('test_frontend.html')

@app.route('/health')
def health_check():
    """Health Check für Systemstatus"""
    try:
        # Basic Docker connectivity test
        docker_manager.client.ping()
        return jsonify({
            'status': 'healthy',
            'docker': 'connected',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'docker': 'disconnected',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


def create_app():
    """Factory-Funktion für Flask-App"""
    return app


# Template-Kontext-Prozessor für Übersetzungen
@app.context_processor
def inject_translations():
        # Get current language from session or default to German
        current_lang = session.get('language', 'de')
        translations.set_language(current_lang)
        
        return {
            't': translations.t,
            'current_language': current_lang,
            'available_languages': translations.get_languages()
        }


@app.route('/')
@log_function
def index():
        logger.info("Dashboard route accessed")
        
        if 'user' not in session:
            logger.warning("Unauthorized dashboard access attempt")
            pydocker_logger.log_security_event("unauthorized_access", ip=request.remote_addr, details="Dashboard without login")
            return redirect(url_for('login'))
        
        user = session['user']['username']
        logger.info(f"Dashboard access by user: {user}")
        
        try:
            logger.debug("Starting Docker statistics collection")
            
            # Get real Docker statistics
            logger.debug("Fetching container list")
            containers = docker_manager.list_containers()
            logger.debug(f"Found {len(containers)} containers")
            
            running_containers = len([c for c in containers if c.status == 'running'])
            stopped_containers = len([c for c in containers if c.status != 'running'])
            total_containers = len(containers)
            
            logger.debug(f"Container stats: {running_containers} running, {stopped_containers} stopped, {total_containers} total")
            
            logger.debug("Fetching image list")
            images = docker_manager.list_images()
            total_images = len(images)
            logger.debug(f"Found {total_images} images")
            
            # Calculate total image size
            logger.debug("Calculating total image size")
            total_size = 0
            for image in images:
                if isinstance(image, dict) and 'size' in image:
                    total_size += image['size']
                elif hasattr(image, 'size') and image.size:
                    total_size += image.size
            
            # Convert bytes to GB
            total_size_gb = round(total_size / (1024**3), 2)
            logger.debug(f"Total image size: {total_size_gb} GB")
            
            # Get Docker version
            logger.debug("Fetching Docker version")
            try:
                docker_version = docker_manager.client.version()['Version']
                logger.debug(f"Docker version: {docker_version}")
            except Exception as e:
                logger.warning(f"Could not get Docker version: {e}")
                docker_version = "Unknown"
            
            # Get system info
            logger.debug("Fetching system info")
            try:
                info = docker_manager.client.info()
                memory_total = info.get('MemTotal', 0)
                memory_gb = round(memory_total / (1024**3), 2)
                logger.debug(f"System memory: {memory_gb} GB")
            except Exception as e:
                logger.warning(f"Could not get system info: {e}")
                memory_gb = 0
                memory_gb = 0
            
            logger.debug("Compiling Docker statistics")
            docker_stats = {
                'running_containers': running_containers,
                'stopped_containers': stopped_containers,
                'total_containers': total_containers,
                'total_images': total_images,
                'total_size_gb': total_size_gb,
                'docker_version': docker_version,
                'memory_gb': memory_gb,
                'containers_percentage': round((running_containers / total_containers * 100) if total_containers > 0 else 0, 1)
            }
            
            logger.info(f"Dashboard data compiled successfully for user {user}")
            logger.debug(f"Stats: {docker_stats}")
            
            return render_template('dashboard_modern.html', current_user=session['user'], stats=docker_stats)
            
        except Exception as e:
            logger.error(f"Critical error in dashboard route: {e}", exc_info=True)
            pydocker_logger.log_docker_operation("dashboard_stats", error=str(e))
            
            # Fallback to basic template if Docker is not available
            docker_stats = {
                'running_containers': 0,
                'stopped_containers': 0,
                'total_containers': 0,
                'total_images': 0,
                'total_size_gb': 0,
                'docker_version': "N/A",
                'memory_gb': 0,
                'containers_percentage': 0
            }
            
            logger.warning("Using fallback dashboard stats due to Docker error")
            current_lang = session.get('language', 'de')
            error_msg = translations.t('error_loading_dashboard', current_lang) if current_lang else 'Fehler beim Laden der Docker-Statistiken'
            flash(f'{error_msg}. Docker-Status prüfen.', 'warning')
            
            return render_template('dashboard_modern.html', current_user=session['user'], stats=docker_stats)


@app.route('/containers')
@log_function
def containers():
    logger.info(f"Containers page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
    if 'user' not in session:
        logger.warning("Unauthorized containers page access")
        return redirect(url_for('login'))
    return render_template('containers_modern.html', current_user=session['user'])


@app.route('/images')
@log_function
def images():
    logger.info(f"Images page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
    if 'user' not in session:
        logger.warning("Unauthorized images page access")
        return redirect(url_for('login'))
    return render_template('images_modern.html', current_user=session['user'])

@app.route('/templates')
@log_function
def templates():
        logger.info(f"Templates page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
        if 'user' not in session:
            logger.warning("Unauthorized templates page access")
            return redirect(url_for('login'))
        return render_template('templates_modern.html', current_user=session['user'])

@app.route('/networks')
@log_function
def networks():
        logger.info(f"Networks page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
        if 'user' not in session:
            logger.warning("Unauthorized networks page access")
            return redirect(url_for('login'))
        return render_template('networks_modern.html', current_user=session['user'])

@app.route('/volumes')
@log_function
def volumes():
        logger.info(f"Volumes page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
        if 'user' not in session:
            logger.warning("Unauthorized volumes page access")
            return redirect(url_for('login'))
        return render_template('volumes_modern.html', current_user=session['user'])


@app.route('/login', methods=['GET', 'POST'])
@log_function
def login():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            ip_addr = request.remote_addr
            
            logger.info(f"Login attempt for user: {username} from IP: {ip_addr}")
            
            if username in USERS and USERS[username].check_password(password):
                session['user'] = {'username': username, 'is_admin': USERS[username].is_admin}
                logger.info(f"Successful login for user: {username}")
                pydocker_logger.log_security_event("login_success", user=username, ip=ip_addr)
                
                current_lang = session.get('language', 'de')
                success_msg = translations.t('login_successful', current_lang) if current_lang else 'Erfolgreich angemeldet!'
                flash(success_msg, 'success')
                return redirect(url_for('index'))
            else:
                logger.warning(f"Failed login attempt for user: {username} from IP: {ip_addr}")
                pydocker_logger.log_security_event("login_failed", user=username, ip=ip_addr)
                
                current_lang = session.get('language', 'de')
                error_msg = translations.t('invalid_credentials', current_lang) if current_lang else 'Ungültige Anmeldedaten!'
                flash(error_msg, 'error')
        
        return render_template('login_modern.html')


@app.route('/logout')
@log_function
def logout():
        user = session.get('user', {}).get('username', 'unknown')
        logger.info(f"User logout: {user}")
        pydocker_logger.log_security_event("logout", user=user, ip=request.remote_addr)
        
        session.pop('user', None)
        current_lang = session.get('language', 'de')
        info_msg = translations.t('logout_successful', current_lang) if current_lang else 'Erfolgreich abgemeldet!'
        flash(info_msg, 'info')
        return redirect(url_for('login'))
    
@app.route('/change-password', methods=['GET', 'POST'])
def change_password():
        if 'user' not in session:
            return redirect(url_for('login'))
        
        if request.method == 'POST':
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            username = session['user']['username']
            user = USERS.get(username)
            
            if not user.check_password(current_password):
                flash('Aktuelles Passwort ist falsch!', 'error')
            elif new_password != confirm_password:
                flash('Neue Passwörter stimmen nicht überein!', 'error')
            elif len(new_password) < 6:
                flash('Das neue Passwort muss mindestens 6 Zeichen lang sein!', 'error')
            else:
                user.set_password(new_password)
                flash('Passwort erfolgreich geändert!', 'success')
                return redirect(url_for('index'))
        
        return render_template('change_password_modern.html', current_user=session['user'])
    
@app.route('/logs')
@log_function
def system_logs():
        """System logs page for debugging and monitoring"""
        logger.info(f"Logs page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
        
        if 'user' not in session:
            logger.warning("Unauthorized logs page access")
            return redirect(url_for('login'))
        
        try:
            import os
            from pathlib import Path
            
            log_files = {}
            log_dir = Path("logs")
            
            if log_dir.exists():
                # Main application log
                app_log_file = log_dir / "pydocker.log"
                if app_log_file.exists():
                    with open(app_log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        log_files['application'] = {
                            'name': 'Application Log',
                            'lines': lines[-100:],  # Last 100 lines
                            'size': app_log_file.stat().st_size
                        }
                
                # Error log
                error_log_file = log_dir / "pydocker_errors.log"
                if error_log_file.exists():
                    with open(error_log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        log_files['errors'] = {
                            'name': 'Error Log',
                            'lines': lines[-50:],  # Last 50 lines
                            'size': error_log_file.stat().st_size
                        }
                
                # Docker operations log
                docker_log_file = log_dir / "docker_operations.log"
                if docker_log_file.exists():
                    with open(docker_log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        log_files['docker'] = {
                            'name': 'Docker Operations',
                            'lines': lines[-50:],
                            'size': docker_log_file.stat().st_size
                        }
                
                # Security log
                security_log_file = log_dir / "security.log"
                if security_log_file.exists():
                    with open(security_log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        log_files['security'] = {
                            'name': 'Security Events',
                            'lines': lines[-30:],
                            'size': security_log_file.stat().st_size
                        }
            
            return render_template('logs.html', current_user=session['user'], log_files=log_files)
            
        except Exception as e:
            logger.error(f"Error accessing logs: {e}")
            flash('Fehler beim Laden der Logs', 'error')
            return redirect(url_for('index'))

@app.route('/api/clear-logs', methods=['POST'])
@log_function
def clear_logs():
        """API-Route zum Löschen aller Log-Dateien"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            from pathlib import Path
            
            # Log-Verzeichnis leeren
            logs_dir = Path('logs')
            if logs_dir.exists():
                for log_file in logs_dir.glob('*.log'):
                    try:
                        log_file.unlink()
                        logger.info(f"📝 Log-Datei gelöscht: {log_file.name}")
                    except Exception as e:
                        logger.error(f"❌ Fehler beim Löschen von {log_file.name}: {str(e)}")
            
            security_logger.warning(f"🧹 Logs gelöscht durch: {session['user']['username']}")
            return jsonify({'success': True, 'message': 'Alle Logs wurden erfolgreich gelöscht'})
        
        except Exception as e:
            error_msg = f"Fehler beim Löschen der Logs: {str(e)}"
            logger.error(f"❌ {error_msg}", exc_info=True)
            return jsonify({'success': False, 'error': error_msg}), 500
    
@app.route('/api/stats')
@log_function
def api_stats():
        """API-Endpunkt für Dashboard-Statistiken"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            client = docker.from_env()
            
            # Container-Statistiken
            containers = client.containers.list(all=True)
            running_containers = len([c for c in containers if c.status == 'running'])
            stopped_containers = len([c for c in containers if c.status == 'exited'])
            
            # Image-Statistiken
            images = client.images.list()
            total_images = len(images)
            
            # Berechne Gesamtgröße der Images
            total_size = sum(image.attrs.get('Size', 0) for image in images)
            total_size_gb = round(total_size / (1024**3), 2)
            
            stats = {
                'running_containers': running_containers,
                'stopped_containers': stopped_containers,
                'total_containers': len(containers),
                'total_images': total_images,
                'total_size_gb': total_size_gb,
                'containers_percentage': round((running_containers / max(len(containers), 1)) * 100, 1)
            }
            
            return jsonify({'success': True, 'data': stats})
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Abrufen der Statistiken: {str(e)}", exc_info=True)
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system')
@log_function
def api_system():
        """API-Endpunkt für System-Informationen"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            import psutil
            import platform
            
            client = docker.from_env()
            docker_info = client.info()
            
            system_info = {
                'docker_version': client.version()['Version'],
                'docker_api_version': client.version()['ApiVersion'],
                'os': platform.system(),
                'architecture': platform.machine(),
                'cpu_count': psutil.cpu_count(),
                'memory_total_gb': round(psutil.virtual_memory().total / (1024**3), 2),
                'memory_available_gb': round(psutil.virtual_memory().available / (1024**3), 2),
                'disk_usage_gb': round(psutil.disk_usage('/').used / (1024**3), 2) if platform.system() != 'Windows' else 0,
                'docker_root_dir': docker_info.get('DockerRootDir', 'N/A'),
                'docker_storage_driver': docker_info.get('Driver', 'N/A'),
                'docker_containers_running': docker_info.get('ContainersRunning', 0),
                'docker_containers_stopped': docker_info.get('ContainersStopped', 0),
                'docker_images_count': docker_info.get('Images', 0)
            }
            
            return jsonify({'success': True, 'data': system_info})
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Abrufen der System-Informationen: {str(e)}", exc_info=True)
            return jsonify({'success': False, 'error': str(e)}), 500
    
    # Docker Compose Management Routes
@app.route('/compose')
@log_function
def compose_management():
        """Docker Compose Management Dashboard"""
        if 'user' not in session:
            return redirect(url_for('login'))
        
        compose_files = compose_manager.list_compose_files()
        return render_template('compose_management.html', 
                             current_user=session['user'],
                             compose_files=compose_files)
    
@app.route('/compose/create')
@log_function
def compose_create():
        """Create new compose file"""
        if 'user' not in session:
            return redirect(url_for('login'))
        
        template_type = request.args.get('template', 'web')
        template_content = compose_manager.generate_template(template_type)
        
        return render_template('compose_editor.html',
                             current_user=session['user'],
                             template_content=template_content,
                             template_type=template_type,
                             mode='create')
    
@app.route('/compose/edit/<name>')
@log_function
def compose_edit(name):
        """Edit existing compose file"""
        if 'user' not in session:
            return redirect(url_for('login'))
        
        success, content, message = compose_manager.load_compose_file(name)
        if not success:
            flash(message, 'error')
            return redirect(url_for('compose_management'))
        
        return render_template('compose_editor.html',
                             current_user=session['user'],
                             template_content=content,
                             compose_name=name,
                             mode='edit')
    
@app.route('/compose/save', methods=['POST'])
@log_function
def compose_save():
        """Save compose file"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            name = request.json.get('name')
            content = request.json.get('content')
            
            if not name or not content:
                return jsonify({'success': False, 'error': 'Name und Content erforderlich'}), 400
            
            success, message = compose_manager.save_compose_file(name, content)
            return jsonify({'success': success, 'message': message})
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Speichern der Compose-Datei: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/compose/upload', methods=['POST'])
@log_function
def compose_upload():
        """Upload compose file"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            if 'file' not in request.files:
                return jsonify({'success': False, 'error': 'Keine Datei ausgewählt'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'success': False, 'error': 'Keine Datei ausgewählt'}), 400
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                name = filename.rsplit('.', 1)[0]  # Entferne Dateiendung
                content = file.read().decode('utf-8')
                
                success, message = compose_manager.save_compose_file(name, content)
                return jsonify({'success': success, 'message': message})
            else:
                return jsonify({'success': False, 'error': 'Ungültiger Dateityp. Nur .yml und .yaml erlaubt'}), 400
                
        except Exception as e:
            logger.error(f"❌ Fehler beim Upload der Compose-Datei: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/compose/deploy/<name>', methods=['POST'])
@log_function
def compose_deploy(name):
        """Deploy compose stack"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            success, output, error = compose_manager.deploy_stack(name)
            return jsonify({
                'success': success,
                'output': output,
                'error': error
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Deployen des Stacks: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/compose/stop/<name>', methods=['POST'])
@log_function
def compose_stop(name):
        """Stop compose stack"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            success, output, error = compose_manager.stop_stack(name)
            return jsonify({
                'success': success,
                'output': output,
                'error': error
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Stoppen des Stacks: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/compose/logs/<name>')
@log_function
def compose_logs(name):
        """Get compose stack logs"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            lines = request.args.get('lines', 100, type=int)
            success, output, error = compose_manager.get_stack_logs(name, lines)
            
            return jsonify({
                'success': success,
                'logs': output,
                'error': error
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Abrufen der Stack-Logs: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/compose/delete/<name>', methods=['POST'])
@log_function
def compose_delete(name):
        """Delete compose file"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            success, message = compose_manager.delete_compose_file(name)
            return jsonify({'success': success, 'message': message})
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Löschen der Compose-Datei: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
def allowed_file(filename):
        """Check if file extension is allowed"""
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    
    # Relay Server Management
@app.route('/relay')
@log_function
def relay_management():
        """Relay Server Management Dashboard"""
        if 'user' not in session:
            return redirect(url_for('login'))
        
        return render_template('relay_management.html', current_user=session['user'])
    
@app.route('/api/relay/start', methods=['POST'])
@log_function
def start_relay_server():
        """Start Relay Server"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            import subprocess
            import threading
            
            # Relay Server in separatem Prozess starten
            cmd = [sys.executable, 'start_relay.py', '--host', '0.0.0.0', '--port', '8765']
            
            def run_relay():
                subprocess.run(cmd, capture_output=False)
            
            relay_thread = threading.Thread(target=run_relay, daemon=True)
            relay_thread.start()
            
            logger.info("🔄 Relay Server wird gestartet...")
            return jsonify({'success': True, 'message': 'Relay Server wird gestartet'})
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Starten des Relay Servers: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/api/relay/token')
@log_function
def get_relay_token():
        """Get current relay authentication token"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            from relay_server import DockerRelayServer
            server = DockerRelayServer()
            token = server.generate_token()
            
            return jsonify({
                'success': True,
                'token': token,
                'expires_in': 3600,  # 1 Stunde
                'websocket_url': 'ws://localhost:8765'
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Generieren des Tokens: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
    # Docker Hub Integration Routes
@app.route('/dockerhub')
@log_function
def dockerhub_search():
        """Docker Hub Search Dashboard"""
        if 'user' not in session:
            return redirect(url_for('login'))
        
        # Seite lädt sofort ohne Daten - Background-Loading über AJAX
        return render_template('dockerhub_search.html', 
                             current_user=session['user'])
    
@app.route('/api/dockerhub/popular')
@log_function
def api_dockerhub_popular():
        """API für beliebte Images (Background-Loading)"""
        try:
            popular_images = dockerhub_manager.get_popular_images()
            return jsonify({
                'success': True,
                'images': popular_images
            })
        except Exception as e:
            logger.error(f"Error getting popular images: {e}")
            return jsonify({
                'success': False,
                'error': str(e)
            })

@app.route('/api/dockerhub/categories')
@log_function
def api_dockerhub_categories():
        """API für Kategorien (Background-Loading)"""
        try:
            categories = dockerhub_manager.get_categories()
            return jsonify({
                'success': True,
                'categories': categories
            })
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return jsonify({
                'success': False,
                'error': str(e)
            })
    
@app.route('/api/dockerhub/search')
@log_function
def api_dockerhub_search():
        """API für Docker Hub Suche"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            query = request.args.get('q', '')
            limit = request.args.get('limit', 25, type=int)
            
            if not query:
                return jsonify({'success': False, 'error': 'Suchbegriff erforderlich'}), 400
            
            success, results, message = dockerhub_manager.search_images(query, limit)
            return jsonify({
                'success': success,
                'results': results,
                'message': message
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler bei Docker Hub Suche: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/api/dockerhub/pull', methods=['POST'])
@log_function
def api_dockerhub_pull():
        """API zum Pullen von Docker Hub Images"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            data = request.get_json()
            image_name = data.get('image_name')
            tag = data.get('tag', 'latest')
            
            if not image_name:
                return jsonify({'success': False, 'error': 'Image-Name erforderlich'}), 400
            
            success, output, error = dockerhub_manager.pull_image(image_name, tag)
            return jsonify({
                'success': success,
                'output': output,
                'error': error
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Pullen des Images: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/api/dockerhub/deploy', methods=['POST'])
@log_function
def api_dockerhub_deploy():
        """API zum Deployen von Docker Hub Images"""
        if 'user' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        try:
            data = request.get_json()
            image_name = data.get('image_name')
            tag = data.get('tag', 'latest')
            container_name = data.get('container_name')
            ports = data.get('ports', {})
            environment = data.get('environment', {})
            volumes = data.get('volumes', {})
            
            if not image_name:
                return jsonify({'success': False, 'error': 'Image-Name erforderlich'}), 400
            
            success, container_id, error = dockerhub_manager.deploy_container(
                image_name, tag, container_name, ports, environment, volumes
            )
            
            return jsonify({
                'success': success,
                'container_id': container_id,
                'error': error
            })
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Deployen des Containers: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/bug-report')
def bug_report():
        """Redirect to external bug tracker"""
        return redirect('https://bug.pyengine.de/program/4/submit_bug')
    
@app.route('/settings')
@log_function
def settings():
        """Settings page for language and preferences"""
        logger.info(f"Settings page accessed by user: {session.get('user', {}).get('username', 'unknown')}")
        if 'user' not in session:
            return redirect(url_for('login'))
        return render_template('settings.html', current_user=session['user'])
    
@app.route('/set-language/<language>')
@log_function
def set_language(language):
        """Set user language preference"""
        user = session.get('user', {}).get('username', 'unknown')
        logger.info(f"Language change to {language} requested by user: {user}")
        
        if language in translations.get_languages():
            session['language'] = language
            translations.set_language(language)
            logger.info(f"Language changed to {language} for user: {user}")
            flash(translations.t('language_changed'), 'success')
        else:
            logger.warning(f"Invalid language {language} requested by user: {user}")
            flash('Invalid language selected', 'error')
        
        # Redirect back to referring page or dashboard
        return redirect(request.referrer or url_for('index'))
    
    # API Routen
@app.route('/api/containers')
def api_containers():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            containers = docker_manager.list_containers()
            return jsonify({'success': True, 'containers': containers})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers/<container_id>/start', methods=['POST'])
def api_start_container(container_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.start_container(container_id)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers/<container_id>/stop', methods=['POST'])
def api_stop_container(container_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.stop_container(container_id)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers/<container_id>/logs', methods=['GET'])
def api_container_logs(container_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, logs = docker_manager.get_container_logs(container_id)
            if success:
                return jsonify({'success': True, 'logs': logs})
            else:
                return jsonify({'success': False, 'error': logs})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers/<container_id>/exec', methods=['POST'])
def api_container_exec(container_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            command = data.get('command', '/bin/sh')
            success, result = docker_manager.exec_in_container(container_id, command)
            if success:
                return jsonify({'success': True, 'output': result})
            else:
                return jsonify({'success': False, 'error': result})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers/<container_id>', methods=['DELETE'])
def api_remove_container(container_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.remove_container(container_id, force=True)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    # Volumes API
@app.route('/api/volumes')
def api_volumes():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            volumes = docker_manager.list_volumes()
            return jsonify(volumes)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
@app.route('/api/volumes', methods=['POST'])
def api_create_volume():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            volume_name = data.get('name')
            success, message = docker_manager.create_volume(volume_name)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/volumes/<volume_name>', methods=['DELETE'])
def api_remove_volume(volume_name):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.remove_volume(volume_name)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    # Networks API
@app.route('/api/networks')
def api_networks():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            networks = docker_manager.list_networks()
            return jsonify(networks)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
@app.route('/api/networks', methods=['POST'])
def api_create_network():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            network_name = data.get('name')
            success, message = docker_manager.create_network(network_name)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/networks/<network_name>', methods=['DELETE'])
def api_remove_network(network_name):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.remove_network(network_name)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/containers', methods=['POST'])
def api_create_container():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            container_name = data.get('name')
            image_name = data.get('image')
            ports = data.get('ports', '')
            environment = data.get('environment', '')
            volumes = data.get('volumes', '')
            
            # Port Mapping verarbeiten
            port_bindings = {}
            if ports:
                for port_map in ports.split('\n'):
                    if ':' in port_map:
                        host_port, container_port = port_map.strip().split(':')
                        port_bindings[container_port] = host_port
            
            # Umgebungsvariablen verarbeiten
            env_vars = {}
            if environment:
                for env_var in environment.split('\n'):
                    if '=' in env_var:
                        key, value = env_var.strip().split('=', 1)
                        env_vars[key] = value
            
            # Volume Mounts verarbeiten
            volume_bindings = {}
            if volumes:
                for volume_map in volumes.split('\n'):
                    if ':' in volume_map:
                        host_path, container_path = volume_map.strip().split(':')
                        volume_bindings[host_path] = {'bind': container_path, 'mode': 'rw'}
            
            container = docker_manager.create_container(
                image=image_name,
                name=container_name,
                ports=port_bindings if port_bindings else None,
                environment=env_vars if env_vars else None,
                volumes=volume_bindings if volume_bindings else None
            )
            
            return jsonify({'success': True, 'container_id': container.id})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/images')
def api_images():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            images = docker_manager.list_images()
            return jsonify(images)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
@app.route('/api/images/pull', methods=['POST'])
def api_pull_image():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            image_name = data.get('image')
            if not image_name:
                return jsonify({'success': False, 'error': 'Image-Name ist erforderlich'})
            
            success, message = docker_manager.pull_image(image_name)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/images/<image_id>', methods=['DELETE'])
def api_remove_image(image_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            success, message = docker_manager.remove_image(image_id, force=True)
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/templates')
def api_templates():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        template_list = list(TEMPLATES.values())
        return jsonify({'success': True, 'templates': template_list})
    
@app.route('/api/templates', methods=['POST'])
def api_create_template():
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.json
            template_id = max(TEMPLATES.keys()) + 1 if TEMPLATES else 1
            
            new_template = {
                'id': template_id,
                'name': data.get('name'),
                'description': data.get('description', ''),
                'category': data.get('category'),
                'image': data.get('image'),
                'ports': data.get('ports', ''),
                'environment': data.get('environment', ''),
                'volumes': data.get('volumes', '')
            }
            
            TEMPLATES[template_id] = new_template
            return jsonify({'success': True, 'template': new_template})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/templates/<int:template_id>', methods=['DELETE'])
def api_delete_template(template_id):
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        if template_id in TEMPLATES:
            del TEMPLATES[template_id]
            return jsonify({'success': True, 'message': 'Template gelöscht'})
        else:
            return jsonify({'success': False, 'error': 'Template nicht gefunden'})

@app.route('/api/templates/deploy', methods=['POST'])
@log_function
def api_deploy_template():
        """Deployed ein Template als Container"""
        if 'user' not in session:
            return jsonify({'error': 'Nicht authentifiziert'}), 401
        
        try:
            data = request.get_json()
            template_id = data.get('template_id')
            container_name = data.get('container_name', '')
            
            if template_id not in TEMPLATES:
                return jsonify({'success': False, 'error': 'Template nicht gefunden'})
            
            template = TEMPLATES[template_id]
            
            # Container-Name generieren falls leer
            if not container_name:
                import time
                container_name = f"{template['name'].lower().replace(' ', '_')}-{int(time.time())}"
            
            # Docker Client verwenden
            try:
                client = docker.from_env()
                
                # Ports parsen
                ports = {}
                if template.get('ports'):
                    for port_map in template['ports'].split(','):
                        if ':' in port_map:
                            host_port, container_port = port_map.strip().split(':')
                            ports[container_port] = host_port
                
                # Environment Variables parsen
                environment = {}
                if template.get('environment'):
                    for env_var in template['environment'].split('\n'):
                        if '=' in env_var:
                            key, value = env_var.strip().split('=', 1)
                            environment[key] = value
                
                # Volumes parsen
                volumes = {}
                if template.get('volumes'):
                    for volume_map in template['volumes'].split('\n'):
                        if ':' in volume_map:
                            host_path, container_path = volume_map.strip().split(':', 1)
                            volumes[host_path] = {'bind': container_path, 'mode': 'rw'}
                
                # Container erstellen und starten
                container = client.containers.run(
                    image=template['image'],
                    name=container_name,
                    ports=ports,
                    environment=environment,
                    volumes=volumes,
                    detach=True,
                    restart_policy={"Name": "unless-stopped"}
                )
                
                logger.info(f"✅ Template {template['name']} erfolgreich als Container {container_name} deployed")
                return jsonify({
                    'success': True, 
                    'message': f'Container {container_name} erfolgreich gestartet',
                    'container_id': container.id,
                    'container_name': container_name
                })
                
            except docker.errors.ImageNotFound:
                return jsonify({'success': False, 'error': f'Image {template["image"]} nicht gefunden. Bitte zuerst pullen.'})
            except docker.errors.APIError as e:
                return jsonify({'success': False, 'error': f'Docker API Fehler: {str(e)}'})
            except Exception as e:
                return jsonify({'success': False, 'error': f'Container-Fehler: {str(e)}'})
                
        except Exception as e:
            logger.error(f"❌ Template Deploy Fehler: {e}")
            return jsonify({'success': False, 'error': str(e)})
    
@app.route('/api/status')
def api_status():
        return jsonify({
            'success': True,
            'status': 'online', 
            'timestamp': datetime.now().isoformat()
        })
    
    return app


def main():
    """Hauptfunktion mit erweiterten Netzwerk-Optionen"""
    
    try:
        # Systeminformationen anzeigen
        logger.info("=" * 60)
        logger.info("🐳 PyDocker - Python Docker Interface")
        logger.info("=" * 60)
        logger.info(f"🖥️  Betriebssystem: {system_detector.system}")
        logger.info(f"🏗️  Architektur: {system_detector.architecture}")
        logger.info(f"🐍 Python: {system_detector.python_version}")
        logger.info(f"🌐 Hostname: {socket.gethostname()}")
        logger.info(f"📡 Host: {DEFAULT_HOST} (alle Interfaces)")
        logger.info(f"🔌 Port: {DEFAULT_PORT}")
        logger.info(f"🐛 Debug: {'Aktiviert' if DEBUG_MODE else 'Deaktiviert'}")
        logger.info("=" * 60)
        
        # Flask-App erstellen
        app = create_app()
        
        # Lokale IP-Adressen ermitteln
        local_ips = []
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            local_ips.append(local_ip)
            
            # Alle Netzwerk-Interfaces prüfen
            import subprocess
            if system_detector.system == "Windows":
                result = subprocess.run(['ipconfig'], capture_output=True, text=True)
                for line in result.stdout.split('\n'):
                    if 'IPv4' in line and '192.168.' in line:
                        ip = line.split(':')[-1].strip()
                        if ip not in local_ips:
                            local_ips.append(ip)
            else:
                result = subprocess.run(['hostname', '-I'], capture_output=True, text=True)
                ips = result.stdout.strip().split()
                for ip in ips:
                    if ip.startswith('192.168.') or ip.startswith('10.') or ip.startswith('172.'):
                        if ip not in local_ips:
                            local_ips.append(ip)
        except Exception as e:
            logger.warning(f"Could not determine local IPs: {e}")
            local_ips = ['localhost']
        
        logger.info("🚀 Server wird gestartet...")
        logger.info("📖 Verfügbare Endpunkte:")
        
        # Alle verfügbaren URLs anzeigen
        for ip in local_ips:
            logger.info(f"   - http://{ip}:{DEFAULT_PORT} ({'Lokal' if ip == 'localhost' else 'Netzwerk'})")
        
        logger.info(f"   - http://localhost:{DEFAULT_PORT} (Hauptinterface)")
        logger.info(f"   - http://localhost:{DEFAULT_PORT}/login (Login)")
        logger.info(f"   - http://localhost:{DEFAULT_PORT}/settings (Einstellungen)")
        logger.info(f"   - http://localhost:{DEFAULT_PORT}/bug-report-local (Bug Report)")
        logger.info("=" * 60)
        logger.info("👤 Standard-Login: admin / admin123")
        logger.info("⚠️  WICHTIG: Passwort nach erster Anmeldung ändern!")
        logger.info("🌐 Sprachen: Deutsch, English (umschaltbar in Einstellungen)")
        logger.info("=" * 60)
        
        # Server starten mit erweiterten Optionen
        logger.info("Starting Flask development server...")
        app.run(
            host=DEFAULT_HOST,
            port=DEFAULT_PORT,
            debug=DEBUG_MODE,
            threaded=True,
            use_reloader=False  # Deaktiviert um doppelte Ausgaben zu vermeiden
        )
        
    except KeyboardInterrupt:
        logger.info("🛑 Server wurde durch Benutzer gestoppt")
    except Exception as e:
        logger.error(f"❌ Kritischer Fehler beim Starten des Servers: {str(e)}", exc_info=True)
        sys.exit(1)
        logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()
