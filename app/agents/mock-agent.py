"""
Mock Agent - Assembles complete mock exams
"""

import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from app.config import Config

logger = logging.getLogger(__name__)

class MockAgent:
    """Agent responsible for assembling complete mock exams"""
    
    def __init__(self):
        pass
    
    def assemble_exam(self, exam_type: str, questions: List[Dict[str, Any]], 
                     duration: int, negative_marking: bool, subject_areas: List[str]) -> Dict[str, Any]:
        """Assemble complete mock exam from generated questions"""
        try:
            exam_id = str(uuid.uuid4())
            creation_time = datetime.utcnow()
            
            # Get exam configuration
            exam_config = Config.EXAM_TYPES.get(exam_type, {})
            
            # Organize questions by subject/section
            sections = self._organize_questions_by_section(questions, exam_config, subject_areas)
            
            # Calculate total marks and time distribution
            total_marks = sum(q.get('marks', 4) for q in questions)
            total_questions = len(questions)
            
            # Create exam structure
            exam = {
                'exam_id': exam_id,
                'exam_type': exam_type,
                'title': f'{exam_type.replace("_", " ")} Mock Test',
                'description': f'Full-length mock test for {exam_type} preparation',
                
                # Timing and structure
                'duration': duration,  # minutes
                'total_questions': total_questions,
                'total_marks': total_marks,
                
                # Exam rules
                'negative_marking': negative_marking,
                'negative_marks_ratio': -0.25,  # -1 mark for every 4 positive marks
                'marking_scheme': {
                    'correct': 4,
                    'incorrect': -1,
                    'unattempted': 0
                },
                
                # Sections
                'sections': sections,
                'section_order': list(sections.keys()),
                
                # Questions
                'questions': {q['question_id']: q for q in questions},
                'question_order': [q['question_id'] for q in questions],
                
                # Navigation rules
                'allow_section_switching': True,
                'allow_question_review': True,
                'show_timer': True,
                'auto_submit': True,
                
                # Metadata
                'created_at': creation_time.isoformat(),
                'expires_at': (creation_time + timedelta(days=7)).isoformat(),
                'language': 'en',  # Default to English
                'difficulty_distribution': self._calculate_difficulty_distribution(questions),
                'topic_distribution': self._calculate_topic_distribution(questions),
                
                # Status
                'status': 'active',
                'version': '1.0'
            }
            
            logger.info(f"Assembled exam {exam_id} with {total_questions} questions across {len(sections)} sections")
            return exam
            
        except Exception as e:
            logger.error(f"Error assembling exam: {e}")
            raise
    
    def _organize_questions_by_section(self, questions: List[Dict[str, Any]], 
                                     exam_config: Dict[str, Any], subject_areas: List[str]) -> Dict[str, Any]:
        """Organize questions into sections based on exam configuration"""
        sections = {}
        
        # Get section configuration from exam config
        section_config = exam_config.get('sections', {})
        
        if section_config:
            # Use predefined sections
            for section_name, config in section_config.items():
                sections[section_name] = {
                    'name': section_name,
                    'questions': [],
                    'duration': config.get('duration', 60),  # minutes
                    'max_questions': config.get('questions', 30),
                    'marks_per_question': config.get('marks_per_question', 4),
                    'instructions': f'This section contains questions from {section_name}. Choose the best answer for each question.'
                }
        else:
            # Create sections based on subjects
            for subject in subject_areas:
                sections[subject] = {
                    'name': subject,
                    'questions': [],
                    'duration': 60,  # Default 60 minutes per section
                    'max_questions': 50,
                    'marks_per_question': 4,
                    'instructions': f'This section contains questions from {subject}. Choose the best answer for each question.'
                }
        
        # Distribute questions to sections
        for question in questions:
            subject = question.get('subject', 'General')
            
            # Find appropriate section
            section_key = None
            for key in sections.keys():
                if subject == key or subject in key or key in subject:
                    section_key = key
                    break
            
            # If no specific section found, use first available
            if not section_key:
                section_key = list(sections.keys())[0]
            
            sections[section_key]['questions'].append(question['question_id'])
        
        # Update section statistics
        for section_name, section in sections.items():
            section['total_questions'] = len(section['questions'])
            section['total_marks'] = section['total_questions'] * section['marks_per_question']
        
        return sections
    
    def _calculate_difficulty_distribution(self, questions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate difficulty distribution of questions"""
        difficulty_counts = {'easy': 0, 'medium': 0, 'hard': 0}
        
        for question in questions:
            difficulty = question.get('difficulty', 'medium')
            if difficulty in difficulty_counts:
                difficulty_counts[difficulty] += 1
        
        total = len(questions)
        return {
            'counts': difficulty_counts,
            'percentages': {
                level: (count / total * 100) if total > 0 else 0 
                for level, count in difficulty_counts.items()
            }
        }
    
    def _calculate_topic_distribution(self, questions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate topic-wise distribution of questions"""
        topic_counts = {}
        
        for question in questions:
            topic = question.get('topic', 'Unknown')
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
        
        return {
            'counts': topic_counts,
            'total_topics': len(topic_counts)
        }
    
    def create_exam_session(self, exam: Dict[str, Any], student_id: str = None) -> Dict[str, Any]:
        """Create an exam session for a student"""
        session_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        session = {
            'session_id': session_id,
            'exam_id': exam['exam_id'],
            'student_id': student_id or 'anonymous',
            
            # Timing
            'start_time': start_time.isoformat(),
            'end_time': (start_time + timedelta(minutes=exam['duration'])).isoformat(),
            'time_remaining': exam['duration'] * 60,  # in seconds
            
            # Progress tracking
            'current_section': exam['section_order'][0] if exam['section_order'] else None,
            'current_question': 0,
            'attempted_questions': [],
            'marked_for_review': [],
            'section_times': {section: 0 for section in exam['section_order']},
            'question_times': {},
            
            # Responses
            'responses': {},
            'status': 'in_progress',
            
            # Security
            'browser_lock': False,
            'tab_switches': 0,
            'suspicious_activity': []
        }
        
        return session