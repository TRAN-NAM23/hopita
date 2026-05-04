"""HR agent factory with lazy DepartmentAgent import and fallback."""

def get_agent():
    try:
        from rag.agent import DepartmentAgent as _Base
    except Exception:
        class _FallbackHR:
            def __init__(self):
                self.department = 'hr'

            def process_query(self, query, conversation_history=None, api_key=None):
                return {
                    'answer': 'Fallback HR agent: runtime dependencies missing (langchain).',
                    'department': self.department,
                    'error': True,
                }

            def screen_resume(self, resume_text: str, conversation_history=None):
                return self.process_query('Screen resume: ' + resume_text, conversation_history)

            def suggest_onboarding_plan(self, role_description: str, conversation_history=None):
                return self.process_query('Onboarding plan for: ' + role_description, conversation_history)

        return _FallbackHR()

    class HRDepartmentAgent(_Base):
        def __init__(self):
            super().__init__('hr')

        def screen_resume(self, resume_text: str, conversation_history=None) -> dict:
            prompt = (
                "Đánh giá CV/Resume dưới góc độ tuyển dụng cho vị trí phù hợp. "
                "Phân tích điểm mạnh, điểm yếu, kỹ năng cần bù đắp, và mức độ phù hợp.\n\n" + resume_text
            )
            return self.process_query(prompt, conversation_history)

        def suggest_onboarding_plan(self, role_description: str, conversation_history=None) -> dict:
            prompt = (
                "Tạo kế hoạch onboarding 30/60/90 ngày cho mô tả vị trí sau: \n\n" + role_description
            )
            return self.process_query(prompt, conversation_history)

    return HRDepartmentAgent()
