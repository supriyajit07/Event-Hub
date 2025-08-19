const CHECK_INTERVAL = 5000; 
const BOOKING_EXPIRY_TIME = 75; 


async function checkExpiredBookings() {
    try {
        const response = await fetch('/api/check-expired-bookings');
        const data = await response.json();
        
        if (data.success && data.deleted_count > 0) {
           
            console.log(`${data.deleted_count} expired bookings were removed. Refreshing page...`);
            location.reload();
        }
    } catch (error) {
        console.error('Error checking for expired bookings:', error);
    }
}


function formatRemainingTime(expirationTime) {
    const now = new Date();
    const expiration = new Date(expirationTime);
    const remainingMs = expiration - now;
    
    if (remainingMs <= 0) {
        return 'Expired';
    }
    
   
    const remainingSeconds = Math.floor(remainingMs / 1000);
    return `${remainingSeconds} seconds`;
}


function updateCountdownTimers() {
    const timerElements = document.querySelectorAll('.booking-timer');
    
    timerElements.forEach(timerElement => {
        const expirationTime = timerElement.getAttribute('data-expires-at');
        if (expirationTime) {
            const now = new Date();
            const expiration = new Date(expirationTime);
            const remainingMs = expiration - now;
            const formattedTime = formatRemainingTime(expirationTime);
            timerElement.textContent = formattedTime;
            
            
            if (formattedTime === 'Expired') {
                timerElement.classList.add('expired');
                
                
                const bookingCard = timerElement.closest('.booking-card');
                if (bookingCard) {
                    
                    bookingCard.style.transition = 'opacity 0.5s ease-out';
                    bookingCard.style.opacity = '0';
                    
                    
                    setTimeout(() => {
                        bookingCard.remove();
                        
                        
                        const currentTab = document.querySelector('.dashboard-tab.active').getAttribute('data-tab');
                        const bookingsContainer = document.getElementById(currentTab);
                        const remainingBookings = bookingsContainer.querySelectorAll('.booking-card').length;
                        
                        if (remainingBookings === 0) {
                            const noBookingsDiv = document.createElement('div');
                            noBookingsDiv.className = 'no-bookings';
                            noBookingsDiv.innerHTML = `
                                <p>You don't have any upcoming bookings.</p>
                                <a href="/" class="btn btn-primary">Browse Events</a>
                            `;
                            bookingsContainer.querySelector('.bookings-list').appendChild(noBookingsDiv);
                        }
                    }, 500);
                }
            }
            
            
            if (remainingMs > 0 && remainingMs < 10000) {
                timerElement.classList.add('expiring-soon');
            }
        }
    });
}


document.addEventListener('DOMContentLoaded', function() {
   
    if (window.location.pathname.includes('/dashboard')) {
        
        setInterval(checkExpiredBookings, CHECK_INTERVAL);
        
        
        setInterval(updateCountdownTimers, 1000);
        
        
        updateCountdownTimers();
        
       
        const style = document.createElement('style');
        style.textContent = `
            .booking-timer.expired {
                color: #dc3545;
                font-weight: bold;
            }
            
            .booking-timer.expiring-soon {
                color: #ffc107;
                font-weight: bold;
                animation: pulse 1s infinite;
            }
            
            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.5; }
                100% { opacity: 1; }
            }
        `;
        document.head.appendChild(style);
    }
});