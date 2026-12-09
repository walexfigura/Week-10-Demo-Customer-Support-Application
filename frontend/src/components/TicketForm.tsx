import { useState, type FormEvent } from 'react';

import { ApiError } from '../api/client';
import type { UserSummary } from '../api/types';
import { formatRole } from '../utils/format';
import { EMPTY_TICKET, validateTicket, type TicketFieldErrors, type TicketFormValues } from '../utils/ticketValidation';
import { Alert } from './Alert';
import { Button } from './Button';
import { FormField } from './FormField';
import { StatusSelect } from './StatusSelect';

interface TicketFormProps {
  initialValues?: TicketFormValues;
  users: UserSummary[];
  submitLabel: string;
  onSubmit: (values: TicketFormValues) => Promise<void>;
  onCancel: () => void;
}

export function TicketForm({ initialValues = EMPTY_TICKET, users, submitLabel, onSubmit, onCancel }: TicketFormProps) {
  const [values, setValues] = useState<TicketFormValues>(initialValues);
  const [errors, setErrors] = useState<TicketFieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const update = <K extends keyof TicketFormValues>(field: K, value: TicketFormValues[K]) => {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    const validationErrors = validateTicket(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setSubmitting(true);
    try {
      await onSubmit({
        ...values,
        subject: values.subject.trim(),
        description: values.description.trim(),
        customer_name: values.customer_name.trim(),
        customer_email: values.customer_email.trim(),
      });
    } catch (error) {
      if (error instanceof ApiError) {
        setErrors(error.fieldErrors as TicketFieldErrors);
        setFormError(error.message);
      } else {
        setFormError('Something went wrong. Please try again.');
      }
      setSubmitting(false);
    }
  };

  return (
    <form className="card form" onSubmit={handleSubmit} noValidate>
      {formError ? <Alert>{formError}</Alert> : null}
      <FormField label="Subject" error={errors.subject}>
        <input
          className="input"
          value={values.subject}
          maxLength={200}
          onChange={(event) => update('subject', event.target.value)}
        />
      </FormField>
      <FormField label="Description" error={errors.description}>
        <textarea
          className="textarea"
          rows={6}
          value={values.description}
          onChange={(event) => update('description', event.target.value)}
        />
      </FormField>
      <div className="form__row">
        <FormField label="Customer name" error={errors.customer_name}>
          <input
            className="input"
            value={values.customer_name}
            onChange={(event) => update('customer_name', event.target.value)}
          />
        </FormField>
        <FormField label="Customer email" error={errors.customer_email}>
          <input
            className="input"
            type="email"
            value={values.customer_email}
            onChange={(event) => update('customer_email', event.target.value)}
          />
        </FormField>
      </div>
      <div className="form__row">
        <FormField label="Status" error={errors.status}>
          <StatusSelect value={values.status} onChange={(status) => update('status', status)} />
        </FormField>
        <FormField label="Assigned to" error={errors.assigned_user_id}>
          <select
            className="select"
            value={values.assigned_user_id ?? ''}
            onChange={(event) =>
              update('assigned_user_id', event.target.value ? Number(event.target.value) : null)
            }
          >
            <option value="">Unassigned</option>
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.display_name} ({formatRole(user.role)})
              </option>
            ))}
          </select>
        </FormField>
      </div>
      <div className="form__actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? 'Saving…' : submitLabel}
        </Button>
      </div>
    </form>
  );
}
