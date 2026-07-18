import sys
import ollama
from ollama import Client, ResponseError

def main():
    # Set request timeout to 120 seconds
    client = Client(timeout=120.0)
    
    primary_model = "qwen2.5:3b"
    fallback_model = "nemotron-mini:latest"
    
    available_models = []
    try:
        model_list = client.list()
        # Handle different potential formats returned by client.list() (dict or ListResponse object)
        if hasattr(model_list, 'models'):
            available_models = [m.model for m in model_list.models if hasattr(m, 'model')]
        elif isinstance(model_list, dict):
            available_models = [m.get('model') for m in model_list.get('models', []) if isinstance(m, dict)]
    except Exception as e:
        print(f"Error checking available models from Ollama: {e}", file=sys.stderr)
        # If listing fails, we assume we want to try the primary model
        available_models = []

    print(f"Available local models: {available_models}")

    # Fallback logic: if qwen2.5:3b is not pulled locally, fall back to model="nemotron-mini:latest"
    # and note this explicitly in a printed warning — do NOT silently swap models.
    target_model = primary_model
    if primary_model not in available_models and len(available_models) > 0:
        if fallback_model in available_models:
            print("=====================================================================")
            print(f"WARNING: Primary model '{primary_model}' is not pulled locally.")
            print(f"Falling back to documented fallback model: '{fallback_model}'.")
            print("=====================================================================")
            target_model = fallback_model
        else:
            print("=====================================================================")
            print(f"WARNING: Neither primary model '{primary_model}' nor fallback '{fallback_model}'")
            print("was detected in the local Ollama list. Trying the primary model anyway.")
            print("=====================================================================")
            target_model = primary_model

    print(f"Selected model: {target_model}")
    print("Querying local Ollama with prompt: 'Reply with exactly the word: PONG'")

    try:
        # Request with timeout 120 is handled by the Client(timeout=120.0) initialization.
        response = client.chat(
            model=target_model,
            messages=[
                {
                    'role': 'user',
                    'content': 'Reply with exactly the word: PONG',
                },
            ]
        )
        print("\n--- Raw Response ---")
        print(response)
        print("--------------------")
        
        # Extract and print message content
        if hasattr(response, 'message') and hasattr(response.message, 'content'):
            content = response.message.content
        elif isinstance(response, dict):
            content = response.get('message', {}).get('content', '')
        else:
            content = str(response)

        if content is None:
            content = ""

        print(f"\nResponse text content: {content.strip()}")
        
    except ResponseError as e:
        print(f"Ollama ResponseError: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
