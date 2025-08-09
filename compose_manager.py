"""
Docker Compose Manager - Verwaltet Docker Compose Files und Stacks
"""

import os
import yaml
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
from logger_config import get_logger

logger = get_logger(__name__)

class ComposeManager:
    """Manager für Docker Compose Operationen"""
    
    def __init__(self, compose_dir: str = "compose_files"):
        """
        Initialisiert den Compose Manager
        
        Args:
            compose_dir: Verzeichnis für Compose-Dateien
        """
        self.compose_dir = Path(compose_dir)
        self.compose_dir.mkdir(exist_ok=True)
        logger.info(f"🐳 Compose Manager initialisiert: {self.compose_dir}")
    
    def save_compose_file(self, name: str, content: str) -> Tuple[bool, str]:
        """
        Speichert eine Compose-Datei
        
        Args:
            name: Name der Compose-Datei (ohne .yml)
            content: YAML-Content der Compose-Datei
            
        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            # Validiere YAML
            yaml.safe_load(content)
            
            # Speichere Datei
            compose_file = self.compose_dir / f"{name}.yml"
            with open(compose_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"📝 Compose-Datei gespeichert: {compose_file}")
            return True, f"Compose-Datei '{name}.yml' erfolgreich gespeichert"
            
        except yaml.YAMLError as e:
            error_msg = f"Ungültiges YAML-Format: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Speichern: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, error_msg
    
    def load_compose_file(self, name: str) -> Tuple[bool, str, str]:
        """
        Lädt eine Compose-Datei
        
        Args:
            name: Name der Compose-Datei (ohne .yml)
            
        Returns:
            Tuple[bool, str, str]: (Success, Content, Message)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return False, "", f"Compose-Datei '{name}.yml' nicht gefunden"
            
            with open(compose_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"📖 Compose-Datei geladen: {compose_file}")
            return True, content, "Datei erfolgreich geladen"
            
        except Exception as e:
            error_msg = f"Fehler beim Laden: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, "", error_msg
    
    def list_compose_files(self) -> List[Dict[str, any]]:
        """
        Listet alle verfügbaren Compose-Dateien auf
        
        Returns:
            List[Dict]: Liste der Compose-Dateien mit Metadaten
        """
        try:
            compose_files = []
            
            for compose_file in self.compose_dir.glob("*.yml"):
                try:
                    stat = compose_file.stat()
                    
                    # Lade YAML für Service-Info
                    with open(compose_file, 'r', encoding='utf-8') as f:
                        compose_data = yaml.safe_load(f)
                    
                    services = list(compose_data.get('services', {}).keys()) if compose_data else []
                    
                    compose_files.append({
                        'name': compose_file.stem,
                        'filename': compose_file.name,
                        'size': stat.st_size,
                        'modified': stat.st_mtime,
                        'services': services,
                        'service_count': len(services),
                        'status': self.get_stack_status(compose_file.stem)
                    })
                    
                except Exception as e:
                    logger.error(f"❌ Fehler beim Verarbeiten von {compose_file}: {e}")
                    continue
            
            return sorted(compose_files, key=lambda x: x['modified'], reverse=True)
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Auflisten der Compose-Dateien: {e}")
            return []
    
    def deploy_stack(self, name: str) -> Tuple[bool, str, str]:
        """
        Deployed einen Docker Compose Stack
        
        Args:
            name: Name der Compose-Datei (ohne .yml)
            
        Returns:
            Tuple[bool, str, str]: (Success, Output, Error)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return False, "", f"Compose-Datei '{name}.yml' nicht gefunden"
            
            # Docker Compose Up ausführen
            cmd = [
                'docker-compose',
                '-f', str(compose_file),
                '-p', name,  # Project name
                'up', '-d'
            ]
            
            logger.info(f"🚀 Deploying Stack: {name}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.compose_dir
            )
            
            if result.returncode == 0:
                logger.info(f"✅ Stack '{name}' erfolgreich deployed")
                return True, result.stdout, ""
            else:
                logger.error(f"❌ Fehler beim Deployen von Stack '{name}': {result.stderr}")
                return False, result.stdout, result.stderr
                
        except Exception as e:
            error_msg = f"Fehler beim Deployen: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, "", error_msg
    
    def stop_stack(self, name: str) -> Tuple[bool, str, str]:
        """
        Stoppt einen Docker Compose Stack
        
        Args:
            name: Name des Stacks
            
        Returns:
            Tuple[bool, str, str]: (Success, Output, Error)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return False, "", f"Compose-Datei '{name}.yml' nicht gefunden"
            
            cmd = [
                'docker-compose',
                '-f', str(compose_file),
                '-p', name,
                'down'
            ]
            
            logger.info(f"🛑 Stopping Stack: {name}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.compose_dir
            )
            
            if result.returncode == 0:
                logger.info(f"✅ Stack '{name}' erfolgreich gestoppt")
                return True, result.stdout, ""
            else:
                logger.error(f"❌ Fehler beim Stoppen von Stack '{name}': {result.stderr}")
                return False, result.stdout, result.stderr
                
        except Exception as e:
            error_msg = f"Fehler beim Stoppen: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, "", error_msg
    
    def get_stack_status(self, name: str) -> str:
        """
        Ermittelt den Status eines Stacks
        
        Args:
            name: Name des Stacks
            
        Returns:
            str: Status (running, stopped, partial, unknown)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return "unknown"
            
            cmd = [
                'docker-compose',
                '-f', str(compose_file),
                '-p', name,
                'ps', '-q'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.compose_dir
            )
            
            if result.returncode == 0:
                container_ids = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
                
                if not container_ids:
                    return "stopped"
                
                # Prüfe Status der Container
                running_count = 0
                for container_id in container_ids:
                    inspect_result = subprocess.run(
                        ['docker', 'inspect', '-f', '{{.State.Status}}', container_id],
                        capture_output=True,
                        text=True
                    )
                    if inspect_result.returncode == 0 and inspect_result.stdout.strip() == 'running':
                        running_count += 1
                
                if running_count == len(container_ids):
                    return "running"
                elif running_count > 0:
                    return "partial"
                else:
                    return "stopped"
            
            return "unknown"
            
        except Exception as e:
            logger.error(f"❌ Fehler beim Ermitteln des Stack-Status: {e}")
            return "unknown"
    
    def get_stack_logs(self, name: str, lines: int = 100) -> Tuple[bool, str, str]:
        """
        Holt die Logs eines Stacks
        
        Args:
            name: Name des Stacks
            lines: Anzahl der letzten Zeilen
            
        Returns:
            Tuple[bool, str, str]: (Success, Output, Error)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return False, "", f"Compose-Datei '{name}.yml' nicht gefunden"
            
            cmd = [
                'docker-compose',
                '-f', str(compose_file),
                '-p', name,
                'logs', '--tail', str(lines)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.compose_dir
            )
            
            return True, result.stdout, result.stderr
            
        except Exception as e:
            error_msg = f"Fehler beim Abrufen der Logs: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, "", error_msg
    
    def delete_compose_file(self, name: str) -> Tuple[bool, str]:
        """
        Löscht eine Compose-Datei
        
        Args:
            name: Name der Compose-Datei (ohne .yml)
            
        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            compose_file = self.compose_dir / f"{name}.yml"
            if not compose_file.exists():
                return False, f"Compose-Datei '{name}.yml' nicht gefunden"
            
            # Erst Stack stoppen
            self.stop_stack(name)
            
            # Datei löschen
            compose_file.unlink()
            
            logger.info(f"🗑️ Compose-Datei gelöscht: {compose_file}")
            return True, f"Compose-Datei '{name}.yml' erfolgreich gelöscht"
            
        except Exception as e:
            error_msg = f"Fehler beim Löschen: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return False, error_msg
    
    def generate_template(self, template_type: str) -> str:
        """
        Generiert ein Docker Compose Template
        
        Args:
            template_type: Typ des Templates (web, database, monitoring, etc.)
            
        Returns:
            str: YAML-Template
        """
        templates = {
            'web': """version: '3.8'
