import { useState, type FormEvent } from 'react';

import { ApiError } from '../api/client';
import { ticketsApi } from '../api/tickets';
import { formatDateTime } from '../utils/format';
import { useAsync } from '../utils/useAsync';
import { Alert } from './Alert';
import { Button } from './Button';
import { EmptyState } from './EmptyState';
import { FormField } from './FormField';
import { LoadingState } from './LoadingState';

export function NotesPanel({ ticketId }: { ticketId: number }) {
  const notes = useAsync((signal) => ticketsApi.listNotes(ticketId, signal), [ticketId]);
  const [content, setContent] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!content.trim()) {
      setError('Note cannot be empty.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const note = await ticketsApi.addNote(ticketId, content.trim());
      notes.setData([...(notes.data ?? []), note]);
      setContent('');
    } catch (err) {
      setError(err instanceof ApiError ? (err.fieldErrors.content ?? err.message) : 'Unable to add note.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="card" aria-labelledby="internal-notes-heading">
      <h2 id="internal-notes-heading" className="card__title">
        Internal notes
      </h2>
      <p className="card__subtitle">Visible only to your organization's support team.</p>
      {notes.loading ? <LoadingState label="Loading notes…" /> : null}
      {notes.error ? <Alert>{notes.error}</Alert> : null}
      {!notes.loading && !notes.error && notes.data?.length === 0 ? (
        <EmptyState title="No internal notes yet." />
      ) : null}
      {notes.data && notes.data.length > 0 ? (
        <ol className="notes">
          {notes.data.map((note) => (
            <li key={note.id} className="note">
              <div className="note__meta">
                <span className="note__author">{note.author.display_name}</span>
                <time dateTime={note.created_at}>{formatDateTime(note.created_at)}</time>
              </div>
              <p className="note__content">{note.content}</p>
            </li>
          ))}
        </ol>
      ) : null}
      <form className="notes__form" onSubmit={handleSubmit} noValidate>
        <FormField label="Add a note" error={error ?? undefined}>
          <textarea
            className="textarea"
            rows={3}
            value={content}
            onChange={(event) => {
              setContent(event.target.value);
              setError(null);
            }}
          />
        </FormField>
        <div className="form__actions">
          <Button type="submit" disabled={saving}>
            {saving ? 'Adding…' : 'Add note'}
          </Button>
        </div>
      </form>
    </section>
  );
}
