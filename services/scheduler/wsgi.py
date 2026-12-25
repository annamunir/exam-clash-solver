from app import TimetableStore, create_app, wait_for_database

store = TimetableStore()
wait_for_database(store)
app = create_app(store)
