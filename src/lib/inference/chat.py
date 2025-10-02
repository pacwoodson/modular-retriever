from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama.chat_models import ChatOllama
from lib.inference.openai_providers import get_provider

default_provider_langchain = ChatOllama(
    model = "llama3.2",
)
default_provider_openai = get_provider('openrouter')
default_model_openai = "gpt-4o"

def chat_openai(
    user_message, 
    system_message,
    client = default_provider_openai, 
    model = default_model_openai, 
    seed = None,
    response_format=None,
):
    result = client.chat.completions.create(
        extra_headers={
            "HTTP-Referer": "localhost",
            "X-Title": "kpath-search",
        },
        model=model,
        response_format=response_format,
        seed=seed,
        messages=[
            {
                "role": "system",
                "content": system_message,
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
    )

    if hasattr(result, 'error') and result.error:
        raise Exception("Error instructing simple", result.error)

    #print(result)
    
    message = result.choices[0].message

    return message.content

def chat_langchain(input, system, llm = default_provider_langchain):
  prompt = ChatPromptTemplate.from_messages(
      [
          (
              "system",
              system,
          ),
          ("human", "{input}"),
      ]
  )

  chain = prompt | llm
  res = chain.invoke(
      {
          "input": input,
      }
  )

  return res.content


def chat_transformers(model, tokenizer, messages = None, prompt = None, input = None):
    if messages is None:
        messages = [
            {
                "role": "user",
                "content": input
            }
        ]

    if prompt is None:
        prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_bos=True,
            add_generation_prompt=True
        )
    
    inputs = tokenizer(prompt, return_tensors="pt")
    outputs = model.generate(
        **inputs,
        max_new_tokens=512,
        temperature=0.7,
        do_sample=True
    )
    
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    #assistant_response = response.split("<|assistant|>")[-1].strip()
    
    return response
