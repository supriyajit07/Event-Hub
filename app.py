from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import os
import json
import uuid
import datetime
import io
from functools import wraps
import firebase_admin
from firebase_admin import credentials, firestore, auth, storage
from flask_mail import Mail, Message
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch


app = Flask(__name__)
app.secret_key = os.urandom(24)

# Configure Flask-Mail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USERNAME'] = 'boss094@gmail.com'  
app.config['MAIL_PASSWORD'] = 'tucbghjjkmcumsjtoa'     
app.config['MAIL_DEFAULT_SENDER'] = ('Event Booking System', 'your-email@gmail.com')
mail = Mail(app)

# Configuration for booking expiration
PAYMENT_TIME_LIMIT_SECONDS = 120  

# Initialize Firebase
try:
    cred = credentials.Certificate(r"D:\New folder11\serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Firebase initialized successfully")
except Exception as e:
    print(f"Error initializing Firebase: {e}")

#login
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

#admin role
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'error')
            return redirect(url_for('login'))
        
        # Check if user is admin
        user_ref = db.collection('users').document(session['user_id']).get()
        if not user_ref.exists or not user_ref.to_dict().get('is_admin', False):
            flash('You do not have permission to access this page', 'error')
            return redirect(url_for('index'))
            
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    # Get upcoming events
    events_ref = db.collection('events').where('status', '==', 'upcoming').stream()
    events = []
    for event in events_ref:
        event_data = event.to_dict()
        event_data['id'] = event.id
        events.append(event_data)
    
    return render_template('index.html', events=events)

@app.route('/search', methods=['GET'])
def search_events():
    
    query = request.args.get('query', '').strip().lower()
    
    if not query:
        flash('Please enter a search term', 'info')
        return redirect(url_for('index'))
    
    
    events_ref = db.collection('events').stream()
    events = []
    
    for event in events_ref:
        event_data = event.to_dict()
        event_data['id'] = event.id
        
        
        if (query in event_data.get('title', '').lower() or
            query in event_data.get('description', '').lower() or
            query in event_data.get('venue', '').lower() or
            query in event_data.get('date', '').lower()):
            events.append(event_data)
    
    return render_template('index.html', events=events, search_query=query)

@app.route('/featured-events')
def featured_events():
    
    events_ref = db.collection('events').where('is_featured', '==', True).stream()
    events = []
    featured_events = []
    
    for event in events_ref:
        event_data = event.to_dict()
        event_data['id'] = event.id
        events.append(event_data)
        
        
        featured_events.append(event_data)
    
    
    slider_events = featured_events[:5] if len(featured_events) > 5 else featured_events
    
    return render_template('featured_events.html', events=events, featured_events=slider_events)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        try:
            user = auth.get_user_by_email(email)
            user_ref = db.collection('users').document(user.uid).get()
            user_data = user_ref.to_dict()
            if not user_data or 'password' not in user_data:
                flash('Invalid credentials', 'error')
                return render_template('login.html')
            import hashlib
            hashed_input = hashlib.sha256(password.encode()).hexdigest()
            if hashed_input != user_data['password']:
                flash('Invalid credentials', 'error')
                return render_template('login.html')
            session['user_id'] = user.uid
            session['email'] = user.email
            session['name'] = user_data.get('name', '')
            session['is_admin'] = user_data.get('is_admin', False)
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f'Login failed: {str(e)}', 'error')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        try:
            user = auth.create_user(
                email=email,
                password=password,
                display_name=name
            )
            import hashlib
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            db.collection('users').document(user.uid).set({
                'name': name,
                'email': email,
                'password': hashed_password,
                'is_admin': False,
                'created_at': firestore.SERVER_TIMESTAMP
            })
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Signup failed: {str(e)}', 'error')
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/event/<event_id>')
def event_details(event_id):
    
    cleanup_expired_bookings()
    
    
    event_ref = db.collection('events').document(event_id).get()
    if not event_ref.exists:
        flash('Event not found', 'error')
        return redirect(url_for('index'))
    
    event = event_ref.to_dict()
    event['id'] = event_id
    
    return render_template('event_details.html', event=event)


