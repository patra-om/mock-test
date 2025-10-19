#!/usr/bin/env python3
"""
Pymock MVP - AI Mock Exam Platform
Main application entry point
"""

import os
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

from app.config import Config
from agents.workflow import create_exam_workflow
from database.mongodb import MongoDBClient
from services.cache_service import CacheService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def create_app():
    """Create and configure Flask app"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Enable CORS
    CORS(app)
    
    # Initialize services
    db_client = MongoDBClient()
    cache_service = CacheService()
    
    # Create workflow
    workflow = create_exam_workflow()
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        try:
            # Check database connection
            db_status = db_client.health_check()
            
            # Check cache connection
            cache_status = cache_service.health_check()
            
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.utcnow().isoformat(),
                'services': {
                    'database': 'up' if db_status else 'down',
                    'cache': 'up' if cache_status else 'down'
                }
            }), 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 500
        
    @app.route('/exam/<token>', methods=['GET'])
    def get_exam_by_token(token):
        """Retrieve exam parameters via secure token (for chat-generated links)"""
        try:
            exam_params = cache_service.validate_secure_token(token)
            if not exam_params:
                return jsonify({'error': 'Invalid or expired token'}), 404

            # Generate the actual exam (you might want to cache this result too)
            result = workflow.invoke(exam_params)
            exam_id = db_client.store_exam(result['exam'])

            return jsonify({
                'exam_id': str(exam_id),
                'exam': result['exam'],
                'message': 'Exam generated from chat request'
            }), 200

        except Exception as e:
            logger.error(f"Error fetching exam by token {token}: {e}")
            return jsonify({'error': str(e)}), 500
        
    @app.route('/api/exam/<exam_id>', methods=['GET'])
    def get_exam(exam_id):
        """Get exam details (with cache)"""
        try:
            # Try cache first
            cached_exam = cache_service.get_cached_exam(exam_id)
            if cached_exam:
                logger.debug(f"Cache hit for exam {exam_id}")
                return jsonify(cached_exam), 200

            # Fallback to DB
            exam = db_client.get_exam(exam_id)
            if not exam:
                return jsonify({'error': 'Exam not found'}), 404

            # Cache it for next time
            cache_service.cache_exam(exam_id, exam)

            return jsonify(exam), 200

        except Exception as e:
            logger.error(f"Error fetching exam: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/exam/generate', methods=['POST'])
    def generate_exam():
        """Generate a new mock exam"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['exam_type', 'subject_areas', 'difficulty', 'duration']
            for field in required_fields:
                if field not in data:
                    return jsonify({'error': f'Missing required field: {field}'}), 400
            
            # Execute workflow
            result = workflow.invoke({
                'exam_type': data['exam_type'],
                'subject_areas': data['subject_areas'],
                'difficulty': data['difficulty'],
                'duration': data['duration'],
                'num_questions': data.get('num_questions', 50),
                'negative_marking': data.get('negative_marking', True)
            })
            
            # Store in database
            exam_id = db_client.store_exam(result['exam'])
            
            return jsonify({
                'exam_id': str(exam_id),
                'exam': result['exam'],
                'syllabus_info': result.get('syllabus_info', {}),
                'generation_time': result.get('generation_time', 0)
            }), 201
            
        except Exception as e:
            logger.error(f"Error generating exam: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/exam/<exam_id>/submit', methods=['POST'])
    def submit_exam(exam_id):
        """Submit exam answers and get feedback"""
        try:
            data = request.get_json()
            
            if 'answers' not in data:
                return jsonify({'error': 'Missing answers'}), 400
            
            # Get exam from database
            exam = db_client.get_exam(exam_id)
            if not exam:
                return jsonify({'error': 'Exam not found'}), 404
            
            # Process submission with feedback workflow
            feedback_result = workflow.invoke({
                'exam': exam,
                'answers': data['answers'],
                'time_taken': data.get('time_taken', {}),
                'generate_feedback': True
            })
            
            # Store submission
            submission_id = db_client.store_submission(
                exam_id, data['answers'], feedback_result
            )
            
            return jsonify({
                'submission_id': str(submission_id),
                'feedback': feedback_result['feedback'],
                'performance': feedback_result['performance']
            }), 200
            
        except Exception as e:
            logger.error(f"Error submitting exam: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/exam/<exam_id>', methods=['GET'])
    def get_exam(exam_id):
        """Get exam details"""
        try:
            exam = db_client.get_exam(exam_id)
            if not exam:
                return jsonify({'error': 'Exam not found'}), 404
            
            return jsonify(exam), 200
            
        except Exception as e:
            logger.error(f"Error fetching exam: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/feedback/<submission_id>', methods=['GET'])
    def get_feedback(submission_id):
        """Get detailed feedback for a submission"""
        try:
            feedback = db_client.get_feedback(submission_id)
            if not feedback:
                return jsonify({'error': 'Feedback not found'}), 404
            
            return jsonify(feedback), 200
            
        except Exception as e:
            logger.error(f"Error fetching feedback: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/chat/generate-exam', methods=['POST'])
    def chat_generate_exam():
        """Chat-based exam generation (for WhatsApp/Telegram integration)"""
        try:
            data = request.get_json()
            
            if 'message' not in data:
                return jsonify({'error': 'Missing message'}), 400
            
            # Parse natural language request using workflow
            result = workflow.invoke({
                'chat_message': data['message'],
                'user_id': data.get('user_id'),
                'parse_intent': True
            })
            
            if result['intent'] == 'generate_exam':
                # Generate secure link for exam
                exam_token = cache_service.create_secure_token(result['exam_params'])
                
                return jsonify({
                    'response': f"Mock exam ready! Take your {result['exam_params']['exam_type']} exam here:",
                    'exam_url': f"/exam/{exam_token}",
                    'expires_in': '24 hours'
                }), 200
            else:
                return jsonify({
                    'response': result.get('response', 'Sorry, I didn\'t understand that request.')
                }), 200
                
        except Exception as e:
            logger.error(f"Error in chat generation: {e}")
            return jsonify({'error': str(e)}), 500

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({'error': 'Internal server error'}), 500

    return app

if __name__ == '__main__':
    # Ensure logs directory exists
    os.makedirs('logs', exist_ok=True)
    
    # Create and run app
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)