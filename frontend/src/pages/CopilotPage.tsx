import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Bot, Send, ShieldCheck, Wrench } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import type { CopilotResponse, IncidentSummary, PaginatedResponse } from '../types';

interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  meta?: CopilotResponse;
}

const SUGGESTED_PROMPTS = [
  'What are the most common incidents this month?',
  'Which incidents have exceeded their SLA?',
  'Generate a summary of unresolved tickets',
  'Find similar resolved tickets for HTTP 503 database timeouts',
  'How can I troubleshoot SSO OAuth login loops?',
];

export const CopilotPage: React.FC = () => {
  const [selectedIncidentId, setSelectedIncidentId] = useState('');
  const [input, setInput] = useState('');
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      role: 'assistant',
      content:
        'Hello! I am the NetOps Lite AI Operations Copilot. Ask me about SLA breaches, monthly incident patterns, unresolved queues, specific ticket references (e.g., INC-2026-0001), or internal troubleshooting guides. All lookups execute through authorized read-only tools.',
    },
  ]);

  const incidentsQuery = useQuery({
    queryKey: ['copilot-incidents'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<IncidentSummary>>('/incidents?page=1&page_size=30')).data,
  });

  const chatMutation = useMutation({
    mutationFn: async (message: string) => {
      const history = turns.slice(-8).map((t) => ({ role: t.role, content: t.content }));
      return (
        await api.post<CopilotResponse>('/copilot/chat', {
          message,
          incident_id: selectedIncidentId || null,
          history,
        })
      ).data;
    },
    onSuccess: (res) => {
      setTurns((prev) => [...prev, { role: 'assistant', content: res.answer, meta: res }]);
    },
    onError: (err) => {
      setTurns((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Error querying Copilot: ${getErrorMessage(err)}`,
        },
      ]);
    },
  });

  const sendMessage = (text: string) => {
    const clean = text.trim();
    if (!clean || chatMutation.isPending) return;
    setTurns((prev) => [...prev, { role: 'user', content: clean }]);
    setInput('');
    chatMutation.mutate(clean);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            IT Operations Copilot
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Conversational intelligence backed by controlled read-only application APIs and RBAC.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <select
            aria-label="Optional active incident context"
            value={selectedIncidentId}
            onChange={(e) => setSelectedIncidentId(e.target.value)}
            className="enterprise-input w-72"
          >
            <option value="">Context: All Authorized Incidents</option>
            {(incidentsQuery.data?.items || []).map((inc) => (
              <option key={inc.id} value={inc.id}>
                {inc.ticket_ref} — {inc.title.slice(0, 42)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => sendMessage(prompt)}
            className="px-3 py-1.5 rounded-lg bg-[#181818] hover:bg-[#222222] border border-[#292929] hover:border-[#E11D48]/40 text-xs text-[#A1A1AA] hover:text-[#F8FAFC] transition-colors"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Chat Container */}
      <div className="enterprise-card flex flex-col h-[620px] overflow-hidden">
        <div className="px-5 py-3 bg-[#111111] border-b border-[#292929] flex items-center justify-between text-xs">
          <span className="inline-flex items-center gap-2 font-medium text-[#F8FAFC]">
            <Bot className="w-4 h-4 text-[#E11D48]" />
            NetOps Copilot Session
          </span>
          <span className="inline-flex items-center gap-1.5 text-[#22C55E]">
            <ShieldCheck className="w-3.5 h-3.5" /> Read-Only Tool Guard Active
          </span>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {turns.map((turn, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${turn.role === 'user' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`max-w-3xl rounded-xl p-4 text-sm whitespace-pre-wrap leading-relaxed ${
                  turn.role === 'user'
                    ? 'bg-[#E11D48] text-white'
                    : 'bg-[#111111] border border-[#292929] text-[#F8FAFC]'
                }`}
              >
                {turn.content}

                {turn.meta && (
                  <div className="mt-3 pt-3 border-t border-[#292929] space-y-2.5 text-xs">
                    {turn.meta.safety_notice && (
                      <div className="p-2 rounded bg-[#EF4444]/10 border border-[#EF4444]/40 text-[#EF4444]">
                        {turn.meta.safety_notice}
                      </div>
                    )}

                    {turn.meta.tools_invoked.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Wrench className="w-3.5 h-3.5 text-[#A1A1AA]" />
                        {turn.meta.tools_invoked.map((t, i) => (
                          <span
                            key={i}
                            className="px-2 py-0.5 rounded bg-[#181818] border border-[#292929] font-mono text-[11px] text-[#A1A1AA]"
                            title={t.summary}
                          >
                            {t.tool_name} ({t.record_count})
                          </span>
                        ))}
                      </div>
                    )}

                    {turn.meta.referenced_incidents.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {turn.meta.referenced_incidents.map((ref) =>
                          ref.id ? (
                            <Link
                              key={ref.ticket_ref}
                              to={`/incidents/${ref.id}`}
                              className="px-2 py-0.5 rounded bg-[#E11D48]/15 border border-[#E11D48]/40 font-mono text-[11px] text-[#F43F5E] hover:underline"
                            >
                              {ref.ticket_ref}
                            </Link>
                          ) : (
                            <span
                              key={ref.ticket_ref}
                              className="px-2 py-0.5 rounded bg-[#181818] border border-[#292929] font-mono text-[11px] text-[#F43F5E]"
                            >
                              {ref.ticket_ref}
                            </span>
                          )
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
          {chatMutation.isPending && (
            <div className="text-xs text-[#A1A1AA] animate-pulse">
              Running authorized operational tools and composing response...
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="p-4 bg-[#111111] border-t border-[#292929] flex gap-2.5"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask Copilot about incidents, SLA breaches, error codes, or runbooks..."
            className="enterprise-input flex-1"
          />
          <button
            type="submit"
            disabled={!input.trim() || chatMutation.isPending}
            className="btn-primary shrink-0"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
};
