import firebase_admin
from firebase_admin import credentials, firestore
import datetime
import uuid
import os

if not firebase_admin._apps:

    cred = credentials.Certificate(r"D:\New folder11\serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'storageBucket': 'payroll-pro-22.firebasestorage.app'
    })

db = firestore.client()

featured_events = [
    {
        'title': 'Annual Jazz Night',
        'description': 'Experience an unforgettable evening of smooth jazz with world-renowned musicians in an intimate setting. Enjoy signature cocktails and gourmet appetizers while listening to the best jazz performers.',
        'date': '2025-08-25',
        'time': '7:30 PM',
        'venue': 'Blue Note Jazz Club, New York',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Standard': 120.00,
            'Premium': 200.00,
            'VIP Table': 350.00
        },
        'poster_url': '/static/img/zazzNight.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'music',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
    {
        'title': 'International Film Festival',
        'description': 'A celebration of cinema featuring award-winning films from around the world. Attend screenings, Q&A sessions with directors and actors, and exclusive premiere parties.',
        'date': '2025-09-15',
        'time': '10:00 AM',
        'venue': 'Grand Theater, Los Angeles',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Day Pass': 50.00,
            'Weekend Pass': 120.00,
            'Festival Pass': 250.00

        },
        'poster_url': '/static/img/IntNationalFi.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'film',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
    {
        'title': 'Startup Innovation Summit',
        'description': 'Connect with investors, entrepreneurs, and industry experts at this premier startup event. Pitch your ideas, attend workshops, and network with potential partners and mentors.',
        'date': '2025-10-05',
        'time': '9:00 AM',
        'venue': 'Tech Hub, San Francisco',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Entrepreneur': 150.00,
            'Investor': 300.00,
            'Corporate': 500.00
        },
        'poster_url': '/static/img/startup.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'business',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
    {
        'title': 'Mindfulness & Meditation Retreat',
        'description': 'A transformative weekend retreat focused on mindfulness practices, guided meditation, yoga, and stress reduction techniques. Recharge and find balance in a peaceful natural environment.',
        'date': '2025-12-08',
        'time': '3:00 PM',
        'venue': 'Serenity Retreat Center, Vermont',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Day Pass': 95.00,
            'Weekend Pass': 250.00,
            'Private Accommodation': 450.00
        },
        'poster_url': '/static/img/mindfullnessand medi.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'wellness',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
    {
    'title': 'AutoTech Expo 2025',
    'description': 'Join us for an exhilarating showcase of the latest cars, concept vehicles, and cutting-edge automotive technology. Witness live unveilings on stage, explore electric and autonomous innovations, and interact with top engineers and car designers.',
    'date': '2025-09-15',
    'time': '11:00 AM',
    'venue': 'Innovation Arena, Los Angeles',
    'total_seats': 100,
    'available_seats': 100,
    'ticket_categories': {
        'General Admission': 150.00,
        'Tech Access': 250.00,
        'VIP Lounge': 400.00
    },
    'poster_url': '/static/img/autoTechExpo.png',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'automotive',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
    },
    {
    'title': 'Global Gaming Expo',
    'description': 'The ultimate gaming convention featuring the latest video games, VR experiences, esports tournaments, and exclusive previews from top developers. Meet gaming celebrities and test upcoming releases before they hit the market.',
    'date': '2025-11-20',
    'time': '10:00 AM',
    'venue': 'Gaming Arena, Mumbai',
    'total_seats': 100,
    'available_seats': 100,
    'ticket_categories': {
        'Standard Access': 150.00,
        'Gamer Pass': 350.00,
        'VIP Experience': 500.00
    },
    'poster_url': '/static/img/gaming.png',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'gaming',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'Science & Technology Fair',
        'description': 'A family-friendly event showcasing scientific innovations, interactive exhibits, and hands-on experiments. Learn about space exploration, robotics, environmental science, and more through engaging demonstrations and talks by leading scientists.',
        'date': '2025-07-10',
        'time': '9:30 AM',
        'venue': 'Science Museum, Washington DC',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Child (5-12)': 150.00,
            'Adult': 250.00,
            'Family Pack (4 tickets)': 600.00
        },
        'poster_url': '/static/img/science and tech.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'education',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'International Dance Championship',
        'description': 'Witness spectacular performances from elite dancers competing in various styles including ballet, contemporary, hip-hop, ballroom, and traditional cultural dances. This prestigious competition attracts talent from over 30 countries.',
        'date': '2025-08-18',
        'time': '5:00 PM',
        'venue': 'Performing Arts Center, London',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'General Seating': 100.00,
            'Premium Seating': 200.00,
            'VIP Package': 350.00
        },
        'poster_url': '/static/img/internationalDance.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'dance',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'Food Masterclass Series',
        'description': 'Learn cooking techniques from Michelin-starred chefs in this exclusive masterclass series. Each session focuses on different cuisines and includes hands-on cooking, tasting, and take-home recipes.',
        'date': '2025-09-05',
        'time': '11:00 AM',
        'venue': ' Kitchen Studio, Mumbai',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Full Series': 150.00,
            'Single Session': 400.00,
            'Three-Session Package': 700.00
        },
        'poster_url': '/static/img/kitchen master.png',
        'poster_dimensions': {'width': 800, 'height': 700},
        'status': 'upcoming',
        'category': 'food',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'Summer Music Festival',
        'description': 'Join us for a weekend of amazing music performances featuring top artists from around the world. This annual festival brings together music lovers for an unforgettable experience with multiple stages, food vendors, and activities for all ages.',
        'date': '2025-06-24',
        'time': '5:00 PM',
        'venue': 'City Park, New York',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Normal': 100.00,
            'VIP': 350.00,
            'Premium': 200.00
        },
        'poster_url': '/static/img/summer music.png',
        'poster_dimensions': {'width': 800, 'height': 450},
        'status': 'upcoming',
        'category': 'music',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'Photography Workshop',
        'description': 'Learn professional photography techniques from industry experts. This hands-on workshop covers composition, lighting, editing, and more. Perfect for beginners and intermediate photographers looking to enhance their skills.',
        'date': '2025-12-15',
        'time': '10:00 AM',
        'venue': 'Creative Studio, Seattle',
        'total_seats': 50,
        'available_seats': 50,
        'ticket_categories': {
            'Basic': 120.00,
            'Premium (includes equipment rental)': 200.00,
            'VIP (includes 1-on-1 session)': 350.00
        },
        'poster_url': '/static/img/photography.png',
        'poster_dimensions': {'width': 800, 'height': 450},
        'status': 'upcoming',
        'category': 'Photography',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
        {
        'title': 'Artificial Intelligence Conference',
        'description': 'Explore the future of AI with leading researchers and industry pioneers. Attend keynote speeches, panel discussions, and interactive demos showcasing the latest advancements in artificial intelligence and machine learning.',
        'date': '2025-06-10',
        'time': '9:00 AM',
        'venue': 'Tech Center, Austin',
        'total_seats': 100,
        'available_seats': 100,
        'ticket_categories': {
            'Academic': 150.00,
            'Professional': 300.00,
            'Enterprise': 500.00
        },
        'poster_url': '/static/img/ai.png',
        'poster_dimensions': {'width': 800, 'height': 450},
        'status': 'upcoming',
        'category': 'tech',
        'is_featured': True,
        'created_at': firestore.SERVER_TIMESTAMP
    },
    {
    'title': 'Eco Living Fair',
    'description': 'A green event promoting sustainable living, eco-products, workshops, and talks from environmental experts.',
    'date': '2025-07-18',
    'time': '11:00 AM',
    'venue': 'Green Park, Pune',
    'total_seats': 150,
    'available_seats': 150,
    'ticket_categories': {
        'Basic Entry': 50.00,
        'Green Supporter': 150.00,
        'Sustainability VIP': 300.00
    },
    'poster_url': '/static/img/eco_fair.jpeg',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'environment',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
},
{
    'title': 'Indie Film Fest',
    'description': 'Showcasing independent films from around the globe, meet filmmakers and enjoy screenings with Q&A sessions.',
    'date': '2025-12-01',
    'time': '05:00 PM',
    'venue': 'Cinema Lounge, Chennai',
    'total_seats': 100,
    'available_seats': 100,
    'ticket_categories': {
        'Film Fan': 180.00,
        'All Screenings': 400.00,
        'Cinephile VIP': 650.00
    },
    'poster_url': '/static/img/indie_film.jpeg',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'film',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
},
{
    'title': 'Fashion & Trends Expo',
    'description': 'Experience the latest fashion trends with runway shows, designer meet-ups, and styling workshops.',
    'date': '2025-10-15',
    'time': '02:00 PM',
    'venue': 'Fashion Pavilion, Delhi',
    'total_seats': 100,
    'available_seats': 100,
    'ticket_categories': {
        'Runway Access': 300.00,
        'Styling Pass': 500.00,
        'Fashion Elite': 800.00
    },
    'poster_url': '/static/img/fashion_expo.jpeg',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'fashion',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
},
{
    'title': 'Artistry Unleashed',
    'description': 'A vibrant art exhibition featuring contemporary artworks, live painting sessions, sculpture displays, and interactive installations by renowned and emerging artists.',
    'date': '2025-11-30',
    'time': '11:00 AM',
    'venue': 'Kala Academy, Panaji, Goa',
    'total_seats': 100,
    'available_seats': 100,
    'ticket_categories': {
        'Art Explorer': 100.00,
        'Gallery Pass': 250.00,
        'Curator Access': 400.00
    },
    'poster_url': '/static/img/arts.png',
    'poster_dimensions': {'width': 800, 'height': 700},
    'status': 'upcoming',
    'category': 'arts',
    'is_featured': True,
    'created_at': firestore.SERVER_TIMESTAMP
},
]

for event in featured_events:

    event_id = str(uuid.uuid4())

    db.collection('events').document(event_id).set(event)
    print(f"Added featured event: {event['title']}")

print("\nAll featured events have been added to the database.")
print("You can now view them on the Featured Events page.")