document.addEventListener('DOMContentLoaded', function() {
    
    const cancelButtons = document.querySelectorAll('.cancel-booking');
    
    if (cancelButtons.length > 0) {
        cancelButtons.forEach(button => {
            button.addEventListener('click', function() {
                const bookingId = this.getAttribute('data-booking-id');
                
                if (confirm('Are you sure you want to cancel this booking? This action cannot be undone.')) {
                    // Send AJAX request to cancel booking
                    fetch(`/cancel_booking/${bookingId}`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-Requested-With': 'XMLHttpRequest'
                        }
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            alert(data.message);
                            window.location.reload();
                        } else {
                            
                            alert(data.message || 'An error occurred while cancelling the booking.');
                        }
                    })
                    .catch(error => {
                        console.error('Error cancelling booking:', error);
                        alert('An error occurred while cancelling the booking. Please try again later.');
                    });
                }
            });
        });
    }
});