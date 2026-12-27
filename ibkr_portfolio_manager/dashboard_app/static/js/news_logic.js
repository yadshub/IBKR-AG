
// ==========================================
// MARKET NEWS LOGIC
// ==========================================

// Function to render news items
window.updateNews = function (newsItems) {
    console.log('📰 Received news update:', newsItems ? newsItems.length : 0, 'items');
    const container = document.getElementById('news-container');
    if (!container) return;

    if (!newsItems || newsItems.length === 0) {
        container.innerHTML = `
            <div class="text-center" style="padding: 20px; color: var(--md-sys-color-outline);">
                <i class="fas fa-newspaper" style="font-size: 24px; margin-bottom: 8px;"></i>
                <div>No news available</div>
            </div>`;
        return;
    }

    container.innerHTML = newsItems.map(item => `
        <div style="padding: 12px; border-bottom: 1px solid var(--md-sys-color-outline-variant); last-child: border-bottom: none;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="font-size: 11px; color: var(--md-sys-color-primary); font-weight: 500;">
                    ${item.source || 'Market News'}
                </span>
                <span style="font-size: 11px; color: var(--md-sys-color-outline);">
                    ${item.published || ''}
                </span>
            </div>
            <a href="${item.link}" target="_blank" style="text-decoration: none; color: inherit;">
                <div style="font-weight: 500; margin-bottom: 4px; font-size: 14px; color: var(--md-sys-color-on-surface);">
                    ${item.title}
                </div>
            </a>
            <div style="font-size: 12px; color: var(--md-sys-color-on-surface-variant); line-height: 1.4;">
                ${item.summary}
            </div>
        </div>
    `).join('');
};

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
