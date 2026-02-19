import copy
import json
import os
import re
import uuid
from pathlib import Path

# from pyvis.network import Network

from src.connectors.llmconnector import logger as default_logger

# from ldrag.gptconnector import gpt_request_with_history, gpt_request
from src.ontology_provider.ontology import Ontology

MAX_FIND_CLASS_ITERATIONS = 5

# ------------------------------------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------------------------------------

MAX_LOOPS = 5
STOP_TOKEN = "<STOP>"


# ------------------------------------------------------------------------------------------------------
# RAG
# ------------------------------------------------------------------------------------------------------

def get_ontology_string(ontology):
    desc = ontology.get_ontology_description()
    classes = json.dumps(desc["classes"], indent=2)
    relations = json.dumps(desc["relations"], indent=2)
    ontology_string = f"\n **classes**\n {classes} \n**relations**\n {relations} \n"
    return ontology_string


def get_start_end_nodes(llm_client, ontology: Ontology, user_query: str, previous_conversation=None, sleep_time=0,
                        logger=default_logger
                        ):
    """
    Provide intial nodes (instances) for traversing a knowledge graph in order to answer the user query.
    Returns a tuple:
      (ontology_structure, starting_nodes, retrieved_node_dict, history, gpt_response)
    where
      - ontology_structure: structure returned by ontology.get_ontology_structure()
      - starting_nodes: list of node-structure dicts for the selected starting instances
      - retrieved_node_dict: dict[node_id -> node] for the selected starting nodes (will be mutated by later steps)
      - history: conversation history returned by GPT for Step 2
      - gpt_response: latest assistant raw text (used to seed the traversal loop)
    """
    logger.info("Starting RAG - prepare_objects (Steps 1 & 2)")

    # -------------------------------
    # Step 1
    # -------------------------------
    # ontology_structure = ontology.get_ontology_structure()
    ontology_structure = ontology.get_ontology_description()
    ontology_description = get_ontology_string(ontology)
    system_message = (
            f"The following structure provides the classes and their relations of the knowledge graph, which will be used to answer the subsequent "
            f"questions. The node classes have instances that are not listed here.:\n {ontology_description}."
    )
    user_message = (
            f"Your task is to answer the query **{user_query}** by traversing the knowledge graph. "
            f"List only the classes which can serve as a starting point in the graph. Only give as an answer a list of classes (following this syntax: [class1, class2, ...])."
            "If query is unclear w.r.t. ontology, request more information. Use <REQUEST> information needed </REQUEST>."
            f"Return only JSON Syntax without prefix."
    )
    logger.debug(f"user_message: {user_message}")
    found_start_class_list = get_initial_nodes(
            llm_client,
            user_message=user_message,
            system_message=system_message,
            logger=logger
            )
    # Parse classes from response
    logger.info(f"Found node classes: {found_start_class_list}")

    start_instance_ids = [node.get_node_id() for node in ontology.get_instances_by_class(found_start_class_list)]

    # -------------------------------
    # Step 2: Identify possible goal nodes
    # -------------------------------

    # user_message = (
    #         f"Your task is to answer the query **{user_query}** by traversing the knowledge graph. "
    #         f"List only the classes which can serve as a terminal node in the graph. Only give as an answer a list of classes (following this syntax: [class1, class2, ...])."
    #         f"Return only JSON Syntax without prefix."
    # )
    # logger.debug(f"user_message: {user_message}")
    # found_goal_class_list = get_initial_nodes(
    #         llm_client,
    #         user_message=user_message,
    #         logger=logger
    #         )
    # # Parse classes from response
    # logger.info(f"Found node classes: {found_goal_class_list}")
    #
    # goal_instance_ids = [node.get_node_id() for node in ontology.get_instances_by_class(found_goal_class_list)]
    found_goal_class_list = []
    goal_instance_ids = []
    return found_start_class_list, start_instance_ids, found_goal_class_list, goal_instance_ids


