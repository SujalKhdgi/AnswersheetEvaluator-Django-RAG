import json
import os
from PIL import Image
from google import genai
from pydantic import BaseModel, Field

# 1. Output Schema
class EvaluationResult(BaseModel):
    extracted_text: str = Field(description="The exact handwritten text you read from the image.")
    score: float = Field(description="The final score out of the total marks.")
    feedback: str = Field(description="Detailed explanation of what was correct, missing, and why marks were deducted.")

# 2. Hardcoded Rubric for Testing
rubric_data = {
    "question": "What is the primary function of a database index?",
    "total_marks": 5,
    "acceptable_answers": ["It speeds up data retrieval operations on a database table."],
    "rubric": [{"criterion": "Mentions speeding up retrieval or search queries", "marks": 5}]
}

def test_vision_evaluator(image_path):
    print(f"Loading image from {image_path}...")
    try:
        student_image = Image.open(image_path)
    except FileNotFoundError:
        print("Error: Could not find the image file. Please add 'test_answer.jpg' to this folder.")
        return

    client = genai.Client(api_key="AIzaSyDdG_kdCgkB98QFuP8pFGXmDAO-JWNRjCc")
    
    prompt = f"""
    You are a strict examiner grading a handwritten exam.
    Step 1: Read the handwritten text in the provided image. If there are multiple answers, only extract the text answering the question below.
    Step 2: Evaluate that extracted answer strictly against the Grading Rubric.
    
    Grading Rubric (JSON): {json.dumps(rubric_data)}
    """
    
    print("Sending image to Gemini for reading and grading...")
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[student_image, prompt],
        config={
            'response_mime_type': 'application/json',
            'response_schema': EvaluationResult,
            'temperature': 0.0
        }
    )
    
    result = response.parsed
    print("\n--- RESULTS ---")
    print(f"Extracted Text: {result.extracted_text}")
    print(f"Score: {result.score} / {rubric_data['total_marks']}")
    print(f"Feedback: {result.feedback}")

if __name__ == "__main__":
    test_vision_evaluator(r"F:\project\Answer_Evaluator\Gemini_Generated_Image_kk4ug4kk4ug4kk4u.png")