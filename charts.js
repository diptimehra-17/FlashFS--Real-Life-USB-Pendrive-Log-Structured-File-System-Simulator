/**
 * FlashFS Charts Manager Module.
 * Creates and updates Chart.js visualizations for Dashboard, Analytics, and Comparisons.
 */

const ChartsManager = {
  charts: {},

  // Common dark theme options
  getCommonOptions() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: {
            color: '#94a3b8',
            font: { family: "'Inter', sans-serif", size: 12 },
          },
        },
        tooltip: {
          backgroundColor: '#0f172a',
          titleColor: '#f8fafc',
          bodyColor: '#fbbf24',
          borderColor: '#f59e0b',
          borderWidth: 1,
          padding: 10,
        },
      },
      scales: {
        x: {
          grid: { color: 'rgba(51, 65, 85, 0.4)' },
          ticks: { color: '#64748b', font: { family: "'JetBrains Mono', monospace", size: 11 } },
        },
        y: {
          grid: { color: 'rgba(51, 65, 85, 0.4)' },
          ticks: { color: '#64748b', font: { family: "'JetBrains Mono', monospace", size: 11 } },
        },
      },
    };
  },

  initDashboardCharts() {
    if (typeof Chart === 'undefined') return;

    // 1. Writes Comparison (Bar)
    const ctxWrites = document.getElementById('chart-dashboard-writes');
    if (ctxWrites && !this.charts.dashboardWrites) {
      this.charts.dashboardWrites = new Chart(ctxWrites, {
        type: 'bar',
        data: {
          labels: ['Logical Writes Requested', 'Modelled Physical Writes', 'In-Place Baseline (RMW)'],
          datasets: [{
            label: 'Bytes Written',
            data: [0, 0, 0],
            backgroundColor: [
              'rgba(16, 185, 129, 0.6)',  // Green
              'rgba(245, 158, 11, 0.7)',  // Amber LFS
              'rgba(239, 68, 68, 0.6)',   // Red In-Place
            ],
            borderColor: [
              '#10b981',
              '#f59e0b',
              '#ef4444',
            ],
            borderWidth: 1,
            borderRadius: 4,
          }],
        },
        options: {
          ...this.getCommonOptions(),
          plugins: { legend: { display: false } },
        },
      });
    }

    // 2. Storage Occupancy (Doughnut)
    const ctxOccupancy = document.getElementById('chart-dashboard-occupancy');
    if (ctxOccupancy && !this.charts.dashboardOccupancy) {
      this.charts.dashboardOccupancy = new Chart(ctxOccupancy, {
        type: 'doughnut',
        data: {
          labels: ['Valid Live Data', 'Obsolete Dead Data', 'Free Space'],
          datasets: [{
            data: [0, 0, 100],
            backgroundColor: [
              'rgba(16, 185, 129, 0.8)',
              'rgba(239, 68, 68, 0.8)',
              'rgba(51, 65, 85, 0.5)',
            ],
            borderColor: '#0f172a',
            borderWidth: 2,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: 'bottom',
              labels: { color: '#94a3b8', font: { size: 11 } },
            },
          },
        },
      });
    }
  },

  updateDashboardCharts(metrics, baseline) {
    if (this.charts.dashboardWrites && metrics) {
      const logicalBytes = metrics.logical_bytes_requested || 0;
      const physicalBytes = metrics.modelled_physical_bytes_written || 0;
      const baselineBytes = baseline ? baseline.estimated_physical_bytes : logicalBytes;

      this.charts.dashboardWrites.data.datasets[0].data = [logicalBytes, physicalBytes, baselineBytes];
      this.charts.dashboardWrites.update();
    }

    if (this.charts.dashboardOccupancy && metrics) {
      const valid = metrics.current_valid_bytes || 0;
      const obsolete = metrics.current_obsolete_bytes || 0;
      const free = metrics.free_bytes || 0;

      this.charts.dashboardOccupancy.data.datasets[0].data = [valid, obsolete, free];
      this.charts.dashboardOccupancy.update();
    }
  },

  initAnalyticsCharts() {
    if (typeof Chart === 'undefined') return;

    // 1. WAF Time Series (Line)
    const ctxWaf = document.getElementById('chart-analytics-waf');
    if (ctxWaf && !this.charts.analyticsWaf) {
      this.charts.analyticsWaf = new Chart(ctxWaf, {
        type: 'line',
        data: {
          labels: [],
          datasets: [{
            label: 'Modelled Write Amplification (WAF)',
            data: [],
            borderColor: '#f59e0b',
            backgroundColor: 'rgba(245, 158, 11, 0.1)',
            fill: true,
            tension: 0.3,
            borderWidth: 2,
            pointBackgroundColor: '#fbbf24',
          }],
        },
        options: this.getCommonOptions(),
      });
    }

    // 2. Segment Wear Distribution (Bar)
    const ctxWear = document.getElementById('chart-analytics-wear');
    if (ctxWear && !this.charts.analyticsWear) {
      this.charts.analyticsWear = new Chart(ctxWear, {
        type: 'bar',
        data: {
          labels: [],
          datasets: [{
            label: 'Erase / Reuse Cycles',
            data: [],
            backgroundColor: 'rgba(139, 92, 246, 0.6)',
            borderColor: '#8b5cf6',
            borderWidth: 1,
            borderRadius: 4,
          }],
        },
        options: this.getCommonOptions(),
      });
    }
  },

  updateAnalyticsCharts(snapshots, segments) {
    if (this.charts.analyticsWaf && snapshots && snapshots.length > 0) {
      this.charts.analyticsWaf.data.labels = snapshots.map(s => s.label || '');
      this.charts.analyticsWaf.data.datasets[0].data = snapshots.map(s => s.write_amplification || 1.0);
      this.charts.analyticsWaf.update();
    }

    if (this.charts.analyticsWear && segments && segments.length > 0) {
      this.charts.analyticsWear.data.labels = segments.map(s => `Seg ${s.segment_id}`);
      this.charts.analyticsWear.data.datasets[0].data = segments.map(s => s.erase_count || 0);
      this.charts.analyticsWear.update();
    }
  },

  initComparisonChart() {
    if (typeof Chart === 'undefined') return;

    const ctxComp = document.getElementById('chart-comparison-waf');
    if (ctxComp && !this.charts.comparisonWaf) {
      this.charts.comparisonWaf = new Chart(ctxComp, {
        type: 'bar',
        data: {
          labels: [],
          datasets: [
            {
              label: 'Write Amplification (WAF)',
              data: [],
              backgroundColor: 'rgba(245, 158, 11, 0.7)',
              borderColor: '#f59e0b',
              borderWidth: 1,
            },
            {
              label: 'Cleaning Copy Overhead Ratio',
              data: [],
              backgroundColor: 'rgba(139, 92, 246, 0.7)',
              borderColor: '#8b5cf6',
              borderWidth: 1,
            },
          ],
        },
        options: this.getCommonOptions(),
      });
    }
  },

  updateComparisonChart(runs) {
    if (this.charts.comparisonWaf && runs && runs.length > 0) {
      this.charts.comparisonWaf.data.labels = runs.map(r => `${r.scenario} (${r.cleaning_policy})`);
      this.charts.comparisonWaf.data.datasets[0].data = runs.map(r => r.metrics_summary ? r.metrics_summary.write_amplification : 1.0);
      this.charts.comparisonWaf.data.datasets[1].data = runs.map(r => r.metrics_summary ? (r.metrics_summary.cleaning_overhead_ratio || 0.0) : 0.0);
      this.charts.comparisonWaf.update();
    }
  },
};

window.ChartsManager = ChartsManager;
