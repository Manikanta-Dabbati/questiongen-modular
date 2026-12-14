import requests
import json
import re # Import the regular expression module

OLLAMA_API_URL = "http://localhost:11434/api/generate"

def generate_mcqs_from_ollama(input_content, source_type='topic', num_mcqs=5):
    json_format_instructions = (
        "You must respond with only a valid JSON array of objects. Do not include any other text, explanations, or markdown formatting. "
        "Each object in the array must have three keys: 'question' (a string), "
        "'options' (an array of four objects, each with 'label' and 'text' keys), "
        "and 'answer' (a string containing the correct label, e.g., 'A')."
    )
    
    prompt = (
        f"Generate {num_mcqs} high-quality, distinct multiple-choice questions (MCQs) on the topic: '{input_content}'. "
        f"{json_format_instructions}"
    )

    payload = {
        "model": "llama3",
        "prompt": prompt,
        "stream": False
    }

    raw_response = ""
    try:
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=300) 
        response.raise_for_status()

        response_data = response.json()
        raw_response = response_data.get("response", "")

        # --- NEW LOGIC TO EXTRACT JSON ---
        # Find the JSON array within the raw response text
        json_match = re.search(r'\[.*\]', raw_response, re.DOTALL)
        
        if not json_match:
            print("Error: Could not find a JSON array in the Ollama response.")
            print(f"Raw response was: {raw_response}")
            return None

        # Extract the matched JSON string
        json_string = json_match.group(0)
        mcqs = json.loads(json_string)
        # --- END OF NEW LOGIC ---

        if not isinstance(mcqs, list) or len(mcqs) == 0:
            print("Error: Parsed JSON is not a valid list of MCQs.")
            return None
        
        return mcqs

    except requests.exceptions.RequestException as e:
        print(f"Error connecting to Ollama server: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from Ollama response: {e}")
        print(f"Raw response was: {raw_response}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None