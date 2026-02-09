"use client";

import { useState, useEffect } from "react";
import { ChevronDown, ChevronRight, FileText, Code, Image as ImageIcon, File, X, Loader2 } from "lucide-react";

// API
const SKILLS_API = process.env.NEXT_PUBLIC_SKILLS_API || "http://localhost:8000";

// Types
interface SkillFile {
  id: number;
  skill_name: string;
  key: string;
  value: {
    content: string[];
    created_at: string;
    modified_at: string;
  };
  description: string | null;
  file_type: string | null;
  created_at: string;
  updated_at: string;
}

interface SkillListItem {
  skill_name: string;
  description: string | null;
  file_count: number;
  files: string[];
}

interface SkillDetail {
  skill_name: string;
  description: string | null;
  file_count: number;
  files: SkillFile[];
}

export default function SkillsPanel() {
  const [skills, setSkills] = useState<SkillListItem[]>([]);
  const [expandedSkill, setExpandedSkill] = useState<string | null>(null);
  const [skillDetails, setSkillDetails] = useState<Record<string, SkillDetail>>({});
  const [selectedFile, setSelectedFile] = useState<SkillFile | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingDetails, setLoadingDetails] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchSkills();
  }, []);

  const fetchSkills = async () => {
    try {
      const res = await fetch(`${SKILLS_API}/skills`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setSkills(data.skills);
      setError(null);
    } catch (e) {
      setError("無法連接到 Skills API");
      console.error("Failed to fetch skills:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchSkillDetails = async (skillName: string) => {
    if (skillDetails[skillName]) return; // Already cached

    setLoadingDetails(skillName);
    try {
      const res = await fetch(`${SKILLS_API}/skills/${skillName}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setSkillDetails((prev: Record<string, SkillDetail>) => ({ ...prev, [skillName]: data }));
    } catch (e) {
      console.error("Failed to fetch skill details:", e);
    } finally {
      setLoadingDetails(null);
    }
  };

  const toggleSkill = async (skillName: string) => {
    if (expandedSkill === skillName) {
      setExpandedSkill(null);
    } else {
      setExpandedSkill(skillName);
      await fetchSkillDetails(skillName);
    }
  };

  const getFileIcon = (filePath: string) => {
    const ext = filePath.split('.').pop()?.toLowerCase();
    if (ext === 'md') return <FileText className="w-4 h-4" />;
    if (['js', 'ts', 'tsx', 'jsx', 'py', 'java', 'go'].includes(ext || '')) return <Code className="w-4 h-4" />;
    if (['png', 'jpg', 'jpeg', 'gif', 'svg'].includes(ext || '')) return <ImageIcon className="w-4 h-4" />;
    return <File className="w-4 h-4" />;
  };

  const formatContent = (content: string[] | string) => {
    if (Array.isArray(content)) {
      return content.join('\n');
    }
    return content;
  };

  return (
    <>
      <aside className="w-96 bg-gradient-to-br from-slate-50 to-slate-100 border-r border-slate-200 flex flex-col shadow-lg">
        {/* Header */}
        <div className="p-6 border-b border-slate-200 bg-white/80 backdrop-blur-sm">
          <h2 className="text-xl font-bold text-slate-800 mb-1">
            Skills Library
          </h2>
          <p className="text-sm text-slate-500">
            {skills.length} skill{skills.length !== 1 ? 's' : ''} available
          </p>
        </div>

        {/* Error banner */}
        {error && (
          <div className="mx-4 mt-4 px-4 py-3 bg-red-50 border border-red-200 rounded-xl shadow-sm">
            <p className="text-sm text-red-600 font-medium">{error}</p>
          </div>
        )}

        {/* Skills list */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
            </div>
          ) : skills.length === 0 && !error ? (
            <div className="text-center py-12">
              <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-slate-200 mb-3">
                <FileText className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-sm text-slate-500">目前沒有 skill</p>
              <p className="text-xs text-slate-400 mt-1">請先透過 API 上傳 skill</p>
            </div>
          ) : (
            skills.map((skill: SkillListItem) => {
              const isExpanded = expandedSkill === skill.skill_name;
              const details = skillDetails[skill.skill_name];

              return (
                <div
                  key={skill.skill_name}
                  className="rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-all duration-200 overflow-hidden"
                >
                  {/* Skill header */}
                  <button
                    onClick={() => toggleSkill(skill.skill_name)}
                    className="w-full p-4 flex items-start gap-3 text-left hover:bg-slate-50 transition-colors"
                  >
                    <div className="mt-1 flex-shrink-0">
                      {isExpanded ? (
                        <ChevronDown className="w-5 h-5 text-slate-400" />
                      ) : (
                        <ChevronRight className="w-5 h-5 text-slate-400" />
                      )}
                    </div>

                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-slate-800 mb-1 truncate">
                        {skill.skill_name}
                      </h3>
                      {skill.description && (
                        <p className="text-sm text-slate-600 line-clamp-2 mb-2">
                          {skill.description}
                        </p>
                      )}
                      <div className="flex items-center gap-2">
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-100 text-xs font-medium text-slate-600">
                          <FileText className="w-3.5 h-3.5" />
                          {skill.file_count} file{skill.file_count !== 1 ? 's' : ''}
                        </span>
                      </div>
                    </div>
                  </button>

                  {/* Expanded file list */}
                  {isExpanded && (
                    <div className="border-t border-slate-200 bg-slate-50/50">
                      {loadingDetails === skill.skill_name ? (
                        <div className="p-4 flex items-center justify-center">
                          <Loader2 className="w-5 h-5 animate-spin text-slate-400" />
                        </div>
                      ) : details ? (
                        <div className="p-3 space-y-1">
                          {details.files.map((file: SkillFile) => (
                            <button
                              key={file.id}
                              onClick={() => setSelectedFile(file)}
                              className="w-full flex items-center gap-3 p-2.5 rounded-lg hover:bg-white transition-colors text-left group"
                            >
                              <div className="flex-shrink-0 text-slate-500 group-hover:text-slate-700">
                                {getFileIcon(file.key)}
                              </div>
                              <span className="flex-1 text-sm text-slate-700 truncate font-medium">
                                {file.key.split('/').pop()}
                              </span>
                              <ChevronRight className="w-4 h-4 text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity" />
                            </button>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-200 bg-white/80 backdrop-blur-sm">
          <button
            onClick={fetchSkills}
            className="w-full px-4 py-2.5 text-sm font-medium text-slate-700 hover:text-slate-900 bg-white hover:bg-slate-100 border border-slate-200 rounded-xl transition-all shadow-sm hover:shadow"
          >
            🔄 重新加載 Skills
          </button>
        </div>
      </aside>

      {/* File viewer modal */}
      {selectedFile && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[85vh] flex flex-col">
            {/* Modal header */}
            <div className="flex items-center justify-between p-6 border-b border-slate-200">
              <div className="flex items-center gap-3">
                <div className="text-slate-500">
                  {getFileIcon(selectedFile.key)}
                </div>
                <div>
                  <h3 className="font-semibold text-slate-800">
                    {selectedFile.key.split('/').pop()}
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {selectedFile.key}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setSelectedFile(null)}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <X className="w-5 h-5 text-slate-500" />
              </button>
            </div>

            {/* Modal content */}
            <div className="flex-1 overflow-auto p-6">
              <pre className="text-sm text-slate-700 whitespace-pre-wrap font-mono bg-slate-50 p-4 rounded-xl border border-slate-200">
                {formatContent(selectedFile.value.content)}
              </pre>
            </div>

            {/* Modal footer */}
            <div className="p-4 border-t border-slate-200 bg-slate-50 rounded-b-2xl">
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Created: {new Date(selectedFile.created_at).toLocaleString()}</span>
                <span>Modified: {new Date(selectedFile.updated_at).toLocaleString()}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
