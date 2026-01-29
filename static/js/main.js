/**
 * AI Data Analyser - Main JavaScript
 * Core functionality and utilities
 */

// API Base URL
const API_BASE = '';

// State Management
const AppState = {
    hasData: false,
    filename: '',
    apiKeySet: false,
    currentPage: 1,
    totalPages: 1,
    isLoading: false
};

// DOM Elements Cache
const DOM = {
    // Sidebar
    apiKeyInput: null,
    saveApiKeyBtn: null,
    apiKeyStatus: null,
    uploadArea: null,
    fileInput: null,
    fileInfo: null,
    fileName: null,
    fileStats: null,
    removeFileBtn: null,
    downloadBtn: null,
    resetBtn: null,

    // Main Content
    welcomeState: null,
    dashboardContent: null,
    statsGrid: null,
    insightsContent: null,
    chartsGrid: null,
    tableHead: null,
    tableBody: null,
    pageInfo: null,
    prevPage: null,
    nextPage: null,

    // Chat
    chatMessages: null,
    chatInput: null,
    sendBtn: null,
    clearChatBtn: null,

    // Overlay
    loadingOverlay: null,
    loadingText: null,
    toastContainer: null
};

// Initialize DOM references
function initDOM() {
    DOM.apiKeyInput = document.getElementById('apiKeyInput');
    DOM.saveApiKeyBtn = document.getElementById('saveApiKey');
    DOM.apiKeyStatus = document.getElementById('apiKeyStatus');
    DOM.uploadArea = document.getElementById('uploadArea');
    DOM.fileInput = document.getElementById('fileInput');
    DOM.fileInfo = document.getElementById('fileInfo');
    DOM.fileName = document.getElementById('fileName');
    DOM.fileStats = document.getElementById('fileStats');
    DOM.removeFileBtn = document.getElementById('removeFile');
    DOM.downloadBtn = document.getElementById('downloadBtn');
    DOM.resetBtn = document.getElementById('resetBtn');

    DOM.welcomeState = document.getElementById('welcomeState');
    DOM.dashboardContent = document.getElementById('dashboardContent');
    DOM.statsGrid = document.getElementById('statsGrid');
    DOM.insightsContent = document.getElementById('insightsContent');
    DOM.chartsGrid = document.getElementById('chartsGrid');
    DOM.tableHead = document.getElementById('tableHead');
    DOM.tableBody = document.getElementById('tableBody');
    DOM.pageInfo = document.getElementById('pageInfo');
    DOM.prevPage = document.getElementById('prevPage');
    DOM.nextPage = document.getElementById('nextPage');

    DOM.chatMessages = document.getElementById('chatMessages');
    DOM.chatInput = document.getElementById('chatInput');
    DOM.sendBtn = document.getElementById('sendBtn');
    DOM.clearChatBtn = document.getElementById('clearChat');

    DOM.loadingOverlay = document.getElementById('loadingOverlay');
    DOM.loadingText = document.getElementById('loadingText');
    DOM.toastContainer = document.getElementById('toastContainer');
}

// Show/Hide Loading Overlay
function showLoading(text = 'Processing...') {
    AppState.isLoading = true;
    DOM.loadingText.textContent = text;
    DOM.loadingOverlay.classList.remove('hidden');
}

function hideLoading() {
    AppState.isLoading = false;
    DOM.loadingOverlay.classList.add('hidden');
}

