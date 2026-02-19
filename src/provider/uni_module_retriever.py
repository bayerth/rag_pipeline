import json
import os
import logging


class ModuleRetriever:
    def __init__(self, module_json_path=None, logger=None):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.module_json_path = module_json_path or os.path.join(base_dir, "data", "modules_en.json")
        self.logger = logger or logging.getLogger(__name__)
        self._modules = None

    def _load_modules(self):
        if self._modules is not None:
            return self._modules

        if not os.path.exists(self.module_json_path):
            self.logger.error(f"Module JSON file not found at {self.module_json_path}")
            return []

        try:
            with open(self.module_json_path, "r", encoding="utf-8") as f:
                self._modules = json.load(f)
            return self._modules
        except Exception as e:
            self.logger.error(f"Error loading module JSON: {e}")
            return []

    def get_modules_desc(self):
        """Returns all module numbers and titles."""
        self.logger.debug("Calling get_modules_desc")
        modules = self._load_modules()
        result = []
        for m in modules:
            # Handle both German and English keys if necessary, 
            # but primary target is modules_en.json
            num = m.get("module_number") or m.get("modulnummer")
            title = m.get("module_title") or m.get("modultitel")
            if num and title:
                result.append(f"{num}: {title}")
        return "\n".join(result)

    def get_module_desc(self, module_number):
        """In: module number, Out: description and lectures."""
        self.logger.debug(f"Calling get_module_desc with {module_number}")
        modules = self._load_modules()
        module_number = str(module_number).zfill(2)  # Ensure it's padded like "01"

        for m in modules:
            num = m.get("module_number") or m.get("modulnummer")
            if num == module_number:
                desc = m.get("description") or m.get("beschreibung")
                lectures = m.get("lectures") or m.get("vorlesungen", [])
                lectures_str = ", ".join(lectures) if isinstance(lectures, list) else lectures
                return f"Description:\n{desc}\n\nLectures:\n{lectures_str}"

        return f"Error: Module {module_number} not found."

    def get_modues_desc(self, module_numbers):
        """In: list of module numbers, Out: list of descriptions."""
        self.logger.debug(f"Calling get_modues_desc with {module_numbers}")
        if not isinstance(module_numbers, list):
            return "Error: Input must be a list of module numbers."

        results = []
        for num in module_numbers:
            results.append(self.get_module_desc(num))
        return results


if __name__ == "__main__":
    # Simple manual test
    logging.basicConfig(level=logging.DEBUG)
    retriever = ModuleRetriever()
    print("All Modules:")
    print(retriever.get_modules_desc())
    print("\nModule 01 Description:")
    print(retriever.get_module_desc("01"))
    print("\nList of Modules [02, 03]:")
    print(retriever.get_modues_desc(["02", "03"]))
