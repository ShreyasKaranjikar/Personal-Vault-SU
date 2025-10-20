// db_health.js - Database Health Monitor functionality

let refreshInterval;
let healthData = null;

// Load health data when page opens
document.addEventListener('DOMContentLoaded', function() {
  loadHealthData();
  // Auto-refresh every 30 seconds
  refreshInterval = setInterval(loadHealthData, 30000);
});

async function loadHealthData() {
  const elements = {
    healthScore: document.getElementById('healthScore'),
    healthStatus: document.getElementById('healthStatus'),
    healthProgress: document.getElementById('healthProgress'),
    totalEntries: document.getElementById('totalEntries'),
    dbSize: document.getElementById('dbSize'),
    idRange: document.getElementById('idRange'),
    idEfficiency: document.getElementById('idEfficiency'),
    efficiencyProgress: document.getElementById('efficiencyProgress'),
    performanceStatus: document.getElementById('performanceStatus'),
    recommendations: document.getElementById('recommendations'),
    lastUpdated: document.getElementById('lastUpdated')
  };

  // Show loading state
  Object.values(elements).forEach(el => {
    if (el && el.classList) {
      el.classList.add('pulse');
    }
  });

  try {
    const response = await fetch('/api/database/health');

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();

    if (data.error) {
      throw new Error(data.error);
    }

    healthData = data;
    const health = data.health;

    // Update metrics
    elements.totalEntries.textContent = health.total_entries.toLocaleString();
    elements.dbSize.textContent = health.database_size_mb + ' MB';
    elements.idRange.textContent = health.id_range;

    // Handle empty database case
    if (health.total_entries === 0) {
      handleEmptyDatabase(health, elements);
    } else {
      handleNormalDatabase(health, elements);
    }

  } catch (error) {
    console.error('Error loading health data:', error);
    handleLoadError(error, elements);
  } finally {
    // Remove loading state
    Object.values(elements).forEach(el => {
      if (el && el.classList) {
        el.classList.remove('pulse');
      }
    });
  }
}

function handleEmptyDatabase(health, elements) {
  elements.idEfficiency.textContent = '100%';
  elements.lastUpdated.textContent = 'Last updated: ' + (health.last_updated || new Date().toLocaleTimeString());

  // For empty database, show excellent health
  elements.healthScore.textContent = '100';
  elements.healthProgress.style.width = '100%';

  elements.healthStatus.textContent = 'Excellent';
  elements.healthStatus.className = 'status-badge status-excellent';
  elements.healthProgress.className = 'progress-fill progress-excellent';

  // Performance status
  elements.performanceStatus.textContent = 'Excellent';
  elements.efficiencyProgress.style.width = '100%';
  elements.efficiencyProgress.className = 'progress-fill progress-excellent';

  // Generate recommendations for empty database
  updateEmptyDatabaseRecommendations(elements.recommendations);
}

function handleNormalDatabase(health, elements) {
  elements.idEfficiency.textContent = health.id_efficiency_percent + '%';
  elements.lastUpdated.textContent = 'Last updated: ' + (health.last_updated || new Date().toLocaleTimeString());

  // Use the API's health status instead of calculating our own
  const healthScore = Math.min(100, Math.max(0, health.id_efficiency_percent));

  elements.healthScore.textContent = Math.round(healthScore);
  elements.healthProgress.style.width = healthScore + '%';

  // Set status and color based on API health_status
  let status, statusClass, progressClass;
  switch(health.health_status.toLowerCase()) {
    case 'excellent':
      status = 'Excellent';
      statusClass = 'status-excellent';
      progressClass = 'progress-excellent';
      break;
    case 'good':
      status = 'Good';
      statusClass = 'status-good';
      progressClass = 'progress-good';
      break;
    case 'fair':
      status = 'Fair';
      statusClass = 'status-fair';
      progressClass = 'progress-fair';
      break;
    case 'poor':
      status = 'Needs Attention';
      statusClass = 'status-poor';
      progressClass = 'progress-poor';
      break;
    default:
      status = health.health_status;
      statusClass = 'status-fair';
      progressClass = 'progress-fair';
  }

  elements.healthStatus.textContent = status;
  elements.healthStatus.className = `status-badge ${statusClass}`;
  elements.healthProgress.className = `progress-fill ${progressClass}`;

  // Performance status
  elements.performanceStatus.textContent = health.health_status;
  elements.efficiencyProgress.style.width = health.id_efficiency_percent + '%';

  // Set efficiency progress bar color
  let efficiencyProgressClass;
  if (health.id_efficiency_percent > 75) {
    efficiencyProgressClass = 'progress-excellent';
  } else if (health.id_efficiency_percent > 50) {
    efficiencyProgressClass = 'progress-good';
  } else if (health.id_efficiency_percent > 25) {
    efficiencyProgressClass = 'progress-fair';
  } else {
    efficiencyProgressClass = 'progress-poor';
  }
  elements.efficiencyProgress.className = `progress-fill ${efficiencyProgressClass}`;

  // Generate recommendations
  updateRecommendations(health, elements.recommendations);
}

