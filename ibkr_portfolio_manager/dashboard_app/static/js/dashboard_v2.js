
// ===== SECURITY & SANITIZATION HELPERS =====
function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function safeUrl(url) {
    if (!url || typeof url !== 'string') return '#';
    const trimmed = url.trim();
    if (trimmed === '#' || trimmed === '') return '#';
    try {
        const parsed = new URL(trimmed, window.location.origin);
        if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
            return parsed.href;
        }
    } catch (_) {
        return '#';
    }
    return '#';
}

function safeMarkdown(markdownText) {
    const raw = markdownText === null || markdownText === undefined ? '' : String(markdownText);
    if (typeof marked !== 'undefined' && typeof DOMPurify !== 'undefined') {
        return DOMPurify.sanitize(marked.parse(raw));
    }
    return escapeHtml(raw).replace(/\n/g, '<br>');
}

window.clearEvaluationChat = function () {
    const container = document.getElementById('eval-chat-messages');
    if (container) container.innerHTML = '';
    window.evaluationChatHistory = [];
};

// ===== SIDEBAR AND SECTION NAVIGATION =====
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const toggle = document.getElementById('sidebar-toggle');

    if (window.innerWidth <= 768) {
        sidebar.classList.toggle('mobile-open');
    } else {
        sidebar.classList.toggle('collapsed');
    }

    const icon = toggle.querySelector('i');
    icon.className = sidebar.classList.contains('collapsed') || !sidebar.classList.contains('mobile-open')
        ? 'fas fa-bars'
        : 'fas fa-times';
}

function switchSection(sectionName) {
    console.log('Switching to section:', sectionName);

    // Hide all sections
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });

    // Show selected section
    const selectedSection = document.getElementById(`section-${sectionName}`);
    if (selectedSection) {
        selectedSection.classList.add('active');
        console.log('Activated section:', sectionName);
    } else {
        console.error('Section not found:', sectionName);
    }

    // Update nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });

    // Add active class to clicked item
    if (event && event.currentTarget) {
        event.currentTarget.classList.add('active');
    }

    // Close sidebar on mobile
    if (window.innerWidth <= 768) {
        const sidebar = document.getElementById('sidebar');
        sidebar.classList.remove('mobile-open');
        document.getElementById('sidebar-toggle').querySelector('i').className = 'fas fa-bars';
    }

    // Log section change
    if (typeof addLog === 'function') {
        addLog(`📑 Switched to ${sectionName} view`);
    }
}

// Initialize on page load
// Initialize on page load
// Global Socket Variable
let socket;

// --- GLOBAL EXPORTS (Root Level) ---
window.connectIBKR = function () {
    console.log('🔌 GLOBAL connectIBKR CALLED');
    if (typeof socket === 'undefined' || !socket) {
        console.error('❌ Socket is undefined!');
        alert('System Message: Connecting to server... please wait.');
        return;
    }

    console.log('🔌 Emitting connect_ibkr event...');
    socket.emit('connect_ibkr');

    // Immediate UI feedback
    const btn = document.getElementById('connect-btn');
    if (btn) {
        console.log('🔌 Button found, updating UI');
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Connecting...';
        btn.disabled = true;
    } else {
        console.error('❌ Connect button not found in DOM');
        // Fallback search
        const retryBtn = document.querySelector('button[onclick*="connectIBKR"]');
        if (retryBtn) {
            retryBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Connecting...';
            retryBtn.disabled = true;
        }
    }
};

window.disconnectIBKR = function () {
    console.log('🔌 GLOBAL disconnectIBKR CALLED');
    if (socket) socket.emit('disconnect_ibkr');

    // Immediate UI feedback
    const btn = document.getElementById('connect-btn');
    if (btn) {
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Disconnecting...';
        btn.disabled = true;
    }
};

// Sidebar Expand/Collapse Logic (Desktop)
// Sidebar Expand/Collapse Logic (Desktop)
window.toggleSidebarCollapse = function () {
    const navDrawer = document.getElementById('nav-drawer');
    const mainContent = document.querySelector('.md-main-content');

    // Toggle Classes
    navDrawer.classList.toggle('collapsed');
    mainContent.classList.toggle('expanded');

    // Save Preference
    localStorage.setItem('sidebarCollapsed', navDrawer.classList.contains('collapsed'));
};

// Initialize Sidebar State
function initializeSidebar() {
    const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    if (isCollapsed) {
        const navDrawer = document.getElementById('nav-drawer');
        const mainContent = document.querySelector('.md-main-content');

        if (navDrawer && mainContent) {
            navDrawer.classList.add('collapsed');
            mainContent.classList.add('expanded');
        }
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function () {
    console.log('🎯 DOM Content Loaded - Starting initialization');

    // Initialize Socket.IO immediately
    try {
        console.log('🔌 Initializing WebSocket...');
        socket = io({
            transports: ['websocket', 'polling'],
            reconnection: true,
            reconnectionAttempts: 5
        });

        // CRITICAL FIX: Expose socket to window for inline HTML onclick handlers
        window.socket = socket;
        console.log("✅ Socket exposed globally as window.socket");

        socket.on('connect', function () {
            console.log('✅ WebSocket connected successfully');
            isConnected = true;
        });

        socket.on('disconnect', function () {
            console.log('❌ WebSocket disconnected');
            isConnected = false;
            if (window.updateConnectionStatus) window.updateConnectionStatus({ connected: false });
        });

        socket.on('connect_error', (error) => {
            console.error('❌ WebSocket Connection Error:', error);
        });

        // Attach other event listeners here...
        // (We can keep specific handlers in a separate function if needed, but core init is here)
        initializeSocketEvents();

    } catch (e) {
        console.error('❌ Critical Error initializing socket:', e);
        alert('System Error: Failed to connect to server. Please check console.');
    }

    console.log('🎯 Menu navigation initialized');
    initializeSidebar(); // Restore sidebar state
    initializeChart();   // Initialize Chart
    console.log('📊 Sections found:', document.querySelectorAll('.content-section').length);

    // Initialize AI and Evaluation Components
    if (typeof setupAiAnalysis === 'function') setupAiAnalysis();
    if (typeof setupPortfolioEvaluation === 'function') setupPortfolioEvaluation();
    if (typeof setupPositionChat === 'function') setupPositionChat();
});

function initializeSocketEvents() {
    if (!socket) return;

    // Request initial history on connection
    socket.emit('request_portfolio_history');

    socket.on('connection_status', function (data) {
        if (window.updateConnectionStatus) window.updateConnectionStatus(data);
    });

    socket.on('portfolio_update', function (data) {
        updatePortfolioData(data);

        // CRITICAL FIX: Also update Analytics table
        if (typeof renderAnalyticsTableV2 === 'function' && data.positions) {
            console.log('📊 Calling renderAnalyticsTableV2 with', data.positions.length, 'positions');
            renderAnalyticsTableV2(data.positions);
        }
    });

    socket.on('news_update', function (data) {
        // Handle news update from server
        if (window.updateNews) {
            updateNews(data.news);
        } else {
            console.warn('updateNews function not found');
        }
    });

    socket.on('portfolio_history', function (historyData) {
        if (historyData && historyData.length > 0) {
            console.log('📜 Received portfolio history:', historyData.length, 'points');
            updatePerformanceChart(null, historyData);
        }
    });


    // Add other existing handlers here if not already handled or keep them in the old function
    // But better to just call the old function if it exists and uses the global socket
}

// Cache busting - force reload of JavaScript functionality
console.log('🚀 Dashboard JavaScript loading... Timestamp:', new Date().toISOString());
console.log('🔧 Testing button functionality...');

// Global variables
socket = null;
let isConnected = false;
let ibkrConnected = false;
let performanceChart = null;
let currentAlertsTab = 'all';
let currentClaudeModel = 'claude-sonnet-5-6'; // Default Claude model
let alertsData = {};

// Action Items State
let actionItemsData = [];
let currentActionFilter = 'all';

// ===== ACTION ITEMS FUNCTIONS =====

async function loadActionItems() {
    console.log('📋 Loading action items...');
    const container = document.getElementById('action-items-container');

    if (container) {
        container.innerHTML = `
            <div style="text-align: center; color: var(--md-sys-color-outline); padding: 40px;">
                <i class="fas fa-spinner fa-spin" style="font-size: 24px; margin-bottom: 12px;"></i>
                <p>Loading action items...</p>
            </div>
        `;
    }

    try {
        const response = await fetch('/api/action-items');
        if (!response.ok) throw new Error('Failed to load action items');

        const data = await response.json();
        actionItemsData = data.items || [];

        // Update summary counts
        updateActionItemsSummary(data.summary);

        // Render items
        renderActionItems(actionItemsData, currentActionFilter);

        console.log('📋 Loaded', actionItemsData.length, 'action items');

    } catch (error) {
        console.error('Error loading action items:', error);
        if (container) {
            container.innerHTML = `
                <div style="text-align: center; color: var(--md-sys-color-error); padding: 40px;">
                    <i class="fas fa-exclamation-triangle" style="font-size: 24px; margin-bottom: 12px;"></i>
                    <p>Failed to load action items</p>
                    <button class="md-btn md-btn-tonal" onclick="loadActionItems()" style="margin-top: 12px;">
                        <i class="fas fa-redo"></i> Retry
                    </button>
                </div>
            `;
        }
    }
}

function updateActionItemsSummary(summary) {
    if (!summary) return;

    const pendingEl = document.getElementById('actions-pending-count');
    const inProgressEl = document.getElementById('actions-inprogress-count');
    const completedEl = document.getElementById('actions-completed-count');
    const badgeEl = document.getElementById('action-items-badge');

    if (pendingEl) pendingEl.textContent = summary.pending || 0;
    if (inProgressEl) inProgressEl.textContent = summary.in_progress || 0;
    if (completedEl) completedEl.textContent = summary.completed || 0;

    // Update navigation badge
    if (badgeEl) {
        const pendingCount = summary.pending || 0;
        if (pendingCount > 0) {
            badgeEl.textContent = pendingCount;
            badgeEl.style.display = 'inline-flex';
        } else {
            badgeEl.style.display = 'none';
        }
    }
}

function filterActionItems(filter, buttonEl) {
    currentActionFilter = filter;

    // Update active tab styling
    document.querySelectorAll('.action-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    if (buttonEl) buttonEl.classList.add('active');

    // Re-render with filter
    renderActionItems(actionItemsData, filter);
}

function renderActionItems(items, filter = 'all') {
    const container = document.getElementById('action-items-container');
    if (!container) return;

    // Filter items
    let filteredItems = items;
    if (filter === 'completed') {
        filteredItems = items.filter(item => item.status === 'completed');
    } else if (filter === 'immediate' || filter === 'short_term' || filter === 'medium_term') {
        filteredItems = items.filter(item => item.priority === filter && item.status !== 'completed');
    } else if (filter === 'all') {
        filteredItems = items.filter(item => item.status !== 'completed');
    }

    if (filteredItems.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; color: var(--md-sys-color-outline); padding: 40px;">
                <i class="fas fa-check-circle" style="font-size: 32px; margin-bottom: 12px; color: var(--md-sys-color-primary);"></i>
                <p>${filter === 'completed' ? 'No completed actions yet' : 'All caught up! No pending actions.'}</p>
            </div>
        `;
        return;
    }

    const itemsHtml = filteredItems.map(item => {
        const priorityColors = {
            'immediate': 'var(--md-sys-color-error)',
            'short_term': 'var(--md-sys-color-tertiary)',
            'medium_term': 'var(--md-sys-color-primary)'
        };

        const priorityLabels = {
            'immediate': 'IMMEDIATE',
            'short_term': 'SHORT-TERM',
            'medium_term': 'MEDIUM-TERM'
        };

        const priorityColor = priorityColors[item.priority] || 'var(--md-sys-color-outline)';
        const priorityLabel = priorityLabels[item.priority] || item.priority;

        const isCompleted = item.status === 'completed';
        const isInProgress = item.status === 'in_progress';

        const categoryIcons = {
            'tax_optimization': 'fa-piggy-bank',
            'rebalancing': 'fa-balance-scale',
            'goal_milestone': 'fa-flag-checkered',
            'periodic': 'fa-clock',
            'swiss_regulatory': 'fa-landmark'
        };

        const iconClass = item.icon || categoryIcons[item.category] || 'fa-tasks';

        return `
            <div class="action-item ${isCompleted ? 'completed' : ''} ${isInProgress ? 'in-progress' : ''}" 
                 style="border: 1px solid var(--md-sys-color-outline-variant); border-radius: 12px; padding: 16px; margin-bottom: 12px; 
                        ${isCompleted ? 'opacity: 0.6;' : ''} transition: all 0.2s ease;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;">
                    <div style="flex: 1;">
                        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
                            <i class="fas ${escapeHtml(iconClass)}" style="color: ${priorityColor}; font-size: 18px;"></i>
                            <span style="font-weight: 600; font-size: 1rem; ${isCompleted ? 'text-decoration: line-through;' : ''}">${escapeHtml(item.title)}</span>
                            <span style="font-size: 0.7rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; 
                                         background: ${priorityColor}20; color: ${priorityColor};">
                                ${escapeHtml(priorityLabel)}
                            </span>
                            ${isInProgress ? '<span class="md-chip" style="font-size: 0.7rem; background: var(--md-sys-color-tertiary-container);"><i class="fas fa-spinner fa-spin"></i> In Progress</span>' : ''}
                        </div>
                        <p style="color: var(--md-sys-color-on-surface-variant); margin: 0 0 8px 30px; font-size: 0.9rem;">
                            ${escapeHtml(item.description)}
                        </p>
                        ${item.impact ? `
                            <p style="color: var(--md-sys-color-primary); margin: 0 0 8px 30px; font-size: 0.85rem; font-weight: 500;">
                                <i class="fas fa-bolt" style="margin-right: 4px;"></i> ${escapeHtml(item.impact)}
                            </p>
                        ` : ''}
                        ${item.action_text ? `
                            <p style="color: var(--md-sys-color-outline); margin: 0 0 0 30px; font-size: 0.8rem;">
                                <i class="fas fa-arrow-right" style="margin-right: 4px;"></i> ${escapeHtml(item.action_text)}
                            </p>
                        ` : ''}
                    </div>
                    <div style="display: flex; gap: 8px; flex-shrink: 0;">
                        ${!isCompleted ? `
                            ${!isInProgress ? `
                                <button class="md-icon-btn" title="Start" data-action="start" data-item-id="${escapeHtml(item.id)}"
                                        style="background: var(--md-sys-color-tertiary-container); color: var(--md-sys-color-on-tertiary-container);">
                                    <i class="fas fa-play"></i>
                                </button>
                            ` : ''}
                            <button class="md-icon-btn" title="Complete" data-action="complete" data-item-id="${escapeHtml(item.id)}"
                                    style="background: var(--md-sys-color-primary-container); color: var(--md-sys-color-on-primary-container);">
                                <i class="fas fa-check"></i>
                            </button>
                            <button class="md-icon-btn" title="Dismiss" data-action="dismiss" data-item-id="${escapeHtml(item.id)}"
                                    style="background: var(--md-sys-color-surface-variant); color: var(--md-sys-color-on-surface-variant);">
                                <i class="fas fa-times"></i>
                            </button>
                        ` : `
                            <button class="md-icon-btn" title="Reset" data-action="reset" data-item-id="${escapeHtml(item.id)}"
                                    style="background: var(--md-sys-color-surface-variant); color: var(--md-sys-color-on-surface-variant);">
                                <i class="fas fa-undo"></i>
                            </button>
                        `}
                    </div>
                </div>
            </div>
        `;
    }).join('');

    container.innerHTML = itemsHtml;
    container.querySelectorAll('button[data-action][data-item-id]').forEach(btn => {
        btn.addEventListener('click', () => {
            const action = btn.getAttribute('data-action');
            const id = btn.getAttribute('data-item-id');
            if (action === 'start') startActionItem(id);
            else if (action === 'complete') completeActionItem(id);
            else if (action === 'dismiss') dismissActionItem(id);
            else if (action === 'reset') resetActionItem(id);
        });
    });
}

async function completeActionItem(itemId) {
    try {
        const response = await fetch(`/api/action-items/${itemId}/complete`, { method: 'POST' });
        if (response.ok) {
            console.log('✅ Completed action item:', itemId);
            loadActionItems(); // Reload to refresh
        }
    } catch (error) {
        console.error('Error completing action item:', error);
    }
}

async function dismissActionItem(itemId) {
    try {
        const response = await fetch(`/api/action-items/${itemId}/dismiss`, { method: 'POST' });
        if (response.ok) {
            console.log('🗑️ Dismissed action item:', itemId);
            loadActionItems(); // Reload to refresh
        }
    } catch (error) {
        console.error('Error dismissing action item:', error);
    }
}

async function startActionItem(itemId) {
    try {
        const response = await fetch(`/api/action-items/${itemId}/start`, { method: 'POST' });
        if (response.ok) {
            console.log('▶️ Started action item:', itemId);
            loadActionItems(); // Reload to refresh
        }
    } catch (error) {
        console.error('Error starting action item:', error);
    }
}

async function resetActionItem(itemId) {
    try {
        const response = await fetch(`/api/action-items/${itemId}/reset`, { method: 'POST' });
        if (response.ok) {
            console.log('🔄 Reset action item:', itemId);
            loadActionItems(); // Reload to refresh
        }
    } catch (error) {
        console.error('Error resetting action item:', error);
    }
}

// Load action items on page load
document.addEventListener('DOMContentLoaded', function () {
    // Delay initial load to let other components initialize
    setTimeout(() => {
        loadActionItems();
    }, 1000);
});

// Intelligent Alerts Functions
async function loadAlerts() {
    try {
        showLoading('alerts-content');
        const response = await fetch('/api/alerts');
        if (!response.ok) throw new Error('Failed to load alerts');

        alertsData = await response.json();
        updateAlertsSummary();
        displayAlerts(currentAlertsTab);
        hideLoading('alerts-content');
    } catch (error) {
        console.error('Error loading alerts:', error);
        document.getElementById('alerts-content').innerHTML = `
                    <div class="alert-placeholder">
                        <i class="fas fa-exclamation-triangle"></i>
                        <p>Error loading alerts</p>
                    </div>
                `;
    }
}

function updateAlertsSummary() {
    if (!alertsData.alerts) return;

    const counts = {
        high: alertsData.alerts.filter(a => a.priority === 'high').length,
        medium: alertsData.alerts.filter(a => a.priority === 'medium').length,
        low: alertsData.alerts.filter(a => a.priority === 'low').length,
        total: alertsData.alerts.length
    };

    document.getElementById('high-priority-count').textContent = counts.high;
    document.getElementById('medium-priority-count').textContent = counts.medium;
    document.getElementById('low-priority-count').textContent = counts.low;
    document.getElementById('total-alert-count').textContent = counts.total;
}

function showAlertCategory(tabName) {
    currentAlertsTab = tabName;

    // Update tab visual state
    document.querySelectorAll('.alert-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelector(`[onclick="showAlertCategory('${tabName}')"]`).classList.add('active');

    // Display filtered alerts
    displayAlerts(tabName);
}

function displayAlerts(filterType = 'all') {
    const alertsContent = document.getElementById('alerts-content');

    if (!alertsData.alerts || alertsData.alerts.length === 0) {
        alertsContent.innerHTML = `
                    <div class="no-alerts">
                        <i class="fas fa-check-circle"></i>
                        <h4>All Clear!</h4>
                        <p>No alerts at this time. Your portfolio is in good shape.</p>
                    </div>
                `;
        return;
    }

    let filteredAlerts = alertsData.alerts;

    // Filter alerts based on tab selection
    if (filterType !== 'all') {
        filteredAlerts = alertsData.alerts.filter(alert => {
            if (filterType === 'rebalancing') return alert.category === 'rebalancing';
            if (filterType === 'goals') return alert.category === 'goal_milestone';
            if (filterType === 'tax') return alert.category === 'tax_optimization';
            if (filterType === 'market') return alert.category === 'market_movement';
            if (filterType === 'regulatory') return alert.category === 'swiss_regulatory';
            return true;
        });
    }

    if (filteredAlerts.length === 0) {
        alertsContent.innerHTML = `
                    <div class="alert-placeholder">
                        <i class="fas fa-info-circle"></i>
                        <p>No ${filterType} alerts at this time</p>
                    </div>
                `;
        return;
    }

    // Sort alerts by priority (high, medium, low)
    const priorityOrder = { 'high': 3, 'medium': 2, 'low': 1 };
    filteredAlerts.sort((a, b) => priorityOrder[b.priority] - priorityOrder[a.priority]);

    const alertsHtml = filteredAlerts.map(alert => `
                <div class="alert-item ${alert.priority}-priority">
                    <div class="alert-header">
                        <h4 class="alert-title">${alert.title}</h4>
                        <span class="alert-priority ${alert.priority}">${alert.priority}</span>
                    </div>
                    <div class="alert-message">${alert.message}</div>
                    ${alert.action_required ? `
                        <div class="alert-action">
                            <span class="alert-action-text">${alert.action_required}</span>
                            ${alert.amount ? `<span class="alert-amount">${alert.amount}</span>` : ''}
                        </div>
                    ` : ''}
                    <div class="alert-timestamp">Generated: ${new Date(alert.timestamp).toLocaleString()}</div>
                </div>
            `).join('');

    alertsContent.innerHTML = `<div class="alerts-list">${alertsHtml}</div>`;
}

// PRIORITY 3: Scenario Analysis Functions
let scenarioTrades = [];
let targetAllocation = {
    'CHSPI.SW': 50,
    'NESN.SW': 20,
    'UBS.SW': 15,
    'INTERNATIONAL': 10,
    'CASH': 5
};

function switchScenarioTab(tabName) {
    // Update tab active states
    document.querySelectorAll('.scenario-tab').forEach(tab => tab.classList.remove('active'));
    event.target.closest('.scenario-tab').classList.add('active');

    // Update content visibility
    document.querySelectorAll('.scenario-tab-content').forEach(content => content.classList.remove('active'));
    document.getElementById(`scenario-${tabName}`).classList.add('active');
}

async function runStressTest(scenario) {
    try {
        const response = await fetch('/api/scenario/stress-test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ scenarios: [scenario] })
        });

        const data = await response.json();
        if (data.success) {
            displayStressResults(data.stress_test);
        }
    } catch (error) {
        console.error('Error running stress test:', error);
    }
}

async function runAllStressTests() {
    try {
        const scenarios = [
            'market_crash_10', 'market_crash_20', 'market_crash_30',
            'chf_appreciation_10', 'chf_appreciation_15',
            'tech_downturn', 'inflation_shock', 'swiss_recession'
        ];

        const response = await fetch('/api/scenario/stress-test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ scenarios: scenarios })
        });

        const data = await response.json();
        if (data.success) {
            displayStressResults(data.stress_test);
        }
    } catch (error) {
        console.error('Error running all stress tests:', error);
    }
}

function displayStressResults(results) {
    const resultsDiv = document.getElementById('stress-results');
    const summaryDiv = document.getElementById('stress-summary');
    const tbody = document.getElementById('stress-results-body');

    resultsDiv.style.display = 'block';

    // Display summary
    if (results.summary) {
        summaryDiv.innerHTML = `
                    <div class="stress-summary-card">
                        <div class="stress-summary-label">Avg Drawdown</div>
                        <div class="stress-summary-value">${results.summary.average_drawdown_pct.toFixed(1)}%</div>
                    </div>
                    <div class="stress-summary-card">
                        <div class="stress-summary-label">Worst Case</div>
                        <div class="stress-summary-value">CHF ${results.summary.worst_case_value_chf?.toLocaleString() || 0}</div>
                    </div>
                    <div class="stress-summary-card">
                        <div class="stress-summary-label">Resilience Score</div>
                        <div class="stress-summary-value">${results.summary.average_resilience_score}/100</div>
                    </div>
                    <div class="stress-summary-card">
                        <div class="stress-summary-label">Portfolio Robustness</div>
                        <div class="stress-summary-value">${results.summary.portfolio_robustness}</div>
                    </div>
                `;
    }

    // Display individual results
    tbody.innerHTML = results.results.map(r => `
                <tr>
                    <td><strong>${r.name}</strong><br><small>${r.description}</small></td>
                    <td>CHF ${r.projected_value_chf.toLocaleString()}</td>
                    <td style="color: ${r.drawdown_pct < 0 ? '#dc3545' : '#28a745'}">
                        ${r.drawdown_pct.toFixed(2)}%<br>
                        <small>CHF ${r.drawdown_chf.toLocaleString()}</small>
                    </td>
                    <td>${r.estimated_recovery_months} months</td>
                    <td>
                        <div style="display: flex; align-items: center; gap: 0.5rem;">
                            <div style="flex: 1; background: #e9ecef; border-radius: 4px; height: 8px;">
                                <div style="width: ${r.resilience_score}%; background: ${r.resilience_score > 70 ? '#28a745' : r.resilience_score > 50 ? '#ffc107' : '#dc3545'}; height: 100%; border-radius: 4px;"></div>
                            </div>
                            <span>${r.resilience_score.toFixed(0)}/100</span>
                        </div>
                    </td>
                </tr>
            `).join('');
}

function addTradeToScenario() {
    const action = document.getElementById('trade-action').value;
    const symbol = document.getElementById('trade-symbol').value.trim();
    const amount = parseFloat(document.getElementById('trade-amount').value);

    if (!symbol || !amount || amount <= 0) {
        alert('Please enter valid symbol and amount');
        return;
    }

    const trade = { action, symbol, amount_chf: amount };
    scenarioTrades.push(trade);

    displayScenarioTrades();

    // Clear inputs
    document.getElementById('trade-symbol').value = '';
    document.getElementById('trade-amount').value = '';

    // Enable analyze button
    document.getElementById('analyze-scenario-btn').disabled = false;
}

function displayScenarioTrades() {
    const listDiv = document.getElementById('scenario-trades-list');

    if (scenarioTrades.length === 0) {
        listDiv.innerHTML = '<p style="color: #666; text-align: center;">No trades added yet</p>';
        return;
    }

    listDiv.innerHTML = scenarioTrades.map((trade, index) => `
                <div class="trade-item">
                    <span class="trade-item-action ${trade.action}">${trade.action.toUpperCase()}</span>
                    <span>${trade.symbol}</span>
                    <span>CHF ${trade.amount_chf.toLocaleString()}</span>
                    <button onclick="removeTradeFromScenario(${index})" style="padding: 0.25rem 0.5rem; background: #dc3545; color: white; border: none; border-radius: 4px; cursor: pointer;">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
            `).join('');
}

function removeTradeFromScenario(index) {
    scenarioTrades.splice(index, 1);
    displayScenarioTrades();

    if (scenarioTrades.length === 0) {
        document.getElementById('analyze-scenario-btn').disabled = true;
    }
}

async function analyzeScenario() {
    try {
        const response = await fetch('/api/scenario/model', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ changes: scenarioTrades })
        });

        const data = await response.json();
        if (data.success) {
            displayScenarioResults(data.impact);
        }
    } catch (error) {
        console.error('Error analyzing scenario:', error);
    }
}

function displayScenarioResults(impact) {
    const resultsDiv = document.getElementById('scenario-results');
    resultsDiv.style.display = 'block';

    // Update summary cards
    document.getElementById('current-portfolio-value').textContent = `CHF ${impact.current_value.toLocaleString()}`;
    document.getElementById('new-portfolio-value').textContent = `CHF ${impact.new_value.toLocaleString()}`;
    document.getElementById('transaction-costs').textContent = `CHF ${impact.transaction_costs.toFixed(2)}`;
    document.getElementById('tax-impact-value').textContent = `CHF ${impact.tax_impact.toFixed(2)}`;

    // Calculate and display value change
    const changeAmount = impact.new_value - impact.current_value;
    const changePct = (changeAmount / impact.current_value * 100).toFixed(2);
    const changeEl = document.getElementById('value-change');
    changeEl.textContent = `${changePct > 0 ? '+' : ''}${changePct}%`;
    changeEl.className = 'impact-change ' + (changePct > 0 ? 'positive' : 'negative');

    // Display allocation changes
    const changesDiv = document.getElementById('allocation-changes-list');
    if (Object.keys(impact.allocation_changes || {}).length > 0) {
        changesDiv.innerHTML = Object.entries(impact.allocation_changes).map(([symbol, change]) => `
                    <div class="allocation-change-item">
                        <span>${symbol}</span>
                        <span>${change.current.toFixed(1)}% → ${change.new.toFixed(1)}%</span>
                        <span style="color: ${change.change > 0 ? '#28a745' : '#dc3545'}">
                            ${change.change > 0 ? '+' : ''}${change.change.toFixed(1)}%
                        </span>
                    </div>
                `).join('');
    } else {
        changesDiv.innerHTML = '<p>No significant allocation changes</p>';
    }

    // Display warnings
    const warningsDiv = document.getElementById('scenario-warnings');
    if (impact.warnings && impact.warnings.length > 0) {
        warningsDiv.style.display = 'block';
        warningsDiv.innerHTML = impact.warnings.map(warning => `
                    <div class="warning-item">
                        <i class="fas fa-exclamation-triangle"></i>
                        <span>${warning}</span>
                    </div>
                `).join('');
    } else {
        warningsDiv.style.display = 'none';
    }
}

function updateTargetAllocation(symbol, value) {
    targetAllocation[symbol] = parseFloat(value);

    // Update display
    const displayIds = {
        'CHSPI.SW': 'swiss-target',
        'NESN.SW': 'healthcare-target',
        'UBS.SW': 'banks-target',
        'INTERNATIONAL': 'intl-target',
        'CASH': 'cash-target'
    };

    if (displayIds[symbol]) {
        document.getElementById(displayIds[symbol]).textContent = value;
    }

    // Update total
    const total = Object.values(targetAllocation).reduce((a, b) => a + b, 0);
    document.getElementById('allocation-total').textContent = total.toFixed(0);
}

async function simulateRebalancing() {
    try {
        const response = await fetch('/api/scenario/rebalance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_allocation: targetAllocation })
        });

        const data = await response.json();
        if (data.success) {
            displayRebalancingPlan(data.rebalancing_plan);
        }
    } catch (error) {
        console.error('Error simulating rebalancing:', error);
    }
}

function displayRebalancingPlan(plan) {
    const resultsDiv = document.getElementById('rebalancing-results');
    const tbody = document.getElementById('rebalancing-actions');

    resultsDiv.style.display = 'block';

    // Display orders
    tbody.innerHTML = plan.orders.map(order => `
                <tr>
                    <td>
                        <span style="padding: 0.25rem 0.5rem; border-radius: 4px; background: ${order.action === 'BUY' ? '#28a745' : '#dc3545'}; color: white; font-size: 0.8rem;">
                            ${order.action}
                        </span>
                    </td>
                    <td>${order.symbol}</td>
                    <td>CHF ${order.current_value.toLocaleString()}</td>
                    <td>CHF ${order.target_value.toLocaleString()}</td>
                    <td>CHF ${order.amount_chf.toLocaleString()}</td>
                    <td>CHF ${order.transaction_cost.toFixed(2)}</td>
                </tr>
            `).join('');

    // Display summary
    document.getElementById('total-orders').textContent = plan.summary.total_orders;
    document.getElementById('rebalancing-costs').textContent = `CHF ${plan.costs.total_cost_chf.toFixed(2)}`;
    document.getElementById('net-investment').textContent = `CHF ${plan.summary.net_investment_chf.toLocaleString()}`;
    document.getElementById('execution-time').textContent = `~${plan.summary.estimated_time_minutes} min`;
}

// Initialize dashboard
// Duplicate DOMContentLoaded removed
// Chart initialization handled in main listener

let hasInitialAI = false; // Prevent infinite AI loops on reconnect

// function initializeSocket() removed (duplicate)

function initializeChart() {
    console.log('🚀 Starting chart initialization...');

    // Add status indicator
    const statusDiv = document.createElement('div');
    statusDiv.id = 'chart-status';
    statusDiv.style.cssText = 'padding:10px; background:#e3f2fd; border-radius:5px; margin-bottom:15px; font-family:monospace; font-size:12px; border-left:4px solid #2196f3;';
    statusDiv.innerHTML = '🔄 Initializing chart...';

    const chartContainer = document.querySelector('.chart-container');
    if (chartContainer) {
        chartContainer.insertBefore(statusDiv, chartContainer.firstChild);
    }

    const canvas = document.getElementById('performance-chart');
    if (!canvas) {
        console.error('Chart canvas not found!');
        statusDiv.innerHTML = '❌ Chart canvas not found';
        statusDiv.style.background = '#ffebee';
        statusDiv.style.borderLeftColor = '#f44336';
        return;
    }

    // Set explicit canvas size
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    console.log('Canvas found and sized');
    statusDiv.innerHTML = '🎨 Canvas ready, creating chart...';

    const ctx = canvas.getContext('2d');
    if (!ctx) {
        console.error('Cannot get canvas context!');
        statusDiv.innerHTML = '❌ Canvas context error';
        statusDiv.style.background = '#ffebee';
        statusDiv.style.borderLeftColor = '#f44336';
        return;
    }

    try {
        // Check if Chart.js loaded
        if (typeof Chart === 'undefined') {
            console.error('Chart.js not loaded!');
            statusDiv.innerHTML = '❌ Chart.js library not loaded';
            statusDiv.style.background = '#ffebee';
            statusDiv.style.borderLeftColor = '#f44336';
            return;
        }

        console.log('Chart.js version:', Chart.version);
        statusDiv.innerHTML = `📊 Creating chart with Chart.js ${Chart.version || 'unknown'}...`;

        // Destroy existing chart if it exists
        if (performanceChart) {
            console.log('Destroying existing chart');
            performanceChart.destroy();
        }

        // Create chart with visible data
        performanceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Portfolio Value (CHF)',
                    data: [],
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.2)',
                    borderWidth: 3,
                    tension: 0.3,
                    fill: true,
                    pointBackgroundColor: '#667eea',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    pointRadius: 5
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Portfolio Performance Chart',
                        font: {
                            size: 16,
                            weight: 'bold'
                        }
                    },
                    legend: {
                        display: true
                    }
                },
                scales: {
                    y: {
                        beginAtZero: false,
                        grace: '5%', // Add breathing room at top/bottom
                        title: {
                            display: true,
                            text: 'Value (CHF)',
                            font: { size: 12 }
                        },
                        ticks: {
                            callback: function (value) {
                                return value.toLocaleString(); // Remove CHF prefix for cleaner look
                            }
                        },
                        grid: {
                            display: true,
                            color: 'rgba(0,0,0,0.05)'
                        }
                    },
                    x: {
                        grid: {
                            display: false, // Cleaner X axis
                            color: 'rgba(0,0,0,0.05)'
                        }
                    }
                }
            }
        });

        console.log('✅ Chart initialized successfully with test data');
        console.log('Chart object:', performanceChart);

        statusDiv.innerHTML = '✅ Chart ready! Showing sample data.';
        statusDiv.style.background = '#e8f5e8';
        statusDiv.style.borderLeftColor = '#4caf50';

        // Force redraw
        performanceChart.update('none');

        // Hide status after a few seconds
        setTimeout(() => {
            if (statusDiv && statusDiv.parentNode) {
                statusDiv.style.opacity = '0';
                statusDiv.style.transition = 'opacity 1s';
                setTimeout(() => {
                    if (statusDiv.parentNode) {
                        statusDiv.parentNode.removeChild(statusDiv);
                    }
                }, 1000);
            }
        }, 3000);

    } catch (error) {
        console.error('❌ Error initializing chart:', error);
        statusDiv.innerHTML = '❌ Chart error: ' + error.message;
        statusDiv.style.background = '#ffebee';
        statusDiv.style.borderLeftColor = '#f44336';
    }
}

function updateConnectionStatus(status) {
    const statusElement = document.getElementById('connection-status');
    const connectBtn = document.getElementById('connect-btn');

    ibkrConnected = status.connected;

    if (status.connected) {
        statusElement.className = 'status-indicator status-connected';
        statusElement.innerHTML = '<i class="fas fa-circle"></i><span>Connected</span>';
        connectBtn.innerHTML = '<i class="fas fa-unlink"></i> Disconnect';
        connectBtn.className = 'btn btn-danger';
    } else {
        statusElement.className = 'status-indicator status-disconnected';
        statusElement.innerHTML = '<i class="fas fa-circle pulse"></i><span>Disconnected</span>';
        connectBtn.innerHTML = '<i class="fas fa-plug"></i> Connect to IBKR';
        connectBtn.className = 'btn';
    }

    document.getElementById('last-update').textContent = new Date().toLocaleTimeString();

    // Always re-enable button after status update
    connectBtn.disabled = false;
}

function updatePortfolioData(data) {
    // Check structural integrity
    if (!data) {
        console.error('❌ Received empty portfolio data');
        return;
    }

    // Update main metrics
    if (data.account) {
        document.getElementById('total-value').textContent = 'CHF ' + (data.account.total_value || 0).toLocaleString('en-US', { minimumFractionDigits: 2 });

        const pnl = data.account.unrealized_pnl || 0;
        const pnlElement = document.getElementById('unrealized-pnl');
        pnlElement.textContent = (pnl >= 0 ? '+' : '') + 'CHF ' + pnl.toLocaleString('en-US', { minimumFractionDigits: 2 });
        pnlElement.className = 'metric-value ' + (pnl >= 0 ? 'positive' : 'negative');

        document.getElementById('position-count').textContent = data.account.positions_count || 0;

        // Update header net worth
        // MODIFICATION: Explicitly sum IBKR + Manual for the "Net Worth" header only.
        const ibkrValue = data.account.total_value || 0;
        const manualValue = data.manual_assets ? (data.manual_assets.total_value_chf || 0) : 0;
        const totalNetWorth = ibkrValue + manualValue;

        document.getElementById('header-net-worth').textContent = 'CHF ' + totalNetWorth.toLocaleString('en-US', { minimumFractionDigits: 2 });

        // Update detailed IBKR Portfolio Card
        // Use ibkr_total_value if available (excludes manual assets), otherwise fall back to reported total
        // Note: With backend fix, total_value IS the ibkr value.
        const detailCurrentVal = data.account.total_value || 0;
        const investedAmount = detailCurrentVal - (data.account.unrealized_pnl || 0);

        const detailInvested = document.getElementById('detail-invested');
        const detailCurrent = document.getElementById('detail-current-value');
        const detailCash = document.getElementById('detail-cash');

        if (detailInvested) detailInvested.textContent = 'CHF ' + investedAmount.toLocaleString('en-US', { minimumFractionDigits: 2 });
        if (detailCurrent) detailCurrent.textContent = 'CHF ' + detailCurrentVal.toLocaleString('en-US', { minimumFractionDigits: 2 });
        if (detailCash) detailCash.textContent = 'CHF ' + (data.account.total_cash || 0).toLocaleString('en-US', { minimumFractionDigits: 2 });
    }

    // Update manual assets summary
    if (data.manual_assets) {
        document.getElementById('manual-assets-total').textContent = 'CHF ' + (data.manual_assets.total_value_chf || 0).toLocaleString('en-US', { minimumFractionDigits: 2 });
    }

    // Update AI scores
    if (data.ai_advisor && data.ai_advisor.portfolio_health) {
        const health = data.ai_advisor.portfolio_health;
        document.getElementById('overall-score').textContent = health.overall_score || '-';
        document.getElementById('risk-score').textContent = health.risk_score || '-';
        document.getElementById('diversification-score').textContent = health.diversification_score || '-';
    }

    // ALWAYS Render Analytics Table (handles empty data internally)
    try {
        const renderAnalytics = () => {
            const tableBody = document.getElementById('analytics-table-body-v2') ||
                document.querySelector('#section-analytics table tbody');
            const countDisplay = document.getElementById('analytics-count');

            if (tableBody) {
                const positionsList = data.positions || [];
                if (countDisplay) countDisplay.textContent = positionsList.length;

                if (positionsList.length === 0) {
                    tableBody.innerHTML = '<tr><td colspan="11" style="text-align: center; padding: 24px;">No positions available</td></tr>';
                } else {
                    const htmlContent = positionsList.map(pos => {
                        const symbol = pos.Symbol || 'UNK';
                        const description = pos.Description || symbol;
                        const position = pos.Position || 0;
                        const price = pos['Market Price'] || 0;
                        const avgPrice = pos['Average Cost'] || 0;
                        const costBasis = position * avgPrice;
                        const marketValue = pos['Market Value'] || 0;
                        const unrealizedPnL = pos['Unrealized PnL'] || 0;
                        const changePct = pos.today_change_pct || 0;
                        const dailyPnL = pos.today_change_value || 0;

                        const changeClass = changePct >= 0 ? 'text-profit' : 'text-loss';
                        const pnlClass = dailyPnL >= 0 ? 'text-profit' : 'text-loss';
                        const unrealizedClass = unrealizedPnL >= 0 ? 'text-profit' : 'text-loss';

                        // Simple Sparkline
                        const sparklineData = pos.sparkline || [];
                        const color = changePct >= 0 ? '#198754' : '#dc3545';
                        let sparklineSvg = '<span style="color:#ccc; font-size:0.8em;">No Trend</span>';

                        if (sparklineData.length >= 2) {
                            const width = 100; const height = 30; const padding = 2;
                            const min = Math.min(...sparklineData);
                            const max = Math.max(...sparklineData);
                            const range = max - min || 1;
                            const points = sparklineData.map((val, idx) => {
                                const x = (idx / (sparklineData.length - 1)) * width;
                                const y = height - padding - ((val - min) / range) * (height - 2 * padding);
                                return `${x},${y}`;
                            }).join(' ');
                            sparklineSvg = `<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" style="overflow: visible;"><polyline points="${points}" fill="none" stroke="${color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
                        }

                        return `
                            <tr style="border-bottom: 1px solid var(--md-sys-color-outline-variant);">
                                <td style="padding: 12px 16px;"><strong>${symbol}</strong></td>
                                <td style="padding: 12px 16px; color: var(--md-sys-color-on-surface-variant); overflow: hidden; text-overflow: ellipsis; max-width: 200px;">${description}</td>
                                <td style="padding: 12px 16px; text-align: right;">${position}</td>
                                <td style="padding: 12px 16px; text-align: right;">${price.toFixed(2)}</td>
                                <td style="padding: 12px 16px; text-align: right;" class="${changeClass}">${changePct > 0 ? '+' : ''}${changePct.toFixed(2)}%</td>
                                <td style="padding: 8px 16px; text-align: center;">${sparklineSvg}</td>
                                <td style="padding: 12px 16px; text-align: right;" class="${pnlClass}">${dailyPnL.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
                                <td style="padding: 12px 16px; text-align: right;">${avgPrice.toFixed(2)}</td>
                                <td style="padding: 12px 16px; text-align: right; color: var(--md-sys-color-outline);">${costBasis.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
                                <td style="padding: 12px 16px; text-align: right;"><strong>${marketValue.toLocaleString('en-US', { minimumFractionDigits: 0 })}</strong></td>
                                <td style="padding: 12px 16px; text-align: right;" class="${unrealizedClass}">${unrealizedPnL.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
                            </tr>
                        `;
                    }).join('');

                    // Force update innerHTML
                    tableBody.innerHTML = htmlContent;
                }
            } else {
                console.warn("Retrying Analytics Table Body lookup...");
                // Retry once if not found immediately (e.g. if tab content is being built)
                setTimeout(() => {
                    const retryBody = document.getElementById('analytics-table-body-v2');
                    if (retryBody && data.positions) {
                        // Recursively call render logic here? No, just simplistic retry.
                        // Actually, just let next update handle it.
                    }
                }, 500);
            }
        };

        // Execute immediately
        renderAnalytics();

    } catch (e) {
        console.error("CRITICAL ERROR rendering Analytics Table V2:", e);
    }

    // Update connection status
    if (data.positions && data.positions.length > 0) {
        console.log("!!! FRONTEND RECEIVED DATA !!!");
        console.log("Positions Count:", data.positions.length);
        console.log("First Position:", data.positions[0]);
    }

    if (data.account && data.account.status) {
        // Update positions (Legacy View)
        if (data.positions && data.positions.length > 0) {
            updatePositions(data.positions);
        } else if (data.account.status === 'disconnected') {
            document.getElementById('positions-body').innerHTML = `
            <tr>
                <td colspan="8" class="text-center" style="padding: 2rem; color: #666;">
                    <i class="fas fa-plug fa-2x" style="margin-bottom: 1rem; color: #ccc;"></i>
                    <p>Waiting for IBKR Connection...</p>
                </td>
            </tr>
         `;
        } else {
            document.getElementById('positions-body').innerHTML = `
            <tr>
                <td colspan="8" class="text-center" style="padding: 2rem; color: #666;">
                    <i class="fas fa-folder-open fa-2x" style="margin-bottom: 1rem; color: #ccc;"></i>
                    <p>No active positions found</p>
                </td>
            </tr>
         `;
        }

        // Update Goals
        if (updateGoals) updateGoals(data.goals || null);

        // Update chart
        updatePerformanceChart(data.account?.total_value || 0);
    }
}

