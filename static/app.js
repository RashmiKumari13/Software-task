document.addEventListener('DOMContentLoaded', () => {
  const auditForm = document.getElementById('auditForm');
  const urlInput = document.getElementById('urlInput');
  const forceRefresh = document.getElementById('forceRefresh');
  const auditBtn = document.getElementById('auditBtn');
  const btnText = auditBtn.querySelector('.btn-text');
  const spinner = auditBtn.querySelector('.spinner');

  const errorBox = document.getElementById('errorBox');
  const errorTitle = document.getElementById('errorTitle');
  const errorMessage = document.getElementById('errorMessage');
  const errorReqId = document.getElementById('errorReqId');
  const errorTime = document.getElementById('errorTime');

  const resultsContainer = document.getElementById('resultsContainer');
  const gaugeFill = document.getElementById('gaugeFill');
  const scoreValue = document.getElementById('scoreValue');
  const gradeBadge = document.getElementById('gradeBadge');
  const auditedUrlTitle = document.getElementById('auditedUrlTitle');
  const cacheBadge = document.getElementById('cacheBadge');
  const statusBadge = document.getElementById('statusBadge');
  const timeBadge = document.getElementById('timeBadge');

  const statSecurity = document.getElementById('statSecurity');
  const statSEO = document.getElementById('statSEO');
  const statSSL = document.getElementById('statSSL');
  const statSize = document.getElementById('statSize');

  const securityList = document.getElementById('securityList');
  const seoDetails = document.getElementById('seoDetails');
  const sslDetails = document.getElementById('sslDetails');
  const perfDetails = document.getElementById('perfDetails');
  const secScoreVal = document.getElementById('secScoreVal');
  const seoScoreVal = document.getElementById('seoScoreVal');
  const sslStatusVal = document.getElementById('sslStatusVal');
  const latencyVal = document.getElementById('latencyVal');

  // Preset button listeners
  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      urlInput.value = btn.dataset.url;
      auditForm.dispatchEvent(new Event('submit'));
    });
  });

  auditForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const url = urlInput.value.trim();
    if (!url) return;

    // Reset UI state
    hideError();
    resultsContainer.classList.add('hidden');
    setLoading(true);

    try {
      const response = await fetch('/api/v1/audit', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          url: url,
          force_refresh: forceRefresh.checked
        })
      });

      const data = await response.json();
      const isCacheHit = response.headers.get('X-Cache') === 'HIT' || data.cached === true;

      if (!response.ok) {
        const err = data.error || {};
        showError(
          err.code || 'AUDIT_FAILED',
          err.message || 'An error occurred while auditing the URL.',
          err.request_id || response.headers.get('X-Request-ID'),
          err.timestamp
        );
      } else {
        renderResults(data, isCacheHit);
      }
    } catch (err) {
      showError('NETWORK_ERROR', 'Failed to connect to Page Pulse API backend.', 'client-err', new Date().toISOString());
    } finally {
      setLoading(false);
    }
  });

  function setLoading(loading) {
    auditBtn.disabled = loading;
    if (loading) {
      btnText.classList.add('hidden');
      spinner.classList.remove('hidden');
    } else {
      btnText.classList.remove('hidden');
      spinner.classList.add('hidden');
    }
  }

  function showError(code, msg, reqId, time) {
    errorTitle.textContent = `Error: ${code}`;
    errorMessage.textContent = msg;
    errorReqId.textContent = reqId ? `Request ID: ${reqId}` : '';
    errorTime.textContent = time ? `Timestamp: ${time}` : '';
    errorBox.classList.remove('hidden');
  }

  function hideError() {
    errorBox.classList.add('hidden');
  }

  function renderResults(data, isCacheHit) {
    auditedUrlTitle.textContent = data.url;

    // Badges
    cacheBadge.textContent = isCacheHit ? 'HIT (Cached)' : 'MISS (Fresh)';
    cacheBadge.className = `badge ${isCacheHit ? 'badge-cache' : 'badge-status'}`;

    statusBadge.textContent = `${data.status_code} ${data.status_text}`;
    statusBadge.className = `badge ${data.status_code < 400 ? 'badge-status' : 'badge-cache'}`;

    timeBadge.textContent = `${data.performance.response_time_ms}ms`;

    // Scores
    const score = data.pulse_score;
    scoreValue.textContent = score;
    gradeBadge.textContent = data.grade;
    gradeBadge.style.background = getScoreColor(score);

    // SVG Gauge (314 is full circumference)
    const offset = 314 - (314 * score) / 100;
    gaugeFill.style.strokeDashoffset = offset;
    gaugeFill.style.stroke = getScoreColor(score);

    // Summary Quick Stats
    statSecurity.textContent = `${data.security.score}%`;
    statSEO.textContent = `${data.seo.score}%`;
    statSSL.textContent = data.ssl.valid ? 'Valid' : (data.ssl.is_secure ? 'Invalid' : 'Insecure');
    statSize.textContent = `${(data.performance.content_length_bytes / 1024).toFixed(1)} KB`;

    // Card 1: Security Headers
    secScoreVal.textContent = `${data.security.score} / 100`;
    const secHeaders = [
      { name: 'Strict-Transport-Security (HSTS)', pass: data.security.strict_transport_security },
      { name: 'Content-Security-Policy (CSP)', pass: data.security.content_security_policy },
      { name: 'X-Frame-Options', pass: data.security.x_frame_options },
      { name: 'X-Content-Type-Options', pass: data.security.x_content_type_options },
      { name: 'Referrer-Policy', pass: data.security.referrer_policy },
      { name: 'Permissions-Policy', pass: data.security.permissions_policy }
    ];
    securityList.innerHTML = secHeaders.map(h => `
      <li class="checklist-item">
        <span class="${h.pass ? 'icon-pass' : 'icon-fail'}">${h.pass ? '✓' : '✗'}</span>
        <span>${h.name}</span>
      </li>
    `).join('');

    // Card 2: SEO Details
    seoScoreVal.textContent = `${data.seo.score} / 100`;
    seoDetails.innerHTML = `
      <div class="detail-row"><span class="detail-label">Title Tag</span><span class="detail-val">${escapeHtml(data.seo.title || 'Missing')}</span></div>
      <div class="detail-row"><span class="detail-label">Meta Description</span><span class="detail-val">${escapeHtml(data.seo.meta_description || 'Missing')}</span></div>
      <div class="detail-row"><span class="detail-label">H1 Elements</span><span class="detail-val">${data.seo.h1_count} found</span></div>
      <div class="detail-row"><span class="detail-label">OpenGraph Tags</span><span class="detail-val">${data.seo.has_open_graph ? 'Present ✓' : 'Missing ✗'}</span></div>
      <div class="detail-row"><span class="detail-label">Canonical Tag</span><span class="detail-val">${data.seo.has_canonical ? 'Present ✓' : 'Missing ✗'}</span></div>
    `;

    // Card 3: SSL Details
    sslStatusVal.textContent = data.ssl.is_secure ? (data.ssl.valid ? 'Valid SSL' : 'SSL Error') : 'HTTP Only';
    sslDetails.innerHTML = `
      <div class="detail-row"><span class="detail-label">HTTPS Encrypted</span><span class="detail-val">${data.ssl.is_secure ? 'Yes ✓' : 'No ✗'}</span></div>
      <div class="detail-row"><span class="detail-label">Certificate Valid</span><span class="detail-val">${data.ssl.valid ? 'Yes ✓' : 'No ✗'}</span></div>
      <div class="detail-row"><span class="detail-label">Issuer</span><span class="detail-val">${escapeHtml(data.ssl.issuer || 'N/A')}</span></div>
      <div class="detail-row"><span class="detail-label">Expires In</span><span class="detail-val">${data.ssl.days_until_expiration !== null ? data.ssl.days_until_expiration + ' days' : 'N/A'}</span></div>
    `;

    // Card 4: Performance Details
    latencyVal.textContent = `${data.performance.response_time_ms}ms`;
    perfDetails.innerHTML = `
      <div class="detail-row"><span class="detail-label">HTTP Latency</span><span class="detail-val">${data.performance.response_time_ms} ms</span></div>
      <div class="detail-row"><span class="detail-label">Response Size</span><span class="detail-val">${(data.performance.content_length_bytes / 1024).toFixed(2)} KB</span></div>
      <div class="detail-row"><span class="detail-label">Content Encoding</span><span class="detail-val">${data.performance.is_compressed ? 'Compressed (gzip/br) ✓' : 'Uncompressed'}</span></div>
      <div class="detail-row"><span class="detail-label">Redirect Count</span><span class="detail-val">${data.performance.redirect_count}</span></div>
      <div class="detail-row"><span class="detail-label">Final URL</span><span class="detail-val">${escapeHtml(data.performance.final_url)}</span></div>
    `;

    resultsContainer.classList.remove('hidden');
  }

  function getScoreColor(score) {
    if (score >= 90) return '#10B981';
    if (score >= 75) return '#6366F1';
    if (score >= 60) return '#F59E0B';
    return '#EF4444';
  }

  function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
});