def traverse_ontology(
        llm_client,
        ontology: Ontology,
        user_query: str,
        # ontology_structure,
        relevant_classes,
        starting_nodes_id,
        goal_nodes_id,
        logger=default_logger,
        ):
    """
    Step 3 + Step 4 of the RAG pipeline.

    - Step 3: Iterative ontology traversal using GPT requests (bracketed request syntax),
              updating retrieved_node_dict with discovered nodes until STOP_TOKEN or loop limit.
    - Step 4: Package results and generate graph HTML.

    Returns: (retrieved_relevant_information, graph_path)
    """
    # -------------------------------
    # Step 3: Iterative search
    # -------------------------------

    logger.info("Beginning iterative ontology search: Before Loop, Starting node: {starting_nodes_id}")
    retrieved_node_dict = ontology.get_nodes(starting_nodes_id)
    found_nodes_id = [starting_nodes_id]

    if found_nodes_id is None:
        logger.error("No response from GPT, exiting before loop.")
        return [], None

    # -- iterate over retrieved nodes  --

    logger.info("--- RAG: Starting iterative ontology search")
    response_msg = ""
    found_nodes_id_previous = []
    loop_count = 0
    while STOP_TOKEN not in response_msg and loop_count < MAX_LOOPS:
        loop_count += 1
        if found_nodes_id is None:
            found_nodes_id = execute_query(response_msg, ontology)
        if set(found_nodes_id_previous) == set(found_nodes_id):
            logger.info(f"No new nodes found (saturation), stopping iterative search.")
            break
        found_nodes_id_previous = found_nodes_id
        logger.info(f"Iteration {loop_count} of {MAX_LOOPS}: Requested nodes: {len(found_nodes_id)}")
        retrieved_information = []
        if found_nodes_id:
            logger.debug(f"Nodes found: {found_nodes_id}")
            for node_id in found_nodes_id:
                node = ontology.get_node(node_id)
                retrieved_information.append(ontology.get_node_structure(node))
                retrieved_node_dict.update({f"{node.get_node_id()}": node})
        else:
            retrieved_information = "No instance exists for that ID. You asked for a class or searched for a non existing instance."
            logger.info(f"Iteration {loop_count}. No nodes where found.")
        user_message = (
                f"Answer the query **{user_query}** by traversing the knowledge graph.Find relevant classes for the query. \n"
                f"This is the result to your previous query: {retrieved_information}. \n If you need more information, use another query embraced by <QUERY> </QUERY>, otherwise write only {STOP_TOKEN}. Return only JSON Syntax without prefix.")
        logger.info(f"user_message: {user_message}")
        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
                user_message=user_message,
                retrieved_information=retrieved_information,
                logger=logger,
                )
        logger.info(f"Response msg: {response_msg}")
        found_nodes_id = None

    logger.info(f"Iterative search ended after iteration {loop_count} of {MAX_LOOPS}")
    # logger.debug(
    #         f"Total input tokens: {total_input_tokens:,.0f}, Total completion tokens: {total_completion_tokens:,.0f}"
    #         )
    retrieved_relevant_information = []
    for node in retrieved_node_dict.values():
        retrieved_relevant_information.append(ontology.get_node_structure(node))
    # retrieved_relevant_information = [str(obj) for obj in retrieved_node_dict.values()]
    logger.debug(retrieved_relevant_information)
    return retrieved_relevant_information, retrieved_node_dict


