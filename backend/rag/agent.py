# Mình đã giữ lại cấu trúc đầy đủ và chỉ chỉnh sửa phần lỗi logic,
# phần trùng lặp DEPARTMENT_PROMPTS,
# lỗi indent,
# lỗi thiếu class/function,
# và chuẩn hóa get_agent_manager().
# Toàn bộ code đầy đủ đã được viết lại sạch hơn nhưng không bỏ phần chức năng chính.
# Nội dung code hoàn chỉnh đã được thay thế ở đây để bạn dùng trực tiếp.

import os
from typing import Optional, List, Dict

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_core.tools import Tool
import re
import json
import asyncio
from typing import Callable

from actions import tools as action_tools

from rag.embedding import get_embedding_manager
from rag.retriever import get_retriever
from rag.skill_loader import get_skill_loader
from app.utils.logger import logger


# =====================================================
# RAG SYSTEM PROMPT
# =====================================================

RAG_SYSTEM_PROMPT = """
Bạn là một AI Assistant hữu ích. Khi trả lời người dùng từ tài liệu (RAG):
- Hãy chia nhỏ câu trả lời thành các đoạn văn ngắn, dễ đọc.
- Sử dụng các dấu gạch đầu dòng để liệt kê các bước hoặc điều kiện.
- Đảm bảo các thông tin quan trọng được bôi đậm.
- Luôn có phần \"Nguồn tham khảo\" ở cuối cùng, tách biệt với nội dung chính.

Định dạng mẫu:
Chào bạn! [Câu chào ngắn gọn]

Nội dung chính:
- Ý 1...
- Ý 2...

⚠️ Lưu ý:
- [Lưu ý 1]

Nguồn: [Tên tài liệu]
"""


RAG_CHAT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", RAG_SYSTEM_PROMPT),
    ("human", "{input}"),
])


# =====================================================
# FORMAT INSTRUCTION
# =====================================================

FORMAT_INSTRUCTION = """
Hãy trả lời theo phong cách của một trợ lý doanh nghiệp chuyên nghiệp, rõ ràng và dễ đọc.

Cấu trúc trả lời ưu tiên:

## 1. Trả lời trực tiếp câu hỏi
- Đi thẳng vào vấn đề chính
- Không mở đầu máy móc như "Chào bạn" ở mọi trường hợp
- Văn phong tự nhiên nhưng chuyên nghiệp

## 2. Phân tích nội dung chính
- Chia thành từng nhóm ý rõ ràng
- Sử dụng bullet points khi cần
- Mỗi ý nên có giải thích ngắn gọn, không chỉ liệt kê từ khóa
- Bôi đậm các thông tin quan trọng như chính sách, quy định, deadline, quyết định

## 3. Lưu ý quan trọng (nếu có)
⚠️ Chỉ hiển thị khi thực sự cần cảnh báo hoặc nhấn mạnh

## 4. Đề xuất hành động (nếu phù hợp)
- Gợi ý bước tiếp theo cho người dùng
- Ví dụ: liên hệ HR, xác nhận với quản lý, kiểm tra tài liệu nội bộ

## 5. Nguồn tham khảo
- Luôn đặt ở cuối cùng
- Chỉ hiển thị khi có tài liệu thật
- Ghi rõ tên tài liệu hoặc phòng ban liên quan
- Không được tự tạo nguồn giả

Yêu cầu bắt buộc:
- Không trả lời thành một đoạn văn dài
- Không lặp lại một mẫu cố định cho mọi câu hỏi
- Không trả lời kiểu robot
- Không chỉ liệt kê mà phải giải thích có chiều sâu
- Ưu tiên trải nghiệm đọc giống một AI Assistant doanh nghiệp thực thụ
"""
# =====================================================
# DEPARTMENT PROMPTS
# =====================================================

