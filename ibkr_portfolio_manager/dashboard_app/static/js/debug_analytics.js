
/**
 * TEST ONLY - Forces connection status to TRUE and renders mock data
 */
window.forceAnalyticsDebug = function () {
    console.log("🧨 FORCE DEBUG: Setting connection to TRUE");
    window.ibkrConnected = true;
    window.isConnected = true;

    // Update UI headers
    document.getElementById('connection-status').className = 'status-indicator status-connected';
    document.getElementById('connection-status').innerHTML = '<i class="fas fa-circle"></i><span>Force Connected</span>';

    const tableBody = document.getElementById('analytics-table-body-v2');
    const countDisplay = document.getElementById('analytics-count');

    // Mock Payload
    const mockPositions = [
        {
            "Symbol": "ABBN", "Description": "ABB LTD-REG", "Position": 500, "Market Price": 42.50,
            "Market Value": 21250.0, "Unrealized PnL": 1250.0, "Average Cost": 40.00,
            "today_change_pct": 1.25, "today_change_value": 250,
            "sparkline": [40, 40.5, 41, 41.2, 40.8, 41.5, 42.0, 42.2, 41.8, 42.5]
        },
        {
            "Symbol": "NESN", "Description": "NESTLE SA-REG", "Position": 200, "Market Price": 98.40,
            "Market Value": 19680.0, "Unrealized PnL": -320.0, "Average Cost": 100.00,
            "today_change_pct": -0.5, "today_change_value": -100,
            "sparkline": [102, 101, 100, 99.5, 99.0, 98.8, 98.4]
        }
    ];

    console.log("🧨 FORCE DEBUG: Calling renderAnalyticsTableV2 with mocked data");
    renderAnalyticsTableV2(mockPositions);

    console.log("🧨 FORCE DEBUG: Calling updatePositions with mocked data");
    updatePositions(mockPositions);

    alert("Forced Analytics Render! Check the table.");
};