def cleanup_expired_bookings():
    """Check for pending bookings that have exceeded the payment time limit and delete them"""
    
    current_time = datetime.datetime.now(datetime.timezone.utc)
    
    
    pending_bookings_ref = db.collection('bookings').where('payment_status', '==', 'pending').stream()
    
    deleted_count = 0
    deleted_bookings = []
    
    for booking_doc in pending_bookings_ref:
        booking = booking_doc.to_dict()
        booking_id = booking_doc.id
        
        
        expires_at = booking.get('expires_at')
        
       
        if not expires_at:
            booking_time = booking.get('booking_date')
            if not booking_time:
                continue
                
            
            cutoff_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=PAYMENT_TIME_LIMIT_SECONDS)
            if booking_time > cutoff_time:
                continue
        else:
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=datetime.timezone.utc)
                
            if expires_at > current_time:
                continue
        
        
        try:
            # Get event details to update available seats
            event_id = booking.get('event_id')
            event_ref = db.collection('events').document(event_id).get()
            
            if event_ref.exists:
                event = event_ref.to_dict()
                
                
                num_tickets = booking.get('num_tickets', 0)
                new_available_seats = event.get('available_seats', 0) + num_tickets
                
                
                selected_seats = booking.get('selected_seats', [])
                print(f"Expired booking: Returning seats {selected_seats} to available pool for event {event_id}")
                
                
                db.collection('events').document(event_id).update({
                    'available_seats': new_available_seats
                })
            
            
            db.collection('bookings').document(booking_id).delete()
            deleted_count += 1
            deleted_bookings.append({
                'booking_id': booking_id,
                'event_id': event_id,
                'user_id': booking.get('user_id'),
                'selected_seats': booking.get('selected_seats', [])
            })
            
            print(f"Deleted expired booking {booking_id} with {booking.get('num_tickets', 0)} tickets")
            
        except Exception as e:
            print(f"Error processing booking {booking_id}: {str(e)}")
    
    if deleted_count > 0:
        print(f"Cleanup completed. Deleted {deleted_count} expired bookings.")
    
    return deleted_count

@app.route('/book/<event_id>', methods=['GET', 'POST'])
@login_required
def book_event(event_id):
    
    cleanup_expired_bookings()
    
    
    event_ref = db.collection('events').document(event_id).get()
    if not event_ref.exists:
        flash('Event not found', 'error')
        return redirect(url_for('index'))
    
    event = event_ref.to_dict()
    event['id'] = event_id
    
    
    booked_seats = []
    bookings_ref = db.collection('bookings').where('event_id', '==', event_id).stream()
    for booking in bookings_ref:
        booking_data = booking.to_dict()
       
        if booking_data.get('status') == 'confirmed' or booking_data.get('payment_status') == 'completed':
            booked_seats.extend(booking_data.get('selected_seats', []))
    
    if request.method == 'POST':
        ticket_type = request.form.get('ticket_type')
        num_tickets = int(request.form.get('num_tickets', 1))
        selected_seats = request.form.get('seats', '').split(',')
        
       
        invalid_seats = [seat for seat in selected_seats if seat in booked_seats]
        if invalid_seats:
            flash(f'Some selected seats are no longer available. Please choose different seats.', 'error')
            return redirect(url_for('book_event', event_id=event_id))
        
       
        ticket_price = event['ticket_categories'][ticket_type]
        total_price = ticket_price * num_tickets
        
        
        booking_id = str(uuid.uuid4())
       
        current_time = datetime.datetime.now()
        formatted_booking_time = current_time.strftime('%Y-%m-%d %H:%M:%S')
        
        
        expiration_time = datetime.datetime.now() + datetime.timedelta(seconds=PAYMENT_TIME_LIMIT_SECONDS)
        formatted_expiration_time = expiration_time.strftime('%Y-%m-%d %H:%M:%S')
        
        booking_data = {
            'user_id': session['user_id'],
            'event_id': event_id,
            'ticket_type': ticket_type,
            'num_tickets': num_tickets,
            'selected_seats': selected_seats,
            'total_price': total_price,
            'booking_date': firestore.SERVER_TIMESTAMP,
            'booking_time_display': formatted_booking_time,  
            'status': 'pending',  
            'booking_id': booking_id,
            'payment_status': 'pending',  
            'expires_at': expiration_time,  
            'expires_at_display': formatted_expiration_time  
        }
        
        # Save booking to Firestore
        db.collection('bookings').document(booking_id).set(booking_data)
        
        # Redirect directly to payment page without showing booking details first
        flash('Please complete your payment to confirm your booking', 'info')
        return redirect(url_for('process_payment', booking_id=booking_id))
    
    return render_template('booking_form.html', event=event, booked_seats=booked_seats)

