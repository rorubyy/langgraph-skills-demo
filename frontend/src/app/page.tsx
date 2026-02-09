"use client";

import { CopilotKit } from "@copilotkit/react-core";
import { CopilotChat } from "@copilotkit/react-ui";
import "@copilotkit/react-ui/styles.css";
import SkillsPanel from "@/components/SkillsPanel";

export default function Home() {
  return (
    <CopilotKit runtimeUrl="/api/copilotkit" agent="deepAgent">
      <div className="flex h-screen bg-gray-100">
        {/* 左邊：Skills 選擇 */}
        <SkillsPanel />

        {/* 右邊：Chat */}
        <div className="flex-1 flex flex-col">
          <CopilotChat
            className="h-full"
            labels={{ initial: "你好！我是 AI 助手，請問你需要什麼幫忙？" }}
            suggestions={[
              {
                title: "目前可用的 Skills？",
                message: "請列出目前啟用的所有 skills 及其功能。",
              },
              {
                title: "寫一個 SQL query",
                message:
                  "幫我寫一個查找上個月訂單金額超過 $1000 的客戶的 SQL query。",
              },
            ]}
          />
        </div>
      </div>
    </CopilotKit>
  );
}
