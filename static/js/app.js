/**
 * ISCD — Dashboard JavaScript
 * Handles service fetching, auto-refresh, stop actions, and UI updates.
 */

// -----------------------------------------------------------------------
// Constants
// -----------------------------------------------------------------------
const REFRESH_INTERVAL = 10_000; // 10 seconds
let refreshTimer = null;
let pendingStop = null; // service name awaiting confirmation

// -----------------------------------------------------------------------
// DOM references
// -----------------------------------------------------------------------
const activeGrid = document.getElementById('active-services');
const inactiveGrid = document.getElementById('inactive-services');
const activeCount = document.getElementById('active-count');
const inactiveCount = document.getElementById('inactive-count');
const statusSummary = document.getElementById('status-summary');
const refreshBtn = document.getElementById('refresh-btn');
const auditToggle = document.getElementById('audit-toggle');
const auditContainer = document.getElementById('audit-container');
const auditChevron = document.getElementById('audit-chevron');
const auditBody = document.getElementById('audit-body');
const confirmModal = document.getElementById('confirm-modal');
const confirmName = document.getElementById('confirm-service-name');
const confirmCancel = document.getElementById('confirm-cancel');
const confirmStop = document.getElementById('confirm-stop');
const toastContainer = document.getElementById('toast-container');

// -----------------------------------------------------------------------
// Toast notifications
// -----------------------------------------------------------------------
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(24px)';
        toast.style.transition = '300ms ease';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// -----------------------------------------------------------------------
// Service rendering
// -----------------------------------------------------------------------
function renderServiceCard(service) {
    const card = document.createElement('div');
    card.className = 'service-card';

    if (service.active) {
        card.innerHTML = `
            <div class="service-card-header">
                <div class="service-name">
                    <span class="indicator indicator-active"></span>
                    ${escapeHtml(service.name)}
                </div>
                <span class="service-status-tag tag-active">Active</span>
            </div>
            <div class="service-details">
                <div class="service-detail">
                    <span class="service-detail-label">Port</span>
                    <span class="service-detail-value">${service.port}</span>
                </div>
                <div class="service-detail">
                    <span class="service-detail-label">PID</span>
                    <span class="service-detail-value">${service.pid || '—'}</span>
                </div>
                <div class="service-detail">
                    <span class="service-detail-label">Uptime</span>
                    <span class="service-detail-value">${service.uptime || '—'}</span>
                </div>
                <div class="service-detail">
                    <span class="service-detail-label">Started</span>
                    <span class="service-detail-value">${service.start_time ? formatTime(service.start_time) : '—'}</span>
                </div>
            </div>
            <div class="service-card-footer">
                <button class="btn btn-stop" onclick="requestStop('${escapeHtml(service.name)}')" id="stop-${escapeHtml(service.name)}">
                    Stop
                </button>
            </div>
        `;
    } else {
        card.innerHTML = `
            <div class="service-card-header">
                <div class="service-name">
                    <span class="indicator indicator-inactive"></span>
                    ${escapeHtml(service.name)}
                </div>
                <span class="service-status-tag tag-inactive">Inactive</span>
            </div>
            <div class="service-details">
                <div class="service-detail">
                    <span class="service-detail-label">Port</span>
                    <span class="service-detail-value">${service.port}</span>
                </div>
                <div class="service-detail">
                    <span class="service-detail-label">PID</span>
                    <span class="service-detail-value">—</span>
                </div>
            </div>
            <div class="service-card-footer">
                <button class="btn btn-stop" disabled>Stop</button>
            </div>
        `;
    }

    return card;
}

function renderServices(services) {
    const active = services.filter(s => s.active);
    const inactive = services.filter(s => !s.active);

    activeCount.textContent = active.length;
    inactiveCount.textContent = inactive.length;
    statusSummary.textContent = `${active.length} active · ${inactive.length} inactive · ${services.length} total`;

    // Active
    activeGrid.innerHTML = '';
    if (active.length === 0) {
        activeGrid.innerHTML = '<div class="empty-state">No active services</div>';
    } else {
        active.forEach(s => activeGrid.appendChild(renderServiceCard(s)));
    }

    // Inactive
    inactiveGrid.innerHTML = '';
    if (inactive.length === 0) {
        inactiveGrid.innerHTML = '<div class="empty-state">All services are running</div>';
    } else {
        inactive.forEach(s => inactiveGrid.appendChild(renderServiceCard(s)));
    }
}

