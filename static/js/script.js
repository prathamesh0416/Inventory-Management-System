/**
 * IMS Pro Client Logic
 */

document.addEventListener('DOMContentLoaded', function() {
    // Mobile Sidebar Drawer Controls
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarClose = document.getElementById('sidebarClose');
    const sidebarOverlay = document.getElementById('sidebarOverlay');

    function toggleSidebar() {
        sidebar.classList.toggle('active');
        sidebarOverlay.classList.toggle('active');
        document.body.classList.toggle('overflow-hidden'); // Disable scroll when open
    }

    function closeSidebar() {
        sidebar.classList.remove('active');
        sidebarOverlay.classList.remove('active');
        document.body.classList.remove('overflow-hidden');
    }

    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', toggleSidebar);
    }

    if (sidebarClose) {
        sidebarClose.addEventListener('click', closeSidebar);
    }

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeSidebar);
    }

    // Auto-dismiss Alerts after 5 seconds
    const flashAlerts = document.querySelectorAll('.flash-messages-container .alert');
    flashAlerts.forEach(function(alert) {
        setTimeout(function() {
            // Check if bootstrap BS Alert instance exists, or use fade effect
            const bsAlert = bootstrap.Alert.getInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            } else {
                // Fallback fade out
                alert.style.transition = 'opacity 0.5s ease';
                alert.style.opacity = '0';
                setTimeout(() => alert.remove(), 500);
            }
        }, 5000);
    });

    console.log('IMS Pro Client Services Initialized.');
});
