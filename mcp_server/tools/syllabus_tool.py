from database.mongodb import MongoDBClient  # reuse your existing code!
import logging

logger = logging.getLogger(__name__)
db = MongoDBClient()  # or pass URI via env

def get_syllabus(exam_type: str) -> dict:
    """
    Fetch syllabus structure from DB
    """
    syllabus = db.get_syllabus(exam_type)  # you need to implement this in MongoDBClient
    if not syllabus:
        return {"error": f"Syllabus for {exam_type} not found"}
    return syllabus