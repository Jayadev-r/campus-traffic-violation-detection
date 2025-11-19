
// Main JavaScript application
class TrafficViolationApp {
    constructor() {
        this.init();
    }

    init() {
        this.bindEvents();
        this.initializeComponents();
    }

    bindEvents() {
        // File upload handling
        const fileInput = document.getElementById('video-file');
        if (fileInput) {
            fileInput.addEventListener('change', this.handleFileSelect.bind(this));
        }

        // Form submissions
        const uploadForm = document.getElementById('upload-form');
        if (uploadForm) {
            uploadForm.addEventListener('submit', this.handleVideoUpload.bind(this));
        }

        // Refresh buttons
        const refreshButtons = document.querySelectorAll('.btn-refresh');
        refreshButtons.forEach(btn => {
            btn.addEventListener('click', () => window.location.reload());
        });

        // Filter forms
        const filterForms = document.querySelectorAll('.filter-form');
        filterForms.forEach(form => {
            form.addEventListener('submit', this.handleFilterSubmit.bind(this));
        });
    }

    initializeComponents() {
        // Initialize tooltips if Bootstrap is available
        if (typeof bootstrap !== 'undefined') {
            const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
            tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
        }

        // Auto-hide alerts after 5 seconds
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => {
            setTimeout(() => {
                alert.style.opacity = '0';
                setTimeout(() => alert.remove(), 300);
            }, 5000);
        });

        // Start processing status check if on detection page
        if (window.location.pathname === '/detection') {
            this.startStatusCheck();
        }
    }

    handleFileSelect(event) {
        const file = event.target.files[0];
        const fileInfo = document.getElementById('file-info');

        if (file) {
            const fileSize = (file.size / (1024 * 1024)).toFixed(2); // MB
            fileInfo.innerHTML = `
                <div class="alert alert-info">
                    <strong>Selected:</strong> ${file.name} (${fileSize} MB)
                </div>
            `;
        } else {
            fileInfo.innerHTML = '';
        }
    }

    async handleVideoUpload(event) {
        event.preventDefault();

        const formData = new FormData(event.target);
        const submitBtn = event.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.textContent;

        // Disable button and show loading
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<div class="loader"></div> Uploading...';

        try {
            const response = await fetch('/upload_video', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                this.showAlert('success', result.message);
                this.startStatusCheck();
            } else {
                this.showAlert('danger', result.message);
            }
        } catch (error) {
            this.showAlert('danger', 'Upload failed: ' + error.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = originalText;
        }
    }

    async startStatusCheck() {
        const statusContainer = document.getElementById('processing-status');
        const progressBar = document.getElementById('progress-bar');
        const statusMessage = document.getElementById('status-message');

        if (!statusContainer) return;

        const checkStatus = async () => {
            try {
                const response = await fetch('/processing_status');
                const status = await response.json();

                if (status.status === 'processing') {
                    statusContainer.className = 'status-message status-processing';
                    statusMessage.textContent = status.message;

                    if (progressBar) {
                        progressBar.style.width = status.progress + '%';
                        progressBar.textContent = status.progress + '%';
                    }

                    // Continue checking
                    setTimeout(checkStatus, 1000);
                } else if (status.status === 'completed') {
                    statusContainer.className = 'status-message status-completed';
                    statusMessage.textContent = status.message;

                    if (progressBar) {
                        progressBar.style.width = '100%';
                        progressBar.textContent = '100%';
                    }

                    // Refresh dashboard after completion
                    setTimeout(() => window.location.href = '/dashboard', 2000);
                } else if (status.status === 'error') {
                    statusContainer.className = 'status-message status-error';
                    statusMessage.textContent = status.message;
                } else {
                    statusContainer.className = 'status-message';
                    statusMessage.textContent = 'Ready to process video';
                }
            } catch (error) {
                console.error('Status check failed:', error);
            }
        };

        checkStatus();
    }

    handleFilterSubmit(event) {
        // Let the form submit normally for server-side filtering
        // You could implement client-side filtering here if needed
    }

    showAlert(type, message) {
        const alertContainer = document.getElementById('alert-container') || document.body;

        const alert = document.createElement('div');
        alert.className = `alert alert-${type} fade-in`;
        alert.innerHTML = `
            <strong>${type === 'success' ? 'Success!' : type === 'danger' ? 'Error!' : 'Info!'}</strong>
            ${message}
            <button type="button" class="btn-close" onclick="this.parentElement.remove()"></button>
        `;

        alertContainer.insertBefore(alert, alertContainer.firstChild);

        // Auto remove after 5 seconds
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    }

    // Utility function to format dates
    formatDate(dateString) {
        const options = { 
            year: 'numeric', 
            month: 'short', 
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };
        return new Date(dateString).toLocaleDateString('en-US', options);
    }

    // Utility function to animate counters
    animateCounter(element, target, duration = 1000) {
        const start = parseInt(element.textContent) || 0;
        const increment = (target - start) / (duration / 16);
        let current = start;

        const timer = setInterval(() => {
            current += increment;
            element.textContent = Math.round(current);

            if (current >= target) {
                element.textContent = target;
                clearInterval(timer);
            }
        }, 16);
    }

    // Initialize counter animations for dashboard
    initDashboardCounters() {
        const counters = document.querySelectorAll('.stat-value');
        counters.forEach(counter => {
            const target = parseInt(counter.getAttribute('data-count'));
            if (target) {
                counter.textContent = '0';
                this.animateCounter(counter, target);
            }
        });
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const app = new TrafficViolationApp();

    // Initialize dashboard counters if on dashboard page
    if (window.location.pathname === '/dashboard') {
        setTimeout(() => app.initDashboardCounters(), 500);
    }
});

// Smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add loading animation to buttons
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('btn') && !e.target.disabled) {
        const originalText = e.target.textContent;
        e.target.style.position = 'relative';
        e.target.style.overflow = 'hidden';

        // Create ripple effect
        const ripple = document.createElement('span');
        ripple.style.position = 'absolute';
        ripple.style.borderRadius = '50%';
        ripple.style.background = 'rgba(255,255,255,0.6)';
        ripple.style.transform = 'scale(0)';
        ripple.style.animation = 'ripple 0.6s linear';
        ripple.style.left = (e.offsetX - 10) + 'px';
        ripple.style.top = (e.offsetY - 10) + 'px';
        ripple.style.width = '20px';
        ripple.style.height = '20px';

        e.target.appendChild(ripple);

        setTimeout(() => ripple.remove(), 600);
    }
});

// Add CSS for ripple animation
const style = document.createElement('style');
style.textContent = `
    @keyframes ripple {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