function handleLoadError(error, elements) {
  elements.healthScore.textContent = 'Error';
  elements.healthStatus.textContent = 'Failed to load';
  elements.healthStatus.className = 'status-badge status-poor';

  elements.recommendations.innerHTML = `
    <div class="error-state">
      <i>❌</i>
      <div>Failed to load health data: ${error.message}</div>
      <button class="back-button" style="margin-top: 15px;" onclick="loadHealthData()">Retry</button>
    </div>
  `;
}

function updateEmptyDatabaseRecommendations(container) {
  const recommendations = [
    {
      icon: '📝',
      text: 'Start adding entries to your vault',
      priority: 'medium'
    },
    {
      icon: '💾',
      text: 'Database is clean and ready for new entries',
      priority: 'low'
    },
    {
      icon: '✅',
      text: 'Repair completed successfully - database is optimized',
      priority: 'low'
    }
  ];

  container.innerHTML = recommendations.map(rec => `
    <div class="recommendation">
      <i>${rec.icon}</i>
      <span>${rec.text}</span>
    </div>
  `).join('');
}

function updateRecommendations(health, container) {
  const recommendations = [];

  if (health.id_efficiency_percent < 25) {
    recommendations.push({
      icon: '🔧',
      text: 'Consider optimizing database to improve ID efficiency',
      priority: 'high'
    });
  }

  if (health.total_entries === 0) {
    recommendations.push({
      icon: '📝',
      text: 'Start adding entries to your vault',
      priority: 'medium'
    });
  }

  if (health.database_size_mb > 50) {
    recommendations.push({
      icon: '💾',
      text: 'Database size is growing, consider archiving old entries',
      priority: 'medium'
    });
  }

  if (health.id_efficiency_percent > 75 && health.health_status === 'Excellent') {
    recommendations.push({
      icon: '✅',
      text: 'Database is in excellent condition',
      priority: 'low'
    });
  }

  // Add repair recommendation if efficiency is very low
  if (health.id_efficiency_percent < 15) {
    recommendations.push({
      icon: '⚠️',
      text: 'Low ID efficiency detected. Consider running database repair',
      priority: 'high'
    });
  }

  // Add backup recommendation
  recommendations.push({
    icon: '💾',
    text: 'Regularly backup your database to prevent data loss',
    priority: 'medium'
  });

  if (recommendations.length === 0) {
    recommendations.push({
      icon: '👍',
      text: 'No recommendations at this time',
      priority: 'low'
    });
  }

  // Sort by priority
  const priorityOrder = { high: 3, medium: 2, low: 1 };
  recommendations.sort((a, b) => priorityOrder[b.priority] - priorityOrder[a.priority]);

  container.innerHTML = recommendations.map(rec => `
    <div class="recommendation">
      <i>${rec.icon}</i>
      <span>${rec.text}</span>
    </div>
  `).join('');
}

async function refreshHealth() {
  const refreshBtn = document.querySelector('.action-button:nth-child(1)');
  refreshBtn.classList.add('loading');

  await loadHealthData();

  setTimeout(() => {
    refreshBtn.classList.remove('loading');
  }, 1000);
}

function confirmAction(action) {
  const dialog = document.createElement('div');
  dialog.className = 'confirmation-dialog';

  let message, actionFunction;

  if (action === 'optimize') {
    message = 'Are you sure you want to optimize the database? This may take a few moments.';
    actionFunction = optimizeDatabase;
  } else if (action === 'repair') {
    message = 'Are you sure you want to repair the database? This operation cannot be undone.';
    actionFunction = repairDatabase;
  }

  dialog.innerHTML = `
    <div class="confirmation-content">
      <h3>Confirm Action</h3>
      <p>${message}</p>
      <div class="confirmation-buttons">
        <button class="confirmation-button cancel-button" onclick="this.closest('.confirmation-dialog').remove()">Cancel</button>
        <button class="confirmation-button confirm-button" onclick="this.closest('.confirmation-dialog').remove(); ${actionFunction.name}()">Confirm</button>
      </div>
    </div>
  `;

  document.body.appendChild(dialog);
}

