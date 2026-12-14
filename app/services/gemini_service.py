import os
import google.generativeai as genai
import json
import re

def generate_mcqs_from_ai(input_content, source_type='text', num_mcqs=5):
    """
    Connects to the Gemini API to generate MCQs.
    This function is independent of Flask and returns the generated MCQs list on success, 
    or None on failure.
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.")
        return None

    try:
        genai.configure(api_key=gemini_api_key)
    except Exception as e:
        print(f"Error configuring Gemini API: {e}")
        return None

    # Using a modern, stable model name
    model = genai.GenerativeModel('gemini-1.5-pro-latest')
    
    prompt = ""
    # The prompt is carefully constructed to request a specific JSON format
    json_format_instructions = (
        "Format the output as a JSON array of objects. "
        "Each object must have three keys: 'question' (a string), "
        "'options' (an array of four objects, each with 'label' and 'text' keys), "
        "and 'answer' (a string containing the correct label, e.g., 'A'). "
        "Respond ONLY with the raw JSON array, without any markdown formatting (like ```json), "
        "introductory text, or explanations."
    )

    if source_type in ['text', 'file']:
        prompt = (
            f"Given the following text, generate {num_mcqs} multiple-choice questions (MCQs). "
            f"{json_format_instructions}\n\n"
            f"Text: {input_content}"
        )
    elif source_type == 'topic':
        prompt = (
            f"Generate {num_mcqs} high-quality, distinct, and plausible multiple-choice questions (MCQs) "
            f"on the topic: '{input_content}'. {json_format_instructions}"
        )
    else:
        print(f"Error: Unknown source_type for generation: {source_type}")
        return None

    raw_response_text = ""
    try:
        response = model.generate_content(prompt)
        raw_response_text = response.text.strip()
        
        # Clean potential markdown formatting from the response
        if raw_response_text.startswith("```json"):
            raw_response_text = raw_response_text[7:]
        if raw_response_text.endswith("```"):
            raw_response_text = raw_response_text[:-3]
        
        # Parse the cleaned string into a Python list
        mcqs = json.loads(raw_response_text.strip())

        # Validate the structure of the returned data
        if not isinstance(mcqs, list):
            raise ValueError("AI response was not a JSON array.")
        
        for i, mcq in enumerate(mcqs):
            if not all(k in mcq for k in ['question', 'options', 'answer']):
                raise ValueError(f"Generated MCQ #{i+1} is missing required fields.")
            if not isinstance(mcq['options'], list) or len(mcq['options']) != 4:
                raise ValueError(f"Generated MCQ #{i+1} does not have exactly 4 options.")
        
        return mcqs
        
    except json.JSONDecodeError as e:
        print(f"JSON Decode Error: Failed to parse AI response. Error: {e}")
        print(f"Raw Response Text was:\n---\n{raw_response_text}\n---")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during Gemini MCQ generation: {e}")
        return None