import json
from lib.inference.chat import chat_openai
from lib.inference.openai_providers import get_provider
from jsonschema import validate
    
class Structurer:
    def __init__(
        self, 
        response_model = None,
        json_schema = None, 
        response_example = None, 
        instructions = None, 
        instruct_model = "openai/gpt-4o",
        provider = 'openrouter',
        example_query = None,
    ):
        if response_model is None and json_schema is None:
            raise Exception("Either response_model or json_schema must be provided")
        if json_schema is not None:
            validate(response_example, json_schema)

        self.response_model = response_model
        self.json_schema = json_schema
        self.response_example = response_example
        self.instructions = instructions

        self.instruct_model = instruct_model
        self.client = get_provider(provider)

    def generate_system_message(
        self,
    ):
        return f"""
        You are an expert at structured data extraction. 
        Output must be a valid JSON object that matches the schema.
        Only output the JSON object, nothing else.
    
        Example of correct output:
        {json.dumps(self.response_example)}

        Instructions:
        {self.instructions}
        """.strip()

    @staticmethod
    def generate_user_message(query):
        return f"{query}"

    def structure_simple(
        self,
        query, 
        seed = None,
    ):
        response_format = {
            "type": "json_schema",
            "json_schema": self.json_schema
        } if self.json_schema is not None else self.response_model
        
        output = chat_openai(
            user_message = self.generate_user_message(query),
            system_message = self.generate_system_message(),
            client = self.client,
            model=self.instruct_model,
            response_format=response_format,
            seed=seed,
        )   
        structured_output = json.loads(output)
        validate(structured_output, self.json_schema['schema'])

        return structured_output

    def generate(
            self,
            query, 
            seed = None,
        ):
        return self.structure_simple(query, seed = seed)