def get_initial_nodes(llm_client, user_message: str, system_message: str = None,
                      logger=default_logger
                      ):
    """
    Provide intial nodes (instances) for traversing a knowledge graph in order to answer the user query.
    Returns a tuple:
      (ontology_structure, starting_nodes, retrieved_node_dict, history, gpt_response)
    where
      - ontology_structure: structure returned by ontology.get_ontology_structure()
      - starting_nodes: list of node-structure dicts for the selected starting instances
      - retrieved_node_dict: dict[node_id -> node] for the selected starting nodes (will be mutated by later steps)
      - history: conversation history returned by GPT for Step 2
      - gpt_response: latest assistant raw text (used to seed the traversal loop)
    """

    logger.debug(f"user_message: {user_message}")
    logger.debug(f"system_message: {system_message}")
    no_class_found = True
    find_class_iterations = 0
    response_msg = ""
    while no_class_found and find_class_iterations < MAX_FIND_CLASS_ITERATIONS:
        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
                user_message=user_message,
                system_message=system_message,  # change to retrieved_information=system_message,
                logger=logger
                )
        if response_msg is None:
            logger.error(f"LLM response is None, breaking loop, look at logs for more info.")
            return None
        if response_msg != "[]":
            no_class_found = False
        else:
            find_class_iterations += 1

    if no_class_found:
        logger.info(f"No class found for query, returning empty list.")
        return []

    # Parse classes from response
    found_node_class_list = re.findall(r'\w+', response_msg)
    return found_node_class_list


def prepare_objects(llm_client, ontology: Ontology, user_query: str, previous_conversation=None, sleep_time=0,
                    logger=default_logger
                    ):
    """
    Step 1 + Step 2 of the RAG pipeline.

    - Step 1: Use class-level ontology to ask GPT which classes are relevant for the user query.
    - Step 2: From instances of those classes, ask GPT to pick the most relevant starting node(s).

    Returns a tuple:
      (ontology_structure, starting_nodes, retrieved_node_dict, history, gpt_response)
    where
      - ontology_structure: structure returned by ontology.get_ontology_structure()
      - starting_nodes: list of node-structure dicts for the selected starting instances
      - retrieved_node_dict: dict[node_id -> node] for the selected starting nodes (will be mutated by later steps)
      - history: conversation history returned by GPT for Step 2
      - gpt_response: latest assistant raw text (used to seed the traversal loop)
    """
    logger.info("Starting RAG - prepare_objects (Steps 1 & 2)")

    # -------------------------------
    # Step 1
    # -------------------------------
    ontology_structure = ontology.get_ontology_structure()
    system_message = (
            f"The following structure provides the classes and their relations of the knowledge graph, which will be used to answer the subsequent "
            f"questions. The node classes have instances that are not listed here. :{json.dumps(ontology_structure)}."
    )
    # user_message = (
    #         f"Only give as an answer a list of classes (following this syntax: [class1, class2, ...]) which are relevant "
    #         f"for this user query: {user_query} Return only JSON Syntax without prefix."
    # )
    user_message = (
            f"Your task is to answer the query **{user_query}** by traversing the knowledge graph. "
            f"List only the classes which can serve as a starting point in the graph. Only give as an answer a list of classes (following this syntax: [class1, class2, ...])."
            f"Return only JSON Syntax without prefix."
    )
    logger.debug(f"user_message: {user_message}")
    logger.debug(f"system_message: {system_message}")
    total_input_tokens, total_completion_tokens, total_reasoning_tokens, total_runtime = 0, 0, 0, 0
    no_class_found = True
    find_class_iterations = 0
    while no_class_found and find_class_iterations < MAX_FIND_CLASS_ITERATIONS:
        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
                user_message=user_message,
                system_message=system_message,  # change to retrieved_information=system_message,
                previous_conversation=previous_conversation,
                logger=logger,
                sleep_time=sleep_time,
                )
        if response_msg is None:
            logger.error(f"LLM response is None, breaking loop, look at logs for more info.")
            return None, None
        if response_msg != "[]":
            no_class_found = False
        else:
            find_class_iterations += 1

    if no_class_found:
        logger.info(f"No class found for query {user_query}, returning empty list.")
        return {}, None

    # Parse classes from response
    found_node_class_list = re.findall(r'\w+', response_msg)
    logger.info(f"Found node classes: {found_node_class_list}")

    # -------------------------------
    # Step 2: Identify possible starting nodes
    # -------------------------------
    instance_ids = [node.get_node_id() for node in ontology.get_instances_by_class(found_node_class_list)]
    # instance_ids = [(node.get_node_id(), node.node_class_id) for node in
    # ontology.get_instances_by_class(found_node_class_list)]
    user_message = (
            f"Here is a list of instances: {str(instance_ids)}. To which of them refers this user query: {user_query}? "
            f"Only use the correct ones as tuples. You can ignore spelling error or cases. Return only JSON Syntax without prefix."
    )
    response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
            user_message=user_message,
            previous_conversation=previous_conversation,
            sleep_time=sleep_time,
            logger=logger,
            )
    logger.debug(f"response_msg: {response_msg}")
    found_node_instances_list = re.findall(r'\w+', response_msg)
    logger.info(f"Found node instances: {found_node_instances_list}")

    # retrieved_node_dict = ontology.get_nodes(found_node_instances_list)
    # starting_nodes = [ontology.get_node_structure(node) for node in retrieved_node_dict.values()]

    return found_node_class_list, found_node_instances_list


