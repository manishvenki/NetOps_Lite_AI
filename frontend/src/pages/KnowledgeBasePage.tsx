import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  BookOpen,
  FileText,
  Lock,
  Search,
  Send,
  Trash2,
  Upload,
} from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { KnowledgeDocument, PaginatedResponse, RAGQueryResponse } from '../types';
import { EmptyState, ErrorState, Modal, PageSkeleton, formatDate } from '../components/UI';

const ALL_ROLES = ['Administrator', 'IT Support Engineer', 'Employee'];

export const KnowledgeBasePage: React.FC = () => {
  const { isStaff } = useAuth();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState('');
  const [ragResult, setRagResult] = useState<RAGQueryResponse | null>(null);
  const [searchDocs, setSearchDocs] = useState('');
  const [uploadOpen, setUploadOpen] = useState(false);

  // Upload form state
  const [docFile, setDocFile] = useState<File | null>(null);
  const [docTitle, setDocTitle] = useState('');
  const [docCategory, setDocCategory] = useState('Troubleshooting');
  const [docDesc, setDocDesc] = useState('');
  const [docTags, setDocTags] = useState('');
  const [docRoles, setDocRoles] = useState<string[]>([...ALL_ROLES]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const docsQuery = useQuery({
    queryKey: ['knowledge-docs', searchDocs],
    queryFn: async () => {
      const qs = searchDocs.trim() ? `?search=${encodeURIComponent(searchDocs.trim())}` : '';
      return (await api.get<PaginatedResponse<KnowledgeDocument>>(`/knowledge/documents${qs}`)).data;
    },
  });

  const askMutation = useMutation({
    mutationFn: async () =>
      (await api.post<RAGQueryResponse>('/knowledge/query', { query: question.trim(), top_k: 5 })).data,
    onSuccess: (res) => {
      setRagResult(res);
      setErrorMsg(null);
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!docFile) throw new Error('Select a .pdf or .txt file first');
      const fd = new FormData();
      fd.append('file', docFile);
      fd.append('title', docTitle.trim() || docFile.name);
      fd.append('category', docCategory);
      fd.append('description', docDesc.trim());
      fd.append('tags', docTags.trim());
      fd.append('access_roles', docRoles.join(','));
      return (await api.post<KnowledgeDocument>('/knowledge/documents', fd)).data;
    },
    onSuccess: () => {
      setUploadOpen(false);
      setDocFile(null);
      setDocTitle('');
      setDocDesc('');
      setDocTags('');
      setDocRoles([...ALL_ROLES]);
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ['knowledge-docs'] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: async (docId: string) => api.delete(`/knowledge/documents/${docId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['knowledge-docs'] }),
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const toggleRole = (role: string) => {
    setDocRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            RAG Knowledge Assistant & Troubleshooting Library
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Semantic retrieval over ChromaDB vector embeddings with role-based access enforcement
            and verifiable source citations.
          </p>
        </div>
        {isStaff && (
          <button type="button" onClick={() => setUploadOpen(true)} className="btn-primary">
            <Upload className="w-4 h-4" />
            Upload Runbook (.pdf / .txt)
          </button>
        )}
      </div>

      {errorMsg && (
        <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
          {errorMsg}
        </div>
      )}

      {/* RAG Q&A Workspace */}
      <div className="enterprise-card p-5 space-y-4">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-[#E11D48]" />
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Ask the Knowledge Base</h2>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (question.trim().length >= 3) askMutation.mutate();
          }}
          className="flex flex-col sm:flex-row gap-2.5"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a technical question, e.g. 'How do we resolve HTTP 503 QueuePool exhaustion?'"
            className="enterprise-input flex-1"
          />
          <button
            type="submit"
            disabled={question.trim().length < 3 || askMutation.isPending}
            className="btn-primary shrink-0"
          >
            <Send className="w-4 h-4" />
            {askMutation.isPending ? 'Retrieving...' : 'Search & Answer'}
          </button>
        </form>

        {ragResult && (
          <div className="pt-4 border-t border-[#292929] space-y-4">
            {!ragResult.sufficient_evidence && (
              <div className="p-3 rounded-lg bg-[#F59E0B]/10 border border-[#F59E0B]/40 flex items-center gap-2 text-xs text-[#F59E0B]">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>
                  Insufficient knowledge base coverage — no authorized passages met the relevance
                  threshold.
                </span>
              </div>
            )}

            <div className="p-4 rounded-lg bg-[#111111] border border-[#292929] space-y-2">
              <div className="flex items-center justify-between text-[11px] text-[#A1A1AA]">
                <span className="font-semibold text-[#F8FAFC]">Grounded Answer</span>
                <span className="font-mono">
                  {ragResult.provider_used} · {ragResult.citations.length} citation(s)
                </span>
              </div>
              <p className="text-sm text-[#F8FAFC]/90 whitespace-pre-wrap leading-relaxed">
                {ragResult.answer}
              </p>
            </div>

            {ragResult.citations.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-[#F8FAFC] mb-2">
                  Source Document Citations & Excerpts
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {ragResult.citations.map((cit, idx) => (
                    <div
                      key={`${cit.document_id}-${cit.chunk_index}`}
                      className="p-3.5 rounded-lg bg-[#141414] border border-[#292929] space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-[#F43F5E]">
                          [Source {idx + 1}] {cit.title}
                        </span>
                        <span className="text-[11px] font-mono text-[#A1A1AA]">
                          {(cit.relevance_score * 100).toFixed(0)}% · Chunk #{cit.chunk_index}
                        </span>
                      </div>
                      <p className="text-xs text-[#A1A1AA] leading-relaxed">{cit.excerpt}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Authorized Documents List */}
      <div className="space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">
            Authorized Knowledge Documents ({docsQuery.data?.total || 0})
          </h2>
          <div className="relative sm:w-72">
            <Search className="w-4 h-4 text-[#71717A] absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchDocs}
              onChange={(e) => setSearchDocs(e.target.value)}
              placeholder="Filter runbooks..."
              className="enterprise-input pl-9 py-2"
            />
          </div>
        </div>

        {docsQuery.isLoading ? (
          <PageSkeleton rows={4} />
        ) : docsQuery.isError ? (
          <ErrorState
            message={getErrorMessage(docsQuery.error)}
            onRetry={() => docsQuery.refetch()}
          />
        ) : docsQuery.data && docsQuery.data.items.length === 0 ? (
          <EmptyState
            title="No knowledge documents found"
            description="Upload PDF or TXT troubleshooting guides to power semantic RAG answers."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {docsQuery.data!.items.map((doc) => (
              <div
                key={doc.id}
                className="enterprise-card p-5 flex flex-col justify-between gap-4"
              >
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-[#E11D48] shrink-0" />
                      <h3 className="text-sm font-semibold text-[#F8FAFC] leading-snug">
                        {doc.title}
                      </h3>
                    </div>
                    {isStaff && (
                      <button
                        type="button"
                        onClick={() => deleteMutation.mutate(doc.id)}
                        aria-label={`Delete ${doc.title}`}
                        className="p-1 text-[#71717A] hover:text-[#EF4444]"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                  <p className="text-xs text-[#A1A1AA] line-clamp-2">
                    {doc.description || doc.filename}
                  </p>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    <span className="text-[11px] px-2 py-0.5 rounded bg-[#111111] border border-[#292929] text-[#F43F5E]">
                      {doc.category}
                    </span>
                    <span className="text-[11px] px-2 py-0.5 rounded bg-[#111111] border border-[#292929] text-[#A1A1AA] font-mono">
                      {doc.chunk_count} chunks · {doc.file_format}
                    </span>
                  </div>
                </div>

                <div className="pt-3 border-t border-[#292929] flex items-center justify-between text-[11px] text-[#71717A]">
                  <span className="inline-flex items-center gap-1">
                    <Lock className="w-3 h-3" />
                    {doc.access_roles.length === 3 ? 'All Roles' : doc.access_roles.join(', ')}
                  </span>
                  <span>{formatDate(doc.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Upload Document Modal */}
      <Modal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        title="Ingest Troubleshooting Document"
        subtitle="Extract text, chunk, embed, and store vectors in ChromaDB with role restrictions."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            uploadMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Document File (.pdf or .txt) *</label>
            <input
              type="file"
              accept=".pdf,.txt"
              onChange={(e) => setDocFile(e.target.files?.[0] || null)}
              className="enterprise-input"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Document Title *</label>
              <input
                type="text"
                value={docTitle}
                onChange={(e) => setDocTitle(e.target.value)}
                placeholder="e.g., SSO Key Rollover Runbook"
                className="enterprise-input"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Category</label>
              <input
                type="text"
                value={docCategory}
                onChange={(e) => setDocCategory(e.target.value)}
                className="enterprise-input"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Description</label>
            <textarea
              rows={2}
              value={docDesc}
              onChange={(e) => setDocDesc(e.target.value)}
              className="enterprise-input"
            />
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Tags (comma-separated)</label>
            <input
              type="text"
              value={docTags}
              onChange={(e) => setDocTags(e.target.value)}
              placeholder="sso, oauth, runbook"
              className="enterprise-input"
            />
          </div>
          <div>
            <p className="text-xs text-[#A1A1AA] mb-2">Allowed Roles (Enforced at Retrieval)</p>
            <div className="flex flex-wrap gap-4 text-xs text-[#F8FAFC]">
              {ALL_ROLES.map((role) => (
                <label key={role} className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={docRoles.includes(role)}
                    onChange={() => toggleRole(role)}
                    className="accent-[#E11D48]"
                  />
                  {role}
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setUploadOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button
              type="submit"
              disabled={!docFile || docRoles.length === 0 || uploadMutation.isPending}
              className="btn-primary"
            >
              {uploadMutation.isPending ? 'Ingesting...' : 'Ingest into ChromaDB'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
