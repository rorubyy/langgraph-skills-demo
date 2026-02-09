import {
  CopilotRuntime,
  copilotRuntimeNextJSAppRouterEndpoint,
  OpenAIAdapter,
} from "@copilotkit/runtime";
import { LangGraphAgent } from "@copilotkit/runtime/langgraph";
import { NextRequest } from "next/server";

const serviceAdapter = new OpenAIAdapter();

// 指向本地 LangGraph API server（langgraph dev 啟動後的地址）
const deepAgent = new LangGraphAgent({
  deploymentUrl: process.env.LANGGRAPH_API_URL || "http://localhost:8124",
  graphId: "agent",
});

const runtime = new CopilotRuntime({
  agents: {
    deepAgent,
  },
});

export const POST = async (req: NextRequest) => {
  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    runtime,
    serviceAdapter,
    endpoint: "/api/copilotkit",
  });
  return handleRequest(req);
};
