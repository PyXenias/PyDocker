"""
Docker Relay Server - Ermöglicht sichere Fernverwaltung von Docker Containern
"""

import asyncio
import websockets
import json
import ssl
import logging
import docker
from pathlib import Path
from typing import Dict, Set, Optional
import hashlib
import hmac
import time
from dataclasses import dataclass
from logger_config import get_logger

logger = get_logger(__name__)

@dataclass
class RelayClient:
    """Repräsentiert einen verbundenen Client"""
    websocket: any
    client_id: str
    authenticated: bool = False
    permissions: Set[str] = None
    last_activity: float = 0
    
    def __post_init__(self):
        if self.permissions is None:
            self.permissions = set()
        self.last_activity = time.time()

class DockerRelayServer:
    """WebSocket-basierter Relay Server für Docker-Operationen"""
    
    def __init__(self, 
                 host: str = "0.0.0.0", 
                 port: int = 8765,
                 secret_key: str = None,
                 ssl_context: ssl.SSLContext = None):
        """
        Initialisiert den Relay Server
        
        Args:
            host: Server-Host
            port: Server-Port  
            secret_key: Geheimer Schlüssel für Authentifizierung
            ssl_context: SSL-Kontext für sichere Verbindungen
        """
        self.host = host
        self.port = port
        self.secret_key = secret_key or "default_secret_change_me"
        self.ssl_context = ssl_context
        self.clients: Dict[str, RelayClient] = {}
        self.docker_client = docker.from_env()
        
        logger.info(f"🔄 Docker Relay Server initialisiert: {host}:{port}")
    
    async def register_client(self, websocket, path):
        """Registriert einen neuen Client"""
        try:
            client_id = self.generate_client_id(websocket)
            client = RelayClient(
                websocket=websocket,
                client_id=client_id
            )
            
            self.clients[client_id] = client
            logger.info(f"📱 Client verbunden: {client_id}")
            
            # Begrüßungsnachricht senden
            await self.send_message(client, {
                'type': 'welcome',
                'client_id': client_id,
                'server_info': {
                    'version': '1.0.0',
                    'capabilities': ['containers', 'images', 'logs', 'stats']
                }
            })
            
            # Client-Handler starten
            await self.handle_client(client)
            
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"📱 Client getrennt: {client_id}")
        except Exception as e:
            logger.error(f"❌ Fehler bei Client-Registrierung: {e}")
        finally:
            if client_id in self.clients:
                del self.clients[client_id]
    
    async def handle_client(self, client: RelayClient):
        """Behandelt Nachrichten von einem Client"""
        try:
            async for message in client.websocket:
                client.last_activity = time.time()
                
                try:
                    data = json.loads(message)
                    await self.process_message(client, data)
                except json.JSONDecodeError:
                    await self.send_error(client, "Ungültiges JSON-Format")
                except Exception as e:
                    await self.send_error(client, f"Fehler bei Nachrichtenverarbeitung: {str(e)}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"📱 Client getrennt: {client.client_id}")
        except Exception as e:
            logger.error(f"❌ Fehler bei Client-Behandlung: {e}")
    
    async def process_message(self, client: RelayClient, data: Dict):
        """Verarbeitet eine Nachricht vom Client"""
        message_type = data.get('type')
        
        # Authentifizierung prüfen (außer für auth-Nachrichten)
        if message_type != 'auth' and not client.authenticated:
            await self.send_error(client, "Authentifizierung erforderlich")
            return
        
        # Nachrichtentypen verarbeiten
        if message_type == 'auth':
            await self.handle_auth(client, data)
        elif message_type == 'list_containers':
            await self.handle_list_containers(client, data)
        elif message_type == 'container_action':
            await self.handle_container_action(client, data)
        elif message_type == 'list_images':
            await self.handle_list_images(client, data)
        elif message_type == 'get_logs':
            await self.handle_get_logs(client, data)
        elif message_type == 'get_stats':
            await self.handle_get_stats(client, data)
        elif message_type == 'ping':
            await self.send_message(client, {'type': 'pong', 'timestamp': time.time()})
        else:
            await self.send_error(client, f"Unbekannter Nachrichtentyp: {message_type}")
    
    async def handle_auth(self, client: RelayClient, data: Dict):
        """Behandelt Authentifizierung"""
        try:
            token = data.get('token')
            permissions = data.get('permissions', [])
            
            if self.verify_token(token):
                client.authenticated = True
                client.permissions = set(permissions)
                
                await self.send_message(client, {
                    'type': 'auth_success',
                    'permissions': list(client.permissions)
                })
                
                logger.info(f"🔐 Client authentifiziert: {client.client_id}")
            else:
                await self.send_error(client, "Authentifizierung fehlgeschlagen")
                
        except Exception as e:
            await self.send_error(client, f"Authentifizierungsfehler: {str(e)}")
    
    async def handle_list_containers(self, client: RelayClient, data: Dict):
        """Listet Container auf"""
        try:
            if 'containers' not in client.permissions:
                await self.send_error(client, "Keine Berechtigung für Container-Operationen")
                return
            
            containers = self.docker_client.containers.list(all=True)
            container_list = []
            
            for container in containers:
                container_list.append({
                    'id': container.id[:12],
                    'name': container.name,
                    'status': container.status,
                    'image': container.image.tags[0] if container.image.tags else container.image.id[:12],
                    'created': container.attrs['Created'],
                    'ports': self.format_ports(container.ports)
                })
            
            await self.send_message(client, {
                'type': 'containers_list',
                'data': container_list
            })
            
        except Exception as e:
            await self.send_error(client, f"Fehler beim Auflisten der Container: {str(e)}")
    
    async def handle_container_action(self, client: RelayClient, data: Dict):
        """Führt Container-Aktionen aus"""
        try:
            if 'containers' not in client.permissions:
                await self.send_error(client, "Keine Berechtigung für Container-Operationen")
                return
            
            container_id = data.get('container_id')
            action = data.get('action')
            
            if not container_id or not action:
                await self.send_error(client, "Container-ID und Aktion erforderlich")
                return
            
            container = self.docker_client.containers.get(container_id)
            
            if action == 'start':
                container.start()
                message = f"Container {container.name} gestartet"
            elif action == 'stop':
                container.stop()
                message = f"Container {container.name} gestoppt"
            elif action == 'restart':
                container.restart()
                message = f"Container {container.name} neu gestartet"
            elif action == 'remove':
                container.remove(force=True)
                message = f"Container {container.name} entfernt"
            else:
                await self.send_error(client, f"Unbekannte Aktion: {action}")
                return
            
            await self.send_message(client, {
                'type': 'action_success',
                'message': message,
                'container_id': container_id,
                'action': action
            })
            
            logger.info(f"🐳 Container-Aktion ausgeführt: {action} auf {container_id}")
            
        except docker.errors.NotFound:
            await self.send_error(client, f"Container {container_id} nicht gefunden")
        except Exception as e:
            await self.send_error(client, f"Fehler bei Container-Aktion: {str(e)}")
    
    async def handle_list_images(self, client: RelayClient, data: Dict):
        """Listet Images auf"""
        try:
            if 'images' not in client.permissions:
                await self.send_error(client, "Keine Berechtigung für Image-Operationen")
                return
            
            images = self.docker_client.images.list()
            image_list = []
            
            for image in images:
                image_list.append({
                    'id': image.id[:12],
                    'tags': image.tags,
                    'size': image.attrs.get('Size', 0),
                    'created': image.attrs.get('Created', ''),
                })
            
            await self.send_message(client, {
                'type': 'images_list',
                'data': image_list
            })
            
        except Exception as e:
            await self.send_error(client, f"Fehler beim Auflisten der Images: {str(e)}")
    
    async def handle_get_logs(self, client: RelayClient, data: Dict):
        """Holt Container-Logs"""
        try:
            if 'logs' not in client.permissions:
                await self.send_error(client, "Keine Berechtigung für Log-Operationen")
                return
            
            container_id = data.get('container_id')
            lines = data.get('lines', 100)
            
            if not container_id:
                await self.send_error(client, "Container-ID erforderlich")
                return
            
            container = self.docker_client.containers.get(container_id)
            logs = container.logs(tail=lines, timestamps=True).decode('utf-8')
            
            await self.send_message(client, {
                'type': 'container_logs',
                'container_id': container_id,
                'logs': logs
            })
            
        except docker.errors.NotFound:
            await self.send_error(client, f"Container {container_id} nicht gefunden")
        except Exception as e:
            await self.send_error(client, f"Fehler beim Abrufen der Logs: {str(e)}")
    
    async def handle_get_stats(self, client: RelayClient, data: Dict):
        """Holt System-Statistiken"""
        try:
            if 'stats' not in client.permissions:
                await self.send_error(client, "Keine Berechtigung für Statistiken")
                return
            
            # Docker-Statistiken
            containers = self.docker_client.containers.list(all=True)
            running_containers = len([c for c in containers if c.status == 'running'])
            
            images = self.docker_client.images.list()
            total_images = len(images)
            
            stats = {
                'containers': {
                    'total': len(containers),
                    'running': running_containers,
                    'stopped': len(containers) - running_containers
                },
                'images': {
                    'total': total_images
                },
                'timestamp': time.time()
            }
            
            await self.send_message(client, {
                'type': 'system_stats',
                'data': stats
            })
            
        except Exception as e:
            await self.send_error(client, f"Fehler beim Abrufen der Statistiken: {str(e)}")
    
    def verify_token(self, token: str) -> bool:
        """Verifiziert ein Authentifizierungs-Token"""
        try:
            # Einfache HMAC-basierte Token-Verifikation
            expected_token = self.generate_token()
            return hmac.compare_digest(token, expected_token)
        except Exception:
            return False
    
    def generate_token(self) -> str:
        """Generiert ein Authentifizierungs-Token"""
        timestamp = str(int(time.time() // 3600))  # Stündlich wechselnder Token
        message = f"pydocker_relay_{timestamp}"
        return hmac.new(
            self.secret_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
    
    def generate_client_id(self, websocket) -> str:
        """Generiert eine Client-ID"""
        return hashlib.md5(f"{websocket.remote_address}_{time.time()}".encode()).hexdigest()[:8]
    
    def format_ports(self, ports: Dict) -> Dict:
        """Formatiert Port-Mapping für die Ausgabe"""
        formatted = {}
        for private_port, public_ports in ports.items():
            if public_ports:
                formatted[private_port] = public_ports[0]['HostPort']
        return formatted
    
    async def send_message(self, client: RelayClient, message: Dict):
        """Sendet eine Nachricht an einen Client"""
        try:
            await client.websocket.send(json.dumps(message))
        except Exception as e:
            logger.error(f"❌ Fehler beim Senden der Nachricht: {e}")
    
    async def send_error(self, client: RelayClient, error_message: str):
        """Sendet eine Fehlernachricht an einen Client"""
        await self.send_message(client, {
            'type': 'error',
            'message': error_message,
            'timestamp': time.time()
        })
    
    async def broadcast_message(self, message: Dict, permission_required: str = None):
        """Sendet eine Nachricht an alle verbundenen Clients"""
        for client in self.clients.values():
            if client.authenticated and (not permission_required or permission_required in client.permissions):
                await self.send_message(client, message)
    
    async def cleanup_inactive_clients(self):
        """Entfernt inaktive Clients"""
        current_time = time.time()
        timeout = 300  # 5 Minuten
        
        inactive_clients = [
            client_id for client_id, client in self.clients.items()
            if current_time - client.last_activity > timeout
        ]
        
        for client_id in inactive_clients:
            try:
                await self.clients[client_id].websocket.close()
                del self.clients[client_id]
                logger.info(f"🧹 Inaktiver Client entfernt: {client_id}")
            except Exception as e:
                logger.error(f"❌ Fehler beim Entfernen inaktiver Clients: {e}")
    
    def start_server(self):
        """Startet den Relay Server"""
        logger.info(f"🚀 Starte Docker Relay Server auf {self.host}:{self.port}")
        
        # Cleanup-Task für inaktive Clients
        async def cleanup_task():
            while True:
                await asyncio.sleep(60)  # Jede Minute
                await self.cleanup_inactive_clients()
        
        # Server starten
        start_server = websockets.serve(
            self.register_client,
            self.host,
            self.port,
            ssl=self.ssl_context
        )
        
        # Event Loop starten
        loop = asyncio.get_event_loop()
        loop.run_until_complete(asyncio.gather(
            start_server,
            cleanup_task()
        ))
        loop.run_forever()

if __name__ == "__main__":
    # Beispiel-Server
    server = DockerRelayServer(
        host="0.0.0.0",
        port=8765,
        secret_key="your_secret_key_here"
    )
    
    logger.info("🔄 Docker Relay Server wird gestartet...")
    logger.info("🔑 Token für Authentifizierung:")
    logger.info(f"   {server.generate_token()}")
    logger.info("🌐 WebSocket-Endpunkt: ws://0.0.0.0:8765")
    
    try:
        server.start_server()
    except KeyboardInterrupt:
        logger.info("🛑 Server wurde gestoppt")
    except Exception as e:
        logger.error(f"❌ Server-Fehler: {e}")
