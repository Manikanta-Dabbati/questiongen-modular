import os
import openai
import json

# The client will automatically read the OPENAI_API_KEY from your .env file
try:
    client = openai.OpenAI()
except openai.OpenAIError as e:
    print(f"Error initializing OpenAI client: {e}")
    client = None

def generate_mcqs_from_openai(input_content, source_type='topic', num_mcqs=5):
    """
    Generates MCQs using the OpenAI API (GPT-4o-mini).
    Returns a list of MCQ dictionaries on success, or None on failure.
    """
    if not client:
        print("OpenAI client is not initialized. Check your API key.")
        return None

    # The system prompt tells the AI how to behave and what format to use.
    system_prompt = (
        "You are an expert at creating educational multiple-choice questions (MCQs). "
        "Your response must be a valid JSON array of objects. Do not include any other text or explanations. "
        "Each object must have three keys: 'question' (string), 'options' (an array of four objects, "
        "each with 'label' and 'text' keys), and 'answer' (a string of the correct label, e.g., 'A')."
    )

    user_prompt = f"Generate {num_mcqs} high-quality MCQs on the topic: '{input_content}'."

    try:
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            # This enables OpenAI's JSON Mode for reliable JSON output
            response_format={"type": "json_object"}
        )

        # The response from the API is a JSON string within the content
        response_content = completion.choices[0].message.content
        # The JSON string itself often contains a root key, let's assume 'mcqs'
        # Or if it's just the array, we can parse it directly.
        mcqs_data = json.loads(response_content)

        # The JSON response from GPT might be a dictionary like {"mcqs": [...]}.
        # We need to extract the list. This line handles both cases.
        mcqs_list = mcqs_data if isinstance(mcqs_data, list) else mcqs_data.get("mcqs", [])

        if not mcqs_list:
            print("Error: Parsed JSON from OpenAI is empty or in an unexpected format.")
            return None

        return mcqs_list

    except openai.APIError as e:
        print(f"OpenAI API Error: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from OpenAI response: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None