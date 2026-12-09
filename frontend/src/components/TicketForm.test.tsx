import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';

import { ApiError } from '../api/client';
import { agentSummary } from '../test/fixtures';
import { EMPTY_TICKET, validateTicket } from '../utils/ticketValidation';
import { TicketForm } from './TicketForm';

function setup(onSubmit = vi.fn().mockResolvedValue(undefined)) {
  const user = userEvent.setup();
  render(<TicketForm users={[agentSummary]} submitLabel="Create ticket" onSubmit={onSubmit} onCancel={vi.fn()} />);
  return { user, onSubmit };
}

describe('validateTicket', () => {
  it('requires all text fields and a valid email', () => {
    expect(validateTicket(EMPTY_TICKET)).toEqual({
      subject: 'Subject is required.',
      description: 'Description is required.',
      customer_name: 'Customer name is required.',
      customer_email: 'Customer email is required.',
    });
    expect(
      validateTicket({ ...EMPTY_TICKET, subject: 'a', description: 'b', customer_name: 'c', customer_email: 'bad' }),
    ).toEqual({ customer_email: 'Enter a valid email address.' });
    expect(validateTicket({ ...EMPTY_TICKET, subject: '   ' }).subject).toBe('Subject is required.');
    expect(validateTicket({ ...EMPTY_TICKET, subject: 'x'.repeat(201) }).subject).toMatch(/200 characters/);
  });
});

describe('TicketForm', () => {
  it('shows validation errors and does not submit an invalid form', async () => {
    const { user, onSubmit } = setup();

    await user.click(screen.getByRole('button', { name: 'Create ticket' }));

    expect(screen.getByText('Subject is required.')).toBeInTheDocument();
    expect(screen.getByText('Description is required.')).toBeInTheDocument();
    expect(screen.getByLabelText('Subject')).toHaveAttribute('aria-invalid', 'true');
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('clears a field error when the field is edited', async () => {
    const { user } = setup();
    await user.click(screen.getByRole('button', { name: 'Create ticket' }));
    await user.type(screen.getByLabelText('Subject'), 'Printer offline');
    expect(screen.queryByText('Subject is required.')).not.toBeInTheDocument();
  });

  it('submits trimmed values including status and assignee', async () => {
    const { user, onSubmit } = setup();

    await user.type(screen.getByLabelText('Subject'), '  Printer offline  ');
    await user.type(screen.getByLabelText('Description'), 'The office printer is offline.');
    await user.type(screen.getByLabelText('Customer name'), 'Robin Test');
    await user.type(screen.getByLabelText('Customer email'), 'robin@customer.example');
    await user.selectOptions(screen.getByLabelText('Status'), 'pending');
    await user.selectOptions(screen.getByLabelText('Assigned to'), String(agentSummary.id));
    await user.click(screen.getByRole('button', { name: 'Create ticket' }));

    expect(onSubmit).toHaveBeenCalledWith({
      subject: 'Printer offline',
      description: 'The office printer is offline.',
      customer_name: 'Robin Test',
      customer_email: 'robin@customer.example',
      status: 'pending',
      assigned_user_id: agentSummary.id,
    });
  });

  it('displays server-side validation errors from the API', async () => {
    const onSubmit = vi
      .fn()
      .mockRejectedValue(
        new ApiError(422, 'Please correct the highlighted fields.', { customer_email: 'Email is not allowed.' }),
      );
    const { user } = setup(onSubmit);

    await user.type(screen.getByLabelText('Subject'), 'Subject');
    await user.type(screen.getByLabelText('Description'), 'Description');
    await user.type(screen.getByLabelText('Customer name'), 'Name');
    await user.type(screen.getByLabelText('Customer email'), 'name@customer.example');
    await user.click(screen.getByRole('button', { name: 'Create ticket' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Please correct the highlighted fields.');
    expect(screen.getByText('Email is not allowed.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Create ticket' })).toBeEnabled();
  });
});
