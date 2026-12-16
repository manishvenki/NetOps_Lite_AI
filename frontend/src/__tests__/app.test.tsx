import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { LoginRegisterPage } from '../pages/LoginRegisterPage';
import { IncidentsPage } from '../pages/IncidentsPage';
import { EmptyState, ErrorState, PriorityBadge, StatusBadge } from '../components/UI';
import { AuthProvider } from '../context/AuthContext';
import { api } from '../api/client';

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client');
  return {
    ...actual,
    api: {
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
      delete: vi.fn(),
    },
  };
});

const renderWithProviders = (ui: React.ReactElement) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
};

describe('NetOps Lite AI Frontend Components & Forms', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it('renders PriorityBadge, StatusBadge, EmptyState and ErrorState correctly', async () => {
    const retry = vi.fn();
    render(
      <div>
        <PriorityBadge priority="Critical" />
        <StatusBadge status="In Progress" />
        <EmptyState title="No items" description="Nothing found" />
        <ErrorState message="Backend offline" onRetry={retry} />
      </div>
    );
    expect(screen.getByText('Critical')).toBeInTheDocument();
    expect(screen.getByText('In Progress')).toBeInTheDocument();
    expect(screen.getByText('No items')).toBeInTheDocument();
    expect(screen.getByText('Backend offline')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /retry/i }));
    expect(retry).toHaveBeenCalledTimes(1);
  });

  it('validates login and registration form inputs before calling API', async () => {
    renderWithProviders(<LoginRegisterPage />);

    // Submit empty login form -> shows client validation alert
    await userEvent.click(screen.getByRole('button', { name: /sign in to netops lite ai/i }));
    expect(screen.getByRole('alert')).toHaveTextContent(/email and password are required/i);
    expect(api.post).not.toHaveBeenCalled();

    // Switch to register mode and test short password validation
    await userEvent.click(screen.getByRole('button', { name: /^create account$/i }));
    await userEvent.type(screen.getByLabelText(/full name/i), 'Jordan Engineer');
    await userEvent.type(screen.getByLabelText(/work email/i), 'jordan@corp.local');
    await userEvent.type(screen.getByLabelText(/password/i), 'short');

    const createButtons = screen.getAllByRole('button', { name: /^create account$/i });
    const submitBtn = createButtons.find((b) => b.getAttribute('type') === 'submit')!;
    await userEvent.click(submitBtn);

    expect(screen.getByRole('alert')).toHaveTextContent(/at least 8 characters/i);
    expect(api.post).not.toHaveBeenCalled();
  });

  it('loads and displays incidents from the API and validates new incident modal', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        items: [
          {
            id: '507f1f77bcf86cd799439011',
            ticket_ref: 'INC-2026-0001',
            title: 'ERP Billing API HTTP 503',
            description: 'Database pool exhausted during invoice batch.',
            category: 'Application Errors',
            subcategory: 'Pool',
            priority: 'Critical',
            severity: 'Sev-1',
            status: 'Open',
            affected_system: 'ERP Billing API',
            error_message: 'TimeoutError',
            tags: ['erp'],
            reporter_id: 'u1',
            reporter_name: 'Jordan Rivera',
            reporter_email: 'employee@netopslite.ai',
            assignee_id: null,
            assignee_name: null,
            sla_due_at: new Date().toISOString(),
            sla_breached: true,
            resolution_summary: null,
            resolution_steps: null,
            resolved_at: null,
            closed_at: null,
            attachment_count: 0,
            comment_count: 1,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ],
        total: 1,
        page: 1,
        page_size: 12,
        total_pages: 1,
      },
    });

    renderWithProviders(<IncidentsPage />);

    await waitFor(() => {
      expect(screen.getByText('INC-2026-0001')).toBeInTheDocument();
      expect(screen.getByText('ERP Billing API HTTP 503')).toBeInTheDocument();
      expect(screen.getAllByText(/sla breached/i).length).toBeGreaterThanOrEqual(2);
    });

    // Open create modal and test client validation
    await userEvent.click(screen.getByRole('button', { name: /new incident/i }));
    await userEvent.click(screen.getByRole('button', { name: /create ticket/i }));
    expect(screen.getByText(/min 4 chars/i)).toBeInTheDocument();
  });
});
