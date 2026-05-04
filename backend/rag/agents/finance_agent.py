from rag.agent import DepartmentAgent

def get_agent():
    """Factory returning the Finance DepartmentAgent instance"""
    return DepartmentAgent('finance')
