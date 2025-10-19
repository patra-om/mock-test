import os
from typing import Dict, Any

class Config:
    """Application configuration"""

    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
    MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://mcp-server:8080")
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Database settings
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/pymock')
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
    
    # Ollama settings
    OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
    MODEL_NAME = os.getenv('MODEL_NAME', 'gemma2:2b')
    
    # Application settings
    MAX_QUESTIONS_PER_EXAM = int(os.getenv('MAX_QUESTIONS_PER_EXAM', '100'))
    DEFAULT_EXAM_DURATION = int(os.getenv('DEFAULT_EXAM_DURATION', '180'))  # minutes
    SECURE_TOKEN_EXPIRY = int(os.getenv('SECURE_TOKEN_EXPIRY', '86400'))  # 24 hours
    
    # Exam types configuration
    EXAM_TYPES = {
        'NEET': {
            'subjects': ['Physics', 'Chemistry', 'Biology'],
            'duration': 180,
            'total_questions': 180,
            'negative_marking': True,
            'sections': {
                'Physics': {'questions': 45, 'marks_per_question': 4},
                'Chemistry': {'questions': 45, 'marks_per_question': 4},
                'Biology': {'questions': 90, 'marks_per_question': 4}
            }
        },
        'JEE_MAIN': {
            'subjects': ['Mathematics', 'Physics', 'Chemistry'],
            'duration': 180,
            'total_questions': 90,
            'negative_marking': True,
            'sections': {
                'Mathematics': {'questions': 30, 'marks_per_question': 4},
                'Physics': {'questions': 30, 'marks_per_question': 4},
                'Chemistry': {'questions': 30, 'marks_per_question': 4}
            }
        },
        'SSC_CGL': {
            'subjects': ['General Intelligence', 'General Awareness', 'Quantitative Aptitude', 'English Comprehension'],
            'duration': 60,
            'total_questions': 100,
            'negative_marking': True,
            'sections': {
                'General Intelligence': {'questions': 25, 'marks_per_question': 2},
                'General Awareness': {'questions': 25, 'marks_per_question': 2},
                'Quantitative Aptitude': {'questions': 25, 'marks_per_question': 2},
                'English Comprehension': {'questions': 25, 'marks_per_question': 2}
            }
        }
    }
    
    # Difficulty levels
    DIFFICULTY_LEVELS = {
        'easy': {'weight': 0.3, 'description': 'Basic concepts and direct applications'},
        'medium': {'weight': 0.5, 'description': 'Moderate complexity with some analysis'},
        'hard': {'weight': 0.2, 'description': 'Complex problems requiring deep understanding'}
    }
    
    # Agent prompts and templates
    AGENT_PROMPTS = {
        'syllabus_agent': """
        You are a Syllabus Agent responsible for analyzing exam syllabi and topic weights.
        
        For the exam type: {exam_type}
        
        Please provide:
        1. Latest syllabus topics with weightage
        2. Important subtopics for each main topic
        3. Difficulty distribution recommendations
        4. Time allocation per topic
        
        Return as structured JSON.
        """,
        
        'paper_agent': """
        You are a Paper Generation Agent responsible for creating exam questions.
        
        Based on the syllabus: {syllabus_info}
        
        Generate {num_questions} questions with:
        - Difficulty: {difficulty}
        - Subject areas: {subject_areas}
        - Include negative marking: {negative_marking}
        
        Each question should have:
        - Question text
        - 4 options (A, B, C, D)
        - Correct answer
        - Explanation
        - Topic/subtopic
        - Difficulty level
        - Estimated time to solve
        
        Return as structured JSON array.
        """,
        
        'feedback_agent': """
        You are a Feedback Agent responsible for analyzing performance and generating improvement plans.
        
        Based on:
        - Exam: {exam}
        - Student answers: {answers}
        - Time taken: {time_taken}
        
        Provide:
        1. Overall performance summary
        2. Topic-wise analysis with strengths/weaknesses
        3. Time management analysis
        4. Fast Track plan (quick wins, 2-4 weeks)
        5. Deep Mastery plan (comprehensive, 8-12 weeks)
        6. Hour estimates for each plan
        7. Priority topics to focus on
        
        Return as structured JSON.
        """
    }

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    
class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SECRET_KEY = os.getenv('SECRET_KEY')  # Must be set in production

# Configuration mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}