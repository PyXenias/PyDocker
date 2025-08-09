#!/usr/bin/env python3
"""
PyDocker Relay Server Starter
Startet den Docker Relay Server für Fernverwaltung
"""

import sys
import argparse
import asyncio
import ssl
from pathlib import Path
from relay_server import DockerRelayServer
from logger_config import get_logger

logger = get_logger(__name__)

def create_ssl_context(cert_path: str, key_path: str) -> ssl.SSLContext:
    """
    Erstellt SSL-Kontext für sichere Verbindungen
    
    Args:
        cert_path: Pfad zur Zertifikatsdatei
        key_path: Pfad zur Schlüsseldatei
        
    Returns:
        ssl.SSLContext: SSL-Kontext
    """
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_path, key_path)
    return context

def main():
    """Hauptfunktion für den Relay Server"""
    parser = argparse.ArgumentParser(description='PyDocker Relay Server')
    parser.add_argument('--host', default='0.0.0.0', help='Server Host (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=8765, help='Server Port (default: 8765)')
    parser.add_argument('--secret', default='pydocker_relay_secret_2024', help='Secret key for authentication')
    parser.add_argument('--ssl-cert', help='SSL certificate file path')
    parser.add_argument('--ssl-key', help='SSL private key file path')
    parser.add_argument('--generate-token', action='store_true', help='Generate authentication token and exit')
    
    args = parser.parse_args()
    
    # SSL-Kontext erstellen falls Zertifikate angegeben
    ssl_context = None
    if args.ssl_cert and args.ssl_key:
        if Path(args.ssl_cert).exists() and Path(args.ssl_key).exists():
            ssl_context = create_ssl_context(args.ssl_cert, args.ssl_key)
            logger.info("🔒 SSL aktiviert")
        else:
            logger.error("❌ SSL-Zertifikat oder -Schlüssel nicht gefunden")
            sys.exit(1)
    
    # Server erstellen
    server = DockerRelayServer(
        host=args.host,
        port=args.port,
        secret_key=args.secret,
        ssl_context=ssl_context
    )
    
    # Token generieren und beenden
    if args.generate_token:
        token = server.generate_token()
        print(f"Authentifizierungs-Token: {token}")
        print(f"Gültig für die nächste Stunde")
        sys.exit(0)
    
    # Server-Informationen ausgeben
    protocol = "wss" if ssl_context else "ws"
    logger.info("=" * 60)
    logger.info("🔄 PyDocker Relay Server")
    logger.info("=" * 60)
    logger.info(f"🌐 WebSocket-Endpunkt: {protocol}://{args.host}:{args.port}")
    logger.info(f"🔑 Authentifizierungs-Token: {server.generate_token()}")
    logger.info(f"🔒 SSL: {'Aktiviert' if ssl_context else 'Deaktiviert'}")
    logger.info("📡 Verfügbare Operationen:")
    logger.info("   - Container auflisten und verwalten")
    logger.info("   - Images anzeigen")
    logger.info("   - Container-Logs abrufen")
    logger.info("   - System-Statistiken")
    logger.info("=" * 60)
    logger.info("💡 Beispiel-Client-Code:")
    logger.info(f"   const ws = new WebSocket('{protocol}://{args.host}:{args.port}');")
    logger.info(f"   ws.send(JSON.stringify({{")
    logger.info(f"     type: 'auth',")
    logger.info(f"     token: '{server.generate_token()}',")
    logger.info(f"     permissions: ['containers', 'images', 'logs', 'stats']")
    logger.info(f"   }}));")
    logger.info("=" * 60)
    
    try:
        # Server starten
        server.start_server()
    except KeyboardInterrupt:
        logger.info("🛑 Server wurde durch Benutzer gestoppt")
    except Exception as e:
        logger.error(f"❌ Server-Fehler: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
