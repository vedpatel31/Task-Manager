document.addEventListener('DOMContentLoaded', () => {
    // Theme Management (Light/Dark Mode)
    initTheme();

    // Sidebar Toggle for Mobile
    initSidebar();

    // Setup Notifications Polling
    initNotifications();

    // Autocomplete Search features if present
    initSearchAutocomplete();
});

/* ==========================================================================
   Theme Management (Light/Dark Mode)
   ========================================================================== */
function initTheme() {
    const themeToggleBtn = document.getElementById('themeToggleBtn');
    if (!themeToggleBtn) return;

    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);

    themeToggleBtn.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        updateThemeIcon(newTheme);
    });
}

function updateThemeIcon(theme) {
    const themeIcon = document.querySelector('#themeToggleBtn i');
    if (!themeIcon) return;
    if (theme === 'dark') {
        themeIcon.className = 'fas fa-sun';
    } else {
        themeIcon.className = 'fas fa-moon';
    }
}

/* ==========================================================================
   Sidebar Toggle for Mobile
   ========================================================================== */
function initSidebar() {
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.sidebar');
    if (!sidebarToggle || !sidebar) return;

    sidebarToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        sidebar.classList.toggle('show');
    });

    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', (e) => {
        if (window.innerWidth < 992 && sidebar.classList.contains('show')) {
            if (!sidebar.contains(e.target) && e.target !== sidebarToggle) {
                sidebar.classList.remove('show');
            }
        }
    });
}

/* ==========================================================================
   Notification Polling and UI
   ========================================================================== */
let lastNotificationCount = 0;

function initNotifications() {
    const isUser = window.location.pathname.includes('/user/');
    const isAdmin = window.location.pathname.includes('/admin/');
    if (!isUser && !isAdmin) return;

    const rolePath = isAdmin ? 'admin' : 'user';
    const badge = document.getElementById('notificationBadge');

    function checkNotifications(isInitial = false) {
        fetch(`/${rolePath}/notifications/unread-count`)
            .then(res => res.json())
            .then(data => {
                const count = data.count;
                
                if (badge) {
                    if (count > 0) {
                        badge.textContent = count;
                        badge.style.display = 'block';
                    } else {
                        badge.style.display = 'none';
                    }
                }

                // If count increases, display a toast (exclude first load)
                if (!isInitial && count > lastNotificationCount) {
                    showToast('You have new notifications!', 'info');
                }
                lastNotificationCount = count;
            })
            .catch(err => console.log('Notification fetch error:', err));
    }

    // Run immediately and then poll every 10 seconds
    checkNotifications(true);
    setInterval(checkNotifications, 10000);
}

/* ==========================================================================
   Toast Notifications
   ========================================================================== */
