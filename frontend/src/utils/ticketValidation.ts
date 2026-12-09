import type { TicketInput } from '../api/types';

export type TicketFormValues = TicketInput;
export type TicketFieldErrors = Partial<Record<keyof TicketFormValues, string>>;

export const EMPTY_TICKET: TicketFormValues = {
  subject: '',
  description: '',
  customer_name: '',
  customer_email: '',
  status: 'open',
  assigned_user_id: null,
};

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateTicket(values: TicketFormValues): TicketFieldErrors {
  const errors: TicketFieldErrors = {};
  const subject = values.subject.trim();
  const description = values.description.trim();
  const customerName = values.customer_name.trim();
  const customerEmail = values.customer_email.trim();

  if (!subject) errors.subject = 'Subject is required.';
  else if (subject.length > 200) errors.subject = 'Subject must be 200 characters or fewer.';
  if (!description) errors.description = 'Description is required.';
  else if (description.length > 5000) errors.description = 'Description must be 5000 characters or fewer.';
  if (!customerName) errors.customer_name = 'Customer name is required.';
  else if (customerName.length > 120) errors.customer_name = 'Customer name must be 120 characters or fewer.';
  if (!customerEmail) errors.customer_email = 'Customer email is required.';
  else if (!EMAIL_PATTERN.test(customerEmail)) errors.customer_email = 'Enter a valid email address.';
  return errors;
}