async function optimizeDatabase() {
  const optimizeBtn = document.querySelector('.action-button:nth-child(2)');
  optimizeBtn.classList.add('loading');

  try {
    const response = await fetch('/api/database/optimize', {
      method: 'POST'
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();

    if (data.success) {
      showHealthNotification('Database optimized successfully!', 'success');
      await loadHealthData(); // Refresh data
    } else {
      showHealthNotification('Optimization failed: ' + data.error, 'error');
    }
  } catch (error) {
    showHealthNotification('Error optimizing database: ' + error.message, 'error');
  } finally {
    setTimeout(() => {
      optimizeBtn.classList.remove('loading');
    }, 1000);
  }
}

async function repairDatabase() {
  const repairBtn = document.querySelector('.action-button:nth-child(3)');
  repairBtn.classList.add('loading');

  try {
    const response = await fetch('/api/database/repair', {
      method: 'POST'
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();

    if (data.success) {
      showHealthNotification('Database repair completed successfully!', 'success');
      await loadHealthData(); // Refresh data
    } else {
      showHealthNotification('Repair failed: ' + data.error, 'error');
    }
  } catch (error) {
    showHealthNotification('Error repairing database: ' + error.message, 'error');
  } finally {
    setTimeout(() => {
      repairBtn.classList.remove('loading');
    }, 1000);
  }
}

function exportReport() {
  if (!healthData) {
    showHealthNotification('No health data available to export', 'error');
    return;
  }

  const healthScore = document.getElementById('healthScore').textContent;
  const healthStatus = document.getElementById('healthStatus').textContent;
  const totalEntries = document.getElementById('totalEntries').textContent;
  const dbSize = document.getElementById('dbSize').textContent;
  const idEfficiency = document.getElementById('idEfficiency').textContent;
  const performanceStatus = document.getElementById('performanceStatus').textContent;
  const lastUpdated = document.getElementById('lastUpdated').textContent;

  const report = `
Database Health Report - Secret Vault
Generated: ${new Date().toLocaleString()}

OVERALL HEALTH:
  Score: ${healthScore}/100
  Status: ${healthStatus}
  Performance: ${performanceStatus}

DATABASE METRICS:
  Total Entries: ${totalEntries}
  Database Size: ${dbSize}
  ID Efficiency: ${idEfficiency}
  ${lastUpdated}

RECOMMENDATIONS:
${Array.from(document.querySelectorAll('.recommendation')).map(rec =>
  `  - ${rec.querySelector('span').textContent}`
).join('\n')}

--- END REPORT ---
  `.trim();

  const blob = new Blob([report], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `db-health-report-${new Date().toISOString().split('T')[0]}.txt`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);

  showHealthNotification('Health report exported!', 'success');
}

function showHealthNotification(message, type = 'info') {
  // Remove any existing notifications first
  const existingNotifications = document.querySelectorAll('.health-notification');
  existingNotifications.forEach(notification => notification.remove());

  const notification = document.createElement('div');
  notification.className = 'health-notification';
  notification.style.cssText = `
    position: fixed;
    top: 20px;
    right: 20px;
    padding: 12px 20px;
    border-radius: 8px;
    background: ${type === 'success' ? '#51cf66' : type === 'error' ? '#ff6b6b' : type === 'warning' ? '#fcc419' : '#2d9fff'};
    color: white;
    font-weight: 500;
    z-index: 10000;
    transform: translateX(100%);
    transition: transform 0.3s ease;
    max-width: 300px;
    word-wrap: break-word;
  `;
  notification.textContent = message;
  document.body.appendChild(notification);

  // Animate in
  setTimeout(() => {
    notification.style.transform = 'translateX(0)';
  }, 10);

  // Auto remove after 3 seconds
  setTimeout(() => {
    notification.style.transform = 'translateX(100%)';
    setTimeout(() => {
      if (notification.parentNode) {
        notification.remove();
      }
    }, 300);
  }, 3000);
}

// Cleanup interval on page unload
window.addEventListener('beforeunload', function() {
  if (refreshInterval) {
    clearInterval(refreshInterval);
  }
});