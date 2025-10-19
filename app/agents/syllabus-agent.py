"""
Syllabus Agent - Analyzes exam syllabi and provides topic weights
"""

import json
import logging
import requests
import json
from typing import Dict, List, Any
from langchain_core.prompts import PromptTemplate
from app.config import Config

logger = logging.getLogger(__name__)

class SyllabusAgent:
    """Agent responsible for syllabus analysis and topic weight determination"""
    
    def __init__(self, llm):
        self.llm = llm
        self.prompt_template = PromptTemplate.from_template(
            Config.AGENT_PROMPTS['syllabus_agent']
        )

    def fetch_syllabus_via_mcp(exam_type: str) -> dict:
        """Fetch syllabus using MCP tool call"""
        response = requests.post(
            "http://mcp-server:8080/tools",
            json={
                "tools": [
                    {
                        "name": "get_syllabus",
                        "arguments": {"exam_type": exam_type}
                    }
                ]
            }
        )
        result = response.json()["tool_results"][0]["content"]
        return json.loads(result)
    
    def analyze_syllabus(self, exam_type: str, subject_areas: List[str]) -> Dict[str, Any]:
        """Analyze syllabus for given exam type and subjects"""
        try:
            # Get exam configuration
            exam_config = Config.EXAM_TYPES.get(exam_type, {})
            
            # Generate prompt
            prompt = self.prompt_template.format(exam_type=exam_type)
            
            # Get LLM response
            response = self.llm.invoke(prompt)
            
            # Parse response and create structured syllabus info
            syllabus_info = self._parse_syllabus_response(response, exam_type, subject_areas)
            
            return syllabus_info
            
        except Exception as e:
            logger.error(f"Error in syllabus analysis: {e}")
            return self._get_fallback_syllabus(exam_type, subject_areas)
    
    def _parse_syllabus_response(self, response: str, exam_type: str, subject_areas: List[str]) -> Dict[str, Any]:
        """Parse LLM response into structured syllabus information"""
        try:
            # Try to extract JSON from response
            if '{' in response and '}' in response:
                start = response.find('{')
                end = response.rfind('}') + 1
                json_str = response[start:end]
                parsed = json.loads(json_str)
                if isinstance(parsed, dict):
                    return parsed
        except:
            pass
        
        # Fallback to structured parsing
        return self._get_fallback_syllabus(exam_type, subject_areas)
    
    def _get_fallback_syllabus(self, exam_type: str, subject_areas: List[str]) -> Dict[str, Any]:
        """Provide fallback syllabus structure when LLM parsing fails"""
        
        # Predefined topic structures for major exams
        syllabi = {
            'NEET': {
                'Physics': {
                    'Mechanics': {'weight': 0.25, 'difficulty': 'medium'},
                    'Thermodynamics': {'weight': 0.15, 'difficulty': 'hard'},
                    'Electromagnetism': {'weight': 0.25, 'difficulty': 'hard'},
                    'Optics': {'weight': 0.15, 'difficulty': 'medium'},
                    'Modern Physics': {'weight': 0.20, 'difficulty': 'hard'}
                },
                'Chemistry': {
                    'Physical Chemistry': {'weight': 0.35, 'difficulty': 'hard'},
                    'Inorganic Chemistry': {'weight': 0.30, 'difficulty': 'medium'},
                    'Organic Chemistry': {'weight': 0.35, 'difficulty': 'hard'}
                },
                'Biology': {
                    'Cell Biology': {'weight': 0.20, 'difficulty': 'medium'},
                    'Genetics': {'weight': 0.20, 'difficulty': 'hard'},
                    'Ecology': {'weight': 0.15, 'difficulty': 'easy'},
                    'Human Physiology': {'weight': 0.25, 'difficulty': 'medium'},
                    'Plant Physiology': {'weight': 0.20, 'difficulty': 'medium'}
                }
            },
            'JEE_MAIN': {
                'Mathematics': {
                    'Algebra': {'weight': 0.30, 'difficulty': 'medium'},
                    'Calculus': {'weight': 0.35, 'difficulty': 'hard'},
                    'Coordinate Geometry': {'weight': 0.20, 'difficulty': 'medium'},
                    'Trigonometry': {'weight': 0.15, 'difficulty': 'easy'}
                },
                'Physics': {
                    'Mechanics': {'weight': 0.30, 'difficulty': 'medium'},
                    'Electromagnetism': {'weight': 0.25, 'difficulty': 'hard'},
                    'Thermodynamics': {'weight': 0.15, 'difficulty': 'hard'},
                    'Modern Physics': {'weight': 0.20, 'difficulty': 'hard'},
                    'Optics': {'weight': 0.10, 'difficulty': 'medium'}
                },
                'Chemistry': {
                    'Physical Chemistry': {'weight': 0.40, 'difficulty': 'hard'},
                    'Inorganic Chemistry': {'weight': 0.30, 'difficulty': 'medium'},
                    'Organic Chemistry': {'weight': 0.30, 'difficulty': 'hard'}
                }
            },
            'SSC_CGL': {
                'General Intelligence': {
                    'Analogies': {'weight': 0.20, 'difficulty': 'easy'},
                    'Series': {'weight': 0.20, 'difficulty': 'medium'},
                    'Coding-Decoding': {'weight': 0.15, 'difficulty': 'medium'},
                    'Blood Relations': {'weight': 0.15, 'difficulty': 'easy'},
                    'Logical Reasoning': {'weight': 0.30, 'difficulty': 'medium'}
                },
                'General Awareness': {
                    'History': {'weight': 0.25, 'difficulty': 'medium'},
                    'Geography': {'weight': 0.20, 'difficulty': 'easy'},
                    'Polity': {'weight': 0.20, 'difficulty': 'medium'},
                    'Economics': {'weight': 0.15, 'difficulty': 'hard'},
                    'Current Affairs': {'weight': 0.20, 'difficulty': 'medium'}
                },
                'Quantitative Aptitude': {
                    'Arithmetic': {'weight': 0.40, 'difficulty': 'medium'},
                    'Algebra': {'weight': 0.25, 'difficulty': 'hard'},
                    'Geometry': {'weight': 0.20, 'difficulty': 'medium'},
                    'Trigonometry': {'weight': 0.15, 'difficulty': 'hard'}
                },
                'English Comprehension': {
                    'Reading Comprehension': {'weight': 0.30, 'difficulty': 'medium'},
                    'Grammar': {'weight': 0.25, 'difficulty': 'easy'},
                    'Vocabulary': {'weight': 0.25, 'difficulty': 'medium'},
                    'Sentence Correction': {'weight': 0.20, 'difficulty': 'medium'}
                }
            }
        }
        
        # Get syllabus for exam type
        exam_syllabus = syllabi.get(exam_type, {})
        
        # Filter by requested subject areas
        filtered_syllabus = {}
        for subject in subject_areas:
            if subject in exam_syllabus:
                filtered_syllabus[subject] = exam_syllabus[subject]
        
        # Create structured response
        topics = []
        for subject, subject_topics in filtered_syllabus.items():
            for topic, info in subject_topics.items():
                topics.append({
                    'subject': subject,
                    'topic': topic,
                    'weight': info['weight'],
                    'difficulty': info['difficulty'],
                    'estimated_questions': max(1, int(info['weight'] * 20))  # Rough estimate
                })
        
        return {
            'exam_type': exam_type,
            'subjects': subject_areas,
            'topics': topics,
            'total_topics': len(topics),
            'difficulty_distribution': {
                'easy': len([t for t in topics if t['difficulty'] == 'easy']),
                'medium': len([t for t in topics if t['difficulty'] == 'medium']),
                'hard': len([t for t in topics if t['difficulty'] == 'hard'])
            },
            'recommended_time_per_topic': {
                topic['topic']: max(1, int(topic['weight'] * 60))  # Minutes
                for topic in topics
            }
        }