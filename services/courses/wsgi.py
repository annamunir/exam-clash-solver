from app import CourseStore, create_app, wait_for_database

store = CourseStore()
wait_for_database(store)
app = create_app(store)