function updatePositions(positions) {
    const grid = document.getElementById('positions-grid');
    if (!grid) {
        console.error('❌ positions-grid element not found');
        return;
    }

    // Calculate Summary Totals
    let totalCostBasis = 0;
    let totalMarketValue = 0;
    let totalPnL = 0;
    // Note: totalReturnPct will be calculated from aggregates

    // Clear existing positions
    grid.innerHTML = '';

    if (!positions || positions.length === 0) {
        grid.innerHTML = `
                    <div class="position-card">
                        <div class="position-header">
                            <div class="symbol">No Positions</div>
                        </div>
                        <p style="text-align: center; color: #6c757d; margin-top: 1rem;">
                            No active positions found
                        </p>
                    </div>
                `;
        // Reset summary values
        document.getElementById('summary-cost-basis').textContent = 'CHF 0.00';
        document.getElementById('summary-market-value').textContent = 'CHF 0.00';
        document.getElementById('summary-pnl').textContent = 'CHF 0.00';
        document.getElementById('summary-return-pct').textContent = '0.00%';
        return;
    }

    // Helper to format change
    const formatChange = (value, pct) => {
        if (value === null || pct === null) return '<span style="color: #6c757d;">N/A</span>';
        const changeClass = value >= 0 ? 'positive' : 'negative';
        const sign = value >= 0 ? '+' : '';
        return `<span class="${changeClass}">${sign}CHF ${value.toFixed(2)} (${sign}${pct.toFixed(2)}%)</span>`;
    };

    const positionCardsHTML = positions.map(pos => {
        const pnl = pos['Unrealized PnL'] || 0;
        const pnlClass = pnl >= 0 ? 'positive' : 'negative';
        const pnlSign = pnl >= 0 ? '+' : '';

        // Ensure numeric values
        const position = parseFloat(pos.position) || parseFloat(pos.Position) || 0;
        const marketPrice = parseFloat(pos.market_price) || parseFloat(pos['Market Price']) || 0;
        const marketValue = parseFloat(pos.market_value) || parseFloat(pos['Market Value']) || 0;
        const averageCost = parseFloat(pos.average_cost) || parseFloat(pos['Average Cost']) || 0;
        const weekChange = parseFloat(pos.week_change_value) || 0;
        const weekChangePct = parseFloat(pos.week_change_pct) || 0;

        // Accumulate totals
        const costBasis = position * averageCost;
        totalCostBasis += costBasis;
        totalMarketValue += marketValue;
        totalPnL += pnl;

        return `
                    <div class="position-card ${pnlClass}" data-symbol="${pos.Symbol || pos.symbol || ''}" style="cursor: pointer;" title="Click to chat about ${pos.Symbol || pos.symbol || ''}">
                        <div class="position-header">
                            <div class="symbol">${pos.symbol || pos.Symbol || 'UNK'}</div>
                            ${(() => {
                                const sym = pos.symbol || pos.Symbol || '';
                                const name = pos.CorporateName || pos.Description || '';
                                return (name && name.toUpperCase() !== sym.toUpperCase()) ? 
                                    `<div style="font-size: 0.82rem; color: var(--md-sys-color-on-surface-variant); opacity: 0.85; margin-top: -1px; margin-bottom: 6px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${name}">${name}</div>` : '';
                            })()}
                            <div class="position-badge">${position.toFixed(0)} shares</div>
                        </div>
                        
                        <div class="position-metrics-section" style="margin-bottom: 1rem; padding-bottom: 1rem; border-bottom: 1px solid #edf2f7;">
                            <div class="position-metrics">
                                <div class="metric-item">
                                    <div class="metric-label">Market Value</div>
                                    <div class="metric-value">CHF ${marketValue.toLocaleString('en-US', { minimumFractionDigits: 2 })}</div>
                                </div>
                                <div class="metric-item">
                                    <div class="metric-label">Price</div>
                                    <div class="metric-value">CHF ${marketPrice.toFixed(2)}</div>
                                </div>
                                <div class="metric-item">
                                    <div class="metric-label">P&L</div>
                                    <div class="metric-value ${pnlClass}">${pnlSign}$${Math.abs(pnl).toLocaleString('en-US', { minimumFractionDigits: 2 })}</div>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Weekly Metrics -->
                        <div class="position-metrics-section">
                            <div class="metrics-header">📅 This Week</div>
                            <div class="position-metrics">
                                <div class="metric-item">
                                    <div class="metric-label">Week Open</div>
                                    <div class="metric-value">${pos.week_open_value ? '$' + pos.week_open_value.toFixed(2) : 'N/A'}</div>
                                </div>
                                <div class="metric-item">
                                    <div class="metric-label">Week Change</div>
                                    <div class="metric-value">${formatChange(weekChange, weekChangePct)}</div>
                                </div>
                            </div>
                            <div class="position-metrics">
                                <div class="metric-item">
                                    <div class="metric-label">Week High</div>
                                    <div class="metric-value">${pos.week_high ? '$' + pos.week_high.toFixed(2) : 'N/A'}</div>
                                </div>
                                <div class="metric-item">
                                    <div class="metric-label">Week Low</div>
                                    <div class="metric-value">${pos.week_low ? '$' + pos.week_low.toFixed(2) : 'N/A'}</div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
    }).join('');

    grid.innerHTML = positionCardsHTML;

    // Attach click handlers to navigate to Position Chat with pre-selected symbol
    grid.querySelectorAll('.position-card[data-symbol]').forEach(card => {
        card.addEventListener('click', function() {
            const symbol = this.getAttribute('data-symbol');
            if (!symbol) return;
            
            // Switch to Position Chat section
            if (typeof window.showSection === 'function') {
                window.showSection('position-chat');
            } else {
                switchSection('position-chat');
                // Highlight the nav item
                document.querySelectorAll('.nav-item, .md-nav-item').forEach(n => n.classList.remove('active'));
                const chatNavItem = document.querySelector('.nav-item[onclick*="position-chat"], .md-nav-item[onclick*="position-chat"]');
                if (chatNavItem) chatNavItem.classList.add('active');
            }
            
            // Auto-select the position
            try {
                const selector = document.getElementById('pos-chat-position-selector');
                if (selector) {
                    selector.value = symbol;
                    onPositionSelected(symbol);
                }
            } catch (err) {
                console.error("Error selecting position:", err);
            }
        });
    });

    // Update Summary Card Totals
    const totalReturnPct = totalCostBasis > 0 ? ((totalPnL / totalCostBasis) * 100) : 0;
    const totalPnlClass = totalPnL >= 0 ? 'positive' : 'negative';

    // Check if summary elements exist before updating (resiliency)
    const basisEl = document.getElementById('summary-cost-basis');
    if (basisEl) basisEl.textContent = 'CHF ' + totalCostBasis.toLocaleString('en-US', { minimumFractionDigits: 2 });

    const mvEl = document.getElementById('summary-market-value');
    if (mvEl) mvEl.textContent = 'CHF ' + totalMarketValue.toLocaleString('en-US', { minimumFractionDigits: 2 });

    const pnlEl = document.getElementById('summary-pnl');
    if (pnlEl) {
        pnlEl.textContent = (totalPnL >= 0 ? '+' : '') + 'CHF ' + Math.abs(totalPnL).toLocaleString('en-US', { minimumFractionDigits: 2 });
        pnlEl.className = 'metric-value ' + totalPnlClass;
    }

    const retEl = document.getElementById('summary-return-pct');
    if (retEl) {
        retEl.textContent = (totalReturnPct >= 0 ? '+' : '') + totalReturnPct.toFixed(2) + '%';
        retEl.className = 'metric-value ' + totalPnlClass;
    }
    // Helper to format change
    // Using existing code logic
}

function renderAnalyticsTableV2(positions) {
    const tableBody = document.getElementById('analytics-table-body-v2');
    const analyticsCount = document.getElementById('analytics-count');

    if (!tableBody) {
        console.error('❌ Analytics table body not found in DOM');
        return;
    }

    if (!positions) {
        console.warn('⚠️ renderAnalyticsTable called with undefined positions');
        return;
    }

    console.log('📊 Rendering Analytics Table. Positions:', positions.length);
    if (positions.length > 0) {
        console.log('🔍 First Position Sample:', positions[0]);
        console.log('📈 Sparkline Data Present:', !!positions[0].sparkline);
    }

    if (analyticsCount) analyticsCount.textContent = positions.length;

    if (positions.length === 0) {
        console.log('⚠️ No positions to display in Analytics');
        tableBody.innerHTML = '<tr><td colspan="11" style="text-align: center; padding: 24px;">No analytics data available (Count: 0)</td></tr>';
        return;
    }

    tableBody.innerHTML = positions.map(pos => {
        // Safe access to metrics
        const symbol = pos.Symbol || 'UNK';
        const description = pos.CorporateName || pos.Description || symbol;
        const position = pos.Position || 0;
        const price = pos['Market Price'] || 0;
        const avgPrice = pos['Average Cost'] || 0;
        const costBasis = position * avgPrice;
        const marketValue = pos['Market Value'] || 0;
        const unrealizedPnL = pos['Unrealized PnL'] || 0;

        // Calculated Metrics (or from backend if available)
        // Note: 'today_change_pct' comes from backend portfolio.py metrics
        const changePct = pos.today_change_pct || 0;
        const dailyPnL = pos.today_change_value || 0; // Using value from metrics if avail

        const changeClass = changePct >= 0 ? 'text-profit' : 'text-loss';
        const pnlClass = dailyPnL >= 0 ? 'text-profit' : 'text-loss';
        const unrealizedClass = unrealizedPnL >= 0 ? 'text-profit' : 'text-loss';

        // Sparkline
        const sparklineSvg = generateSparklineSvg(pos.sparkline, changePct >= 0 ? '#198754' : '#dc3545');

        return `
            <tr style="border-bottom: 1px solid var(--md-sys-color-outline-variant);">
                <td style="padding: 12px 16px;"><strong>${symbol}</strong></td>
                <td style="padding: 12px 16px; color: var(--md-sys-color-on-surface-variant); overflow: hidden; text-overflow: ellipsis; max-width: 200px;">${description}</td>
                <td style="padding: 12px 16px; text-align: right;">${position}</td>
                <td style="padding: 12px 16px; text-align: right;">${price.toFixed(2)}</td>
                <td style="padding: 12px 16px; text-align: right;" class="${changeClass}">${changePct > 0 ? '+' : ''}${changePct.toFixed(2)}%</td>
                <td style="padding: 8px 16px; text-align: center;">${sparklineSvg}</td>
                <td style="padding: 12px 16px; text-align: right;" class="${pnlClass}">${dailyPnL.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
                <td style="padding: 12px 16px; text-align: right;">${avgPrice.toFixed(2)}</td>
                <td style="padding: 12px 16px; text-align: right; color: var(--md-sys-color-outline);">${costBasis.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
                <td style="padding: 12px 16px; text-align: right;"><strong>${marketValue.toLocaleString('en-US', { minimumFractionDigits: 0 })}</strong></td>
                <td style="padding: 12px 16px; text-align: right;" class="${unrealizedClass}">${unrealizedPnL.toLocaleString('en-US', { minimumFractionDigits: 0 })}</td>
            </tr>
        `;
    }).join('');
}

function generateSparklineSvg(data, color) {
    if (!data || data.length < 2) return '<span style="color:#ccc; font-size:0.8em;">No Trend</span>';

    const width = 100;
    const height = 30;
    const padding = 2;

    // Normalize data
    const min = Math.min(...data);
    const max = Math.max(...data);
    const range = max - min || 1; // Avoid division by zero

    const points = data.map((val, idx) => {
        const x = (idx / (data.length - 1)) * width;
        const y = height - padding - ((val - min) / range) * (height - 2 * padding);
        return `${x},${y}`;
    }).join(' ');

    return `
        <svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" style="overflow: visible;">
            <polyline points="${points}" fill="none" stroke="${color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
    `;
}

// End of updatePositions block (replaces just the end brace to insert new functions)

function updateGoals(goals) {
    // If no goals provided, assume defaults for display
    const defaultGoals = [
        { name: 'Financial Freedom', current: 150000, target: 1000000, priority: 'High' },
        { name: 'Home Down Payment', current: 45000, target: 120000, priority: 'Medium' }
    ];
    const data = goals || defaultGoals; // Use incoming or default

    const container = document.getElementById('goals-container');
    if (!container) return;

    container.innerHTML = data.map(goal => {
        const progress = Math.min((goal.current / goal.target) * 100, 100);
        return `
                    <div class="goal-card">
                        <div class="goal-header">
                            <h4>${goal.name}</h4>
                            <span class="goal-priority">${goal.priority} Priority</span>
                        </div>
                        <div class="goal-progress">
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: ${progress}%"></div>
                            </div>
                            <div style="display: flex; justify-content: space-between; margin-top: 0.5rem; font-size: 0.85rem;">
                                <span class="progress-text">${progress.toFixed(1)}% Complete</span>
                                <span>CHF ${goal.current.toLocaleString()} / ${goal.target.toLocaleString()}</span>
                            </div>
                        </div>
                    </div>
                 `;
    }).join('');

    // Update projections mocked for now if logic is complex
    const projContainer = document.getElementById('projections-container');
    if (projContainer) {
        const base = 150000;
        projContainer.innerHTML = `
                    <div class="projection-card">
                        <h5>Conservative (5%)</h5>
                        <div class="projection-value">CHF ${(base * 1.05).toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
                        <div class="projection-details">1 Year Forecast</div>
                    </div>
                    <div class="projection-card">
                        <h5>Balanced (7%)</h5>
                        <div class="projection-value">CHF ${(base * 1.07).toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
                        <div class="projection-details">1 Year Forecast</div>
                    </div>
                    <div class="projection-card">
                        <h5>Growth (9%)</h5>
                        <div class="projection-value">CHF ${(base * 1.09).toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
                        <div class="projection-details">1 Year Forecast</div>
                    </div>
                 `;
    }
}

// Global variable to store raw history for re-aggregation
let storedHistoryData = null;

function updateChartInterval(interval) {
    if (storedHistoryData) {
        console.log(`📊 Switching chart interval to: ${interval}`);
        updatePerformanceChart(null, storedHistoryData);
    }
}

function updatePerformanceChart(value, historyData = null) {
    if (!performanceChart) {
        console.log('Performance chart not initialized yet');
        return;
    }

    const data = performanceChart.data;
    const intervalSelect = document.getElementById('chart-interval');
    const interval = intervalSelect ? intervalSelect.value : 'monthly';

    // Case 1: Initialize with History
    if (historyData) {
        storedHistoryData = historyData; // Cache raw data

        let processedData = [...historyData];

        // Apply Aggregation if Monthly
        if (interval === 'monthly') {
            const grouped = {};
            processedData.forEach(item => {
                // Group by YYYY-MM
                const monthKey = item.date.substring(0, 7);
                // Keep the LAST entry of the month (standard for portfolio value)
                grouped[monthKey] = item;
            });
            processedData = Object.values(grouped).sort((a, b) => new Date(a.date) - new Date(b.date));
            console.log(`📉 Aggregated ${historyData.length} daily points to ${processedData.length} monthly points`);
        }

        data.labels = processedData.map(h => h.date);
        data.datasets[0].data = processedData.map(h => h.value);
        console.log('Chart initialized with history:', processedData.length);
        performanceChart.update();
        return;
    }

    // Case 2: Real-time Update
    // Only update if we are in 'Daily' mode OR if it's the first data point
    // If in 'Monthly' mode, real-time updates might look weird immediately, but we'll allow it for liveliness

    if (value === null || value === undefined) return;

    console.log('Updating chart with value:', value);
    const now = new Date().toLocaleTimeString();

    data.labels.push(now);
    data.datasets[0].data.push(value);

    // Limit visible points to prevent unbounded memory growth
    if (data.labels.length > 50) {
        data.labels.shift();
        data.datasets[0].data.shift();
    }

    performanceChart.update('none');
}

function toggleConnection() {
    console.log('🔧 toggleConnection() called - Function accessible!');
    if (!isConnected) {
        log('❌ Cannot connect - WebSocket not ready');
        console.log('❌ WebSocket not connected, isConnected:', isConnected);
        return;
    }

    const connectBtn = document.getElementById('connect-btn');

    if (!ibkrConnected) {
        // Show loading state
        connectBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Connecting...';
        connectBtn.disabled = true;
        connectBtn.className = 'btn btn-warning'; // Optional: Use a different color for loading

        log('🔄 Initiating IBKR connection...');
        if (socket) {
            socket.emit('connect_ibkr');
        } else {
            connectBtn.disabled = false;
            connectBtn.innerHTML = '<i class="fas fa-plug"></i> Connect to IBKR';
            connectBtn.className = 'btn';
            log('❌ Socket not initialized');
        }
    } else {
        // Show disconnecting state
        connectBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Disconnecting...';
        connectBtn.disabled = true;

        log('🔌 Disconnecting from IBKR...');
        if (socket) {
            socket.emit('disconnect_ibkr');
        }
    }
}

function requestUpdate() {
    console.log('🔧 requestUpdate() called - Function accessible!');
    if (!isConnected) {
        log('❌ Cannot refresh - WebSocket not ready');
        console.log('❌ WebSocket not connected, isConnected:', isConnected);
        return;
    }

    log('🔄 Requesting data update...');
    console.log('🔄 Sending request_data_update event');
    socket.emit('request_data_update');
}

function openExportModal() {
    console.log('🔧 openExportModal() called - Function accessible!');

    // Warn if offline but allow opening (exports are HTTP based)
    if (typeof isConnected !== 'undefined' && !isConnected) {
        console.warn('⚠️ WebSocket not connected, but allowing export modal to open (HTTP based).');
    }

    // Show export options modal
    console.log('📥 Showing export modal');
    showExportModal();
}

function showExportModal() {
    // Prevent duplicate modals on repeated clicks
    const existingModal = document.getElementById('export-modal');
    if (existingModal) existingModal.remove();

    // Create enhanced export modal with Swiss tax options
    const modalHtml = `
                    <div class="modal" id="export-modal" style="display: block;">
                        <div class="modal-content" style="max-width: 600px;">
                            <div class="modal-header">
                                <h3><i class="fas fa-download"></i> Export Portfolio Data</h3>
                                <button class="modal-close" onclick="closeExportModal()">&times;</button>
                            </div>
                            <div class="modal-body">
                                <div class="form-group">
                                    <label for="export-type"><strong>Export Type:</strong></label>
                                    <select id="export-type" class="form-control" onchange="updateExportOptions()">
                                        <option value="portfolio">Portfolio Data (JSON/CSV/Excel)</option>
                                        <option value="da1">Swiss DA-1 Tax Form (Draft)</option>
                                        <option value="wealth">Swiss Wealth Statement (IBKR)</option>
                                        <option value="performance">Performance Report</option>
                                        <option value="goals">Financial Goals Progress</option>
                                    </select>
                                </div>

                                <div class="form-group" style="padding: 10px; border: 1px dashed var(--md-sys-color-outline-variant); border-radius: 8px; margin-bottom: 12px;">
                                    <label for="flex-tax-xml-file"><strong>Import IBKR Flex Tax XML (Optional for DA-1 / ZH Tax):</strong></label>
                                    <div style="display: flex; gap: 8px; align-items: center; margin-top: 6px;">
                                        <input type="file" id="flex-tax-xml-file" accept=".xml" class="form-control" style="flex: 1;">
                                        <button type="button" class="btn btn-secondary" onclick="uploadFlexTaxXml()">Upload XML</button>
                                    </div>
                                    <div id="flex-tax-upload-status" style="font-size: 0.8rem; margin-top: 4px; color: #64748b;"></div>
                                </div>

                                <div id="portfolio-options">
                                    <div class="form-group">
                                        <label for="export-format"><strong>Export Format:</strong></label>
                                        <select id="export-format" class="form-control">
                                            <option value="json">JSON - Structured data format</option>
                                            <option value="csv">CSV - Multiple spreadsheet files</option>
                                            <option value="excel">Excel - Complete workbook</option>
                                        </select>
                                    </div>
                                    <div class="form-group">
                                        <label for="export-filename"><strong>Filename (Optional):</strong></label>
                                        <input type="text" id="export-filename" class="form-control" placeholder="ibkr_portfolio_export">
                                    </div>
                                    <div class="form-group">
                                        <label class="checkbox-label">
                                            <input type="checkbox" id="export-compress" checked>
                                                <strong>Compress file (recommended)</strong>
                                        </label>
                                    </div>
                                    <div class="form-group">
                                        <label class="checkbox-label">
                                            <input type="checkbox" id="export-manual" checked>
                                            <strong>Include Manual Assets</strong>
                                        </label>
                                    </div>
                                    <div class="form-group">
                                        <label for="export-ai-model"><strong>AI Model for Insights:</strong></label>
                                        <select id="export-ai-model" class="form-control" style="border-left: 3px solid #6366f1;">
                                            <option value="gemini-4-helium" selected>Gemini 4 Helium ✓</option>
                                            <option value="gemini-3.5-flash-lite">Gemini 3.5 Flash Lite</option>
                                            <option value="gemini-3.8-flash">Gemini 3.8 Flash</option>
                                            <option value="gemini-4-neon">Gemini 4 Neon (Smart)</option>
                                            <option value="gemini-4-carbon">Gemini 4 Carbon (Power)</option>
                                            <option value="claude-sonnet-5-6">Claude Sonnet 5.6 (Smart)</option>
                                            <option value="claude-opus-5-6">Claude Opus 5.6 (Power)</option>
                                            <option value="claude-haiku-5-5">Claude Haiku 5.5 (Fast)</option>
                                            <option value="claude-fable-5-2">Claude Fable 5.2 (Deep)</option>
                                        </select>
                                        <small style="color: #666; font-size: 0.85em; display: block; margin-top: 4px;">
                                            <i class="fas fa-robot"></i> Select which AI generates the investment recommendations.
                                        </small>
                                    </div>
                                </div>

                                <div id="da1-options" style="display: none;">
                                    <div class="form-group">
                                        <label for="tax-year"><strong>Tax Year:</strong></label>
                                        <input type="number" id="tax-year" class="form-control"
                                            value="${new Date().getFullYear() - 1}" min="2020" max="${new Date().getFullYear()}">
                                    </div>
                                    <div class="form-group">
                                        <label for="da1-format"><strong>Format:</strong></label>
                                        <select id="da1-format" class="form-control">
                                            <option value="txt">Text Report (Printable)</option>
                                            <option value="csv">CSV (Spreadsheet)</option>
                                            <option value="json">JSON (Data Format)</option>
                                        </select>
                                    </div>
                                    <div class="export-info" style="background: #fff3cd; border-left-color: #ffc107;">
                                        <p><i class="fas fa-exclamation-triangle"></i>
                                            DA-1 form data for Swiss tax reporting (IBKR positions only). Please verify with a tax advisor.</p>
                                    </div>
                                </div>

                                <div id="wealth-options" style="display: none;">
                                    <div class="form-group">
                                        <label for="wealth-year"><strong>Tax Year:</strong></label>
                                        <input type="number" id="wealth-year" class="form-control"
                                            value="${new Date().getFullYear() - 1}" min="2020" max="${new Date().getFullYear()}">
                                    </div>
                                    <div class="form-group">
                                        <label for="wealth-format"><strong>Format:</strong></label>
                                        <select id="wealth-format" class="form-control">
                                            <option value="txt">Text Report (Printable)</option>
                                            <option value="csv">CSV (Spreadsheet)</option>
                                            <option value="json">JSON (Data Format)</option>
                                        </select>
                                    </div>
                                    <div class="export-info" style="background: #e8f5e9; border-left-color: #4CAF50;">
                                        <p><i class="fas fa-info-circle"></i>
                                            Wealth statement based on IBKR positions only. Use for Swiss tax Vermögensverzeichnis.</p>
                                    </div>
                                </div>

                                <div id="transaction-options" style="display: none;">
                                    <div class="form-group">
                                        <label for="start-date"><strong>Start Date:</strong></label>
                                        <input type="date" id="start-date" class="form-control"
                                            value="${new Date(new Date().setMonth(new Date().getMonth() - 3)).toISOString().split('T')[0]}">
                                    </div>
                                    <div class="form-group">
                                        <label for="end-date"><strong>End Date:</strong></label>
                                        <input type="date" id="end-date" class="form-control"
                                            value="${new Date().toISOString().split('T')[0]}">
                                    </div>
                                    <div class="form-group">
                                        <label for="transaction-format"><strong>Format:</strong></label>
                                        <select id="transaction-format" class="form-control">
                                            <option value="csv">CSV</option>
                                            <option value="excel">Excel</option>
                                            <option value="json">JSON</option>
                                        </select>
                                    </div>
                                </div>

                                <div id="performance-options" style="display: none;">
                                    <div class="form-group">
                                        <label for="performance-period"><strong>Period:</strong></label>
                                        <select id="performance-period" class="form-control">
                                            <option value="YTD">Year to Date</option>
                                            <option value="1M">Last Month</option>
                                            <option value="3M">Last 3 Months</option>
                                            <option value="6M">Last 6 Months</option>
                                            <option value="1Y">Last Year</option>
                                            <option value="ALL">All Time</option>
                                        </select>
                                    </div>
                                    <div class="form-group">
                                        <label for="performance-format"><strong>Format:</strong></label>
                                        <select id="performance-format" class="form-control">
                                            <option value="json">JSON</option>
                                            <option value="txt">Text Report</option>
                                        </select>
                                    </div>
                                </div>

                                <div id="goals-options" style="display: none;">
                                    <div class="form-group">
                                        <label for="goals-format"><strong>Format:</strong></label>
                                        <select id="goals-format" class="form-control">
                                            <option value="json">JSON</option>
                                            <option value="txt">Text Report</option>
                                        </select>
                                    </div>
                                </div>

                                <div class="export-info">
                                    <p><i class="fas fa-info-circle"></i>
                                        Exports include comprehensive portfolio data, analysis, and reports.</p>
                                </div>

                                <!-- Recent Exports Section -->
                                <div class="recent-exports-section" style="margin-top: 1.5rem; border-top: 2px solid #e2e8f0; padding-top: 1.25rem;">
                                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.75rem; cursor: pointer;" onclick="toggleRecentExports()">
                                        <div style="display: flex; align-items: center; gap: 0.5rem; font-weight: 600; color: #334155; font-size: 0.95rem;">
                                            <i class="fas fa-history" style="color: #6366f1;"></i>
                                            Recent Exports
                                            <span id="recent-exports-count" style="background: #6366f1; color: white; border-radius: 999px; padding: 1px 8px; font-size: 0.75rem; font-weight: 700;">…</span>
                                        </div>
                                        <i id="recent-exports-chevron" class="fas fa-chevron-down" style="color: #94a3b8; transition: transform 0.2s;"></i>
                                    </div>
                                    <div id="recent-exports-list" style="">
                                        <div style="text-align: center; padding: 1rem; color: #94a3b8; font-size: 0.85rem;">
                                            <i class="fas fa-spinner fa-spin"></i> Loading exports…
                                        </div>
                                    </div>
                                </div>
                            </div>
                            <div class="modal-footer">
                                <button class="btn btn-secondary" onclick="closeExportModal()">Cancel</button>
                                <button class="btn btn-primary" onclick="performSwissExport()">
                                    <i class="fas fa-download"></i> Export
                                </button>
                            </div>
                        </div>
                </div>
                    `;

    // Add modal to page
    document.body.insertAdjacentHTML('beforeend', modalHtml);

    // Load recent exports asynchronously
    loadRecentExports();

    // Add modal styles if not already present
    if (!document.getElementById('export-modal-styles')) {
        const styles = `
            <style id="export-modal-styles">
                .modal {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: rgba(15, 23, 42, 0.6);
                    backdrop-filter: blur(8px);
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    z-index: 2000; /* Higher than sidebar (1000) */
                    animation: fadeIn 0.3s ease;
                }
                .modal-content {
                    background: white;
                    padding: 0;
                    border-radius: 16px;
                    box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
                    width: 90%;
                    max-width: 600px;
                    max-height: 90vh;
                    overflow-y: auto;
                    border: 1px solid rgba(255,255,255,0.1);
                    animation: slideUp 0.3s ease;
                }
                @keyframes slideUp {
                    from { transform: translateY(20px); opacity: 0; }
                    to { transform: translateY(0); opacity: 1; }
                }
                @keyframes fadeIn {
                    from { opacity: 0; }
                    to { opacity: 1; }
                }
                .modal-header {
                    padding: 1.5rem;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    border-radius: 16px 16px 0 0;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                .modal-header h3 {
                    margin: 0;
                    font-size: 1.25rem;
                    font-weight: 600;
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                }
                .modal-close {
                    background: rgba(255,255,255,0.2);
                    border: none;
                    font-size: 1.5rem;
                    cursor: pointer;
                    color: white;
                    padding: 0;
                    width: 32px;
                    height: 32px;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    transition: background 0.2s;
                    line-height: 1;
                }
                .modal-close:hover {
                    background: rgba(255,255,255,0.3);
                }
                .modal-body {
                    padding: 2rem;
                }
                .modal-footer {
                    padding: 1.5rem 2rem;
                    background: #f8fafc;
                    border-top: 1px solid #e2e8f0;
                    display: flex;
                    justify-content: flex-end;
                    gap: 1rem;
                    border-radius: 0 0 16px 16px;
                }
                .form-group {
                    margin-bottom: 1.5rem;
                }
                .form-group label {
                    display: block;
                    margin-bottom: 0.5rem;
                    color: #475569;
                    font-weight: 500;
                    font-size: 0.95rem;
                }
                .form-control {
                    width: 100%;
                    padding: 0.75rem 1rem;
                    border: 2px solid #e2e8f0;
                    border-radius: 10px;
                    font-size: 1rem;
                    transition: all 0.2s;
                    background: #f8fafc;
                }
                .form-control:focus {
                    border-color: #667eea;
                    background: white;
                    outline: none;
                    box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
                }
                .checkbox-label {
                    display: flex;
                    align-items: center;
                    gap: 12px;
                    padding: 1rem;
                    background: #f8fafc;
                    border-radius: 10px;
                    border: 1px solid #e2e8f0;
                    cursor: pointer;
                    transition: all 0.2s;
                }
                .checkbox-label:hover {
                    border-color: #cbd5e1;
                    background: white;
                }
                .checkbox-label input[type="checkbox"] {
                    width: 1.2rem;
                    height: 1.2rem;
                    accent-color: #667eea;
                }
                .export-info {
                    background: #eff6ff;
                    padding: 1rem 1.25rem;
                    border-radius: 10px;
                    border-left: 4px solid #3b82f6;
                    margin-top: 1rem;
                }
                .export-info p {
                    margin: 0;
                    color: #1e40af;
                    font-size: 0.9rem;
                    display: flex;
                    gap: 0.5rem;
                }
                .btn {
                    padding: 0.6rem 1.2rem;
                    border-radius: 8px;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.2s;
                    border: none;
                }
                .btn-primary {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    box-shadow: 0 4px 6px -1px rgba(102, 126, 234, 0.4);
                }
                .btn-primary:hover {
                    transform: translateY(-1px);
                    box-shadow: 0 10px 15px -3px rgba(102, 126, 234, 0.5);
                }
                .btn-secondary {
                    background: white;
                    color: #64748b;
                    border: 1px solid #cbd5e1;
                }
                .btn-secondary:hover {
                    background: #f1f5f9;
                    color: #334155;
                }
                .export-history-item {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 0.65rem 0.85rem;
                    border-radius: 10px;
                    border: 1px solid #e2e8f0;
                    margin-bottom: 0.5rem;
                    cursor: pointer;
                    transition: all 0.18s;
                    background: #f8fafc;
                }
                .export-history-item:hover {
                    background: #eff6ff;
                    border-color: #bfdbfe;
                    transform: translateX(2px);
                }
                .export-history-icon {
                    font-size: 1.3rem;
                    width: 28px;
                    text-align: center;
                    flex-shrink: 0;
                }
                .export-history-info {
                    flex: 1;
                    min-width: 0;
                }
                .export-history-name {
                    font-weight: 600;
                    font-size: 0.82rem;
                    color: #1e293b;
                    white-space: nowrap;
                    overflow: hidden;
                    text-overflow: ellipsis;
                }
                .export-history-meta {
                    font-size: 0.75rem;
                    color: #94a3b8;
                    margin-top: 1px;
                }
                .export-history-dl {
                    background: #6366f1;
                    color: white;
                    border: none;
                    border-radius: 7px;
                    padding: 0.35rem 0.6rem;
                    cursor: pointer;
                    font-size: 0.8rem;
                    flex-shrink: 0;
                    transition: background 0.2s, transform 0.15s;
                }
                .export-history-dl:hover {
                    background: #4f46e5;
                    transform: scale(1.08);
                }
        /* ===== SIDEBAR NAVIGATION STYLES (legacy safe CSS) ===== */
        .sidebar {
            position: fixed;
            left: 0;
            top: 0;
            width: 260px;
            height: 100vh;
            background: linear-gradient(180deg, #1e3a5f 0%, #152a45 100%);
            z-index: 1000;
            transition: transform 0.3s ease;
            overflow-y: auto;
            box-shadow: 2px 0 10px rgba(0, 0, 0, 0.3);
        }
        .sidebar.collapsed { transform: translateX(-260px); }
        .sidebar-header { padding: 1.5rem 1rem; background: rgba(0, 0, 0, 0.2); border-bottom: 1px solid rgba(255, 255, 255, 0.1); }
        .sidebar-logo { display: flex; align-items: center; gap: 0.75rem; color: white; font-size: 1.25rem; font-weight: 600; }
        .sidebar-logo i { font-size: 1.5rem; color: #4CAF50; }
        .nav-menu { padding: 1rem 0; }
        .nav-item { padding: 0.75rem 1.5rem; margin: 0.25rem 0.5rem; color: rgba(255, 255, 255, 0.8); cursor: pointer; border-radius: 8px; transition: all 0.2s; display: flex; align-items: center; gap: 0.75rem; font-size: 0.95rem; }
        .nav-item:hover { background: rgba(255, 255, 255, 0.1); color: white; transform: translateX(5px); }
        .nav-item.active { background: linear-gradient(90deg, #4CAF50 0%, #45a049 100%); color: white; font-weight: 500; box-shadow: 0 2px 8px rgba(76, 175, 80, 0.3); }
        .nav-item i { width: 20px; text-align: center; font-size: 1.1rem; }
        .nav-section-title { padding: 1rem 1.5rem 0.5rem 1.5rem; color: rgba(255, 255, 255, 0.5); font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
        .sidebar-toggle { position: fixed; left: 270px; top: 20px; z-index: 999; background: #1e3a5f; color: white; border: none; padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: all 0.3s; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3); }
        .sidebar-toggle:hover { background: #2a4d7c; transform: scale(1.05); }
        .sidebar.collapsed ~ .sidebar-toggle { left: 10px; }
        .main-content { margin-left: 260px; min-height: 100vh; transition: margin-left 0.3s ease; }
        .sidebar.collapsed ~ .main-content { margin-left: 0; }
        .header { position: sticky; top: 0; z-index: 998; }
        .content-section { display: none; animation: fadeIn 0.4s ease; }
        .content-section.active { display: block; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
        @media (max-width: 768px) {
            .sidebar { transform: translateX(-260px); }
            .sidebar.mobile-open { transform: translateX(0); }
            .main-content { margin-left: 0; }
            .sidebar-toggle { left: 10px; }
                }

    </style >
                    `;
        document.head.insertAdjacentHTML('beforeend', styles);
    }
}

function closeExportModal() {
    const modal = document.getElementById('export-modal');
    if (modal) {
        modal.remove();
    }
}

function updateExportOptions() {
    const exportType = document.getElementById('export-type').value;

    // Hide all option sections
    document.getElementById('portfolio-options').style.display = 'none';
    document.getElementById('da1-options').style.display = 'none';
    document.getElementById('wealth-options').style.display = 'none';
    document.getElementById('transaction-options').style.display = 'none';
    document.getElementById('performance-options').style.display = 'none';
    document.getElementById('goals-options').style.display = 'none';

    // Show relevant section
    if (exportType === 'portfolio') {
        document.getElementById('portfolio-options').style.display = 'block';
    } else if (exportType === 'da1') {
        document.getElementById('da1-options').style.display = 'block';
    } else if (exportType === 'wealth') {
        document.getElementById('wealth-options').style.display = 'block';
    } else if (exportType === 'transactions') {
        document.getElementById('transaction-options').style.display = 'block';
    } else if (exportType === 'performance') {
        document.getElementById('performance-options').style.display = 'block';
    } else if (exportType === 'goals') {
        document.getElementById('goals-options').style.display = 'block';
    }
}

async function performSwissExport() {
    const exportType = document.getElementById('export-type').value;

    try {
        let url = '';
        let params = new URLSearchParams();

        if (exportType === 'portfolio') {
            // Original portfolio export
            await performExport();
            return;
        } else if (exportType === 'da1') {
            url = '/api/export/da1';
            params.append('year', document.getElementById('tax-year').value);
            params.append('format', document.getElementById('da1-format').value);
        } else if (exportType === 'wealth') {
            url = '/api/export/wealth';
            params.append('year', document.getElementById('wealth-year').value);
            params.append('format', document.getElementById('wealth-format').value);
        } else if (exportType === 'transactions') {
            url = '/api/export/transactions';
            params.append('start_date', document.getElementById('start-date').value);
            params.append('end_date', document.getElementById('end-date').value);
            params.append('format', document.getElementById('transaction-format').value);
        } else if (exportType === 'performance') {
            url = '/api/export/performance';
            params.append('period', document.getElementById('performance-period').value);
            params.append('format', document.getElementById('performance-format').value);
        } else if (exportType === 'goals') {
            url = '/api/export/goals';
            params.append('format', document.getElementById('goals-format').value);
        }

        log(`📊 Exporting ${exportType} data...`);

        // Fetch the export
        const response = await fetch(`${url}?${params.toString()}`);

        if (!response.ok) {
            throw new Error(`Export failed: ${response.statusText} `);
        }

        const contentType = response.headers.get('content-type');

        if (contentType.includes('application/json')) {
            // JSON response - display in new window
            const data = await response.json();
            const jsonStr = JSON.stringify(data, null, 2);
            const blob = new Blob([jsonStr], { type: 'application/json' });
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `${exportType}_${new Date().toISOString().split('T')[0]}.json`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(downloadUrl);
            a.remove();
        } else if (contentType.includes('text/plain') || contentType.includes('text/csv')) {
            // Text/CSV response - download
            const text = await response.text();
            const blob = new Blob([text], { type: contentType });
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            const extension = contentType.includes('csv') ? 'csv' : 'txt';
            a.download = `${exportType}_${new Date().toISOString().split('T')[0]}.${extension} `;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(downloadUrl);
            a.remove();
        } else if (contentType.includes('spreadsheet')) {
            // Excel file
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `${exportType}_${new Date().toISOString().split('T')[0]}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(downloadUrl);
            a.remove();
        }

        log(`✅ ${exportType} export completed successfully!`);
        closeExportModal();

    } catch (error) {
        console.error('Export error:', error);
        log(`❌ Export failed: ${error.message} `);
        alert(`Export failed: ${error.message} `);
    }
}

function shutdownDashboard() {
    console.log('🔧 shutdownDashboard() called - Function accessible!');
    if (confirm('Are you sure you want to shutdown the dashboard? This will close the application.')) {
        log('🛑 Shutting down dashboard...');
        console.log('🛑 User confirmed shutdown, proceeding');

        // Show shutdown message
        const shutdownMessage = document.createElement('div');
        shutdownMessage.innerHTML = `
                    < div style = "position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); 
                background: linear - gradient(135deg, #dc3545 0 %, #fd7e14 100 %);
                color: white; padding: 2rem; border - radius: 12px; text - align: center;
                box - shadow: 0 20px 60px rgba(220, 53, 69, 0.3); z - index: 10000; ">
                    < i class="fas fa-power-off" style = "font-size: 2rem; margin-bottom: 1rem;" ></i >
                        <h3>Dashboard Shutting Down</h3>
                        <p>Please wait while the application closes...</p>
                    </div >
                    <div style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; 
                                background: rgba(0,0,0,0.8); z-index: 9999;"></div>
                `;
        document.body.appendChild(shutdownMessage);

        // Send shutdown request to server
        fetch('/api/shutdown', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        }).then(response => {
            if (response.ok) {
                log('✅ Shutdown request sent successfully');
                setTimeout(() => {
                    window.close(); // Try to close the window
                }, 2000);
            } else {
                log('❌ Failed to send shutdown request');
            }
        }).catch(error => {
            log('❌ Error during shutdown: ' + error.message);
        });
    }
}

// Make sure the function is available globally
window.shutdownDashboard = shutdownDashboard;

async function loadRecentExports() {
    const listEl = document.getElementById('recent-exports-list');
    const countEl = document.getElementById('recent-exports-count');
    if (!listEl) return;

    try {
        const resp = await fetch('/api/export/list');
        const data = await resp.json();

        const allExports = [];
        for (const [fmt, files] of Object.entries(data.exports || {})) {
            for (const file of files) {
                allExports.push({ ...file, format: fmt });
            }
        }

        // Sort newest first
        allExports.sort((a, b) => new Date(b.modified) - new Date(a.modified));

        if (countEl) countEl.textContent = allExports.length;

        if (allExports.length === 0) {
            listEl.innerHTML = `<div style="text-align:center;padding:1rem;color:#94a3b8;font-size:0.85rem;"><i class="fas fa-folder-open"></i> No exports yet</div>`;
            return;
        }

        const fmtIcon = { json: 'fa-file-code', csv: 'fa-file-csv', excel: 'fa-file-excel' };
        const fmtColor = { json: '#f59e0b', csv: '#10b981', excel: '#22c55e' };

        listEl.innerHTML = allExports.slice(0, 10).map(f => {
            const dt = new Date(f.modified);
            const dateStr = dt.toLocaleDateString('en-CH', { day: '2-digit', month: 'short', year: 'numeric' });
            const timeStr = dt.toLocaleTimeString('en-CH', { hour: '2-digit', minute: '2-digit' });
            const icon = fmtIcon[f.format] || 'fa-file';
            const color = fmtColor[f.format] || '#6366f1';
            const shortName = f.filename.length > 38 ? f.filename.substring(0, 35) + '…' : f.filename;
            return `
                <div class="export-history-item" data-download-file="${escapeHtml(f.filename)}" title="${escapeHtml(f.filename)}">
                    <div class="export-history-icon" style="color:${color}">
                        <i class="fas ${icon}"></i>
                    </div>
                    <div class="export-history-info">
                        <div class="export-history-name">${escapeHtml(shortName)}</div>
                        <div class="export-history-meta">${escapeHtml(dateStr)} ${escapeHtml(timeStr)} · ${escapeHtml(f.size_human)}</div>
                    </div>
                    <button class="export-history-dl" title="Download">
                        <i class="fas fa-download"></i>
                    </button>
                </div>`;
        }).join('');
        listEl.querySelectorAll('.export-history-item[data-download-file]').forEach(el => {
            el.addEventListener('click', () => downloadExportFile(el.getAttribute('data-download-file')));
        });

    } catch (e) {
        if (listEl) listEl.innerHTML = `<div style="text-align:center;padding:0.75rem;color:#ef4444;font-size:0.8rem;"><i class="fas fa-exclamation-triangle"></i> Could not load recent exports</div>`;
    }
}

function toggleRecentExports() {
    const list = document.getElementById('recent-exports-list');
    const chevron = document.getElementById('recent-exports-chevron');
    if (!list) return;
    const isHidden = list.style.display === 'none';
    list.style.display = isHidden ? '' : 'none';
    if (chevron) chevron.style.transform = isHidden ? '' : 'rotate(-90deg)';
}

async function performExport() {
    const format = document.getElementById('export-format').value;
    const filename = document.getElementById('export-filename').value.trim();
    const compress = document.getElementById('export-compress').checked;
    const includeManual = document.getElementById('export-manual') ? document.getElementById('export-manual').checked : true;
    const aiModel = document.getElementById('export-ai-model') ? document.getElementById('export-ai-model').value : 'gemini';

    // Show loading state on button (keep modal open)
    const exportBtn = document.querySelector('#export-modal .btn-primary');
    const originalBtnHtml = exportBtn ? exportBtn.innerHTML : '';
    if (exportBtn) {
        exportBtn.disabled = true;
        exportBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating…';
    }

    log(`📁 Starting ${format.toUpperCase()} export${filename ? ` as "${filename}"` : ''} using ${aiModel}...`);

    try {
        const response = await fetch('/api/export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                format: format,
                filename: filename || null,
                compress: compress,
                include_manual: includeManual,
                ai_model: aiModel
            })
        });

        const result = await response.json();

        if (result.success) {
            const size = result.compressed_size_bytes || result.file_size_bytes;
            const sizeStr = formatFileSize(size);
            const compression = result.compression_ratio || '0%';

            log(`✅ Export completed: ${result.filename} (${sizeStr})`);
            if (compression !== '0%') {
                log(`📦 Compression: ${compression} space saved`);
            }

            // Restore button
            if (exportBtn) {
                exportBtn.disabled = false;
                exportBtn.innerHTML = originalBtnHtml;
            }

            // Refresh the Recent Exports list in-place
            await loadRecentExports();

            // Auto-download the file immediately
            downloadExportFile(result.filename);

            // Also show a brief toast notification
            showDownloadNotification(result.filename, sizeStr);

        } else {
            log(`❌ Export failed: ${result.error} `);
            if (exportBtn) {
                exportBtn.disabled = false;
                exportBtn.innerHTML = originalBtnHtml;
            }
        }

    } catch (error) {
        log(`❌ Export error: ${error.message} `);
        if (exportBtn) {
            exportBtn.disabled = false;
            exportBtn.innerHTML = originalBtnHtml;
        }
    }
}

function showDownloadNotification(filename, size) {
    const wrapper = document.createElement('div');
    wrapper.innerHTML = `
                    <div class="download-notification" style="
                position: fixed;
                top: 20px;
                right: 20px;
                background: #4caf50;
                color: white;
                padding: 15px 20px;
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
                z-index: 10001;
                min-width: 300px;
                ">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <i class="fas fa-check-circle" style="font-size: 18px;"></i>
                        <div>
                            <div style="font-weight: bold;">Export Ready</div>
                            <div style="font-size: 12px; opacity: 0.9;">${escapeHtml(filename)} (${escapeHtml(size)})</div>
                        </div>
                    </div>
                    <div style="margin-top: 10px; text-align: right;">
                        <button data-dl-btn="1" style="
                            background: rgba(255,255,255,0.2);
                            border: 1px solid rgba(255,255,255,0.3);
                            color: white;
                            padding: 5px 15px;
                            border-radius: 4px;
                            cursor: pointer;
                            font-size: 12px;
                            margin-right: 10px;
                        ">
                            <i class="fas fa-download"></i> Download
                        </button>
                        <button onclick="closeNotification(this)" style="
                            background: none;
                            border: none;
                            color: white;
                            cursor: pointer;
                            font-size: 16px;
                        ">×</button>
                    </div>
                </div>`;
    const dlBtn = wrapper.querySelector('[data-dl-btn]');
    if (dlBtn) dlBtn.addEventListener('click', () => downloadExportFile(filename));
    const notifEl = wrapper.firstElementChild;
    document.body.appendChild(notifEl);

    // Auto-hide after 10 seconds
    setTimeout(() => {
        if (notifEl && notifEl.parentNode) notifEl.remove();
    }, 10000);
}

function downloadExportFile(filename) {
    const downloadUrl = `/api/export/download/${encodeURIComponent(filename)}`;
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = filename;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    log(`📥 Download started: ${filename} `);
}

function closeNotification(button) {
    const notification = button.closest('.download-notification');
    if (notification) {
        notification.remove();
    }
}

function formatFileSize(bytes) {
    const sizes = ['B', 'KB', 'MB', 'GB'];
    if (bytes === 0) return '0 B';
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
}

function updateNews(newsItems) {
    const container = document.getElementById('news-container');
    if (!newsItems || newsItems.length === 0) {
        container.innerHTML = `
                    <div class="news-item">
                        <div class="news-title">No news available</div>
                        <div class="news-summary">Unable to fetch financial news at this time.</div>
                        <div class="news-meta">Just now</div>
                    </div>
                    `;
        return;
    }

    container.innerHTML = newsItems.map(item => {
        let linkUrl = safeUrl(item.link);
        let isSearch = false;

        if (linkUrl === '#') {
            linkUrl = `https://www.google.com/search?q=${encodeURIComponent(item.title || '')}`;
            isSearch = true;
        }

        return `
        <div style="padding: 12px; border-bottom: 1px solid var(--md-sys-color-outline-variant);">
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="font-size: 11px; color: var(--md-sys-color-primary); font-weight: 500;">
                    ${escapeHtml(item.source || 'Market News')}
                </span>
                <span style="font-size: 11px; color: var(--md-sys-color-outline);">
                    ${escapeHtml(item.published || '')}
                </span>
            </div>
            <a href="${escapeHtml(linkUrl)}" target="_blank" rel="noopener noreferrer" style="text-decoration: none; color: inherit; display: block;">
                <div style="font-weight: 500; margin-bottom: 4px; font-size: 14px; color: var(--md-sys-color-on-surface); display: flex; align-items: start; gap: 6px;">
                    <span>${escapeHtml(item.title || '')}</span>
                    <i class="fas ${isSearch ? 'fa-search' : 'fa-external-link-alt'}" style="font-size: 10px; opacity: 0.5; margin-top: 4px;"></i>
                </div>
            </a>
            <div style="font-size: 12px; color: var(--md-sys-color-on-surface-variant); line-height: 1.4;">
                ${escapeHtml(item.summary || '')}
            </div>
        </div>
        `;
    }).join('');
}

function updateInvestmentRecommendationsLegacy(recommendations, context) {
    // We only have one main container now in the AI Analysis section
    const container = document.getElementById('investment-recommendations-container-home');
    const summaryContainer = document.getElementById('ai-summary-container');
    const statusBadge = document.getElementById('ai-status-badge');

    // Reset button state if it was loading
    const refreshBtn = document.getElementById('refresh-ai-btn');
    if (refreshBtn) {
        refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh Analysis';
        refreshBtn.disabled = false;
    }

    // Handle AI Status Badge
    if (statusBadge) {
        statusBadge.style.display = 'inline-block';
        if (context && context.is_ai_generated === false) {
            // Offline / Smart Rules Mode
            statusBadge.className = 'badge badge-warning';
            statusBadge.style.background = 'rgba(236, 201, 75, 0.2)';
            statusBadge.style.color = '#ecc94b';
            statusBadge.style.border = '1px solid rgba(236, 201, 75, 0.3)';
            statusBadge.innerHTML = '<i class="fas fa-microchip"></i> Smart Rules (Offline)';
        } else {
            // Online / LLM Mode
            statusBadge.className = 'badge badge-success';
            statusBadge.style.background = 'rgba(72, 187, 120, 0.2)';
            statusBadge.style.color = '#48bb78';
            statusBadge.style.border = '1px solid rgba(72, 187, 120, 0.3)';
            statusBadge.innerHTML = '<i class="fas fa-brain"></i> AI Online';
        }
    }

    // Render AI Summary if available
    if (context && (context.summary || context.available_budget)) {
        // Determine mode-specific styling
        const isOffline = context.is_ai_generated === false;

        // Sentiment color logic
        const sentimentColor = context.market_sentiment === 'Bullish' ? '#48bb78' : (context.market_sentiment === 'Bearish' ? '#f56565' : '#ecc94b');

        // Styling configuration
        const boxBorderColor = isOffline ? '#ed8936' : sentimentColor;
        const boxIcon = isOffline ? 'fa-laptop-code' : 'fa-robot';
        const boxTitle = isOffline ? 'Smart Logic Insight (Offline)' : `AI Insight (${context.market_sentiment || 'Neutral'})`;
        const boxBg = isOffline ? 'rgba(237, 137, 54, 0.1)' : 'rgba(45, 55, 72, 0.5)';
        const headerColor = isOffline ? '#ed8936' : 'inherit';
        const iconColor = isOffline ? '#ed8936' : '#a0aec0';

        let budgetHtml = '';
        if (context.available_budget) {
            budgetHtml = `
            <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.1);">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <span style="color: #a0aec0; font-size: 0.9rem;"><i class="fas fa-wallet" style="margin-right: 6px;"></i> Planned Budget:</span>
                    <span style="color: #e2e8f0; font-weight: 600; font-family: monospace; background: rgba(0,0,0,0.2); padding: 2px 8px; border-radius: 4px;">${context.available_budget}</span>
                </div>
                ${context.budget_adjustment_reason && context.budget_adjustment_reason !== 'N/A' ? `
                <div style="margin-top: 5px; font-size: 0.85rem; color: #f6ad55; background: rgba(237, 137, 54, 0.15); padding: 5px 8px; border-radius: 4px;">
                    <i class="fas fa-info-circle"></i> <strong>Note:</strong> ${context.budget_adjustment_reason}
                </div>` : ''}
            </div>
            `;
        }

        let offlineNotice = '';
        if (isOffline) {
            offlineNotice = `
                <div style="margin-top: 8px; font-size: 0.85rem; color: #ed8936; display: flex; align-items: center; background: rgba(0,0,0,0.2); padding: 6px; border-radius: 4px;">
                    <i class="fas fa-exclamation-triangle" style="margin-right: 8px;"></i>
                    <span>Running in offline mode. Recommendations are based on pre-defined smart rules, not generative AI.</span>
                </div>
            `;
        }

        summaryContainer.innerHTML = `
                    <div class="ai-insight-box" style="background: ${boxBg}; padding: 15px; border-radius: 8px; border-left: 4px solid ${boxBorderColor}; margin-bottom: 20px;">
                        <h4 style="margin: 0 0 5px 0; display: flex; align-items: center; justify-content: space-between; color: ${headerColor};">
                            <span><i class="fas ${boxIcon}" style="margin-right: 8px; color: ${iconColor};"></i> ${boxTitle}</span>
                            <small style="font-size: 0.7rem; color: #a0aec0; font-weight: normal;">${new Date().toLocaleDateString()}</small>
                        </h4>
                        
                        ${context.strategy_rationale ? `<p style="margin: 5px 0 10px 0; font-style: italic; color: #cbd5e0; font-size: 0.9rem;">"${context.strategy_rationale}"</p>` : ''}
                        
                        <p style="margin: 0; color: #e2e8f0; font-size: 0.95rem;">${context.summary || ''}</p>
                        ${budgetHtml}
                        ${offlineNotice}
                    </div>
                    `;
    }

    if (!container) return;

    if (!recommendations || recommendations.length === 0) {
        container.innerHTML = `
                <div class="recommendation-card">
                        <div class="recommendation-header">
                            <div class="recommendation-title">No recommendations available</div>
                            <div class="recommendation-priority">Info</div>
                        </div>
                        <div class="recommendation-description">
                            Connect to IBKR to receive personalized AI investment recommendations.
                        </div>
                    </div>
                `;
        return;
    }

    container.innerHTML = recommendations.map(rec => {
        // Safe robust fallbacks for new schema vs old schema
        const title = rec.title || rec.action || 'Investment Opportunity';
        const description = rec.description || rec.rationale || 'No additional details provided.';
        const priority = rec.priority || 'Medium';
        const ticker = rec.ticker || rec.symbol || '';
        const conid = rec.ibkr_conid || rec.conid || '';
        const price = rec.current_price || '';
        const trend = rec.trend_3m || '';

        // Trend logic
        let trendBadge = '';
        if (trend) {
            let trendColor = '#a0aec0';
            let trendIcon = 'fa-minus';

            if (trend.toLowerCase().includes('up') || trend.toLowerCase().includes('bull')) {
                trendColor = '#48bb78';
                trendIcon = 'fa-arrow-trend-up';
            } else if (trend.toLowerCase().includes('down') || trend.toLowerCase().includes('bear')) {
                trendColor = '#f56565';
                trendIcon = 'fa-arrow-trend-down';
            }

            trendBadge = `<span style="display: inline-flex; align-items: center; font-size: 0.8rem; color: ${trendColor}; background: rgba(0,0,0,0.1); padding: 2px 6px; border-radius: 4px; margin-left: 8px;">
                            <i class="fas ${trendIcon}" style="margin-right: 4px;"></i> ${trend}
                          </span>`;
        }

        return `
                <div class="recommendation-card priority-${priority.toLowerCase()}">
                    <div class="recommendation-header">
                        <div class="recommendation-title">${title}</div>
                        <div class="recommendation-priority">${priority}</div>
                    </div>
                    <div class="recommendation-description">${description}</div>
                    
                    ${rec.amount ? `<div style="background: rgba(72, 187, 120, 0.1); color: #48bb78; padding: 4px 8px; border-radius: 4px; font-size: 0.85rem; margin-bottom: 8px; display: inline-block;"><strong>Invest:</strong> CHF ${rec.amount}</div>` : ''}
                    
                    ${rec.rationale && rec.description ? `<div class="recommendation-rationale" style="margin-top: 8px; font-style: italic; color: #a0aec0; font-size: 0.85rem;">Why: ${rec.rationale}</div>` : ''}
                    
                    <div class="recommendation-action">
                        ${ticker ? `
                        <div style="margin-bottom: 8px; font-size: 0.9rem; display: flex; align-items: center; flex-wrap: wrap;">
                            <span style="background: #edf2f7; color: #1a202c; padding: 3px 8px; border-radius: 6px; font-weight: 700; border: 1px solid #e2e8f0; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">${ticker}</span>
                            ${conid && conid != '0' ? `<span style="font-family: monospace; color: #4a5568; margin-left: 8px; font-size: 0.85rem;" title="IBKR Contract ID">#${conid}</span>` : ''}
                            ${price ? `<span style="margin-left: 10px; color: #e2e8f0; font-family: monospace;">${price}</span>` : ''}
                            ${trendBadge}
                        </div>` : ''}
                        
                        <div style="margin-top: 4px;">
                             <i class="fas fa-arrow-right"></i> ${rec.action || 'Review Position'}
                        </div>
                    </div>
                    <div class="recommendation-details">
                        <span class="detail-item"><i class="fas fa-chart-line"></i> Risk: ${rec.risk_level || 'Medium'}</span>
                        ${rec.potential_return ? `<span class="detail-item"><i class="fas fa-percentage"></i> Return: ${rec.potential_return}</span>` : ''}
                    </div>
                </div>
                `;
    }).join('');
}


// Removed redundant refreshInvestmentRecommendations because the refresh button has an event listener that reads ai-model-selector directly.


function refreshNews() {
    if (!isConnected) {
        log('❌ Cannot refresh news - WebSocket not ready');
        return;
    }
    log('📰 Refreshing financial news...');
    socket.emit('request_news_update');
}



// Goal Progress Tracking Functions
function loadGoalProgress() {
    log('🎯 Loading goal progress data...');

    fetch('/api/goals')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateGoalProgress(data.data);
                log('✅ Goal progress data loaded successfully');
            } else {
                log(`❌ Failed to load goals: ${data.error} `);
            }
        })
        .catch(error => {
            log(`❌ Error loading goal progress: ${error} `);
            console.error('Goal loading error:', error);
        });
}

function updateGoalProgress(goalsData) {
    const { goals, pillar_system, monthly_breakdown, projections } = goalsData;

    // Update goals grid
    const goalsContainer = document.getElementById('goals-container');
    if (goals && Object.keys(goals).length > 0) {
        goalsContainer.innerHTML = Object.entries(goals).map(([key, goal]) => `
                    <div class="goal-card">
                        <div class="goal-header">
                            <h4>${goal.title}</h4>
                            <span class="goal-priority">${goal.priority}</span>
                        </div>
                        <div class="goal-progress">
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: ${goal.progress}%"></div>
                            </div>
                            <span class="progress-text">${goal.progress.toFixed(1)}% complete</span>
                        </div>
                        <div class="goal-details">
                            <div><strong>Target:</strong> CHF ${goal.target.toLocaleString()}</div>
                            <div><strong>Current:</strong> CHF ${goal.current.toLocaleString()}</div>
                            <div><strong>Remaining:</strong> CHF ${goal.remaining.toLocaleString()}</div>
                            <div><strong>Timeline:</strong> ${goal.timeline}</div>
                            <div><strong>Projected:</strong> ${goal.projected_completion}</div>
                            <div style="margin-top: 0.5rem; opacity: 0.8;">${goal.description}</div>
                        </div>
                    </div>
                    `).join('');
    }

    // Update projections
    const projectionsContainer = document.getElementById('projections-container');
    if (projections) {
        projectionsContainer.innerHTML = Object.entries(projections).map(([scenario, data]) => `
                    <div class="projection-card">
                        <h5>${scenario.charAt(0).toUpperCase() + scenario.slice(1)} (${data.annual_return})</h5>
                        <div class="projection-value">CHF ${data.projected_value.toLocaleString()}</div>
                        <div class="projection-details">
                            Contributions: CHF ${data.total_contributions.toLocaleString()}<br>
                            Growth: CHF ${data.growth.toLocaleString()}
                        </div>
                    </div>
                    `).join('');
    }
}

function refreshGoals() {
    log('🎯 Refreshing goal progress...');
    loadGoalProgress();
}

// Advanced Analytics Functions
function showAnalyticsTab(tabName) {
    // Hide all tab contents
    document.querySelectorAll('.analytics-tab-content').forEach(content => {
        content.classList.remove('active');
    });

    // Remove active class from all tabs
    document.querySelectorAll('.analytics-tab').forEach(tab => {
        tab.classList.remove('active');
    });

    // Show selected tab content
    document.getElementById(`analytics - ${tabName} `).classList.add('active');

    // Add active class to clicked tab (find the correct tab button)
    const targetTab = document.querySelector(`.analytics - tab[onclick *= "${tabName}"]`);
    if (targetTab) {
        targetTab.classList.add('active');
    }

    // Load data for the selected tab
    loadAnalyticsData(tabName);

    log(`📊 Switched to ${tabName} analytics tab`);
}

function loadAnalyticsData(tabName) {
    if (!isConnected) {
        log('❌ Cannot load analytics - WebSocket not ready');
        return;
    }

    switch (tabName) {
        case 'sectors':
            loadSectorAnalysis();
            break;
        case 'performance':
            loadPerformanceAttribution();
            break;
        case 'tax':
            loadTaxOptimization();
            break;
        case 'correlation':
            loadCorrelationAnalysis();
            break;
    }
}

function loadSectorAnalysis() {
    log('📊 Loading sector analysis...');

    fetch('/api/analytics/sectors')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateSectorDisplay(data.data);
                log('✅ Sector analysis loaded successfully');
            } else {
                log(`❌ Failed to load sector analysis: ${data.error} `);
            }
        })
        .catch(error => {
            log(`❌ Error loading sector analysis: ${error} `);
            console.error('Sector analysis error:', error);
        });
}

function loadPerformanceAttribution() {
    log('📈 Loading performance attribution...');

    fetch('/api/analytics/performance')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updatePerformanceDisplay(data.data);
                log('✅ Performance attribution loaded successfully');
            } else {
                log(`❌ Failed to load performance attribution: ${data.error} `);
            }
        })
        .catch(error => {
            log(`❌ Error loading performance attribution: ${error} `);
            console.error('Performance attribution error:', error);
        });
}

function loadTaxOptimization() {
    log('💰 Loading tax optimization analysis...');

    fetch('/api/analytics/tax')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateTaxDisplay(data.data);
                log('✅ Tax optimization analysis loaded successfully');
            } else {
                log(`❌ Failed to load tax analysis: ${data.error} `);
            }
        })
        .catch(error => {
            log(`❌ Error loading tax analysis: ${error} `);
            console.error('Tax analysis error:', error);
        });
}

