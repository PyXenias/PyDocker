import subprocess
import os
import platform
import json
from typing import Dict, List, Tuple
from system_detector import system_detector


class DockerDiagnostics:
    """Docker-Diagnosewerkzeug für Problemanalyse"""
    
    def __init__(self):
        self.system = platform.system()
        self.diagnostics = []
    
    def run_full_diagnosis(self) -> Dict:
        """Führt eine vollständige Docker-Diagnose durch"""
        self.diagnostics = []
        
        # Grundlegende Systemprüfungen
        self.check_system_requirements()
        
        # Docker-Installation prüfen
        self.check_docker_installation()
        
        # Docker-Service prüfen
        self.check_docker_service()
        
        # Docker-Konfiguration prüfen
        self.check_docker_configuration()
        
        # Netzwerk und Berechtigungen
        self.check_network_and_permissions()
        
        return {
            'system': self.system,
            'diagnostics': self.diagnostics,
            'summary': self.generate_summary()
        }
    
    def add_diagnostic(self, category: str, test: str, status: str, 
                      message: str, suggestion: str = None):
        """Fügt ein Diagnoseergebnis hinzu"""
        self.diagnostics.append({
            'category': category,
            'test': test,
            'status': status,  # 'pass', 'fail', 'warning', 'info'
            'message': message,
            'suggestion': suggestion
        })
    
    def check_system_requirements(self):
        """Prüft Systemanforderungen"""
        # Architektur prüfen
        arch = platform.machine()
        if arch in ['AMD64', 'x86_64', 'arm64', 'aarch64']:
            self.add_diagnostic('System', 'Architektur', 'pass',
                              f'Unterstützte Architektur: {arch}')
        else:
            self.add_diagnostic('System', 'Architektur', 'warning',
                              f'Möglicherweise nicht unterstützte Architektur: {arch}')
        
        # Betriebssystem prüfen
        if self.system == 'Windows':
            self.check_windows_requirements()
        elif self.system == 'Linux':
            self.check_linux_requirements()
        elif self.system == 'Darwin':
            self.check_macos_requirements()
    
    def check_windows_requirements(self):
        """Windows-spezifische Prüfungen"""
        try:
            # Windows-Version prüfen
            version = platform.release()
            self.add_diagnostic('System', 'Windows Version', 'info',
                              f'Windows {version}')
            
            # WSL2 prüfen (für Docker Desktop)
            try:
                result = subprocess.run(['wsl', '--list', '--verbose'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    self.add_diagnostic('System', 'WSL2', 'pass',
                                      'WSL2 ist verfügbar')
                else:
                    self.add_diagnostic('System', 'WSL2', 'warning',
                                      'WSL2 nicht konfiguriert',
                                      'WSL2 für Docker Desktop installieren')
            except FileNotFoundError:
                self.add_diagnostic('System', 'WSL2', 'fail',
                                  'WSL2 nicht installiert',
                                  'WSL2 für Docker Desktop installieren')
        except Exception as e:
            self.add_diagnostic('System', 'Windows Prüfung', 'fail',
                              f'Fehler bei Windows-Prüfung: {str(e)}')
    
    def check_linux_requirements(self):
        """Linux-spezifische Prüfungen"""
        try:
            # Kernel-Version prüfen
            kernel = platform.release()
            self.add_diagnostic('System', 'Kernel Version', 'info',
                              f'Kernel: {kernel}')
            
            # cgroups prüfen
            if os.path.exists('/sys/fs/cgroup'):
                self.add_diagnostic('System', 'cgroups', 'pass',
                                  'cgroups verfügbar')
            else:
                self.add_diagnostic('System', 'cgroups', 'fail',
                                  'cgroups nicht verfügbar',
                                  'cgroups-Unterstützung aktivieren')
        except Exception as e:
            self.add_diagnostic('System', 'Linux Prüfung', 'fail',
                              f'Fehler bei Linux-Prüfung: {str(e)}')
    
    def check_macos_requirements(self):
        """macOS-spezifische Prüfungen"""
        try:
            version = platform.mac_ver()[0]
            self.add_diagnostic('System', 'macOS Version', 'info',
                              f'macOS {version}')
        except Exception as e:
            self.add_diagnostic('System', 'macOS Prüfung', 'fail',
                              f'Fehler bei macOS-Prüfung: {str(e)}')
    
    def check_docker_installation(self):
        """Prüft Docker-Installation"""
        # Docker-Befehl prüfen
        try:
            result = subprocess.run(['docker', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version = result.stdout.strip()
                self.add_diagnostic('Installation', 'Docker CLI', 'pass',
                                  f'Docker CLI gefunden: {version}')
            else:
                self.add_diagnostic('Installation', 'Docker CLI', 'fail',
                                  'Docker CLI nicht funktionsfähig',
                                  'Docker neu installieren')
        except subprocess.TimeoutExpired:
            self.add_diagnostic('Installation', 'Docker CLI', 'fail',
                              'Docker CLI Timeout',
                              'Docker-Installation prüfen')
        except FileNotFoundError:
            self.add_diagnostic('Installation', 'Docker CLI', 'fail',
                              'Docker CLI nicht gefunden',
                              'Docker installieren und PATH prüfen')
        except Exception as e:
            self.add_diagnostic('Installation', 'Docker CLI', 'fail',
                              f'Docker CLI Fehler: {str(e)}')
        
        # Docker Compose prüfen
        try:
            result = subprocess.run(['docker', 'compose', 'version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self.add_diagnostic('Installation', 'Docker Compose', 'pass',
                                  'Docker Compose verfügbar')
            else:
                self.add_diagnostic('Installation', 'Docker Compose', 'warning',
                                  'Docker Compose nicht verfügbar')
        except:
            self.add_diagnostic('Installation', 'Docker Compose', 'warning',
                              'Docker Compose nicht verfügbar')
    
    def check_docker_service(self):
        """Prüft Docker-Service-Status"""
        if self.system == 'Windows':
            self.check_windows_docker_service()
        elif self.system == 'Linux':
            self.check_linux_docker_service()
        elif self.system == 'Darwin':
            self.check_macos_docker_service()
    
    def check_windows_docker_service(self):
        """Windows Docker-Service prüfen"""
        try:
            # Docker Desktop Prozess prüfen
            result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Docker Desktop.exe'],
                                  capture_output=True, text=True)
            if 'Docker Desktop.exe' in result.stdout:
                self.add_diagnostic('Service', 'Docker Desktop', 'pass',
                                  'Docker Desktop läuft')
            else:
                self.add_diagnostic('Service', 'Docker Desktop', 'fail',
                                  'Docker Desktop läuft nicht',
                                  'Docker Desktop starten')
            
            # Docker-Service prüfen
            result = subprocess.run(['sc', 'query', 'com.docker.service'],
                                  capture_output=True, text=True)
            if 'RUNNING' in result.stdout:
                self.add_diagnostic('Service', 'Docker Service', 'pass',
                                  'Docker-Service läuft')
            elif result.returncode == 0:
                self.add_diagnostic('Service', 'Docker Service', 'fail',
                                  'Docker-Service installiert aber nicht gestartet',
                                  'Docker-Service starten')
            else:
                self.add_diagnostic('Service', 'Docker Service', 'fail',
                                  'Docker-Service nicht installiert',
                                  'Docker Desktop installieren')
        except Exception as e:
            self.add_diagnostic('Service', 'Windows Docker', 'fail',
                              f'Fehler bei Service-Prüfung: {str(e)}')
    
    def check_linux_docker_service(self):
        """Linux Docker-Service prüfen"""
        try:
            # systemd-Service prüfen
            result = subprocess.run(['systemctl', 'is-active', 'docker'],
                                  capture_output=True, text=True)
            if result.returncode == 0 and 'active' in result.stdout:
                self.add_diagnostic('Service', 'Docker Daemon', 'pass',
                                  'Docker-Daemon läuft (systemctl)')
            else:
                # SysV-Service prüfen
                result = subprocess.run(['service', 'docker', 'status'],
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    self.add_diagnostic('Service', 'Docker Daemon', 'pass',
                                      'Docker-Daemon läuft (service)')
                else:
                    self.add_diagnostic('Service', 'Docker Daemon', 'fail',
                                      'Docker-Daemon läuft nicht',
                                      'sudo systemctl start docker')
        except Exception as e:
            self.add_diagnostic('Service', 'Linux Docker', 'fail',
                              f'Fehler bei Service-Prüfung: {str(e)}')
    
    def check_macos_docker_service(self):
        """macOS Docker-Service prüfen"""
        try:
            # Docker Desktop für Mac prüfen
            result = subprocess.run(['pgrep', '-f', 'Docker Desktop'],
                                  capture_output=True, text=True)
            if result.returncode == 0:
                self.add_diagnostic('Service', 'Docker Desktop', 'pass',
                                  'Docker Desktop für Mac läuft')
            else:
                self.add_diagnostic('Service', 'Docker Desktop', 'fail',
                                  'Docker Desktop für Mac läuft nicht',
                                  'Docker Desktop für Mac starten')
        except Exception as e:
            self.add_diagnostic('Service', 'macOS Docker', 'fail',
                              f'Fehler bei Service-Prüfung: {str(e)}')
    
    def check_docker_configuration(self):
        """Prüft Docker-Konfiguration"""
        try:
            # Docker-Info abrufen
            result = subprocess.run(['docker', 'info'], 
                                  capture_output=True, text=True, timeout=15)
            if result.returncode == 0:
                self.add_diagnostic('Configuration', 'Docker Info', 'pass',
                                  'Docker-Daemon erreichbar')
                
                # Parse Docker-Info für weitere Details
                self.parse_docker_info(result.stdout)
            else:
                error_msg = result.stderr.strip()
                self.add_diagnostic('Configuration', 'Docker Info', 'fail',
                                  f'Docker-Daemon nicht erreichbar: {error_msg}',
                                  'Docker-Service starten')
        except subprocess.TimeoutExpired:
            self.add_diagnostic('Configuration', 'Docker Info', 'fail',
                              'Docker-Info Timeout',
                              'Docker-Daemon prüfen')
        except Exception as e:
            self.add_diagnostic('Configuration', 'Docker Info', 'fail',
                              f'Docker-Info Fehler: {str(e)}')
    
    def parse_docker_info(self, docker_info: str):
        """Analysiert Docker-Info-Output"""
        lines = docker_info.split('\n')
        for line in lines:
            line = line.strip()
            if 'Storage Driver:' in line:
                driver = line.split(':', 1)[1].strip()
                self.add_diagnostic('Configuration', 'Storage Driver', 'info',
                                  f'Storage Driver: {driver}')
            elif 'Cgroup Driver:' in line:
                cgroup = line.split(':', 1)[1].strip()
                self.add_diagnostic('Configuration', 'Cgroup Driver', 'info',
                                  f'Cgroup Driver: {cgroup}')
            elif 'Server Version:' in line:
                version = line.split(':', 1)[1].strip()
                self.add_diagnostic('Configuration', 'Server Version', 'info',
                                  f'Docker Server: {version}')
    
    def check_network_and_permissions(self):
        """Prüft Netzwerk und Berechtigungen"""
        # Docker-Socket prüfen (Unix)
        if self.system in ['Linux', 'Darwin']:
            docker_sock = '/var/run/docker.sock'
            if os.path.exists(docker_sock):
                stat = os.stat(docker_sock)
                self.add_diagnostic('Permissions', 'Docker Socket', 'pass',
                                  f'Docker-Socket gefunden: {docker_sock}')
                
                # Berechtigungen prüfen
                if os.access(docker_sock, os.R_OK | os.W_OK):
                    self.add_diagnostic('Permissions', 'Socket Access', 'pass',
                                      'Docker-Socket zugänglich')
                else:
                    self.add_diagnostic('Permissions', 'Socket Access', 'fail',
                                      'Docker-Socket nicht zugänglich',
                                      'Benutzer zur docker-Gruppe hinzufügen')
            else:
                self.add_diagnostic('Permissions', 'Docker Socket', 'fail',
                                  'Docker-Socket nicht gefunden',
                                  'Docker-Daemon starten')
        
        # Grundlegende Netzwerk-Konnektivität
        try:
            result = subprocess.run(['docker', 'network', 'ls'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self.add_diagnostic('Network', 'Network Access', 'pass',
                                  'Docker-Netzwerk zugänglich')
            else:
                self.add_diagnostic('Network', 'Network Access', 'fail',
                                  'Docker-Netzwerk nicht zugänglich')
        except Exception as e:
            self.add_diagnostic('Network', 'Network Access', 'fail',
                              f'Netzwerk-Test fehlgeschlagen: {str(e)}')
    
    def generate_summary(self) -> Dict:
        """Generiert eine Zusammenfassung der Diagnose"""
        total = len(self.diagnostics)
        passed = len([d for d in self.diagnostics if d['status'] == 'pass'])
        failed = len([d for d in self.diagnostics if d['status'] == 'fail'])
        warnings = len([d for d in self.diagnostics if d['status'] == 'warning'])
        
        suggestions = []
        critical_issues = []
        
        for diagnostic in self.diagnostics:
            if diagnostic['status'] == 'fail' and diagnostic['suggestion']:
                critical_issues.append(diagnostic['message'])
                suggestions.append(diagnostic['suggestion'])
        
        return {
            'total_tests': total,
            'passed': passed,
            'failed': failed,
            'warnings': warnings,
            'critical_issues': critical_issues,
            'suggestions': list(set(suggestions))  # Entferne Duplikate
        }
    
    def get_fix_commands(self) -> List[str]:
        """Gibt eine Liste von Fix-Kommandos zurück"""
        commands = []
        
        if self.system == 'Windows':
            commands.extend([
                'Start-Service -Name "com.docker.service"',
                'Start-Process "Docker Desktop"'
            ])
        elif self.system == 'Linux':
            commands.extend([
                'sudo systemctl start docker',
                'sudo systemctl enable docker',
                'sudo usermod -aG docker $USER'
            ])
        elif self.system == 'Darwin':
            commands.extend([
                'open -a Docker'
            ])
        
        return commands


def run_docker_diagnostics() -> Dict:
    """Führt Docker-Diagnose aus und gibt Ergebnis zurück"""
    diagnostics = DockerDiagnostics()
    return diagnostics.run_full_diagnosis()


if __name__ == '__main__':
    # CLI-Ausführung für Debugging
    result = run_docker_diagnostics()
    print(json.dumps(result, indent=2, ensure_ascii=False))