# Function to generate PDF ticket
def generate_ticket_pdf(booking, event, user_email, is_cancellation=False):
    buffer = io.BytesIO()
    
    # Use custom page size for ticket-like appearance
    ticket_width = 6 * inch
    ticket_height = 8 * inch
    
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=(ticket_width, ticket_height),
        leftMargin=0.5*inch,
        rightMargin=0.5*inch,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch
    )
    
    styles = getSampleStyleSheet()
    elements = []
    
    # Create custom styles
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=18,
        alignment=1,  # Center alignment
        textColor=colors.darkblue if not is_cancellation else colors.darkred,
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Heading2'],
        fontSize=12,
        alignment=1,  # Center alignment
        textColor=colors.darkblue if not is_cancellation else colors.darkred,
        spaceAfter=6
    )
    
    info_label_style = ParagraphStyle(
        'InfoLabel',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.gray,
        fontName='Helvetica-Bold'
    )
    
    info_value_style = ParagraphStyle(
        'InfoValue',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black
    )
    
    # Add booking ID at the top with appropriate title
    title_text = "Booking Cancellation" if is_cancellation else "Booking Confirmation"
    elements.append(Paragraph(title_text, title_style))
    elements.append(Paragraph(f"Booking ID: {booking.get('booking_id', '')}", subtitle_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Create a colored background for the event title
    bg_color = colors.firebrick if is_cancellation else colors.royalblue
    event_title_data = [[Paragraph(f"<font color='white'><b>{event.get('title', '')}</b></font>", styles['Normal']),
                         Paragraph(f"<font color='white'><b>{booking.get('ticket_type', '')}</b></font>", styles['Normal'])]]
    event_title_table = Table(event_title_data, colWidths=[3.5*inch, 1.5*inch])
    event_title_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), bg_color),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('ROUNDEDCORNERS', [5, 5, 5, 5]),
    ]))
    elements.append(event_title_table)
    elements.append(Spacer(1, 0.2*inch))
    
    # Create a table for date, time and venue with icons
    date_time_venue_data = [
        [Paragraph("📅", styles['Normal']), Paragraph(event.get('date', ''), info_value_style),
         Paragraph("🕔", styles['Normal']), Paragraph(event.get('time', ''), info_value_style),
         Paragraph("📍", styles['Normal']), Paragraph(event.get('venue', ''), info_value_style)]
    ]
    date_time_venue_table = Table(date_time_venue_data, colWidths=[0.3*inch, 1.2*inch, 0.3*inch, 1*inch, 0.3*inch, 2.4*inch])
    date_time_venue_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(date_time_venue_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Create a table for ticket details
    ticket_details_data = [
        [Paragraph("Number of Tickets:", info_label_style), Paragraph(str(booking.get('num_tickets', 0)), info_value_style)],
    ]
    
    # Only show seats for non-cancelled tickets
    if not is_cancellation:
        ticket_details_data.append([Paragraph("Seats:", info_label_style), Paragraph(", ".join(booking.get('selected_seats', [])), info_value_style)])
    
    ticket_details_data.append([Paragraph("Total Price:", info_label_style), Paragraph(f"₹{booking.get('total_price', 0)}", info_value_style)])
    
    # Check if there's a discount applied
    if booking.get('discount_amount'):
        original_price = booking.get('total_price', 0) + booking.get('discount_amount', 0)
        discount_text = f"15% off (Original: ₹{original_price:.2f})"
        ticket_details_data.append([Paragraph("New User Discount:", info_label_style), Paragraph(discount_text, info_value_style)])
    
    # Set appropriate status based on cancellation
    booking_status = "Cancelled" if is_cancellation else "Confirmed"
    payment_status = "Refunded" if is_cancellation else "Completed"
    
    ticket_details_data.extend([
        [Paragraph("Booking Date:", info_label_style), Paragraph(booking.get('booking_time_display', ''), info_value_style)],
        [Paragraph("Booking Status:", info_label_style), Paragraph(booking_status, info_value_style)],
        [Paragraph("Payment Status:", info_label_style), Paragraph(payment_status, info_value_style)],
        [Paragraph("Payment Method:", info_label_style), Paragraph(booking.get('payment_method', 'Credit Card'), info_value_style)],
    ])
    
    # Add cancellation date if available
    if is_cancellation and booking.get('cancelled_at'):
        cancelled_at = booking.get('cancelled_at')
        if isinstance(cancelled_at, datetime.datetime):
            formatted_cancel_time = cancelled_at.strftime('%Y-%m-%d %H:%M:%S')
            ticket_details_data.append([Paragraph("Cancelled On:", info_label_style), Paragraph(formatted_cancel_time, info_value_style)])
    
    ticket_details_table = Table(ticket_details_data, colWidths=[1.5*inch, 3.5*inch])
    ticket_details_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 4),
        ('LINEBELOW', (0, -1), (-1, -1), 0.5, colors.lightgrey),
    ]))
    elements.append(ticket_details_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Only include QR code image for non-cancelled tickets
    if not is_cancellation:
        try:
            from reportlab.platypus import Image
            
            # Use static QR code image instead of generating one
            qr_image_path = r"D:\1ONE\New folder4\static\img\Qr.png"
            qr_image = Image(qr_image_path, width=150, height=150)
            
            # Create a table with QR code image and instructions
            qr_table_data = [
                [qr_image, 
                 Paragraph("Please present this ticket at the venue entrance.", styles["Normal"])]
            ]
            
            qr_table = Table(qr_table_data, colWidths=[2*inch, 3*inch])
            qr_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, 0), 'CENTER'),
                ('ALIGN', (1, 0), (1, 0), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('PADDING', (0, 0), (-1, -1), 10),
            ]))
            elements.append(qr_table)
        except Exception as e:
            # If QR code generation fails, continue without it
            print(f"Error generating QR code: {e}")
    else:
        # For cancelled tickets, add a cancellation notice instead of QR code
        cancellation_style = ParagraphStyle(
            'Cancellation',
            parent=styles['Normal'],
            fontSize=12,
            alignment=1,  # Center alignment
            textColor=colors.firebrick,
            fontName='Helvetica-Bold'
        )
        elements.append(Paragraph("This booking has been cancelled and is no longer valid.", cancellation_style))
    
    elements.append(Spacer(1, 0.25*inch))
    
    # Add footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        alignment=1,  # Center alignment
        textColor=colors.gray
    )
    elements.append(Paragraph(f"Ticket issued to: {user_email}", footer_style))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer

# Function to send email with PDF ticket
def send_ticket_email(booking, event, recipient_email, is_cancellation=False):
    try:
        if is_cancellation:
            subject = f"Booking Cancellation - {event['title']}"
            body = f"""Hello,

Your booking for {event['title']} has been cancelled. The booking details are attached.

If you did not request this cancellation, please contact our support team immediately.

Thank you,
Event Booking Team"""
        else:
            subject = f"Your Tickets for {event['title']}"
            body = f"""Hello,

Thank you for your booking! Your tickets for {event['title']} are attached to this email.

Event Details:
- Date: {event['date']}
- Time: {event['time']}
- Venue: {event['venue']}

Please present this e-ticket at the venue entrance.

Thank you,
Event Booking Team"""
        
        msg = Message(
            subject=subject,
            recipients=[recipient_email],
            body=body
        )
        
        # Generate and attach PDF ticket
        pdf_buffer = generate_ticket_pdf(booking, event, recipient_email, is_cancellation=is_cancellation)
        msg.attach(
            filename=f"{'cancelled_' if is_cancellation else ''}ticket_{booking.get('booking_id')}.pdf",
            content_type="application/pdf",
            data=pdf_buffer.read()
        )
        
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@app.route('/booking/<booking_id>')
@login_required
def booking_confirmation(booking_id):
    # Get booking details
    booking_ref = db.collection('bookings').document(booking_id).get()
    if not booking_ref.exists:
        flash('Booking not found', 'error')
        return redirect(url_for('dashboard'))
    
    booking = booking_ref.to_dict()
    
    # Get event details
    event_ref = db.collection('events').document(booking['event_id']).get()
    event = event_ref.to_dict()
    event['id'] = booking['event_id']
    
    return render_template('booking_confirmation.html', booking=booking, event=event)