function loadCorrelationAnalysis() {
    log('📊 Loading correlation analysis...');
    // Simplified correlation display - could be enhanced with real market data

    document.getElementById('smi-correlation').textContent = '0.75';
    document.getElementById('spi-correlation').textContent = '0.68';
    document.getElementById('portfolio-beta').textContent = '0.82';

    // Update correlation bars
    document.querySelector('#analytics-correlation .correlation-fill').style.width = '75%';
    document.querySelectorAll('#analytics-correlation .correlation-fill')[1].style.width = '68%';

    // Beta interpretation
    document.getElementById('beta-interpretation').innerHTML = `
                    < p > <strong>Portfolio Beta: 0.82</strong></p >
                <p>Your portfolio is less volatile than the Swiss market (SMI). A beta of 0.82 means your portfolio typically moves 82% as much as the market - providing some downside protection while still capturing most of the upside.</p>
                <p><em>This is well-suited for a conservative Swiss investment strategy.</em></p>
                `;

    log('✅ Correlation analysis updated');
}

function updateSectorDisplay(sectorData) {
    const { sector_breakdown, currency_exposure, diversification_score, home_bias } = sectorData;

    // Update metrics
    document.getElementById('home-bias-value').textContent = `${home_bias.toFixed(1)}% `;
    document.getElementById('diversification-score-value').textContent = diversification_score;

    // Update currency breakdown
    const currencyContainer = document.getElementById('currency-breakdown');
    const currencies = [
        { code: 'CHF', flag: '🇨🇭', name: 'Swiss Franc' },
        { code: 'EUR', flag: '🇪🇺', name: 'Euro' },
        { code: 'USD', flag: '🇺🇸', name: 'US Dollar' },
        { code: 'Other', flag: '🌍', name: 'Other' }
    ];

    currencyContainer.innerHTML = currencies.map(currency => {
        const percentage = currency_exposure[currency.code] || 0;
        return `
                    < div class="currency-item" >
                        <span class="currency-flag">${currency.flag}</span>
                        <span class="currency-label">${currency.code}</span>
                        <span class="currency-percentage">${percentage.toFixed(1)}%</span>
                        <div class="currency-bar">
                            <div class="currency-fill" style="width: ${percentage}%;"></div>
                        </div>
                    </div >
                    `;
    }).join('');

    // Create sector pie chart
    createSectorChart(sector_breakdown);
}

