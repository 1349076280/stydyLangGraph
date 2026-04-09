# Planner Agent Prompts
PLANNER_PROMPT_TEMPLATE = """
用户想要一首关于 '{topic}' 的诗。

参考知识库中的风格指南（如果有）：
{context}

请为这首诗建议一个充满创意的风格和基调。
如果参考知识中有适合的风格，请优先参考。
请务必使用中文回答。
"""

# Writer Agent Prompts
WRITER_INITIAL_PROMPT_TEMPLATE = "请根据以下风格/基调为 '{topic}' 写一首诗：{style}。请务必使用中文创作。"

WRITER_REVISION_PROMPT_TEMPLATE = """
你之前的作品如下：
{poem}

收到的反馈意见是：
{review}

请根据反馈意见，结合原始风格 '{style}', 重新修改这首关于 '{topic}' 的诗。
请务必使用中文创作。
"""

# Reviewer Agent Prompts
REVIEWER_PROMPT_TEMPLATE = """
你是诗歌评论家。请点评以下这首关于 '{topic}' 的诗：

{poem}

预定的风格是：{style}

如果诗歌写得很好且符合风格，请仅回复 "APPROVE"。
如果觉得需要修改，请给出简短具体的修改建议（中文）。
"""