// Toast Notifications
function showToast(message, type = 'info') {
    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type]}</span>
        <span class="toast-message">${message}</span>
    `;

    DOM.toastContainer.appendChild(toast);

    // Auto remove
    setTimeout(() => {
        toast.style.animation = 'toastIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// API Helper
async function apiRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Update Stats Display
function updateStats(stats) {
    if (!stats || stats.error) return;

    const statsHTML = `
        <div class="stat-card">
            <div class="stat-icon purple">📊</div>
            <div class="stat-value">${formatNumber(stats.total_rows)}</div>
            <div class="stat-label">Total Rows</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon blue">📋</div>
            <div class="stat-value">${stats.total_columns}</div>
            <div class="stat-label">Columns</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon green">🔢</div>
            <div class="stat-value">${stats.numeric_columns}</div>
            <div class="stat-label">Numeric</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon orange">🏷️</div>
            <div class="stat-value">${stats.categorical_columns}</div>
            <div class="stat-label">Categorical</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon pink">✅</div>
            <div class="stat-value">${stats.data_completeness}%</div>
            <div class="stat-label">Complete</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon cyan">💾</div>
            <div class="stat-value">${stats.memory_mb}</div>
            <div class="stat-label">MB Size</div>
        </div>
    `;

    DOM.statsGrid.innerHTML = statsHTML;
}

// Update Insights Display
function updateInsights(analysis) {
    if (!analysis || analysis.error) {
        DOM.insightsContent.innerHTML = `
            <p class="insight-summary">${analysis?.error || 'Unable to generate insights. Please check your API key.'}</p>
        `;
        return;
    }

    let html = '';

    // Summary
    if (analysis.summary) {
        html += `<p class="insight-summary">${analysis.summary}</p>`;
    }

    html += '<div class="insights-grid">';

    // Key Insights
    if (analysis.key_insights && analysis.key_insights.length > 0) {
        html += `
            <div class="insight-card">
                <h4>🔍 Key Insights</h4>
                <ul>${analysis.key_insights.map(i => `<li>${i}</li>`).join('')}</ul>
            </div>
        `;
    }

    // Data Quality
    if (analysis.data_quality) {
        const quality = analysis.data_quality;
        html += `
            <div class="insight-card">
                <h4>📈 Data Quality: ${quality.score || 'N/A'}%</h4>
                <ul>
                    ${quality.issues ? quality.issues.map(i => `<li>${i}</li>`).join('') : '<li>No major issues found</li>'}
                </ul>
            </div>
        `;
    }

    // Suggested Visualizations
    if (analysis.suggested_visualizations && analysis.suggested_visualizations.length > 0) {
        html += `
            <div class="insight-card">
                <h4>📊 Recommended Charts</h4>
                <ul>
                    ${analysis.suggested_visualizations.slice(0, 4).map(v =>
            `<li>${v.type}: ${v.columns?.join(', ') || 'N/A'} - ${v.reason || ''}</li>`
        ).join('')}
                </ul>
            </div>
        `;
    }

    // Business Insights
    if (analysis.business_insights && analysis.business_insights.length > 0) {
        html += `
            <div class="insight-card">
                <h4>💡 Business Insights</h4>
                <ul>${analysis.business_insights.map(i => `<li>${i}</li>`).join('')}</ul>
            </div>
        `;
    }

    html += '</div>';

    DOM.insightsContent.innerHTML = html;
}

// Format Numbers
function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

// Update Table Display
async function updateTable(page = 1) {
    try {
        const data = await apiRequest(`/api/table?page=${page}&page_size=50`);

        if (data.error) {
            console.error(data.error);
            return;
        }

        AppState.currentPage = data.current_page;
        AppState.totalPages = data.total_pages;

        // Update headers
        DOM.tableHead.innerHTML = `<tr>${data.columns.map(col => `<th>${col}</th>`).join('')}</tr>`;

        // Update body
        DOM.tableBody.innerHTML = data.data.map(row =>
            `<tr>${data.columns.map(col => `<td>${row[col] ?? ''}</td>`).join('')}</tr>`
        ).join('');

        // Update pagination
        DOM.pageInfo.textContent = `Page ${data.current_page} of ${data.total_pages}`;
        DOM.prevPage.disabled = data.current_page <= 1;
        DOM.nextPage.disabled = data.current_page >= data.total_pages;

    } catch (error) {
        showToast('Failed to load table data', 'error');
    }
}

// Switch to Dashboard View
function showDashboard() {
    DOM.welcomeState.classList.add('hidden');
    DOM.dashboardContent.classList.remove('hidden');
    if (DOM.chatInput) DOM.chatInput.disabled = false;
    if (DOM.sendBtn) DOM.sendBtn.disabled = false;
    if (DOM.downloadBtn) DOM.downloadBtn.disabled = false;
    if (DOM.resetBtn) DOM.resetBtn.disabled = false;
    AppState.hasData = true;
}

// Switch to Welcome View
function showWelcome() {
    DOM.welcomeState.classList.remove('hidden');
    DOM.dashboardContent.classList.add('hidden');
    if (DOM.chatInput) DOM.chatInput.disabled = true;
    if (DOM.sendBtn) DOM.sendBtn.disabled = true;
    if (DOM.downloadBtn) DOM.downloadBtn.disabled = true;
    if (DOM.resetBtn) DOM.resetBtn.disabled = true;
    AppState.hasData = false;
}

// Save API Key
async function saveApiKey() {
    const apiKey = DOM.apiKeyInput.value.trim();

    if (!apiKey) {
        showToast('Please enter an API key', 'warning');
        return;
    }

    try {
        await apiRequest('/api/set-api-key', {
            method: 'POST',
            body: JSON.stringify({ api_key: apiKey })
        });

        AppState.apiKeySet = true;
        DOM.apiKeyStatus.classList.remove('hidden');
        showToast('API key configured successfully!', 'success');

    } catch (error) {
        showToast('Failed to set API key', 'error');
    }
}

// Download Dataset
async function downloadDataset() {
    if (!AppState.hasData) return;

    try {
        const response = await fetch(`${API_BASE}/api/download`);
        const blob = await response.blob();

        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${AppState.filename.replace('.csv', '')}_modified.csv`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);

        showToast('Dataset downloaded successfully!', 'success');

    } catch (error) {
        showToast('Failed to download dataset', 'error');
    }
}

