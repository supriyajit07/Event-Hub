document.addEventListener('DOMContentLoaded', function() {
    // Event detail page tabs functionality
    const eventTabs = document.querySelectorAll('.event-tab');
    const tabPanes = document.querySelectorAll('.tab-pane');
    
    if (eventTabs.length > 0) {
        eventTabs.forEach(tab => {
            tab.addEventListener('click', function() {
                // Remove active class from all tabs and panes
                eventTabs.forEach(t => t.classList.remove('active'));
                tabPanes.forEach(p => p.classList.remove('active'));
                
                // Add active class to clicked tab and corresponding pane
                const tabId = this.getAttribute('data-tab');
                this.classList.add('active');
                document.getElementById(tabId).classList.add('active');
            });
        });
    }
    
    // Event filtering functionality
    const categoryTags = document.querySelectorAll('.category-tag');
    const eventCards = document.querySelectorAll('.event-card');
    
    if (categoryTags.length > 0) {
        categoryTags.forEach(tag => {
            tag.addEventListener('click', function() {
                const category = this.getAttribute('data-category');
                
                // Toggle active class on clicked tag
                categoryTags.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
                
                // Filter events based on category
                if (category === 'all') {
                    eventCards.forEach(card => card.style.display = 'block');
                } else {
                    eventCards.forEach(card => {
                        if (card.getAttribute('data-category') === category) {
                            card.style.display = 'block';
                        } else {
                            card.style.display = 'none';
                        }
                    });
                }
            });
        });
    }
    
    // Event search functionality
    const eventSearchForm = document.querySelector('.event-search-form');
    const eventSearchInput = document.querySelector('#event-search-input');
    
    if (eventSearchForm) {
        eventSearchForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const searchTerm = eventSearchInput.value.toLowerCase();
            
            eventCards.forEach(card => {
                const title = card.querySelector('.event-title').textContent.toLowerCase();
                const description = card.querySelector('.event-description')?.textContent.toLowerCase() || '';
                
                if (title.includes(searchTerm) || description.includes(searchTerm)) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }
    
    // Countdown timer for upcoming events
    const countdownElements = document.querySelectorAll('.event-countdown');
    
    if (countdownElements.length > 0) {
        countdownElements.forEach(element => {
            const eventDate = new Date(element.getAttribute('data-date')).getTime();
            
            // Update countdown every second
            const countdownInterval = setInterval(function() {
                const now = new Date().getTime();
                const distance = eventDate - now;
                
                // Time calculations
                const days = Math.floor(distance / (1000 * 60 * 60 * 24));
                const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
                const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
                const seconds = Math.floor((distance % (1000 * 60)) / 1000);
                
                // Display countdown
                element.innerHTML = `${days}d ${hours}h ${minutes}m ${seconds}s`;
                
                // If countdown is finished
                if (distance < 0) {
                    clearInterval(countdownInterval);
                    element.innerHTML = 'Event Started';
                }
            }, 1000);
        });
    }
    
    // Ticket selection and price calculation
    const ticketTypeSelect = document.querySelector('#ticket-type');
    const numTicketsInput = document.querySelector('#num-tickets');
    const totalPriceElement = document.querySelector('#total-price');
    
    if (ticketTypeSelect && numTicketsInput && totalPriceElement) {
        const updateTotalPrice = function() {
            const selectedType = ticketTypeSelect.value;
            const numTickets = parseInt(numTicketsInput.value);
            const pricePerTicket = parseFloat(ticketTypeSelect.options[ticketTypeSelect.selectedIndex].getAttribute('data-price'));
            
            const totalPrice = pricePerTicket * numTickets;
            totalPriceElement.textContent = `$${totalPrice.toFixed(2)}`;
        };
        
        ticketTypeSelect.addEventListener('change', updateTotalPrice);
        numTicketsInput.addEventListener('input', updateTotalPrice);
        
        // Initialize price calculation
        updateTotalPrice();
    }
    
    // Seat selection visualization
    const seatsContainer = document.querySelector('.seats-container');
    const selectedSeatsInput = document.querySelector('#selected-seats');
    
    if (seatsContainer && selectedSeatsInput) {
        const seatElements = seatsContainer.querySelectorAll('.seat');
        const selectedSeats = [];
        
        seatElements.forEach(seat => {
            seat.addEventListener('click', function() {
                if (this.classList.contains('booked')) {
                    return; // Seat is already booked
                }
                
                const seatNumber = this.getAttribute('data-seat');
                
                if (this.classList.contains('selected')) {
                    // Deselect seat
                    this.classList.remove('selected');
                    const index = selectedSeats.indexOf(seatNumber);
                    if (index > -1) {
                        selectedSeats.splice(index, 1);
                    }
                } else {
                    // Select seat
                    this.classList.add('selected');
                    selectedSeats.push(seatNumber);
                }
                
                // Update hidden input with selected seats
                selectedSeatsInput.value = selectedSeats.join(',');
                
                // Update number of tickets based on selected seats
                if (numTicketsInput) {
                    numTicketsInput.value = selectedSeats.length;
                    
                    const event = new Event('input');
                    numTicketsInput.dispatchEvent(event);
                }
            });
        });
    }
});