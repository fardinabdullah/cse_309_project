import { useState } from 'react';
import { sendFeedback } from '../api/feedbackApi';
import { errorMessage } from '../api/client';
import { Dialog } from './papers/PaperDialogs';

const KINDS = [
    ['idea', 'Idea'],
    ['problem', 'Problem'],
    ['praise', 'Something I like'],
    ['other', 'Other'],
];

function FeedbackDialog({ page, onClose }) {
    const [kind, setKind] = useState('idea');
    const [message, setMessage] = useState('');
    const [status, setStatus] = useState('');
    const [sent, setSent] = useState(false);
    const [busy, setBusy] = useState(false);

    const submit = async (e) => {
        e.preventDefault();
        setBusy(true);
        setStatus('');
        try {
            await sendFeedback(kind, message, page);
            setSent(true);
        } catch (err) {
            setStatus(errorMessage(err, 'Could not send your feedback'));
        } finally {
            setBusy(false);
        }
    };

    return (
        <Dialog title="Send feedback" onClose={onClose}>
            {sent ? (
                <>
                    <p className="dialog-hint">Thanks! Every message is read and helps decide what to build next.</p>
                    <div className="dialog-actions">
                        <button onClick={onClose}>Close</button>
                    </div>
                </>
            ) : (
                <form className="dialog-form" onSubmit={submit}>
                    <p className="dialog-hint">
                        Tell us what's missing, what broke, or what you'd like the app to do.
                    </p>
                    <div className="filter-chips">
                        {KINDS.map(([value, label]) => (
                            <button type="button" key={value}
                                    className={kind === value ? 'active' : ''}
                                    onClick={() => setKind(value)}>
                                {label}
                            </button>
                        ))}
                    </div>
                    <label>Message
                        <textarea rows={5} maxLength={2000} value={message} required minLength={3}
                                  onChange={(e) => setMessage(e.target.value)}
                                  placeholder="For example: I'd like to share a workspace with my supervisor" />
                    </label>
                    {status && <div className="dialog-error">{status}</div>}
                    <div className="dialog-actions">
                        <button type="button" className="secondary" onClick={onClose}>Cancel</button>
                        <button type="submit" disabled={busy || message.trim().length < 3}>
                            {busy ? 'Sending...' : 'Send'}
                        </button>
                    </div>
                </form>
            )}
        </Dialog>
    );
}

export default FeedbackDialog;
