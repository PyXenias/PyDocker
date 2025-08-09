import docker
import json
import logging
import os
import subprocess
from typing import Dict, List, Optional, Tuple, Any
from system_detector import system_detector


class DockerManager:
    """Verwaltet Docker-Operationen plattformübergreifend"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.client = self._initialize_docker_client()
        
    def _initialize_docker_client(self) -> Optional[docker.DockerClient]:
        """Initialisiert den Docker-Client systemspezifisch"""
        try:
            # Versuche Standard-Docker-Client
            client = docker.from_env()
            
            # Teste Verbindung
            client.ping()
            
            self.logger.info("Docker-Client erfolgreich initialisiert")
            return client
            
        except docker.errors.DockerException as e:
            self.logger.error(f"Docker-Verbindung fehlgeschlagen: {str(e)}")
            
            # Versuche Docker zu starten (Windows)
            if system_detector.is_windows():
                self.logger.info("Versuche Docker Desktop zu starten...")
                if self._try_start_docker_desktop():
                    # Warte kurz und versuche erneut
                    import time
                    time.sleep(5)
                    try:
                        client = docker.from_env()
                        client.ping()
                        self.logger.info("Docker-Client nach Start erfolgreich initialisiert")
                        return client
                    except:
                        pass
            
            return None
        except Exception as e:
            self.logger.error(f"Unbekannter Fehler bei Docker-Initialisierung: {str(e)}")
            return None
    
    def _try_start_docker_desktop(self) -> bool:
        """Versucht Docker Desktop zu starten (Windows)"""
        try:
            # Versuche Docker Desktop über verschiedene Pfade zu starten
            possible_paths = [
                r"C:\Program Files\Docker\Docker\Docker Desktop.exe",
                r"C:\Program Files (x86)\Docker\Docker\Docker Desktop.exe",
                r"C:\Users\%USERNAME%\AppData\Local\Docker\Docker Desktop.exe"
            ]
            
            for path in possible_paths:
                expanded_path = os.path.expandvars(path)
                if os.path.exists(expanded_path):
                    subprocess.Popen([expanded_path], shell=True)
                    self.logger.info(f"Docker Desktop gestartet: {expanded_path}")
                    return True
            
            # Versuche über Windows-Service
            try:
                subprocess.run(['net', 'start', 'com.docker.service'], 
                             capture_output=True, check=True)
                self.logger.info("Docker-Service über net start gestartet")
                return True
            except subprocess.CalledProcessError:
                pass
            
            return False
            
        except Exception as e:
            self.logger.error(f"Fehler beim Starten von Docker Desktop: {str(e)}")
            return False
    
    def is_docker_available(self) -> bool:
        """Prüft ob Docker verfügbar ist"""
        return self.client is not None
    
    def retry_docker_connection(self) -> bool:
        """Versucht Docker-Verbindung erneut herzustellen"""
        self.logger.info("Versuche Docker-Verbindung erneut herzustellen...")
        self.client = self._initialize_docker_client()
        return self.client is not None
    
    def get_docker_status(self) -> Dict:
        """Gibt detaillierten Docker-Status zurück"""
        status = {
            'available': self.is_docker_available(),
            'client_connected': False,
            'daemon_running': False,
            'desktop_running': False,
            'suggestions': []
        }
        
        if self.client:
            try:
                self.client.ping()
                status['client_connected'] = True
                status['daemon_running'] = True
            except:
                status['client_connected'] = False
        
        # Prüfe Docker Desktop (Windows)
        if system_detector.is_windows():
            status['desktop_running'] = self._is_docker_desktop_running()
            if not status['desktop_running']:
                status['suggestions'].append("Docker Desktop starten")
        
        # Prüfe Docker-Service (Linux)
        elif system_detector.is_linux():
            status['daemon_running'] = self._is_docker_daemon_running()
            if not status['daemon_running']:
                status['suggestions'].extend([
                    "sudo systemctl start docker",
                    "sudo service docker start"
                ])
        
        return status
    
    def _is_docker_desktop_running(self) -> bool:
        """Prüft ob Docker Desktop läuft (Windows)"""
        try:
            result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Docker Desktop.exe'],
                                  capture_output=True, text=True)
            return 'Docker Desktop.exe' in result.stdout
        except:
            return False
    
    def _is_docker_daemon_running(self) -> bool:
        """Prüft ob Docker-Daemon läuft (Linux)"""
        try:
            result = subprocess.run(['systemctl', 'is-active', 'docker'],
                                  capture_output=True, text=True)
            return result.returncode == 0 and 'active' in result.stdout
        except:
            try:
                result = subprocess.run(['service', 'docker', 'status'],
                                      capture_output=True, text=True)
                return result.returncode == 0
            except:
                return False
    
    def get_docker_info(self) -> Dict:
        """Gibt Docker-Systeminformationen zurück"""
        if not self.client:
            status = self.get_docker_status()
            return {
                'error': 'Docker nicht verfügbar',
                'status': status,
                'suggestions': status['suggestions']
            }
        
        try:
            info = self.client.info()
            version = self.client.version()
            
            return {
                'version': version.get('Version', 'Unbekannt'),
                'api_version': version.get('ApiVersion', 'Unbekannt'),
                'platform': version.get('Platform', {}).get('Name', 'Unbekannt'),
                'architecture': version.get('Arch', 'Unbekannt'),
                'containers': info.get('Containers', 0),
                'containers_running': info.get('ContainersRunning', 0),
                'containers_paused': info.get('ContainersPaused', 0),
                'containers_stopped': info.get('ContainersStopped', 0),
                'images': info.get('Images', 0),
                'server_version': info.get('ServerVersion', 'Unbekannt'),
                'storage_driver': info.get('Driver', 'Unbekannt'),
                'total_memory': info.get('MemTotal', 0),
                'cpu_count': info.get('NCPU', 0),
                'docker_root_dir': info.get('DockerRootDir', 'Unbekannt'),
                'operating_system': info.get('OperatingSystem', 'Unbekannt'),
                'kernel_version': info.get('KernelVersion', 'Unbekannt'),
                'status': self.get_docker_status()
            }
            
        except Exception as e:
            self.logger.error(f"Fehler beim Abrufen der Docker-Info: {str(e)}")
            return {
                'error': str(e),
                'status': self.get_docker_status()
            }
    
    def list_containers(self, all_containers: bool = True) -> List[Dict]:
        """
        Listet Container auf
        
        Args:
            all_containers: Alle Container oder nur laufende
        
        Returns:
            Liste von Container-Informationen
        """
        if not self.client:
            return []
        
        try:
            containers = self.client.containers.list(all=all_containers)
            
            container_list = []
            for container in containers:
                # Ports formatieren
                ports = {}
                if container.attrs.get('NetworkSettings', {}).get('Ports'):
                    for container_port, host_bindings in container.attrs['NetworkSettings']['Ports'].items():
                        if host_bindings:
                            host_port = host_bindings[0]['HostPort']
                            ports[container_port] = host_port
                
                # Labels abrufen
                labels = container.labels or {}
                
                container_info = {
                    'id': container.id[:12],
                    'name': container.name,
                    'image': container.image.tags[0] if container.image.tags else container.image.id[:12],
                    'status': container.status,
                    'state': container.attrs['State']['Status'],
                    'created': container.attrs['Created'],
                    'ports': ports,
                    'labels': labels,
                    'command': container.attrs.get('Config', {}).get('Cmd', []),
                    'mounts': [
                        {
                            'source': mount.get('Source', ''),
                            'destination': mount.get('Destination', ''),
                            'type': mount.get('Type', '')
                        }
                        for mount in container.attrs.get('Mounts', [])
                    ]
                }
                container_list.append(container_info)
            
            return container_list
            
        except Exception as e:
            self.logger.error(f"Fehler beim Auflisten der Container: {str(e)}")
            return []
    
    def get_container_details(self, container_id: str) -> Optional[Dict]:
        """
        Gibt detaillierte Container-Informationen zurück
        
        Args:
            container_id: Container-ID oder Name
        
        Returns:
            Container-Details oder None
        """
        if not self.client:
            return None
        
        try:
            container = self.client.containers.get(container_id)
            return {
                'id': container.id,
                'name': container.name,
                'image': container.image.tags[0] if container.image.tags else container.image.id,
                'status': container.status,
                'created': container.attrs['Created'],
                'started_at': container.attrs['State'].get('StartedAt', ''),
                'finished_at': container.attrs['State'].get('FinishedAt', ''),
                'exit_code': container.attrs['State'].get('ExitCode', 0),
                'pid': container.attrs['State'].get('Pid', 0),
                'restart_count': container.attrs['RestartCount'],
                'platform': container.attrs.get('Platform', ''),
                'config': container.attrs.get('Config', {}),
                'network_settings': container.attrs.get('NetworkSettings', {}),
                'mounts': container.attrs.get('Mounts', []),
                'env_vars': container.attrs.get('Config', {}).get('Env', [])
            }
            
        except docker.errors.NotFound:
            self.logger.error(f"Container nicht gefunden: {container_id}")
            return None
        except Exception as e:
            self.logger.error(f"Fehler beim Abrufen der Container-Details: {str(e)}")
            return None
    
    def start_container(self, container_id: str) -> Tuple[bool, str]:
        """Startet einen Container"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            container.start()
            self.logger.info(f"Container gestartet: {container_id}")
            return True, "Container erfolgreich gestartet"
            
        except docker.errors.NotFound:
            error_msg = f"Container nicht gefunden: {container_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Starten des Containers: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def stop_container(self, container_id: str, timeout: int = 10) -> Tuple[bool, str]:
        """Stoppt einen Container"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=timeout)
            self.logger.info(f"Container gestoppt: {container_id}")
            return True, "Container erfolgreich gestoppt"
            
        except docker.errors.NotFound:
            error_msg = f"Container nicht gefunden: {container_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Stoppen des Containers: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def restart_container(self, container_id: str, timeout: int = 10) -> Tuple[bool, str]:
        """Startet einen Container neu"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            container.restart(timeout=timeout)
            self.logger.info(f"Container neu gestartet: {container_id}")
            return True, "Container erfolgreich neu gestartet"
            
        except docker.errors.NotFound:
            error_msg = f"Container nicht gefunden: {container_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Neustart des Containers: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def remove_container(self, container_id: str, force: bool = False) -> Tuple[bool, str]:
        """Entfernt einen Container"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            container.remove(force=force)
            self.logger.info(f"Container entfernt: {container_id}")
            return True, "Container erfolgreich entfernt"
            
        except docker.errors.NotFound:
            error_msg = f"Container nicht gefunden: {container_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Entfernen des Containers: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def get_container_logs(self, container_id: str, tail: int = 100) -> Tuple[bool, str]:
        """Holt Container-Logs"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            logs = container.logs(tail=tail, timestamps=True).decode('utf-8')
            return True, logs
            
        except docker.errors.NotFound:
            return False, f"Container nicht gefunden: {container_id}"
        except Exception as e:
            return False, f"Fehler beim Abrufen der Logs: {str(e)}"
    
    def list_images(self) -> List[Dict]:
        """Listet Docker-Images auf"""
        if not self.client:
            return []
        
        try:
            images = self.client.images.list()
            
            image_list = []
            for image in images:
                try:
                    tags = image.tags if hasattr(image, 'tags') and image.tags else ['<none>:<none>']
                    image_id = image.id.split(':')[1][:12] if hasattr(image, 'id') and image.id else 'unknown'
                    
                    # Sicher auf attrs zugreifen
                    attrs = getattr(image, 'attrs', {})
                    created = attrs.get('Created', '')
                    size = attrs.get('Size', 0)
                    virtual_size = attrs.get('VirtualSize', size)
                    config = attrs.get('Config', {})
                    labels = config.get('Labels') if config else {}
                    
                    image_info = {
                        'id': image_id,
                        'tags': tags,
                        'created': created,
                        'size': size,
                        'virtual_size': virtual_size,
                        'labels': labels or {}
                    }
                    image_list.append(image_info)
                except Exception as e:
                    self.logger.warning(f"Fehler beim Verarbeiten eines Images: {str(e)}")
                    continue
            
            return image_list
            
        except Exception as e:
            self.logger.error(f"Fehler beim Auflisten der Images: {str(e)}")
            return []
    
    def build_image(self, path: str, tag: str, dockerfile: str = None) -> Tuple[bool, str, str]:
        """
        Baut ein Docker-Image
        
        Args:
            path: Build-Context-Pfad
            tag: Image-Tag
            dockerfile: Pfad zum Dockerfile (relativ zum Context)
        
        Returns:
            Tuple von (success, image_id, error_message)
        """
        if not self.client:
            return False, "", "Docker nicht verfügbar"
        
        try:
            # Build-Argumente
            build_args = {}
            if dockerfile:
                build_args['dockerfile'] = dockerfile
            
            image, build_logs = self.client.images.build(
                path=path,
                tag=tag,
                rm=True,  # Entferne Zwischenschritte
                **build_args
            )
            
            # Logs zusammenstellen
            log_output = ""
            for log in build_logs:
                if 'stream' in log:
                    log_output += log['stream']
            
            self.logger.info(f"Image erfolgreich gebaut: {tag}")
            return True, image.id, log_output
            
        except docker.errors.BuildError as e:
            error_msg = f"Build-Fehler: {str(e)}"
            self.logger.error(error_msg)
            return False, "", error_msg
        except Exception as e:
            error_msg = f"Unbekannter Fehler beim Image-Build: {str(e)}"
            self.logger.error(error_msg)
            return False, "", error_msg
    
    def run_container(self, image: str, **kwargs) -> Tuple[bool, str, str]:
        """
        Startet einen neuen Container
        
        Args:
            image: Image-Name oder ID
            **kwargs: Zusätzliche Container-Optionen
        
        Returns:
            Tuple von (success, container_id, error_message)
        """
        if not self.client:
            return False, "", "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.run(
                image,
                detach=True,
                **kwargs
            )
            
            self.logger.info(f"Container gestartet: {container.id[:12]}")
            return True, container.id, ""
            
        except docker.errors.ImageNotFound:
            error_msg = f"Image nicht gefunden: {image}"
            self.logger.error(error_msg)
            return False, "", error_msg
        except Exception as e:
            error_msg = f"Fehler beim Starten des Containers: {str(e)}"
            self.logger.error(error_msg)
            return False, "", error_msg
    
    def pull_image(self, image: str) -> Tuple[bool, str]:
        """Lädt ein Image herunter"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            self.client.images.pull(image)
            self.logger.info(f"Image erfolgreich geladen: {image}")
            return True, "Image erfolgreich geladen"
            
        except docker.errors.ImageNotFound:
            error_msg = f"Image nicht gefunden: {image}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Laden des Images: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def remove_image(self, image_id: str, force: bool = False) -> Tuple[bool, str]:
        """Entfernt ein Image"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            self.client.images.remove(image_id, force=force)
            self.logger.info(f"Image entfernt: {image_id}")
            return True, "Image erfolgreich entfernt"
            
        except docker.errors.ImageNotFound:
            error_msg = f"Image nicht gefunden: {image_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Entfernen des Images: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def list_volumes(self) -> List[Dict]:
        """Listet Docker-Volumes auf"""
        if not self.client:
            return []
        
        try:
            volumes = self.client.volumes.list()
            
            volume_list = []
            for volume in volumes:
                try:
                    # Sichere Attribut-Zugriffe
                    attrs = getattr(volume, 'attrs', {})
                    name = getattr(volume, 'name', 'unknown')
                    
                    # Mountpoint Windows/Linux-kompatibel
                    mountpoint = attrs.get('Mountpoint', '')
                    if mountpoint and self.system_info.get('platform', '').lower() == 'windows':
                        # Windows-Pfade normalisieren
                        mountpoint = mountpoint.replace('/', '\\')
                    
                    volume_info = {
                        'name': name,
                        'driver': attrs.get('Driver', 'local'),
                        'mountpoint': mountpoint,
                        'created': attrs.get('CreatedAt', ''),
                        'labels': attrs.get('Labels') or {},
                        'scope': attrs.get('Scope', 'local'),
                        'size': self._get_volume_size(name)
                    }
                    volume_list.append(volume_info)
                except Exception as e:
                    self.logger.warning(f"Fehler beim Verarbeiten eines Volumes: {str(e)}")
                    continue
            
            return volume_list
            
        except Exception as e:
            self.logger.error(f"Fehler beim Auflisten der Volumes: {str(e)}")
            return []

    def _get_volume_size(self, volume_name: str) -> str:
        """Ermittelt die Größe eines Volumes (Windows/Linux-kompatibel)"""
        try:
            if not self.client:
                return "Unknown"
            
            # Versuche über Docker inspect
            volume = self.client.volumes.get(volume_name)
            mountpoint = volume.attrs.get('Mountpoint', '')
            
            if mountpoint and os.path.exists(mountpoint):
                if self.system_info.get('platform', '').lower() == 'windows':
                    # Windows: Verwende PowerShell für Ordnergröße
                    try:
                        result = subprocess.run([
                            'powershell', '-Command',
                            f'(Get-ChildItem -Path "{mountpoint}" -Recurse -Force | Measure-Object -Property Length -Sum).Sum'
                        ], capture_output=True, text=True, timeout=5)
                        
                        if result.returncode == 0 and result.stdout.strip():
                            size_bytes = int(result.stdout.strip())
                            return self._format_size(size_bytes)
                    except:
                        pass
                else:
                    # Linux: Verwende du command
                    try:
                        result = subprocess.run([
                            'du', '-sb', mountpoint
                        ], capture_output=True, text=True, timeout=5)
                        
                        if result.returncode == 0:
                            size_bytes = int(result.stdout.split()[0])
                            return self._format_size(size_bytes)
                    except:
                        pass
            
            return "Unknown"
            
        except Exception as e:
            self.logger.debug(f"Volume-Größe konnte nicht ermittelt werden für {volume_name}: {str(e)}")
            return "Unknown"

    def _format_datetime(self, datetime_str: str) -> str:
        """Formatiert Datetime-Strings für bessere Lesbarkeit"""
        if not datetime_str:
            return ""
        
        try:
            from datetime import datetime
            # Docker verwendet ISO 8601 Format
            if 'T' in datetime_str:
                # Parse ISO format: 2023-01-01T12:00:00.000000000Z
                dt_str = datetime_str.split('.')[0]  # Entferne Nanosekunden
                if dt_str.endswith('Z'):
                    dt_str = dt_str[:-1]  # Entferne Z
                
                dt = datetime.fromisoformat(dt_str)
                return dt.strftime('%d.%m.%Y %H:%M:%S')
            
            return datetime_str
            
        except Exception as e:
            self.logger.debug(f"Datetime-Formatierung fehlgeschlagen: {str(e)}")
            return datetime_str

    def create_volume(self, name: str, driver: str = 'local') -> Tuple[bool, str]:
        """Erstellt ein Volume"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            self.client.volumes.create(name=name, driver=driver)
            self.logger.info(f"Volume erstellt: {name}")
            return True, f"Volume {name} erfolgreich erstellt"
            
        except docker.errors.APIError as e:
            error_msg = f"Fehler beim Erstellen des Volumes: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Unbekannter Fehler beim Erstellen des Volumes: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def remove_volume(self, name: str, force: bool = False) -> Tuple[bool, str]:
        """Entfernt ein Volume"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            volume = self.client.volumes.get(name)
            volume.remove(force=force)
            self.logger.info(f"Volume entfernt: {name}")
            return True, f"Volume {name} erfolgreich entfernt"
            
        except docker.errors.NotFound:
            error_msg = f"Volume nicht gefunden: {name}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Entfernen des Volumes: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def exec_in_container(self, container_id: str, command: str) -> Tuple[bool, str]:
        """Führt einen Befehl in einem Container aus"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            container = self.client.containers.get(container_id)
            result = container.exec_run(command)
            
            output = result.output.decode('utf-8') if result.output else ""
            
            if result.exit_code == 0:
                return True, output
            else:
                return False, f"Befehl fehlgeschlagen (Exit Code: {result.exit_code})\n{output}"
                
        except docker.errors.NotFound:
            error_msg = f"Container nicht gefunden: {container_id}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Ausführen des Befehls: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def list_networks(self) -> List[Dict]:
        """Listet Docker-Netzwerke auf (Windows/Linux-kompatibel)"""
        if not self.client:
            return []
        
        try:
            networks = self.client.networks.list()
            
            network_list = []
            for network in networks:
                try:
                    attrs = getattr(network, 'attrs', {})
                    name = getattr(network, 'name', 'unknown')
                    network_id = getattr(network, 'id', 'unknown')[:12]
                    
                    # Container-Anzahl ermitteln
                    containers = attrs.get('Containers', {})
                    container_count = len(containers) if isinstance(containers, dict) else 0
                    
                    # Netzwerk-Details sammeln
                    network_info = {
                        'name': name,
                        'id': network_id,
                        'driver': attrs.get('Driver', 'bridge'),
                        'scope': attrs.get('Scope', 'local'),
                        'created': self._format_datetime(attrs.get('Created', '')),
                        'containers': container_count,
                        'ipam': attrs.get('IPAM', {}),
                        'subnet': '',
                        'gateway': '',
                        'internal': attrs.get('Internal', False),
                        'attachable': attrs.get('Attachable', False),
                        'ingress': attrs.get('Ingress', False),
                        'options': attrs.get('Options', {}),
                        'labels': attrs.get('Labels', {})
                    }
                    
                    # IPAM-Konfiguration extrahieren
                    ipam = attrs.get('IPAM', {})
                    if ipam and 'Config' in ipam and ipam['Config']:
                        config = ipam['Config'][0] if ipam['Config'] else {}
                        network_info['subnet'] = config.get('Subnet', '')
                        network_info['gateway'] = config.get('Gateway', '')
                    
                    # Verbundene Container-Details
                    connected_containers = []
                    if isinstance(containers, dict):
                        for container_id, container_info in containers.items():
                            connected_containers.append({
                                'id': container_id[:12],
                                'name': container_info.get('Name', 'unknown'),
                                'ipv4': container_info.get('IPv4Address', '').split('/')[0] if container_info.get('IPv4Address') else '',
                                'ipv6': container_info.get('IPv6Address', '').split('/')[0] if container_info.get('IPv6Address') else ''
                            })
                    
                    network_info['connected_containers'] = connected_containers
                    
                    network_list.append(network_info)
                except Exception as e:
                    self.logger.warning(f"Fehler beim Verarbeiten eines Netzwerks: {str(e)}")
                    continue
            
                    network_list.append(network_info)
                except Exception as e:
                    self.logger.warning(f"Fehler beim Verarbeiten eines Netzwerks: {str(e)}")
                    continue
            
            return network_list
            
        except Exception as e:
            self.logger.error(f"Fehler beim Auflisten der Netzwerke: {str(e)}")
            return []
            
        except Exception as e:
            self.logger.error(f"Fehler beim Auflisten der Netzwerke: {str(e)}")
            return []

    def create_network(self, name: str, driver: str = 'bridge') -> Tuple[bool, str]:
        """Erstellt ein Netzwerk"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            self.client.networks.create(name=name, driver=driver)
            self.logger.info(f"Netzwerk erstellt: {name}")
            return True, f"Netzwerk {name} erfolgreich erstellt"
            
        except docker.errors.APIError as e:
            error_msg = f"Fehler beim Erstellen des Netzwerks: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Unbekannter Fehler beim Erstellen des Netzwerks: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def remove_network(self, name: str) -> Tuple[bool, str]:
        """Entfernt ein Netzwerk"""
        if not self.client:
            return False, "Docker nicht verfügbar"
        
        try:
            network = self.client.networks.get(name)
            network.remove()
            self.logger.info(f"Netzwerk entfernt: {name}")
            return True, f"Netzwerk {name} erfolgreich entfernt"
            
        except docker.errors.NotFound:
            error_msg = f"Netzwerk nicht gefunden: {name}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Fehler beim Entfernen des Netzwerks: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
