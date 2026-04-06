// Horizon Care - Hospital Management System JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize any interactive elements
    
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            // Basic client-side validation can be added here
            console.log('Form submitted:', form.action);
        });
    });
    
    // Status badges
    const statusElements = document.querySelectorAll('.status');
    statusElements.forEach(el => {
        const status = el.textContent.toLowerCase();
        el.classList.add(`status-${status}`);
    });
    
    // Table row hover effects
    const tableRows = document.querySelectorAll('.data-table tbody tr');
    tableRows.forEach(row => {
        row.addEventListener('mouseenter', function() {
            this.style.backgroundColor = '#f8f9fa';
        });
        
        row.addEventListener('mouseleave', function() {
            this.style.backgroundColor = '';
        });
    });
    
    // Button hover effects
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(btn => {
        btn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-1px)';
        });
        
        btn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Navigation active state
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-links a');
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
    
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }, 5000);
    });
    
    // Print functionality for receipts
    const printButtons = document.querySelectorAll('button[onclick*="print"]');
    printButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            window.print();
        });
    });
    
    // Form input formatting
    const cardNumberInputs = document.querySelectorAll('input[name="card_number"]');
    cardNumberInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            // Remove non-numeric characters
            let value = e.target.value.replace(/\D/g, '');
            // Add spaces every 4 digits
            value = value.replace(/(\d{4})(?=\d)/g, '$1 ');
            e.target.value = value;
        });
    });
    
    const expiryInputs = document.querySelectorAll('input[name="expiry"]');
    expiryInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length >= 2) {
                value = value.slice(0, 2) + '/' + value.slice(2, 4);
            }
            e.target.value = value;
        });
    });
    
    const cvvInputs = document.querySelectorAll('input[name="cvv"]');
    cvvInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            e.target.value = e.target.value.replace(/\D/g, '').slice(0, 4);
        });
    });
    
    // Date picker for DOB
    const dobInputs = document.querySelectorAll('input[name="dob"]');
    dobInputs.forEach(input => {
        input.setAttribute('type', 'date');
        input.setAttribute('max', new Date().toISOString().split('T')[0]);
    });
    
    // Dynamic fee calculation for booking form
    const doctorSelect = document.getElementById('doctor_id');
    const feeDisplay = document.getElementById('fee_display');
    
    if (doctorSelect && feeDisplay) {
        doctorSelect.addEventListener('change', function() {
            const selectedOption = this.options[this.selectedIndex];
            const fee = selectedOption.getAttribute('data-fee') || 0;
            feeDisplay.value = '$' + parseFloat(fee).toFixed(2);
        });
    }
    
    // Time slot loading for booking form
    const daySelect = document.getElementById('day');
    const timeSlotSelect = document.getElementById('time_slot');
    
    if (daySelect && timeSlotSelect && doctorSelect) {
        daySelect.addEventListener('change', updateTimeSlots);
        doctorSelect.addEventListener('change', updateTimeSlots);
    }
    
    function updateTimeSlots() {
        if (!doctorSelect.value || !daySelect.value) {
            timeSlotSelect.innerHTML = '<option value="">Select Time Slot</option>';
            return;
        }
        
        fetch(`/api/available_slots?doctor_id=${doctorSelect.value}&day=${daySelect.value}`)
            .then(response => response.json())
            .then(slots => {
                timeSlotSelect.innerHTML = '<option value="">Select Time Slot</option>';
                slots.forEach(slot => {
                    const option = document.createElement('option');
                    option.value = slot;
                    option.textContent = slot;
                    timeSlotSelect.appendChild(option);
                });
            })
            .catch(error => {
                console.error('Error loading time slots:', error);
                timeSlotSelect.innerHTML = '<option value="">Error loading slots</option>';
            });
    }
    
    // Loading states for forms
    const submitButtons = document.querySelectorAll('button[type="submit"]');
    submitButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const form = this.closest('form');
            if (form && form.checkValidity()) {
                this.disabled = true;
                this.textContent = 'Processing...';
                form.submit();
            }
        });
    });
    
    // Smooth scrolling for anchor links
    const anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(link => {
        link.addEventListener('click', function(e) {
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
    
    // Keyboard navigation for forms
    const formInputs = document.querySelectorAll('input, select, textarea');
    formInputs.forEach(input => {
        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && this.tagName !== 'TEXTAREA') {
                e.preventDefault();
                const form = this.closest('form');
                const inputs = Array.from(form.querySelectorAll('input, select, textarea'));
                const currentIndex = inputs.indexOf(this);
                const nextInput = inputs[currentIndex + 1];
                
                if (nextInput) {
                    nextInput.focus();
                } else {
                    const submitBtn = form.querySelector('button[type="submit"]');
                    if (submitBtn) {
                        submitBtn.click();
                    }
                }
            }
        });
    });
    
    console.log('Horizon Care application initialized');
});