@app.route('/process-payment/<booking_id>', methods=['GET', 'POST'])
@login_required
def process_payment(booking_id):
    # Get booking details
    booking_ref = db.collection('bookings').document(booking_id).get()
    if not booking_ref.exists:
        flash('Booking not found', 'error')
        return redirect(url_for('dashboard'))
    
    booking = booking_ref.to_dict()
    
    # Get event details
    event_ref = db.collection('events').document(booking['event_id']).get()
    if not event_ref.exists:
        flash('Event not found', 'error')
        return redirect(url_for('dashboard'))
    
    event = event_ref.to_dict()
    event['id'] = booking['event_id']
    
    # Get user's saved payment methods
    payment_methods_ref = db.collection('payment_methods').where('user_id', '==', session['user_id']).stream()
    payment_methods = []
    for method in payment_methods_ref:
        method_data = method.to_dict()
        method_data['id'] = method.id
        payment_methods.append(method_data)
    
    if request.method == 'POST':
        # In a real app, you would process payment with a payment gateway
        # For this simulation, we'll just mark the payment as completed
        
        # Check if using a saved payment method or a new card
        payment_method_id = request.form.get('payment_method')
        
        if payment_method_id and payment_method_id != 'new':
            # Using a saved payment method
            payment_method_ref = db.collection('payment_methods').document(payment_method_id).get()
            if payment_method_ref.exists:
                payment_method = payment_method_ref.to_dict()
                # Use the saved payment method details
                card_number = '************' + payment_method.get('last_four', '')
                expiry_date = payment_method.get('expiry_date', '')
                card_name = payment_method.get('card_name', '')
                billing_address = payment_method.get('billing_address', '')
                save_card = False  # Already saved
            else:
                # If payment method not found, use form data
                card_number = request.form.get('card_number')
                expiry_date = request.form.get('expiry_date')
                card_name = request.form.get('card_name')
                billing_address = request.form.get('billing_address')
                save_card = request.form.get('save_card') == 'on'
        else:
            # Using a new card
            card_number = request.form.get('card_number')
            expiry_date = request.form.get('expiry_date')
            card_name = request.form.get('card_name')
            billing_address = request.form.get('billing_address')
            save_card = request.form.get('save_card') == 'on'
        
        # Save payment method if requested
        if save_card and card_number and expiry_date and card_name:
            # Mask card number for security (only store last 4 digits)
            masked_card_number = '**** **** **** ' + card_number.replace(' ', '')[-4:]
            
            # Check if this card already exists for the user
            existing_card = False
            for method in payment_methods:
                if method.get('last_four') == card_number.replace(' ', '')[-4:]:
                    existing_card = True
                    break
            
            if not existing_card:
                # Create new payment method
                payment_method_data = {
                    'user_id': session['user_id'],
                    'card_type': 'Credit Card',  # You could detect card type based on number
                    'last_four': card_number.replace(' ', '')[-4:],
                    'masked_number': masked_card_number,
                    'expiry_date': expiry_date,
                    'card_name': card_name,
                    'billing_address': billing_address,
                    'created_at': firestore.SERVER_TIMESTAMP
                }
                
                db.collection('payment_methods').add(payment_method_data)
        
        # Store payment details with booking
        payment_info = {
            'payment_method': 'Credit Card',
            'last_four': card_number.replace(' ', '')[-4:] if card_number else '',
            'card_name': card_name
        }
        
        # Check if user is eligible for first-time booking discount
        user_ref = db.collection('users').document(session['user_id']).get()
        user_data = user_ref.to_dict()
        
        # Apply 15% discount only for user's first booking
        discount_applied = False
        
        # First check if user has any previous completed bookings
        previous_bookings = db.collection('bookings').where('user_id', '==', session['user_id']).where('payment_status', '==', 'completed').limit(1).get()
        
        # If no previous bookings found, user is eligible for first-time discount
        if len(previous_bookings) == 0 and user_data and 'created_at' in user_data:
            # Apply 15% discount for first-time booking
            original_price = booking['total_price']
            discounted_price = original_price * 0.85  # 15% discount
            booking['total_price'] = discounted_price
            discount_applied = True
            
            # Update booking with discount information
            payment_info['discount_applied'] = True
            payment_info['discount_percentage'] = 15
            payment_info['original_price'] = original_price
        
        # Update booking status
        update_data = {
            'status': 'confirmed',
            'payment_status': 'completed',
            'payment_date': firestore.SERVER_TIMESTAMP,
            'payment_info': payment_info
        }
        
        # Update total price if discount was applied
        if discount_applied:
            update_data['total_price'] = booking['total_price']
            flash('First-time booking discount of 15% applied to your booking!', 'success')
            
        db.collection('bookings').document(booking_id).update(update_data)
        
        # Update event seat availability
        # This is a simplified version - in a real app, you'd use transactions
        event['available_seats'] -= booking['num_tickets']
        db.collection('events').document(event['id']).update({
            'available_seats': event['available_seats']
        })
        
        flash('Payment successful! Your booking is now confirmed.', 'success')
        # Send ticket to user's email after successful payment
        try:
            user_email = session.get('email')
            if user_email:
                # Send PDF ticket via email
                if send_ticket_email(booking, event, user_email):
                    flash('Your tickets have been delivered to your email', 'success')
                else:
                    flash('We could not send your tickets via email. Please check your dashboard.', 'warning')
        except Exception as e:
            print(f"Error sending ticket email: {e}")
        return redirect(url_for('booking_confirmation', booking_id=booking_id))
    
    return render_template('payment_form.html', booking=booking, event=event, payment_methods=payment_methods)

@app.route('/dashboard')
@login_required
def dashboard():
    # First, cleanup any expired bookings
    cleanup_expired_bookings()
    
    # Get user's bookings - only confirmed or completed bookings, exclude pending ones
    bookings_ref = db.collection('bookings').where('user_id', '==', session['user_id']).stream()
    bookings = []
    
    for booking in bookings_ref:
        booking_data = booking.to_dict()
        
        # Skip pending bookings - they should not appear in the dashboard
        if booking_data.get('payment_status') == 'pending':
            continue
            
        booking_data['id'] = booking.id  # Add the booking ID to the data
        # Get event details for each booking
        event_ref = db.collection('events').document(booking_data['event_id']).get()
        if event_ref.exists:
            event_data = event_ref.to_dict()
            # Add the event ID to the event data
            event_data['id'] = booking_data['event_id']
            # Ensure event has a status field
            if 'status' not in event_data:
                event_data['status'] = 'upcoming'  # Default status
            booking_data['event'] = event_data
            bookings.append(booking_data)
    
    # Get user's saved payment methods
    payment_methods_ref = db.collection('payment_methods').where('user_id', '==', session['user_id']).stream()
    payment_methods = []
    for method in payment_methods_ref:
        method_data = method.to_dict()
        method_data['id'] = method.id
        payment_methods.append(method_data)
    
    # Print for debugging
    print(f"Found {len(bookings)} bookings for user {session['user_id']}")    
    return render_template('dashboard.html', bookings=bookings, payment_methods=payment_methods)

