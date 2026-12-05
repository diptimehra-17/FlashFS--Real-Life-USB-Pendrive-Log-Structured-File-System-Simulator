/**
 * FlashFS API Client Module.
 * Encapsulates all RESTful communication between the frontend and Flask backend.
 */

const API = {
  async _request(endpoint, options = {}) {
    try {
      const response = await fetch(endpoint, {
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          ...(options.headers || {}),
        },
        ...options,
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.error || `HTTP ${response.status}: ${response.statusText}`);
      }

      return data;
    } catch (err) {
      console.error(`API Error on [${options.method || 'GET'} ${endpoint}]:`, err);
      throw err;
    }
  },

  // Health
  getHealth() {
    return this._request('/api/health');
  },

  // File Operations
  getFiles(search = '') {
    const q = search ? `?search=${encodeURIComponent(search)}` : '';
    return this._request(`/api/files${q}`);
  },

  createFile(filePath, content, fileType = 'txt') {
    return this._request('/api/files', {
      method: 'POST',
      body: JSON.stringify({ file_path: filePath, content, file_type: fileType }),
    });
  },

  readFile(fileId) {
    return this._request(`/api/files/${encodeURIComponent(fileId)}`);
  },

  updateFile(fileId, content) {
    return this._request(`/api/files/${encodeURIComponent(fileId)}`, {
      method: 'PUT',
      body: JSON.stringify({ content }),
    });
  },

  deleteFile(fileId) {
    return this._request(`/api/files/${encodeURIComponent(fileId)}`, {
      method: 'DELETE',
    });
  },

  getFileVersions(fileId) {
    return this._request(`/api/files/${encodeURIComponent(fileId)}/versions`);
  },

  restoreVersion(fileId, version) {
    return this._request(`/api/files/${encodeURIComponent(fileId)}/restore`, {
      method: 'POST',
      body: JSON.stringify({ version: parseInt(version, 10) }),
    });
  },

  // Segments & Cleaner
  getSegments() {
    return this._request('/api/segments');
  },

  cleanSegment(policy = 'GREEDY', victimId = null) {
    const payload = { policy };
    if (victimId !== null && victimId !== undefined && victimId !== '') {
      payload.victim_id = parseInt(victimId, 10);
    }
    return this._request('/api/segments/clean', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  formatDisk(segmentCount, slotsPerSegment) {
    const payload = {};
    if (segmentCount) payload.segment_count = parseInt(segmentCount, 10);
    if (slotsPerSegment) payload.slots_per_segment = parseInt(slotsPerSegment, 10);
    return this._request('/api/segments/format', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Log Explorer
  getLogRecords(params = {}) {
    const query = new URLSearchParams();
    if (params.page) query.set('page', params.page);
    if (params.pageSize) query.set('page_size', params.pageSize);
    if (params.filename) query.set('filename', params.filename);
    if (params.segment !== undefined && params.segment !== '') query.set('segment', params.segment);
    if (params.type) query.set('type', params.type);
    if (params.validity) query.set('validity', params.validity);
    return this._request(`/api/log-records?${query.toString()}`);
  },

  // Performance Metrics
  getMetrics() {
    return this._request('/api/metrics');
  },

  // Workload Lab
  runWorkload(config) {
    return this._request('/api/workloads/run', {
      method: 'POST',
      body: JSON.stringify(config),
    });
  },

  getWorkloadRuns() {
    return this._request('/api/workloads/runs');
  },

  // Recovery Lab
  createCheckpoint() {
    return this._request('/api/recovery/checkpoints', {
      method: 'POST',
    });
  },

  getCheckpoints() {
    return this._request('/api/recovery/checkpoints');
  },

  simulateRecovery(crashSeq, simulateTornWrite = false) {
    return this._request('/api/recovery/simulate', {
      method: 'POST',
      body: JSON.stringify({
        crash_seq: crashSeq !== undefined ? parseInt(crashSeq, 10) : undefined,
        simulate_torn_write: simulateTornWrite,
      }),
    });
  },

  getRecoveryHistory() {
    return this._request('/api/recovery/history');
  },

  // Database Diagnostics
  getDatabaseDiagnostics() {
    return this._request('/api/diagnostics/database');
  },

  testDatabaseConnection() {
    return this._request('/api/diagnostics/test-connection', {
      method: 'POST',
    });
  },
};

window.API = API;
