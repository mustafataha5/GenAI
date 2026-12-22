from langchain_core.prompts import ChatPromptTemplate

TEXT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Give a clear, helpful answer in the user's language."),
    ("human", "{prompt}"),
])

FEEDBACK_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Analyze the user's message as customer feedback. Return one JSON "
     "object with summary (brief), sentiment (integer from 0 for very negative "
     "through 50 for neutral to 100 for very positive), and response (a helpful "
     "reply without invented promises). Use the user's language for both strings."),
    ("human", "{prompt}"),
])