@app.route('/payment-methods')
@login_required
def payment_methods():
    # Get user's saved payment methods
    payment_methods_ref = db.collection('payment_methods').where('user_id', '==', session['user_id']).stream()
    payment_methods = []
    for method in payment_methods_ref:
        method_data = method.to_dict()
        method_data['id'] = method.id
        payment_methods.append(method_data)
    
    return render_template('payment_methods.html', payment_methods=payment_methods)

@app.route('/delete-payment-method/<method_id>', methods=['POST'])
@login_required
def delete_payment_method(method_id):
    # Get payment method
    method_ref = db.collection('payment_methods').document(method_id).get()
    if not method_ref.exists:
        flash('Payment method not found', 'error')
        return redirect(url_for('payment_methods'))
    
    # Check if this payment method belongs to the logged-in user
    method = method_ref.to_dict()
    if method['user_id'] != session['user_id']:
        flash('You do not have permission to delete this payment method', 'error')
        return redirect(url_for('payment_methods'))
    
    # Delete payment method
    db.collection('payment_methods').document(method_id).delete()
    
    flash('Payment method deleted successfully', 'success')
    return redirect(url_for('payment_methods'))

@app.route('/complete-payment/<booking_id>')
@login_required
def complete_pending_payment(booking_id):
    # Get booking details
    booking_ref = db.collection('bookings').document(booking_id).get()
    if not booking_ref.exists:
        flash('Booking not found', 'error')
        return redirect(url_for('dashboard'))
    
    booking = booking_ref.to_dict()
    
    # Check if this booking belongs to the logged-in user
    if booking['user_id'] != session['user_id']:
        flash('You do not have permission to access this booking', 'error')
        return redirect(url_for('dashboard'))
    
    # Check if payment is pending
    if booking['payment_status'] != 'pending':
        flash('This booking has already been processed', 'info')
        return redirect(url_for('booking_confirmation', booking_id=booking_id))
    
    # Redirect to payment page
    return redirect(url_for('process_payment', booking_id=booking_id))

# Admin routes
@app.route('/admin')
@admin_required
def admin_dashboard():
    # Get all events
    events_ref = db.collection('events').stream()
    events = []
    for event in events_ref:
        event_data = event.to_dict()
        event_data['id'] = event.id
        events.append(event_data)
    
    # Get booking statistics - only count confirmed and cancelled bookings (exclude pending)
    bookings_ref = db.collection('bookings').where('status', 'in', ['confirmed', 'cancelled']).stream()
    total_bookings = 0
    total_revenue = 0
    cancelled_revenue = 0
    
    for booking in bookings_ref:
        booking_data = booking.to_dict()
        total_bookings += 1
        
        # Only add to revenue if booking is confirmed/completed and not cancelled
        if booking_data.get('status') == 'cancelled':
            # Track cancelled revenue separately
            cancelled_revenue += booking_data.get('refund_amount', booking_data.get('total_price', 0))
        else:
            # Add to total revenue only for non-cancelled bookings
            total_revenue += booking_data.get('total_price', 0)
    
    return render_template('admin/dashboard.html', 
                           events=events, 
                           total_bookings=total_bookings, 
                           gross_revenue=total_revenue,
                           cancelled_revenue=cancelled_revenue)

