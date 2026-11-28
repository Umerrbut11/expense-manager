document.addEventListener('DOMContentLoaded', function() {
    // 1. Get the hidden input elements
    const labelEl = document.getElementById('chartLabels');
    const dataEl = document.getElementById('chartData');
    const chartCanvas = document.getElementById('expenseChart');

    // 2. Safety Check: Only run if we are on the dashboard (where these elements exist)
    if (labelEl && dataEl && chartCanvas) {
        try {
            const labels = JSON.parse(labelEl.value);
            const data = JSON.parse(dataEl.value);

            // 3. Only render if there is data to show
            if (data.length > 0) {
                const ctx = chartCanvas.getContext('2d');
                new Chart(ctx, {
                    type: 'doughnut',
                    data: {
                        labels: labels,
                        datasets: [{
                            data: data,
                            // Professional vibrant color palette
                            backgroundColor: [
                                '#6366f1', // Indigo
                                '#10b981', // Emerald
                                '#f59e0b', // Amber
                                '#ef4444', // Red
                                '#8b5cf6', // Violet
                                '#ec4899'  // Pink
                            ],
                            borderWidth: 2,
                            borderColor: '#ffffff',
                            hoverOffset: 15
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        cutout: '70%', // Makes it a thin, modern donut
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    padding: 20,
                                    font: {
                                        family: "'Poppins', sans-serif",
                                        size: 12
                                    }
                                }
                            },
                            tooltip: {
                                backgroundColor: '#1e293b',
                                padding: 12,
                                titleFont: { size: 14 },
                                bodyFont: { size: 13 },
                                cornerRadius: 8
                            }
                        }
                    }
                });
            }
        } catch (error) {
            console.error("Chart data parsing failed:", error);
        }
    }
});