import git
import os
import shutil
import tempfile
from typing import Dict, List, Optional, Tuple
from system_detector import system_detector
import logging


class GitManager:
    """Verwaltet Git-Operationen für Deployment"""
    
    def __init__(self, base_repos_dir: str = None):
        self.base_repos_dir = base_repos_dir or os.path.join(
            system_detector.get_home_dir(), 'docker-interface-repos'
        )
        self.ensure_repos_directory()
        self.logger = logging.getLogger(__name__)
    
    def ensure_repos_directory(self):
        """Stellt sicher, dass das Repository-Verzeichnis existiert"""
        os.makedirs(self.base_repos_dir, exist_ok=True)
    
    def clone_repository(self, repo_url: str, branch: str = 'main', 
                        repo_name: str = None) -> Tuple[bool, str, str]:
        """
        Klont ein Repository
        
        Args:
            repo_url: Git Repository URL
            branch: Branch zum Klonen (default: main)
            repo_name: Name für das lokale Verzeichnis (auto-generiert wenn None)
        
        Returns:
            Tuple von (success, local_path, error_message)
        """
        try:
            if not repo_name:
                repo_name = self._extract_repo_name(repo_url)
            
            local_path = os.path.join(self.base_repos_dir, repo_name)
            
            # Entferne existierendes Verzeichnis falls vorhanden
            if os.path.exists(local_path):
                shutil.rmtree(local_path)
            
            # Klone Repository
            repo = git.Repo.clone_from(
                repo_url, 
                local_path, 
                branch=branch,
                depth=1  # Shallow clone für bessere Performance
            )
            
            self.logger.info(f"Repository erfolgreich geklont: {repo_url} -> {local_path}")
            return True, local_path, ""
            
        except git.exc.GitCommandError as e:
            error_msg = f"Git-Fehler beim Klonen: {str(e)}"
            self.logger.error(error_msg)
            return False, "", error_msg
        except Exception as e:
            error_msg = f"Unbekannter Fehler beim Klonen: {str(e)}"
            self.logger.error(error_msg)
            return False, "", error_msg
    
    def pull_repository(self, repo_path: str) -> Tuple[bool, str]:
        """
        Aktualisiert ein existierendes Repository
        
        Args:
            repo_path: Pfad zum lokalen Repository
        
        Returns:
            Tuple von (success, error_message)
        """
        try:
            repo = git.Repo(repo_path)
            origin = repo.remotes.origin
            origin.pull()
            
            self.logger.info(f"Repository erfolgreich aktualisiert: {repo_path}")
            return True, ""
            
        except git.exc.GitCommandError as e:
            error_msg = f"Git-Fehler beim Pull: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Unbekannter Fehler beim Pull: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def get_repository_info(self, repo_path: str) -> Dict:
        """
        Gibt Informationen über ein Repository zurück
        
        Args:
            repo_path: Pfad zum lokalen Repository
        
        Returns:
            Dictionary mit Repository-Informationen
        """
        try:
            repo = git.Repo(repo_path)
            
            # Aktuelle Branch
            current_branch = repo.active_branch.name
            
            # Remote URL
            remote_url = ""
            if repo.remotes:
                remote_url = repo.remotes.origin.url
            
            # Letzter Commit
            last_commit = repo.head.commit
            
            # Status
            is_dirty = repo.is_dirty()
            untracked_files = repo.untracked_files
            
            return {
                'path': repo_path,
                'current_branch': current_branch,
                'remote_url': remote_url,
                'last_commit': {
                    'hash': last_commit.hexsha[:8],
                    'message': last_commit.message.strip(),
                    'author': str(last_commit.author),
                    'date': last_commit.committed_datetime.isoformat()
                },
                'is_dirty': is_dirty,
                'untracked_files': untracked_files,
                'has_dockerfile': self._has_dockerfile(repo_path),
                'has_docker_compose': self._has_docker_compose(repo_path)
            }
            
        except Exception as e:
            self.logger.error(f"Fehler beim Abrufen der Repository-Info: {str(e)}")
            return {'error': str(e)}
    
    def list_repositories(self) -> List[Dict]:
        """
        Listet alle lokalen Repositories auf
        
        Returns:
            Liste von Repository-Informationen
        """
        repos = []
        
        if not os.path.exists(self.base_repos_dir):
            return repos
        
        for item in os.listdir(self.base_repos_dir):
            item_path = os.path.join(self.base_repos_dir, item)
            if os.path.isdir(item_path):
                git_path = os.path.join(item_path, '.git')
                if os.path.exists(git_path):
                    repo_info = self.get_repository_info(item_path)
                    repos.append(repo_info)
        
        return repos
    
    def delete_repository(self, repo_name: str) -> Tuple[bool, str]:
        """
        Löscht ein lokales Repository
        
        Args:
            repo_name: Name des Repository-Verzeichnisses
        
        Returns:
            Tuple von (success, error_message)
        """
        try:
            repo_path = os.path.join(self.base_repos_dir, repo_name)
            
            if not os.path.exists(repo_path):
                return False, "Repository nicht gefunden"
            
            shutil.rmtree(repo_path)
            self.logger.info(f"Repository gelöscht: {repo_path}")
            return True, ""
            
        except Exception as e:
            error_msg = f"Fehler beim Löschen des Repositories: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def get_branches(self, repo_path: str) -> List[str]:
        """
        Gibt alle verfügbaren Branches eines Repositories zurück
        
        Args:
            repo_path: Pfad zum lokalen Repository
        
        Returns:
            Liste der Branch-Namen
        """
        try:
            repo = git.Repo(repo_path)
            
            # Lokale Branches
            local_branches = [branch.name for branch in repo.branches]
            
            # Remote Branches
            remote_branches = []
            for remote in repo.remotes:
                for ref in remote.refs:
                    branch_name = ref.name.split('/')[-1]
                    if branch_name not in local_branches and branch_name != 'HEAD':
                        remote_branches.append(f"origin/{branch_name}")
            
            return local_branches + remote_branches
            
        except Exception as e:
            self.logger.error(f"Fehler beim Abrufen der Branches: {str(e)}")
            return []
    
    def switch_branch(self, repo_path: str, branch_name: str) -> Tuple[bool, str]:
        """
        Wechselt zu einem anderen Branch
        
        Args:
            repo_path: Pfad zum lokalen Repository
            branch_name: Name des Branches
        
        Returns:
            Tuple von (success, error_message)
        """
        try:
            repo = git.Repo(repo_path)
            
            # Prüfe ob Branch lokal existiert
            if branch_name in [b.name for b in repo.branches]:
                repo.git.checkout(branch_name)
            else:
                # Versuche Remote Branch zu checkouten
                repo.git.checkout('-b', branch_name, f'origin/{branch_name}')
            
            self.logger.info(f"Branch gewechselt zu: {branch_name}")
            return True, ""
            
        except Exception as e:
            error_msg = f"Fehler beim Wechseln des Branches: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def _extract_repo_name(self, repo_url: str) -> str:
        """Extrahiert den Repository-Namen aus der URL"""
        # Entferne .git Extension und nimm den letzten Teil des Pfads
        name = repo_url.rstrip('/').split('/')[-1]
        if name.endswith('.git'):
            name = name[:-4]
        return name
    
    def _has_dockerfile(self, repo_path: str) -> bool:
        """Prüft ob ein Dockerfile im Repository existiert"""
        dockerfile_paths = [
            'Dockerfile',
            'dockerfile',
            'Dockerfile.prod',
            'Dockerfile.dev'
        ]
        
        for dockerfile in dockerfile_paths:
            if os.path.exists(os.path.join(repo_path, dockerfile)):
                return True
        return False
    
    def _has_docker_compose(self, repo_path: str) -> bool:
        """Prüft ob eine docker-compose Datei im Repository existiert"""
        compose_files = [
            'docker-compose.yml',
            'docker-compose.yaml',
            'docker-compose.prod.yml',
            'docker-compose.dev.yml',
            'compose.yml',
            'compose.yaml'
        ]
        
        for compose_file in compose_files:
            if os.path.exists(os.path.join(repo_path, compose_file)):
                return True
        return False
    
    def find_docker_files(self, repo_path: str) -> Dict[str, List[str]]:
        """
        Findet alle Docker-relevanten Dateien in einem Repository
        
        Args:
            repo_path: Pfad zum Repository
        
        Returns:
            Dictionary mit gefundenen Docker-Dateien
        """
        docker_files = {
            'dockerfiles': [],
            'compose_files': [],
            'docker_ignore': []
        }
        
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                file_lower = file.lower()
                file_path = os.path.relpath(os.path.join(root, file), repo_path)
                
                # Dockerfiles
                if (file_lower == 'dockerfile' or 
                    file_lower.startswith('dockerfile.')):
                    docker_files['dockerfiles'].append(file_path)
                
                # Docker Compose Dateien
                elif ('docker-compose' in file_lower or 
                      file_lower in ['compose.yml', 'compose.yaml']):
                    docker_files['compose_files'].append(file_path)
                
                # .dockerignore
                elif file_lower == '.dockerignore':
                    docker_files['docker_ignore'].append(file_path)
        
        return docker_files
