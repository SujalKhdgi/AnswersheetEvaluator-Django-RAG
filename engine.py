import json
import os
from google import genai
from pydantic import BaseModel, Field

# ---------------------------------------------------------
# 1. Define the Structured Output Schema
# ---------------------------------------------------------
class EvaluationResult(BaseModel):
    score: float = Field(description="The final score out of the total marks.")
    feedback: str = Field(description="Detailed explanation of what was correct, missing, and why marks were deducted. Address the student directly.")
    missed_concepts: list[str] = Field(description="A list of specific concepts from the acceptable_answers that the student missed.")

# ---------------------------------------------------------
# 2. Initialize Gemini Client
# ---------------------------------------------------------
# The client automatically picks up the GEMINI_API_KEY environment variable.
try:
    client = genai.Client(api_key="AIzaSyDdG_kdCgkB98QFuP8pFGXmDAO-JWNRjCc")
except Exception as e:
    print(f"Error initializing client. Did you set GEMINI_API_KEY? Details: {e}")
    exit(1)

# ---------------------------------------------------------
# 3. Core Evaluation Function
# ---------------------------------------------------------
def evaluate_student_answer(student_answer: str, rubric_data: dict) -> EvaluationResult:
    """Passes the rubric and student answer to Gemini for structured evaluation."""
    
    prompt = f"""
    You are a strict, fair, and highly accurate examiner grading a student's answer.
    
    Here is the Grading Rubric and the list of Acceptable Answers (in JSON format):
    {json.dumps(rubric_data, indent=2)}
    
    Student's Answer:
    "{student_answer}"
    
    Evaluate the student's answer strictly against the acceptable answers and the rubric.
    Do not give marks for concepts not mentioned in the rubric.
    """
    
    print("Sending to Gemini for evaluation...")
    
    try:
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt,
            config={
                'response_mime_type': 'application/json',
                'response_schema': EvaluationResult, 
                'temperature': 0.0 # 0.0 forces strict, non-creative grading
            }
        )
        # response.parsed contains the data structured exactly like EvaluationResult
        return response.parsed
        
    except Exception as e:
        print(f"Error during API call: {e}")
        return None

# ---------------------------------------------------------
# 4. Main Execution
# ---------------------------------------------------------
if __name__ == "__main__":
    # Path to the JSON file we created in Step 2
    json_file_path = "rubric.json"
    
    # Load the JSON rules
    try:
        with open(json_file_path, 'r') as file:
            rubric_json = json.load(file)
            print(f"Successfully loaded rubric for Question: '{rubric_json.get('question')}'")
    except FileNotFoundError:
        print(f"Error: Could not find the file at '{json_file_path}'. Make sure it's in the same folder as this script.")
        exit(1)
    except json.JSONDecodeError:
        print("Error: The file is not a valid JSON format.")
        exit(1)

    # --- Test Case 1: Partially Correct Answer ---
    print("\n--- Testing Student Answer ---")
    student_input = "A load balancer takes incoming traffic and sends it to different servers."
    
    print(f"Student wrote: '{student_input}'\n")
    
    result = evaluate_student_answer(student_input, rubric_json)
    
    if result:
        print("\n--- Evaluation Results ---")
        print(f"Score: {result.score} / {rubric_json['total_marks']}")
        print(f"Feedback: {result.feedback}")
        print(f"Missed Concepts: {result.missed_concepts}")