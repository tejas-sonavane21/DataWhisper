/**
 * AI Data Analyser - Charts Handler
 */

// Render Charts from API response
function renderCharts(charts) {
    const chartsGrid = document.getElementById('chartsGrid');

    if (!charts || charts.length === 0) {
        chartsGrid.innerHTML = '<p style="color: var(--text-muted); text-align: center; padding: 40px;">No visualizations available</p>';
        return;
    }

    chartsGrid.innerHTML = '';

    charts.forEach((chart, index) => {
        const chartCard = document.createElement('div');
        chartCard.className = 'chart-card';
        chartCard.innerHTML = `
            <div class="chart-title">${chart.title}</div>
            <div class="chart-container" id="chart-${chart.id || index}"></div>
        `;

        chartsGrid.appendChild(chartCard);

        // Render the Plotly chart
        setTimeout(() => {
            renderPlotlyChart(`chart-${chart.id || index}`, chart.chart_json);
        }, 100 * index); // Stagger rendering for better performance
    });
}

function renderPlotlyChart(containerId, chartJson) {
    try {
        const container = document.getElementById(containerId);
        if (!container) return;

        const chartConfig = JSON.parse(chartJson);

        // Apply custom layout settings
        const layout = {
            ...chartConfig.layout,
            autosize: true,
            height: 300,
            margin: { l: 50, r: 30, t: 40, b: 50 },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: {
                family: 'Inter, sans-serif',
                color: '#94a3b8',
                size: 11
            },
            xaxis: {
                ...chartConfig.layout?.xaxis,
                gridcolor: 'rgba(148, 163, 184, 0.1)',
                linecolor: 'rgba(148, 163, 184, 0.2)',
                tickfont: { color: '#94a3b8', size: 10 }
            },
            yaxis: {
                ...chartConfig.layout?.yaxis,
                gridcolor: 'rgba(148, 163, 184, 0.1)',
                linecolor: 'rgba(148, 163, 184, 0.2)',
                tickfont: { color: '#94a3b8', size: 10 }
            },
            legend: {
                font: { color: '#94a3b8', size: 11 },
                bgcolor: 'rgba(0,0,0,0)'
            },
            hoverlabel: {
                bgcolor: '#1e293b',
                bordercolor: '#475569',
                font: { color: '#f1f5f9', size: 12 }
            }
        };

        const config = {
            responsive: true,
            displayModeBar: false,
            scrollZoom: false
        };

        Plotly.newPlot(containerId, chartConfig.data, layout, config);

        // Handle window resize
        window.addEventListener('resize', () => {
            Plotly.Plots.resize(containerId);
        });

    } catch (error) {
        console.error(`Failed to render chart ${containerId}:`, error);
        const container = document.getElementById(containerId);
        if (container) {
            container.innerHTML = '<p style="color: var(--text-muted); text-align: center; padding: 40px;">Failed to load chart</p>';
        }
    }
}

// Create a custom chart from user request
async function createCustomChart(config) {
    try {
        const response = await apiRequest('/api/chart', {
            method: 'POST',
            body: JSON.stringify(config)
        });

        if (response.chart) {
            // Add to charts grid
            const chartsGrid = document.getElementById('chartsGrid');
            const chartId = `custom-chart-${Date.now()}`;

            const chartCard = document.createElement('div');
            chartCard.className = 'chart-card';
            chartCard.innerHTML = `
                <div class="chart-title">${response.chart.title}</div>
                <div class="chart-container" id="${chartId}"></div>
            `;

            // Insert at the beginning
            chartsGrid.insertBefore(chartCard, chartsGrid.firstChild);

            renderPlotlyChart(chartId, response.chart.chart_json);

            return response.chart;
        }

    } catch (error) {
        console.error('Failed to create custom chart:', error);
        showToast('Failed to create chart', 'error');
    }

    return null;
}

// Export chart as image
async function exportChart(chartId, format = 'png') {
    try {
        const container = document.getElementById(chartId);
        if (!container) return;

        const dataUrl = await Plotly.toImage(container, {
            format: format,
            width: 1200,
            height: 600
        });

        // Create download link
        const a = document.createElement('a');
        a.href = dataUrl;
        a.download = `chart-${Date.now()}.${format}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);

        showToast('Chart exported successfully!', 'success');

    } catch (error) {
        console.error('Failed to export chart:', error);
        showToast('Failed to export chart', 'error');
    }
}
