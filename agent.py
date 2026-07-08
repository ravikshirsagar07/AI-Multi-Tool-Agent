import time
from typing import Generator, Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_classic.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.tools import Tool

from config import OPENAI_API_KEY, DEFAULT_MODEL, DEFAULT_TEMPERATURE
from prompts import SYSTEM_PROMPT
from utils import log_agent_interaction, logger
from tools import (
    calculator_tool,
    duckduckgo_search_tool,
    wikipedia_tool,
    pdf_reader_tool,
    csv_analyzer_tool,
    sqlite_database_tool,
    python_code_tool
)

class Timer:
    """Utility class to measure execution time of blocks."""
    def __enter__(self):
        self.start = time.perf_counter()
        return self
        
    @property
    def interval(self) -> float:
        end = getattr(self, 'end', time.perf_counter())
        return (end - self.start) * 1000  # in ms
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end = time.perf_counter()

def get_tools_list() -> List[Tool]:
    """Returns the list of tools available to the LangChain agent."""
    return [
        Tool(
            name="Calculator",
            func=calculator_tool,
            description="Perform arithmetic, percentages, square roots, powers, and large calculations. Input should be a mathematical expression string, e.g. '567 * 89' or 'sqrt(144)'."
        ),
        Tool(
            name="DuckDuckGo_Search",
            func=duckduckgo_search_tool,
            description="Search the web for current events, news, or general questions that require up-to-date facts. Input should be a search query."
        ),
        Tool(
            name="Wikipedia_Search",
            func=wikipedia_tool,
            description="Retrieve summaries of topics, history, and encyclopedic facts from Wikipedia. Input should be a topic name."
        ),
        Tool(
            name="PDF_Reader",
            func=pdf_reader_tool,
            description="Extract text and answer questions from the uploaded PDF document. Input should be a question or summarization request related to the PDF content."
        ),
        Tool(
            name="CSV_Analyzer",
            func=csv_analyzer_tool,
            description="Inspect structural information, headers, missing values, columns, and numeric summaries of the uploaded CSV file. Input should be a query describing what CSV details to retrieve."
        ),
        Tool(
            name="SQLite_Database",
            func=sqlite_database_tool,
            description="Execute SQL queries on the database (default 'employees.db' or uploaded database) and return the results. Input should be a complete SQLite SQL query, e.g., 'SELECT * FROM employees WHERE salary > 50000'."
        ),
        Tool(
            name="Python_Executor",
            func=python_code_tool,
            description="Execute Python code safely in a subprocess. Use this to generate plots (saved to 'uploads/plot.png'), perform statistics, or manipulate data. Input should be a complete python code block."
        )
    ]

def convert_to_langchain_messages(session_history: List[Dict[str, str]]) -> List[BaseMessage]:
    """Converts Streamlit chat history format to LangChain messages format."""
    messages = []
    for msg in session_history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))
    return messages

def run_agent_stream(
    query: str,
    chat_history: List[Dict[str, str]],
    model_name: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE
) -> Generator[Dict[str, Any], None, None]:
    """Executes the agent and yields progress events (tool start, tool end, final output)."""
    
    if not OPENAI_API_KEY:
        yield {
            "type": "error",
            "message": "OpenAI API Key is missing. Please set it in the .env file."
        }
        return
        
    with Timer() as timer:
        try:
            # Handle special configuration for o1 models if selected
            # Note: o1 models do not support temperature changes in the same way, or system prompts.
            # We'll configure ChatOpenAI accordingly.
            llm_kwargs = {
                "model": model_name,
                "openai_api_key": OPENAI_API_KEY
            }
            if not model_name.startswith("o1"):
                llm_kwargs["temperature"] = temperature
                
            llm = ChatOpenAI(**llm_kwargs)
            tools = get_tools_list()
            
            # Setup prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ])
            
            # Create agent and executor
            agent = create_openai_tools_agent(llm, tools, prompt)
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                return_intermediate_steps=True,
                verbose=False
            )
            
            # Formulate inputs
            langchain_history = convert_to_langchain_messages(chat_history)
            inputs = {
                "input": query,
                "chat_history": langchain_history
            }
            
            tools_used = []
            tokens_used = 0  # Approximation or retrieve from metadata
            
            # Stream execution steps
            yield {"type": "status", "message": "Analyzing query and planning..."}
            
            for chunk in agent_executor.stream(inputs):
                if 'actions' in chunk:
                    for action in chunk['actions']:
                        tool_name = action.tool
                        tools_used.append(tool_name)
                        yield {
                            "type": "tool_start",
                            "tool": tool_name,
                            "input": action.tool_input
                        }
                if 'steps' in chunk:
                    for step in chunk['steps']:
                        yield {
                            "type": "tool_end",
                            "tool": step.action.tool,
                            "output": step.observation
                        }
                if 'output' in chunk:
                    yield {
                        "type": "final_output",
                        "output": chunk['output'],
                        "tools_used": tools_used
                    }
                    
            # Log successful interaction
            execution_time = timer.interval
            log_agent_interaction(
                query=query,
                tool_name=", ".join(tools_used) if tools_used else None,
                execution_time_ms=execution_time,
                tokens_used=tokens_used
            )
            
        except Exception as e:
            execution_time = timer.interval
            log_agent_interaction(
                query=query,
                tool_name=None,
                execution_time_ms=execution_time,
                tokens_used=0,
                error=str(e)
            )
            yield {
                "type": "error",
                "message": f"An error occurred during execution: {str(e)}"
            }