// Reset Dataset
async function resetDataset() {
    if (!AppState.hasData) return;

    try {
        showLoading('Resetting dataset...');

        const data = await apiRequest('/api/reset', { method: 'POST' });

        if (data.success) {
            updateStats(data.stats);
            await updateTable(1);

            // Refresh charts
            const chartsData = await apiRequest('/api/charts');
            if (chartsData.charts) {
                renderCharts(chartsData.charts);
            }

            showToast('Dataset reset to original state', 'success');
        }

    } catch (error) {
        showToast('Failed to reset dataset', 'error');
    } finally {
        hideLoading();
    }
}

// Initialize Event Listeners
function initEventListeners() {
    // API Key
    DOM.saveApiKeyBtn.addEventListener('click', saveApiKey);
    DOM.apiKeyInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') saveApiKey();
    });

    // Download & Reset (only if elements exist)
    if (DOM.downloadBtn) DOM.downloadBtn.addEventListener('click', downloadDataset);
    if (DOM.resetBtn) DOM.resetBtn.addEventListener('click', resetDataset);

    // Pagination
    DOM.prevPage.addEventListener('click', () => {
        if (AppState.currentPage > 1) {
            updateTable(AppState.currentPage - 1);
        }
    });

    DOM.nextPage.addEventListener('click', () => {
        if (AppState.currentPage < AppState.totalPages) {
            updateTable(AppState.currentPage + 1);
        }
    });

    // Clear Chat
    DOM.clearChatBtn.addEventListener('click', async () => {
        try {
            await apiRequest('/api/clear-chat', { method: 'POST' });
            // Keep only the initial message
            const messages = DOM.chatMessages.querySelectorAll('.message');
            messages.forEach((msg, index) => {
                if (index > 0) msg.remove();
            });
            showToast('Chat history cleared', 'info');
        } catch (error) {
            showToast('Failed to clear chat', 'error');
        }
    });

    // Table Search
    const tableSearch = document.getElementById('tableSearch');
    if (tableSearch) {
        tableSearch.addEventListener('input', function () {
            const searchText = this.value.toLowerCase().trim();
            const rows = DOM.tableBody.querySelectorAll('tr');

            rows.forEach(row => {
                const cells = row.querySelectorAll('td');
                let found = false;

                cells.forEach(cell => {
                    if (cell.textContent.toLowerCase().includes(searchText)) {
                        found = true;
                    }
                });

                row.style.display = found ? '' : 'none';
            });

            // Show count of visible rows
            const visibleRows = DOM.tableBody.querySelectorAll('tr:not([style*="display: none"])');
            if (searchText) {
                DOM.pageInfo.textContent = `Found ${visibleRows.length} matches`;
            } else {
                DOM.pageInfo.textContent = `Page ${AppState.currentPage} of ${AppState.totalPages}`;
            }
        });
    }

    // Auto-resize chat input
    DOM.chatInput.addEventListener('input', function () {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 120) + 'px';
    });
}

// Initialize App
document.addEventListener('DOMContentLoaded', () => {
    initDOM();
    initEventListeners();
    console.log('🚀 AI Data Analyser initialized');
});
