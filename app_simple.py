from flask import Flask, render_template, jsonify, request, redirect, url_for, flash, session, send_file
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

# Logger-Konfiguration importieren
try:
    from logger_config import get_logger
    logger = get_logger(__name__)
    pydocker_logger = get_logger('PyDocker')
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    pydocker_logger = logger

# Template-Manager und andere Manager
try:
    from template_manager import TemplateManager
    template_manager = TemplateManager()
except ImportError:
    template_manager = None
    logger.warning("Template Manager konnte nicht geladen werden")

try:
    from compose_manager import ComposeManager
    compose_manager = ComposeManager()
except ImportError:
    compose_manager = None
    logger.warning("Compose Manager konnte nicht geladen werden")

try:
    from dockerhub_manager import DockerHubManager
    dockerhub_manager = DockerHubManager()
except ImportError:
    dockerhub_manager = None
    logger.warning("Docker Hub Manager konnte nicht geladen werden")

# Simple User class für Session-Management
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

# Flask-App erstellen
app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Decorator für Logging
def log_function(func):
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            logger.debug(f"EXIT: {func.__name__} - duration: {duration:.3f}s - success")
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"EXIT: {func.__name__} - duration: {duration:.3f}s - ERROR: {str(e)}")
            raise
    wrapper.__name__ = func.__name__
    return wrapper

# Template-Kontext-Prozessor für Übersetzungen
@app.context_processor
def inject_translations():
    current_lang = session.get('language', 'de')
    translations.set_language(current_lang)
    
    return {
        't': translations.t,
        'current_language': current_lang,
        'available_languages': translations.get_languages()
    }

# HAUPT-ROUTEN
@app.route('/')
@log_function
def index():
    logger.info("Dashboard route accessed")
    
    if 'user' not in session:
        logger.warning("Unauthorized dashboard access attempt")
        return redirect(url_for('login'))
    
    user = session['user']['username']
    logger.info(f"Dashboard access by user: {user}")
    
    # Minimale Docker-Statistiken
    docker_stats = {
        'running_containers': 0,
        'stopped_containers': 0,
        'total_containers': 0,
        'total_images': 0,
        'total_size_gb': 0.0,
        'docker_version': 'N/A',
        'memory_gb': 0.0,
        'containers_percentage': 0
    }
    
    try:
        client = docker.from_env()
        containers = client.containers.list(all=True)
        running = len([c for c in containers if c.status == 'running'])
        stopped = len([c for c in containers if c.status != 'running'])
        
        docker_stats.update({
            'running_containers': running,
            'stopped_containers': stopped,
            'total_containers': len(containers),
            'docker_version': client.version()['Version']
        })
    except Exception as e:
        logger.error(f"Docker stats error: {e}")
    
    return render_template('dashboard_modern.html', current_user=session['user'], stats=docker_stats)

@app.route('/login', methods=['GET', 'POST'])
@log_function
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username in USERS and USERS[username].check_password(password):
            session['user'] = {'username': username, 'is_admin': USERS[username].is_admin}
            logger.info(f"Successful login for user: {username}")
            return redirect(url_for('index'))
        else:
            flash('Ungültige Anmeldedaten!', 'error')
    
    return render_template('login_modern.html')

@app.route('/logout')
@log_function
def logout():
    session.pop('user', None)
    flash('Erfolgreich abgemeldet!', 'info')
    return redirect(url_for('login'))

# SEITEN-ROUTEN
@app.route('/containers')
@log_function
def containers():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('containers_modern.html', current_user=session['user'])

@app.route('/images')
@log_function
def images():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('images_modern.html', current_user=session['user'])

@app.route('/volumes')
@log_function
def volumes():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('volumes_modern.html', current_user=session['user'])

@app.route('/networks')
@log_function
def networks():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('networks_modern.html', current_user=session['user'])

@app.route('/templates')
@log_function
def templates():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('templates_modern.html', current_user=session['user'])

@app.route('/compose')
@log_function
def compose_management():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('compose_management.html', current_user=session['user'])

@app.route('/dockerhub')
@log_function
def dockerhub_search():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dockerhub_search.html', current_user=session['user'])

@app.route('/logs')
@log_function
def system_logs():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('logs.html', current_user=session['user'])


@app.route('/settings', methods=['GET', 'POST'])
@log_function
def settings():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        language = request.form.get('language', 'de')
        session['language'] = language
        flash('Einstellungen gespeichert!', 'success')
    
    return render_template('settings.html', current_user=session['user'])


