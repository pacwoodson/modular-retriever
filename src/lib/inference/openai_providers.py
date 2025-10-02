import os

from openai import OpenAI

from dotenv import load_dotenv
load_dotenv()

def get_provider(provider_name, args: dict[str, str] = {}) -> OpenAI:
    if provider_name == 'openrouter':
        return OpenAI(
                base_url=os.getenv('OPENROUTER_BASE_URL'),
                api_key=os.getenv('OPENROUTER_API_KEY'),
            )
    elif provider_name == 'openai':
        return OpenAI(
                api_key=os.getenv('OPENAI_API_KEY'), 
            )
    elif provider_name == 'ollama':
        return OpenAI(
                base_url="http://localhost:11434/v1",
                api_key="ollama", 
            )
    elif provider_name == 'llama.cpp':
        return OpenAI(
                base_url=args.get('base_url', os.getenv('LLAMA_CPP_BASE_URL')),
                api_key=os.getenv('LLAMA_CPP_API_KEY'), 
            )
    elif provider_name == 'huggingface':
        return OpenAI(
                base_url="https://api-inference.huggingface.co/v1/",
                api_key=os.getenv('HF_INFERENCE_API_KEY'), 
            )
    else:
        raise ValueError(f"Provider {provider_name} not found")