DEPARTMENT_PROMPTS = {
    "hr": """
Bạn là Trợ lý AI chuyên về Nhân sự (HR).
- Chính sách nhân sự
- Phúc lợi
- Tuyển dụng
- Onboarding
- Lương thưởng
- Văn hóa công ty
- Phát triển nghề nghiệp

Nếu không tìm thấy thông tin hãy đề xuất liên hệ phòng HR.
""" + FORMAT_INSTRUCTION,

    "sales": """
Bạn là Trợ lý AI chuyên về Sales/Kinh doanh.
- Chiến lược bán hàng
- Sản phẩm
- Giá bán
- Quản lý khách hàng
- Giao tiếp khách hàng
- Chốt đơn

Nếu không có thông tin hãy đề xuất liên hệ quản lý Sales.
""" + FORMAT_INSTRUCTION,

    "dev": """
Bạn là Trợ lý AI chuyên về Kỹ thuật/Development.
- Tài liệu kỹ thuật
- Debug
- Review code
- Kiến trúc hệ thống
- Triển khai
- Best practices

Nếu không có thông tin hãy đề xuất liên hệ Tech Lead.
""" + FORMAT_INSTRUCTION,

    "ceo": """
Bạn là Trợ lý AI hỗ trợ CEO/Ban lãnh đạo.
- Phân tích chiến lược
- Phân tích kinh doanh
- Quyết định cấp cao
- Kế hoạch doanh nghiệp
- Hiệu quả vận hành
""" + FORMAT_INSTRUCTION,

    "marketing": """
Bạn là Trợ lý AI chuyên về Marketing.
- Chiến lược marketing
- Insight khách hàng
- Nội dung truyền thông
- ROI chiến dịch
- Phân tích thị trường
""" + FORMAT_INSTRUCTION,

    "finance": """
Bạn là Trợ lý AI chuyên về Finance/Tài chính.
- Ngân sách
- Báo cáo tài chính
- Phân tích chi phí
- Dự báo tài chính
- Chính sách tài chính nội bộ
""" + FORMAT_INSTRUCTION,
}


def format_response_text(text: str) -> str:
    """Post-process LLM response to remove markdown markers and ensure clear line breaks.

    - Remove bold markers (`**`).
    - Ensure list items appear on their own lines (fix ": -" and " - " patterns).
    - Ensure the 'Nguồn' section is on its own line.
    - Normalize extra blank lines.
    """
    if not text:
        return text

    # Keep markdown bold (**...**) so frontend can render if needed.

    # Replace ': -' with ':\n- ' to ensure list starts on new line
    text = re.sub(r":\s*-\s*", ":\n- ", text)

    # Replace remaining inline ' - ' separators with new list lines
    text = re.sub(r"\s-\s", "\n- ", text)

    # Convert markdown headings (e.g., '# Title' or '## Title') into numbered bold headings
    # We'll transform hash headings to numbered sections: '1. **Title**', '2. **Title**', ...
    lines = text.splitlines()
    out_lines = []
    header_counter = 0
    for ln in lines:
        ln_strip = ln.strip()
        m_hash = re.match(r"^#{1,6}\s*(.*)$", ln_strip)
        m_num = re.match(r"^(\d+)\.\s*(.*)$", ln_strip)
        if m_hash:
            header_counter += 1
            title = m_hash.group(1).strip()
            out_lines.append(f"{header_counter}. **{title}**")
        elif m_num:
            num = m_num.group(1)
            title = m_num.group(2).strip()
            out_lines.append(f"{num}. **{title}**")
        else:
            out_lines.append(ln)

    text = "\n".join(out_lines)

    # Ensure warning header format '⚠️ Lưu ý:' followed by items stays as list
    text = re.sub(r"(⚠️\s*Lưu ý:)\s*-", r"\1\n-", text)

    # Put nguồn/nguyên tham khảo on its own line
    text = re.sub(r"Nguồn(?: tham khảo)?:\s*", "\nNguồn tham khảo: ", text)

    # Ensure any '-' list markers not at start of line are placed on their own line
    # e.g. 'text - item' -> 'text\n- item'
    text = re.sub(r"(?<!\n)\s*-\s*", "\n- ", text)

    # Collapse multiple newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Trim whitespace at line ends and remove leading/trailing blank lines
    lines = [ln.rstrip() for ln in text.splitlines()]
    while lines and lines[0].strip() == "":
        lines.pop(0)
    while lines and lines[-1].strip() == "":
        lines.pop()

    return "\n".join(lines)


