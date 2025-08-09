import os
import platform
import subprocess
import psutil
import socket
from typing import Dict, List, Optional, Tuple


class SystemDetector:
    """Erkennt und verwaltet systemspezifische Konfigurationen"""
    
    def __init__(self):
        self.system = platform.system()
        self.architecture = platform.machine()
        self.platform_info = platform.platform()
        self.python_version = platform.python_version()
        
    def get_system_info(self) -> Dict:
        """Gibt detaillierte Systeminformationen zurück"""
        return {
            'system': self.system,
            'architecture': self.architecture,
            'platform': self.platform_info,
            'python_version': self.python_version,
            'hostname': socket.gethostname(),
            'cpu_count': psutil.cpu_count(),
            'memory_gb': round(psutil.virtual_memory().total / (1024**3), 2),
            'is_windows': self.is_windows(),
            'is_linux': self.is_linux(),
            'is_macos': self.is_macos(),
            'shell_type': self.get_shell_type()
        }
    
    def is_windows(self) -> bool:
        """Prüft ob Windows"""
        return self.system == 'Windows'
    
    def is_linux(self) -> bool:
        """Prüft ob Linux (inkl. Ubuntu, CentOS, RHEL, etc.)"""
        return self.system == 'Linux'
    
    def is_macos(self) -> bool:
        """Prüft ob macOS"""
        return self.system == 'Darwin'
    
    def is_unix_like(self) -> bool:
        """Prüft ob Unix-ähnliches System"""
        return self.is_linux() or self.is_macos()
    
    def get_shell_type(self) -> str:
        """Ermittelt den verfügbaren Shell-Typ"""
        if self.is_windows():
            # Prüfe PowerShell Core, PowerShell 5.x, dann CMD
            if self.command_exists('pwsh'):
                return 'pwsh'
            elif self.command_exists('powershell'):
                return 'powershell'
            else:
                return 'cmd'
        else:
            # Unix-like Systeme
            shell = os.environ.get('SHELL', '/bin/sh')
            return os.path.basename(shell)
    
    def command_exists(self, command: str) -> bool:
        """Prüft ob ein Kommando verfügbar ist"""
        try:
            if self.is_windows():
                subprocess.run(['where', command], 
                             capture_output=True, check=True)
            else:
                subprocess.run(['which', command], 
                             capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def get_docker_command(self) -> str:
        """Gibt den korrekten Docker-Befehl für das System zurück"""
        if self.command_exists('docker'):
            return 'docker'
        elif self.is_windows() and self.command_exists('docker.exe'):
            return 'docker.exe'
        else:
            raise RuntimeError("Docker ist nicht installiert oder nicht im PATH")
    
    def get_git_command(self) -> str:
        """Gibt den korrekten Git-Befehl für das System zurück"""
        if self.command_exists('git'):
            return 'git'
        elif self.is_windows() and self.command_exists('git.exe'):
            return 'git.exe'
        else:
            raise RuntimeError("Git ist nicht installiert oder nicht im PATH")
    
    def get_path_separator(self) -> str:
        """Gibt das korrekte Pfad-Trennzeichen zurück"""
        return '\\' if self.is_windows() else '/'
    
    def normalize_path(self, path: str) -> str:
        """Normalisiert Pfade für das aktuelle System"""
        return os.path.normpath(path)
    
    def get_temp_dir(self) -> str:
        """Gibt das temporäre Verzeichnis für das System zurück"""
        if self.is_windows():
            return os.environ.get('TEMP', 'C:\\temp')
        else:
            return '/tmp'
    
    def get_home_dir(self) -> str:
        """Gibt das Home-Verzeichnis des aktuellen Benutzers zurück"""
        return os.path.expanduser('~')
    
    def execute_command(self, command: List[str], cwd: Optional[str] = None, 
                       shell: bool = None) -> Tuple[int, str, str]:
        """
        Führt einen Befehl systemspezifisch aus
        
        Args:
            command: Liste der Befehlsargumente
            cwd: Arbeitsverzeichnis
            shell: Ob Shell verwendet werden soll (auto-detect wenn None)
        
        Returns:
            Tuple von (return_code, stdout, stderr)
        """
        if shell is None:
            shell = self.is_windows()
        
        try:
            result = subprocess.run(
                command,
                cwd=cwd,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=300  # 5 Minuten Timeout
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", "Command timed out after 300 seconds"
        except Exception as e:
            return -1, "", str(e)
    
    def get_docker_host_ip(self) -> str:
        """Ermittelt die Docker Host IP"""
        if self.is_windows():
            # Auf Windows ist es oft localhost oder die Docker Desktop IP
            return 'localhost'
        elif self.is_linux():
            # Auf Linux kann es variieren
            try:
                # Versuche Docker Gateway IP zu finden
                result = subprocess.run(
                    ['docker', 'network', 'inspect', 'bridge'],
                    capture_output=True, text=True
                )
                if result.returncode == 0:
                    import json
                    data = json.loads(result.stdout)
                    if data and len(data) > 0:
                        gateway = data[0].get('IPAM', {}).get('Config', [{}])[0].get('Gateway')
                        if gateway:
                            return gateway
            except:
                pass
            return 'localhost'
        else:
            return 'localhost'
    
    def get_supported_features(self) -> List[str]:
        """Gibt eine Liste der unterstützten Features für das aktuelle System zurück"""
        features = ['docker_management', 'git_deployment', 'system_monitoring']
        
        if self.command_exists(self.get_docker_command()):
            features.append('docker_available')
        
        if self.command_exists(self.get_git_command()):
            features.append('git_available')
        
        if self.is_unix_like():
            features.extend(['unix_permissions', 'symbolic_links'])
        
        if self.is_windows():
            features.extend(['windows_services', 'windows_registry'])
        
        return features


# Globale Instanz für einfachen Zugriff
system_detector = SystemDetector()