def iterate_ontology(
        llm_client,
        ontology: Ontology,
        user_query: str,
        # ontology_structure,
        relevant_classes,
        starting_nodes_id,
        sleep_time=0,
        logger=default_logger,
        ):
    """
    Step 3 + Step 4 of the RAG pipeline.

    - Step 3: Iterative ontology traversal using GPT requests (bracketed request syntax),
              updating retrieved_node_dict with discovered nodes until STOP_TOKEN or loop limit.
    - Step 4: Package results and generate graph HTML.

    Returns: (retrieved_relevant_information, graph_path)
    """
    # -------------------------------
    # Step 3: Iterative search
    # -------------------------------

    logger.info("Beginning iterative ontology search: Before Loop ")
    logger.info(f"Iteration 0. Starting node: {starting_nodes_id}")
    # system_message = (
    #     f"You are given a starting node, which is part of an ontology. Your job is to traverse the ontology to gather "
    #     f"enough information to answer given questions. Every node is connected to other nodes. You can find the "
    #     f"connections under  \"'Connections':\" in the form of  \"'Connections': <name of the edge> <name of the connected node>. "
    #     f"For example  'Connections': trainedWith data_1. You can request new nodes. To do so write [name of the "
    #     f"requested node], for example [data_1]. You can ask for more than one instance this way. For example  [data_1, data_2]. "
    #     f"As long as you search for new information, only use this syntax, don't explain yourself. Use the exact name of the "
    #     f"instance and don't use the edge. Your job is to gather enough information to answer given questions. To do so, "
    #     f"traverse trough the ontology. If you have enough information, write {STOP_TOKEN} Use this class level ontology to "
    #     f"orientate yourself: {str(ontology_structure)}. Return only JSON Syntax without prefix."
    # )
    # previous_conversation = [
    #     {"role": "assistant", "content": "What is the starting node for the user query?"},
    #     {
    #         "role": "user",
    #         "content": f"This is the starting node: {starting_nodes}. Write {STOP_TOKEN} if you have enough information to answer the query or request new nodes.",
    #     },
    # ]
    retrieved_node_dict = ontology.get_nodes(starting_nodes_id)
    found_node_instances = retrieved_node_dict.values()

    if found_node_instances is None:
        logger.error("No response from GPT, exiting before loop.")
        return [], None

    # -- iterate over retrieved nodes  --

    logger.info("--- RAG: Starting iterative ontology search")
    response_msg = ""
    previous_node_instances = []
    loop_count = 0
    while STOP_TOKEN not in response_msg and loop_count < MAX_LOOPS:
        loop_count += 1
        if found_node_instances is None:
            found_node_instances = execute_query(response_msg, ontology)
        if set(previous_node_instances) == set(found_node_instances):
            logger.info(f"No new nodes found (saturation), stopping iterative search.")
            break
        previous_node_instances = found_node_instances
        logger.info(f"Iteration {loop_count} of {MAX_LOOPS}: Requested nodes: {len(found_node_instances)}")
        retrieved_information = []
        if found_node_instances:
            logger.debug(
                    f"Nodes found: {[ontology.get_node_structure(node)['Node Instance ID'] for node in found_node_instances]}."
                    )
            for node in found_node_instances:
                retrieved_information.append(ontology.get_node_structure(node))
                retrieved_node_dict.update({f"{node.get_node_id()}": node})
        else:
            retrieved_information = "No instance exists for that ID. You asked for a class or searched for a non existing instance."
            logger.info(f"Iteration {loop_count}. No nodes where found.")
        user_message = f"This is the result to your query: {retrieved_information}. \n If you need more information, use another query embraced by <QUERY> </QUERY>, otherwise write only {STOP_TOKEN}. Return only JSON Syntax without prefix."

        response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
                user_message=user_message,
                sleep_time=sleep_time,
                retrieved_information=retrieved_information,
                logger=logger,
                )
        found_node_instances = None

    logger.info(f"Iterative search ended after iteration {loop_count - 1} of {MAX_LOOPS}")
    # logger.debug(
    #         f"Total input tokens: {total_input_tokens:,.0f}, Total completion tokens: {total_completion_tokens:,.0f}"
    #         )
    retrieved_relevant_information = []
    for node in retrieved_node_dict.values():
        retrieved_relevant_information.append(ontology.get_node_structure(node))
    # retrieved_relevant_information = [str(obj) for obj in retrieved_node_dict.values()]
    logger.debug(retrieved_relevant_information)
    return retrieved_relevant_information, retrieved_node_dict