function updatePerformanceDisplay(performanceData) {
    const { attribution_data, best_performer, worst_performer, number_of_winners, number_of_losers, total_return } = performanceData;

    // Update best/worst performers
    if (best_performer) {
        document.getElementById('best-performer-symbol').textContent = best_performer.symbol;
        document.getElementById('best-performer-return').textContent = `+ ${best_performer.position_return.toFixed(2)}% `;
        document.getElementById('best-performer-contribution').textContent = `CHF ${best_performer.contribution.toFixed(0)} `;
    }

    if (worst_performer) {
        document.getElementById('worst-performer-symbol').textContent = worst_performer.symbol;
        document.getElementById('worst-performer-return').textContent = `${worst_performer.position_return.toFixed(2)}% `;
        document.getElementById('worst-performer-contribution').textContent = `CHF ${worst_performer.contribution.toFixed(0)} `;
    }

    // Update performance stats
    document.getElementById('winners-count').textContent = number_of_winners;
    document.getElementById('losers-count').textContent = number_of_losers;
    document.getElementById('total-return-value').textContent = `CHF ${total_return.toFixed(0)} `;

    // Create contribution chart
    createContributionChart(attribution_data);
}

function updateTaxDisplay(taxData) {
    const { domestic_percentage, withholding_tax_impact, optimization_suggestions, tax_loss_harvesting_opportunities } = taxData;

    // Update tax stats
    document.getElementById('domestic-percentage').textContent = `${domestic_percentage.toFixed(1)}% `;
    document.getElementById('withholding-tax-impact').textContent = `CHF ${withholding_tax_impact.toFixed(0)} `;

    // Update suggestions
    const suggestionsContainer = document.getElementById('tax-suggestions');
    if (optimization_suggestions && optimization_suggestions.length > 0) {
        suggestionsContainer.innerHTML = optimization_suggestions.map(suggestion => `
                    < div class="suggestion-item" >
                        <div class="suggestion-category">${suggestion.category}</div>
                        <div class="suggestion-text">${suggestion.suggestion}</div>
                        <div class="suggestion-savings">Potential savings: CHF ${suggestion.potential_savings?.toFixed(0) || 0}</div>
                    </div >
                    `).join('');
    }

    // Update tax loss harvesting
    const lossContainer = document.getElementById('loss-opportunities');
    if (tax_loss_harvesting_opportunities && tax_loss_harvesting_opportunities.length > 0) {
        lossContainer.innerHTML = tax_loss_harvesting_opportunities.map(opp => `
                    < div class="loss-item" >
                        <span class="loss-symbol">${opp.symbol}</span>
                        <span class="loss-amount">CHF ${opp.loss.toFixed(0)}</span>
                        <span class="loss-savings">Save CHF ${opp.potential_tax_savings.toFixed(0)}</span>
                    </div >
                    `).join('');
    } else {
        lossContainer.innerHTML = '<div class="loss-item">No tax loss harvesting opportunities identified</div>';
    }

    // Create holdings chart
    createHoldingsChart(domestic_percentage);
}

