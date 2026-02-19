import sys
import os

# Add src to path as the first element to override installed packages
sys.path.insert(0, os.path.abspath("src"))

from ontology_provider.ontology import Ontology, GenericClass


def test_ontology_methods():
    ont = Ontology()

    # Create some classes
    c1 = GenericClass("Person", [{"relation": "works_at", "target": "Company"}], "A person")
    c2 = GenericClass("Company", [{"relation": "located_in", "target": "City"}], "A company")
    c3 = GenericClass(
            "Manager",
            [{"relation": "works_at", "target": "Company"}, {"relation": "manages", "target": "Person"}],
            "A manager"
            )

    ont.add_node_class(c1)
    ont.add_node_class(c2)
    ont.add_node_class(c3)

    print("Testing get_domain('works_at')...")
    domains = ont.get_domain("works_at")
    print(f"Domains: {domains}")
    assert set(domains) == {"Person", "Manager"}

    print("Testing get_target('works_at')...")
    targets = ont.get_target("works_at")
    print(f"Targets: {targets}")
    assert set(targets) == {"Company"}

    print("Testing get_domain('located_in')...")
    domains = ont.get_domain("located_in")
    print(f"Domains: {domains}")
    assert set(domains) == {"Company"}

    print("Testing get_target('located_in')...")
    targets = ont.get_target("located_in")
    print(f"Targets: {targets}")
    assert set(targets) == {"City"}

    print("Testing non-existent relation...")
    assert ont.get_domain("non_existent") == []
    assert ont.get_target("non_existent") == []

    print("All tests passed!")


if __name__ == "__main__":
    test_ontology_methods()
