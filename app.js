/**
 * FlashFS Main Application Controller.
 * Manages screen navigation, interactive state, modals, data polling, and visualizations.
 */

const App = {
  activeScreen: 'dashboard',
  autoPlayInterval: null,
  currentSegmentData: null,
  currentMetricsData: null,

  // Initialize application on DOM ready
  init() {
    this.bindNavigation();
    this.bindModals();
    this.bindVisualizerControls();
    this.bindWorkloadLab();
    this.bindFileManager();
    this.bindRecoveryLab();
    this.bindDiagnostics();

    // Initialize Chart.js
    ChartsManager.initDashboardCharts();
    ChartsManager.initAnalyticsCharts();
    ChartsManager.initComparisonChart();

    // Initial load
    this.refreshAll();

    // Periodic telemetry ping (every 10 seconds)
    setInterval(() => this.updateTelemetry(), 10000);
  },

  // Navigation & Screen Switcher
  bindNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
      item.addEventListener('click', (e) => {
        e.preventDefault();
        const targetScreen = item.getAttribute('data-screen');
        if (targetScreen) {
          this.switchScreen(targetScreen);
        }
      });
    });
  },

  switchScreen(screenId) {
    this.activeScreen = screenId;

    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(el => {
      el.classList.toggle('active', el.getAttribute('data-screen') === screenId);
    });

    // Update active view container
    document.querySelectorAll('.screen-view').forEach(view => {
      view.classList.toggle('active', view.id === `view-${screenId}`);
    });

    // Update header title
    const titles = {
      'dashboard': 'Storage Control Dashboard',
      'file-manager': 'LFS File Manager',
      'log-explorer': 'Append-Only Log Explorer',
      'segment-visualizer': 'Physical Flash Segment Visualizer',
      'workload-lab': 'Deterministic Workload Lab',
      'performance-analytics': 'Performance Analytics & WAF',
      'experiment-comparison': 'Comparative Benchmark Lab',
      'recovery-lab': 'Crash-Consistency & Recovery Lab',
      'system-diagnostics': 'PostgreSQL Database & System Diagnostics',
    };
    document.getElementById('screen-title-text').textContent = titles[screenId] || 'FlashFS Simulator';

    // Refresh specific screen data
    if (screenId === 'dashboard') this.refreshDashboard();
    else if (screenId === 'file-manager') this.refreshFileManager();
    else if (screenId === 'log-explorer') this.refreshLogExplorer();
    else if (screenId === 'segment-visualizer') this.refreshSegmentVisualizer();
    else if (screenId === 'performance-analytics') this.refreshAnalytics();
    else if (screenId === 'experiment-comparison') this.refreshComparison();
    else if (screenId === 'recovery-lab') this.refreshRecoveryLab();
    else if (screenId === 'system-diagnostics') this.refreshDiagnostics();
  },

  // Telemetry updates
  async updateTelemetry() {
    try {
      const segData = await API.getSegments();
      const metData = await API.getMetrics();
      this.currentSegmentData = segData;
      this.currentMetricsData = metData;

      // Update top header badges
      const activeSeg = segData.segments.find(s => s.segment_id === segData.active_segment_id);
      const slotNum = activeSeg ? activeSeg.occupied_slots : 0;
      document.getElementById('telemetry-active-head').textContent = `Seg ${segData.active_segment_id} : Slot ${slotNum}`;
      document.getElementById('telemetry-utilization').textContent = `${(segData.overall_utilization * 100).toFixed(1)}%`;
      document.getElementById('telemetry-waf').textContent = metData.metrics.write_amplification.toFixed(2);
      document.getElementById('telemetry-ops').textContent = metData.metrics.logical_ops_count;
    } catch (err) {
      console.warn('Telemetry update error:', err);
    }
  },

  async refreshAll() {
    await this.updateTelemetry();
    this.refreshDashboard();
  },

  // 1. Dashboard
  async refreshDashboard() {
    try {
      const [metricsRes, segmentsRes, diagRes] = await Promise.all([
        API.getMetrics(),
        API.getSegments(),
        API.getDatabaseDiagnostics(),
      ]);

      const m = metricsRes.metrics;
      const b = metricsRes.comparison_baseline;

      // Update KPI cards
      document.getElementById('kpi-active-files').textContent = m.current_valid_records;
      document.getElementById('kpi-logical-writes').textContent = m.logical_writes_count;
      document.getElementById('kpi-logical-bytes').textContent = this.formatBytes(m.logical_bytes_requested);
      document.getElementById('kpi-physical-bytes').textContent = this.formatBytes(m.modelled_physical_bytes_written);
      document.getElementById('kpi-waf').textContent = `${m.write_amplification}x`;
      document.getElementById('kpi-waf-sub').textContent = `Overhead: ${(m.cleaning_overhead_ratio * 100).toFixed(1)}%`;
      document.getElementById('kpi-total-appends').textContent = m.log_append_records_count;
      document.getElementById('kpi-cleanings').textContent = m.cleanings_count;
      document.getElementById('kpi-reclaimed-bytes').textContent = this.formatBytes(m.total_space_reclaimed_bytes);
      document.getElementById('kpi-erase-events').textContent = m.total_erase_events;
      document.getElementById('kpi-utilization').textContent = `${(m.overall_utilization * 100).toFixed(1)}%`;

      // Update Database Pill
      const dbPill = document.getElementById('db-status-pill-text');
      const dbDot = document.getElementById('db-status-dot');
      if (diagRes.diagnostics.db_type === 'POSTGRESQL' && diagRes.diagnostics.is_connected) {
        dbPill.textContent = 'PostgreSQL: Online';
        dbDot.className = 'status-dot';
      } else {
        dbPill.textContent = 'SQLite Dual Mode';
        dbDot.className = 'status-dot warning';
      }

      // Update Charts
      ChartsManager.updateDashboardCharts(m, b);
    } catch (err) {
      console.error('Dashboard refresh failed:', err);
    }
  },

  // 2. File Manager
  bindFileManager() {
    // Search input
    const searchInput = document.getElementById('file-search-input');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => {
        this.refreshFileManager(e.target.value);
      });
    }

    // Create file form submit
    const createForm = document.getElementById('form-create-file');
    if (createForm) {
      createForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const path = document.getElementById('create-file-path').value;
        const type = document.getElementById('create-file-type').value;
        const content = document.getElementById('create-file-content').value;

        try {
          const res = await API.createFile(path, content, type);
          this.showToast(res.message, 'success');
          this.closeModal('modal-create-file');
          createForm.reset();
          this.refreshFileManager();
          this.updateTelemetry();
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }

    // Update file form submit
    const updateForm = document.getElementById('form-edit-file');
    if (updateForm) {
      updateForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fileId = document.getElementById('edit-file-id').value;
        const content = document.getElementById('edit-file-content').value;

        try {
          const res = await API.updateFile(fileId, content);
          this.showToast(res.message, 'success');
          this.closeModal('modal-edit-file');
          this.refreshFileManager();
          this.updateTelemetry();
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }
  },

  async refreshFileManager(searchQuery = '') {
    try {
      const res = await API.getFiles(searchQuery);
      const tbody = document.getElementById('files-table-body');
      tbody.innerHTML = '';

      if (!res.files || res.files.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 24px; color: var(--text-subtle);">No active files found. Click "Create File" to append a new file.</td></tr>`;
        return;
      }

      res.files.forEach(f => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><strong>${f.file_path}</strong></td>
          <td><span class="badge badge-update">${f.file_type || 'txt'}</span></td>
          <td><span class="badge badge-valid">v${f.current_version}</span></td>
          <td>${this.formatBytes(f.payload_size || 0)}</td>
          <td><span class="table-code">Seg ${f.segment_id} : Slot ${f.slot_num}</span></td>
          <td><span class="table-code">${f.checksum ? f.checksum.substring(0, 8) : 'N/A'}</span></td>
          <td>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-secondary btn-sm" onclick="App.openEditFileModal('${f.file_id}')">Edit</button>
              <button class="btn btn-secondary btn-sm" onclick="App.openVersionHistoryModal('${f.file_id}')">History</button>
              <button class="btn btn-secondary btn-sm" onclick="App.downloadFile('${f.file_id}', '${f.file_path}')">Download</button>
              <button class="btn btn-danger btn-sm" onclick="App.confirmDeleteFile('${f.file_id}', '${f.file_path}')">Delete</button>
            </div>
          </td>
        `;
        tbody.appendChild(tr);
      });
    } catch (err) {
      console.error('Failed to load files:', err);
    }
  },

  async openEditFileModal(fileId) {
    try {
      const res = await API.readFile(fileId);
      document.getElementById('edit-file-id').value = fileId;
      document.getElementById('edit-file-path-display').textContent = res.file.file_path;
      document.getElementById('edit-file-version-display').textContent = `Current: v${res.file.current_version}`;
      document.getElementById('edit-file-content').value = res.file.content || '';
      this.openModal('modal-edit-file');
    } catch (err) {
      this.showToast(err.message, 'error');
    }
  },

  async openVersionHistoryModal(fileId) {
    try {
      const res = await API.getFileVersions(fileId);
      const list = document.getElementById('version-history-list');
      list.innerHTML = '';

      if (!res.versions || res.versions.length === 0) {
        list.innerHTML = `<p style="color:var(--text-subtle);">No historical versions recorded.</p>`;
      } else {
        res.versions.forEach(v => {
          const item = document.createElement('div');
          item.className = 'history-item';
          item.style = 'display:flex; justify-content:space-between; align-items:center; padding:10px 14px; background:var(--bg-card); border-radius:var(--radius-sm); margin-bottom:8px; border:1px solid var(--border-color);';
          item.innerHTML = `
            <div>
              <strong style="color:var(--accent-yellow);">Version ${v.version}</strong>
              <span class="badge badge-update" style="margin-left:8px;">${v.record_type}</span>
              <div style="font-size:0.75rem; color:var(--text-subtle); margin-top:2px;">
                Record: ${v.record_id} | Location: Seg ${v.segment_id} Slot ${v.slot_num} | Size: ${v.payload_size} bytes
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" onclick="App.restoreFileVersion('${fileId}', ${v.version})">Restore</button>
          `;
          list.appendChild(item);
        });
      }

      this.openModal('modal-version-history');
    } catch (err) {
      this.showToast(err.message, 'error');
    }
  },

  async restoreFileVersion(fileId, version) {
    try {
      const res = await API.restoreVersion(fileId, version);
      this.showToast(res.message, 'success');
      this.closeModal('modal-version-history');
      this.refreshFileManager();
      this.updateTelemetry();
    } catch (err) {
      this.showToast(err.message, 'error');
    }
  },

  async downloadFile(fileId, filePath) {
    try {
      const res = await API.readFile(fileId);
      const blob = new Blob([res.file.content || ''], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filePath.split('/').pop() || 'flashfs_file.txt';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      this.showToast(err.message, 'error');
    }
  },

  confirmDeleteFile(fileId, filePath) {
    if (confirm(`Are you sure you want to delete '${filePath}'?\nIn LFS, this will append a TOMBSTONE record and obsolete prior records.`)) {
      this.executeDeleteFile(fileId);
    }
  },

  async executeDeleteFile(fileId) {
    try {
      const res = await API.deleteFile(fileId);
      this.showToast(res.message, 'success');
      this.refreshFileManager();
      this.updateTelemetry();
    } catch (err) {
      this.showToast(err.message, 'error');
    }
  },

  // 3. Log Explorer
  async refreshLogExplorer(page = 1) {
    const filename = document.getElementById('log-filter-filename')?.value || '';
    const segment = document.getElementById('log-filter-segment')?.value || '';
    const type = document.getElementById('log-filter-type')?.value || '';
    const validity = document.getElementById('log-filter-validity')?.value || '';

    try {
      const res = await API.getLogRecords({
        page,
        pageSize: 20,
        filename,
        segment,
        type,
        validity,
      });

      const tbody = document.getElementById('log-table-body');
      tbody.innerHTML = '';

      if (!res.records || res.records.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:24px; color:var(--text-subtle);">No log records match the current filters.</td></tr>`;
      } else {
        res.records.forEach(r => {
          const tr = document.createElement('tr');
          const typeBadge = {
            'CREATE': 'badge-create',
            'UPDATE': 'badge-update',
            'DELETE': 'badge-delete',
            'CLEAN_COPY': 'badge-clean-copy',
            'CHECKPOINT': 'badge-sealed',
          }[r.record_type] || 'badge-update';

          const valBadge = r.validity === 'VALID' ? 'badge-valid' : 'badge-obsolete';

          tr.innerHTML = `
            <td><strong style="color:var(--accent-yellow);">#${r.seq_num}</strong></td>
            <td><span class="table-code">${r.record_id}</span></td>
            <td><strong>${r.file_path}</strong></td>
            <td>v${r.version}</td>
            <td><span class="badge ${typeBadge}">${r.record_type}</span></td>
            <td>${r.total_size} B <small style="color:var(--text-subtle);">(${r.payload_size}+${r.metadata_size})</small></td>
            <td><span class="table-code">Seg ${r.segment_id} : ${r.slot_num}</span></td>
            <td>
              <span class="badge ${valBadge}">${r.validity}</span>
              ${r.invalidation_reason ? `<div style="font-size:0.7rem; color:var(--text-subtle); max-width:200px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${r.invalidation_reason}">${r.invalidation_reason}</div>` : ''}
            </td>
            <td><span class="table-code">${r.checksum ? r.checksum.substring(0, 8) : ''}</span></td>
          `;
          tbody.appendChild(tr);
        });
      }

      // Pagination
      const totalPages = Math.max(1, Math.ceil(res.total / res.page_size));
      document.getElementById('log-page-info').textContent = `Page ${res.page} of ${totalPages} (${res.total} records)`;
      document.getElementById('log-btn-prev').disabled = res.page <= 1;
      document.getElementById('log-btn-next').disabled = res.page >= totalPages;
      document.getElementById('log-btn-prev').onclick = () => this.refreshLogExplorer(res.page - 1);
      document.getElementById('log-btn-next').onclick = () => this.refreshLogExplorer(res.page + 1);

    } catch (err) {
      console.error('Failed to load log records:', err);
    }
  },

  // 4. Segment Visualizer
  bindVisualizerControls() {
    // Step operation button
    const btnStep = document.getElementById('btn-visualizer-step');
    if (btnStep) {
      btnStep.addEventListener('click', async () => {
        try {
          // Synthetic single create or update
          const rand = Math.random();
          if (rand < 0.4) {
            await API.createFile(`/data/step_${Date.now() % 1000}.txt`, 'Step append content', 'txt');
          } else {
            const filesRes = await API.getFiles();
            if (filesRes.files && filesRes.files.length > 0) {
              const target = filesRes.files[Math.floor(Math.random() * filesRes.files.length)];
              await API.updateFile(target.file_id, `Updated at ${new Date().toLocaleTimeString()}`);
            } else {
              await API.createFile(`/data/step_${Date.now() % 1000}.txt`, 'Step append initial', 'txt');
            }
          }
          this.refreshSegmentVisualizer();
          this.updateTelemetry();
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }

    // Run Cleaner button
    const btnClean = document.getElementById('btn-visualizer-clean');
    if (btnClean) {
      btnClean.addEventListener('click', async () => {
        const policy = document.getElementById('visualizer-clean-policy').value;
        const victimInput = document.getElementById('visualizer-clean-victim').value;
        try {
          const res = await API.cleanSegment(policy, victimInput);
          this.showToast(res.cleaning_result.message, res.success ? 'success' : 'error');
          this.refreshSegmentVisualizer();
          this.updateTelemetry();
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }

    // Auto Play button
    const btnAuto = document.getElementById('btn-visualizer-autoplay');
    if (btnAuto) {
      btnAuto.addEventListener('click', () => {
        if (this.autoPlayInterval) {
          clearInterval(this.autoPlayInterval);
          this.autoPlayInterval = null;
          btnAuto.textContent = 'Auto-Play';
          btnAuto.className = 'btn btn-primary btn-sm';
        } else {
          btnAuto.textContent = 'Pause';
          btnAuto.className = 'btn btn-danger btn-sm';
          this.autoPlayInterval = setInterval(() => {
            document.getElementById('btn-visualizer-step').click();
          }, 800);
        }
      });
    }

    // Format disk button
    const btnFormat = document.getElementById('btn-format-disk');
    if (btnFormat) {
      btnFormat.addEventListener('click', async () => {
        if (confirm('Format Simulated Disk?\nAll active segment allocations will be cleared.')) {
          try {
            const res = await API.formatDisk();
            this.showToast(res.message, 'info');
            this.refreshAll();
          } catch (err) {
            this.showToast(err.message, 'error');
          }
        }
      });
    }
  },

  async refreshSegmentVisualizer() {
    try {
      const res = await API.getSegments();
      const container = document.getElementById('segments-grid-container');
      container.innerHTML = '';

      res.segments.forEach(seg => {
        const card = document.createElement('div');
        const isActive = seg.segment_id === res.active_segment_id;
        card.className = `segment-card ${isActive ? 'is-active' : ''}`;

        const stateBadgeClass = {
          'ACTIVE': 'badge-active',
          'SEALED': 'badge-sealed',
          'FREE': 'badge-free',
          'CLEANING': 'badge-cleaning',
        }[seg.state] || 'badge-sealed';

        // Progress breakdown
        const total = seg.total_capacity_bytes || 1;
        const validPct = ((seg.valid_bytes / total) * 100).toFixed(1);
        const obsoletePct = ((seg.obsolete_bytes / total) * 100).toFixed(1);
        const freePct = Math.max(0, 100 - validPct - obsoletePct).toFixed(1);

        card.innerHTML = `
          <div class="segment-header">
            <div class="segment-id-tag">
              Seg ${seg.segment_id}
              ${isActive ? '<span class="badge badge-active">HEAD</span>' : ''}
            </div>
            <span class="badge ${stateBadgeClass}">${seg.state}</span>
          </div>

          <div class="segment-stats-mini">
            <span>Util: ${(seg.utilization * 100).toFixed(0)}%</span>
            <span>Wear: ${seg.erase_count} erases</span>
            <span>${seg.occupied_slots}/${seg.slot_count} slots</span>
          </div>

          <div class="segment-progress">
            <div class="progress-valid" style="width: ${validPct}%" title="Valid: ${validPct}%"></div>
            <div class="progress-obsolete" style="width: ${obsoletePct}%" title="Obsolete: ${obsoletePct}%"></div>
            <div class="progress-free" style="width: ${freePct}%" title="Free: ${freePct}%"></div>
          </div>

          <div class="slots-grid" id="slots-grid-${seg.segment_id}"></div>
        `;

        container.appendChild(card);

        // Populate slots
        const slotsGrid = card.querySelector(`#slots-grid-${seg.segment_id}`);
        seg.slots.forEach((slot, sIdx) => {
          const slotBox = document.createElement('div');

          if (!slot) {
            slotBox.className = 'slot-box state-free';
            slotBox.innerHTML = `<span class="slot-index">${sIdx}</span><span style="opacity:0.4;">EMPTY</span>`;
          } else {
            let stateClass = 'state-valid';
            if (slot.validity === 'OBSOLETE') {
              stateClass = slot.record_type === 'DELETE' ? 'state-tombstone' : 'state-obsolete';
            } else if (slot.is_cleaning_copy) {
              stateClass = 'state-copy';
            }

            const fileName = slot.file_path ? slot.file_path.split('/').pop() : 'rec';
            slotBox.className = `slot-box ${stateClass}`;
            slotBox.innerHTML = `
              <span class="slot-index">${sIdx}</span>
              <span class="slot-name">${fileName}</span>
              <span class="slot-ver">v${slot.version}</span>
            `;

            // Hover tooltip
            slotBox.title = `Record ID: ${slot.record_id}\nFile: ${slot.file_path}\nVersion: v${slot.version}\nType: ${slot.record_type}\nSize: ${slot.total_size} B\nValidity: ${slot.validity}${slot.invalidation_reason ? ` (${slot.invalidation_reason})` : ''}`;
          }

          slotsGrid.appendChild(slotBox);
        });
      });

    } catch (err) {
      console.error('Failed to load segments:', err);
    }
  },

  // 5. Workload Lab
  bindWorkloadLab() {
    const scenarioSelect = document.getElementById('workload-scenario-select');
    const customConfigPanel = document.getElementById('custom-workload-config');

    if (scenarioSelect && customConfigPanel) {
      scenarioSelect.addEventListener('change', (e) => {
        customConfigPanel.style.display = e.target.value === 'CUSTOM' ? 'block' : 'none';
      });
    }

    const btnRun = document.getElementById('btn-run-workload');
    if (btnRun) {
      btnRun.addEventListener('click', async () => {
        const scenario = scenarioSelect.value;
        const seed = parseInt(document.getElementById('workload-seed').value, 10) || 42;
        const policy = document.getElementById('workload-clean-policy').value;

        const payload = {
          scenario,
          seed,
          cleaning_policy: policy,
        };

        if (scenario === 'CUSTOM') {
          payload.total_ops = parseInt(document.getElementById('custom-total-ops').value, 10);
          payload.initial_files = parseInt(document.getElementById('custom-init-files').value, 10);
          payload.min_file_size = parseInt(document.getElementById('custom-min-size').value, 10);
          payload.max_file_size = parseInt(document.getElementById('custom-max-size').value, 10);
          payload.create_ratio = parseFloat(document.getElementById('custom-ratio-create').value);
          payload.update_ratio = parseFloat(document.getElementById('custom-ratio-update').value);
          payload.read_ratio = parseFloat(document.getElementById('custom-ratio-read').value);
          payload.delete_ratio = parseFloat(document.getElementById('custom-ratio-delete').value);
          payload.skew_hot_cold = document.getElementById('custom-skew-hot').checked;
        }

        const term = document.getElementById('workload-terminal');
        term.textContent = `[*] Starting deterministic benchmark execution: ${scenario} (Seed: ${seed}, GC: ${policy})...\n`;
        btnRun.disabled = true;

        try {
          const res = await API.runWorkload(payload);
          term.textContent += `[+] Workload complete! Executed ${res.operations_executed} / ${res.operations_requested} operations.\n`;
          term.textContent += `[+] Write Amplification Factor: ${res.metrics_summary.write_amplification}x\n`;
          term.textContent += `[+] Physical Writes: ${res.metrics_summary.modelled_physical_bytes_written} bytes | Logical: ${res.metrics_summary.logical_bytes_requested} bytes\n`;
          term.textContent += `[+] Cleanings: ${res.metrics_summary.cleanings_count} cycles | Space Reclaimed: ${res.metrics_summary.total_space_reclaimed_bytes} bytes\n`;

          if (res.errors && res.errors.length > 0) {
            term.textContent += `[!] Warnings/Errors:\n  ${res.errors.join('\n  ')}\n`;
          }

          this.showToast('Workload experiment completed and persisted to PostgreSQL!', 'success');
          this.updateTelemetry();
          this.refreshWorkloadHistory();
        } catch (err) {
          term.textContent += `[!] Execution failed: ${err.message}\n`;
          this.showToast(err.message, 'error');
        } finally {
          btnRun.disabled = false;
        }
      });
    }
  },

  async refreshWorkloadHistory() {
    try {
      const res = await API.getWorkloadRuns();
      const tbody = document.getElementById('workload-runs-table-body');
      tbody.innerHTML = '';

      if (!res.runs || res.runs.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:18px; color:var(--text-subtle);">No historical runs saved. Run a scenario above.</td></tr>`;
        return;
      }

      res.runs.forEach(r => {
        const m = r.metrics_summary || {};
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><span class="table-code">${r.run_id}</span></td>
          <td><strong>${r.scenario}</strong></td>
          <td><span class="badge badge-update">${r.cleaning_policy}</span></td>
          <td>${r.random_seed}</td>
          <td>${r.operation_count} ops</td>
          <td><strong style="color:var(--accent-yellow);">${m.write_amplification || 1.0}x</strong></td>
          <td><span class="badge ${r.run_status === 'COMPLETED' ? 'badge-valid' : 'badge-obsolete'}">${r.run_status}</span></td>
        `;
        tbody.appendChild(tr);
      });
    } catch (err) {
      console.error('Failed to load workload history:', err);
    }
  },

  // 6. Performance Analytics
  async refreshAnalytics() {
    try {
      const [metRes, segRes] = await Promise.all([
        API.getMetrics(),
        API.getSegments(),
      ]);

      ChartsManager.updateAnalyticsCharts(metRes.snapshots, segRes.segments);

      // Populate analytics breakdown
      const m = metRes.metrics;
      document.getElementById('analytics-log-appends').textContent = `${m.log_append_records_count} records (${this.formatBytes(m.log_append_bytes)})`;
      document.getElementById('analytics-clean-copies').textContent = `${m.cleaning_copy_records_count} records (${this.formatBytes(m.cleaning_copy_bytes)})`;
      document.getElementById('analytics-waf-val').textContent = `${m.write_amplification}x`;
      document.getElementById('analytics-overhead-pct').textContent = `${(m.cleaning_overhead_ratio * 100).toFixed(1)}%`;
      document.getElementById('analytics-total-phys').textContent = this.formatBytes(m.modelled_physical_bytes_written);
    } catch (err) {
      console.error('Failed to load analytics:', err);
    }
  },

  // 7. Experiment Comparison
  async refreshComparison() {
    try {
      const res = await API.getWorkloadRuns();
      ChartsManager.updateComparisonChart(res.runs);

      const tbody = document.getElementById('comparison-table-body');
      tbody.innerHTML = '';

      if (!res.runs || res.runs.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--text-subtle);">No completed runs to compare. Execute runs in the Workload Lab.</td></tr>`;
        return;
      }

      res.runs.forEach(r => {
        const m = r.metrics_summary || {};
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><strong>${r.scenario}</strong></td>
          <td><span class="badge badge-update">${r.cleaning_policy}</span></td>
          <td>${r.random_seed}</td>
          <td>${this.formatBytes(m.logical_bytes_requested || 0)}</td>
          <td>${this.formatBytes(m.modelled_physical_bytes_written || 0)}</td>
          <td><strong style="color:var(--accent-yellow);">${m.write_amplification || 1.0}x</strong></td>
          <td>${m.cleanings_count || 0}</td>
        `;
        tbody.appendChild(tr);
      });
    } catch (err) {
      console.error('Failed to load comparison data:', err);
    }
  },

  // 8. Recovery Lab
  bindRecoveryLab() {
    const btnCp = document.getElementById('btn-create-checkpoint');
    if (btnCp) {
      btnCp.addEventListener('click', async () => {
        try {
          const res = await API.createCheckpoint();
          this.showToast(res.message, 'success');
          this.refreshRecoveryLab();
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }

    const btnSim = document.getElementById('btn-simulate-recovery');
    if (btnSim) {
      btnSim.addEventListener('click', async () => {
        const crashSeq = document.getElementById('recovery-crash-seq').value;
        const torn = document.getElementById('recovery-simulate-torn').checked;

        try {
          const res = await API.simulateRecovery(crashSeq, torn);
          const r = res.report;

          document.getElementById('recovery-report-panel').style.display = 'block';
          document.getElementById('rep-checkpoint-used').textContent = r.checkpoint_id_used || 'NONE (Initial state)';
          document.getElementById('rep-replayed-count').textContent = r.records_replayed;
          document.getElementById('rep-torn-count').textContent = r.torn_records_discarded;
          document.getElementById('rep-active-recovered').textContent = r.active_files_recovered;
          document.getElementById('rep-integrity-status').textContent = r.integrity_verified ? 'VERIFIED (PASS)' : 'CORRUPTED/TORN DETECTED';
          document.getElementById('rep-integrity-status').className = r.integrity_verified ? 'badge badge-valid' : 'badge badge-obsolete';
          document.getElementById('rep-duration').textContent = `${r.recovery_duration_ms} ms`;
          document.getElementById('rep-message').textContent = r.message;

          this.showToast('Crash recovery simulation finished!', 'success');
        } catch (err) {
          this.showToast(err.message, 'error');
        }
      });
    }
  },

  async refreshRecoveryLab() {
    try {
      const res = await API.getCheckpoints();
      const list = document.getElementById('checkpoints-timeline');
      list.innerHTML = '';

      if (!res.checkpoints || res.checkpoints.length === 0) {
        list.innerHTML = `<p style="color:var(--text-subtle); padding:12px;">No checkpoints created yet. Click "Create Checkpoint" above.</p>`;
        return;
      }

      res.checkpoints.forEach(cp => {
        const item = document.createElement('div');
        item.style = 'padding:10px 14px; background:var(--bg-card); border-radius:var(--radius-sm); margin-bottom:8px; border:1px solid var(--border-color); display:flex; justify-content:space-between; align-items:center;';
        item.innerHTML = `
          <div>
            <strong style="color:var(--accent-yellow);">${cp.checkpoint_id}</strong>
            <span style="margin-left:8px; font-size:0.75rem; color:var(--text-muted);">Committed Sequence: #${cp.seq_num}</span>
            <div style="font-size:0.72rem; color:var(--text-subtle);">Active Log Head: Seg ${cp.active_segment_id} Slot ${cp.active_slot_num} | Files: ${Object.keys(cp.index_snapshot).length}</div>
          </div>
          <span class="badge badge-valid">VALID</span>
        `;
        list.appendChild(item);
      });
    } catch (err) {
      console.error('Failed to load recovery lab:', err);
    }
  },

  // 9. Database Explorer & Diagnostics
  bindDiagnostics() {
    const btnTest = document.getElementById('btn-test-db-connection');
    if (btnTest) {
      btnTest.addEventListener('click', async () => {
        btnTest.disabled = true;
        try {
          const res = await API.testDatabaseConnection();
          this.showToast(res.success ? 'Database connection successful!' : 'PostgreSQL offline - running in SQLite fallback mode', res.success ? 'success' : 'info');
          this.refreshDiagnostics();
        } catch (err) {
          this.showToast(err.message, 'error');
        } finally {
          btnTest.disabled = false;
        }
      });
    }
  },

  async refreshDiagnostics() {
    try {
      const res = await API.getDatabaseDiagnostics();
      const d = res.diagnostics;

      document.getElementById('diag-db-type').textContent = d.db_type;
      document.getElementById('diag-db-type').className = d.db_type === 'POSTGRESQL' ? 'badge badge-valid' : 'badge badge-update';
      document.getElementById('diag-host').textContent = d.host;
      document.getElementById('diag-port').textContent = d.port;
      document.getElementById('diag-database').textContent = d.database;
      document.getElementById('diag-user').textContent = d.user;
      document.getElementById('diag-latency').textContent = `${d.latency_ms} ms`;
      document.getElementById('diag-version').textContent = d.version;
      document.getElementById('diag-status').textContent = d.integrity_status;

      // Table counts
      const countsGrid = document.getElementById('diag-tables-grid');
      countsGrid.innerHTML = '';
      if (d.table_counts) {
        Object.entries(d.table_counts).forEach(([tbl, count]) => {
          const card = document.createElement('div');
          card.style = 'padding:12px; background:var(--bg-card); border-radius:var(--radius-sm); border:1px solid var(--border-color);';
          card.innerHTML = `
            <div style="font-size:0.75rem; color:var(--text-muted); text-transform:uppercase;">${tbl}</div>
            <div style="font-size:1.4rem; font-weight:700; color:var(--text-main); font-family:var(--font-mono);">${count}</div>
          `;
          countsGrid.appendChild(card);
        });
      }
    } catch (err) {
      console.error('Failed to load diagnostics:', err);
    }
  },

  // Modal helpers
  bindModals() {
    document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.modal-overlay').forEach(m => m.classList.remove('active'));
      });
    });

    const btnOpenCreate = document.getElementById('btn-open-create-modal');
    if (btnOpenCreate) {
      btnOpenCreate.addEventListener('click', () => this.openModal('modal-create-file'));
    }
  },

  openModal(modalId) {
    const m = document.getElementById(modalId);
    if (m) m.classList.add('active');
  },

  closeModal(modalId) {
    const m = document.getElementById(modalId);
    if (m) m.classList.remove('active');
  },

  // Utility helpers
  formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  },

  showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.3s ease';
      setTimeout(() => container.removeChild(toast), 300);
    }, 3500);
  },
};

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => App.init());
window.App = App;
