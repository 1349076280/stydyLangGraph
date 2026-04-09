import os
import datetime
from typing import TypedDict, Annotated, List
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
# 替换 OpenAIEmbeddings 为 HuggingFaceEmbeddings，避免调用不支持的 API 
# from langchain_openai import OpenAIEmbeddings

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langgraph.graph import StateGraph, END
import operator
# 导入提示词模版
from prompts import (
    PLANNER_PROMPT_TEMPLATE,
    WRITER_INITIAL_PROMPT_TEMPLATE,
    WRITER_REVISION_PROMPT_TEMPLATE,
    REVIEWER_PROMPT_TEMPLATE
)

# 加载环境变量
load_dotenv()

# ... (初始化 LLM 部分保持不变) ...
# 使用 DeepSeek 模型，并配置默认的 Base URL
llm = ChatOpenAI(
    model="deepseek-reasoner", 
    base_url=os.getenv("OPENAI_API_BASE", "https://api.deepseek.com"),
    api_key=os.getenv("OPENAI_API_KEY")
)

# 初始化 Embeddings (用于 RAG)
# 切换为 HuggingFaceEmbeddings (本地运行，无需 API Key)
try:
    print("[系统] 正在加载本地 Embedding 模型 (sentence-transformers/all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
except Exception as e:
    print(f"Warning: Could not initialize Embeddings. RAG might fail. Error: {e}")
    embeddings = None

# 1. 定义状态 (State)
class AgentState(TypedDict):
    topic: str                # 用户输入的主题
    style: str                # 规划的风格
    poem: str                 # 最终生成的诗歌
    review: str               # 评论员的反馈
    revision_count: int       # 修改次数
    context: str              # RAG 检索到的背景知识
    messages: Annotated[List[BaseMessage], operator.add] 

# ... (Helper function to setup vector store) ...
def setup_vector_store():
    """初始化向量数据库：加载文件并向量化"""
    file_path = os.path.join(os.path.dirname(__file__), "data", "knowledge.txt")
    if not os.path.exists(file_path):
        print(f"Warning: Knowledge file not found at {file_path}")
        return None
        
    loader = TextLoader(file_path, encoding="utf-8")
    documents = loader.load()
    text_splitter = CharacterTextSplitter(chunk_size=200, chunk_overlap=0)
    docs = text_splitter.split_documents(documents)
    
    if embeddings:
        print("[系统] 正在构建向量索引...")
        db = FAISS.from_documents(docs, embeddings)
        return db
    return None

# 全局向量库实例
vector_store = setup_vector_store()

# 2. 定义节点 (Nodes)

def retriever_node(state: AgentState):
    """检索节点：根据主题查找相关背景知识"""
    print(f"\n[智能体 0: Retriever] 正在检索关于 '{state['topic']}' 的知识...")
    topic = state["topic"]
    context = "暂无相关知识（知识库连接失败或未找到内容）。"
    
    if vector_store:
        try:
            # 搜索最相似的 1 个片段
            docs = vector_store.similarity_search(topic, k=1)
            if docs:
                context = docs[0].page_content
                print(f"[智能体 0: Retriever] 检索到相关内容: {context[:50]}...")
            else:
                print(f"[智能体 0: Retriever] 未找到相关内容。")
        except Exception as e:
            print(f"Error in Retriever: {e}")
    else:
        print("[系统] 向量库未初始化，本次运行将跳过 RAG 检索，直接进行规划。")
        
    return {"context": context}

def planner_agent(state: AgentState):
    """规划者智能体：决定诗歌的风格和基调"""
    print(f"\n[智能体 1: Planner] 正在为主题 '{state['topic']}' 规划风格...")
    
    # 结合 RAG 检索到的上下文
    context_info = state.get("context", "")
    
    # 使用导入的模版
    prompt = PLANNER_PROMPT_TEMPLATE.format(topic=state['topic'], context=context_info)
    
    try:
        response = llm.invoke(prompt)
        style = response.content
        print(f"[智能体 1: Planner] 建议风格: {style}")
        return {"style": style, "revision_count": 0} 
    except Exception as e:
        print(f"Error in Planner Agent: {e}")
        return {"style": "默认风格 (发生错误)", "revision_count": 0}

# ... (writer_agent, reviewer_agent, should_continue 保持不变) ...

def writer_agent(state: AgentState):
    """作家智能体：根据风格写诗，或者根据反馈修改诗歌"""
    revision_count = state.get("revision_count", 0)
    
    if revision_count > 0:
        print(f"\n[智能体 2: Writer] 收到修改意见，正在进行第 {revision_count} 次修改...")
        print(f"[智能体 2: Writer] 反馈意见: {state['review']}")
        
        # 使用修改模版
        prompt = WRITER_REVISION_PROMPT_TEMPLATE.format(
            poem=state['poem'],
            review=state['review'],
            style=state['style'],
            topic=state['topic']
        )
    else:
        print(f"\n[智能体 2: Writer] 正在接收 Planner 的建议并开始创作...")
        print(f"[智能体 2: Writer] 收到风格建议: {state['style']}")
        
        # 使用初稿模版
        prompt = WRITER_INITIAL_PROMPT_TEMPLATE.format(topic=state['topic'], style=state['style'])
    
    try:
        response = llm.invoke(prompt)
        poem = response.content
        print(f"[智能体 2: Writer] 诗歌创作/修改完成。")
        return {"poem": poem}
    except Exception as e:
        print(f"Error in Writer Agent: {e}")
        return {"poem": "由于错误无法生成诗歌。"}

def reviewer_agent(state: AgentState):
    """评论员智能体：评审诗歌并给出反馈"""
    print(f"\n[智能体 3: Reviewer] 正在评审诗歌...")
    
    # 使用评审模版
    prompt = REVIEWER_PROMPT_TEMPLATE.format(
        topic=state['topic'],
        poem=state['poem'],
        style=state['style']
    )
    
    try:
        response = llm.invoke(prompt)
        review = response.content
        print(f"[智能体 3: Reviewer] 评审结果: {review}")
        
        # 如果需要修改，增加计数
        revision_count = state.get("revision_count", 0)
        if "APPROVE" not in review and "approve" not in review:
             revision_count += 1
        
        return {"review": review, "revision_count": revision_count}
    except Exception as e:
        print(f"Error in Reviewer Agent: {e}")
        return {"review": "APPROVE"} # 出错默认通过

def should_continue(state: AgentState):
    """路由函数：决定是否继续修改"""
    review = state.get("review", "")
    revision_count = state.get("revision_count", 0)
    max_revisions = 2 # 最大修改次数
    
    if "APPROVE" in review or "approve" in review:
        print("\n[系统] 评审通过，流程结束。")
        return "end"
    
    if revision_count >= max_revisions:
        print(f"\n[系统] 已达到最大修改次数 ({max_revisions})，强制结束。")
        return "end"
    
    print("\n[系统] 评审未通过，返回 Writer 进行修改。")
    return "continue"

# 3. 构建图 (Graph)
workflow = StateGraph(AgentState)

# 添加节点
workflow.add_node("retriever", retriever_node) # 新增检索节点
workflow.add_node("planner", planner_agent)
workflow.add_node("writer", writer_agent)
workflow.add_node("reviewer", reviewer_agent)

# 设置入口点
# 流程改为：Retriever -> Planner -> Writer ...
workflow.set_entry_point("retriever")

# 添加边 (Edge)
# Retriever -> Planner
workflow.add_edge("retriever", "planner")

# Planner -> Writer
workflow.add_edge("planner", "writer")

# Writer -> Reviewer
workflow.add_edge("writer", "reviewer")

# Reviewer -> 条件判断 (Writer 或 END)
workflow.add_conditional_edges(
    "reviewer",
    should_continue,
    {
        "continue": "writer",
        "end": END
    }
)

# 编译图
app = workflow.compile()

def save_poem_to_file(topic, style, poem):
    """将生成的诗歌保存到文件"""
    # 确保 data 目录存在
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        
    file_path = os.path.join(data_dir, "poems_collection.txt")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*30}\n")
        f.write(f"时间: {timestamp}\n")
        f.write(f"主题: {topic}\n")
        f.write(f"风格: {style}\n")
        f.write(f"{'-'*20}\n")
        f.write(f"{poem}\n")
        f.write(f"{'='*30}\n")
    
    print(f"\n[系统] 诗歌已保存至: {file_path}")

# 4. 运行应用
if __name__ == "__main__":
    print("=== LangGraph 多智能体写诗应用 ===")
    user_topic = input("请输入写诗的主题 (例如: '人工智能的未来'): ")
    if not user_topic:
        user_topic = "雨中编程"
    
    initial_state = {"topic": user_topic, "messages": []}
    
    # 运行图
    result = app.invoke(initial_state)
    
    print("\n" + "="*30)
    print("最终结果报告")
    print("="*30)
    print(f"主题: {result['topic']}")
    print(f"风格: {result['style']}")
    print("-" * 20)
    print(f"诗歌:\n{result['poem']}")
    print("="*30)
    
    # 自动保存结果
    save_poem_to_file(result['topic'], result['style'], result['poem'])