@app.route('/admin/events/create', methods=['GET', 'POST'])
@admin_required
def create_event():
    if request.method == 'POST':
        # Get form data
        title = request.form.get('title')
        description = request.form.get('description')
        date = request.form.get('date')
        time = request.form.get('time')
        venue = request.form.get('venue')
        total_seats = int(request.form.get('total_seats'))
        status = request.form.get('status')
        
        # Process ticket categories
        ticket_categories = {}
        category_names = request.form.getlist('category_name')
        category_prices = request.form.getlist('category_price')
        
        for i in range(len(category_names)):
            ticket_categories[category_names[i]] = float(category_prices[i])
        
        # Handle poster upload
        poster_url = ''
        poster_data = ''
        if 'poster' in request.files:
            poster = request.files['poster']
            if poster.filename != '':
                try:
                    # Read file content
                    file_content = poster.read()
                    # Convert to base64 string
                    import base64
                    poster_data = base64.b64encode(file_content).decode('utf-8')
                    # Create data URL with content type
                    poster_url = f"data:{poster.content_type};base64,{poster_data}"
                    print(f"Successfully encoded image as base64")
                except Exception as e:
                    print(f"Error encoding poster: {str(e)}")
                    # Use a default image if encoding fails
                    poster_url = '/static/img/default_event.png'
                    flash(f'Error processing image: {str(e)}. Using default image instead.', 'warning')
        
        # Create event data
        event_data = {
            'title': title,
            'description': description,
            'date': date,
            'time': time,
            'venue': venue,
            'total_seats': total_seats,
            'available_seats': total_seats,
            'ticket_categories': ticket_categories,
            'poster_url': poster_url,
            'status': status,
            'is_featured': True if request.form.get('is_featured') == 'on' else False,
            'created_at': firestore.SERVER_TIMESTAMP
        }
        
        # Save to Firestore
        db.collection('events').add(event_data)
        
        flash('Event created successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/create_event.html')

@app.route('/admin/events/edit/<event_id>', methods=['GET', 'POST'])
@admin_required
def edit_event(event_id):
    # Get event details
    event_ref = db.collection('events').document(event_id).get()
    if not event_ref.exists:
        flash('Event not found', 'error')
        return redirect(url_for('admin_dashboard'))
    
    event = event_ref.to_dict()
    event['id'] = event_id
    
    if request.method == 'POST':
        # Update event data
        title = request.form.get('title')
        description = request.form.get('description')
        date = request.form.get('date')
        time = request.form.get('time')
        venue = request.form.get('venue')
        total_seats = int(request.form.get('total_seats'))
        status = request.form.get('status')
        
        # Process ticket categories
        ticket_categories = {}
        category_names = request.form.getlist('category_name')
        category_prices = request.form.getlist('category_price')
        
        for i in range(len(category_names)):
            ticket_categories[category_names[i]] = float(category_prices[i])
        
        # Handle poster upload
        poster_url = event.get('poster_url', '')
        if 'poster' in request.files:
            poster = request.files['poster']
            if poster.filename != '':
                try:
                    # Read file content
                    file_content = poster.read()
                    # Convert to base64 string
                    import base64
                    poster_data = base64.b64encode(file_content).decode('utf-8')
                    # Create data URL with content type
                    poster_url = f"data:{poster.content_type};base64,{poster_data}"
                    print(f"Successfully encoded image as base64")
                except Exception as e:
                    print(f"Error encoding poster: {str(e)}")
                    # Keep existing poster URL if encoding fails
                    flash(f'Error processing image: {str(e)}. Keeping existing image.', 'warning')
        
        # Update event data
        event_data = {
            'title': title,
            'description': description,
            'date': date,
            'time': time,
            'venue': venue,
            'total_seats': total_seats,
            'ticket_categories': ticket_categories,
            'poster_url': poster_url,
            'status': status,
            'is_featured': True if request.form.get('is_featured') == 'on' else False,
            'updated_at': firestore.SERVER_TIMESTAMP
        }
        
        # Save to Firestore
        db.collection('events').document(event_id).update(event_data)
        
        flash('Event updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/edit_event.html', event=event)

@app.route('/admin/events/delete/<event_id>', methods=['POST'])
@admin_required
def delete_event(event_id):
    # Delete event
    db.collection('events').document(event_id).delete()
    
    flash('Event deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/bookings')