// -----------------------------------------------------------------------
// Fetch services
// -----------------------------------------------------------------------
async function fetchServices() {
    try {
        const response = await fetch('/api/services');
        if (response.status === 401) {
            window.location.href = '/login';
            return;
        }
        if (!response.ok) throw new Error('Failed to fetch services');
        const data = await response.json();
        renderServices(data);
    } catch (err) {
        console.error('Error fetching services:', err);
        statusSummary.textContent = 'Error loading services';
    }
}

// -----------------------------------------------------------------------
// Stop service
// -----------------------------------------------------------------------
function requestStop(name) {
    pendingStop = name;
    confirmName.textContent = name;
    confirmModal.style.display = 'flex';
}

function closeModal() {
    confirmModal.style.display = 'none';
    pendingStop = null;
}

async function executeStop() {
    if (!pendingStop) return;
    const name = pendingStop;

    // Disable the stop button on the card
    const btn = document.getElementById(`stop-${name}`);
    if (btn) {
        btn.disabled = true;
        btn.textContent = 'Stopping…';
    }

    closeModal();

    try {
        const response = await fetch(`/api/services/${encodeURIComponent(name)}/stop`, {
            method: 'POST',
        });

        if (response.status === 401) {
            window.location.href = '/login';
            return;
        }

        const data = await response.json();

        if (response.ok) {
            showToast(`${name}: ${data.message || 'Stopped'}`, 'success');
        } else {
            showToast(`${name}: ${data.detail || 'Failed to stop'}`, 'error');
        }
    } catch (err) {
        console.error('Error stopping service:', err);
        showToast(`${name}: Network error`, 'error');
    }

    // Refresh immediately after stop attempt
    await fetchServices();
}

// -----------------------------------------------------------------------
// Audit log
// -----------------------------------------------------------------------
async function fetchAuditLog() {
    try {
        const response = await fetch('/api/audit?limit=30');
        if (response.status === 401) return;
        if (!response.ok) return;
        const entries = await response.json();
        renderAuditLog(entries);
    } catch (err) {
        console.error('Error fetching audit log:', err);
    }
}

function renderAuditLog(entries) {
    if (!entries || entries.length === 0) {
        auditBody.innerHTML = '<tr><td colspan="6" class="text-muted">No entries yet</td></tr>';
        return;
    }

    auditBody.innerHTML = entries.map(e => {
        const resultClass = e.result === 'SIGTERM' ? 'result-sigterm'
            : e.result === 'SIGKILL' ? 'result-sigkill'
                : 'result-failed';

        return `
            <tr>
                <td>${formatTime(e.timestamp)}</td>
                <td>${escapeHtml(e.user)}</td>
                <td>${escapeHtml(e.service)}</td>
                <td>${e.port}</td>
                <td>${e.pid || '—'}</td>
                <td class="${resultClass}">${escapeHtml(e.result)}</td>
            </tr>
        `;
    }).join('');
}

// -----------------------------------------------------------------------
// Audit toggle
// -----------------------------------------------------------------------
let auditOpen = false;

auditToggle.addEventListener('click', () => {
    auditOpen = !auditOpen;
    auditContainer.style.display = auditOpen ? 'block' : 'none';
    auditChevron.classList.toggle('open', auditOpen);
    if (auditOpen) fetchAuditLog();
});

// -----------------------------------------------------------------------
// Helpers
// -----------------------------------------------------------------------
function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

function formatTime(isoStr) {
    try {
        const d = new Date(isoStr);
        return d.toLocaleString(undefined, {
            month: 'short', day: 'numeric',
            hour: '2-digit', minute: '2-digit', second: '2-digit',
        });
    } catch {
        return isoStr;
    }
}

// -----------------------------------------------------------------------
// Event listeners
// -----------------------------------------------------------------------
confirmCancel.addEventListener('click', closeModal);
confirmStop.addEventListener('click', executeStop);
refreshBtn.addEventListener('click', () => {
    fetchServices();
    if (auditOpen) fetchAuditLog();
});

// Close modal on overlay click
confirmModal.addEventListener('click', (e) => {
    if (e.target === confirmModal) closeModal();
});

// Close modal on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
});

// -----------------------------------------------------------------------
// Init
// -----------------------------------------------------------------------
fetchServices();
refreshTimer = setInterval(fetchServices, REFRESH_INTERVAL);
