document.addEventListener('DOMContentLoaded', function() {
    // Mobile navigation toggle
    const burger = document.querySelector('.burger');
    const nav = document.querySelector('.nav-links');
    
    if (burger) {
        burger.addEventListener('click', function() {
            nav.classList.toggle('nav-active');
            
            // Burger animation
            burger.classList.toggle('toggle');
        });
    }
    
    // Event filtering and search functionality
    const eventSearchInput = document.querySelector('#event-search');
    const eventCategoryFilter = document.querySelector('#event-category');
    const eventDateFilter = document.querySelector('#event-date');
    const eventCards = document.querySelectorAll('.event-card');
    
    if (eventSearchInput) {
        eventSearchInput.addEventListener('input', filterEvents);
    }
    
    if (eventCategoryFilter) {
        eventCategoryFilter.addEventListener('change', filterEvents);
    }
    
    if (eventDateFilter) {
        eventDateFilter.addEventListener('change', filterEvents);
    }
    
    function filterEvents() {
        const searchTerm = eventSearchInput ? eventSearchInput.value.toLowerCase() : '';
        const categoryFilter = eventCategoryFilter ? eventCategoryFilter.value : 'all';
        const dateFilter = eventDateFilter ? eventDateFilter.value : 'all';
        
        eventCards.forEach(card => {
            const title = card.querySelector('.event-title').textContent.toLowerCase();
            const category = card.dataset.category;
            const date = card.dataset.date;
            
            const matchesSearch = title.includes(searchTerm);
            const matchesCategory = categoryFilter === 'all' || category === categoryFilter;
            const matchesDate = dateFilter === 'all' || date === dateFilter;
            
            if (matchesSearch && matchesCategory && matchesDate) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    }
    
    // Flash message close button
    const closeButtons = document.querySelectorAll('.close-btn');
    closeButtons.forEach(button => {
        button.addEventListener('click', function() {
            this.parentElement.style.display = 'none';
        });
    });
    
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            const requiredFields = form.querySelectorAll('[required]');
            let isValid = true;
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.classList.add('error');
                    
                    // Create error message if it doesn't exist
                    let errorMsg = field.nextElementSibling;
                    if (!errorMsg || !errorMsg.classList.contains('error-message')) {
                        errorMsg = document.createElement('div');
                        errorMsg.classList.add('error-message');
                        errorMsg.textContent = 'This field is required';
                        field.parentNode.insertBefore(errorMsg, field.nextSibling);
                    }
                } else {
                    field.classList.remove('error');
                    
                    // Remove error message if it exists
                    const errorMsg = field.nextElementSibling;
                    if (errorMsg && errorMsg.classList.contains('error-message')) {
                        errorMsg.remove();
                    }
                }
            });
            
            // Password confirmation validation
            const password = form.querySelector('#password');
            const confirmPassword = form.querySelector('#confirm_password');
            
            if (password && confirmPassword && password.value !== confirmPassword.value) {
                isValid = false;
                confirmPassword.classList.add('error');
                
                // Create error message if it doesn't exist
                let errorMsg = confirmPassword.nextElementSibling;
                if (!errorMsg || !errorMsg.classList.contains('error-message')) {
                    errorMsg = document.createElement('div');
                    errorMsg.classList.add('error-message');
                    errorMsg.textContent = 'Passwords do not match';
                    confirmPassword.parentNode.insertBefore(errorMsg, confirmPassword.nextSibling);
                }
            }
            
            if (!isValid) {
                event.preventDefault();
            }
        });
    });
    
    // Seat selection functionality
    const seats = document.querySelectorAll('.seat.available');
    const selectedSeatsInput = document.querySelector('#selected_seats');
    const numTicketsInput = document.querySelector('#num_tickets');
    const totalPriceElement = document.querySelector('#total_price');
    const ticketPriceElement = document.querySelector('#ticket_price');
    
    if (seats.length > 0 && selectedSeatsInput && numTicketsInput && totalPriceElement && ticketPriceElement) {
        const ticketPrice = parseFloat(ticketPriceElement.textContent);
        let selectedSeats = [];
        
        seats.forEach(seat => {
            seat.addEventListener('click', function() {
                if (this.classList.contains('selected')) {
                    // Deselect seat
                    this.classList.remove('selected');
                    selectedSeats = selectedSeats.filter(s => s !== this.dataset.seat);
                } else {
                    // Check if max seats reached
                    if (selectedSeats.length >= parseInt(numTicketsInput.value)) {
                        alert(`You can only select ${numTicketsInput.value} seats`);
                        return;
                    }
                    
                    // Select seat
                    this.classList.add('selected');
                    selectedSeats.push(this.dataset.seat);
                }
                
                // Update hidden input with selected seats
                selectedSeatsInput.value = selectedSeats.join(',');
                
                // Update total price
                const totalPrice = selectedSeats.length * ticketPrice;
                totalPriceElement.textContent = totalPrice.toFixed(2);
            });
        });
        
        // Update max selectable seats when num_tickets changes
        numTicketsInput.addEventListener('change', function() {
            const maxSeats = parseInt(this.value);
            
            // Deselect seats if more than max are selected
            if (selectedSeats.length > maxSeats) {
                const seatsToDeselect = selectedSeats.slice(maxSeats);
                seatsToDeselect.forEach(seatId => {
                    const seat = document.querySelector(`.seat[data-seat="${seatId}"]`);
                    if (seat) {
                        seat.classList.remove('selected');
                    }
                });
                
                selectedSeats = selectedSeats.slice(0, maxSeats);
                selectedSeatsInput.value = selectedSeats.join(',');
            }
            
            // Update total price
            const totalPrice = selectedSeats.length * ticketPrice;
            totalPriceElement.textContent = totalPrice.toFixed(2);
        });
    }
    
    // Ticket type selection
    const ticketTypeSelect = document.querySelector('#ticket_type');
    
    if (ticketTypeSelect && ticketPriceElement && totalPriceElement) {
        ticketTypeSelect.addEventListener('change', function() {
            const selectedOption = this.options[this.selectedIndex];
            const price = parseFloat(selectedOption.dataset.price);
            
            ticketPriceElement.textContent = price.toFixed(2);
            
            // Update total price
            const numTickets = parseInt(numTicketsInput.value);
            const totalPrice = numTickets * price;
            totalPriceElement.textContent = totalPrice.toFixed(2);
        });
    }
    
    // Real-time seat availability checking
    const eventId = document.querySelector('#event_id');
    
    if (eventId) {
        // Check seat availability every 30 seconds
        setInterval(() => {
            fetch(`/api/check-seats/${eventId.value}`)
                .then(response => response.json())
                .then(data => {
                    // Update seat availability
                    const bookedSeats = data.booked_seats;
                    
                    seats.forEach(seat => {
                        if (bookedSeats.includes(seat.dataset.seat) && !seat.classList.contains('selected')) {
                            seat.classList.remove('available');
                            seat.classList.add('booked');
                            seat.removeEventListener('click');
                        }
                    });
                    
                    // Update available seats count
                    const availableSeatsElement = document.querySelector('#available_seats');
                    if (availableSeatsElement) {
                        availableSeatsElement.textContent = data.available_seats;
                    }
                })
                .catch(error => console.error('Error checking seat availability:', error));
        }, 30000);
    }
    
    // Dashboard tabs
    const dashboardTabs = document.querySelectorAll('.dashboard-tab');
    const dashboardContents = document.querySelectorAll('.dashboard-content');
    
    if (dashboardTabs.length > 0 && dashboardContents.length > 0) {
        dashboardTabs.forEach(tab => {
            tab.addEventListener('click', function() {
                // Remove active class from all tabs
                dashboardTabs.forEach(t => t.classList.remove('active'));
                
                // Add active class to clicked tab
                this.classList.add('active');
                
                // Hide all content sections
                dashboardContents.forEach(content => content.style.display = 'none');
                
                // Show corresponding content section
                const contentId = this.dataset.tab;
                document.querySelector(`#${contentId}`).style.display = 'block';
            });
        });
    }
    
    // Admin event form - dynamic ticket categories
    const addCategoryBtn = document.querySelector('#add_category');
    const categoriesContainer = document.querySelector('#ticket_categories');
    
    if (addCategoryBtn && categoriesContainer) {
        addCategoryBtn.addEventListener('click', function() {
            const categoryIndex = document.querySelectorAll('.ticket-category-row').length;
            
            const categoryRow = document.createElement('div');
            categoryRow.classList.add('ticket-category-row');
            categoryRow.innerHTML = `
                <div class="form-group">
                    <input type="text" name="category_name" placeholder="Category Name" required>
                </div>
                <div class="form-group">
                    <input type="number" name="category_price" placeholder="Price" step="0.01" min="0" required>
                </div>
                <button type="button" class="btn btn-delete btn-sm remove-category">Remove</button>
            `;
            
            categoriesContainer.appendChild(categoryRow);
            
            // Add event listener to remove button
            const removeBtn = categoryRow.querySelector('.remove-category');
            removeBtn.addEventListener('click', function() {
                categoryRow.remove();
            });
        });
    }
});