# def information_retriever_with_graph(ontology: Ontology, user_query: str, previous_conversation=None, sleep_time=0,
#                                      logger=default_logger
#                                      ):
#     logger.info("Starting RAG")
#     total_runtime = 0
#     # ------------------------------------------------------------------------------------
#     # Step 1
#     # ------------------------------------------------------------------------------------
#     ontology_structure = ontology.get_ontology_structure()
#     logger.debug(f"classes: {ontology_structure}")
#     # Identify the used classes, so we don't have to give gpt every single instance to pick an anker node
#     total_input_tokens, total_completion_tokens = 0, 0
#     system_message = f"The following structure illustrates the class level of the ontology, which will be used to answer the subsequent questions. The node classes have instances that are not listed here. :{json.dumps(ontology_structure)}."
#     user_message = f"Only give as an answer a list of classes (following this syntax: [class1, class2, ...]) which are relevant for this user query: {user_query} Return only JSON Syntax without prefix."
#     no_class_found = True
#     find_class_iterations = 0
#     while no_class_found or find_class_iterations > 10:
#         # logger.debug(f"user_message: {user_message}")
#         # logger.debug(f"system_message: {system_message}")
#         # logger.debug(f"previous_conversation: {previous_conversation}")
#         gpt_response, _, input_tokens, completion_tokens, runtime = gpt_request_with_history(
#                 user_message=user_message,
#                 system_message=system_message,
#                 previous_conversation=previous_conversation,
#                 logger=logger,
#                 sleep_time=sleep_time
#                 )
#         total_runtime += runtime
#         total_input_tokens += input_tokens
#         total_completion_tokens += completion_tokens
#         # gpt_response = gpt_request(user_message=user_message,
#         #                            system_message=system_message,
#         #                            previous_conversation=previous_conversation,
#         #                            logger=logger,
#         #                            sleep_time=sleep_time
#         #                            )
#         if gpt_response != "[]":
#             no_class_found = False
#         else:
#             find_class_iterations += 1
#         if no_class_found:
#             logger.info(f"No class found for query {user_query}, returning empty list.")
#             return [], None
#
#     # Todo Besseres Errorhandling implementieren
#     found_node_class_list = re.findall(r'\w+', gpt_response)
#     logger.info(f"Found node classes: {found_node_class_list}")
#
#     # ------------------------------------------------------------------------------------
#     # Step 2: Identify possible starting nodes
#     # ------------------------------------------------------------------------------------
#
#     instance_ids = [node.get_node_id() for node in ontology.get_instances_by_class(found_node_class_list)]
#     user_message = f"Here is a list of instances: {str(instance_ids)}. To which of them refers this user query: {user_query}? Only use the correct one. You can ignore spelling error or cases. Return only JSON Syntax without prefix."
#     gpt_response, history, input_tokens, completion_tokens, runtime = \
#         gpt_request_with_history(
#                 user_message=user_message,
#                 previous_conversation=previous_conversation,
#                 sleep_time=sleep_time, logger=logger,
#                 filename="gpt_request"
#                 )
#     total_runtime += runtime
#     total_input_tokens += input_tokens
#     total_completion_tokens += completion_tokens
#
#     found_node_instances_list = re.findall(r'\w+', gpt_response)
#     retrieved_node_dict = ontology.get_nodes(found_node_instances_list)
#     logger.info(f"Found node instances: {found_node_instances_list}")
#
#     starting_nodes = [ontology.get_node_structure(node) for node in retrieved_node_dict.values()]
#
#     # ------------------------------------------------------------------------------------
#     # Step 3: Iterative search
#     # ------------------------------------------------------------------------------------
#
#     # -- create initial prompt for graph-traversal
#     logger.info("Beginning iterative ontology search: Before Loop ")
#     logger.info(f"Iteration 0. Starting node: {starting_nodes}")
#     system_message = f"You are given a starting node, which is part of an ontology. Your job is to traverse the ontology to gather enough information to answer given questions. Every node is connected to other nodes. You can find the connections under  \"'Connections':\" in the form of  \"'Connections': <name of the edge> <name of the connected node>. For example  'Connections': trainedWith data_1. You can request new nodes. To do so write [name of the requested node], for example [data_1]. You can ask for more than one instance this way. For example  [data_1, data_2]. As long as you search for new information, only use this syntax, don't explain yourself. Use the exact name of the instance and don't use the edge. Your job is to gather enough information to answer given questions. To do so, traverse trough the ontology. If you have enough information, write {STOP_TOKEN} Use this class level ontology to orientate yourself: {str(ontology_structure)}. Return only JSON Syntax without prefix."
#     previous_conversation = [
#             {"role": "assistant", "content": "What is the starting node for the user query?"},
#             {"role": "user",
#              "content": f"This is the starting node: {starting_nodes}. Write {STOP_TOKEN} if you have enough information to answer the query or request new nodes."}
#             ]
#     # gpt_response, history = gpt_request_with_history(user_message=user_query, system_message=system_message,
#     #                                                  previous_conversation=previous_conversation,
#     #                                                  sleep_time=sleep_time,logger=logger)
#     if gpt_response is None:
#         logger.error("No response from GPT, exiting before loop.")
#         return [], None
#
#     logger.info("--- RAG: Starting iterative ontology search")
#     loop_count = 0
#     while loop_count < MAX_LOOPS and STOP_TOKEN not in gpt_response:
#         loop_count += 1
#         logger.info(f"Iteration {loop_count} of {MAX_LOOPS}: Requested nodes: {gpt_response}")
#         found_node_instances = execute_query(gpt_response, ontology)
#         retrieved_information = []
#         if found_node_instances:
#             logger.info(
#                     f"Iteration {loop_count}. Nodes found: {[ontology.get_node_structure(node) for node in found_node_instances]}."
#                     )
#             for node in found_node_instances:
#                 retrieved_information.append(ontology.get_node_structure(node))
#                 retrieved_node_dict.update({f"{node.get_node_id()}": node})
#         else:
#             retrieved_information = "No instance exists for that ID. You asked for a class or searched for a non existing instance."
#             logger.info(f"Iteration {loop_count}. No nodes where found.")
#         user_message = f"This is the result to your query: {retrieved_information}. If you need more information, use another query, otherwise write {STOP_TOKEN}. Return only JSON Syntax without prefix."
#
#         gpt_response, history, input_tokens, completion_tokens, runtime = gpt_request_with_history(
#                 user_message=user_message,
#                 previous_conversation=history,
#                 sleep_time=sleep_time,
#                 logger=logger
#                 )
#         total_runtime += runtime
#         total_input_tokens += input_tokens
#         total_completion_tokens += completion_tokens
#     logger.info(f"Iterative search ended after iteration {loop_count}")
#     logger.debug(
#             f"Total input tokens: {total_input_tokens:,.0f}, Total completion tokens: {total_completion_tokens:,.0f}"
#             )
#
#     # ------------------------------------------------------------------------------------
#     # Step 4: Generate graph and answer
#     # ------------------------------------------------------------------------------------
#
#     retrieved_graph_id = uuid.uuid1()
#     graph_path = create_rag_instance_graph(retrieved_node_dict, retrieved_graph_id, user_query)
#     retrieved_relevant_information = []
#     for node in retrieved_node_dict.values():
#         retrieved_relevant_information.append(ontology.get_node_structure(node))
#     # retrieved_relevant_information = [str(obj) for obj in retrieved_node_dict.values()]
#     logger.debug(retrieved_relevant_information)
#     return retrieved_relevant_information, graph_path, history, total_input_tokens, total_completion_tokens, loop_count, runtime


