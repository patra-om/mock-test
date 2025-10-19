"""
MongoDB Database Client for Pymock
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from bson import ObjectId
from app.config import Config

logger = logging.getLogger(__name__)

class MongoDBClient:
    """MongoDB client for Pymock application"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self._connect()
    
    def _connect(self):
        """Connect to MongoDB"""
        try:
            self.client = MongoClient(
                Config.MONGODB_URI,
                serverSelectionTimeoutMS=5000
            )
            
            # Test connection
            self.client.admin.command('ping')
            
            # Get database
            db_name = Config.MONGODB_URI.split('/')[-1].split('?')[0]
            self.db = self.client[db_name]
            
            logger.info("Successfully connected to MongoDB")
            
            # Create indexes
            self._create_indexes()
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def _create_indexes(self):
        """Create database indexes for better performance"""
        try:
            # Exams collection indexes
            self.db.exams.create_index("exam_id", unique=True)
            self.db.exams.create_index("exam_type")
            self.db.exams.create_index("created_at")
            
            # Submissions collection indexes
            self.db.submissions.create_index("submission_id", unique=True)
            self.db.submissions.create_index("exam_id")
            self.db.submissions.create_index("student_id")
            self.db.submissions.create_index("submitted_at")
            
            # Feedback collection indexes
            self.db.feedback.create_index("submission_id")
            self.db.feedback.create_index("exam_id")
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
    
    def health_check(self) -> bool:
        """Check database connection health"""
        try:
            self.client.admin.command('ping')
            return True
        except:
            return False
    
    def store_exam(self, exam: Dict[str, Any]) -> str:
        """Store a generated exam"""
        try:
            # Add metadata
            exam['stored_at'] = datetime.utcnow()
            exam['status'] = 'active'
            
            # Insert into database
            result = self.db.exams.insert_one(exam)
            
            logger.info(f"Stored exam {exam['exam_id']} with ID {result.inserted_id}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Error storing exam: {e}")
            raise
    
    def get_exam(self, exam_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve an exam by ID"""
        try:
            # Try ObjectId first, then exam_id field
            query = None
            if ObjectId.is_valid(exam_id):
                query = {"_id": ObjectId(exam_id)}
            else:
                query = {"exam_id": exam_id}
            
            exam = self.db.exams.find_one(query)
            
            if exam:
                # Convert ObjectId to string
                exam['_id'] = str(exam['_id'])
                logger.info(f"Retrieved exam {exam.get('exam_id', exam_id)}")
                return exam
            
            logger.warning(f"Exam {exam_id} not found")
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving exam: {e}")
            return None
    
    def store_submission(self, exam_id: str, answers: Dict[str, str], 
                        feedback_result: Dict[str, Any]) -> str:
        """Store exam submission and feedback"""
        try:
            submission_id = f"sub_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{exam_id[:8]}"
            
            submission = {
                'submission_id': submission_id,
                'exam_id': exam_id,
                'student_id': feedback_result.get('student_id', 'anonymous'),
                'answers': answers,
                'feedback': feedback_result.get('feedback', {}),
                'performance': feedback_result.get('performance', {}),
                'submitted_at': datetime.utcnow(),
                'status': 'completed'
            }
            
            # Store submission
            result = self.db.submissions.insert_one(submission)
            
            # Store detailed feedback separately
            feedback_doc = {
                'submission_id': submission_id,
                'exam_id': exam_id,
                'feedback': feedback_result.get('feedback', {}),
                'performance': feedback_result.get('performance', {}),
                'generated_at': datetime.utcnow()
            }
            
            self.db.feedback.insert_one(feedback_doc)
            
            logger.info(f"Stored submission {submission_id}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Error storing submission: {e}")
            raise
    
    def get_submission(self, submission_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a submission by ID"""
        try:
            query = None
            if ObjectId.is_valid(submission_id):
                query = {"_id": ObjectId(submission_id)}
            else:
                query = {"submission_id": submission_id}
            
            submission = self.db.submissions.find_one(query)
            
            if submission:
                submission['_id'] = str(submission['_id'])
                return submission
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving submission: {e}")
            return None
    
    def get_feedback(self, submission_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve feedback for a submission"""
        try:
            feedback = self.db.feedback.find_one({"submission_id": submission_id})
            
            if feedback:
                feedback['_id'] = str(feedback['_id'])
                return feedback
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving feedback: {e}")
            return None
    
    def get_student_exams(self, student_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get exams taken by a student"""
        try:
            submissions = list(self.db.submissions.find(
                {"student_id": student_id}
            ).sort("submitted_at", -1).limit(limit))
            
            # Convert ObjectIds to strings
            for submission in submissions:
                submission['_id'] = str(submission['_id'])
            
            return submissions
            
        except Exception as e:
            logger.error(f"Error retrieving student exams: {e}")
            return []
    
    def get_exam_statistics(self, exam_id: str) -> Dict[str, Any]:
        """Get statistics for an exam"""
        try:
            # Count total submissions
            total_submissions = self.db.submissions.count_documents({"exam_id": exam_id})
            
            # Get average performance
            pipeline = [
                {"$match": {"exam_id": exam_id}},
                {"$group": {
                    "_id": None,
                    "avg_score": {"$avg": "$performance.overall.score_percentage"},
                    "avg_accuracy": {"$avg": "$performance.overall.accuracy"},
                    "avg_time": {"$avg": "$performance.total_time_spent"}
                }}
            ]
            
            avg_stats = list(self.db.submissions.aggregate(pipeline))
            
            stats = {
                'exam_id': exam_id,
                'total_submissions': total_submissions,
                'average_score': avg_stats[0]['avg_score'] if avg_stats else 0,
                'average_accuracy': avg_stats[0]['avg_accuracy'] if avg_stats else 0,
                'average_time': avg_stats[0]['avg_time'] if avg_stats else 0
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error retrieving exam statistics: {e}")
            return {}
    
    def search_exams(self, exam_type: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Search for exams with filters"""
        try:
            query = {"status": "active"}
            
            if exam_type:
                query["exam_type"] = exam_type
            
            exams = list(self.db.exams.find(query).sort("created_at", -1).limit(limit))
            
            # Convert ObjectIds to strings
            for exam in exams:
                exam['_id'] = str(exam['_id'])
            
            return exams
            
        except Exception as e:
            logger.error(f"Error searching exams: {e}")
            return []
    
    def update_exam_status(self, exam_id: str, status: str) -> bool:
        """Update exam status"""
        try:
            result = self.db.exams.update_one(
                {"exam_id": exam_id},
                {"$set": {"status": status, "updated_at": datetime.utcnow()}}
            )
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error updating exam status: {e}")
            return False
    
    def cleanup_expired_exams(self) -> int:
        """Remove expired exams"""
        try:
            current_time = datetime.utcnow()
            
            # Find and delete expired exams
            result = self.db.exams.delete_many({
                "expires_at": {"$lt": current_time.isoformat()},
                "status": "active"
            })
            
            logger.info(f"Cleaned up {result.deleted_count} expired exams")
            return result.deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired exams: {e}")
            return 0
    
    def close(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Closed MongoDB connection")