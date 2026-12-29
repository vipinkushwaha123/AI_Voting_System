"""Creates a fresh, empty database. Safe to run again."""
from database import initialize_database, initialize_registration_requests
from add_voter_photo_column import add_voter_photo_column
from add_candidate_system import add_candidate_system
from update_candidate_system import update_candidate_system

initialize_database()
add_voter_photo_column()
initialize_registration_requests()
add_candidate_system()
update_candidate_system()