function createSectorChart(sectorBreakdown) {
    const canvas = document.getElementById('sectorChart');
    if (!canvas) {
        console.error('sectorChart canvas not found');
        return;
    }

    const ctx = canvas.getContext('2d');
    const sectors = Object.entries(sectorBreakdown);

    // Destroy existing chart if it exists
    if (window.sectorChart && typeof window.sectorChart.destroy === 'function') {
        window.sectorChart.destroy();
    }

    const colors = ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#20c997'];

    window.sectorChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: sectors.map(([name]) => name),
            datasets: [{
                data: sectors.map(([, data]) => data.percentage),
                backgroundColor: colors.slice(0, sectors.length),
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: false,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });

    // Update legend
    const legendContainer = document.getElementById('sector-legend');
    legendContainer.innerHTML = sectors.map(([name, data], index) => `
                    < div class="legend-item" >
                    <span class="legend-color" style="background: ${colors[index]};"></span>
                    <span class="legend-label">${name} (${data.percentage.toFixed(1)}%)</span>
                </div >
                    `).join('');
}

function createContributionChart(attributionData) {
    const canvas = document.getElementById('contributionChart');
    if (!canvas) {
        console.error('contributionChart canvas not found');
        return;
    }

    const ctx = canvas.getContext('2d');

    // Destroy existing chart if it exists
    if (window.contributionChart && typeof window.contributionChart.destroy === 'function') {
        window.contributionChart.destroy();
    }

    const sortedData = attributionData.sort((a, b) => b.contribution - a.contribution);

    window.contributionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sortedData.map(item => item.symbol),
            datasets: [{
                label: 'Contribution (CHF)',
                data: sortedData.map(item => item.contribution),
                backgroundColor: sortedData.map(item =>
                    item.contribution > 0 ? '#28a745' : '#dc3545'
                ),
                borderRadius: 4
            }]
        },
        options: {
            responsive: false,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: '#e9ecef'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

function createHoldingsChart(domesticPercentage) {
    const canvas = document.getElementById('holdingsChart');
    if (!canvas) {
        console.error('holdingsChart canvas not found');
        return;
    }

    const ctx = canvas.getContext('2d');

    // Destroy existing chart if it exists
    if (window.holdingsChart && typeof window.holdingsChart.destroy === 'function') {
        window.holdingsChart.destroy();
    }

    const foreignPercentage = 100 - domesticPercentage;

    window.holdingsChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Swiss Holdings', 'Foreign Holdings'],
            datasets: [{
                data: [domesticPercentage, foreignPercentage],
                backgroundColor: ['#dc3545', '#007bff'],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: false,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true
                    }
                }
            }
        }
    });
}

function refreshAnalytics() {
    if (!isConnected) {
        log('❌ Cannot refresh analytics - WebSocket not ready');
        return;
    }

    // Get currently active tab
    const activeTab = document.querySelector('.analytics-tab.active');
    if (activeTab) {
        const tabName = activeTab.onclick.toString().match(/showAnalyticsTab\('(.+)'\)/)[1];
        loadAnalyticsData(tabName);
        log('🔄 Analytics data refreshed');
    }
}

// Removed duplicate refreshAIRecommendations function

function clearLogs() {
    const logs = document.getElementById('logs');
    logs.innerHTML = '';
    log('🧹 Activity logs cleared');
}

function resetChart() {
    if (!performanceChart) return;

    const data = performanceChart.data;
    data.labels = [];
    data.datasets[0].data = [];

    performanceChart.update();
    log('📊 Performance chart reset');
}

function log(message) {
    const logs = document.getElementById('logs');
    if (!logs) {
        console.log(`[LOG] ${message}`);
        return;
    }
    const timestamp = new Date().toLocaleTimeString();

    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';
    logEntry.innerHTML = `
                    < span class="timestamp" > ${timestamp}</span >
                        <span>${message}</span>
                `;

    logs.appendChild(logEntry);
    logs.scrollTop = logs.scrollHeight;

    // Keep only last 50 log entries
    while (logs.children.length > 50) {
        logs.removeChild(logs.firstChild);
    }
}

function showLoading(elementId) {
    const el = document.getElementById(elementId);
    if (el) {
        el.innerHTML = '<div style="text-align: center; padding: 2rem; color: #a0aec0;"><i class="fas fa-spinner fa-spin fa-2x"></i><p style="margin-top: 1rem;">Loading...</p></div>';
    }
}

// ===== MANUAL ASSETS FUNCTIONS =====
const FX_RATES_MANUAL = {
    'CHF': 1.0, 'USD': 0.88, 'EUR': 0.95, 'GBP': 1.12, 'INR': 0.0105
};

function formatMoney(amount, currency) {
    return new Intl.NumberFormat('en-CH', { style: 'currency', currency: currency }).format(amount);
}

async function loadManualAssets() {
    try {
        const response = await fetch('/api/assets/manual');
        const data = await response.json();

        if (data.success) {
            renderManualAssets(data.assets);
        }
    } catch (error) {
        console.error('Error loading manual assets:', error);
    }

    // Trigger a general data update to refresh totals
    requestUpdate();
}

function renderManualAssets(assets) {
    const tbody = document.getElementById('assets-table-body');
    tbody.innerHTML = '';

    if (!assets || assets.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; color: #718096; padding: 2rem;">No manual assets added yet.</td></tr>';
        return;
    }

    const purposeLabels = {
        emergency_fund: 'Emergency Fund',
        pillar_3a: 'Pillar 3a',
        investable_wealth: 'Investable',
        education_fund: 'Education 2041',
        house_reserve: 'House Reserve',
        india_earmarked: 'India Earmarked',
        ulip_locked: 'Locked ULIP',
        illiquid_real_estate: 'Real Estate',
        other: 'Other'
    };

    assets.forEach(asset => {
        const valueCHF = asset.balance * (FX_RATES_MANUAL[asset.currency] || 1);
        const purposeLabel = purposeLabels[asset.purpose] || asset.purpose || 'Other';

        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid #e2e8f0';
        tr.innerHTML = `
                    <td style="padding: 1rem; font-weight: 500;">${escapeHtml(asset.name)}</td>
                    <td style="padding: 1rem;">${escapeHtml(asset.institution)}</td>
                    <td style="padding: 1rem;">${escapeHtml(asset.region || 'Global')}</td>
                    <td style="padding: 1rem;"><span class="md-chip" style="font-size: 0.75rem;">${escapeHtml(purposeLabel)}</span></td>
                    <td style="padding: 1rem;">${escapeHtml(asset.category)}</td>
                    <td style="padding: 1rem;">${escapeHtml(formatMoney(asset.balance, asset.currency))}</td>
                    <td style="padding: 1rem; font-weight: 600;">${escapeHtml(formatMoney(valueCHF, 'CHF'))}</td>
                    <td style="padding: 1rem; display: flex; gap: 6px;">
                        <button data-edit-asset="${escapeHtml(asset.id)}" class="md-icon-btn" title="Edit Balance" style="padding: 0.35rem 0.6rem;">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button data-delete-asset="${escapeHtml(asset.id)}" class="btn btn-danger" style="padding: 0.4rem 0.8rem; font-size: 0.9rem;">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                `;
        const editBtn = tr.querySelector('button[data-edit-asset]');
        if (editBtn) editBtn.addEventListener('click', () => editAssetBalance(asset.id, asset.balance, asset.name, asset.currency));
        const delBtn = tr.querySelector('button[data-delete-asset]');
        if (delBtn) delBtn.addEventListener('click', () => deleteAsset(asset.id));
        tbody.appendChild(tr);
    });
}

async function editAssetBalance(id, currentBalance, name, currency) {
    const input = prompt(`Update balance for ${name} (${currency}):`, String(currentBalance));
    if (input === null) return;
    const newBal = parseFloat(input);
    if (isNaN(newBal) || newBal < 0) {
        alert('Please enter a valid non-negative number.');
        return;
    }
    try {
        const resp = await fetch(`/api/assets/manual/${encodeURIComponent(id)}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ balance: newBal })
        });
        const data = await resp.json();
        if (data.success) {
            loadManualAssets();
        } else {
            alert('Failed to update asset: ' + (data.error || 'Unknown error'));
        }
    } catch (err) {
        alert('Error updating asset: ' + err.message);
    }
}

async function deleteAsset(id) {
    console.log('Attempting to delete asset with ID:', id);
    if (!confirm('Are you sure you want to delete this asset?')) return;

    try {
        const response = await fetch(`/api/assets/manual/${id}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.success) {
            console.log('Asset deleted successfully');
            loadManualAssets();
        } else {
            console.error('Delete failed:', data);
            alert('Error deleting asset');
        }
    } catch (error) {
        console.error('Error in deleteAsset:', error);
        alert('Error deleting asset');
    }
}

// Attach event listener for manual asset form
document.getElementById('add-asset-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const formData = new FormData(e.target);
    const assetData = Object.fromEntries(formData.entries());

    try {
        const response = await fetch('/api/assets/manual', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(assetData)
        });

        const result = await response.json();
        if (result.success) {
            e.target.reset();
            loadManualAssets();
            alert('Asset added successfully!');
        } else {
            alert('Error saving asset: ' + result.error);
        }
    } catch (error) {
        alert('Error submitting form');
    }
});

// Initial load of manual assets
loadManualAssets();
// ===== REMITTANCE TRACKER FUNCTIONS =====
async function loadRemittanceData() {
    try {
        const response = await fetch('/api/remittance');
        const data = await response.json();

        if (data.success) {
            renderRemittances(data.transactions);
            updateRemittanceSummary(data.summary);
        }
    } catch (error) {
        console.error('Error loading remittance data:', error);
    }
}

function renderRemittances(transactions) {
    const tbody = document.getElementById('remittance-table-body');
    tbody.innerHTML = '';

    if (!transactions || transactions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; color: #718096; padding: 2rem;">No transfers recorded yet.</td></tr>';
        return;
    }

    transactions.forEach(t => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid #e2e8f0';

        // Format category labels
        const catLabels = {
            'invest_house': '<span class="badge" style="background: #c6f6d5; color: #22543d;">🏠 House Fund</span>',
            'family_support': '<span class="badge" style="background: #bee3f8; color: #2c5282;">👨‍👩‍👧 Family</span>',
            'savings': '<span class="badge" style="background: #feebc8; color: #744210;">💰 Savings</span>'
        };

        tr.innerHTML = `
                    <td style="padding: 1rem;">${escapeHtml(new Date(t.date).toLocaleDateString())}</td>
                    <td style="padding: 1rem;">${catLabels[t.category] || escapeHtml(t.category)}</td>
                    <td style="padding: 1rem; font-weight: 500;">CHF ${parseFloat(t.amount_chf || 0).toLocaleString('en-CH', { minimumFractionDigits: 2 })}</td>
                    <td style="padding: 1rem; color: #718096;">${Number(t.rate || 0).toFixed(2)}</td>
                    <td style="padding: 1rem;">₹ ${parseFloat(t.amount_inr || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}</td>
                    <td style="padding: 1rem;">
                        <button data-delete-remit="${escapeHtml(t.id)}" class="btn btn-danger" style="padding: 0.4rem 0.8rem; font-size: 0.9rem;">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                `;
        const delBtn = tr.querySelector('button[data-delete-remit]');
        if (delBtn) delBtn.addEventListener('click', () => deleteRemittance(t.id));
        tbody.appendChild(tr);
    });
}

function updateRemittanceSummary(summary) {
    const totalChf = document.getElementById('remittance-total-chf');
    if (totalChf) totalChf.textContent = 'CHF ' + summary.total_sent_chf.toLocaleString('en-CH', { minimumFractionDigits: 2 });

    const totalInr = document.getElementById('remittance-total-inr');
    if (totalInr) totalInr.textContent = '₹ ' + summary.total_sent_inr.toLocaleString('en-IN', { maximumFractionDigits: 0 });

    const houseTotal = summary.category_split_chf.invest_house || 0;
    const familyTotal = summary.category_split_chf.family_support || 0;

    const houseEl = document.getElementById('remittance-house-fund');
    if (houseEl) houseEl.textContent = 'CHF ' + houseTotal.toLocaleString('en-CH', { minimumFractionDigits: 0 });

    const familyEl = document.getElementById('remittance-family-support');
    if (familyEl) familyEl.textContent = 'CHF ' + familyTotal.toLocaleString('en-CH', { minimumFractionDigits: 0 });
}

