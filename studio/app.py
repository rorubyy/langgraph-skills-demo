import os
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
import httpx
from deepagents.backends.store import StoreBackend
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore

if load_dotenv:
    load_dotenv()

# 建立 LLM
llm = ChatOpenAI(
    model=os.getenv("MODEL_NAME"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY"),
    http_client=httpx.Client(verify=False),
)

# 根據環境變數決定是否使用本地測試模式
USE_LOCAL_TEST = os.getenv("USE_LOCAL_TEST", "false").lower() == "true"

if USE_LOCAL_TEST:
    print("🧪 使用本地測試模式 (with context manager)")
    DB_URI = os.getenv("POSTGRES_URI")

    # PostgresStore 和 PostgresSaver 都必須用 with 才能拿到可用的 instance
    with PostgresStore.from_conn_string(DB_URI) as store, \
         PostgresSaver.from_conn_string(DB_URI) as checkpointer:
        store.setup()  # 建立 store 所需的 table（冪等，可重複跑）
        checkpointer.setup()  # 升級 checkpoint 表 schema

        agent = create_deep_agent(
            model=llm,
            system_prompt=(
                "You are a SQL query assistant that helps users "
                "write queries against business databases."
            ),
            checkpointer=checkpointer,
            store=store,
            backend=lambda rt: StoreBackend(rt),
            skills=["/skills/base/"],
        )

        import uuid

        thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "Write a SQL query to find all customers "
                            "who made orders over $1000 in the last month"
                        ),
                    }
                ]
            },
            config
        )

        for message in result["messages"]:
            if hasattr(message, 'pretty_print'):
                message.pretty_print()
            else:
                print(f"{message.type}: {message.content}")

else:
    # LangSmith Deployment 模式：store 由 API server 自動注入
    print("🚀 使用 LangSmith Deployment 模式")
    agent = create_deep_agent(
        model=llm,
        system_prompt=(
            "You are a SQL query assistant that helps users "
            "write queries against business databases."
        ),
        backend=lambda rt: StoreBackend(rt),
        skills=["/skills/base/"],
    )