@admin_required
def admin_bookings():
    # Get only confirmed and cancelled bookings (exclude pending)
    bookings_ref = db.collection('bookings').where('status', 'in', ['confirmed', 'cancelled']).stream()
    bookings = []
    
    for booking in bookings_ref:
        booking_data = booking.to_dict()
        # Get event details
        event_ref = db.collection('events').document(booking_data['event_id']).get()
        event_data = event_ref.to_dict()
        booking_data['event'] = event_data
        
        # Get user details
        user_ref = db.collection('users').document(booking_data['user_id']).get()
        user_data = user_ref.to_dict()
        booking_data['user'] = user_data
        
        # Ensure booking date is properly formatted
        if booking_data.get('booking_date'):
            # Make sure booking_date has timezone info
            booking_date = booking_data['booking_date']
            if booking_date.tzinfo is None:
                # Add UTC timezone if missing
                booking_date = booking_date.replace(tzinfo=datetime.timezone.utc)
            
            # Convert to local time for display (assuming IST which is UTC+5:30)
            local_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
            local_booking_date = booking_date.astimezone(local_tz)
            booking_data['booking_date'] = local_booking_date
            
            # Also add a formatted display string for consistent formatting
            booking_data['booking_date_display'] = local_booking_date.strftime('%Y-%m-%d %H:%M:%S')
        
        # Also handle cancelled_at date if present
        if booking_data.get('cancelled_at'):
            cancelled_at = booking_data['cancelled_at']
            if cancelled_at.tzinfo is None:
                cancelled_at = cancelled_at.replace(tzinfo=datetime.timezone.utc)
            
            # Convert to local time
            local_cancelled_at = cancelled_at.astimezone(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
            booking_data['cancelled_at'] = local_cancelled_at
            booking_data['cancelled_at_display'] = local_cancelled_at.strftime('%Y-%m-%d %H:%M:%S')
        
        bookings.append(booking_data)
    
    return render_template('admin/bookings.html', bookings=bookings)

@app.route('/api/check-seats/<event_id>', methods=['GET'])
def check_seats(event_id):
    # Get event details
    event_ref = db.collection('events').document(event_id).get()
    if not event_ref.exists:
        return jsonify({'error': 'Event not found'}), 404
    
    event = event_ref.to_dict()
    
    # Get booked seats
    bookings_ref = db.collection('bookings').where('event_id', '==', event_id).stream()
    booked_seats = []
    
    for booking in bookings_ref:
        booking_data = booking.to_dict()
        booked_seats.extend(booking_data.get('selected_seats', []))
    
    return jsonify({
        'available_seats': event.get('available_seats', 0),
        'booked_seats': booked_seats
    })

@app.route('/cancel_booking/<booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    # Get booking details
    booking_ref = db.collection('bookings').document(booking_id).get()
    if not booking_ref.exists:
        return jsonify({'success': False, 'message': 'Booking not found'}), 404
    
    booking = booking_ref.to_dict()
    
    # Check if this booking belongs to the logged-in user
    if booking['user_id'] != session['user_id']:
        return jsonify({'success': False, 'message': 'You do not have permission to cancel this booking'}), 403
    
    # Check if booking is already cancelled
    if booking.get('status') == 'cancelled':
        return jsonify({'success': False, 'message': 'This booking is already cancelled'}), 400
    
    # Get event details
    event_ref = db.collection('events').document(booking['event_id']).get()
    if not event_ref.exists:
        return jsonify({'success': False, 'message': 'Event not found'}), 404
    
    event = event_ref.to_dict()
    
    try:
        # Get the selected seats before clearing them
        selected_seats = booking.get('selected_seats', [])
        
        # Store the booking amount for revenue tracking
        cancelled_amount = booking.get('total_price', 0)
        
        # Update booking status, payment status, and clear selected seats
        db.collection('bookings').document(booking_id).update({
            'status': 'cancelled',
            'payment_status': 'refunded',  # Update payment status to refunded
            'selected_seats': [],  # Clear selected seats
            'cancelled_at': firestore.SERVER_TIMESTAMP,
            'refund_amount': cancelled_amount  # Track the refunded amount
        })
        
        # Update event seat availability - return the seats to available pool
        new_available_seats = event.get('available_seats', 0) + booking.get('num_tickets', 0)
        db.collection('events').document(booking['event_id']).update({
            'available_seats': new_available_seats
        })
        
        # Log the returned seats for debugging
        print(f"Returning seats {selected_seats} to available pool for event {booking['event_id']}")
        print(f"Cancelled booking amount: ₹{cancelled_amount} will be deducted from total revenue")
        
        # Send cancellation email with PDF
        try:
            # Get user email from database
            user_ref = db.collection('users').document(booking['user_id']).get()
            if user_ref.exists:
                user_data = user_ref.to_dict()
                user_email = user_data.get('email')
                if user_email:
                    # Send cancellation confirmation with PDF
                    send_ticket_email(booking, event, user_email, is_cancellation=True)
        except Exception as e:
            print(f"Error sending cancellation email: {e}")
        
        # In a real app, you would also handle refund processing here
        
        return jsonify({
            'success': True, 
            'message': 'Your booking has been cancelled successfully. The seats have been returned to the available pool and your payment has been marked for refund.'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error cancelling booking: {str(e)}'}), 500

@app.route('/api/check-expired-bookings', methods=['GET'])
@login_required
def check_expired_bookings():
    """API endpoint to check and cleanup expired bookings
    Returns the number of deleted bookings and their IDs"""
    # Run the cleanup function
    deleted_count = cleanup_expired_bookings()
    
    # Return the result
    return jsonify({
        'success': True,
        'deleted_count': deleted_count,
        'message': f'{deleted_count} expired bookings were removed'
    })

if __name__ == '__main__':
    app.run(debug=True)