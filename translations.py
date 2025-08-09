# -*- coding: utf-8 -*-
"""
PyDocker Internationalization Module
Provides multi-language support for German and English
"""

class Translations:
    """Translation manager for PyDocker"""
    
    LANGUAGES = {
        'de': 'Deutsch',
        'en': 'English'
    }
    
    TRANSLATIONS = {
        'de': {
            # Navigation
            'dashboard': 'Dashboard',
            'containers': 'Container',
            'images': 'Images',
            'volumes': 'Volumes',
            'networks': 'Netzwerke',
            'templates': 'Templates',
            'bug_report': 'Bug melden',
            'support': 'Support',
            'settings': 'Einstellungen',
            'language': 'Sprache',
            'logout': 'Abmelden',
            'login': 'Anmelden',
            'change_password': 'Passwort ändern',
            
            # Dashboard
            'dashboard_title': 'Dashboard',
            'dashboard_subtitle': 'Übersicht Ihrer Container-Umgebung',
            'running_containers': 'Laufende Container',
            'docker_images': 'Docker Images',
            'networks': 'Netzwerke',
            'volumes': 'Volumes',
            'quick_actions': 'Schnellaktionen',
            'manage_containers': 'Container verwalten',
            'manage_images': 'Images verwalten',
            'manage_networks': 'Netzwerke',
            'manage_templates': 'Templates',
            'recent_containers': 'Aktuelle Container',
            'last_containers': 'Letzte 5 Container',
            'system_info': 'System-Informationen',
            'system_info_loading': 'System-Info wird geladen...',
            
            # Logs
            'system_logs': 'System-Logs',
            'monitor_system_activity': 'Überwachen Sie die Systemaktivität und Debugging-Informationen',
            'log_controls': 'Log-Kontrollen',
            'refresh': 'Aktualisieren',
            'clear_logs': 'Logs löschen',
            'active_log_files': 'Aktive Log-Dateien',
            'total_log_entries': 'Gesamt Log-Einträge',
            'error_entries': 'Fehler-Einträge',
            'total_size_kb': 'Gesamtgröße (KB)',
            'application_log': 'Anwendungs-Log',
            'error_log': 'Fehler-Log',
            'docker_operations': 'Docker-Operationen',
            'security_log': 'Sicherheits-Log',
            'entries': 'Einträge',
            'no_log_entries': 'Keine Log-Einträge gefunden',
            'no_logs_available': 'Keine Logs verfügbar',
            'logs_not_found': 'Log-Dateien wurden nicht gefunden oder sind noch nicht erstellt worden.',
            'confirm_clear_logs': 'Sind Sie sicher, dass Sie alle Logs löschen möchten?',
            'error_clearing_logs': 'Fehler beim Löschen der Logs',
            'bug_tracker': 'Bug Tracker',
            
            # Compose Management
            'compose': 'Compose',
            'compose_management': 'Compose Management',
            'manage_compose_files': 'Verwalten Sie Docker Compose Files und Stacks',
            'new_compose': 'Neue Compose-Datei',
            'upload_compose': 'Compose hochladen',
            'quick_templates': 'Schnelle Templates:',
            'services': 'Services',
            'deploy': 'Deploy',
            'stop': 'Stop',
            'edit': 'Bearbeiten',
            'delete': 'Löschen',
            'no_compose_files': 'Keine Compose-Dateien gefunden',
            'create_first_compose': 'Erstellen Sie Ihre erste Docker Compose-Datei',
            'create_compose': 'Compose-Datei erstellen',
            'drag_drop_files': 'Ziehen Sie Dateien hierher oder klicken Sie zum Auswählen',
            'select_file': 'Datei auswählen',
            'stack_logs': 'Stack Logs',
            'upload_error': 'Upload-Fehler',
            'confirm_deploy': 'Stack deployen?',
            'deploy_error': 'Deploy-Fehler',
            'confirm_stop': 'Stack stoppen?',
            'stop_error': 'Stop-Fehler',
            'no_logs': 'Keine Logs verfügbar',
            'logs_error': 'Logs-Fehler',
            'confirm_delete': 'Compose-Datei löschen? Dies kann nicht rückgängig gemacht werden.',
            'delete_error': 'Lösch-Fehler',
            
            # Compose Editor
            'compose_editor': 'Compose Editor',
            'create_compose': 'Neue Compose-Datei erstellen',
            'edit_compose': 'Compose-Datei bearbeiten',
            'compose_editor_desc': 'Erstellen und bearbeiten Sie Docker Compose-Dateien mit Syntax-Highlighting',
            'editor_tools': 'Editor-Tools',
            'validate': 'Validieren',
            'save': 'Speichern',
            'back': 'Zurück',
            'template_info': 'Template-Informationen',
            'ready_to_deploy': 'Bereit für Deployment',
            'new_compose_file': 'Neue Compose-Datei',
            'file_name': 'Dateiname',
            'enter_file_name': 'Dateiname eingeben',
            'file_name_hint': 'Nur Buchstaben, Zahlen, Bindestriche und Unterstriche erlaubt',
            'validation_success': 'YAML ist gültig!',
            'validation_error': 'YAML-Fehler',
            'name_required': 'Bitte geben Sie einen Dateinamen ein',
            'invalid_name': 'Ungültiger Dateiname. Nur Buchstaben, Zahlen, Bindestriche und Unterstriche erlaubt.',
            'content_required': 'Bitte geben Sie Content ein',
            'invalid_yaml_save': 'YAML ist ungültig. Trotzdem speichern?',
            'save_success': 'Erfolgreich gespeichert!',
            'save_error': 'Speicherfehler',
            
            # Error Messages
            'error_loading_dashboard': 'Fehler beim Laden der Dashboard-Daten',
            'docker_not_running': 'Docker ist nicht erreichbar. Bitte starten Sie Docker.',
            'login_required': 'Anmeldung erforderlich',
            'invalid_credentials': 'Ungültige Anmeldedaten',
            'password_changed': 'Passwort erfolgreich geändert',
            
            # Forms
            'username': 'Benutzername',
            'password': 'Passwort',
            'current_password': 'Aktuelles Passwort',
            'new_password': 'Neues Passwort',
            'confirm_password': 'Passwort bestätigen',
            'save': 'Speichern',
            'cancel': 'Abbrechen',
            
            # Bug Report
            'bug_report_title': 'Bug melden',
            'bug_report_subtitle': 'Helfen Sie uns, PyDocker zu verbessern',
            'system_information': 'System Information',
            'docker_information': 'Docker Information',
            'copy_info': 'Kopieren Sie diese Informationen',
            'bug_tracker_open': 'Bug Tracker öffnen',
            'back_to_dashboard': 'Zurück zum Dashboard',
            
            # Docker Hub
            'dockerhub_search': 'Docker Hub Suche',
            'dockerhub_desc': 'Suchen und deployen Sie Images direkt von Docker Hub',
            'search_images': 'Suchen Sie nach Docker Images...',
            'search_hint': 'z.B. nginx, mysql, python',
            'popular_images': 'Beliebte Images',
            'search_results': 'Suchergebnisse',
            'no_results': 'Keine Ergebnisse gefunden',
            'try_different_search': 'Versuchen Sie einen anderen Suchbegriff',
            'searching_dockerhub': 'Durchsuche Docker Hub...',
            'quick_deploy': 'Schnell Deploy',
            'deploy_container': 'Container deployen',
            'container_name': 'Container-Name',
            'auto_generated': 'Automatisch generiert',
            'ports': 'Ports',
            'port_example': 'z.B. 8080:80, 443:443',
            'environment_vars': 'Umgebungsvariablen',
            'env_example': 'z.B. MYSQL_ROOT_PASSWORD=secret',
            'volumes': 'Volumes',
            'volume_example': 'z.B. /host/path:/container/path',
            'image': 'Image',
            'tag': 'Tag',
            'tags': 'Tags',
            'available_tags': 'Verfügbare Tags:',
            'pull': 'Pull',
            'deploy': 'Deploy',
            'results': 'Ergebnisse',
            'confirm_pull': 'Image pullen?',
            'confirm_quick_deploy': 'Container schnell deployen?',
            'pull_success': 'Image erfolgreich gepullt!',
            'pull_error': 'Pull-Fehler',
            'deploy_success': 'Container erfolgreich deployed!',
            'deploy_error': 'Deploy-Fehler',
            'enter_search_term': 'Bitte geben Sie einen Suchbegriff ein',
            'search_error': 'Suchfehler',
            
            # General
            'version': 'Version',
            'status': 'Status',
            'running': 'Läuft',
            'stopped': 'Gestoppt',
            'error': 'Fehler',
            'success': 'Erfolgreich',
            'warning': 'Warnung',
            'info': 'Information',
            'refresh': 'Aktualisieren',
            'configure_preferences': 'Konfigurieren Sie Ihre Einstellungen',
            'select_language': 'Wählen Sie Ihre bevorzugte Sprache',
            'current_language': 'Aktuelle Sprache',
            'language_changed': 'Sprache erfolgreich geändert',
            'python_version': 'Python Version',
            'platform': 'Platform',
            'hostname': 'Hostname',
            'current_user': 'Aktueller Benutzer',
            'session_language': 'Session-Sprache',
            'login_successful': 'Erfolgreich angemeldet!',
            'logout_successful': 'Erfolgreich abgemeldet!',
        },
        
        'en': {
            # Navigation
            'dashboard': 'Dashboard',
            'containers': 'Containers',
            'images': 'Images',
            'volumes': 'Volumes',
            'networks': 'Networks',
            'templates': 'Templates',
            'bug_report': 'Report Bug',
            'support': 'Support',
            'settings': 'Settings',
            'language': 'Language',
            'logout': 'Logout',
            'login': 'Login',
            'change_password': 'Change Password',
            
            # Logs
            'system_logs': 'System Logs',
            'monitor_system_activity': 'Monitor system activity and debugging information',
            'log_controls': 'Log Controls',
            'refresh': 'Refresh',
            'clear_logs': 'Clear Logs',
            'active_log_files': 'Active Log Files',
            'total_log_entries': 'Total Log Entries',
            'error_entries': 'Error Entries',
            'total_size_kb': 'Total Size (KB)',
            'application_log': 'Application Log',
            'error_log': 'Error Log',
            'docker_operations': 'Docker Operations',
            'security_log': 'Security Log',
            'entries': 'entries',
            'no_log_entries': 'No log entries found',
            'no_logs_available': 'No logs available',
            'logs_not_found': 'Log files were not found or have not been created yet.',
            'confirm_clear_logs': 'Are you sure you want to clear all logs?',
            'error_clearing_logs': 'Error clearing logs',
            'bug_tracker': 'Bug Tracker',
            
            # Compose Management
            'compose': 'Compose',
            'compose_management': 'Compose Management',
            'manage_compose_files': 'Manage Docker Compose files and stacks',
            'new_compose': 'New Compose File',
            'upload_compose': 'Upload Compose',
            'quick_templates': 'Quick Templates:',
            'services': 'Services',
            'deploy': 'Deploy',
            'stop': 'Stop',
            'edit': 'Edit',
            'delete': 'Delete',
            'no_compose_files': 'No compose files found',
            'create_first_compose': 'Create your first Docker Compose file',
            'create_compose': 'Create Compose File',
            'drag_drop_files': 'Drag files here or click to select',
            'select_file': 'Select File',
            'stack_logs': 'Stack Logs',
            'upload_error': 'Upload Error',
            'confirm_deploy': 'Deploy stack?',
            'deploy_error': 'Deploy Error',
            'confirm_stop': 'Stop stack?',
            'stop_error': 'Stop Error',
            'no_logs': 'No logs available',
            'logs_error': 'Logs Error',
            'confirm_delete': 'Delete compose file? This cannot be undone.',
            'delete_error': 'Delete Error',
            
            # Docker Hub
            'dockerhub_search': 'Docker Hub Search',
            'dockerhub_desc': 'Search and deploy images directly from Docker Hub',
            'search_images': 'Search for Docker Images...',
            'search_hint': 'e.g. nginx, mysql, python',
            'popular_images': 'Popular Images',
            'search_results': 'Search Results',
            'no_results': 'No results found',
            'try_different_search': 'Try a different search term',
            'searching_dockerhub': 'Searching Docker Hub...',
            'quick_deploy': 'Quick Deploy',
            'deploy_container': 'Deploy Container',
            'container_name': 'Container Name',
            'auto_generated': 'Auto-generated',
            'ports': 'Ports',
            'port_example': 'e.g. 8080:80, 443:443',
            'environment_vars': 'Environment Variables',
            'env_example': 'e.g. MYSQL_ROOT_PASSWORD=secret',
            'volumes': 'Volumes',
            'volume_example': 'e.g. /host/path:/container/path',
            'image': 'Image',
            'tag': 'Tag',
            'tags': 'Tags',
            'available_tags': 'Available Tags:',
            'pull': 'Pull',
            'deploy': 'Deploy',
            'results': 'Results',
            'confirm_pull': 'Pull image?',
            'confirm_quick_deploy': 'Quick deploy container?',
            'pull_success': 'Image pulled successfully!',
            'pull_error': 'Pull Error',
            'deploy_success': 'Container deployed successfully!',
            'deploy_error': 'Deploy Error',
            'enter_search_term': 'Please enter a search term',
            'search_error': 'Search Error',
            
            # Compose Editor
            'compose_editor': 'Compose Editor',
            'create_compose': 'Create New Compose File',
            'edit_compose': 'Edit Compose File',
            'compose_editor_desc': 'Create and edit Docker Compose files with syntax highlighting',
            'editor_tools': 'Editor Tools',
            'validate': 'Validate',
            'save': 'Save',
            'back': 'Back',
            'template_info': 'Template Information',
            'ready_to_deploy': 'Ready for Deployment',
            'new_compose_file': 'New Compose File',
            'file_name': 'File Name',
            'enter_file_name': 'Enter file name',
            'file_name_hint': 'Only letters, numbers, hyphens and underscores allowed',
            'validation_success': 'YAML is valid!',
            'validation_error': 'YAML Error',
            'name_required': 'Please enter a file name',
            'invalid_name': 'Invalid file name. Only letters, numbers, hyphens and underscores allowed.',
            'content_required': 'Please enter content',
            'invalid_yaml_save': 'YAML is invalid. Save anyway?',
            'save_success': 'Successfully saved!',
            'save_error': 'Save Error',
            
            # Dashboard
            'dashboard_title': 'Dashboard',
            'dashboard_subtitle': 'Overview of your container environment',
            'running_containers': 'Running Containers',
            'docker_images': 'Docker Images',
            'networks': 'Networks',
            'volumes': 'Volumes',
            'quick_actions': 'Quick Actions',
            'manage_containers': 'Manage Containers',
            'manage_images': 'Manage Images',
            'manage_networks': 'Networks',
            'manage_templates': 'Templates',
            'recent_containers': 'Recent Containers',
            'last_containers': 'Last 5 Containers',
            'system_info': 'System Information',
            'system_info_loading': 'System info loading...',
            
            # Error Messages
            'error_loading_dashboard': 'Error loading dashboard data',
            'docker_not_running': 'Docker is not accessible. Please start Docker.',
            'login_required': 'Login required',
            'invalid_credentials': 'Invalid credentials',
            'password_changed': 'Password changed successfully',
            
            # Forms
            'username': 'Username',
            'password': 'Password',
            'current_password': 'Current Password',
            'new_password': 'New Password',
            'confirm_password': 'Confirm Password',
            'save': 'Save',
            'cancel': 'Cancel',
            
            # Bug Report
            'bug_report_title': 'Report Bug',
            'bug_report_subtitle': 'Help us improve PyDocker',
            'system_information': 'System Information',
            'docker_information': 'Docker Information',
            'copy_info': 'Copy this information',
            'bug_tracker_open': 'Open Bug Tracker',
            'back_to_dashboard': 'Back to Dashboard',
            
            # General
            'version': 'Version',
            'status': 'Status',
            'running': 'Running',
            'stopped': 'Stopped',
            'error': 'Error',
            'success': 'Success',
            'warning': 'Warning',
            'info': 'Information',
            'refresh': 'Refresh',
            'configure_preferences': 'Configure your preferences',
            'select_language': 'Select your preferred language',
            'current_language': 'Current language',
            'language_changed': 'Language changed successfully',
            'python_version': 'Python Version',
            'platform': 'Platform',
            'hostname': 'Hostname',
            'current_user': 'Current User',
            'session_language': 'Session Language',
            'login_successful': 'Successfully logged in!',
            'logout_successful': 'Successfully logged out!',
        }
    }
    
    def __init__(self, default_language='de'):
        self.current_language = default_language
    
    def set_language(self, language):
        """Set the current language"""
        if language in self.LANGUAGES:
            self.current_language = language
            return True
        return False
    
    def get_language(self):
        """Get current language"""
        return self.current_language
    
    def get_languages(self):
        """Get available languages"""
        return self.LANGUAGES
    
    def t(self, key, language=None):
        """Translate a key to the current or specified language"""
        lang = language or self.current_language
        return self.TRANSLATIONS.get(lang, {}).get(key, key)
    
    def get_all_translations(self, language=None):
        """Get all translations for a language"""
        lang = language or self.current_language
        return self.TRANSLATIONS.get(lang, {})

# Global instance
translations = Translations()