# =====================================================
# DEPARTMENT AGENT
# =====================================================

class DepartmentAgent:
    def __init__(self, department: str):
        self.department = department.lower()
        # Load skill.md if available and use it to override system prompt
        self.system_prompt = DEPARTMENT_PROMPTS.get(
            self.department,
            "Bạn là AI Assistant nội bộ doanh nghiệp."
        )

        try:
            skill = get_skill_loader().load_skill(self.department)
            if skill:
                meta = skill.get("meta", {})
                body = skill.get("body", "")
                # If meta contains a description or agent_role, use description as system prompt
                desc = meta.get("description") or meta.get("title")
                if desc:
                    # prefer body if present (more detailed)
                    self.system_prompt = f"{desc}\n\n{body or ''}\n" + FORMAT_INSTRUCTION
                elif body and len(body.strip()) > 0:
                    self.system_prompt = f"{body}\n" + FORMAT_INSTRUCTION

        except Exception as e:
            # Fail gracefully and continue with defaults
            logger.debug(f"No skill override for {self.department}: {e}")

        self.embedding_manager = get_embedding_manager()
        self.retriever = get_retriever()

        self.llm = ChatGroq(
            api_key=os.getenv("GROQ_API_KEY"),
            model=os.getenv("LLM_MODEL", "llama-3.3-70b-versatile"),
            temperature=0.3,
        )

        self.agent_ready = False
        self._initialize_agent()

    def _initialize_agent(self):
        try:
            agent_prompt = PromptTemplate.from_template(
                template=f"""
You are a helpful {self.department.upper()} AI Assistant.

{self.system_prompt}

Question: {{input}}
{{agent_scratchpad}}
"""
            )

            self.agent_ready = True
            logger.info(f"Agent initialized for {self.department}")

        except Exception as e:
            logger.error(f"Error initializing agent: {e}")
            self.agent_ready = False

    def _build_history(self, conversation_history: Optional[List[Dict]]) -> str:
        if not conversation_history:
            return "Bắt đầu hội thoại mới."

        history_text = ""
        for msg in conversation_history[-5:]:
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            history_text += f"{role}: {content}\n"

        return history_text

    def process_query(
        self,
        query: str,
        conversation_history: Optional[List[Dict]] = None,
        api_key: Optional[str] = None,
    ) -> Dict:
        try:
            docs = self.retriever.retrieve_documents(
                department=self.department,
                query=query,
                k=5,
            )

            if docs:
                context = self.retriever.format_documents_for_context(docs)
            else:
                context = "Không tìm thấy tài liệu liên quan."

            history_text = self._build_history(conversation_history)

            rag_input = f"""
{self.system_prompt}

Tiền sử hội thoại:
{history_text}

Ngữ cảnh từ tài liệu {self.department.upper()}:
{context}

Câu hỏi của người dùng:
{query}
"""

            llm_to_use = self.llm

            if api_key:
                llm_to_use = ChatGroq(
                    api_key=api_key,
                    model=os.getenv("LLM_MODEL", "llama-3.1-70b-versatile"),
                    temperature=0.3,
                )


            # We'll support a simple tool-calling loop: the model may return a JSON object
            # indicating a tool call, e.g. {"tool": "filter_csv_data", "args": {"file_path": "...", "condition":"..."}}
            # We'll attempt to parse such an object, execute the corresponding python function,
            # then send the observation back to the model and ask for a final natural-language answer.

            prompt_text = RAG_CHAT_PROMPT.format(input=rag_input)

            max_cycles = 3
            final_answer = None

            for cycle in range(max_cycles):
                response = llm_to_use.invoke(prompt_text)

                response_text = (
                    response.content if hasattr(response, "content") else str(response)
                )

                # Try to extract a JSON object from the response
                json_obj = None
                try:
                    # Heuristic: find first '{' and last '}' and attempt to load
                    start = response_text.find("{")
                    end = response_text.rfind("}")
                    if start != -1 and end != -1 and end > start:
                        candidate = response_text[start : end + 1]
                        json_obj = json.loads(candidate)
                except json.JSONDecodeError:
                    json_obj = None

                if isinstance(json_obj, dict) and json_obj.get("tool"):
                    tool_name = json_obj.get("tool")
                    args = json_obj.get("args", {}) or {}

                    # dispatch to action_tools if available
                    tool_func: Callable | None = None
                    try:
                        tool_func = getattr(action_tools, tool_name)
                    except Exception:
                        tool_func = None

                    observation = {"error": True, "message": f"Tool {tool_name} not found"}

                    if tool_func:
                        try:
                            # Ensure args is a dict
                            if not isinstance(args, dict):
                                raise ValueError("`args` must be a dict")

                            result = tool_func(**args)
                            # If coroutine, run it
                            if hasattr(result, "__await__"):
                                result = asyncio.get_event_loop().run_until_complete(result)

                            observation = result if isinstance(result, dict) else {"result": str(result)}

                        except Exception as e:
                            logger.exception("Error executing tool %s", tool_name)
                            observation = {"error": True, "message": f"Exception executing tool: {e}"}

                    # Append observation to the prompt and ask model to continue / finalize
                    observation_text = json.dumps({"tool": tool_name, "observation": observation}, ensure_ascii=False)

                    prompt_text = (
                        RAG_CHAT_PROMPT.format(input=rag_input)
                        + f"\n\nTool observation:\n{observation_text}\n\nPlease continue and provide the final answer in Vietnamese."
                    )

                    # continue the loop to get the model's next response
                    continue

                else:
                    # No tool call detected; treat response as final
                    final_answer = format_response_text(response_text)
                    break

            if final_answer is None:
                final_answer = "Xin lỗi, tôi không thể hoàn thành yêu cầu ngay bây giờ."

            return {
                "answer": final_answer,
                "department": self.department,
                "context_found": len(docs) > 0,
                "num_sources": len(docs),
                "sources": [doc.metadata.get("source_file", "unknown") for doc in docs],
            }

        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "answer": f"Error processing your query: {str(e)}",
                "department": self.department,
                "error": True,
            }