async function deleteRemittance(id) {
    if (!confirm('Are you sure you want to delete this transfer record?')) return;

    try {
        const response = await fetch(`/api/remittance/${id}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.success) {
            loadRemittanceData();
        }
    } catch (error) {
        alert('Error deleting record');
    }
}

// Calculator for projected INR
const amountInput = document.getElementById('remit-amount-chf');
const rateInput = document.getElementById('remit-rate');
const projectedInput = document.getElementById('remit-projected-inr');

function updateProjectedINR() {
    if (!amountInput || !rateInput || !projectedInput) return;
    const amount = parseFloat(amountInput.value) || 0;
    const rate = parseFloat(rateInput.value) || 0;
    const inr = amount * rate;
    projectedInput.value = '₹ ' + inr.toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

if (amountInput) amountInput.addEventListener('input', updateProjectedINR);
if (rateInput) rateInput.addEventListener('input', updateProjectedINR);

// Form submission
document.getElementById('add-remittance-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData.entries());

    try {
        const response = await fetch('/api/remittance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await response.json();
        if (result.success) {
            e.target.reset();
            document.getElementById('remit-rate').value = "92.50"; // Reset rate to default
            updateProjectedINR();
            loadRemittanceData();
            alert('Transfer recorded successfully!');
        } else {
            alert('Error recording transfer: ' + result.error);
        }
    } catch (error) {
        alert('Error submitting form');
    }
});

// Initialize Remittance Data
loadRemittanceData();

// Close navigation drawer when clicking outside on mobile
document.addEventListener('click', function (event) {
    const drawer = document.getElementById('nav-drawer');
    const mobileBtn = document.getElementById('mobile-menu-btn');
    if (!drawer) return;

    if (window.innerWidth <= 840 &&
        drawer.classList.contains('open') &&
        !drawer.contains(event.target) &&
        (!mobileBtn || !mobileBtn.contains(event.target))) {
        drawer.classList.remove('open');
    }
});

// Shutdown Function
async function shutdownDashboard() {
    if (!confirm('Are you sure you want to stop the dashboard server? You will need to restart it manually.')) return;

    try {
        const response = await fetch('/api/shutdown', { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            alert('Server shutting down. You can close this tab.');
            document.body.innerHTML = '<div style="display:flex;justify-content:center;align-items:center;height:100vh;background:#1a202c;color:white;flex-direction:column;"><h1>Server Stopped</h1><p>The dashboard has been safely shut down.</p></div>';
        }
    } catch (error) {
        console.error('Shutdown error:', error);
        alert('Error shutting down server');
    }
}

// Make functions globally available
window.shutdownDashboard = shutdownDashboard;
window.openExportModal = openExportModal;

// --- DUAL AI: New Update Function ---
function updateInvestmentRecommendations(recommendations, context, data) {
    // We only have one main container now in the AI Analysis section
    const container = document.getElementById('investment-recommendations-container-home');
    const summaryContainer = document.getElementById('ai-summary-container');
    const statusBadge = document.getElementById('ai-status-badge');

    // Reset button state if it was loading
    const refreshBtn = document.getElementById('refresh-ai-btn');
    if (refreshBtn) {
        refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh Analysis';
        refreshBtn.disabled = false;
    }

    // Handle AI Status Badge (Quick check on Gemini/Context)
    if (statusBadge) {
        statusBadge.style.display = 'inline-block';
        if (context && context.is_ai_generated === false) {
            // Offline / Smart Rules Mode
            statusBadge.className = 'badge badge-warning';
            statusBadge.style.background = 'rgba(236, 201, 75, 0.2)';
            statusBadge.style.color = '#ecc94b';
            statusBadge.style.border = '1px solid rgba(236, 201, 75, 0.3)';
            statusBadge.innerHTML = '<i class="fas fa-microchip"></i> Smart Rules (Offline)';
        } else {
            // Online / LLM Mode
            statusBadge.className = 'badge badge-success';
            statusBadge.style.background = 'rgba(72, 187, 120, 0.2)';
            statusBadge.style.color = '#48bb78';
            statusBadge.style.border = '1px solid rgba(72, 187, 120, 0.3)';
            statusBadge.innerHTML = '<i class="fas fa-brain"></i> AI Online';
        }
    }

    // --- DUAL AI VIEW LOGIC ---
    // Check if we received the new "providers" data structure
    if (data && data.providers) {
        // We have multi-provider data (Gemini + Claude)

        // 1. Render Container Layout (2 Columns) - WITH SCROLLING
        container.innerHTML = `
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 20px;">
                <div id="ai-col-gemini" style="min-width: 0; max-height: 80vh; overflow-y: auto; padding-right: 10px; scrollbar-width: thin; scrollbar-color: #4299e1 #2d3748;"></div>
                <div id="ai-col-claude" style="min-width: 0; max-height: 80vh; overflow-y: auto; padding-right: 10px; scrollbar-width: thin; scrollbar-color: #9f7aea #2d3748;"></div>
            </div>
        `;

        // Helper to render a single column
        const renderColumn = (colID, providerName, providerData, themeColor, icon) => {
            const colContainer = document.getElementById(colID);
            if (!providerData) {
                colContainer.innerHTML = `<div style="padding:20px; text-align:center; color:#a0aec0; background: rgba(0,0,0,0.2); border-radius: 8px;">${providerName} Unavailable</div>`;
                return;
            }

            // Handle both structure types (direct or double-nested if any)
            const context = providerData.swiss_context || providerData;
            const recs = providerData.recommendations || [];
            const isProvOffline = providerData.is_fallback || (recs.length === 0 && !context.summary);

            // --- Summary Box ---
            const sumBoxBorder = isProvOffline ? '#ed8936' : themeColor;
            const sumBoxBg = isProvOffline ? 'rgba(237, 137, 54, 0.1)' : 'rgba(45, 55, 72, 0.5)';
            const sumTitle = isProvOffline ? `${providerName} (Offline)` : `${providerName}`;

            let summaryHtml = `
                <div class="ai-insight-box" style="background: ${sumBoxBg}; padding: 15px; border-radius: 8px; border-top: 4px solid ${sumBoxBorder}; margin-bottom: 20px; height: 100%;">
                    <h4 style="margin: 0 0 12px 0; display: flex; align-items: center; justify-content: space-between; color: #e2e8f0; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 8px;">
                         <span style="display: flex; align-items: center;"><i class="fas ${icon}" style="margin-right: 8px; color: ${sumBoxBorder}; font-size: 1.1em;"></i> ${sumTitle}</span>
                    </h4>
                    
                     ${context.strategy_rationale ? `<p style="margin: 0 0 10px 0; font-style: italic; color: #cbd5e0; font-size: 0.9rem; line-height: 1.4;">"${context.strategy_rationale}"</p>` : ''}
                     <p style="margin: 0; color: #e2e8f0; font-size: 0.9rem; line-height: 1.5;">${context.summary || 'No summary available.'}</p>
                     
                     ${context.available_budget ? `
                        <div style="margin-top: 12px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1); font-size: 0.85rem; color: #a0aec0; display: flex; justify-content: space-between;">
                            <span><i class="fas fa-wallet"></i> Budget:</span> 
                            <span style="color:#fff; font-family: monospace;">${context.available_budget}</span>
                        </div>
                     ` : ''}
                </div>
             `;

            // --- Recommendations ---
            let recsHtml = '';
            if (recs.length === 0) {
                recsHtml = `<div style="text-align:center; color:#718096; font-size:0.9rem; padding: 20px;">No recommendations generated.</div>`;
            } else {
                recsHtml = recs.map(rec => {
                    // Mapping logic
                    const title = rec.title || rec.action || 'Opportunity';
                    const description = rec.description || rec.rationale || 'No details.';
                    const priority = rec.priority || 'Medium';
                    const ticker = rec.ticker || rec.symbol || '';
                    const price = rec.current_price || '';
                    const trend = rec.trend_3m || '';

                    // Trend Badge Logic
                    let trendBadge = '';
                    if (trend) {
                        let tColor = '#a0aec0'; let tIcon = 'fa-minus';
                        if (trend.toLowerCase().includes('up') || trend.toLowerCase().includes('bull')) { tColor = '#48bb78'; tIcon = 'fa-arrow-trend-up'; }
                        else if (trend.toLowerCase().includes('down') || trend.toLowerCase().includes('bear')) { tColor = '#f56565'; tIcon = 'fa-arrow-trend-down'; }

                        trendBadge = `<span style="font-size: 0.75rem; color: ${tColor}; margin-left: 8px; background: rgba(0,0,0,0.1); padding: 2px 6px; border-radius: 4px;"><i class="fas ${tIcon}"></i> ${trend}</span>`;
                    }

                    return `
                        <div class="recommendation-card priority-${priority.toLowerCase()}" style="margin-bottom: 15px; border-left: 3px solid ${priority === 'High' ? themeColor : '#718096'}; background: rgba(45, 55, 72, 0.4);">
                            <div class="recommendation-header" style="margin-bottom: 6px;">
                                <div class="recommendation-title" style="font-size: 0.95rem; font-weight: 600;">${title}</div>
                                <div class="recommendation-priority" style="font-size: 0.7rem; background: rgba(0,0,0,0.2); padding: 2px 6px; border-radius: 4px;">${priority}</div>
                            </div>
                            
                            ${ticker ? `
                            <div style="margin-bottom: 8px; font-size: 0.85rem; display: flex; align-items: center;">
                                <span style="background: rgba(255,255,255,0.1); color: #fff; padding: 1px 6px; border-radius: 4px; font-weight: bold;">${ticker}</span>
                                ${price ? `<span style="font-size: 0.8rem; color: #cbd5e0; margin-left: 8px; font-family: monospace;">${price}</span>` : ''}
                                ${trendBadge}
                            </div>` : ''}
                            
                            <div class="recommendation-description" style="font-size: 0.85rem; color: #cbd5e0; margin-bottom: 8px; line-height: 1.4;">${description}</div>
                            
                            ${rec.amount ? `<div style="font-size: 0.8rem; color: ${themeColor}; background: rgba(255,255,255,0.05); padding: 4px 8px; border-radius: 4px; display: inline-block;"><strong>Invest:</strong> CHF ${rec.amount}</div>` : ''}
                        </div>
                    `;
                }).join('');
            }

            // Wrap recommendations in a scrollable container if needed, or just list them
            colContainer.innerHTML = summaryHtml + `<div style="margin-top: 15px;">${recsHtml}</div>`;
        };

        // Hide Main Global Summary (since we now have 2 specific ones)
        if (summaryContainer) summaryContainer.style.display = 'none';

        // Render Columns
        // Gemini (Blue Theme)
        renderColumn('ai-col-gemini', 'Gemini 2.5', data.providers.gemini || {}, '#4299e1', 'fa-google');

        // Claude (Purple Theme)
        renderColumn('ai-col-claude', 'Claude', data.providers.claude || {}, '#9f7aea', 'fa-brain');

        return; // Stop here, separate view handled
    }

    // --- LEGACY LOGIC (Fallback) ---
    // Use the renamed Legacy function
    if (typeof updateInvestmentRecommendationsLegacy === 'function') {
        updateInvestmentRecommendationsLegacy(recommendations, context);
    }
}

// --- Settings Logic ---
window.openSettings = function () {
    // Check if modal already exists
    if (document.getElementById('settings-modal')) return;

    const modalHtml = `
        <div id="settings-modal" class="modal" style="display: block;">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Settings</h3>
                    <button class="modal-close" onclick="document.getElementById('settings-modal').remove()">&times;</button>
                </div>
                <div class="modal-body">
                    <p>Configuration options coming soon.</p>
                    <div class="form-group">
                        <label class="checkbox-label">
                            <input type="checkbox" checked disabled>
                            Enable Dark Mode (System Default)
                        </label>
                    </div>
                     <div class="form-group">
                        <label class="checkbox-label">
                            <input type="checkbox" checked>
                            Show AI Recommendations
                        </label>
                    </div>
                </div>
                 <div style="text-align: right;">
                    <button class="md-btn md-btn-text" onclick="document.getElementById('settings-modal').remove()">Close</button>
                    <button class="md-btn md-btn-filled" onclick="document.getElementById('settings-modal').remove()">Save</button>
                </div>
            </div>
        </div>
    `;
    document.body.insertAdjacentHTML('beforeend', modalHtml);
};

// Theme Toggle Logic
// Theme Toggle Logic
function setupThemeToggle() {
    const btn = document.getElementById('theme-toggle-btn');
    if (!btn) {
        console.error('❌ Theme toggle button not found!');
        return;
    }

    // Remove any inline handlers just in case
    btn.onclick = null;

    btn.addEventListener('click', function (e) {
        e.preventDefault();
        console.log('🌗 Theme toggle clicked');

        // Add press animation
        this.style.transform = 'scale(0.95)';
        setTimeout(() => this.style.transform = '', 100);

        const isDark = document.body.classList.toggle('dark-theme');
        localStorage.setItem('theme', isDark ? 'dark' : 'light');

        const btnIcon = this.querySelector('i');
        if (btnIcon) {
            btnIcon.className = isDark ? 'fas fa-sun' : 'fas fa-moon';
        }
    });

    // Sync initial state
    const savedTheme = localStorage.getItem('theme');
    // Default to dark unless explicitly set to light
    const isDark = savedTheme !== 'light';

    const btnIcon = btn.querySelector('i');
    if (btnIcon) {
        btnIcon.className = isDark ? 'fas fa-sun' : 'fas fa-moon';
    }
}

// Apply saved theme on load and setup listeners
(function () {
    const savedTheme = localStorage.getItem('theme');
    // Default to dark unless explicitly set to light
    const isDark = savedTheme !== 'light';

    if (isDark) {
        document.body.classList.add('dark-theme');
    }

    // Setup listener when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', setupThemeToggle);
    } else {
        setupThemeToggle();
    }
})();

// Expose functions globally
// --- REPLACEMENT FUNCTION FOR M3 DOM COMPATIBILITY ---
// This overrides any previous definition to ensure the new HTML structure is correctly updated.
window.updatePortfolioData = function (data) {
    if (!data || !data.account) return;

    const account = data.account;
    const positions = data.positions || [];

    // Safe helper to update text content of an ID if it exists
    const safeUpdate = (id, value, isCurrency = false, isPercent = false) => {
        const el = document.getElementById(id);
        if (el) {
            let formattedValue = value;
            if (typeof value === 'number') {
                if (isCurrency) formattedValue = 'CHF ' + value.toLocaleString('de-CH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                if (isPercent) formattedValue = value.toFixed(2) + '%';
            }
            el.textContent = formattedValue;

            // Color logic for PnL using CSS variables/classes actually defined in style.css
            if (id.includes('pnl') || id.includes('return') || id.includes('change')) {
                const valNum = parseFloat(value);
                if (!isNaN(valNum)) {
                    el.classList.remove('text-profit', 'text-loss', 'text-success', 'text-danger', 'positive', 'negative');
                    const colorClass = valNum >= 0 ? 'text-profit' : 'text-loss';
                    el.classList.add(colorClass);
                }
            }
        }
    };

    // 1. Update Overview Cards (Total Portfolio / Net Worth = IBKR + Manual Assets)
    const ibkrValue = account.ibkr_total_value !== undefined ? Number(account.ibkr_total_value) : Number(account.total_value || 0);
    const manualValue = data.manual_assets ? Number(data.manual_assets.total_value_chf || 0) : 0;
    const netWorth = ibkrValue + manualValue;

    safeUpdate('total-net-worth', netWorth, true);
    safeUpdate('overview-total-value', netWorth, true);
    safeUpdate('overview-ibkr-value', ibkrValue, true);
    safeUpdate('overview-manual-value', manualValue, true);

    safeUpdate('unrealized-pnl', Number(account.unrealized_pnl || 0), true);
    safeUpdate('total-cash', Number(account.total_cash || 0), true);

    if (account.daily_pnl !== undefined) {
        safeUpdate('daily-pnl', Number(account.daily_pnl), true);
    }

    // 2. Update Performance Summary Section (never count cash as P&L)
    const costBasis = positions.reduce((sum, p) => sum + ((Number(p['Average Cost']) || 0) * (Number(p['Position']) || 0)), 0);
    const positionsMarketValue = positions.reduce((sum, p) => sum + (Number(p['Market Value']) || 0), 0);
    const totalPnl = account.unrealized_pnl !== undefined
        ? Number(account.unrealized_pnl)
        : (positionsMarketValue - costBasis);
    const totalReturnPct = costBasis > 0 ? (totalPnl / costBasis) * 100 : 0;

    safeUpdate('summary-cost-basis', costBasis, true);
    safeUpdate('overview-invested-value', costBasis, true);
    safeUpdate('summary-market-value', positionsMarketValue || ibkrValue, true);
    safeUpdate('summary-pnl', totalPnl, true);
    safeUpdate('summary-return-pct', totalReturnPct, false, true);

    // 3. Update Performance Chart on live updates
    if (typeof updatePerformanceChart === 'function' && netWorth > 0) {
        updatePerformanceChart(netWorth);
    }

    // 4. Update Positions Grid
    const positionsGrid = document.getElementById('positions-grid');
    if (positionsGrid) {
        if (positions.length === 0) {
            positionsGrid.innerHTML = `
                <div class="md-card elevated" style="padding: 32px; text-align: center; color: var(--md-sys-color-outline);">
                    <i class="fas fa-box-open" style="font-size: 24px; margin-bottom: 8px;"></i>
                    <div>No positions found</div>
                </div>`;
        } else {
            const allocDenom = positionsMarketValue > 0 ? positionsMarketValue : ibkrValue;
            positionsGrid.innerHTML = positions.map(p => {
                const pnl = Number(p['Unrealized PnL'] || 0);
                const pnlClass = pnl >= 0 ? 'text-profit' : 'text-loss';
                const pnlIcon = pnl >= 0 ? 'fa-arrow-up' : 'fa-arrow-down';
                const marketVal = Number(p['Market Value'] || 0);
                const allocPct = allocDenom > 0 ? (marketVal / allocDenom) * 100 : 0;
                const sym = String(p.Symbol || '');
                const name = String(p.CorporateName || p.Description || '');
                const ccy = String(p.Currency || 'CHF');

                return `
                <div class="md-card elevated position-card ${pnl >= 0 ? 'positive' : 'negative'}" data-symbol="${escapeHtml(sym)}" style="cursor: pointer;" title="Click to open Position Chat for ${escapeHtml(sym)}">
                    <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 12px;">
                        <div>
                            <div style="font-weight: 700; font-size: 1.1rem; color: var(--md-sys-color-on-surface);">${escapeHtml(sym)}</div>
                            ${(name && name.toUpperCase() !== sym.toUpperCase()) ?
                                `<div style="font-size: 0.82rem; color: var(--md-sys-color-on-surface-variant); opacity: 0.85; margin-top: -1px; margin-bottom: 6px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(name)}">${escapeHtml(name)}</div>` : ''}
                            <div style="font-size: 0.85rem; color: var(--md-sys-color-outline);">${escapeHtml(p.Position)} shares</div>
                        </div>
                        <div class="text-right">
                             <div style="font-weight: 700; font-size: 1.1rem;">${escapeHtml(ccy)} ${marketVal.toLocaleString('de-CH', { minimumFractionDigits: 2 })}</div>
                             <div class="${pnlClass}" style="font-size: 0.85rem; font-weight: 500;">
                                <i class="fas ${pnlIcon}" style="font-size: 0.7rem; margin-right: 4px;"></i>${escapeHtml(ccy)} ${Math.abs(pnl).toLocaleString('de-CH', { minimumFractionDigits: 2 })}
                            </div>
                        </div>
                    </div>
                    
                    <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; font-size: 0.85rem; padding-top: 12px; border-top: 1px solid var(--md-sys-color-outline-variant);">
                         <div>
                            <div style="color: var(--md-sys-color-outline); font-size: 0.75rem;">Avg. Price</div>
                            <div style="font-weight: 500;">${escapeHtml(ccy)} ${Number(p['Average Cost'] || 0).toFixed(2)}</div>
                         </div>
                         <div class="text-center">
                            <div style="color: var(--md-sys-color-outline); font-size: 0.75rem;">Invested</div>
                            <div style="font-weight: 500;">${escapeHtml(ccy)} ${(Number(p['Average Cost'] || 0) * Number(p.Position || 0)).toLocaleString('de-CH', { minimumFractionDigits: 0 })}</div>
                         </div>
                         <div class="text-right">
                            <div style="color: var(--md-sys-color-outline); font-size: 0.75rem;">Current Price</div>
                            <div>${escapeHtml(ccy)} ${Number(p['Market Price'] || 0).toFixed(2)}</div>
                         </div>
                    </div>

                    <div style="margin-top: 12px;">
                        <div style="display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 4px; color: var(--md-sys-color-outline);">
                            <span>Allocation</span>
                            <span>${allocPct.toFixed(1)}%</span>
                        </div>
                         <div class="progress-bar" style="width: 100%; height: 4px; background: var(--md-sys-color-surface-variant);">
                            <div class="progress-fill" style="width: ${Math.min(allocPct, 100)}%; background: var(--md-sys-color-primary); height: 100%; border-radius: 2px;"></div>
                        </div>
                    </div>
                </div>
                `;
            }).join('');

            // Wire click handler on each card to open Position Chat
            positionsGrid.querySelectorAll('.position-card[data-symbol]').forEach(card => {
                card.addEventListener('click', () => {
                    const sym = card.getAttribute('data-symbol');
                    if (typeof showSection === 'function') showSection('position-chat');
                    const sel = document.getElementById('pos-chat-position-selector');
                    if (sel) {
                        sel.value = sym;
                        if (typeof onPositionSelected === 'function') onPositionSelected(sym);
                    }
                });
            });
        }
    }

    // Update Data timestamp
    const timeEl = document.getElementById('last-update-time');
    if (timeEl) timeEl.textContent = 'Last updated: ' + new Date().toLocaleTimeString();
};


// --- AI ANALYTICS FUNCTIONS ---
function setupAiAnalysis() {
    console.log('🤖 Setting up AI Analysis Components...');

    // 1. Setup Refresh Button
    const refreshBtn = document.getElementById('refresh-ai-btn');
    if (refreshBtn) {
        // Remove old listeners to be safe by cloning
        const newBtn = refreshBtn.cloneNode(true);
        refreshBtn.parentNode.replaceChild(newBtn, refreshBtn);

        newBtn.addEventListener('click', function (e) {
            e.preventDefault();
            console.log('🤖 Refresh button clicked');

            if (!socket || !socket.connected) {
                alert('Please connect to the server first!');
                return;
            }

            // Update UI to loading
            const statusBadge = document.getElementById('ai-status-badge');
            if (statusBadge) {
                statusBadge.style.display = 'inline-flex';
                statusBadge.className = 'md-chip';
                statusBadge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
                statusBadge.style.color = 'var(--md-sys-color-on-secondary-container)';
                statusBadge.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
            }

            // Clear previous results and show loading state
            const container = document.getElementById('investment-recommendations-container-home');
            if (container) {
                container.innerHTML = `
                    <div style="text-align: center; padding: 40px; color: var(--md-sys-color-outline);">
                         <i class="fas fa-brain fa-spin" style="font-size: 48px; margin-bottom: 20px; color: var(--md-sys-color-primary);"></i>
                         <p>Consulting Swiss Banking Intelligence...</p>
                    </div>
                `;
            }

            const summaryContainer = document.getElementById('ai-summary-container');
            if (summaryContainer) summaryContainer.innerHTML = '';

            // Emit Request
            const modelSelector = document.getElementById('ai-model-selector');
            const selectedModel = modelSelector ? modelSelector.value : 'gemini-4-helium';

            console.log(`🤖 Emitting request_investment_recommendations (Model: ${selectedModel})`);
            socket.emit('request_investment_recommendations', { claude_model: selectedModel });
        });
    } else {
        console.warn('⚠️ Refresh AI button not found');
    }

    // 2. Setup Socket Listener
    if (socket) {
        socket.off('investment_recommendations'); // Remove duplicates
        socket.on('investment_recommendations', function (data) {
            console.log('🤖 Received AI Recommendations:', data);
            renderAiResults(data);
        });
    }
}

function renderAiResults(data) {
    if (!data) return;

    // Update Status Badge to Online
    const statusBadge = document.getElementById('ai-status-badge');
    const isAi = data.is_ai_generated !== false && (data.swiss_context ? data.swiss_context.is_ai_generated !== false : true);

    if (statusBadge) {
        statusBadge.style.display = 'inline-flex';

        if (isAi) {
            statusBadge.style.backgroundColor = 'var(--md-sys-color-tertiary-container)';
            statusBadge.style.color = 'var(--md-sys-color-on-tertiary-container)';
            statusBadge.innerHTML = '<i class="fas fa-check-circle"></i> Insight Ready';
        } else {
            // Fallback / Offline Mode
            statusBadge.style.backgroundColor = 'var(--md-sys-color-error-container)';
            statusBadge.style.color = 'var(--md-sys-color-on-error-container)';
            statusBadge.innerHTML = '<i class="fas fa-robot"></i> Smart Fallback';
            statusBadge.title = "AI unavailable. Using rule-based swiss logic.";
        }
    }

    // Render Summary
    const summaryContainer = document.getElementById('ai-summary-container');
    const swiss = data.swiss_context || {};
    const health = data.portfolio_health || {};
    const failureReason = swiss.failure_reason;
    const modelUsed = swiss.ai_model_used;

    if (summaryContainer) {
        let warningHtml = '';
        if (failureReason) {
            warningHtml = `
                <div style="background-color: var(--md-sys-color-error-container); color: var(--md-sys-color-on-error-container); padding: 12px; border-radius: 8px; margin-bottom: 16px; display: flex; align-items: center; gap: 12px;">
                    <i class="fas fa-exclamation-triangle"></i>
                    <div>
                        <div style="font-weight: 700; font-size: 0.9rem;">AI Model Issue</div>
                        <div style="font-size: 0.85rem;">${escapeHtml(failureReason)}.</div>
                        ${modelUsed ? `<div style="font-size: 0.8rem; margin-top: 4px; opacity: 0.9;">Model: ${escapeHtml(modelUsed)}</div>` : ''}
                    </div>
                </div>
            `;
        }

        summaryContainer.innerHTML = `
            ${warningHtml}
            <div style="padding: 16px; background-color: var(--md-sys-color-surface-variant); border-radius: 12px; margin-bottom: 20px;">
                <div style="display: flex; gap: 16px; align-items: center; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 120px;">
                        <div style="font-size: 0.8rem; color: var(--md-sys-color-on-surface-variant); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px;">Market Sentiment</div>
                        <div style="font-weight: 700; color: var(--md-sys-color-on-surface-variant); font-size: 1.1rem;">${escapeHtml(swiss.market_sentiment || 'Neutral')}</div>
                        ${!failureReason && modelUsed ? `<div style="font-size: 0.7rem; color: var(--md-sys-color-outline); margin-top: 4px;">${escapeHtml(modelUsed)}</div>` : ''}
                    </div>
                    <div style="width: 1px; height: 40px; background-color: var(--md-sys-color-outline-variant);" class="desktop-only"></div>
                    <div style="flex: 1; min-width: 120px;">
                            <div style="font-size: 0.8rem; color: var(--md-sys-color-on-surface-variant); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px;">Health Score</div>
                        <div style="font-weight: 700; color: ${Number(health.overall_score || 0) > 70 ? '#198754' : '#fd7e14'}; font-size: 1.1rem;">${escapeHtml(health.overall_score || 0)}/100</div>
                    </div>
                        <div style="width: 1px; height: 40px; background-color: var(--md-sys-color-outline-variant);" class="desktop-only"></div>
                    <div style="flex: 2; min-width: 200px;">
                        <div style="font-size: 0.9rem; color: var(--md-sys-color-on-surface-variant);">
                            ${escapeHtml(swiss.summary || 'Analysis complete.')}
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    const recsContainer = document.getElementById('investment-recommendations-container-home');
    if (recsContainer && data.recommendations) {
        if (data.recommendations.length === 0) {
            recsContainer.innerHTML = '<div style="text-align: center; color: var(--md-sys-color-outline); padding: 20px;">No specific recommendations at this time.</div>';
        } else {
            recsContainer.innerHTML = data.recommendations.map(rec => `
                <div class="md-card elevated" style="margin-bottom: 12px; border-left: 4px solid var(--md-sys-color-primary);">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;">
                        <div style="font-weight: 700; font-size: 1.1rem;">${rec.symbol || rec.title}</div>
                        <span class="md-chip" style="font-size: 0.75rem; background-color: var(--md-sys-color-primary-container); color: var(--md-sys-color-on-primary-container);">${rec.action || 'Hold'}</span>
                    </div>
                    <div style="color: var(--md-sys-color-on-surface-variant); font-size: 0.9rem; margin-bottom: 12px;">
                        ${rec.rationale || rec.description}
                    </div>
                    <div style="display: flex; gap: 12px; font-size: 0.8rem; color: var(--md-sys-color-outline); flex-wrap: wrap;">
                        <span><i class="fas fa-tags"></i> ${rec.priority || 'Medium'}</span>
                        <span><i class="fas fa-clock"></i> ${rec.time_horizon || 'Long Term'}</span>
                        ${rec.current_price ? `<span><i class="fas fa-tag"></i> ${rec.current_price}</span>` : ''}
                    </div>
                </div>
            `).join('');
        }
    }
}

// --- PORTFOLIO EVALUATION FUNCTIONS ---
function setupPortfolioEvaluation() {
    console.log('🤖 Setting up Portfolio Evaluation Components...');

    const refreshBtn = document.getElementById('refresh-eval-btn');
    if (refreshBtn) {
        // Clone to remove old listeners
        const newBtn = refreshBtn.cloneNode(true);
        refreshBtn.parentNode.replaceChild(newBtn, refreshBtn);

        newBtn.addEventListener('click', function (e) {
            e.preventDefault();
            console.log('🤖 Evaluate button clicked');

            if (!socket || !socket.connected) {
                alert('Please connect to the server first!');
                return;
            }

            // Update UI to loading state
            const statusBadge = document.getElementById('eval-status-badge');
            if (statusBadge) {
                statusBadge.style.display = 'inline-flex';
                statusBadge.className = 'md-chip';
                statusBadge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
                statusBadge.style.color = 'var(--md-sys-color-on-secondary-container)';
                statusBadge.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
            }

            // Clear previous results and show loading
            const banner = document.getElementById('eval-score-banner');
            if (banner) banner.style.display = 'none';

            const container = document.getElementById('eval-report-content');
            if (container) {
                container.innerHTML = `
                    <div style="text-align: center; padding: 40px; color: var(--md-sys-color-outline);">
                         <i class="fas fa-file-invoice-dollar fa-spin" style="font-size: 48px; margin-bottom: 20px; color: var(--md-sys-color-tertiary);"></i>
                         <p>Generating deep portfolio evaluation. This may take up to 30 seconds...</p>
                    </div>
                `;
            }

            // Emit Request
            const modelSelector = document.getElementById('eval-ai-model-selector');
            const selectedModel = modelSelector ? modelSelector.value : 'gemini-4-helium';

            console.log(`🤖 Emitting request_portfolio_evaluation (Model: ${selectedModel})`);
            socket.emit('request_portfolio_evaluation', { claude_model: selectedModel });
        });
    }

    // Setup Socket Listeners
    if (socket) {
        socket.off('portfolio_evaluation');
        socket.on('portfolio_evaluation', function (data) {
            console.log('🤖 Received Portfolio Evaluation:', data);
            renderPortfolioEvaluation(data);
            
            // Show the interactive chat section if generation succeeded
            const chatSection = document.getElementById('eval-chat-section');
            if (chatSection && !data.error && data.is_ai_generated) {
                chatSection.style.display = 'block';
                document.getElementById('eval-chat-messages').innerHTML = ''; // reset chat UI
                window.evaluationChatHistory = []; // reset memory
            }
        });
        
        socket.off('evaluation_chat_response');
        socket.on('evaluation_chat_response', function(data) {
            console.log('💬 Received Chat Response:', data);
            const messagesContainer = document.getElementById('eval-chat-messages');
            const sendBtn = document.getElementById('eval-chat-send-btn');
            
            // Remove loading indicator if present
            const loadingMsg = document.getElementById('chat-loading-msg');
            if (loadingMsg) loadingMsg.remove();
            
            if (sendBtn) {
                sendBtn.disabled = false;
                sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i> Send';
            }
            
            if (data.error) {
                messagesContainer.innerHTML += `
                    <div style="background: var(--md-sys-color-error-container); color: var(--md-sys-color-on-error-container); padding: 12px; border-radius: 8px; font-size: 0.9rem;">
                        <i class="fas fa-exclamation-triangle"></i> AI Error: ${escapeHtml(data.error)}
                    </div>
                `;
                return;
            }
            
            if (data.response) {
                // Add Assistant Message (sanitized markdown)
                const msgHtml = `
                    <div style="display: flex; gap: 12px; align-items: flex-start;">
                        <div style="background: var(--md-sys-color-tertiary-container); color: var(--md-sys-color-on-tertiary-container); width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                            <i class="fas fa-robot" style="font-size: 0.8rem;"></i>
                        </div>
                        <div class="eval-markdown-body" style="background: var(--md-sys-color-surface); padding: 12px 16px; border-radius: 4px 12px 12px 12px; flex: 1; border: 1px solid var(--md-sys-color-outline-variant); font-size: 0.95rem; line-height: 1.5; color: var(--md-sys-color-on-surface);">
                            ${safeMarkdown(data.response)}
                        </div>
                    </div>
                `;
                messagesContainer.innerHTML += msgHtml;
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
                
                // Save to local memory history
                if (!window.evaluationChatHistory) window.evaluationChatHistory = [];
                window.evaluationChatHistory.push({ role: 'assistant', content: data.response });
            }
        });
    }
}

// Global Chat Function for onclick
window.evaluationChatHistory = [];
window.sendEvaluationChat = function() {
    const inputEl = document.getElementById('eval-chat-input');
    const sendBtn = document.getElementById('eval-chat-send-btn');
    const messagesContainer = document.getElementById('eval-chat-messages');
    
    if (!inputEl || !inputEl.value.trim() || !socket || !socket.connected) return;
    
    const message = inputEl.value.trim();
    inputEl.value = ''; // clear input
    
    // Disable send temporarily
    if (sendBtn) {
        sendBtn.disabled = true;
        sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    }
    
    // Add User Message to UI instantly
    messagesContainer.innerHTML += `
        <div style="display: flex; gap: 12px; align-items: flex-start; flex-direction: row-reverse;">
            <div style="background: var(--md-sys-color-primary-container); color: var(--md-sys-color-on-primary-container); width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                <i class="fas fa-user" style="font-size: 0.8rem;"></i>
            </div>
            <div style="background: var(--md-sys-color-primary); color: var(--md-sys-color-on-primary); padding: 10px 16px; border-radius: 12px 4px 12px 12px; max-width: 80%; font-size: 0.95rem; word-break: break-word;">
                ${escapeHtml(message)}
            </div>
        </div>
    `;
    
    // Show Loading
    messagesContainer.innerHTML += `
        <div id="chat-loading-msg" style="display: flex; gap: 12px; align-items: center; margin-top: 8px;">
            <div style="background: var(--md-sys-color-tertiary-container); color: var(--md-sys-color-on-tertiary-container); width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                <i class="fas fa-robot" style="font-size: 0.6rem;"></i>
            </div>
            <div style="color: var(--md-sys-color-outline); font-size: 0.85rem; font-style: italic;">
                Thinking... <i class="fas fa-spinner fa-spin" style="margin-left: 4px;"></i>
            </div>
        </div>
    `;
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    if (!window.evaluationChatHistory) window.evaluationChatHistory = [];
    
    // Emit
    const modelSelector = document.getElementById('eval-ai-model-selector');
    const selectedModel = modelSelector ? modelSelector.value : 'gemini-4-helium';
    
    socket.emit('request_evaluation_chat', {
        message: message,
        history: window.evaluationChatHistory,
        claude_model: selectedModel
    });
    
    // Save to local memory history (optimistic)
    window.evaluationChatHistory.push({ role: 'user', content: message });
}

function renderPortfolioEvaluation(data) {
    if (!data) return;

    // Store evaluation data globally for PDF export
    if (!data.error && data.evaluation) {
        window.lastEvaluationData = data;
    }

    // Update Status Badge
    const statusBadge = document.getElementById('eval-status-badge');
    const isAi = data.is_ai_generated;

    if (statusBadge) {
        statusBadge.style.display = 'inline-flex';

        if (isAi && !data.error) {
            statusBadge.style.backgroundColor = 'var(--md-sys-color-tertiary-container)';
            statusBadge.style.color = 'var(--md-sys-color-on-tertiary-container)';
            statusBadge.innerHTML = '<i class="fas fa-check-circle"></i> Insight Ready';
        } else {
            statusBadge.style.backgroundColor = 'var(--md-sys-color-error-container)';
            statusBadge.style.color = 'var(--md-sys-color-on-error-container)';
            statusBadge.innerHTML = '<i class="fas fa-exclamation-circle"></i> Error';
        }
    }

    const container = document.getElementById('eval-report-content');
    const banner = document.getElementById('eval-score-banner');

    if (data.error || !data.evaluation) {
        if (banner) banner.style.display = 'none';
        const chatSectionErr = document.getElementById('eval-chat-section');
        if (chatSectionErr) chatSectionErr.style.display = 'none';
        if (container) {
            container.innerHTML = `
                <div style="background-color: var(--md-sys-color-error-container); color: var(--md-sys-color-on-error-container); padding: 16px; border-radius: 8px;">
                    <div style="font-weight: 700; margin-bottom: 8px;"><i class="fas fa-exclamation-triangle"></i> Generation Failed</div>
                    <div>${escapeHtml(data.error || 'Unknown error occurred while generating the report.')}</div>
                </div>
            `;
        }
        return;
    }

    const evalData = data.evaluation;

    // Render Banner
    if (banner) {
        banner.style.display = 'block';
        
        const scoreEl = document.getElementById('eval-overall-score');
        if (scoreEl) {
            const score = Number(evalData.overall_health_score || 0);
            let color = 'var(--md-sys-color-on-surface)';
            if (score >= 80) color = '#198754';
            else if (score >= 60) color = '#fd7e14';
            else color = '#dc3545';
            
            scoreEl.innerHTML = `<span style="color: ${color};">${escapeHtml(score)}</span><span style="font-size: 24px; color: var(--md-sys-color-outline); font-weight: 400;">/100</span>`;
        }

        const summaryEl = document.getElementById('eval-executive-summary');
        if (summaryEl) {
            summaryEl.textContent = `"${evalData.executive_summary || ''}"`;
        }
    }

    // Render Markdown Content
    if (container) {
        let contentHtml = '';
        
        // Metadata Bar
        contentHtml += `
            <div style="display: flex; gap: 16px; font-size: 0.85rem; color: var(--md-sys-color-outline); margin-bottom: 24px; border-bottom: 1px solid var(--md-sys-color-outline-variant); padding-bottom: 12px; align-items: center; flex-wrap: wrap;">
                <span><i class="fas fa-calendar-alt"></i> Evaluated: ${escapeHtml(evalData.evaluation_date)}</span>
                <span><i class="fas fa-tachometer-alt"></i> Stated Risk: ${escapeHtml(evalData.risk_profile)}</span>
                <span><i class="fas fa-microchip"></i> Model: ${escapeHtml(data.ai_model_used || 'Unknown')}</span>
                <span style="margin-left: auto;">
                    <button id="export-eval-pdf-btn" onclick="window.exportEvaluationPDF()" class="md-btn md-btn-tonal" style="font-size: 0.8rem; padding: 6px 14px; border-radius: 8px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; border: none; background: var(--md-sys-color-tertiary-container); color: var(--md-sys-color-on-tertiary-container);">
                        <i class="fas fa-file-pdf"></i> Export to PDF
                    </button>
                </span>
            </div>
        `;

        // Strengths & Weaknesses Quick Look
        if ((evalData.strengths && evalData.strengths.length) || (evalData.areas_for_improvement && evalData.areas_for_improvement.length)) {
            contentHtml += `
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin-bottom: 32px;">
            `;
            
            if (evalData.strengths && evalData.strengths.length) {
                contentHtml += `
                    <div style="background-color: rgba(25, 135, 84, 0.1); border-left: 4px solid #198754; padding: 16px; border-radius: 0 8px 8px 0;">
                        <h4 style="margin-top: 0; color: #198754; margin-bottom: 12px;"><i class="fas fa-shield-check"></i> Strengths</h4>
                        <ul style="margin:0; padding-left: 20px; font-size: 0.9rem;">
                            ${evalData.strengths.map(s => `<li style="margin-bottom: 4px;">${escapeHtml(s)}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }
            
            if (evalData.areas_for_improvement && evalData.areas_for_improvement.length) {
                contentHtml += `
                    <div style="background-color: rgba(220, 53, 69, 0.1); border-left: 4px solid #dc3545; padding: 16px; border-radius: 0 8px 8px 0;">
                        <h4 style="margin-top: 0; color: #dc3545; margin-bottom: 12px;"><i class="fas fa-clipboard-list"></i> Areas for Improvement</h4>
                        <ul style="margin:0; padding-left: 20px; font-size: 0.9rem;">
                            ${evalData.areas_for_improvement.map(s => `<li style="margin-bottom: 4px;">${escapeHtml(s)}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }
            contentHtml += `</div>`;
        }

        // Render the detailed markdown analysis safely
        if (evalData.detailed_analysis) {
            contentHtml += `
                <div class="eval-markdown-body" style="color: var(--md-sys-color-on-surface);">
                    ${safeMarkdown(evalData.detailed_analysis)}
                </div>
            `;
        } else {
            contentHtml += `<div style="white-space: pre-wrap;">No detailed analysis provided.</div>`;
        }
        
        // Strategic Outlook conclusion
        if (evalData.strategic_outlook) {
             contentHtml += `
                <div style="margin-top: 40px; padding: 24px; background-color: var(--md-sys-color-surface-container); border-radius: 12px; border-top: 2px solid var(--md-sys-color-tertiary);">
                    <h4 style="margin-top: 0; color: var(--md-sys-color-tertiary);"><i class="fas fa-binoculars"></i> Strategic Outlook</h4>
                    <div style="font-size: 0.95rem; line-height: 1.6;">${escapeHtml(evalData.strategic_outlook)}</div>
                </div>
             `;
        }

        container.innerHTML = contentHtml;
    }
    
    // Only show follow-up chat when evaluation succeeded via AI
    const chatSection = document.getElementById('eval-chat-section');
    if (chatSection) {
        chatSection.style.display = (!data.error && data.is_ai_generated) ? 'block' : 'none';
    }
}

// --- EVALUATION PDF EXPORT ---
window.exportEvaluationPDF = async function () {
    if (!window.lastEvaluationData) {
        alert('No evaluation data available. Please generate an evaluation first.');
        return;
    }

    const btn = document.getElementById('export-eval-pdf-btn');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating PDF...';
    }

    try {
        const response = await fetch('/api/export/evaluation-pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ evaluation_data: window.lastEvaluationData })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.error || `Server error (${response.status})`);
        }

        // Trigger browser download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;

        // Extract filename from Content-Disposition header or use default
        const disposition = response.headers.get('Content-Disposition');
        let filename = 'Portfolio_Evaluation.pdf';
        if (disposition && disposition.includes('filename=')) {
            const match = disposition.match(/filename=([^;]+)/);
            if (match) filename = match[1].replace(/"/g, '').trim();
        }

        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        console.log('📄 Evaluation PDF exported successfully');
    } catch (err) {
        console.error('❌ PDF export error:', err);
        alert('Failed to export PDF: ' + err.message);
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-file-pdf"></i> Export to PDF';
        }
    }
};

// --- CONNECTION STATUS OVERRIDE ---
window.updateConnectionStatus = function (status) {
    const connected = Boolean(status && status.connected);

    // Target the new Top App Bar status chip
    const statusChip = document.getElementById('connection-status');
    const connectBtn = document.getElementById('connect-btn');

    if (connected) {
        const isSim = Boolean(status && status.simulation);
        const portLabel = status && status.port ? ` (Port ${escapeHtml(status.port)})` : '';
        if (statusChip) {
            if (isSim) {
                // Make fallback simulation mode unmistakable (warning yellow)
                statusChip.style.backgroundColor = '#fff3cd';
                statusChip.style.color = '#856404';
                statusChip.innerHTML = `<i class="fas fa-triangle-exclamation"></i> <span style="font-weight: 600;">Simulation${portLabel}</span>`;
            } else {
                // Real IBKR connection (Green)
                statusChip.style.backgroundColor = 'var(--md-sys-color-primary-container)';
                statusChip.style.color = 'var(--md-sys-color-on-primary-container)';
                statusChip.innerHTML = `<i class="fas fa-wifi"></i> <span style="font-weight: 500;">Connected${portLabel}</span>`;
            }
        }

        if (connectBtn) {
            // Update button visual state to Disconnect
            connectBtn.className = 'md-btn md-btn-tonal';
            connectBtn.innerHTML = '<i class="fas fa-plug-circle-xmark"></i> <span>Disconnect</span>';
            connectBtn.onclick = window.disconnectIBKR; // Explicitly bind disconnect
            connectBtn.disabled = false;
        }

    } else {
        // Disconnected State (Red)
        if (statusChip) {
            statusChip.style.backgroundColor = 'var(--md-sys-color-error-container)';
            statusChip.style.color = 'var(--md-sys-color-on-error-container)';
            statusChip.innerHTML = '<i class="fas fa-wifi-slash"></i> <span style="font-weight: 500;">Disconnected</span>';
        }

        if (connectBtn) {
            // Update button visual state to Connect
            connectBtn.className = 'md-btn md-btn-tonal';
            connectBtn.innerHTML = '<i class="fas fa-plug"></i> <span>Connect to IBKR</span>';
            connectBtn.onclick = window.connectIBKR; // Explicitly bind connect
            connectBtn.disabled = false;
        }
    }
};



// ==========================================


// Initialize News Features
document.addEventListener('DOMContentLoaded', function () {
    // 1. Bind Refresh Button
    const refreshBtn = document.getElementById('refresh-news-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', function () {
            // Add spin animation
            const icon = this.querySelector('i');
            if (icon) icon.classList.add('fa-spin');

            // Request update
            if (socket) {
                console.log('📰 Requesting news update...');
                socket.emit('request_news_update');
            } else {
                console.error('❌ Socket not initialized for news request');
            }

            // Remove spin after delay
            setTimeout(() => {
                if (icon) icon.classList.remove('fa-spin');
            }, 1000);
        });
    }

    // 2. Initial News Fetch (Delay slightly to ensure socket is ready)
    setTimeout(() => {
        if (socket && socket.connected) {
            socket.emit('request_news_update');
        } else if (socket) {
            // If socket exists but not connected, wait for connect event
            socket.on('connect', () => {
                socket.emit('request_news_update');
            });
        }
    }, 1500);
});


