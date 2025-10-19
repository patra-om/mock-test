"""
Paper Agent - Generates exam questions based on syllabus
"""

import json
import random
import logging
from typing import Dict, List, Any
from langchain_core.prompts import PromptTemplate
from app.config import Config

logger = logging.getLogger(__name__)

class PaperAgent:
    """Agent responsible for generating exam questions"""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt_template = PromptTemplate.from_template(
            Config.AGENT_PROMPTS['paper_agent']
        )
        
        # Sample question templates for fallback
        self.question_templates = {
            'Physics': [
                {
                    'topic': 'Mechanics',
                    'question': 'A body of mass {mass} kg is moving with velocity {velocity} m/s. What is its kinetic energy?',
                    'options': ['A) {ke1} J', 'B) {ke2} J', 'C) {ke3} J', 'D) {ke4} J'],
                    'correct': 'A',
                    'explanation': 'Kinetic energy = (1/2)mv² = (1/2) × {mass} × {velocity}² = {ke1} J'
                }
            ],
            'Mathematics': [
                {
                    'topic': 'Algebra',
                    'question': 'If x + y = {sum} and x - y = {diff}, what is the value of x?',
                    'options': ['A) {x1}', 'B) {x2}', 'C) {x3}', 'D) {x4}'],
                    'correct': 'B',
                    'explanation': 'Adding the equations: 2x = {sum} + {diff}, so x = {x2}'
                }
            ],
            'Chemistry': [
                {
                    'topic': 'Atomic Structure',
                    'question': 'What is the electronic configuration of element with atomic number {atomic_num}?',
                    'options': ['A) {config1}', 'B) {config2}', 'C) {config3}', 'D) {config4}'],
                    'correct': 'C',
                    'explanation': 'Following the Aufbau principle: {config3}'
                }
            ]
        }
    
    def generate_questions(self, syllabus_info: Dict[str, Any], num_questions: int, 
                         difficulty: str, subject_areas: List[str]) -> List[Dict[str, Any]]:
        """Generate questions based on syllabus information"""
        try:
            # Create prompt for LLM
            prompt = self.prompt_template.format(
                syllabus_info=json.dumps(syllabus_info, indent=2),
                num_questions=num_questions,
                difficulty=difficulty,
                subject_areas=subject_areas,
                negative_marking=True
            )
            
            # Get LLM response
            response = self.llm.invoke(prompt)
            
            # Parse response
            questions = self._parse_questions_response(response, syllabus_info, num_questions, subject_areas)
            
            # Ensure we have the right number of questions
            if len(questions) < num_questions:
                additional_questions = self._generate_fallback_questions(
                    syllabus_info, num_questions - len(questions), subject_areas, difficulty
                )
                questions.extend(additional_questions)
            
            return questions[:num_questions]
            
        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            return self._generate_fallback_questions(syllabus_info, num_questions, subject_areas, difficulty)
    
    def _parse_questions_response(self, response: str, syllabus_info: Dict[str, Any], 
                                num_questions: int, subject_areas: List[str]) -> List[Dict[str, Any]]:
        """Parse LLM response into structured questions"""
        questions = []
        
        try:
            # Try to extract JSON array from response
            if '[' in response and ']' in response:
                start = response.find('[')
                end = response.rfind(']') + 1
                json_str = response[start:end]
                parsed = json.loads(json_str)
                if isinstance(parsed, list):
                    for item in parsed:
                        if self._validate_question(item):
                            questions.append(item)
        except:
            pass
        
        # If parsing failed or insufficient questions, generate fallback
        if len(questions) < num_questions // 2:
            questions = self._generate_fallback_questions(
                syllabus_info, num_questions, subject_areas, 'medium'
            )
        
        return questions
    
    def _validate_question(self, question: Dict[str, Any]) -> bool:
        """Validate that a question has all required fields"""
        required_fields = ['question', 'options', 'correct_answer', 'explanation', 'topic', 'difficulty']
        return all(field in question for field in required_fields)
    
    def _generate_fallback_questions(self, syllabus_info: Dict[str, Any], num_questions: int,
                                   subject_areas: List[str], difficulty: str) -> List[Dict[str, Any]]:
        """Generate fallback questions using templates"""
        questions = []
        topics = syllabus_info.get('topics', [])
        
        # Distribute questions across topics
        questions_per_topic = max(1, num_questions // len(topics)) if topics else 1
        
        for i in range(num_questions):
            if topics:
                topic_info = topics[i % len(topics)]
                subject = topic_info.get('subject', subject_areas[0] if subject_areas else 'General')
                topic = topic_info.get('topic', 'General Knowledge')
            else:
                subject = subject_areas[0] if subject_areas else 'General'
                topic = 'General Knowledge'
            
            question = self._create_sample_question(subject, topic, difficulty, i + 1)
            questions.append(question)
        
        return questions
    
    def _create_sample_question(self, subject: str, topic: str, difficulty: str, question_num: int) -> Dict[str, Any]:
        """Create a sample question for testing purposes"""
        
        # Time estimates based on difficulty
        time_estimates = {'easy': 60, 'medium': 90, 'hard': 120}  # seconds
        
        # Sample questions by subject
        if subject == 'Physics':
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'A physics problem related to {topic}. If a force of 10 N acts on a mass of 2 kg, what is the acceleration?',
                'options': [
                    'A) 5 m/s²',
                    'B) 20 m/s²', 
                    'C) 2 m/s²',
                    'D) 0.2 m/s²'
                ],
                'correct_answer': 'A',
                'explanation': 'Using F = ma, acceleration = F/m = 10/2 = 5 m/s²',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 4,
                'negative_marks': -1
            }
        elif subject == 'Mathematics':
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'A mathematics problem on {topic}. If x² - 5x + 6 = 0, what are the values of x?',
                'options': [
                    'A) 2, 3',
                    'B) 1, 6',
                    'C) -2, -3',
                    'D) 2, -3'
                ],
                'correct_answer': 'A',
                'explanation': 'Factoring: (x-2)(x-3) = 0, so x = 2 or x = 3',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 4,
                'negative_marks': -1
            }
        elif subject == 'Chemistry':
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'A chemistry question about {topic}. What is the molecular formula of water?',
                'options': [
                    'A) H₂O',
                    'B) H₂O₂',
                    'C) OH',
                    'D) HO₂'
                ],
                'correct_answer': 'A',
                'explanation': 'Water consists of 2 hydrogen atoms and 1 oxygen atom: H₂O',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 4,
                'negative_marks': -1
            }
        elif subject == 'Biology':
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'A biology question on {topic}. Which organelle is known as the powerhouse of the cell?',
                'options': [
                    'A) Mitochondria',
                    'B) Nucleus',
                    'C) Ribosome',
                    'D) Endoplasmic Reticulum'
                ],
                'correct_answer': 'A',
                'explanation': 'Mitochondria generates ATP (energy) for cellular processes',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 4,
                'negative_marks': -1
            }
        elif 'Intelligence' in subject:
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'Logical reasoning: If A = 1, B = 2, C = 3, then CAB = ?',
                'options': [
                    'A) 312',
                    'B) 321',
                    'C) 123',
                    'D) 132'
                ],
                'correct_answer': 'A',
                'explanation': 'C=3, A=1, B=2, so CAB = 312',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 60),
                'marks': 2,
                'negative_marks': -0.5
            }
        elif 'Quantitative' in subject:
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'If 20% of a number is 50, what is 30% of the same number?',
                'options': [
                    'A) 75',
                    'B) 60',
                    'C) 90',
                    'D) 100'
                ],
                'correct_answer': 'A',
                'explanation': 'If 20% = 50, then 100% = 250, so 30% = 75',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 2,
                'negative_marks': -0.5
            }
        else:
            # General question
            return {
                'question_id': f'Q{question_num:03d}',
                'question': f'A question related to {topic} in {subject}. Sample question {question_num}.',
                'options': [
                    'A) Option A',
                    'B) Option B',
                    'C) Option C',
                    'D) Option D'
                ],
                'correct_answer': 'A',
                'explanation': f'This is a sample explanation for question {question_num}',
                'subject': subject,
                'topic': topic,
                'difficulty': difficulty,
                'estimated_time': time_estimates.get(difficulty, 90),
                'marks': 2,
                'negative_marks': -0.5
            }