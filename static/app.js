// API-Basis-URL
const API_BASE = '';

// Globale Variablen
let systemInfo = {};
let containers = [];
let images = [];
let repositories = [];

// Utility-Funktionen
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Füge Alert zum Container hinzu
    const container = document.querySelector('.container-fluid');
    container.insertBefore(alertDiv, container.firstChild);
    
    // Auto-dismiss nach 5 Sekunden
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('de-DE');
}

function getContainerStatusClass(status) {
    switch (status.toLowerCase()) {
        case 'running':
            return 'status-running';
        case 'stopped':
        case 'exited':
            return 'status-stopped';
        case 'paused':
            return 'status-paused';
        default:
            return '';
    }
}

// API-Funktionen
async function apiCall(endpoint, options = {}) {
    try {
        const response = await fetch(API_BASE + endpoint, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API-Fehler:', error);
        showAlert(`API-Fehler: ${error.message}`, 'danger');
        throw error;
    }
}

// System-Funktionen
async function loadSystemInfo() {
    try {
        const data = await apiCall('/api/system/info');
        systemInfo = data;
        displaySystemInfo(data);
    } catch (error) {
        document.getElementById('system-info').innerHTML = 
            '<div class="alert alert-danger">Fehler beim Laden der Systeminformationen</div>';
    }
}

function displaySystemInfo(data) {
    const systemInfoDiv = document.getElementById('system-info');
    const platformSpan = document.getElementById('system-platform');
    
    if (!data.success) {
        systemInfoDiv.innerHTML = '<div class="alert alert-danger">Fehler beim Laden der Systeminformationen</div>';
        return;
    }
    
    const system = data.system;
    const docker = data.docker;
    const features = data.features;
    
    // Update navbar
    platformSpan.textContent = `${system.system} ${system.architecture}`;
    
    // Features als Badges
    const featureBadges = features.map(feature => 
        `<span class="badge bg-secondary feature-badge">${feature}</span>`
    ).join('');
    
    // Docker-Status verarbeiten
    let dockerStatusHtml = '';
    if (docker.error) {
        dockerStatusHtml = `<div class="alert alert-warning">
            <strong>Docker nicht verfügbar:</strong> ${docker.error}
            ${docker.suggestions ? `
                <hr class="my-2">
                <small><strong>Lösungsvorschläge:</strong><br>
                ${docker.suggestions.map(s => `• ${s}`).join('<br>')}
                </small>
            ` : ''}
        </div>`;
        
        // Zeige Reconnect-Button
        showDockerReconnectButton(true);
    } else {
        dockerStatusHtml = `<ul class="list-unstyled">
            <li><strong>Version:</strong> ${docker.version}</li>
            <li><strong>API Version:</strong> ${docker.api_version}</li>
            <li><strong>Platform:</strong> ${docker.platform}</li>
            <li><strong>Container:</strong> ${docker.containers} (${docker.containers_running} laufend)</li>
            <li><strong>Images:</strong> ${docker.images}</li>
            <li><strong>Storage Driver:</strong> ${docker.storage_driver}</li>
        </ul>`;
        
        // Verstecke Reconnect-Button
        showDockerReconnectButton(false);
    }
    
    systemInfoDiv.innerHTML = `
        <div class="row">
            <div class="col-md-6">
                <h6><i class="fas fa-desktop me-2"></i>System</h6>
                <ul class="list-unstyled">
                    <li><strong>Betriebssystem:</strong> ${system.platform}</li>
                    <li><strong>Architektur:</strong> ${system.architecture}</li>
                    <li><strong>Hostname:</strong> ${system.hostname}</li>
                    <li><strong>CPU Kerne:</strong> ${system.cpu_count}</li>
                    <li><strong>Arbeitsspeicher:</strong> ${system.memory_gb} GB</li>
                    <li><strong>Shell:</strong> ${system.shell_type}</li>
                    <li><strong>Python:</strong> ${system.python_version}</li>
                </ul>
            </div>
            <div class="col-md-6">
                <h6><i class="fab fa-docker me-2"></i>Docker</h6>
                ${dockerStatusHtml}
                <div class="mt-3">
                    <h6>Features:</h6>
                    ${featureBadges}
                </div>
            </div>
        </div>
    `;
}

// Container-Funktionen
async function loadContainers() {
    try {
        const data = await apiCall('/api/containers');
        containers = data.containers || [];
        displayContainers(containers);
    } catch (error) {
        document.getElementById('containers-list').innerHTML = 
            '<div class="alert alert-danger">Fehler beim Laden der Container</div>';
    }
}

function displayContainers(containerList) {
    const containersDiv = document.getElementById('containers-list');
    
    if (containerList.length === 0) {
        // Prüfe ob Docker verfügbar ist
        if (!systemInfo.docker || systemInfo.docker.error) {
            containersDiv.innerHTML = `
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    <strong>Docker nicht verfügbar</strong><br>
                    Container können nicht angezeigt werden, da Docker nicht läuft.
                </div>
            `;
        } else {
            containersDiv.innerHTML = '<div class="alert alert-info">Keine Container gefunden</div>';
        }
        return;
    }
    
    const containerCards = containerList.map(container => {
        const statusClass = getContainerStatusClass(container.status);
        const ports = Object.entries(container.ports).map(([containerPort, hostPort]) => 
            `${hostPort}:${containerPort}`
        ).join(', ') || 'Keine';
        
        return `
            <div class="card mb-3">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-8">
                            <h6 class="card-title mb-1">
                                <i class="fas fa-box me-2"></i>
                                ${container.name}
                            </h6>
                            <p class="card-text mb-1">
                                <small class="text-muted">ID: ${container.id}</small><br>
                                <strong>Image:</strong> ${container.image}<br>
                                <strong>Status:</strong> 
                                <span class="container-status ${statusClass}">${container.status}</span><br>
                                <strong>Ports:</strong> ${ports}
                            </p>
                        </div>
                        <div class="col-md-4 text-end">
                            <div class="btn-group" role="group">
                                ${container.status === 'running' ? 
                                    `<button class="btn btn-warning btn-sm" onclick="stopContainer('${container.id}')">
                                        <i class="fas fa-stop"></i>
                                    </button>
                                    <button class="btn btn-info btn-sm" onclick="restartContainer('${container.id}')">
                                        <i class="fas fa-redo"></i>
                                    </button>` :
                                    `<button class="btn btn-success btn-sm" onclick="startContainer('${container.id}')">
                                        <i class="fas fa-play"></i>
                                    </button>`
                                }
                                <button class="btn btn-secondary btn-sm" onclick="showContainerLogs('${container.id}', '${container.name}')">
                                    <i class="fas fa-file-alt"></i>
                                </button>
                                <button class="btn btn-danger btn-sm" onclick="removeContainer('${container.id}')">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }).join('');
    
    containersDiv.innerHTML = containerCards;
}

// Docker-Verbindungsfunktionen
function showDockerReconnectButton(show) {
    const btn = document.getElementById('dockerReconnectBtn');
    if (btn) {
        btn.style.display = show ? 'inline-block' : 'none';
    }
}

async function reconnectDocker() {
    try {
        showAlert('Versuche Docker-Verbindung herzustellen...', 'info');
        
        const data = await apiCall('/api/docker/reconnect', {
            method: 'POST'
        });
        
        if (data.success) {
            showAlert('Docker-Verbindung erfolgreich hergestellt!', 'success');
            showDockerReconnectButton(false);
            
            // Aktualisiere Systeminformationen
            await loadSystemInfo();
            await loadContainers();
        } else {
            showAlert(`Docker-Verbindung fehlgeschlagen: ${data.message}`, 'danger');
            
            // Zeige Status-Details
            if (data.status && data.status.suggestions) {
                showAlert(`Lösungsvorschläge: ${data.status.suggestions.join(', ')}`, 'info');
            }
        }
    } catch (error) {
        showAlert('Fehler beim Verbinden mit Docker', 'danger');
    }
}

async function startContainer(containerId) {
    try {
        const data = await apiCall(`/api/containers/${containerId}/start`, {
            method: 'POST'
        });
        
        if (data.success) {
            showAlert('Container erfolgreich gestartet', 'success');
            await loadContainers();
        } else {
            showAlert(`Fehler beim Starten: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Starten des Containers', 'danger');
    }
}

async function stopContainer(containerId) {
    try {
        const data = await apiCall(`/api/containers/${containerId}/stop`, {
            method: 'POST',
            body: JSON.stringify({ timeout: 10 })
        });
        
        if (data.success) {
            showAlert('Container erfolgreich gestoppt', 'success');
            await loadContainers();
        } else {
            showAlert(`Fehler beim Stoppen: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Stoppen des Containers', 'danger');
    }
}

async function restartContainer(containerId) {
    try {
        const data = await apiCall(`/api/containers/${containerId}/restart`, {
            method: 'POST',
            body: JSON.stringify({ timeout: 10 })
        });
        
        if (data.success) {
            showAlert('Container erfolgreich neu gestartet', 'success');
            await loadContainers();
        } else {
            showAlert(`Fehler beim Neustart: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Neustart des Containers', 'danger');
    }
}

async function removeContainer(containerId) {
    if (!confirm('Sind Sie sicher, dass Sie diesen Container löschen möchten?')) {
        return;
    }
    
    try {
        const data = await apiCall(`/api/containers/${containerId}/remove`, {
            method: 'DELETE',
            body: JSON.stringify({ force: true })
        });
        
        if (data.success) {
            showAlert('Container erfolgreich entfernt', 'success');
            await loadContainers();
        } else {
            showAlert(`Fehler beim Entfernen: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Entfernen des Containers', 'danger');
    }
}

async function showContainerLogs(containerId, containerName) {
    try {
        const data = await apiCall(`/api/containers/${containerId}/logs?tail=200`);
        
        const modal = new bootstrap.Modal(document.getElementById('containerLogsModal'));
        const modalTitle = document.querySelector('#containerLogsModal .modal-title');
        const logsContent = document.getElementById('containerLogsContent');
        
        modalTitle.textContent = `Logs: ${containerName}`;
        
        if (data.success) {
            logsContent.textContent = data.logs || 'Keine Logs verfügbar';
        } else {
            logsContent.textContent = `Fehler beim Laden der Logs: ${data.logs}`;
        }
        
        modal.show();
    } catch (error) {
        showAlert('Fehler beim Laden der Container-Logs', 'danger');
    }
}

// Image-Funktionen
async function loadImages() {
    try {
        const data = await apiCall('/api/images');
        images = data.images || [];
        displayImages(images);
    } catch (error) {
        document.getElementById('images-list').innerHTML = 
            '<div class="alert alert-danger">Fehler beim Laden der Images</div>';
    }
}

function displayImages(imageList) {
    const imagesDiv = document.getElementById('images-list');
    
    if (imageList.length === 0) {
        imagesDiv.innerHTML = '<div class="alert alert-info">Keine Images gefunden</div>';
        return;
    }
    
    const imageCards = imageList.map(image => {
        const tags = image.tags.join(', ');
        
        return `
            <div class="card mb-3">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-8">
                            <h6 class="card-title mb-1">
                                <i class="fas fa-compact-disc me-2"></i>
                                ${tags}
                            </h6>
                            <p class="card-text mb-1">
                                <small class="text-muted">ID: ${image.id}</small><br>
                                <strong>Größe:</strong> ${formatBytes(image.size)}<br>
                                <strong>Erstellt:</strong> ${formatDate(image.created)}
                            </p>
                        </div>
                        <div class="col-md-4 text-end">
                            <button class="btn btn-danger btn-sm" onclick="removeImage('${image.id}')">
                                <i class="fas fa-trash me-1"></i>Löschen
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }).join('');
    
    imagesDiv.innerHTML = imageCards;
}

async function pullImage() {
    const imageName = document.getElementById('imageNameInput').value.trim();
    
    if (!imageName) {
        showAlert('Bitte geben Sie einen Image-Namen ein', 'warning');
        return;
    }
    
    try {
        const modal = bootstrap.Modal.getInstance(document.getElementById('pullImageModal'));
        modal.hide();
        
        showAlert('Image wird heruntergeladen...', 'info');
        
        const data = await apiCall('/api/images/pull', {
            method: 'POST',
            body: JSON.stringify({ image: imageName })
        });
        
        if (data.success) {
            showAlert('Image erfolgreich heruntergeladen', 'success');
            await loadImages();
        } else {
            showAlert(`Fehler beim Herunterladen: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Herunterladen des Images', 'danger');
    }
    
    // Form zurücksetzen
    document.getElementById('pullImageForm').reset();
}

async function removeImage(imageId) {
    if (!confirm('Sind Sie sicher, dass Sie dieses Image löschen möchten?')) {
        return;
    }
    
    try {
        const data = await apiCall(`/api/images/${imageId}/remove`, {
            method: 'DELETE',
            body: JSON.stringify({ force: true })
        });
        
        if (data.success) {
            showAlert('Image erfolgreich entfernt', 'success');
            await loadImages();
        } else {
            showAlert(`Fehler beim Entfernen: ${data.message}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Entfernen des Images', 'danger');
    }
}

// Repository-Funktionen
async function loadRepositories() {
    try {
        const data = await apiCall('/api/repositories');
        repositories = data.repositories || [];
        displayRepositories(repositories);
    } catch (error) {
        document.getElementById('repositories-list').innerHTML = 
            '<div class="alert alert-danger">Fehler beim Laden der Repositories</div>';
    }
}

function displayRepositories(repoList) {
    const reposDiv = document.getElementById('repositories-list');
    
    if (repoList.length === 0) {
        reposDiv.innerHTML = '<div class="alert alert-info">Keine Repositories gefunden</div>';
        return;
    }
    
    const repoCards = repoList.map(repo => {
        const dockerBadges = [];
        
        if (repo.docker_files) {
            if (repo.docker_files.dockerfiles.length > 0) {
                dockerBadges.push('<span class="badge bg-primary docker-file-badge">Dockerfile</span>');
            }
            if (repo.docker_files.compose_files.length > 0) {
                dockerBadges.push('<span class="badge bg-info docker-file-badge">Docker Compose</span>');
            }
        }
        
        const repoName = repo.path.split('/').pop();
        
        return `
            <div class="card mb-3 repo-card">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-8">
                            <h6 class="card-title mb-1">
                                <i class="fab fa-git-alt me-2"></i>
                                ${repoName}
                            </h6>
                            <p class="card-text mb-1">
                                <strong>URL:</strong> ${repo.remote_url}<br>
                                <strong>Branch:</strong> ${repo.current_branch}<br>
                                <strong>Letzter Commit:</strong> ${repo.last_commit.hash} - ${repo.last_commit.message}<br>
                                <small class="text-muted">von ${repo.last_commit.author} am ${formatDate(repo.last_commit.date)}</small>
                            </p>
                            <div class="mt-2">
                                ${dockerBadges.join(' ')}
                                ${repo.is_dirty ? '<span class="badge bg-warning docker-file-badge">Ungespeicherte Änderungen</span>' : ''}
                            </div>
                        </div>
                        <div class="col-md-4 text-end">
                            <div class="btn-group-vertical" role="group">
                                <button class="btn btn-info btn-sm" onclick="pullRepository('${repoName}')">
                                    <i class="fas fa-sync-alt me-1"></i>Pull
                                </button>
                                ${dockerBadges.length > 0 ? 
                                    `<button class="btn btn-success btn-sm" onclick="buildRepository('${repoName}')">
                                        <i class="fas fa-hammer me-1"></i>Build
                                    </button>` : ''
                                }
                                <button class="btn btn-danger btn-sm" onclick="deleteRepository('${repoName}')">
                                    <i class="fas fa-trash me-1"></i>Löschen
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }).join('');
    
    reposDiv.innerHTML = repoCards;
}

async function cloneRepository() {
    const url = document.getElementById('repoUrlInput').value.trim();
    const branch = document.getElementById('repoBranchInput').value.trim() || 'main';
    const name = document.getElementById('repoNameInput').value.trim();
    
    if (!url) {
        showAlert('Bitte geben Sie eine Repository-URL ein', 'warning');
        return;
    }
    
    try {
        const modal = bootstrap.Modal.getInstance(document.getElementById('cloneRepoModal'));
        modal.hide();
        
        showAlert('Repository wird geklont...', 'info');
        
        const requestBody = { url, branch };
        if (name) {
            requestBody.name = name;
        }
        
        const data = await apiCall('/api/repositories/clone', {
            method: 'POST',
            body: JSON.stringify(requestBody)
        });
        
        if (data.success) {
            showAlert('Repository erfolgreich geklont', 'success');
            await loadRepositories();
        } else {
            showAlert(`Fehler beim Klonen: ${data.error}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Klonen des Repositories', 'danger');
    }
    
    // Form zurücksetzen
    document.getElementById('cloneRepoForm').reset();
}

async function pullRepository(repoName) {
    try {
        showAlert('Repository wird aktualisiert...', 'info');
        
        const data = await apiCall(`/api/repositories/${repoName}/pull`, {
            method: 'POST'
        });
        
        if (data.success) {
            showAlert('Repository erfolgreich aktualisiert', 'success');
            await loadRepositories();
        } else {
            showAlert(`Fehler beim Pull: ${data.error}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Aktualisieren des Repositories', 'danger');
    }
}

async function buildRepository(repoName) {
    try {
        showAlert('Docker Image wird gebaut...', 'info');
        
        const data = await apiCall(`/api/repositories/${repoName}/build`, {
            method: 'POST'
        });
        
        if (data.success) {
            showAlert(`Image erfolgreich gebaut: ${data.tag}`, 'success');
            await loadImages();
        } else {
            showAlert(`Fehler beim Build: ${data.error}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Bauen des Images', 'danger');
    }
}

async function deleteRepository(repoName) {
    if (!confirm(`Sind Sie sicher, dass Sie das Repository "${repoName}" löschen möchten?`)) {
        return;
    }
    
    try {
        const data = await apiCall(`/api/repositories/${repoName}/delete`, {
            method: 'DELETE'
        });
        
        if (data.success) {
            showAlert('Repository erfolgreich gelöscht', 'success');
            await loadRepositories();
        } else {
            showAlert(`Fehler beim Löschen: ${data.error}`, 'danger');
        }
    } catch (error) {
        showAlert('Fehler beim Löschen des Repositories', 'danger');
    }
}

// Refresh-Funktionen
function refreshContainers() {
    loadContainers();
}

function refreshImages() {
    loadImages();
}

function refreshRepositories() {
    loadRepositories();
}

// Event-Listener
document.addEventListener('DOMContentLoaded', function() {
    // Initial laden
    loadSystemInfo();
    loadContainers();
    
    // Tab-Events
    document.getElementById('images-tab').addEventListener('shown.bs.tab', function() {
        loadImages();
    });
    
    document.getElementById('repositories-tab').addEventListener('shown.bs.tab', function() {
        loadRepositories();
    });
    
    // Modal-Events
    document.getElementById('pullImageModal').addEventListener('shown.bs.modal', function() {
        document.getElementById('imageNameInput').focus();
    });
    
    document.getElementById('cloneRepoModal').addEventListener('shown.bs.modal', function() {
        document.getElementById('repoUrlInput').focus();
    });
    
    // Form-Events
    document.getElementById('pullImageForm').addEventListener('submit', function(e) {
        e.preventDefault();
        pullImage();
    });
    
    document.getElementById('cloneRepoForm').addEventListener('submit', function(e) {
        e.preventDefault();
        cloneRepository();
    });
    
    // Auto-refresh alle 30 Sekunden für Container
    setInterval(() => {
        if (document.getElementById('containers').classList.contains('show')) {
            loadContainers();
        }
    }, 30000);
});
