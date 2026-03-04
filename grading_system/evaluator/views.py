import json
import os
import io
from PIL import Image
# Import the new library for handling PDFs
from pdf2image import convert_from_bytes 
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Exam, ExamQuestion, FullExamSubmission
from google import genai
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

# --- Pydantic Schemas (Unchanged) ---
class QuestionEvaluation(BaseModel):
    question_number: int = Field(description="The number of the question being graded.")
    extracted_text: str = Field(description="The text extracted from the images for THIS specific question.")
    score: float = Field(description="Score based on the rubric.")
    feedback: str = Field(description="Feedback for this specific answer.")

class FullExamResult(BaseModel):
    total_score: float = Field(description="The sum of all individual question scores.")
    evaluations: list[QuestionEvaluation] = Field(description="List of individual question evaluations.")

# ==========================================
# NEW HELPER FUNCTION: Handle PDFs & Images
# ==========================================
def process_uploaded_files(uploaded_files):
    """
    Takes a list of uploaded Django File objects (images or PDFs).
    Returns a flat list of PIL Image objects ready for Gemini.
    """
    final_pil_images = []
    errors = []

    for f in uploaded_files:
        try:
            # Read file content into memory
            file_content = f.read()
            
            # Check if it's a PDF based on content type or extension
            if f.content_type == 'application/pdf' or f.name.lower().endswith('.pdf'):
                # Convert PDF content to a list of PIL Images (one per page)
                # fmt="jpeg" and dpi=200 ensure good quality for handwriting reading
                pdf_pages = convert_from_bytes(file_content, fmt="jpeg", dpi=200)
                final_pil_images.extend(pdf_pages)
                print(f"Processed PDF: {f.name}, extracted {len(pdf_pages)} pages.")
            else:
                # It's a regular image (JPG, PNG, etc.)
                img = Image.open(io.BytesIO(file_content))
                final_pil_images.append(img)
                print(f"Processed Image: {f.name}")
                
        except Exception as e:
            errors.append(f"Failed to process file {f.name}: {str(e)}")

    return final_pil_images, errors


# --- AI Function (Updated to accept processed PIL images) ---
def grade_full_exam_with_gemini(pil_images_list, exam_obj):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key: return None, "Missing GEMINI_API_KEY"
    if not pil_images_list: return None, "No valid images to process."

    try:
        client = genai.Client(api_key=api_key) 
    except Exception as e:
        return None, str(e)

    # Compile the full exam rubric
    questions = exam_obj.questions.all()
    full_rubric = []
    for q in questions:
        full_rubric.append({
            "question_number": q.question_number,
            "question_text": q.question_text,
            "total_marks": q.total_marks,
            "acceptable_answers": q.acceptable_answers,
            "rubric": q.rubric
        })

    prompt = f"""
    You are an expert examiner grading a student's full exam answer sheet.
    Attached are images representing the pages of the student's answer sheet. 
    Below is the JSON rubric for the exam.
    
    Task: Read handwritten pages, map answers to question numbers, grade strictly against the rubric.
    If a question is skipped, score 0.
    
    Full Exam Rubric (JSON):
    {json.dumps(full_rubric, indent=2)}
    """
    
    # Combine images and prompt
    contents_payload = pil_images_list + [prompt]

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contents_payload, 
            config={ 'response_mime_type': 'application/json', 'response_schema': FullExamResult, 'temperature': 0.0 }
        )
        return response.parsed, None
    except Exception as e:
        return None, str(e)


# --- Endpoints ---

@csrf_exempt
def create_full_exam(request):
    # (This function remains unchanged from previous versions)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            exam = Exam.objects.create(title=data.get('title', 'Untitled Exam'))
            for q_data in data.get('questions', []):
                ExamQuestion.objects.create(
                    exam=exam,
                    question_number=q_data['question_number'],
                    question_text=q_data['question_text'],
                    total_marks=q_data['total_marks'],
                    acceptable_answers=q_data.get('acceptable_answers', []),
                    rubric=q_data.get('rubric', [])
                )
            return JsonResponse({"message": "Exam created successfully", "exam_id": exam.id}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "POST method required"}, status=405)

@csrf_exempt
def submit_full_exam(request):
    """UPDATED POST endpoint to handle PDFs and Images."""
    if request.method == 'POST':
        student_name = request.POST.get('student_name')
        exam_id = request.POST.get('exam_id')
        uploaded_files = request.FILES.getlist('answer_images') 

        if not all([student_name, exam_id]) or len(uploaded_files) == 0:
            return JsonResponse({"error": "Missing fields or files"}, status=400)

        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return JsonResponse({"error": "Exam not found"}, status=404)

        # --- NEW STEP: Process PDFs and Images uniformally ---
        pil_images, file_errors = process_uploaded_files(uploaded_files)
        
        if file_errors:
             # If some files failed, report back (or you could choose to proceed with partial data)
             return JsonResponse({"error": "File processing error", "details": file_errors}, status=400)

        # Send the processed PIL images to Gemini
        evaluation_result, error = grade_full_exam_with_gemini(pil_images, exam)
        
        if error:
            return JsonResponse({"error": f"AI Processing failed: {error}"}, status=500)

        # Save to database
        submission = FullExamSubmission.objects.create(
            student_name=student_name,
            exam=exam,
            total_score=evaluation_result.total_score,
            detailed_results=[eval.model_dump() for eval in evaluation_result.evaluations] 
        )

        return JsonResponse({
            "message": "Full Exam Graded",
            "total_score": submission.total_score,
            "detailed_results": submission.detailed_results
        }, status=200)

    return JsonResponse({"error": "POST required"}, status=405)