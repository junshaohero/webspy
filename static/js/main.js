// WebSpy Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
    
    // Add confirmation for delete actions
    const deleteForms = document.querySelectorAll('form[action*="delete"]');
    deleteForms.forEach(function(form) {
        if (!form.hasAttribute('onsubmit')) {
            form.addEventListener('submit', function(e) {
                if (!confirm('确定要删除吗？此操作不可撤销。')) {
                    e.preventDefault();
                }
            });
        }
    });
    
    // Add loading indicator for forms
    const forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                const originalText = submitBtn.innerHTML;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>处理中...';
                
                // Re-enable after 10 seconds (failsafe)
                setTimeout(function() {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }, 10000);
            }
        });
    });
});

// API helper functions
const WebSpyAPI = {
    // Analyze website
    analyzeWebsite: async function(websiteId) {
        try {
            const response = await fetch(`/api/analyze/${websiteId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            return await response.json();
        } catch (error) {
            console.error('Error analyzing website:', error);
            return { error: error.message };
        }
    },
    
    // Get website details
    getWebsite: async function(websiteId, days = 30) {
        try {
            const response = await fetch(`/api/websites/${websiteId}?days=${days}`);
            return await response.json();
        } catch (error) {
            console.error('Error fetching website:', error);
            return { error: error.message };
        }
    },
    
    // Get dashboard data
    getDashboard: async function() {
        try {
            const response = await fetch('/api/dashboard');
            return await response.json();
        } catch (error) {
            console.error('Error fetching dashboard:', error);
            return { error: error.message };
        }
    },
    
    // Update scheduler
    toggleScheduler: async function(start = true) {
        try {
            const endpoint = start ? '/api/scheduler/start' : '/api/scheduler/stop';
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            return await response.json();
        } catch (error) {
            console.error('Error toggling scheduler:', error);
            return { error: error.message };
        }
    }
};

// Export for use in other scripts
window.WebSpyAPI = WebSpyAPI;