// ==========================================
// ===== POSITION CHAT =====
// ==========================================

// State
window.positionChatHistory = [];
window.positionChatCurrentSymbol = null;
window.positionChatCurrentPositionData = null;
window.positionChatTickerDetails = null;  // Enriched IBKR ticker data
window.allPortfolioPositions = []; // Cache from portfolio_update

// Keep positions cache up to date whenever portfolio data arrives
(function() {
    const _origUpdate = window.updatePortfolioData;
    window.updatePortfolioData = function(data) {
        if (_origUpdate) _origUpdate(data);
        if (data && data.positions) {
            window.allPortfolioPositions = data.positions;
            refreshPositionChatSelector();
        }
    };
})();

function refreshPositionChatSelector() {
    const selector = document.getElementById('pos-chat-position-selector');
    if (!selector) return;

    const positions = window.allPortfolioPositions || [];
    // Only real securities (exclude cash lines)
    const securities = positions.filter(p => {
        const sym = (p.Symbol || p.symbol || '').toUpperCase();
        return sym && !['CHF', 'USD', 'EUR', 'GBP', 'CASH'].includes(sym) && !sym.includes('CASH');
    });

    // Preserve current selection
    const currentVal = selector.value;

    selector.innerHTML = '<option value="">Select a position...</option>';
    securities.forEach(p => {
        const sym = p.Symbol || p.symbol || '';
        const desc = p.Description || p.CorporateName || sym;
        const opt = document.createElement('option');
        opt.value = sym;
        opt.textContent = `${sym} — ${desc}`;
        if (sym === currentVal) opt.selected = true;
        selector.appendChild(opt);
    });
}

function onPositionSelected(symbol) {
    const emptyState = document.getElementById('pos-chat-empty-state');
    const infoPanel = document.getElementById('pos-chat-info-panel');
    const chatArea = document.getElementById('pos-chat-area');
    const messagesEl = document.getElementById('pos-chat-messages');

    if (!symbol) {
        if (emptyState) emptyState.style.display = 'block';
        if (infoPanel) infoPanel.style.display = 'none';
        if (chatArea) chatArea.style.display = 'none';
        window.positionChatCurrentSymbol = null;
        window.positionChatCurrentPositionData = null;
        window.positionChatTickerDetails = null;
        return;
    }

    // Find position in cache
    const positions = window.allPortfolioPositions || [];
    const pos = positions.find(p => (p.Symbol || p.symbol || '') === symbol);

    if (!pos) {
        console.warn('[Position Chat] Position not found in cache:', symbol);
        return;
    }

    // Store state
    window.positionChatCurrentSymbol = symbol;
    window.positionChatTickerDetails = null;  // Reset until fetched

    // Reset chat
    window.positionChatHistory = [];
    if (messagesEl) messagesEl.innerHTML = '';
    const suggestions = document.getElementById('pos-chat-suggestions');
    if (suggestions) suggestions.style.display = 'flex';

    // Show UI
    if (emptyState) emptyState.style.display = 'none';
    if (infoPanel) infoPanel.style.display = 'block';
    if (chatArea) chatArea.style.display = 'block';

    // --- Populate basic info panel from cached portfolio data ---
    const qty = pos.Position || 0;
    const price = pos['Market Price'] || 0;
    const marketVal = pos['Market Value'] || 0;
    const avgCost = pos['Average Cost'] || 0;
    const pnl = pos['Unrealized PnL'] || 0;
    const description = pos.CorporateName || pos.Description || symbol;

    // Calculate portfolio weight
    const totalInvested = (window.allPortfolioPositions || [])
        .filter(p2 => {
            const s = (p2.Symbol || p2.symbol || '').toUpperCase();
            return s && !['CHF', 'USD', 'EUR', 'GBP', 'CASH'].includes(s) && !s.includes('CASH');
        })
        .reduce((sum, p2) => sum + (p2['Market Value'] || 0), 0);
    const weight = totalInvested > 0 ? (marketVal / totalInvested * 100) : 0;

    // Calculate P&L pct
    const costTotal = qty * avgCost;
    const pnlPct = costTotal > 0 ? (pnl / costTotal * 100) : 0;

    // Inject into panel
    document.getElementById('pos-chat-ticker-badge').textContent = symbol;
    document.getElementById('pos-chat-full-name').textContent = description;
    document.getElementById('pos-chat-value').textContent = `CHF ${marketVal.toLocaleString('de-CH', { minimumFractionDigits: 2 })}`;
    document.getElementById('pos-chat-cost').textContent = `CHF ${avgCost.toLocaleString('de-CH', { minimumFractionDigits: 2 })}`;
    document.getElementById('pos-chat-qty').textContent = qty;
    document.getElementById('pos-chat-weight').textContent = `${weight.toFixed(1)}%`;

    const pnlEl = document.getElementById('pos-chat-pnl');
    const pnlSign = pnl >= 0 ? '+' : '';
    pnlEl.textContent = `CHF ${pnlSign}${pnl.toLocaleString('de-CH', { minimumFractionDigits: 2 })} (${pnlSign}${pnlPct.toFixed(2)}%)`;
    pnlEl.style.color = pnl >= 0 ? 'var(--md-sys-color-primary)' : 'var(--md-sys-color-error)';

    // Store extra computed data for context
    window.positionChatCurrentPositionData = { ...pos, pnl_pct: pnlPct };

    // Update status badge
    const badge = document.getElementById('pos-chat-status-badge');
    if (badge) {
        badge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
        badge.style.color = 'var(--md-sys-color-on-secondary-container)';
        badge.innerHTML = `<i class="fas fa-spinner fa-spin" style="font-size: 8px;"></i> Fetching IBKR data...`;
    }

    // --- Show IBKR data loading shimmer ---
    let ibkrPanel = document.getElementById('pos-chat-ibkr-panel');
    if (!ibkrPanel) {
        ibkrPanel = document.createElement('div');
        ibkrPanel.id = 'pos-chat-ibkr-panel';
        infoPanel.appendChild(ibkrPanel);
    }
    ibkrPanel.innerHTML = `
        <div style="margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--md-sys-color-outline-variant);">
            <div style="display: flex; align-items: center; gap: 8px; color: var(--md-sys-color-outline); font-size: 0.8rem;">
                <i class="fas fa-spinner fa-spin"></i>
                Fetching live IBKR data for ${symbol}...
            </div>
        </div>
    `;

    // --- Async fetch IBKR ticker details ---
    const currency = (pos.Currency || 'CHF').toUpperCase();
    
    // Heuristic for exchange selection
    let exchange = 'SMART'; // Default to SMART for broader search
    if (currency === 'CHF') {
        exchange = 'EBS'; // SIX Swiss Exchange
    } else if (currency === 'GBP') {
        exchange = 'LSE';
    } else if (currency === 'HKD') {
        exchange = 'SEHK';
    }
    
    // Special case for common Swiss stocks (SIX Swiss Exchange)
    const swissTokens = ['ROG', 'ROP', 'NESN', 'NOVN', 'UBSG', 'ZURN', 'ABBN', 'GIVN', 'SRENH', 'SCMN', 'GEBN', 'SIKA', 'HOLN', 'LONN', 'KNIN', 'SLHN', 'PGHN', 'LOGN', 'SOON', 'VIFN'];
    if (swissTokens.includes(symbol.toUpperCase())) {
        exchange = 'EBS';
    }

    fetch(`/api/position-details/${encodeURIComponent(symbol)}?exchange=${exchange}&currency=${currency}`)
        .then(r => r.json())
        .then(data => {
            if (window.positionChatCurrentSymbol !== symbol) return; // user switched away

            window.positionChatTickerDetails = data.success ? data : null;
            renderIBKRDetailsPanel(data, symbol, ibkrPanel);

            if (badge) {
                badge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
                badge.style.color = 'var(--md-sys-color-on-secondary-container)';
                badge.innerHTML = `<i class="fas fa-circle" style="font-size: 8px;"></i> ${symbol} — Live data loaded`;
            }
        })
        .catch(err => {
            console.warn(`[Position Chat] Could not fetch IBKR details for ${symbol}:`, err);
            if (ibkrPanel) ibkrPanel.innerHTML = `
                <div style="margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--md-sys-color-outline-variant); color: var(--md-sys-color-error); font-size: 0.8rem;">
                    <i class="fas fa-exclamation-triangle"></i> <strong>Error:</strong> ${err.message || 'Signal lost'}. <br>
                    <span style="font-size: 0.7rem; opacity: 0.8;">Check IBKR connection or symbol subscription.</span>
                </div>
            `;
            if (badge) {
                badge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
                badge.style.color = 'var(--md-sys-color-on-secondary-container)';
                badge.innerHTML = `<i class="fas fa-circle" style="font-size: 8px;"></i> ${symbol} selected`;
            }
        });
}

