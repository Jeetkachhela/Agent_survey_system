/* ═══════════════════════════════════════════════════════════
   App JavaScript — GPS, Charts, Form Logic, Modals
   ═══════════════════════════════════════════════════════════ */

// ── Flash Message Auto-dismiss ────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.flash').forEach(el => {
        el.addEventListener('click', () => el.remove());
        setTimeout(() => el.remove(), 5000);
    });
});

// ── Mobile Sidebar Toggle ─────────────────────────────────
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}

// ── GPS Location Capture ──────────────────────────────────
function captureLocation() {
    const statusEl = document.getElementById('location-status');
    const latEl = document.getElementById('latitude');
    const lngEl = document.getElementById('longitude');
    const addrEl = document.getElementById('address');

    if (!navigator.geolocation) {
        if (statusEl) {
            statusEl.textContent = '⚠️ Geolocation not supported';
            statusEl.className = 'location-display pending';
        }
        return;
    }

    if (statusEl) {
        statusEl.textContent = '📡 Acquiring location...';
        statusEl.className = 'location-display pending';
    }

    navigator.geolocation.getCurrentPosition(
        (position) => {
            const lat = position.coords.latitude.toFixed(6);
            const lng = position.coords.longitude.toFixed(6);
            if (latEl) latEl.value = lat;
            if (lngEl) lngEl.value = lng;
            if (statusEl) {
                statusEl.innerHTML = `📍 Location captured: <strong>${lat}, ${lng}</strong>`;
                statusEl.className = 'location-display';
            }
            // Try reverse geocoding
            reverseGeocode(lat, lng, addrEl);
        },
        (error) => {
            let msg = 'Location access denied';
            if (error.code === 2) msg = 'Position unavailable';
            if (error.code === 3) msg = 'Location request timed out';
            if (statusEl) {
                statusEl.textContent = `⚠️ ${msg}. You can enter manually.`;
                statusEl.className = 'location-display pending';
            }
        },
        { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 }
    );
}

function reverseGeocode(lat, lng, addrEl) {
    // Using free Nominatim API
    fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&zoom=16`)
        .then(res => res.json())
        .then(data => {
            if (data.display_name && addrEl) {
                addrEl.value = data.display_name;
            }
        })
        .catch(() => {}); // Silently fail
}

// ── File Upload Preview ───────────────────────────────────
function handleFilePreview(input) {
    const preview = document.getElementById('file-preview');
    if (!preview) return;
    preview.innerHTML = '';

    if (input.files) {
        Array.from(input.files).forEach(file => {
            if (file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    const img = document.createElement('img');
                    img.src = e.target.result;
                    preview.appendChild(img);
                };
                reader.readAsDataURL(file);
            }
        });
    }
}

// ── Modal Controls ────────────────────────────────────────
function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.add('active');
}

function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.remove('active');
}

// Close modal on overlay click
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
        e.target.classList.remove('active');
    }
});

// ── Chart.js Helper ───────────────────────────────────────
function renderDailyChart(canvasId, labels, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Visits',
                data: data,
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointBackgroundColor: '#3b82f6',
                pointBorderColor: '#1e293b',
                pointBorderWidth: 2,
                borderWidth: 2.5,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1e293b',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    titleColor: '#f1f5f9',
                    bodyColor: '#94a3b8',
                    padding: 12,
                    cornerRadius: 8,
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { size: 11 } }
                },
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: {
                        color: '#64748b',
                        font: { size: 11 },
                        stepSize: 1
                    }
                }
            }
        }
    });
}

// ── Confirm Delete ────────────────────────────────────────
function confirmAction(message) {
    return confirm(message || 'Are you sure?');
}

// ── Auto-set current date/time ────────────────────────────
function setCurrentDateTime() {
    const el = document.getElementById('survey-datetime');
    if (el) {
        const now = new Date();
        el.textContent = now.toLocaleString();
    }
}

document.addEventListener('DOMContentLoaded', setCurrentDateTime);
