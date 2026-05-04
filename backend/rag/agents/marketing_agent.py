from rag.agent import DepartmentAgent

def get_agent():
    """Factory returning the Marketing DepartmentAgent instance"""
    return DepartmentAgent('marketing')
