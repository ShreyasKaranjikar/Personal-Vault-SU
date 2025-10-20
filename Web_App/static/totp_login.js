// totp_login.js
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('totpForm');
    const codeInput = document.getElementById('totpCode');
    const submitBtn = document.getElementById('submitBtn');
    const btnText = document.getElementById('btnText');
    const btnLoading = document.getElementById('btnLoading');
    const errorMessage = document.getElementById('errorMessage');
    const successMessage = document.getElementById('successMessage');
    const setupSection = document.getElementById('setupSection');

    // Check if this is first-time setup
    fetch('/api/totp_status')
        .then(response => response.json())
        .then(data => {
            if (data.is_setup === false) {
                // First time setup - show QR code
                setupSection.style.display = 'block';
            }
        })
        .catch(error => {
            console.error('Error checking TOTP status:', error);
        });

    // Auto-advance and format code input
    codeInput.addEventListener('input', function(e) {
        // Remove non-digit characters
        this.value = this.value.replace(/\D/g, '');

        // Auto-submit when 6 digits are entered
        if (this.value.length === 6) {
            verifyCode();
        }
    });

    // Form submission
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        verifyCode();
    });

    // Allow pasting codes
    codeInput.addEventListener('paste', function(e) {
        e.preventDefault();
        const pastedData = e.clipboardData.getData('text');
        const numbers = pastedData.replace(/\D/g, '');
        if (numbers.length === 6) {
            this.value = numbers;
            verifyCode();
        }
    });

    function verifyCode() {
        const code = codeInput.value.trim();

        // Validate code format
        if (!/^\d{6}$/.test(code)) {
            showError('Please enter a valid 6-digit code');
            return;
        }

        // Show loading state
        setLoading(true);
        clearMessages();

        // Send verification request
        fetch('/api/verify_totp', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ code: code })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showSuccess('Authentication successful! Redirecting...');
                // Redirect to main app after short delay
                setTimeout(() => {
                    window.location.href = '/';
                }, 1000);
            } else {
                showError(data.error || 'Invalid code. Please try again.');
                codeInput.select();
            }
        })
        .catch(error => {
            console.error('Verification error:', error);
            showError('Network error. Please try again.');
        })
        .finally(() => {
            setLoading(false);
        });
    }

    function setLoading(loading) {
        if (loading) {
            submitBtn.disabled = true;
            btnText.style.display = 'none';
            btnLoading.style.display = 'inline';
            form.classList.add('loading');
        } else {
            submitBtn.disabled = false;
            btnText.style.display = 'inline';
            btnLoading.style.display = 'none';
            form.classList.remove('loading');
        }
    }

    function showError(message) {
        errorMessage.textContent = message;
        successMessage.textContent = '';
    }

    function showSuccess(message) {
        successMessage.textContent = message;
        errorMessage.textContent = '';
    }

    function clearMessages() {
        errorMessage.textContent = '';
        successMessage.textContent = '';
    }

    // Focus on code input when page loads
    codeInput.focus();
});