import { useState } from 'react';
import { shareLink, shareWorkspace, stopSharing } from '../api/shareApi';
import { errorMessage } from '../api/client';
import { Dialog } from './papers/PaperDialogs';

function ShareDialog({ workspace, onClose, onChanged }) {
    const [token, setToken] = useState(workspace.share_token || null);
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState('');

    const run = async (action) => {
        setBusy(true);
        setMessage('');
        try {
            await action();
            onChanged?.();
        } catch (err) {
            setMessage(errorMessage(err, 'Something went wrong'));
        } finally {
            setBusy(false);
        }
    };

    const create = () => run(async () => setToken((await shareWorkspace(workspace._id)).share_token));
    const turnOff = () => run(async () => {
        await stopSharing(workspace._id);
        setToken(null);
        setMessage('Sharing is off. The old link no longer works.');
    });

    const copy = async () => {
        try {
            await navigator.clipboard.writeText(shareLink(token));
            setMessage('Link copied.');
        } catch {
            setMessage('Select the link and copy it.');
        }
    };

    return (
        <Dialog title={`Share "${workspace.name}"`} onClose={onClose}>
            <p className="dialog-hint">
                Anyone with the link can see this workspace's papers, PDFs, reading progress, tags
                and notes, without an account. They can't change anything. Useful for a supervisor,
                a study group or a reading list.
            </p>
            {token ? (
                <>
                    <div className="share-link">
                        <input readOnly value={shareLink(token)} onFocus={(e) => e.target.select()}
                               aria-label="Share link" />
                        <button onClick={copy}>Copy</button>
                    </div>
                    {message && <p className="dialog-hint">{message}</p>}
                    <div className="dialog-actions">
                        <a className="share-open" href={shareLink(token)} target="_blank" rel="noreferrer">
                            Open the shared view
                        </a>
                        <button className="danger" onClick={turnOff} disabled={busy}>Turn off link</button>
                    </div>
                </>
            ) : (
                <>
                    {message && <p className="dialog-hint">{message}</p>}
                    <div className="dialog-actions">
                        <button className="secondary" onClick={onClose}>Cancel</button>
                        <button onClick={create} disabled={busy}>{busy ? 'Creating...' : 'Create link'}</button>
                    </div>
                </>
            )}
        </Dialog>
    );
}

export default ShareDialog;
