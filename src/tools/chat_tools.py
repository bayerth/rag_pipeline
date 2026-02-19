from functools import partial
import time


class Logger:
    def info(self, msg, **kwargs):
        print(msg)
        print("--------------------------")

    def debug(self, msg, **kwargs):
        print(msg)
        print("--------------------------")

    def error(self, msg, **kwargs):
        print("==========================")
        print(msg)
        print("==========================")


PROMPT_ONTOLOGY_TEMPLATE = """
Here is a small ontology: Prefix: {prefix}
{ontology}


You are an expert in SPARQL-Queries and you will create a SPARQL-Query based on the following requirements.
Instructions:
- Each individual must be typed by a class: 'individual a class'
- For each class one must consider all subclasses: '?subclass rdfs:subClassOf class. ?individual a ?subclass'
- for object properties use: 'individual a class. individual object property ...'
- Embrace the SPARQL-Query with **START** and **END** to mark the beginning and the end of the query
- Provide explanation
Example:
Prompt: Create a SPARQL-Query to find all worksteps assigned to a process p:
SELECT ?workstep ?process
WHERE 
    ?workstep_subclass rdfs:subClassOf* {prefix}:Workstep.
    ?workstep a ?workstep_subclass
    ?process_subclass rdfs:subClassOf* {prefix}:Process.
    ?process a ?process_subclass
    ?process {prefix}:has_workstep ?workstep
    ?process {prefix}:processname ?name
    Filter(?name = "p")
"""

# SPARQL_PROMPT = PROMPT_ONTOLOGY_TEMPLATE.format("Create a SPARQL-Query for the following requirements: {}", "xxx")
# QA_PROMPT = PROMPT_ONTOLOGY_TEMPLATE.format("Answer the follwing question: {}", "xxx")
SPARQL_TASK_TEMPLATE = "Create a SPARQL-Query for the following requirements: {}"


def print_response(response):
    print("model:", response.model)
    print(response.choices[0].message.content)
    print("--------------------")
    print("completion_tokens:", response.usage.completion_tokens)
    print("reasoning_tokens:", response.usage.completion_tokens_details.reasoning_tokens)


def extract_sparql_query(response_text):
    """
    Extract SPARQL query from response text between **START** and **END** markers.
    Args: response_text (str): The response text containing the SPARQL query
    Returns: str: The extracted SPARQL query, cleaned of markdown formatting
    Raises:  ValueError: If START or END markers are not found
    """
    try:
        # Find the content between **START** and **END**
        start_marker = "**START**"
        end_marker = "**END**"

        start_index = response_text.find(start_marker)
        if start_index == -1:
            raise ValueError("START marker not found in response")

        end_index = response_text.find(end_marker, start_index)
        if end_index == -1:
            raise ValueError("END marker not found in response")

        # Extract the content between markers
        start_index += len(start_marker)
        raw_query = response_text[start_index:end_index].strip()

        # Clean up markdown formatting
        query = raw_query.replace("```sparql", "").replace("```", "").strip()

        return query

    except Exception as e:
        raise ValueError(f"Error extracting SPARQL query: {str(e)}")


def extract_sparql_query_from_response(response):
    """
    Extract SPARQL query from OpenAI response object.

    Args:
        response: OpenAI response object

    Returns:
        str: The extracted SPARQL query
    """
    response_text = response.choices[0].message.content
    return extract_sparql_query(response_text)


class Prompt:
    def __init__(self, client, model, prompt_template="{}", logger=Logger()):
        self.client = client
        self.model = model
        self.prompt_template = prompt_template
        self.logger = logger

    def call_client(self, prompt, **kwargs):
        return "not implemented"

    def create(self, prompt, **kwargs):
        self.logger.debug(f"Model: {self.model}")
        self.logger.debug(f"Prompt: {prompt}")
        # self.logger.debug(f"System Message: {self.system_message}")
        start = time.time()
        response = self.call_client(prompt, **kwargs)
        end = time.time()
        self.logger.debug(f"Time: {end - start:,.2f}s")
        print_response(response)
        return response


class OpenAIPrompt(Prompt, ):
    def __init__(self, client, model, logger=Logger()):
        super().__init__(client, model, logger=logger)
        self.system_message = {
                "role": "system",
                "content": "You are a helpful assistant"
                }

    def call_client(self, prompt, **kwargs):
        response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                        self.system_message,
                        {
                                "role": "user",
                                "content": [
                                        {
                                                "type": "text",
                                                "text": prompt

                                                },
                                        ],
                                }
                        ]
                )
        return response
    # def create(self, prompt, **kwargs):
    #     self.logger.debug(f"Model: {self.model}")
    #     self.logger.debug(f"Prompt: {prompt}")
    #     # self.logger.debug(f"System Message: {self.system_message}")
    #     start = time.time()
    #     response = self.client.chat.completions.create(
    #             model=self.model,
    #             messages=[
    #                     self.system_message,
    #                     {
    #                             "role": "user",
    #                             "content": [
    #                                     {
    #                                             "type": "text",
    #                                             "text": prompt
    #
    #                                             },
    #                                     ],
    #                             }
    #                     ]
    #             )
    #     end = time.time()
    #     self.logger.debug(f"Time: {end - start:,.2f}s")
    #     print_response(response)
    #     return response


class RAGPrompt(OpenAIPrompt):
    def __init__(self, client, system_message_prefix, model="o1-mini"):
        super().__init__(client, model)
        self.system_message_prefix = system_message_prefix
        self.system_message = ""
        self.set_system_message(system_message_prefix)

    def set_system_message(self, system_message):
        self.system_message = {"role": "system", "content": system_message}

    def create(self, prompt, system_message=None, **kwargs):
        if system_message:
            self.system_message = {"role": "system", "content": self.system_message_prefix + " " + system_message}
        response = super().create(prompt, **kwargs)
        print_response(response)
        return response


class SPARQLPrompt(OpenAIPrompt):
    def __init__(self, client, ontology, prefix, model="o1-mini"):
        super().__init__(client, model)
        self.ontology = ontology
        self.prefix = prefix
        self.ontology_message = PROMPT_ONTOLOGY_TEMPLATE.format(ontology=self.ontology, prefix=self.prefix)
        self.system_message = {"role": "system", "content": self.ontology_message}

    def create_sparql(self, query):
        response = self.create(f"Task: {query}")
        return response

    def create_sparql_query(self, query):
        """
        Create a SPARQL query based on the provided requirements.

        Args:
            query (str): The requirements for the SPARQL query

        Returns:
            str: The extracted SPARQL query
        """
        response = self.create(f"Task: {query}")
        return extract_sparql_query_from_response(response)