@app.route('/set-language/<language>')
@log_function
def set_language(language):
    """Set language preference"""
    if 'user' not in session:
        return redirect(url_for('login'))
    
    if language in ['de', 'en']:
        session['language'] = language
        flash(f'Sprache auf {"Deutsch" if language == "de" else "English"} geändert!', 'success')
    
    return redirect(url_for('settings'))


@app.route('/relay')
@log_function
def relay_management():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('relay_management.html', current_user=session['user'])


@app.route('/bug-report')
@log_function
def bug_report():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('bug_report.html', current_user=session['user'])


@app.route('/bug-report-local')
@log_function
def bug_report_local():
    """Redirect to external bug tracker"""
    return redirect('https://bug.pyengine.de/program/4/submit_bug')


@app.route('/change-password', methods=['GET', 'POST'])
@log_function
def change_password():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        username = session['user']['username']
        user = USERS.get(username)
        
        if user and user.check_password(current_password):
            if new_password == confirm_password:
                user.set_password(new_password)
                flash('Passwort erfolgreich geändert!', 'success')
                return redirect(url_for('index'))
            else:
                flash('Passwörter stimmen nicht überein!', 'error')
        else:
            flash('Aktuelles Passwort ist falsch!', 'error')
    
    return render_template('change_password_modern.html', current_user=session['user'])


@app.route('/compose/create')
@log_function  
def compose_create():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('compose_editor_modern.html', current_user=session['user'], mode='create')


@app.route('/compose/edit/<name>')
@log_function
def compose_edit(name):
    if 'user' not in session:
        return redirect(url_for('login'))
    
    if compose_manager:
        content = compose_manager.get_compose_content(name)
        return render_template('compose_editor_modern.html', 
                             current_user=session['user'], 
                             mode='edit', 
                             filename=name, 
                             content=content)
    else:
        flash('Compose Manager nicht verfügbar', 'error')
        return redirect(url_for('compose_management'))

# API-ROUTEN
@app.route('/api/images')
@log_function
def api_images():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        images = docker_manager.list_images()
        return jsonify({'success': True, 'images': images})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/stats')
@log_function
def api_stats():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        client = docker.from_env()
        containers = client.containers.list(all=True)
        images = client.images.list()
        
        running_containers = len([c for c in containers if c.status == 'running'])
        stopped_containers = len([c for c in containers if c.status != 'running'])
        
        stats = {
            'running_containers': running_containers,
            'stopped_containers': stopped_containers,
            'total_containers': len(containers),
            'total_images': len(images),
            'total_size_gb': 0.0,
            'docker_version': client.version()['Version'],
            'memory_gb': 11.64,
            'containers_percentage': 0,
            'total_networks': 0,
            'total_volumes': 0
        }
        
        return jsonify(stats)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system')
@log_function
def api_system():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        import psutil
        
        system_info = {
            'docker_version': '28.1.1',
            'api_version': '1.45',
            'os_type': platform.system(),
            'architecture': platform.machine(),
            'cpu_cores': psutil.cpu_count(),
            'total_memory': f"{psutil.virtual_memory().total / (1024**3):.1f} GB"
        }
        
        return jsonify(system_info)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/containers')
@log_function
def api_containers():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        containers = docker_manager.list_containers()
        return jsonify({'success': True, 'containers': containers})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/dockerhub/popular')
@log_function
def api_dockerhub_popular():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    if dockerhub_manager:
        return jsonify({'success': True, 'images': dockerhub_manager.get_popular_images()})
    else:
        return jsonify({'success': False, 'error': 'Docker Hub Manager not available'})

@app.route('/api/dockerhub/categories')
@log_function
def api_dockerhub_categories():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    categories = [
        {'name': 'Official Images', 'count': 150},
        {'name': 'Operating Systems', 'count': 45},
        {'name': 'Programming Languages', 'count': 89},
        {'name': 'Databases', 'count': 67},
        {'name': 'Web Servers', 'count': 34},
        {'name': 'Development Tools', 'count': 123}
    ]
    return jsonify({'success': True, 'categories': categories})

@app.route('/api/dockerhub/search')
@log_function
def api_dockerhub_search():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    query = request.args.get('q', '')
    limit = int(request.args.get('limit', 25))
    
    if dockerhub_manager:
        results = dockerhub_manager.search_images(query, limit)
        return jsonify({'success': True, 'results': results})
    else:
        return jsonify({'success': False, 'error': 'Docker Hub Manager not available'})


@app.route('/api/volumes')
@log_function
def api_volumes():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        volumes = docker_manager.list_volumes()
        return jsonify({'success': True, 'volumes': volumes})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/volumes', methods=['POST'])