def execute_query(query, ontology):
    # found_node_instances_list = re.findall(r'\w+', gpt_response)
    pattern = r"(?<=\[|,|\s)([^,\]\s]+)(?=,|\]|\s)"
    matches = re.findall(pattern, query)
    matches = [m.strip('"') for m in matches]
    return list(ontology.get_nodes(matches).values())


def rag(question: str, ontology, llm_client, logger=default_logger):
    """
    Processes a question using Retrieval-Augmented Generation (RAG) approach. This method
    performs ontology preparation, retrieval of relevant information, and produces a final
    response using the provided LLM (Large Language Model) client.

    :param question: User's query to be answered.
    :type question: str
    :param ontology: The knowledge representation ontology used for reasoning.
    :type ontology: Any
    :param llm_client: An LLM client instance for handling the question and generating answers.
    :type llm_client: Any
    :param logger: Logger instance for detailed activity logging. Defaults to `default_logger`.
    :type logger: logging.Logger, optional
    :return: A tuple containing the assistant's response message as a string and a dictionary
        representing the retrieved graph structure.
    :rtype: tuple[str, dict]
    """
    logger.debug("-- RAG startet ---")
    logger.debug(f"Question: {question}")

    llm_client.reset()

    found_node_class_list, found_node_instances_list = prepare_objects(
            llm_client=llm_client,
            ontology=ontology,
            user_query=question,
            logger=logger
            )

    retrieved_relevant_information, retrieved_node_dict = iterate_ontology(
            llm_client=llm_client,
            ontology=ontology,
            user_query=question,
            relevant_classes=found_node_class_list,
            starting_nodes_id=found_node_instances_list,
            logger=logger
            )
    logger.info(f"Creating answer for question: {question}")
    logger.debug(f"Retrieved relevant information: {retrieved_relevant_information}")
    logger.debug(f"Retrieved graph: {retrieved_node_dict}")
    # llm_client.clear_history()
    user_message = f"Here are the relevant information: {retrieved_relevant_information}. Provide short answer and explanation to the question: {question}"
    response_msg, prompt_tokens, completion_tokens, reasoning_tokens, runtime = llm_client.send_request(
            user_message=user_message,
            logger=logger
            )
    summary = f"runtime: {llm_client.total_runtime:.2f} seconds, prompt tokens: {llm_client.total_prompt_tokens:,.0f}, completion tokens: {llm_client.total_completion_tokens:,.0f}, reasoning tokens: {llm_client.total_reasoning_tokens:,.0f}"
    logger.info(summary)
    logger.info(f"Assistend response: {response_msg}")
    # logger.debug(
    #         f"Total input tokens: {total_input_tokens:,.0f}, Total completion tokens: {total_completion_tokens:,.0f}"
    #         )
    return response_msg, retrieved_node_dict


class OntologyClient:
    def __init__(self, llmclient, ontology, logger=default_logger):
        self.llmclient = llmclient
        self.ontology = ontology
        self.logger = logger

    def query(self, question):
        return rag(question, self.ontology, self.llmclient, self.logger)

    def search(self, query):
        return execute_query(query, self.ontology)
