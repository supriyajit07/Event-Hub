@app.route('/cancel_booking/<booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    # Get booking details
    booking_ref = db.collection('bookings').document(booking_id).get()
    if not booking_ref.exists:
        return jsonify({'success': False, 'message': 'Booking not found'}), 404
    
    booking = booking_ref.to_dict()
    
   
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
        
        db.collection('bookings').document(booking_id).update({
            'status': 'cancelled',
            'cancelled_at': firestore.SERVER_TIMESTAMP
        })
        
       
        new_available_seats = event.get('available_seats', 0) + booking.get('num_tickets', 0)
        db.collection('events').document(booking['event_id']).update({
            'available_seats': new_available_seats
        })
        

        
        return jsonify({
            'success': True, 
            'message': 'Your booking has been cancelled successfully. Any applicable refund will be processed according to our refund policy.'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error cancelling booking: {str(e)}'}), 500