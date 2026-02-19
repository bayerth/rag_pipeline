import logging

from src.ontology_provider.ontology import Ontology
from src.ontology_provider.retriever import rag


class OntologyProvider:
    """
    A wrapper class to simplify interactions with the internal Ontology object,
    providing methods to query structure, classes, nodes, and relationships.
    """

    def __init__(self, ontology, logger=None):
        self.ontology = ontology
        self.logger = logger if logger is not None else logging.getLogger(__name__)

    def get_ontology_structure(self) -> list[dict]:
        """Returns a list of dictionaries describing the overall ontology schema."""
        return self.ontology.get_ontology_structure()

    def get_ontology_classes(self) -> list[str]:
        """Returns a list of all Node Class IDs defined in the ontology."""
        ontology_structure = self.ontology.get_ontology_structure()
        self.logger.debug(f"Ontology structure: {ontology_structure}")
        classes = []
        for s in ontology_structure:
            classes.append(s['Node Class ID'])
        self.logger.debug(f"Ontology classes: {classes}")
        return classes

    def get_node_by_name(self, node_id: str) -> dict:
        """Retrieves detailed structure for a specific node by its ID."""
        self.logger.debug(f"Retrieving node {node_id}")
        node = self.ontology.get_node(node_id)
        if node is not None:
            return self.ontology.get_node_structure(node)
        return node

    def get_instances_by_class(self, class_id: str) -> list[dict]:
        """Returns all node instances belonging to the specified class ID."""
        self.logger.debug(f"Retrieving instances of class {class_id}")
        instances = self.ontology.get_instances_by_class(class_id)
        self.logger.debug(f"Instances: {instances}")
        return self.ontology.get_node_structure_by_list(instances)

    def get_adjacent_node_descriptions(self, node, edge_type: str = None) -> list[dict]:
        """
        Finds adjacent nodes via a specific edge type and returns their
        descriptions with connection details removed for brevity.
        """
        node_id = node if isinstance(node, str) else node.get_node_id()
        self.logger.debug(f"Retrieving adjacent nodes for {node_id} via {edge_type}")
        neighbours = self.ontology.get_adjacent_node_names(node_id, edge_type)
        nodes = [self.ontology.get_node_structure(self.ontology.get_node(n)) for n in neighbours]
        for n in nodes:
            n.pop("Connected Instances", None)
            n.pop("Connected Classes", None)
        return nodes

    def complex_query(self, question: str, llm_client) -> tuple[str, dict]:
        """
            Processes a question using Retrieval-Augmented Generation (RAG) approach. This method
            performs ontology preparation, retrieval of relevant information, and produces a final
            response using the provided LLM (Large Language Model) client.
        """
        query = question.lower()
        return rag(question=query, ontology=self.ontology, llm_client=llm_client, logger=self.logger)


class FileOntologyProvider(OntologyProvider):
    def __init__(self, ontology_file, logger=None):
        logger = logger if logger is not None else logging.getLogger(__name__)
        logger.debug(f"Loading ontology from {ontology_file}")
        ontology = Ontology()
        ontology.deserialize(ontology_file)
        super().__init__(ontology, logger)