function showToast(message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container-custom';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast-custom border-start border-4`;
    
    let iconClass = 'info-circle';
    let borderColor = 'border-primary';
    
    if (type === 'success') {
        iconClass = 'check-circle text-success';
        borderColor = 'border-success';
    } else if (type === 'danger') {
        iconClass = 'exclamation-circle text-danger';
        borderColor = 'border-danger';
    } else if (type === 'warning') {
        iconClass = 'exclamation-triangle text-warning';
        borderColor = 'border-warning';
    } else {
        iconClass = 'info-circle text-primary';
        borderColor = 'border-primary';
    }

    toast.classList.add(borderColor);
    toast.innerHTML = `
        <i class="fas fa-${iconClass}"></i>
        <div style="flex-grow: 1;">${message}</div>
        <button type="button" class="btn-close" style="font-size: 0.75rem; background: none; border: none; color: var(--text-secondary); cursor: pointer;" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;

    container.appendChild(toast);

    // Auto-remove toast after 4 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(50px)';
        toast.style.transition = 'all 0.4s ease';
        setTimeout(() => toast.remove(), 400);
    }, 4000);
}

/* ==========================================================================
   Search Autocomplete
   ========================================================================== */
function initSearchAutocomplete() {
    const searchInput = document.getElementById('taskSearchInput');
    if (!searchInput) return;

    // A simple client-side search autocomplete helper
    // Filter cards or list items based on keyword
    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase();
        const cards = document.querySelectorAll('.task-card, .custom-table tbody tr');

        cards.forEach(card => {
            let titleText = '';
            let descText = '';

            if (card.classList.contains('task-card')) {
                titleText = card.querySelector('.task-card-title')?.textContent || '';
                descText = card.querySelector('.task-card-description')?.textContent || '';
            } else {
                // Table row search
                titleText = card.querySelector('td:nth-child(1)')?.textContent || '';
                descText = card.querySelector('td:nth-child(2)')?.textContent || '';
            }

            if (titleText.toLowerCase().includes(query) || descText.toLowerCase().includes(query)) {
                card.style.display = '';
            } else {
                card.style.display = 'none';
            }
        });
    });
}

/* ==========================================================================
   Chart Initialization (Chart.js wrapper)
   ========================================================================== */
function initDashboardCharts() {
    const priorityCanvas = document.getElementById('priorityChart');
    const categoryCanvas = document.getElementById('categoryChart');
    const completionCanvas = document.getElementById('completionChart');
    const monthlyCanvas = document.getElementById('monthlyChart');

    if (!priorityCanvas && !categoryCanvas && !completionCanvas && !monthlyCanvas) return;

    fetch('/admin/statistics/data')
        .then(res => res.json())
        .then(data => {
            const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
            const textColor = isDark ? '#94a3b8' : '#475569';
            const gridColor = isDark ? '#1e293b' : '#e2e8f0';

            // 1. Completion Donut Chart
            if (completionCanvas) {
                new Chart(completionCanvas, {
                    type: 'doughnut',
                    data: {
                        labels: ['Completed', 'Pending', 'In Progress'],
                        datasets: [{
                            data: [
                                data.statuses['Completed'] || 0,
                                data.statuses['Pending'] || 0,
                                data.statuses['In Progress'] || 0
                            ],
                            backgroundColor: ['#10b981', '#fbbf24', '#2563eb'],
                            borderWidth: 0
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: { color: textColor }
                            }
                        }
                    }
                });
            }

            // 2. Priority Bar Chart
            if (priorityCanvas) {
                new Chart(priorityCanvas, {
                    type: 'bar',
                    data: {
                        labels: ['High', 'Medium', 'Low'],
                        datasets: [{
                            label: 'Tasks Count',
                            data: [
                                data.priorities['High'] || 0,
                                data.priorities['Medium'] || 0,
                                data.priorities['Low'] || 0
                            ],
                            backgroundColor: ['#ef4444', '#f59e0b', '#10b981'],
                            borderRadius: 6
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: { grid: { display: false }, ticks: { color: textColor } },
                            y: { grid: { color: gridColor }, ticks: { color: textColor, stepSize: 1 } }
                        }
                    }
                });
            }

            // 3. Category Pie Chart
            if (categoryCanvas) {
                new Chart(categoryCanvas, {
                    type: 'pie',
                    data: {
                        labels: ['Study', 'Work', 'Personal', 'Shopping'],
                        datasets: [{
                            data: [
                                data.categories['Study'] || 0,
                                data.categories['Work'] || 0,
                                data.categories['Personal'] || 0,
                                data.categories['Shopping'] || 0
                            ],
                            backgroundColor: ['#a855f7', '#3b82f6', '#ec4899', '#f59e0b'],
                            borderWidth: 0
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: { color: textColor }
                            }
                        }
                    }
                });
            }

            // 4. Monthly Trend Line Chart
            if (monthlyCanvas) {
                new Chart(monthlyCanvas, {
                    type: 'line',
                    data: {
                        labels: data.monthly.labels,
                        datasets: [{
                            label: 'Tasks Created',
                            data: data.monthly.data,
                            borderColor: '#2563eb',
                            backgroundColor: 'rgba(37, 99, 235, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: { grid: { display: false }, ticks: { color: textColor } },
                            y: { grid: { color: gridColor }, ticks: { color: textColor, stepSize: 1 } }
                        }
                    }
                });
            }
        })
        .catch(err => console.log('Error initializing charts:', err));
}