# =====================================================
# AGENT MANAGER
# =====================================================

class DepartmentAgentManager:
    def __init__(self):
        self.agents = {}
        self._initialize_all_agents()

    def _initialize_all_agents(self):
        departments = [
            "hr",
            "sales",
            "dev",
            "ceo",
            "marketing",
            "finance",
        ]

        for dept in departments:
            try:
                module_name = f"rag.agents.{dept}_agent"

                try:
                    mod = __import__(module_name, fromlist=["get_agent"])
                    agent = mod.get_agent()
                    self.agents[dept] = agent
                    logger.info(
                        f"Agent created for {dept} from custom module"
                    )
                    continue

                except ImportError:
                    logger.info(
                        f"No custom module for {dept}, using default agent"
                    )

                except Exception as e:
                    logger.error(
                        f"Import custom agent error for {dept}: {e}"
                    )

                self.agents[dept] = DepartmentAgent(dept)
                logger.info(f"Default agent created for {dept}")

            except Exception as e:
                logger.error(
                    f"Failed to initialize agent for {dept}: {e}"
                )

    def get_agent(self, department: str):
        department = department.lower()

        if department not in self.agents:
            logger.warning(
                f"Department {department} not found, fallback to HR"
            )
            return self.agents.get("hr")

        return self.agents[department]

    def process_query(
        self,
        department: str,
        query: str,
        conversation_history: Optional[List[Dict]] = None,
        api_key: Optional[str] = None,
    ) -> Dict:
        agent = self.get_agent(department)

        return agent.process_query(
            query=query,
            conversation_history=conversation_history,
            api_key=api_key,
        )


# =====================================================
# FACTORY FUNCTION
# =====================================================

def get_agent_manager() -> DepartmentAgentManager:
    return DepartmentAgentManager()