services:
  web:
    image: nginx:latest
    ports:
      - "80:80"
    volumes:
      - ./html:/usr/share/nginx/html
    restart: unless-stopped
    environment:
      - NGINX_HOST=localhost
    networks:
      - webnet

networks:
  webnet:
    driver: bridge
""",
            'database': """version: '3.8'
services:
  mysql:
    image: mysql:8.0
    ports:
      - "3306:3306"
    environment:
      - MYSQL_ROOT_PASSWORD=rootpassword
      - MYSQL_DATABASE=myapp
      - MYSQL_USER=user
      - MYSQL_PASSWORD=password
    volumes:
      - mysql_data:/var/lib/mysql
    restart: unless-stopped
    networks:
      - dbnet

volumes:
  mysql_data:

networks:
  dbnet:
    driver: bridge
""",
            'monitoring': """version: '3.8'
services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
    restart: unless-stopped
    networks:
      - monitoring

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
    restart: unless-stopped
    networks:
      - monitoring

volumes:
  prometheus_data:
  grafana_data:

networks:
  monitoring:
    driver: bridge
""",
            'wordpress': """version: '3.8'
services:
  wordpress:
    image: wordpress:latest
    ports:
      - "8080:80"
    environment:
      - WORDPRESS_DB_HOST=mysql
      - WORDPRESS_DB_USER=wordpress
      - WORDPRESS_DB_PASSWORD=wordpress
      - WORDPRESS_DB_NAME=wordpress
    volumes:
      - wordpress_data:/var/www/html
    depends_on:
      - mysql
    restart: unless-stopped
    networks:
      - wpnet

  mysql:
    image: mysql:8.0
    environment:
      - MYSQL_ROOT_PASSWORD=rootpassword
      - MYSQL_DATABASE=wordpress
      - MYSQL_USER=wordpress
      - MYSQL_PASSWORD=wordpress
    volumes:
      - mysql_data:/var/lib/mysql
    restart: unless-stopped
    networks:
      - wpnet

volumes:
  wordpress_data:
  mysql_data:

networks:
  wpnet:
    driver: bridge
"""
        }
        
        return templates.get(template_type, templates['web'])
