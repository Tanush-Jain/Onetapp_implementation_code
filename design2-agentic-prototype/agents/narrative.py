import re
import json
import sys
from typing import List, Dict, Any
from ollama import Client

def _get_active_model(client: Client) -> str:
    """Helper to detect available local model with a fallback to nemotron-mini."""
    primary_model = "qwen2.5:3b"
    fallback_model = "nemotron-mini:latest"
    try:
        model_list = client.list()
        available_models = []
        if hasattr(model_list, 'models'):
            available_models = [m.model for m in model_list.models if hasattr(m, 'model')]
        elif isinstance(model_list, dict):
            available_models = [m.get('model') for m in model_list.get('models', []) if isinstance(m, dict)]
            
        if primary_model in available_models:
            return primary_model
        if fallback_model in available_models:
            print(f"WARNING: model '{primary_model}' is not pulled locally. Falling back to '{fallback_model}'.")
            return fallback_model
    except Exception:
        pass
    return primary_model

def extract_numbers_from_string(text: str) -> set:
    """Extracts all numbers (normalized to floats) from a string."""
    cleaned_text = text.replace(',', '')
    # Match digits, decimals, possibly with negative sign
    raw_numbers = re.findall(r'-?\d+(?:\.\d+)?', cleaned_text)
    results = set()
    for num in raw_numbers:
        try:
            results.add(float(num))
        except ValueError:
            pass
    return results

def extract_numbers_from_json(data: Any) -> set:
    """Recursively extracts all numbers (normalized to floats) from JSON values."""
    results = set()
    if isinstance(data, dict):
        for v in data.values():
            results.update(extract_numbers_from_json(v))
    elif isinstance(data, list):
        for item in data:
            results.update(extract_numbers_from_json(item))
    elif isinstance(data, (int, float)):
        results.add(float(data))
    elif isinstance(data, str):
        results.update(extract_numbers_from_string(data))
    return results

def synthesize(question: str, specialist_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Synthesizes a 2-4 sentence narrative response from the query specialist results.
    Runs a mechanical traceability check on the generated response.
    """
    client = Client(timeout=120.0)
    model = _get_active_model(client)
    
    # Format the specialist results for the prompt
    formatted_results = json.dumps(specialist_results, indent=2)
    
    # Prompt construction
    prompt = f"""You are a narrative business analyst summarizing results from database queries.
Your task is to write a 2-4 sentence summary answering the user's question based strictly on the JSON data provided.

USER QUESTION:
"{question}"

JSON DATA:
{formatted_results}

INSTRUCTIONS:
1. Write a clear, professional summary in 2 to 4 sentences.
2. Use ONLY the exact numbers present in the JSON above.
3. If any task result contains "status": "error", you MUST explicitly say that part of the question could not be answered and mention the error message.
4. Do NOT estimate, invent, or round numbers beyond what is explicitly given in the JSON.
5. Provide ONLY the final summary text. No markdown blocks, introductory preambles, or conversational filler.
"""

    try:
        response = client.generate(
            model=model,
            prompt=prompt,
            options={"temperature": 0.3}  # Prose generation temperature
        )
        prose_response = response.get("response", "").strip()
    except Exception as e:
        prose_response = f"Error generating narrative: {e}"

    # Mechanical Traceability Check
    # 1. Extract source numbers
    source_numbers = extract_numbers_from_json(specialist_results)
    
    # 2. Extract and check prose numbers
    # We find the raw tokens in the prose (including sign and optional %)
    prose_tokens = re.findall(r'-?\d+(?:\.\d+)?%?', prose_response.replace(',', ''))
    
    unsourced_numbers = []
    for token in prose_tokens:
        clean_token = token.rstrip('%')
        try:
            val = float(clean_token)
            if val not in source_numbers:
                unsourced_numbers.append(token)
        except ValueError:
            pass
            
    # De-duplicate unsourced list
    unsourced_numbers = sorted(list(set(unsourced_numbers)))
    
    passed = len(unsourced_numbers) == 0
    
    return {
        "answer": prose_response,
        "traceability_check": {
            "passed": passed,
            "unsourced_numbers": unsourced_numbers
        },
        "source_results": specialist_results
    }
