/**
 * AI Data Analyser - Enhanced Chat Handler
 * Floating popup with toggle between table/chart views
 */

// Global counter for unique IDs
let resultCounter = 0;
let storedResults = {};

document.addEventListener('DOMContentLoaded', () => {
    initChatPopup();
    initChat();
    initDownloadPreview();
    initResultModal();
});

// Chat popup toggle
function initChatPopup() {
    const chatFab = document.getElementById('chatFab');
    const chatPopup = document.getElementById('chatPopup');
    const closeChat = document.getElementById('closeChat');
    const maximizeChat = document.getElementById('maximizeChat');

    if (!chatFab || !chatPopup) return;

    chatFab.addEventListener('click', () => {
        const isOpen = chatPopup.classList.contains('visible');
        if (isOpen) {
            chatPopup.classList.remove('visible');
            chatFab.classList.remove('open');
        } else {
            chatPopup.classList.add('visible');
            chatFab.classList.add('open');
            const input = document.getElementById('chatInput');
            if (input && !input.disabled) {
                setTimeout(() => input.focus(), 300);
            }
        }
    });

    if (closeChat) {
        closeChat.addEventListener('click', () => {
            chatPopup.classList.remove('visible');
            chatPopup.classList.remove('maximized');
            chatFab.classList.remove('open');
        });
    }

    if (maximizeChat) {
        maximizeChat.addEventListener('click', () => {
            chatPopup.classList.toggle('maximized');
            const iconMax = maximizeChat.querySelector('.icon-maximize');
            const iconMin = maximizeChat.querySelector('.icon-minimize');
            if (chatPopup.classList.contains('maximized')) {
                if (iconMax) iconMax.classList.add('hidden');
                if (iconMin) iconMin.classList.remove('hidden');
                maximizeChat.title = 'Minimize';
            } else {
                if (iconMax) iconMax.classList.remove('hidden');
                if (iconMin) iconMin.classList.add('hidden');
                maximizeChat.title = 'Maximize';
            }
            setTimeout(() => {
                const charts = chatPopup.querySelectorAll('.chat-chart');
                charts.forEach(chart => {
                    if (window.Plotly && chart.data) {
                        Plotly.Plots.resize(chart);
                    }
                });
            }, 350);
        });
    }
}

function initChat() {
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    const clearChat = document.getElementById('clearChat');

    if (!chatInput || !sendBtn) return;

    sendBtn.addEventListener('click', sendMessage);

    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    chatInput.addEventListener('input', () => {
        chatInput.style.height = 'auto';
        chatInput.style.height = Math.min(chatInput.scrollHeight, 100) + 'px';
    });

    if (clearChat) {
        clearChat.addEventListener('click', async () => {
            try {
                await fetch('/api/clear-chat', { method: 'POST' });
                const messagesContainer = document.getElementById('chatMessages');
                messagesContainer.innerHTML = `
                    <div class="message assistant">
                        <div class="message-avatar">🤖</div>
                        <div class="message-content">
                            <p>Chat cleared! How can I help you with your data?</p>
                        </div>
                    </div>
                `;
                storedResults = {};
            } catch (e) {
                console.error('Failed to clear chat');
            }
        });
    }
}

function initDownloadPreview() {
    const modal = document.getElementById('downloadPreviewModal');
    const closeBtn = document.getElementById('closePreviewModal');
    const cancelBtn = document.getElementById('cancelDownload');
    const confirmBtn = document.getElementById('confirmDownload');

    if (!modal) return;

    const closeModal = () => modal.classList.remove('visible');

    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

    if (confirmBtn) {
        confirmBtn.addEventListener('click', () => {
            window.location.href = '/api/download';
            closeModal();
            showToast('Download started!', 'success');
        });
    }

    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });
}