function renderIBKRDetailsPanel(data, symbol, container) {
    if (!container) return;
    console.log(`[Position Chat] Rendering details for ${symbol}:`, data);

    try {
        const c = data.contract || {};
        const md = data.market_data || {};
        const news = data.news || [];
        const fundamentals = data.fundamentals || {};
        const hasError = !data.success || data.error;

        const fmt = (v, d = 2) => (v !== null && v !== undefined) ? Number(v).toLocaleString('de-CH', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—';

        let html = `<div style="margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--md-sys-color-outline-variant);">`;

        // Company Summary Card (Prioritized)
        const summary = fundamentals.summary;
        if (summary) {
            html += `
                <div style="background: var(--md-sys-color-surface-container-low); border-radius: 12px; padding: 16px; margin-bottom: 20px; border: 1px solid var(--md-sys-color-outline-variant); box-shadow: 0 2px 4px rgba(0,0,0,0.05); position: relative;">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px;">
                        <div style="overflow: hidden; flex: 1; padding-right: 8px;">
                            <h3 style="margin: 0; font-size: 1.05rem; color: var(--md-sys-color-on-surface); font-weight: 600; white-space: nowrap; text-overflow: ellipsis; overflow: hidden;" title="${escapeHtml(c.longName || c.description || symbol)}">${escapeHtml(c.longName || c.description || symbol)}</h3>
                            <div style="font-size: 0.75rem; color: var(--md-sys-color-primary); font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.8;">Company Overview</div>
                        </div>
                        <i class="fas fa-circle-info" style="color: var(--md-sys-color-primary); font-size: 1.1rem; opacity: 0.7;"></i>
                    </div>
                    <div style="font-size: 0.88rem; line-height: 1.55; color: var(--md-sys-color-on-surface-variant); display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; text-overflow: ellipsis; transition: all 0.3s ease;" id="pos-chat-fundamentals-text">
                        ${escapeHtml(summary)}
                    </div>
                    <button id="pos-chat-fundamentals-more" onclick="const t = document.getElementById('pos-chat-fundamentals-text'); if(t.style.webkitLineClamp==='4' || !t.style.display){ t.style.webkitLineClamp='unset'; t.style.display='block'; this.innerText = 'Show Less'; } else { t.style.webkitLineClamp='4'; t.style.display='-webkit-box'; this.innerText = 'Show More'; }" style="background: none; border: none; color: var(--md-sys-color-primary); font-size: 0.78rem; font-weight: 600; padding: 4px 0; cursor: pointer; margin-top: 6px; display: block; border-bottom: 1px dashed transparent;">Show More</button>
                </div>
            `;
        }

        if (hasError) {
            html += `<div style="color: var(--md-sys-color-outline); font-size: 0.8rem;"><i class="fas fa-info-circle"></i> IBKR live data unavailable (${escapeHtml(data.error || 'check connection')}).</div>`;
        } else {
            // Contract info row
            const contractParts = [];
            if (c.conId) contractParts.push(`<span title="Contract ID"><i class="fas fa-fingerprint" style="opacity:0.6;"></i> ${escapeHtml(c.conId)}</span>`);
            if (c.primaryExch || c.exchange) contractParts.push(`<span><i class="fas fa-building-columns" style="opacity:0.6;"></i> ${escapeHtml(c.primaryExch || c.exchange)}</span>`);
            if (c.isin) contractParts.push(`<span title="ISIN"><i class="fas fa-barcode" style="opacity:0.6;"></i> ${escapeHtml(c.isin)}</span>`);
            if (c.industry) contractParts.push(`<span><i class="fas fa-industry" style="opacity:0.6;"></i> ${escapeHtml(c.industry)}${c.subcategory ? ' › ' + escapeHtml(c.subcategory) : ''}</span>`);
            if (contractParts.length > 0) {
                html += `<div style="display: flex; gap: 16px; flex-wrap: wrap; font-size: 0.78rem; color: var(--md-sys-color-on-surface-variant); margin-bottom: 14px;">${contractParts.join('')}</div>`;
            }

            // Market snapshot grid
            const mdItems = [];
            if (md.bid !== null && md.bid !== undefined) mdItems.push(['Bid', fmt(md.bid)]);
            if (md.ask !== null && md.ask !== undefined) mdItems.push(['Ask', fmt(md.ask)]);
            if (md.open !== null && md.open !== undefined) mdItems.push(['Day Open', fmt(md.open)]);
            if (md.high !== null && md.high !== undefined && md.low !== null && md.low !== undefined) mdItems.push(['Day H/L', `${fmt(md.high)} / ${fmt(md.low)}`]);
            if (md.close !== null && md.close !== undefined) mdItems.push(['Prev Close', fmt(md.close)]);
            if (md.volume !== null && md.volume !== undefined) mdItems.push(['Volume', Number(md.volume).toLocaleString('de-CH', { maximumFractionDigits: 0 })]);
            if (md.week52High !== null && md.week52High !== undefined) mdItems.push(['52W High', fmt(md.week52High)]);
            if (md.week52Low !== null && md.week52Low !== undefined) mdItems.push(['52W Low', fmt(md.week52Low)]);

            if (mdItems.length > 0) {
                html += `<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 8px; margin-bottom: 14px;">`;
                for (const [label, value] of mdItems) {
                    html += `
                        <div style="background: var(--md-sys-color-surface-container-lowest); border-radius: 8px; padding: 8px 10px; border: 1px solid var(--md-sys-color-outline-variant);">
                            <div style="font-size: 10px; color: var(--md-sys-color-outline); text-transform: uppercase; letter-spacing: 0.5px;">${label}</div>
                            <div style="font-size: 0.9rem; font-weight: 600; margin-top: 2px; font-variant-numeric: tabular-nums;">${value}</div>
                        </div>`;
                }
                html += `</div>`;
            }

            // Recent news
            if (news.length > 0) {
                html += `<div style="font-size: 0.78rem; font-weight: 600; color: var(--md-sys-color-outline); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;"><i class="fas fa-newspaper"></i> Recent IBKR News</div>`;
                html += `<div style="display: flex; flex-direction: column; gap: 4px;">`;
                for (const n of news.slice(0, 5)) {
                    html += `
                        <div style="font-size: 0.82rem; padding: 6px 10px; background: var(--md-sys-color-surface-container-lowest); border-radius: 6px; border-left: 3px solid var(--md-sys-color-secondary-container);">
                            <span style="color: var(--md-sys-color-outline); font-size: 0.72rem;">${escapeHtml(n.published || '')} · ${escapeHtml(n.source || '')}</span><br>
                            ${escapeHtml(n.title || '')}
                        </div>`;
                }
                html += `</div>`;
            } else {
                html += `<div style="font-size: 0.78rem; color: var(--md-sys-color-outline);"><i class="fas fa-newspaper"></i> No recent IBKR news available for this symbol.</div>`;
            }
        }

        html += `</div>`;
        container.innerHTML = html;
    } catch (err) {
        console.error(`[Position Chat] Error rendering IBKR details context:`, err);
        container.innerHTML = `<div style="margin-top: 16px; padding: 12px; border: 1px solid var(--md-sys-color-error); border-radius: 8px; color: var(--md-sys-color-error); font-size: 0.8rem;">
            <i class="fas fa-bug"></i> UI Render Error. Detail check failed but chat may still work.
        </div>`;
    }
}

window.sendPositionChatSuggestion = function(text) {
    const inputEl = document.getElementById('pos-chat-input');
    if (!inputEl) return;
    inputEl.value = text;
    sendPositionChat();
};

window.sendPositionChat = function() {
    const inputEl = document.getElementById('pos-chat-input');
    const sendBtn = document.getElementById('pos-chat-send-btn');
    const messagesContainer = document.getElementById('pos-chat-messages');

    if (!inputEl || !inputEl.value.trim()) return;
    if (!window.positionChatCurrentSymbol) {
        alert('Please select a position first.');
        return;
    }
    if (!socket || !socket.connected) {
        alert('Not connected to server. Please connect first.');
        return;
    }

    const message = inputEl.value.trim();
    inputEl.value = '';

    // Disable send temporarily
    if (sendBtn) {
        sendBtn.disabled = true;
        sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    }

    // Update status badge
    const badge = document.getElementById('pos-chat-status-badge');
    if (badge) {
        badge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
        badge.style.color = 'var(--md-sys-color-on-secondary-container)';
        badge.innerHTML = '<i class="fas fa-spinner fa-spin" style="font-size: 8px;"></i> Thinking...';
    }

    // Hide suggestion chips after first message
    const suggestions = document.getElementById('pos-chat-suggestions');
    if (suggestions) suggestions.style.display = 'none';

    // Render user bubble
    messagesContainer.innerHTML += `
        <div style="display: flex; gap: 12px; align-items: flex-start; flex-direction: row-reverse;">
            <div style="background: var(--md-sys-color-secondary-container); color: var(--md-sys-color-on-secondary-container); width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                <i class="fas fa-user" style="font-size: 0.8rem;"></i>
            </div>
            <div style="background: var(--md-sys-color-secondary); color: var(--md-sys-color-on-secondary); padding: 10px 16px; border-radius: 12px 4px 12px 12px; max-width: 80%; font-size: 0.95rem; word-break: break-word;">
                ${escapeHtml(message)}
            </div>
        </div>
    `;

    // Render loading bubble
    messagesContainer.innerHTML += `
        <div id="pos-chat-loading-msg" style="display: flex; gap: 12px; align-items: center; margin-top: 8px;">
            <div style="background: var(--md-sys-color-secondary-container); color: var(--md-sys-color-on-secondary-container); width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                <i class="fas fa-robot" style="font-size: 0.6rem;"></i>
            </div>
            <div style="color: var(--md-sys-color-outline); font-size: 0.85rem; font-style: italic;">
                Analysing <strong>${escapeHtml(window.positionChatCurrentSymbol)}</strong>... <i class="fas fa-spinner fa-spin" style="margin-left: 4px;"></i>
            </div>
        </div>
    `;
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    if (!window.positionChatHistory) window.positionChatHistory = [];

    // Emit
    const modelSelector = document.getElementById('pos-chat-model-selector');
    const selectedModel = modelSelector ? modelSelector.value : 'gemini-4-helium';

    socket.emit('request_position_chat', {
        message: message,
        history: window.positionChatHistory,
        symbol: window.positionChatCurrentSymbol,
        position_data: window.positionChatCurrentPositionData || {},
        claude_model: selectedModel,
        ticker_details: window.positionChatTickerDetails || null
    });

    // Optimistic history
    window.positionChatHistory.push({ role: 'user', content: message });
};

// Setup listener — called from DOMContentLoaded
function setupPositionChat() {
    console.log('[Position Chat] Setting up socket listener...');

    if (!socket) return;

    socket.off('position_chat_response');
    socket.on('position_chat_response', function(data) {
        console.log('[Position Chat] Response received:', data);

        const messagesContainer = document.getElementById('pos-chat-messages');
        const sendBtn = document.getElementById('pos-chat-send-btn');
        const badge = document.getElementById('pos-chat-status-badge');

        // Remove loading indicator
        const loadingMsg = document.getElementById('pos-chat-loading-msg');
        if (loadingMsg) loadingMsg.remove();

        // Re-enable send
        if (sendBtn) {
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i> Send';
        }

        // Update badge
        if (badge) {
            badge.style.backgroundColor = 'var(--md-sys-color-secondary-container)';
            badge.style.color = 'var(--md-sys-color-on-secondary-container)';
            badge.innerHTML = `<i class="fas fa-circle" style="font-size: 8px;"></i> ${window.positionChatCurrentSymbol || 'Ready'}`;
        }

        if (!messagesContainer) return;

        if (data.error) {
            messagesContainer.innerHTML += `
                <div style="background: var(--md-sys-color-error-container); color: var(--md-sys-color-on-error-container); padding: 12px; border-radius: 8px; font-size: 0.9rem;">
                    <i class="fas fa-exclamation-triangle"></i> Error: ${escapeHtml(data.error)}
                </div>
            `;
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
            return;
        }

        if (data.response) {
            const msgHtml = `
                <div style="display: flex; gap: 12px; align-items: flex-start;">
                    <div style="background: var(--md-sys-color-secondary-container); color: var(--md-sys-color-on-secondary-container); width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                        <i class="fas fa-robot" style="font-size: 0.8rem;"></i>
                    </div>
                    <div class="eval-markdown-body" style="background: var(--md-sys-color-surface); padding: 12px 16px; border-radius: 4px 12px 12px 12px; flex: 1; border: 1px solid var(--md-sys-color-outline-variant); font-size: 0.95rem; line-height: 1.5; color: var(--md-sys-color-on-surface);">
                        ${safeMarkdown(data.response)}
                    </div>
                </div>
            `;
            messagesContainer.innerHTML += msgHtml;
            messagesContainer.scrollTop = messagesContainer.scrollHeight;

            // Save to history
            if (!window.positionChatHistory) window.positionChatHistory = [];
            window.positionChatHistory.push({ role: 'assistant', content: data.response });
        }
    });
}

// (setupPositionChat is registered in the main DOMContentLoaded handler above)

// ===== WEALTH OS: PLANNING, GOALS, LOOK-THROUGH, ALERTS, SCENARIOS & FLEX TAX =====
function _renderBarRows(obj, containerEl, color = 'var(--md-sys-color-primary)') {
    if (!containerEl) return;
    const entries = Object.entries(obj || {});
    if (entries.length === 0) {
        containerEl.innerHTML = '<div style="font-size: 0.85rem; color: var(--md-sys-color-outline);">No data yet. Add assets or connect IBKR.</div>';
        return;
    }
    containerEl.innerHTML = entries.map(([label, pct]) => `
        <div style="margin-bottom: 8px;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 2px;">
                <span>${escapeHtml(label)}</span>
                <span style="font-weight: 600;">${Number(pct).toFixed(1)}%</span>
            </div>
            <div style="width: 100%; height: 6px; background: var(--md-sys-color-surface-variant); border-radius: 3px; overflow: hidden;">
                <div style="width: ${Math.min(100, Math.max(0, Number(pct)))}%; height: 100%; background: ${color};"></div>
            </div>
        </div>
    `).join('');
}

window.loadWealthPlanning = async function () {
    try {
        const [ovResp, profResp] = await Promise.all([
            fetch('/api/wealth/overview'),
            fetch('/api/wealth/profile')
        ]);
        const ovData = await ovResp.json();
        const profData = await profResp.json();
        if (!ovData.success) return;

        const w = ovData.data;
        const t = w.totals || {};
        const p3a = w.pillar_3a || {};
        const comm = w.commission_efficiency || {};

        const setEl = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
        const fmtChf = v => 'CHF ' + Number(v || 0).toLocaleString('de-CH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

        setEl('ww-total-nw', fmtChf(t.total_net_worth_chf));
        setEl('ww-investable', fmtChf(t.investable_wealth_chf));
        setEl('ww-ringfenced', fmtChf(t.ring_fenced_chf));
        setEl('ww-comm-drag', `${Number(comm.single_ticket_fee_pct || 0).toFixed(2)}%`);
        setEl('ww-p3a-ytd', `${fmtChf(p3a.total_contributed_chf)} / ${Number(p3a.annual_limit_chf || 7258).toLocaleString('de-CH')}`);

        // Pillar 3a detail panel
        const p3aEl = document.getElementById('ww-p3a-panel');
        if (p3aEl) {
            const provRows = Object.entries(p3a.by_provider || {})
                .map(([k, v]) => `<div style="display:flex;justify-content:space-between;font-size:0.85rem;"><span>${escapeHtml(k)}</span><span>${fmtChf(v)}</span></div>`)
                .join('');
            const statusBadge = p3a.is_maxed
                ? '<span style="color:#198754;font-weight:700;">MAXED</span>'
                : `<span style="color:#fd7e14;font-weight:700;">CHF ${Number(p3a.remaining_room_chf || 0).toFixed(0)} remaining</span>`;
            p3aEl.innerHTML = `
                <div style="display:flex;justify-content:space-between;font-size:0.88rem;margin-bottom:6px;">
                    <span>${escapeHtml(p3a.year)} Progress (${Number(p3a.pct_filled || 0).toFixed(1)}%)</span>
                    ${statusBadge}
                </div>
                <div style="width:100%;height:8px;background:var(--md-sys-color-surface-variant);border-radius:4px;overflow:hidden;margin-bottom:8px;">
                    <div style="width:${Math.min(100, Number(p3a.pct_filled || 0))}%;height:100%;background:${p3a.is_maxed ? '#198754' : 'var(--md-sys-color-primary)'};"></div>
                </div>
                ${provRows}
                <div style="font-size:0.78rem;color:var(--md-sys-color-on-surface-variant);margin-top:6px;">
                    Est. ZH tax savings: ${fmtChf(p3a.estimated_tax_savings_chf)}
                </div>
            `;
        }

        _renderBarRows(w.currency_exposure_pct, document.getElementById('ww-currency-panel'), 'var(--md-sys-color-primary)');
        _renderBarRows(w.asset_class_exposure_pct, document.getElementById('ww-assetclass-panel'), 'var(--md-sys-color-tertiary)');

        // Look-through company concentration table
        const compEl = document.getElementById('ww-company-panel');
        if (compEl) {
            const rows = w.lookthrough_companies || [];
            if (rows.length === 0) {
                compEl.innerHTML = '<div style="font-size:0.85rem;color:var(--md-sys-color-outline);padding:8px;">Connect IBKR to compute look-through company overlap.</div>';
            } else {
                compEl.innerHTML = `
                    <table style="width:100%;border-collapse:collapse;font-size:0.88rem;">
                        <thead>
                            <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);text-align:left;">
                                <th style="padding:8px;">Company</th>
                                <th style="padding:8px;">Direct (CHF)</th>
                                <th style="padding:8px;">Direct %</th>
                                <th style="padding:8px;">Look-Through (CHF)</th>
                                <th style="padding:8px;">Effective %</th>
                                <th style="padding:8px;">Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${rows.map(r => `
                                <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);">
                                    <td style="padding:8px;font-weight:500;">${escapeHtml(r.company)}</td>
                                    <td style="padding:8px;">${Number(r.direct_chf).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</td>
                                    <td style="padding:8px;">${Number(r.direct_pct_ibkr).toFixed(1)}%</td>
                                    <td style="padding:8px;">${Number(r.lookthrough_chf).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</td>
                                    <td style="padding:8px;font-weight:700;color:${r.exceeds_cap ? '#dc3545' : 'inherit'};">${Number(r.lookthrough_pct_ibkr).toFixed(1)}%</td>
                                    <td style="padding:8px;">${r.exceeds_cap ? '<span style="color:#dc3545;font-weight:600;">Over 15% Cap</span>' : '<span style="color:#198754;">OK</span>'}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                `;
            }
        }

        // Milestones grid
        const msEl = document.getElementById('ww-milestones-grid');
        if (msEl) {
            const ms = w.milestones || {};
            const ef = ms.emergency_fund || {};
            const edu = ms.son_education || {};
            const ulip = ms.ulip_maturity || {};
            const ret = ms.retirement || {};
            msEl.innerHTML = `
                <div class="md-card filled">
                    <div style="font-size:0.8rem;opacity:0.8;">${escapeHtml(ef.title || 'Emergency Fund')}</div>
                    <div style="font-size:1.2rem;font-weight:700;margin:4px 0;">${fmtChf(ef.current_chf)} / ${fmtChf(ef.target_chf)}</div>
                    <div style="font-size:0.78rem;">${ef.is_ring_fenced_tracked ? `${Number(ef.pct || 0).toFixed(1)}% ring-fenced` : 'Tag your emergency savings asset to track'}</div>
                </div>
                <div class="md-card filled">
                    <div style="font-size:0.8rem;opacity:0.8;">${escapeHtml(edu.title || "Son's Education")} (${escapeHtml(edu.target_year || 2041)})</div>
                    <div style="font-size:1.2rem;font-weight:700;margin:4px 0;">${fmtChf(edu.current_chf)} / ${fmtChf(edu.target_chf)}</div>
                    <div style="font-size:0.78rem;">${Number(edu.pct || 0).toFixed(1)}% funded</div>
                </div>
                <div class="md-card filled">
                    <div style="font-size:0.8rem;opacity:0.8;">${escapeHtml(ulip.title || 'Kotak ULIP Maturity')}</div>
                    <div style="font-size:1.2rem;font-weight:700;margin:4px 0;">~${fmtChf(ulip.tracked_value_chf || ulip.expected_value_chf_est)}</div>
                    <div style="font-size:0.78rem;">Matures ${escapeHtml(ulip.maturity_date || '2029-12-01')} (${escapeHtml(ulip.months_remaining ?? '?')} mo left)</div>
                </div>
                <div class="md-card filled">
                    <div style="font-size:0.8rem;opacity:0.8;">${escapeHtml(ret.title || 'Retirement')} (${escapeHtml(ret.target_year || 2055)})</div>
                    <div style="font-size:1.2rem;font-weight:700;margin:4px 0;">${fmtChf(ret.current_chf)} / ${fmtChf(ret.target_chf)}</div>
                    <div style="font-size:0.78rem;">${Number(ret.pct || 0).toFixed(1)}% (IBKR + Pillar 3a)</div>
                </div>
            `;
        }

        // Populate profile form
        if (profData && profData.success && profData.profile) {
            const p = profData.profile;
            const setVal = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.value = v; };
            setVal('wp-age', p.personal?.age ?? 36);
            setVal('wp-ibkr-monthly', p.cashflow?.ibkr_monthly_contribution_chf ?? 500);
            setVal('wp-flat-fee', p.execution_rules?.ibkr_flat_commission_chf ?? 5);
            setVal('wp-ef-target', p.milestones?.emergency_fund?.target_chf ?? 30000);
            setVal('wp-ret-location', p.personal?.retirement_location ?? 'open_ch_or_india');
        }
    } catch (err) {
        console.error('Error loading Wealth & Goals:', err);
    }
};

window.recordPillar3aContribution = async function (e) {
    e.preventDefault();
    const provider = document.getElementById('p3a-provider').value;
    const amount = parseFloat(document.getElementById('p3a-amount').value);
    const mode = document.getElementById('p3a-mode').value;
    if (isNaN(amount) || amount < 0) return;
    try {
        const resp = await fetch('/api/wealth/pillar3a', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ provider, amount_chf: amount, mode })
        });
        const data = await resp.json();
        if (data.success) {
            document.getElementById('p3a-amount').value = '';
            loadWealthPlanning();
        } else {
            alert('Error updating Pillar 3a: ' + (data.error || 'Unknown error'));
        }
    } catch (err) {
        alert('Error updating Pillar 3a: ' + err.message);
    }
};

window.saveWealthProfile = async function (e) {
    e.preventDefault();
    const patch = {
        personal: {
            age: parseInt(document.getElementById('wp-age').value, 10) || 36,
            retirement_location: document.getElementById('wp-ret-location').value
        },
        cashflow: {
            ibkr_monthly_contribution_chf: parseFloat(document.getElementById('wp-ibkr-monthly').value) || 0
        },
        execution_rules: {
            ibkr_flat_commission_chf: parseFloat(document.getElementById('wp-flat-fee').value) || 0
        },
        milestones: {
            emergency_fund: {
                target_chf: parseFloat(document.getElementById('wp-ef-target').value) || 30000
            }
        }
    };
    try {
        const resp = await fetch('/api/wealth/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(patch)
        });
        const data = await resp.json();
        if (data.success) {
            alert('Wealth profile saved!');
            loadWealthPlanning();
        } else {
            alert('Error saving profile: ' + (data.error || 'Unknown error'));
        }
    } catch (err) {
        alert('Error saving profile: ' + err.message);
    }
};

window.loadRiskAndScenarios = async function () {
    const container = document.getElementById('rs-alerts-container');
    if (container) container.innerHTML = '<div style="font-size:0.85rem;color:var(--md-sys-color-outline);">Loading alerts...</div>';
    try {
        const resp = await fetch('/api/alerts');
        const data = await resp.json();
        const alerts = data.alerts || [];
        if (!container) return;
        if (alerts.length === 0) {
            container.innerHTML = '<div style="font-size:0.9rem;color:var(--md-sys-color-on-surface-variant);">No active alerts (connect IBKR for live portfolio alerts).</div>';
            return;
        }
        container.innerHTML = alerts.map(a => {
            const border = a.priority === 'high' ? '#dc3545' : (a.priority === 'medium' ? '#fd7e14' : '#198754');
            return `
                <div style="border-left: 4px solid ${border}; padding: 10px 14px; margin-bottom: 8px; background: var(--md-sys-color-surface-container-low); border-radius: 0 8px 8px 0;">
                    <div style="display:flex;justify-content:space-between;font-weight:600;font-size:0.92rem;">
                        <span>${escapeHtml(a.title)}</span>
                        <span style="text-transform:uppercase;font-size:0.72rem;color:${border};">${escapeHtml(a.priority)}</span>
                    </div>
                    <div style="font-size:0.84rem;color:var(--md-sys-color-on-surface-variant);margin-top:2px;">${escapeHtml(a.message)}</div>
                    ${a.action_required ? `<div style="font-size:0.8rem;margin-top:4px;">Action: ${escapeHtml(a.action_required)}</div>` : ''}
                </div>
            `;
        }).join('');
    } catch (err) {
        if (container) container.innerHTML = `<div style="color:#dc3545;">Error loading alerts: ${escapeHtml(err.message)}</div>`;
    }
};

window.runStressTests = async function () {
    const out = document.getElementById('rs-stress-results');
    const scenarios = Array.from(document.querySelectorAll('.stress-chk:checked')).map(c => c.value);
    if (!out) return;
    out.innerHTML = 'Running stress tests...';
    try {
        const resp = await fetch('/api/scenario/stress-test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ scenarios, include_manual: true })
        });
        const data = await resp.json();
        const results = data.stress_test?.scenarios || {};
        const rows = Object.values(results);
        if (rows.length === 0) {
            out.innerHTML = `<div style="color:var(--md-sys-color-outline);">${escapeHtml(data.stress_test?.error || 'No scenario results available (connect IBKR or add manual assets).')}</div>`;
            return;
        }
        out.innerHTML = `
            <table style="width:100%;border-collapse:collapse;font-size:0.88rem;">
                <thead>
                    <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);text-align:left;">
                        <th style="padding:8px;">Scenario</th>
                        <th style="padding:8px;">Stressed Value (CHF)</th>
                        <th style="padding:8px;">Impact (CHF)</th>
                        <th style="padding:8px;">Impact (%)</th>
                        <th style="padding:8px;">Resilience</th>
                    </tr>
                </thead>
                <tbody>
                    ${rows.map(r => `
                        <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);">
                            <td style="padding:8px;font-weight:500;">${escapeHtml(r.name)}</td>
                            <td style="padding:8px;">${Number(r.stressed_value).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</td>
                            <td style="padding:8px;color:${r.drawdown_chf < 0 ? '#dc3545' : '#198754'};font-weight:600;">${Number(r.drawdown_chf).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</td>
                            <td style="padding:8px;color:${r.drawdown_pct < 0 ? '#dc3545' : '#198754'};">${Number(r.drawdown_pct).toFixed(2)}%</td>
                            <td style="padding:8px;">${escapeHtml(r.resilience_rating)} (${Number(r.resilience_score).toFixed(0)})</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (err) {
        out.innerHTML = `<div style="color:#dc3545;">Error: ${escapeHtml(err.message)}</div>`;
    }
};

window.runRebalanceSimulation = async function () {
    const out = document.getElementById('rs-rebalance-results');
    const raw = document.getElementById('rs-rebalance-input')?.value || '{}';
    if (!out) return;
    let target;
    try {
        target = JSON.parse(raw);
    } catch (_) {
        out.innerHTML = '<div style="color:#dc3545;">Invalid JSON target allocation.</div>';
        return;
    }
    try {
        const resp = await fetch('/api/scenario/rebalance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_allocation: target })
        });
        const data = await resp.json();
        const plan = data.rebalancing_plan || {};
        if (plan.error) {
            out.innerHTML = `<div style="color:#dc3545;">${escapeHtml(plan.error)}</div>`;
            return;
        }
        const orders = plan.orders || [];
        if (orders.length === 0) {
            out.innerHTML = '<div style="color:#198754;">Portfolio is already aligned within tolerance.</div>';
            return;
        }
        out.innerHTML = `
            <table style="width:100%;border-collapse:collapse;font-size:0.88rem;">
                <thead>
                    <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);text-align:left;">
                        <th style="padding:8px;">Symbol</th>
                        <th style="padding:8px;">Action</th>
                        <th style="padding:8px;">Amount (CHF)</th>
                        <th style="padding:8px;">Current %</th>
                        <th style="padding:8px;">Target %</th>
                        <th style="padding:8px;">CHF 5 Fee Drag</th>
                    </tr>
                </thead>
                <tbody>
                    ${orders.map(o => {
                        const feePct = o.trade_amount_chf > 0 ? (5.0 / o.trade_amount_chf) * 100 : 0;
                        return `
                            <tr style="border-bottom:1px solid var(--md-sys-color-outline-variant);">
                                <td style="padding:8px;font-weight:600;">${escapeHtml(o.symbol)}</td>
                                <td style="padding:8px;color:${o.action === 'BUY' ? '#198754' : '#dc3545'};font-weight:600;">${escapeHtml(o.action)}</td>
                                <td style="padding:8px;">${Number(o.trade_amount_chf).toLocaleString('de-CH', { maximumFractionDigits: 0 })}</td>
                                <td style="padding:8px;">${Number(o.current_pct).toFixed(1)}%</td>
                                <td style="padding:8px;">${Number(o.target_pct).toFixed(1)}%</td>
                                <td style="padding:8px;color:${feePct > 0.5 ? '#fd7e14' : '#198754'};">${feePct.toFixed(2)}%</td>
                            </tr>
                        `;
                    }).join('')}
                </tbody>
            </table>
        `;
    } catch (err) {
        out.innerHTML = `<div style="color:#dc3545;">Error: ${escapeHtml(err.message)}</div>`;
    }
};

window.uploadFlexTaxXml = async function () {
    const fileInput = document.getElementById('flex-tax-xml-file');
    const statusEl = document.getElementById('flex-tax-upload-status');
    if (!fileInput || !fileInput.files || !fileInput.files[0]) {
        if (statusEl) statusEl.textContent = 'Please select an IBKR Flex Query XML file first.';
        return;
    }
    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    if (statusEl) statusEl.textContent = 'Uploading & parsing...';
    try {
        const resp = await fetch('/api/export/tax-flex-import', { method: 'POST', body: fd });
        const data = await resp.json();
        if (data.success && statusEl) {
            const imp = data.imported;
            const divCount = Object.keys(imp.dividends_chf_by_symbol || {}).length;
            const isinCount = Object.keys(imp.isin_by_symbol || {}).length;
            statusEl.style.color = '#198754';
            statusEl.textContent = `Imported ${imp.tax_year}: ${isinCount} ISINs, ${divCount} dividend symbols.`;
        } else if (statusEl) {
            statusEl.style.color = '#dc3545';
            statusEl.textContent = data.error || 'Import failed.';
        }
    } catch (err) {
        if (statusEl) {
            statusEl.style.color = '#dc3545';
            statusEl.textContent = err.message;
        }
    }
};
