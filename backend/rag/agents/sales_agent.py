"""Sales agent factory with lazy DepartmentAgent import and fallback."""


def get_agent():
    try:
        from rag.agent import DepartmentAgent as _Base
    except Exception:
        class _FallbackSales:
            def __init__(self):
                self.department = 'sales'

            def process_query(self, query, conversation_history=None, api_key=None):
                return {
                    'answer': 'Fallback Sales agent: runtime dependencies missing (langchain).',
                    'department': self.department,
                    'error': True,
                }

            def prepare_pitch(self, product_description: str, audience: str, conversation_history=None):
                return self.process_query('Prepare pitch for ' + audience + ': ' + product_description, conversation_history)

            def analyze_objections(self, transcript: str, conversation_history=None):
                return self.process_query('Analyze objections: ' + transcript, conversation_history)

        return _FallbackSales()

    class SalesDepartmentAgent(_Base):
        def __init__(self):
            super().__init__('sales')

        def prepare_pitch(self, product_description: str, audience: str, conversation_history=None) -> dict:
            prompt = (
                "Soạn pitch bán hàng chuyên nghiệp cho đối tượng sau:\n"
                f"Audience: {audience}\n\nProduct:\n{product_description}\n\n"
                "Yêu cầu: tóm tắt điểm mạnh, đề xuất USP, objection handling, và call-to-action rõ ràng."
            )
            return self.process_query(prompt, conversation_history=conversation_history)

        def analyze_objections(self, transcript: str, conversation_history=None) -> dict:
            prompt = "Phân tích transcript bán hàng, liệt kê objection và đề xuất cách xử lý cho từng objection:\n\n" + transcript
            return self.process_query(prompt, conversation_history=conversation_history)

    return SalesDepartmentAgent()