function initResultModal() {
    // Result view modal click handler (for opening table in popup)
    document.addEventListener('click', (e) => {
        if (e.target.closest('.result-expand-btn')) {
            const btn = e.target.closest('.result-expand-btn');
            const resultId = btn.dataset.resultId;
            showResultPopup(resultId);
        }
    });
}

async function sendMessage() {
    const chatInput = document.getElementById('chatInput');
    const message = chatInput.value.trim();

    if (!message || !AppState.hasData) return;

    addUserMessage(message);
    chatInput.value = '';
    chatInput.style.height = 'auto';
    showTypingIndicator();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });

        const data = await response.json();
        hideTypingIndicator();

        if (!response.ok) {
            throw new Error(data.error || 'Failed to process message');
        }

        processChatResponse(data, message);

    } catch (error) {
        hideTypingIndicator();
        addAssistantMessage(`Sorry, I encountered an error: ${error.message}`);
        showToast('Chat request failed', 'error');
    }
}

function processChatResponse(data, originalMessage) {
    let responseHtml = '';
    const intent = data.intent || 'view';
    const isModification = data.is_modification === true || data.data_changed === true;

    // Main response text
    if (data.response_text) {
        responseHtml += `<p>${formatResponseText(data.response_text)}</p>`;
    }

    // Display single value result prominently
    if (data.single_value) {
        responseHtml += `
            <div class="result-value-card">
                <div class="result-value">${data.single_value.formatted}</div>
            </div>
        `;
    }

    // Display result table with toggle options (for VIEW queries)
    if (data.result_table && data.result_table.data && data.result_table.data.length > 0) {
        resultCounter++;
        const resultId = `result-${resultCounter}`;

        // Store the result data for later use
        storedResults[resultId] = {
            table: data.result_table,
            chart: data.chart || null
        };

        // Create toggle view widget
        responseHtml += createResultWidget(resultId, data.result_table, data.chart);
    }

    // Handle EDIT/MODIFICATION operations
    if (isModification || data.data_changed) {
        responseHtml += `<p class="success-msg">✓ Data modified successfully</p>`;
        responseHtml += `
            <div class="chat-action-buttons">
                <button class="chat-action-btn secondary" onclick="showDownloadPreview()">
                    👁️ Preview Changes
                </button>
                <button class="chat-action-btn" onclick="window.location.href='/api/download'">
                    ⬇️ Download CSV
                </button>
            </div>
        `;
        refreshDashboard(data.updated_stats);
    }

    // If execution failed
    if (data.action_performed && data.execution_success === false) {
        responseHtml += `<p class="error-msg">✕ ${data.execution_message || 'Operation failed'}</p>`;
    }

    addAssistantMessage(responseHtml, true);

    // Initialize any charts in the message
    setTimeout(() => {
        initResultCharts();
    }, 100);
}

