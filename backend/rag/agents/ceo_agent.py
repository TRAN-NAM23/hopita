"""CEO agent factory with lazy DepartmentAgent import and fallback."""


def get_agent():
    try:
        from rag.agent import DepartmentAgent as _Base
    except Exception:
        class _FallbackCEO:
            def __init__(self):
                self.department = 'ceo'

            def process_query(self, query, conversation_history=None, api_key=None):
                return {
                    'answer': 'Fallback CEO agent: runtime dependencies missing (langchain).',
                    'department': self.department,
                    'error': True,
                }

            def executive_summary(self, topic: str, objective: str = None, conversation_history=None):
                prompt = 'Executive summary for: ' + topic
                if objective:
                    prompt = f"Objective: {objective}\n" + prompt
                return self.process_query(prompt, conversation_history)

            def compare_strategies(self, strategies: str, metrics: str = None, conversation_history=None):
                prompt = 'Compare strategies: ' + strategies
                if metrics:
                    prompt = f"Metrics: {metrics}\n" + prompt
                return self.process_query(prompt, conversation_history)

        return _FallbackCEO()

    class CEODepartmentAgent(_Base):
        def __init__(self):
            super().__init__('ceo')

        def executive_summary(self, topic: str, objective: str = None, conversation_history=None) -> dict:
            prompt = "Viết bản tóm tắt điều hành ngắn, nêu vấn đề, phân tích rủi ro, và đưa ra 3 khuyến nghị hành động:\n\n"
            if objective:
                prompt += f"Mục tiêu: {objective}\n\n"
            prompt += f"Nội dung: {topic}"
            return self.process_query(prompt, conversation_history=conversation_history)

        def compare_strategies(self, strategies: str, metrics: str = None, conversation_history=None) -> dict:
            prompt = "So sánh các chiến lược sau theo các chỉ số đã cho, nêu ưu/nhược và khuyến nghị ưu tiên:\n\n"
            if metrics:
                prompt += f"Metrics: {metrics}\n\n"
            prompt += f"Strategies:\n{strategies}"
            return self.process_query(prompt, conversation_history=conversation_history)

    return CEODepartmentAgent()