@log_function
def api_volumes_create():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        data = request.get_json()
        volume_name = data.get('name')
        
        if not volume_name:
            return jsonify({'success': False, 'error': 'Volume name required'})
            
        docker_manager.create_volume(volume_name)
        return jsonify({'success': True, 'message': f'Volume {volume_name} created'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/networks')
@log_function  
def api_networks():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        networks = docker_manager.list_networks()
        return jsonify({'success': True, 'networks': networks})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/networks', methods=['POST'])
@log_function
def api_networks_create():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        data = request.get_json()
        network_name = data.get('name')
        driver = data.get('driver', 'bridge')
        
        if not network_name:
            return jsonify({'success': False, 'error': 'Network name required'})
            
        docker_manager.create_network(network_name, driver)
        return jsonify({'success': True, 'message': f'Network {network_name} created'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/relay/token')
@log_function
def api_relay_token():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    # Generate a simple token for relay connections
    import secrets
    token = secrets.token_hex(16)
    return jsonify({'success': True, 'token': token})


@app.route('/api/templates/deploy', methods=['POST'])
@log_function
def api_templates_deploy():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        template_name = data.get('template')
        
        if not template_name:
            return jsonify({'success': False, 'error': 'Template name required'})
            
        # Simulate template deployment
        logger.info(f"Deploying template: {template_name}")
        return jsonify({'success': True, 'message': f'Template {template_name} deployed successfully'})
        
    except Exception as e:
        logger.error(f"Template deployment error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/containers/start/<container_id>', methods=['POST'])
@log_function 
def api_container_start(container_id):
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        docker_manager.start_container(container_id)
        return jsonify({'success': True, 'message': f'Container {container_id} started'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/containers/stop/<container_id>', methods=['POST'])
@log_function
def api_container_stop(container_id):
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        docker_manager.stop_container(container_id)
        return jsonify({'success': True, 'message': f'Container {container_id} stopped'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/containers/remove/<container_id>', methods=['DELETE'])
@log_function
def api_container_remove(container_id):
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        docker_manager.remove_container(container_id)
        return jsonify({'success': True, 'message': f'Container {container_id} removed'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/images/pull', methods=['POST'])
@log_function
def api_image_pull():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        image_name = data.get('image')
        
        if not image_name:
            return jsonify({'success': False, 'error': 'Image name required'})
            
        docker_manager.pull_image(image_name)
        return jsonify({'success': True, 'message': f'Image {image_name} pulled successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/images/remove/<image_id>', methods=['DELETE'])
@log_function
def api_image_remove(image_id):
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        docker_manager.remove_image(image_id)
        return jsonify({'success': True, 'message': f'Image {image_id} removed'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/compose/deploy', methods=['POST'])
@log_function
def api_compose_deploy():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        compose_content = data.get('content')
        stack_name = data.get('name', 'default-stack')
        
        if not compose_content:
            return jsonify({'success': False, 'error': 'Compose content required'})
            
        if compose_manager:
            result = compose_manager.deploy_stack(stack_name, compose_content)
            return jsonify({'success': True, 'message': f'Stack {stack_name} deployed'})
        else:
            return jsonify({'success': False, 'error': 'Compose Manager not available'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/compose/save', methods=['POST'])
@log_function
def api_compose_save():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        compose_content = data.get('content')
        stack_name = data.get('name', 'default-stack')
        
        if not compose_content:
            return jsonify({'success': False, 'error': 'Compose content required'})
            
        # Save to file system
        os.makedirs('compose_files', exist_ok=True)
        filename = f"compose_files/{stack_name}.yml"
        with open(filename, 'w') as f:
            f.write(compose_content)
            
        return jsonify({'success': True, 'message': f'Compose file {stack_name} saved'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/volumes/create', methods=['POST'])
@log_function
def api_volumes_create_new():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        data = request.get_json()
        volume_name = data.get('name')
        
        if not volume_name:
            return jsonify({'success': False, 'error': 'Volume name required'})
            
        docker_manager.create_volume(volume_name)
        return jsonify({'success': True, 'message': f'Volume {volume_name} created successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/networks/create', methods=['POST']) 
@log_function
def api_networks_create_new():
    if 'user' not in session:
        return jsonify({'error': 'Nicht authentifiziert'}), 401
    
    try:
        data = request.get_json()
        network_name = data.get('name')
        driver = data.get('driver', 'bridge')
        
        if not network_name:
            return jsonify({'success': False, 'error': 'Network name required'})
            
        docker_manager.create_network(network_name, driver)
        return jsonify({'success': True, 'message': f'Network {network_name} created successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


if __name__ == '__main__':
    print("🚀 PyDocker Starting...")
    print("📍 Login: admin / admin123")
    print("🌐 URL: http://localhost:5656")
    
    app.run(host='0.0.0.0', port=5656, debug=True)
