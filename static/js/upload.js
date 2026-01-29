/**
 * AI Data Analyser - File Upload Handler
 */

// Initialize Upload Functionality
document.addEventListener('DOMContentLoaded', () => {
    initUpload();
});

function initUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const fileInfo = document.getElementById('fileInfo');
    const removeFileBtn = document.getElementById('removeFile');

    if (!uploadArea || !fileInput) return;

    // Click to upload
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });

    // File selected
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');

        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileUpload(files[0]);
        }
    });

    // Remove file
    removeFileBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        resetUpload();
    });
}

async function handleFileUpload(file) {
    // Validate file type
    const validExtensions = ['.csv', '.xlsx', '.db'];
    const fileName = file.name.toLowerCase();
    const isValidType = validExtensions.some(ext => fileName.endsWith(ext));

    if (!isValidType) {
        showToast('Please upload a CSV, Excel (.xlsx), or SQLite (.db) file', 'error');
        return;
    }

    // Validate file size (10MB limit)
    if (file.size > 10 * 1024 * 1024) {
        showToast('File size must be less than 10MB', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        showLoading('Uploading and analyzing dataset...');

        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Upload failed');
        }

        // Success - update UI
        processUploadResponse(data, file.name);

    } catch (error) {
        showToast(error.message || 'Failed to upload file', 'error');
        console.error('Upload error:', error);
    } finally {
        hideLoading();
    }
}

function processUploadResponse(data, filename) {
    // Update app state
    AppState.hasData = true;
    AppState.filename = filename;

    // Update file info display
    const fileInfo = document.getElementById('fileInfo');
    const uploadArea = document.getElementById('uploadArea');
    const fileName = document.getElementById('fileName');
    const fileStats = document.getElementById('fileStats');

    fileName.textContent = filename;
    fileStats.textContent = `${formatNumber(data.stats.total_rows)} rows • ${data.stats.total_columns} columns`;

    uploadArea.classList.add('hidden');
    fileInfo.classList.remove('hidden');

    // Update header subtitle
    const subtitle = document.querySelector('.header-subtitle');
    if (subtitle) {
        subtitle.textContent = `Analyzing: ${filename}`;
    }

    // Update stats
    updateStats(data.stats);

    // Update insights
    updateInsights(data.analysis);

    // Render charts
    if (data.charts && data.charts.length > 0) {
        renderCharts(data.charts);
    }

    // Load table data
    updateTable(1);

    // Switch to dashboard view
    showDashboard();

    showToast('Dataset uploaded and analyzed successfully!', 'success');

    // Add assistant message about the analysis
    if (data.analysis && data.analysis.summary) {
        addAssistantMessage(`I've analyzed your dataset "${filename}". ${data.analysis.summary}`);
    }
}

function resetUpload() {
    const fileInfo = document.getElementById('fileInfo');
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');

    // Reset file input
    fileInput.value = '';

    // Toggle visibility
    fileInfo.classList.add('hidden');
    uploadArea.classList.remove('hidden');

    // Reset state
    AppState.hasData = false;
    AppState.filename = '';

    // Switch to welcome view
    showWelcome();

    // Clear charts
    document.getElementById('chartsGrid').innerHTML = '';

    // Reset header
    const subtitle = document.querySelector('.header-subtitle');
    if (subtitle) {
        subtitle.textContent = 'Upload a dataset to get started';
    }

    showToast('Dataset removed', 'info');
}