function createResultWidget(resultId, tableData, chartData) {
    const { columns, data, total_rows } = tableData;
    const hasMultipleRows = data.length > 1;
    const chartId = `chart-${resultId}`;

    // Determine best chart type based on data
    const chartType = determineChartType(columns, data);

    let html = `<div class="result-widget" data-result-id="${resultId}">`;

    // Toggle buttons
    html += `
        <div class="result-toggle-buttons">
            <button class="result-toggle-btn active" data-view="table" onclick="toggleResultView('${resultId}', 'table')">
                📊 Table
            </button>
            <button class="result-toggle-btn" data-view="chart" onclick="toggleResultView('${resultId}', 'chart')">
                📈 Chart
            </button>
            <button class="result-expand-btn" data-result-id="${resultId}" title="Expand">
                ⛶
            </button>
        </div>
    `;

    // Table view (default)
    html += `<div class="result-view result-table-view active" data-view="table">`;
    html += '<div class="result-table-container">';
    html += '<table class="result-table">';
    html += '<thead><tr>';
    columns.forEach(col => {
        html += `<th>${escapeHtml(String(col))}</th>`;
    });
    html += '</tr></thead>';
    html += '<tbody>';
    data.slice(0, 8).forEach(row => {
        html += '<tr>';
        columns.forEach(col => {
            html += `<td>${formatCellValue(row[col])}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody></table>';
    if (total_rows > 8) {
        html += `<p class="table-info">Showing 8 of ${total_rows} rows. Click ⛶ to see all.</p>`;
    }
    html += '</div></div>';

    // Chart view
    html += `<div class="result-view result-chart-view" data-view="chart">`;
    html += `<div id="${chartId}" class="result-chart" data-columns='${JSON.stringify(columns)}' data-rows='${JSON.stringify(data)}'></div>`;
    html += '</div>';

    html += '</div>';

    return html;
}

function determineChartType(columns, data) {
    if (data.length <= 1) return 'none';
    if (columns.length === 2) {
        // Check if first column is categorical and second is numeric
        const firstVal = data[0][columns[0]];
        const secondVal = data[0][columns[1]];
        if (typeof secondVal === 'number') {
            return data.length <= 6 ? 'pie' : 'bar';
        }
    }
    return 'bar';
}

function toggleResultView(resultId, view) {
    const widget = document.querySelector(`.result-widget[data-result-id="${resultId}"]`);
    if (!widget) return;

    // Update toggle buttons
    widget.querySelectorAll('.result-toggle-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.view === view);
    });

    // Update views
    widget.querySelectorAll('.result-view').forEach(v => {
        v.classList.toggle('active', v.dataset.view === view);
    });

    // Initialize chart if switching to chart view
    if (view === 'chart') {
        const chartEl = widget.querySelector('.result-chart');
        if (chartEl && !chartEl.dataset.rendered) {
            renderResultChart(chartEl);
            chartEl.dataset.rendered = 'true';
        }
    }
}

function initResultCharts() {
    // Auto-render charts that are visible
    document.querySelectorAll('.result-chart-view.active .result-chart').forEach(chartEl => {
        if (!chartEl.dataset.rendered) {
            renderResultChart(chartEl);
            chartEl.dataset.rendered = 'true';
        }
    });
}

function renderResultChart(chartEl) {
    try {
        const columns = JSON.parse(chartEl.dataset.columns);
        const data = JSON.parse(chartEl.dataset.rows);

        if (!columns || !data || data.length === 0) return;

        const chartType = determineChartType(columns, data);
        if (chartType === 'none') return;

        let plotData, layout;

        if (chartType === 'pie' && columns.length === 2) {
            plotData = [{
                type: 'pie',
                labels: data.map(row => row[columns[0]]),
                values: data.map(row => row[columns[1]]),
                hole: 0.4,
                marker: {
                    colors: ['#6366f1', '#8b5cf6', '#a855f7', '#d946ef', '#ec4899', '#f43f5e']
                }
            }];
            layout = {
                showlegend: true,
                legend: { orientation: 'h', y: -0.1 },
                margin: { l: 20, r: 20, t: 30, b: 30 }
            };
        } else {
            // Bar chart
            const xCol = columns[0];
            const yCols = columns.slice(1).filter(c => typeof data[0][c] === 'number');

            plotData = yCols.map((yCol, i) => ({
                type: 'bar',
                name: yCol,
                x: data.map(row => row[xCol]),
                y: data.map(row => row[yCol]),
                marker: {
                    color: ['#6366f1', '#8b5cf6', '#a855f7', '#d946ef'][i % 4]
                }
            }));

            layout = {
                barmode: 'group',
                xaxis: { title: xCol },
                yaxis: { title: yCols[0] || 'Value' },
                margin: { l: 50, r: 20, t: 30, b: 60 }
            };
        }

        layout.paper_bgcolor = 'rgba(0,0,0,0)';
        layout.plot_bgcolor = 'rgba(0,0,0,0)';
        layout.font = { color: '#94a3b8' };
        layout.height = 220;

        Plotly.newPlot(chartEl, plotData, layout, { responsive: true, displayModeBar: false });

    } catch (e) {
        console.error('Failed to render chart:', e);
    }
}

function showResultPopup(resultId) {
    const result = storedResults[resultId];
    if (!result || !result.table) return;

    const modal = document.getElementById('downloadPreviewModal');
    if (!modal) return;

    const { columns, data, total_rows } = result.table;
    const widget = document.querySelector(`.result-widget[data-result-id="${resultId}"]`);
    const currentView = widget ? (widget.querySelector('.result-toggle-btn.active')?.dataset.view || 'table') : 'table';

    // Update modal header with toggle buttons
    const headerH3 = modal.querySelector('.modal-header h3');
    if (headerH3) {
        headerH3.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="3" width="18" height="18" rx="2"/>
                <line x1="3" y1="9" x2="21" y2="9"/>
                <line x1="9" y1="3" x2="9" y2="21"/>
            </svg>
            Query Result (${total_rows} rows)
            <div class="modal-view-toggle">
                <button class="modal-toggle-btn ${currentView === 'table' ? 'active' : ''}" data-view="table" onclick="switchModalView('table')">📊 Table</button>
                <button class="modal-toggle-btn ${currentView === 'chart' ? 'active' : ''}" data-view="chart" onclick="switchModalView('chart')">📈 Chart</button>
            </div>
        `;
    }

    // Store current result for modal
    window.currentModalResult = result;

    // Update info
    const previewInfo = document.getElementById('previewInfo');
    previewInfo.innerHTML = `
        <div class="preview-info-item">
            <span class="preview-info-label">Rows</span>
            <span class="preview-info-value">${total_rows.toLocaleString()}</span>
        </div>
        <div class="preview-info-item">
            <span class="preview-info-label">Columns</span>
            <span class="preview-info-value">${columns.length}</span>
        </div>
    `;

    // Create modal body with both views
    const modalBody = modal.querySelector('.modal-body');
    modalBody.innerHTML = `
        <div class="preview-info" id="previewInfo">
            <div class="preview-info-item">
                <span class="preview-info-label">Rows</span>
                <span class="preview-info-value">${total_rows.toLocaleString()}</span>
            </div>
            <div class="preview-info-item">
                <span class="preview-info-label">Columns</span>
                <span class="preview-info-value">${columns.length}</span>
            </div>
        </div>
        <div class="modal-view modal-table-view ${currentView === 'table' ? 'active' : ''}">
            <div class="preview-table-wrapper">
                <table class="preview-table" id="previewTable">
                    <thead id="previewTableHead">
                        <tr>${columns.map(col => `<th>${escapeHtml(String(col))}</th>`).join('')}</tr>
                    </thead>
                    <tbody id="previewTableBody">
                        ${data.map(row => '<tr>' + columns.map(col => `<td>${formatCellValue(row[col])}</td>`).join('') + '</tr>').join('')}
                    </tbody>
                </table>
            </div>
        </div>
        <div class="modal-view modal-chart-view ${currentView === 'chart' ? 'active' : ''}">
            <div id="modalChart" class="modal-chart"></div>
        </div>
    `;

    // Hide download button for query results
    const confirmBtn = document.getElementById('confirmDownload');
    if (confirmBtn) confirmBtn.style.display = 'none';

    modal.classList.add('visible');

    // Render chart if chart view is active
    if (currentView === 'chart') {
        setTimeout(() => renderModalChart(columns, data), 100);
    }
}

function switchModalView(view) {
    const modal = document.getElementById('downloadPreviewModal');
    if (!modal) return;

    // Update toggle buttons
    modal.querySelectorAll('.modal-toggle-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.view === view);
    });

    // Update views
    modal.querySelectorAll('.modal-view').forEach(v => {
        const isTable = v.classList.contains('modal-table-view');
        const isChart = v.classList.contains('modal-chart-view');
        v.classList.toggle('active', (view === 'table' && isTable) || (view === 'chart' && isChart));
    });

    // Render chart if switching to chart view
    if (view === 'chart' && window.currentModalResult) {
        const { columns, data } = window.currentModalResult.table;
        setTimeout(() => renderModalChart(columns, data), 100);
    }
}

function renderModalChart(columns, data) {
    const chartEl = document.getElementById('modalChart');
    if (!chartEl || !data || data.length === 0) return;

    try {
        const chartType = determineChartType(columns, data);
        if (chartType === 'none') return;

        let plotData, layout;

        if (chartType === 'pie' && columns.length === 2) {
            plotData = [{
                type: 'pie',
                labels: data.map(row => row[columns[0]]),
                values: data.map(row => row[columns[1]]),
                hole: 0.4,
                marker: {
                    colors: ['#6366f1', '#8b5cf6', '#a855f7', '#d946ef', '#ec4899', '#f43f5e', '#f97316', '#eab308']
                }
            }];
            layout = {
                showlegend: true,
                legend: { orientation: 'h', y: -0.15 },
                margin: { l: 30, r: 30, t: 40, b: 40 }
            };
        } else {
            const xCol = columns[0];
            const yCols = columns.slice(1).filter(c => typeof data[0][c] === 'number');
            if (yCols.length === 0) yCols.push(columns[1] || columns[0]);

            plotData = yCols.map((yCol, i) => ({
                type: 'bar',
                name: yCol,
                x: data.map(row => row[xCol]),
                y: data.map(row => row[yCol]),
                marker: {
                    color: ['#6366f1', '#8b5cf6', '#a855f7', '#d946ef'][i % 4]
                }
            }));

            layout = {
                barmode: 'group',
                xaxis: { title: xCol },
                yaxis: { title: yCols[0] || 'Value' },
                margin: { l: 60, r: 30, t: 40, b: 80 }
            };
        }

        layout.paper_bgcolor = 'rgba(0,0,0,0)';
        layout.plot_bgcolor = 'rgba(0,0,0,0)';
        layout.font = { color: '#94a3b8' };
        layout.height = 350;

        Plotly.newPlot(chartEl, plotData, layout, { responsive: true, displayModeBar: true });

    } catch (e) {
        console.error('Failed to render modal chart:', e);
        chartEl.innerHTML = '<p style="color: #94a3b8; text-align: center; padding: 40px;">Unable to display chart for this data</p>';
    }
}

// Make functions globally available
window.switchModalView = switchModalView;

function createResultTable(tableData) {
    const { columns, data, total_rows } = tableData;
    if (!data || data.length === 0) return '';

    let html = '<div class="result-table-container">';
    html += '<table class="result-table">';
    html += '<thead><tr>';
    columns.forEach(col => {
        html += `<th>${escapeHtml(String(col))}</th>`;
    });
    html += '</tr></thead>';
    html += '<tbody>';
    data.forEach(row => {
        html += '<tr>';
        columns.forEach(col => {
            html += `<td>${formatCellValue(row[col])}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody></table>';
    if (total_rows > data.length) {
        html += `<p class="table-info">Showing ${data.length} of ${total_rows} rows</p>`;
    }
    html += '</div>';
    return html;
}

function formatCellValue(value) {
    if (value === null || value === undefined) {
        return '<span class="null-value">null</span>';
    }
    if (typeof value === 'number') {
        if (Number.isInteger(value)) {
            return value.toLocaleString();
        }
        return value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    return escapeHtml(String(value));
}

function addUserMessage(text) {
    const chatMessages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    messageDiv.innerHTML = `
        <div class="message-avatar">👤</div>
        <div class="message-content">
            <p>${escapeHtml(text)}</p>
        </div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

function addAssistantMessage(content, isHtml = false) {
    const chatMessages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    const contentHtml = isHtml ? content : `<p>${escapeHtml(content)}</p>`;
    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            ${contentHtml}
        </div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

function addChartToChat(chartData) {
    const chatMessages = document.getElementById('chatMessages');
    const chatPopup = document.getElementById('chatPopup');
    const isMaximized = chatPopup && chatPopup.classList.contains('maximized');

    const chartId = `chat-chart-${Date.now()}`;
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant chart-message';
    messageDiv.innerHTML = `
        <div class="message-avatar">📊</div>
        <div class="message-content chart-content">
            <p class="chart-title-text"><strong>${chartData.title}</strong></p>
            <div id="${chartId}" class="chat-chart"></div>
        </div>
    `;

    chatMessages.appendChild(messageDiv);
    scrollToBottom();

    setTimeout(() => {
        try {
            const chartConfig = JSON.parse(chartData.chart_json);
            chartConfig.layout = {
                ...chartConfig.layout,
                height: isMaximized ? 350 : 250,
                margin: { l: 50, r: 30, t: 40, b: 50 }
            };
            Plotly.newPlot(chartId, chartConfig.data, chartConfig.layout, { responsive: true });
        } catch (e) {
            console.error('Failed to render chat chart:', e);
        }
    }, 100);
}

function showTypingIndicator() {
    const chatMessages = document.getElementById('chatMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message assistant';
    typingDiv.id = 'typing-indicator';
    typingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    chatMessages.appendChild(typingDiv);
    scrollToBottom();
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) indicator.remove();
}

function scrollToBottom() {
    const chatMessages = document.getElementById('chatMessages');
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function formatResponseText(text) {
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function showDownloadPreview() {
    const modal = document.getElementById('downloadPreviewModal');
    if (!modal) return;

    // Reset modal for download preview
    const headerH3 = modal.querySelector('.modal-header h3');
    if (headerH3) {
        headerH3.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
            </svg>
            Preview Modified Data
        `;
    }

    const confirmBtn = document.getElementById('confirmDownload');
    if (confirmBtn) confirmBtn.style.display = 'flex';

    try {
        const response = await fetch('/api/table?page=1&page_size=20');
        const data = await response.json();

        if (data.error) {
            showToast('Failed to load preview', 'error');
            return;
        }

        const previewInfo = document.getElementById('previewInfo');
        previewInfo.innerHTML = `
            <div class="preview-info-item">
                <span class="preview-info-label">Rows</span>
                <span class="preview-info-value">${data.total_rows.toLocaleString()}</span>
            </div>
            <div class="preview-info-item">
                <span class="preview-info-label">Columns</span>
                <span class="preview-info-value">${data.columns.length}</span>
            </div>
            <div class="preview-info-item">
                <span class="preview-info-label">Status</span>
                <span class="preview-info-value">Ready to download</span>
            </div>
        `;

        const tableHead = document.getElementById('previewTableHead');
        const tableBody = document.getElementById('previewTableBody');

        tableHead.innerHTML = '<tr>' + data.columns.map(col =>
            `<th>${escapeHtml(String(col))}</th>`
        ).join('') + '</tr>';

        tableBody.innerHTML = data.data.map(row =>
            '<tr>' + data.columns.map(col =>
                `<td>${formatCellValue(row[col])}</td>`
            ).join('') + '</tr>'
        ).join('');

        modal.classList.add('visible');

    } catch (e) {
        showToast('Failed to load preview', 'error');
    }
}

async function refreshDashboard(updatedStats) {
    if (updatedStats) {
        updateStats(updatedStats);
    }
    await updateTable(1);
    try {
        const chartsData = await apiRequest('/api/charts');
        if (chartsData.charts) {
            renderCharts(chartsData.charts);
        }
    } catch (e) {
        console.error('Failed to refresh charts:', e);
    }
}

// Make functions globally available
window.showDownloadPreview = showDownloadPreview;
window.toggleResultView = toggleResultView;
