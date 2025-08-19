import firebase_admin
from firebase_admin import credentials, firestore
import datetime
import os
import time

if not firebase_admin._apps:
    
    cred = credentials.Certificate(r"D:\New folder11\serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'storageBucket': 'payroll-pro-222.firebasestorage.app'
    })


db = firestore.client()


PAYMENT_TIME_LIMIT_SECONDS = 120  

def cleanup_pending_bookings():
    """Check for pending bookings that have exceeded the payment time limit and delete them"""
    print(f"Starting cleanup of pending bookings at {datetime.datetime.now()}")
    
    
    cutoff_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=PAYMENT_TIME_LIMIT_SECONDS)
    
    
    pending_bookings_ref = db.collection('bookings').where('payment_status', '==', 'pending').stream()
    
    deleted_count = 0
    for booking_doc in pending_bookings_ref:
        booking = booking_doc.to_dict()
        booking_id = booking_doc.id
        
        booking_time = booking.get('booking_date')
        
        
        if not booking_time:
            print(f"Booking {booking_id} has no booking_date, skipping")
            continue
        
        
        if booking_time.tzinfo is None:
            booking_time = booking_time.replace(tzinfo=datetime.timezone.utc)
        
        
        if booking_time < cutoff_time:
            try:
                
                event_id = booking.get('event_id')
                event_ref = db.collection('events').document(event_id).get()
                
                if event_ref.exists:
                    event = event_ref.to_dict()
                    
                    
                    num_tickets = booking.get('num_tickets', 0)
                    new_available_seats = event.get('available_seats', 0) + num_tickets
                    
                    
                    db.collection('events').document(event_id).update({
                        'available_seats': new_available_seats
                    })
                    
                    print(f"Updated event {event_id} available seats to {new_available_seats}")
                
                
                db.collection('bookings').document(booking_id).delete()
                deleted_count += 1
                print(f"Deleted expired booking {booking_id} created at {booking_time}")
                
            except Exception as e:
                print(f"Error processing booking {booking_id}: {str(e)}")
    
    print(f"Cleanup completed. Deleted {deleted_count} expired bookings.")


if __name__ == "__main__":
    cleanup_pending_bookings()