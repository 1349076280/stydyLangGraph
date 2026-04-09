# 项目开发历程记录 (Project Journey)

本文档记录了基于 LangChain + LangGraph + DeepSeek 的多智能体写诗应用（Poetry Generator）的完整开发过程，包括项目创建、迭代修改以及遇到的技术挑战与解决方案。

---

## 一、 项目创建与初期架构

### 1.1 项目目标

创建一个简单的多智能体（Multi-Agent）应用，演示智能体之间的协作。

- **核心功能**：用户输入主题，AI 自动规划风格并创作诗歌。
- **技术栈**：Python, LangChain, LangGraph, OpenAI SDK。

### 1.2 初始架构设计

采用了简单的 **Planner-Writer** 模式：

1.  **Planner Agent**：负责接收主题，生成风格建议。
2.  **Writer Agent**：负责根据风格和主题创作诗歌。
3.  **Graph**：`Start -> Planner -> Writer -> End`。

### 1.3 初始文件结构

```
backend/
├── main.py            # 核心逻辑
├── requirements.txt   # 依赖清单
└── .env.example       # 环境变量模版
```

---

## 二、 迭代与功能增强

### 2.1 引入 DeepSeek R1 模型

- **需求**：将底层 LLM 替换为 DeepSeek 的推理模型 (`deepseek-reasoner`)。
- **修改**：
  - 更新 `ChatOpenAI` 的 `model` 参数。
  - 修改 `base_url` 为 `https://api.deepseek.com`。
  - 去除不被支持的 `temperature` 参数（推理模型通常不需要）。

### 2.2 增强智能体交互：引入 Reviewer

- **需求**：增加反馈循环，提高生成质量。
- **修改**：
  - 新增 **Reviewer Agent**：对诗歌进行点评，返回 "APPROVE" 或修改建议。
  - 新增 **条件路由 (Conditional Edge)**：
    - 如果通过评审 -> 结束。
    - 如果未通过 -> 返回 Writer 重写（限制最大重试次数为 2 次）。
  - 状态管理 (`AgentState`)：增加了 `review` 和 `revision_count` 字段。

### 2.3 增加 RAG (检索增强生成) 功能

- **需求**：让 AI 参考本地知识库中的风格指南进行创作。
- **修改**：
  - 创建 `backend/data/knowledge.txt`，定义了“赛博朋克”、“田园”、“史诗奇幻”等风格。
  - 新增 **Retriever Node**：在 Planner 之前运行，检索最相关的风格知识。
  - 引入 `FAISS` 向量数据库和 `HuggingFaceEmbeddings`。

### 2.4 代码重构与优化

- **Prompt 分离**：将散落在 `main.py` 中的长提示词抽取到 `backend/prompts.py`，提高代码可读性。
- **自动保存**：新增 `save_poem_to_file` 函数，将每次成功的作品自动追加保存到 `backend/data/poems_collection.txt`。
- **中文优化**：强制所有 Prompt 要求 AI 使用中文回复。

---

## 三、 遇到的问题与解决方案

### 3.1 依赖安装与网络问题 (Dependency & Network Issues)

在项目初期安装 `pip install -r requirements.txt` 时，我们遭遇了严重的网络阻碍，主要表现为 SSL 握手失败和连接超时。

#### 问题一：SSL 证书验证失败

- **错误现象**：
  ```
  ValueError: check_hostname requires server_hostname
  ssl.SSLCertVerificationError: [SSL: CERTIFICATE_VERIFY_FAILED]
  ```
- **原因分析**：这是因为本地开启了系统代理（如 VPN/Clash），而 Python 的 `urllib3` 或 `pip` 在处理代理握手时，与代理服务器的 SSL 证书不兼容，导致无法建立安全连接。
- **尝试过的无效方案**：直接运行 `pip install`，或仅切换镜像源而不处理证书。

#### 问题二：连接超时 (ReadTimeout)

- **错误现象**：
  ```
  pip._vendor.urllib3.exceptions.ReadTimeoutError: HTTPSConnectionPool(host='files.pythonhosted.org', port=443): Read timed out.
  ```
- **原因分析**：官方 PyPI 源服务器在国外，国内访问速度极慢甚至被墙，导致大文件下载中断。

#### **最终解决方案 (成功)**

我们采取了“组合拳”策略，一次性解决了代理干扰和网速问题：

1.  **绕过代理环境变量**：
    在 PowerShell 中临时清空代理设置，强制 pip 直连（配合国内镜像源）：
    ```powershell
    $env:NO_PROXY="*"
    ```
2.  **使用国内镜像源 (清华源)**：
    指定 `-i` 参数使用清华大学的 PyPI 镜像，速度极快。
    ```powershell
    -i http://pypi.tuna.tsinghua.edu.cn/simple
    ```
3.  **信任非 HTTPS 主机 (Trusted Host)**：
    由于我们使用了 `http` 协议的镜像源（或为了规避 SSL 检查），需要显式信任该域名：
    ```powershell
    --trusted-host pypi.tuna.tsinghua.edu.cn
    ```

**最终执行的成功命令**：

```powershell
$env:NO_PROXY="*"; pip install -r backend/requirements.txt -i http://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
```

---

### 3.2 DeepSeek API 不支持 Embeddings

- **问题**：在实现 RAG 时，尝试使用 `OpenAIEmbeddings` 调用 DeepSeek API，报错 `openai.NotFoundError (404)`。
- **原因**：DeepSeek 官方 API 暂未提供与 OpenAI 兼容的 `/embeddings` 接口。
- **解决**：
  - 放弃调用云端 Embeddings API。
  - 转为使用 **HuggingFace 本地模型** (`langchain_huggingface.HuggingFaceEmbeddings`)。
  - 选用轻量级模型 `sentence-transformers/all-MiniLM-L6-v2`，无需 API Key 且免费。

### 3.3 HuggingFace 模型下载超时

- **问题**：在初始化本地 Embeddings 时，程序尝试从 `huggingface.co` 下载模型失败 (`ConnectTimeoutError`)。
- **原因**：国内网络无法直接访问 HuggingFace。
- **解决 (降级策略)**：
  - 在代码中添加 `try-except` 块捕获初始化异常。
  - 如果 Embeddings 加载失败，**不中断程序**，而是让 Retriever 节点返回一个“暂无知识”的占位符。
  - 保证了主流程 (Planner -> Writer) 在无 RAG 环境下依然能正常运行。

### 3.4 Python 环境不一致

- **问题**：运行 `py backend/main.py` 时报错 `ModuleNotFoundError`。
- **原因**：Windows 的 `py` 启动器可能使用了与 `pip` 安装时不同的 Python 解释器/环境。
- **解决**：明确使用 `python backend/main.py` 命令，确保使用当前激活环境下的解释器。

---

## 四、 最终成果

目前项目已经是一个功能完备的 AI 诗歌生成器，具备以下特性：

1.  **多智能体协作**：Retriever -> Planner -> Writer <-> Reviewer。
2.  **RAG 能力**：支持挂载本地知识库（具备自动降级容错）。
3.  **闭环反馈**：具备自我审查和修正能力。
4.  **工程化结构**：模块化代码、配置分离、自动日志保存。
