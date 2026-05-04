"""Dev agent factory with lazy DepartmentAgent import and fallback."""


def get_agent():
    try:
        from rag.agent import DepartmentAgent as _Base
    except Exception:
        class _FallbackDev:
            def __init__(self):
                self.department = 'dev'

            def process_query(self, query, conversation_history=None, api_key=None):
                return {
                    'answer': 'Fallback Dev agent: runtime dependencies missing (langchain).',
                    'department': self.department,
                    'error': True,
                }

            def review_code(self, code: str, context: str = None, conversation_history=None):
                return self.process_query('Review code: ' + (context or '') + '\n' + code, conversation_history)

            def debug_steps(self, problem_description: str, conversation_history=None):
                return self.process_query('Debug steps for: ' + problem_description, conversation_history)

        return _FallbackDev()

    class DevDepartmentAgent(_Base):
        def __init__(self):
            super().__init__('dev')

        def review_code(self, code: str, context: str = None, conversation_history=None) -> dict:
            prompt = "Hãy review đoạn mã sau, nêu bugs tiềm ẩn, cải tiến hiệu năng, và suggestions về style:\n\n"
            if context:
                prompt += f"Context:\n{context}\n\n"
            prompt += code
            return self.process_query(prompt, conversation_history=conversation_history)

        def debug_steps(self, problem_description: str, conversation_history=None) -> dict:
            prompt = "Mô tả các bước debug chi tiết để xác định nguyên nhân và khắc phục: \n\n" + problem_description
            return self.process_query(prompt, conversation_history=conversation_history)

    return DevDepartmentAgent()
