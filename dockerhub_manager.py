from logger_config import get_logger
import docker
import requests
from typing import Dict, List, Tuple

logger = get_logger(__name__)

class DockerHubManager:
    def __init__(self):
        self.search_url = "https://index.docker.io/v1/search"
        self.docker_client = docker.from_env()
        logger.info("Docker Hub Manager initialisiert")
    
    def search_images(self, query: str, limit: int = 25):
        try:
            params = {"q": query, "n": limit}
            response = requests.get(self.search_url, params=params, timeout=5)
            data = response.json()
            results = []
            for item in data.get("results", []):
                result = {
                    "name": item.get("name", ""),
                    "description": item.get("description", "")[:100],
                    "stars": item.get("star_count", 0),
                    "pulls": item.get("pull_count", 0),
                    "official": item.get("is_official", False),
                    "automated": item.get("is_automated", False),
                    "hub_url": f"https://hub.docker.com/r/{item.get('name', '')}",
                    "tags": ["latest"],
                    "size": None
                }
                results.append(result)
            return True, results, f"{len(results)} gefunden"
        except Exception as e:
            return False, [], str(e)
    
    def get_popular_images(self):
        return [
            {"name": "nginx", "description": "Web server", "stars": 15000, "pulls": "1B+", "official": True},
            {"name": "mysql", "description": "Database", "stars": 12000, "pulls": "1B+", "official": True},
            {"name": "python", "description": "Runtime", "stars": 8000, "pulls": "1B+", "official": True},
            {"name": "redis", "description": "Cache", "stars": 10000, "pulls": "1B+", "official": True}
        ]
    
    def get_categories(self):
        return {
            "Web Server": ["nginx", "apache"],
            "Datenbanken": ["mysql", "postgres", "redis"],
            "Entwicklung": ["node", "python", "java"]
        }
    
    def pull_image(self, image_name, tag="latest"):
        try:
            image = self.docker_client.images.pull(image_name, tag=tag)
            return True, image.id, ""
        except Exception as e:
            return False, "", str(e)
    
    def deploy_container(self, image_name, tag="latest", container_name=None, ports=None, environment=None, volumes=None):
        try:
            if not container_name:
                import time
                container_name = f"{image_name.replace('/', '_')}-{int(time.time())}"
            
            container = self.docker_client.containers.run(
                image=f"{image_name}:{tag}",
                name=container_name,
                ports=ports or {},
                environment=environment or {},
                volumes=volumes or {},
                detach=True,
                restart_policy={"Name": "unless-stopped"}
            )
            return True, container.id, ""
        except Exception as e:
            return False, "", str(e)
